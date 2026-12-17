"""체이닝 해시맵(Hash Map with separate chaining).

미션 §4-1 요구:
- 메서드 `put`, `get`, `remove`, `contains`, `keys`, `size`
- **직접 설계한 해시 함수**
- 충돌 해결은 **체이닝**(버킷마다 이중 연결 리스트 재사용)
- 로드 팩터 `0.75` 초과 시 버킷 2배 확장 + 전체 재해싱

구조
----
`DynamicArray(버킷 배열)` → 각 칸이 `DoublyLinkedList(같은 버킷에 떨어진 엔트리들)`.
버킷 배열 자체를 동적 배열로 두었으므로 "배열 확장" 개념(보너스 1)이 그대로 적용된다.
엔트리는 `HashEntry(key, value)` 객체이며, 삭제 시 체인에서 노드를 **O(1)** 로 떼어 낸다
(노드를 찾는 탐색만 O(1 + α)).

`dict`/`set`/`collections` 는 사용하지 않는다.
"""

from .dynamic_array import DynamicArray
from .linked_list import DoublyLinkedList


class HashEntry:
    """해시맵 한 칸에 들어가는 키-값 쌍."""

    __slots__ = ("key", "value")

    def __init__(self, key, value):
        self.key = key
        self.value = value

    def __repr__(self):
        return f"HashEntry({self.key!r}, {self.value!r})"


class HashMap:
    """체이닝으로 충돌을 해결하는 해시맵."""

    #: 초기 버킷 수.
    INITIAL_CAPACITY = 4
    #: 이 비율을 넘으면 버킷을 2배로 늘린다.
    LOAD_FACTOR_LIMIT = 0.75
    #: FNV-1a 32bit 상수.
    _FNV_OFFSET_BASIS = 2166136261
    _FNV_PRIME = 16777619

    def __init__(self, initial_capacity=None):
        capacity = initial_capacity
        if capacity is None or capacity < 1:
            capacity = HashMap.INITIAL_CAPACITY
        self._capacity = capacity
        self._buckets = self._make_buckets(capacity)
        self._size = 0
        self._rehash_count = 0

    # ── 해시 함수 ───────────────────────────────────────────────────────────
    @staticmethod
    def hash_key(key):
        """문자열 키를 32bit 정수로 바꾸는 해시 함수(FNV-1a 변형).

        FNV-1a 는 바이트마다 `xor` 후 소수 곱셈을 하는 간단한 해시로,
        문자열에서 고른 분포를 내면서 구현이 짧다. UTF-8 바이트를 쓰므로
        한글 키도 서로 다른 값으로 잘 퍼진다. 32bit 로 마스킹해 플랫폼 독립적으로 만든다.
        """
        if not isinstance(key, str):
            key = str(key)
        hashed = HashMap._FNV_OFFSET_BASIS
        for byte in key.encode("utf-8"):
            hashed = hashed ^ byte
            hashed = (hashed * HashMap._FNV_PRIME) & 0xFFFFFFFF
        # 마지막으로 상위 비트를 섞어 하위 비트 편향을 줄인다.
        hashed = hashed ^ (hashed >> 16)
        return hashed & 0xFFFFFFFF

    def _bucket_index(self, key, capacity):
        """키가 떨어질 버킷 번호."""
        return HashMap.hash_key(key) % capacity

    # ── 버킷 준비 ───────────────────────────────────────────────────────────
    @staticmethod
    def _make_buckets(capacity):
        """빈 체인(capacity 개)을 담은 버킷 배열을 만든다."""
        buckets = DynamicArray(capacity)
        counter = 0
        while counter < capacity:
            buckets.append(DoublyLinkedList())
            counter += 1
        return buckets

    def _find_entry(self, chain, key):
        """체인에서 키가 같은 엔트리를 찾는다(없으면 None)."""
        cursor = chain.head
        while cursor is not None:
            if cursor.data.key == key:
                return cursor.data
            cursor = cursor.next
        return None

    def _find_node(self, chain, key):
        """체인에서 키가 같은 노드를 찾는다(없으면 None). remove 가 O(1) 로 떼어 내기 위해 필요."""
        cursor = chain.head
        while cursor is not None:
            if cursor.data.key == key:
                return cursor
            cursor = cursor.next
        return None

    # ── 공개 API ────────────────────────────────────────────────────────────
    def put(self, key, value):
        """키-값을 저장한다. 새 키면 True, 기존 키 갱신이면 False."""
        chain = self._buckets.get(self._bucket_index(key, self._capacity))
        entry = self._find_entry(chain, key)
        if entry is not None:
            entry.value = value
            return False
        chain.insert_front(HashEntry(key, value))
        self._size += 1
        if self._size > self._capacity * HashMap.LOAD_FACTOR_LIMIT:
            self._rehash(self._capacity * 2)
        return True

    def get(self, key, default=None):
        """키의 값을 돌려준다(없으면 `default`)."""
        chain = self._buckets.get(self._bucket_index(key, self._capacity))
        entry = self._find_entry(chain, key)
        if entry is None:
            return default
        return entry.value

    def remove(self, key):
        """키를 지운다. 지웠으면 True."""
        chain = self._buckets.get(self._bucket_index(key, self._capacity))
        node = self._find_node(chain, key)
        if node is None:
            return False
        chain.remove_node(node)
        self._size -= 1
        return True

    def contains(self, key):
        """키가 있으면 True."""
        chain = self._buckets.get(self._bucket_index(key, self._capacity))
        return self._find_entry(chain, key) is not None

    def keys(self):
        """저장된 모든 키를 파이썬 list 로 돌려준다(순서는 버킷 순회 순서)."""
        collected = []
        bucket_index = 0
        while bucket_index < self._capacity:
            for entry in self._buckets.get(bucket_index):
                collected.append(entry.key)
            bucket_index += 1
        return collected

    def size(self):
        """저장된 키 수."""
        return self._size

    # ── 확장 ────────────────────────────────────────────────────────────────
    def _rehash(self, new_capacity):
        """버킷을 `new_capacity` 개로 늘리고 모든 엔트리를 다시 배치한다."""
        old_buckets = self._buckets
        old_capacity = self._capacity
        self._capacity = new_capacity
        self._buckets = self._make_buckets(new_capacity)
        bucket_index = 0
        while bucket_index < old_capacity:
            for entry in old_buckets.get(bucket_index):
                target = self._buckets.get(self._bucket_index(entry.key, new_capacity))
                target.insert_front(entry)
            bucket_index += 1
        self._rehash_count += 1

    # ── 관측용(검증기·시연) ─────────────────────────────────────────────────
    def bucket_count(self):
        """현재 버킷 수."""
        return self._capacity

    def rehash_count(self):
        """지금까지 버킷을 늘린 횟수."""
        return self._rehash_count

    def bucket_length(self, index):
        """`index` 번 버킷 체인의 길이(충돌 확인용)."""
        if index < 0 or index >= self._capacity:
            raise IndexError(f"bucket index out of range: {index}")
        return self._buckets.get(index).size()

    def load_factor(self):
        """현재 로드 팩터(원소 수 / 버킷 수)."""
        return self._size / self._capacity

    def __len__(self):
        return self._size

    def __contains__(self, key):
        return self.contains(key)

    def __repr__(self):
        return f"HashMap(size={self._size}, buckets={self._capacity})"
