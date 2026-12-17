"""Pub/Sub — 보너스 5.

미션 §5 요구: `PUBLISH <channel> <message>`, `SUBSCRIBE <channel>` 로 채널 기반 메시징을 구현하고,
"구현한 연결 리스트를 메시지 큐(구독자별 버퍼)로 재활용"한다.

구조
----
- `HashMap(channel → DoublyLinkedList(Subscription))` — 채널마다 구독자 목록.
- `Subscription.buffer` 는 `DoublyLinkedList` — 구독자별 메시지 큐(FIFO).
  발행 시 `insert_back`, 소비 시 `remove_front` 이므로 둘 다 O(1) 이다.
- 구독자에게는 `subscriber-1`, `subscriber-2` … 처럼 번호를 붙인다(내장 dict 없이 카운터만 증가).

Redis 의 실제 Pub/Sub 은 소켓으로 밀어 주지만, 이 미션은 네트워크를 구현하지 않으므로
"버퍼에 쌓아 두고 확인"하는 모델로 바꿨다(브로커가 큐를 들고 있는 형태). 이 차이는
README 의 한계 절에 적는다.

`dict`/`set`/`collections` 는 사용하지 않는다.
"""

from .hashmap import HashMap
from .linked_list import DoublyLinkedList


class Subscription:
    """구독 하나. 구독자별 메시지 버퍼(이중 연결 리스트)를 들고 있다."""

    __slots__ = ("subscriber_id", "channel", "buffer", "delivered")

    def __init__(self, subscriber_id, channel):
        self.subscriber_id = subscriber_id
        self.channel = channel
        #: 이 구독자에게 온 메시지 큐 (FIFO).
        self.buffer = DoublyLinkedList()
        #: 지금까지 받은 메시지 수.
        self.delivered = 0

    def __repr__(self):
        return f"Subscription({self.subscriber_id!r} <- {self.channel!r}, pending={self.buffer.size()})"


class PubSubBroker:
    """채널 → 구독자 목록을 관리하는 브로커."""

    def __init__(self):
        self._channels = HashMap()
        self._issued = 0

    # ── 구독 ────────────────────────────────────────────────────────────────
    def subscribe(self, channel):
        """채널을 구독하는 새 구독자를 만들고 돌려준다."""
        subscriptions = self._channels.get(channel)
        if subscriptions is None:
            subscriptions = DoublyLinkedList()
            self._channels.put(channel, subscriptions)
        self._issued += 1
        subscription = Subscription(f"subscriber-{self._issued}", channel)
        subscriptions.insert_back(subscription)
        return subscription

    def subscribe_many(self, channel, count):
        """같은 채널을 `count` 명 구독한다(시연용). 만든 구독자 id 목록을 돌려준다."""
        created = []
        counter = 0
        while counter < count:
            created.append(self.subscribe(channel).subscriber_id)
            counter += 1
        return created

    # ── 발행 ────────────────────────────────────────────────────────────────
    def publish(self, channel, message):
        """채널의 모든 구독자 버퍼에 메시지를 넣고, 전달된 구독자 수를 돌려준다."""
        subscriptions = self._channels.get(channel)
        if subscriptions is None:
            return 0
        delivered = 0
        for subscription in subscriptions:
            subscription.buffer.insert_back(message)
            subscription.delivered += 1
            delivered += 1
        return delivered

    def publish_many(self, channel, messages):
        """여러 메시지를 차례로 발행하고, 발행마다 전달된 구독자 수를 모아 돌려준다."""
        counts = []
        for message in messages:
            counts.append(self.publish(channel, message))
        return counts

    # ── 조회 ────────────────────────────────────────────────────────────────
    def channel_names(self):
        """구독자가 하나라도 있는 채널 이름 목록."""
        return self._channels.keys()

    def subscriber_count(self, channel):
        """채널의 구독자 수(없는 채널이면 0)."""
        subscriptions = self._channels.get(channel)
        if subscriptions is None:
            return 0
        return subscriptions.size()

    def total_subscriptions(self):
        """지금까지 발급한 구독자 수(누적)."""
        return self._issued

    def pending(self, channel):
        """채널 구독자별 대기 메시지를 `(구독자 id, 메시지)` 목록으로 돌려준다(비우지 않음)."""
        collected = []
        subscriptions = self._channels.get(channel)
        if subscriptions is None:
            return collected
        for subscription in subscriptions:
            for message in subscription.buffer:
                collected.append((subscription.subscriber_id, message))
        return collected

    def drain(self, channel):
        """채널 구독자별 대기 메시지를 꺼내 비운다(queue 로 재활용하는 지점)."""
        collected = []
        subscriptions = self._channels.get(channel)
        if subscriptions is None:
            return collected
        for subscription in subscriptions:
            while not subscription.buffer.is_empty():
                collected.append((subscription.subscriber_id, subscription.buffer.remove_front()))
        return collected

    def __repr__(self):
        return f"PubSubBroker(channels={self.channel_names()!r}, issued={self._issued})"
