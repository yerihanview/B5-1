"""Mini Redis 엔진 — 저장소·메모리 제한·LRU·TTL 을 한 곳에서 조립한다.

이 모듈이 자료구조를 실제 Redis 동작으로 묶는 지점이다.

| 요구 | 자료구조 조합 |
|---|---|
| 키-값 저장 | `HashMap` (직접 설계 해시 + 체이닝) |
| LRU 추적 | `DoublyLinkedList`(최근 사용이 head) + `HashMap(키 → 노드)` 인덱스 |
| TTL 만료 | `HashMap(키 → 만료 시각)` + `MinHeap((expire_at, key))` |
| Pub/Sub | `PubSubBroker`(채널 → 구독자 `DoublyLinkedList`) |

핵심 규칙(미션 §4)
------------------
1. 키 명령은 **실행 전 만료 선확인**. 만료된 키는 데이터·TTL·LRU 세 구조에서 지운 뒤 없는 키로 다룬다.
2. `GET` 은 값을 실제로 돌려준 경우에만 LRU 를 갱신한다.
3. `SET` 이 기존 키를 덮으면 TTL 을 지운다.
4. `used_memory = Σ(len(utf8(key)) + len(utf8(value)))` — 구조 오버헤드는 제외.
5. `maxmemory` 초과 시 tail(가장 오래된 키)부터 제거하고 `evicted_keys` 를 누적한다.
   단일 엔트리가 `maxmemory` 를 넘으면 저장하지 않고 OOM 에러.

`dict`/`set`/`collections` 는 사용하지 않는다.
"""

import time

from .bst import BST
from .hashmap import HashMap
from .linked_list import DoublyLinkedList
from .minheap import MinHeap
from .pubsub import PubSubBroker

MIN_INTEGER = -(2 ** 63)
MAX_INTEGER = 2 ** 63 - 1
NANOSECONDS_PER_SECOND = 10 ** 9
EXPIRY_HEAP_SLACK = 64


class MiniRedisError(Exception):
    """엔진 수준 오류의 공통 부모."""


class IntegerError(MiniRedisError):
    """정수 파싱 실패(미션 표준 에러: value is not an integer or out of range)."""


class OutOfMemoryError(MiniRedisError):
    """단일 엔트리가 maxmemory 를 넘어 저장할 수 없음(표준 OOM 에러)."""


def utf8_length(text):
    """문자열의 UTF-8 바이트 길이 — used_memory 공식의 단위."""
    return len(text.encode("utf-8"))


def parse_integer(token):
    """정수 토큰을 엄격하게 해석한다.

    허용: 정수 객체, 또는 선택적 `-` + ASCII 숫자 1자리 이상인 문자열. (예: `0`, `30`, `-5`)
    거부: `+5`, ` 5 `, `1_000`, `0x10`, `3.5`, `abc`, 빈 문자열, 64bit 범위 초과.
    `int()` 는 `+5`·`1_0`·공백을 받아 주므로, Redis 와 같은 엄격함을 위해 직접 검사한다.
    엔진을 코드에서 직접 호출할 때는 정수도 그대로 받아 준다.
    """
    if isinstance(token, bool):
        # bool 은 int 의 하위형이라 숫자로 새지 않게 먼저 막는다.
        raise IntegerError(f"not an integer: {token!r}")
    if isinstance(token, int):
        if not MIN_INTEGER <= token <= MAX_INTEGER:
            raise IntegerError("integer out of range")
        return token
    if not isinstance(token, str):
        raise IntegerError(f"not an integer: {token!r}")
    if token == "":
        raise IntegerError("empty integer token")
    negative = token[0] == "-"
    digits = token[1:] if negative else token
    if not digits:
        raise IntegerError("sign only")
    limit = -MIN_INTEGER if negative else MAX_INTEGER
    magnitude = 0
    for character in digits:
        if not "0" <= character <= "9":
            raise IntegerError("invalid integer digit")
        magnitude = 10 * magnitude + ord(character) - ord("0")
        if magnitude > limit:
            raise IntegerError("integer out of range")
    return -magnitude if negative else magnitude


class MiniRedis:
    """CLI 가 사용하는 미니 Redis 인스턴스.

    `clock=`에 초 단위 시계를 주입해 TTL을 결정적으로 테스트할 수 있다.
    """

    def __init__(self, clock=None):
        self._clock = clock
        self._data = HashMap()
        self._ttl = HashMap()
        self._lru = DoublyLinkedList()
        self._lru_index = HashMap()
        self._expiry = MinHeap()
        self._used_memory = 0
        self._maxmemory = 0
        self._evicted = 0
        self._pubsub = PubSubBroker()

    # ── 시간·내부 정리 ──────────────────────────────────────────────────────
    def _now_ns(self):
        """단조 시각을 정수 나노초 단위로 돌려준다."""
        if self._clock is None:
            return time.monotonic_ns()
        return round(self._clock() * NANOSECONDS_PER_SECOND)

    def _compact_expiry(self):
        """유효 TTL 수가 작아졌거나 낡은 힙 항목이 쌓이면 힙을 재구성한다."""
        if self._expiry.size() <= 2 * self._ttl.size() + EXPIRY_HEAP_SLACK:
            return
        expiry = MinHeap()
        for key in self._ttl.keys():
            expiry.push((self._ttl.get(key), key))
        self._expiry = expiry

    def _clear_expiry(self, key):
        """현재 TTL을 지우고 낡은 항목의 누적을 제한한다."""
        if self._ttl.remove(key):
            self._compact_expiry()

    def _remove_key(self, key):
        """데이터·TTL·LRU 세 구조에서 키를 함께 제거한다(DEL 의 실제 동작)."""
        value = self._data.get(key)
        if value is not None:
            self._used_memory -= self._entry_size(key, value)
            self._data.remove(key)
        self._clear_expiry(key)
        node = self._lru_index.get(key)
        if node is not None:
            self._lru.remove_node(node)
            self._lru_index.remove(key)

    def _purge_if_expired(self, key):
        """키가 만료됐으면 지우고 True. 만료 판정은 TTL 해시맵의 만료 시각으로 한다."""
        deadline = self._ttl.get(key)
        if deadline is None:
            return False
        if deadline <= self._now_ns():
            self._remove_key(key)
            return True
        return False

    def _purge_due(self):
        """힙의 최솟값을 보며 만료 시각이 지난 키를 모두 정리한다(lazy deletion).

        힙에는 덮어쓰기·삭제로 생긴 낡은 엔트리가 남을 수 있으므로,
        꺼낸 엔트리의 만료 시각이 현재 TTL 과 같을 때만 실제 삭제한다.
        """
        while not self._expiry.is_empty():
            entry = self._expiry.peek()
            if entry[0] > self._now_ns():
                break
            expire_at, key = self._expiry.pop()
            current = self._ttl.get(key)
            if current is not None and current == expire_at:
                self._remove_key(key)

    # ── 메모리 ──────────────────────────────────────────────────────────────
    def used_memory(self):
        """Σ(len(utf8(key)) + len(utf8(value))) — 구조 오버헤드는 제외한다."""
        return self._used_memory

    def maxmemory(self):
        """현재 maxmemory(0 = 무제한)."""
        return self._maxmemory

    def evicted_keys(self):
        """지금까지 LRU 로 제거한 키 수."""
        return self._evicted

    def _entry_size(self, key, value):
        """한 엔트리가 차지하는 바이트(키+값)."""
        return utf8_length(key) + utf8_length(value)

    def _evict_until_fit(self):
        """maxmemory 를 넘는 동안 가장 오래된 키(LRU tail)부터 지운다."""
        if self._maxmemory <= 0:
            return
        while self._lru.size() > 0 and self.used_memory() > self._maxmemory:
            victim = self._lru.tail.data
            self._remove_key(victim)
            self._evicted += 1

    def config_set_maxmemory(self, raw_value):
        """`CONFIG SET maxmemory <bytes>` — 0 이상 정수만 받는다."""
        value = parse_integer(raw_value)
        if value < 0:
            raise IntegerError(f"maxmemory must be >= 0: {raw_value}")
        self._maxmemory = value
        return "OK"

    def info_memory(self):
        """`INFO memory` 출력 3줄(미션 §4-3 최소 항목)."""
        self._purge_due()
        return [
            f"used_memory:{self.used_memory()}",
            f"maxmemory:{self._maxmemory}",
            f"evicted_keys:{self._evicted}",
        ]

    # ── String 명령 ─────────────────────────────────────────────────────────
    def set(self, key, value):
        """`SET key value` — 성공하면 "OK"."""
        self._purge_due()
        entry_size = self._entry_size(key, value)
        if self._maxmemory > 0 and entry_size > self._maxmemory:
            # 단일 엔트리만으로 한도를 넘으면 저장하지 않는다.
            raise OutOfMemoryError("single entry exceeds maxmemory")
        self._purge_if_expired(key)
        # 덮어쓰기: 기존 TTL 은 초기화한다(힙의 낡은 엔트리는 lazy deletion 이 버린다).
        self._clear_expiry(key)
        previous = self._data.get(key)
        node = self._lru_index.get(key)
        if node is None:
            node = self._lru.insert_front(key)
            self._lru_index.put(key, node)
        else:
            # 이미 있는 키는 갱신이므로 MRU 로 올린다.
            self._lru.move_to_front(node)
        self._data.put(key, value)
        self._used_memory += entry_size
        if previous is not None:
            self._used_memory -= self._entry_size(key, previous)
        self._evict_until_fit()
        return "OK"

    def get(self, key):
        """`GET key` — 값 또는 None(없음·만료). 반환 성공 시에만 LRU 를 갱신한다."""
        self._purge_if_expired(key)
        if not self._data.contains(key):
            return None
        node = self._lru_index.get(key)
        if node is not None:
            self._lru.move_to_front(node)
        return self._data.get(key)

    def delete(self, key):
        """`DEL key` — 지웠으면 1, 없으면 0."""
        self._purge_if_expired(key)
        if not self._data.contains(key):
            return 0
        self._remove_key(key)
        return 1

    def exists(self, key):
        """`EXISTS key` — 있으면 1, 없으면 0."""
        self._purge_if_expired(key)
        if self._data.contains(key):
            return 1
        return 0

    def dbsize(self):
        """`DBSIZE` — 만료 정리 후 현재 키 수."""
        self._purge_due()
        return self._data.size()

    def keys(self):
        """`KEYS` — 만료 정리 후 현재 키 목록(순서는 버킷 순회 순서)."""
        self._purge_due()
        return self._data.keys()

    def sorted_keys(self):
        """`SORTEDKEYS`(확장) — 현재 키로 BST 를 만들어 중위 순회한 오름차순 목록."""
        self._purge_due()
        tree = BST()
        for key in self._data.keys():
            tree.insert(key)
        return tree.inorder_keys()

    # ── TTL ─────────────────────────────────────────────────────────────────
    def expire(self, key, raw_seconds):
        """`EXPIRE key seconds` — 없으면 0, 0 이하면 즉시 삭제 후 1, 정상 1."""
        seconds = parse_integer(raw_seconds)
        self._purge_if_expired(key)
        if not self._data.contains(key):
            return 0
        if seconds <= 0:
            self._remove_key(key)
            return 1
        deadline = self._now_ns() + seconds * NANOSECONDS_PER_SECOND
        self._ttl.put(key, deadline)
        self._expiry.push((deadline, key))
        self._compact_expiry()
        return 1

    def ttl(self, key):
        """`TTL key` — 없음 -2, 만료 없음 -1, 남은 초(올림) N."""
        self._purge_if_expired(key)
        if not self._data.contains(key):
            return -2
        deadline = self._ttl.get(key)
        if deadline is None:
            return -1
        remaining = deadline - self._now_ns()
        if remaining <= 0:
            self._remove_key(key)
            return -2
        return (remaining + NANOSECONDS_PER_SECOND - 1) // NANOSECONDS_PER_SECOND

    # ── Pub/Sub ─────────────────────────────────────────────────────────────
    def publish(self, channel, message):
        """`PUBLISH channel message` — 전달된 구독자 수."""
        return self._pubsub.publish(channel, message)

    def subscribe(self, channel):
        """`SUBSCRIBE channel` — 구독 후 그 채널의 구독자 수."""
        self._pubsub.subscribe(channel)
        return self._pubsub.subscriber_count(channel)

    def pubsub_channels(self):
        """`PUBSUB CHANNELS` — 채널 목록."""
        return self._pubsub.channel_names()

    def pubsub_numsub(self, channel):
        """`PUBSUB NUMSUB` — 채널 구독자 수."""
        return self._pubsub.subscriber_count(channel)

    def pubsub_pending(self, channel):
        """`PUBSUB QUEUE` — `(구독자 id, 메시지)` 대기 목록(비우지 않음)."""
        return self._pubsub.pending(channel)

    def pubsub_drain(self, channel):
        """`PUBSUB DRAIN` — 대기 메시지를 꺼내 비운다."""
        return self._pubsub.drain(channel)

    # ── 관측용 ──────────────────────────────────────────────────────────────
    def lru_keys(self):
        """LRU 순서(최근 사용이 앞). 시연·검증에서 LRU 규칙을 관측할 때 쓴다."""
        return self._lru.to_list()

    def ttl_heap_size(self):
        """TTL 힙에 남은 엔트리 수(낡은 엔트리 포함)."""
        return self._expiry.size()
