"""이중 연결 리스트(Doubly Linked List).

미션 §4-1 요구: 노드가 `prev`/`next`/`data` 를 갖고, 여섯 연산이 **모두 O(1)** 이어야 한다.

이 모듈은 세 곳에서 재사용된다.
1. **LRU 추적** — 키를 담은 노드를 O(1) 로 떼어 맨 앞으로 옮긴다(`move_to_front`).
2. **해시맵 체이닝** — 버킷마다 이 리스트 하나를 두고, 충돌 엔트리를 O(1) 삽입/삭제한다.
3. **Pub/Sub 구독자 버퍼·트리 순회 스택/큐** — `insert_back`+`remove_front`(큐),
   `insert_front`+`remove_front`(스택)로 그대로 쓴다.

`dict`/`set`/`collections` 는 사용하지 않는다.
"""


class Node:
    """연결 포인터와 데이터를 보관하고 소속 리스트를 추적한다."""

    __slots__ = ("prev", "next", "data", "_owner")

    def __init__(self, data):
        self.prev = None
        self.next = None
        self.data = data
        self._owner = None

    def __repr__(self):
        return f"Node({self.data!r})"


class DoublyLinkedList:
    """head/tail 포인터와 크기를 들고 있는 이중 연결 리스트.

    여섯 개의 핵심 연산은 인덱스를 찾지 않고 포인터만 바꾸므로 모두 O(1) 이다.
    """

    def __init__(self):
        self._head = None
        self._tail = None
        self._size = 0

    # ── 조회 ────────────────────────────────────────────────────────────────
    def size(self):
        """노드 수를 돌려준다."""
        return self._size

    def is_empty(self):
        """노드가 없으면 True."""
        return self._size == 0

    @property
    def head(self):
        """가장 앞 노드(없으면 None)."""
        return self._head

    @property
    def tail(self):
        """가장 뒤 노드(없으면 None)."""
        return self._tail

    def front(self):
        """맨 앞 데이터를 돌려준다(비었으면 IndexError)."""
        if self._head is None:
            raise IndexError("front from empty DoublyLinkedList")
        return self._head.data

    def back(self):
        """맨 뒤 데이터를 돌려준다(비었으면 IndexError)."""
        if self._tail is None:
            raise IndexError("back from empty DoublyLinkedList")
        return self._tail.data

    # ── O(1) 핵심 연산 ──────────────────────────────────────────────────────
    def insert_front(self, data):
        """맨 앞에 데이터를 넣고 그 노드를 돌려준다. O(1)."""
        node = Node(data)
        node._owner = self
        node.next = self._head
        if self._head is not None:
            self._head.prev = node
        else:
            self._tail = node
        self._head = node
        self._size += 1
        return node

    def insert_back(self, data):
        """맨 뒤에 데이터를 넣고 그 노드를 돌려준다. O(1)."""
        node = Node(data)
        node._owner = self
        node.prev = self._tail
        if self._tail is not None:
            self._tail.next = node
        else:
            self._head = node
        self._tail = node
        self._size += 1
        return node

    def remove_front(self):
        """맨 앞 데이터를 꺼낸다. O(1)."""
        if self._head is None:
            raise IndexError("remove_front from empty DoublyLinkedList")
        return self.remove_node(self._head)

    def remove_back(self):
        """맨 뒤 데이터를 꺼낸다. O(1)."""
        if self._tail is None:
            raise IndexError("remove_back from empty DoublyLinkedList")
        return self.remove_node(self._tail)

    def remove_node(self, node):
        """주어진 노드를 리스트에서 떼어 내고 그 데이터를 돌려준다. O(1)."""
        if not isinstance(node, Node) or node._owner is not self:
            raise ValueError("node does not belong to this list")
        if node.prev is not None:
            node.prev.next = node.next
        else:
            # 떼어 낼 노드가 head 였다.
            self._head = node.next
        if node.next is not None:
            node.next.prev = node.prev
        else:
            # 떼어 낼 노드가 tail 이었다.
            self._tail = node.prev
        node.prev = None
        node.next = None
        node._owner = None
        self._size -= 1
        return node.data

    def move_to_front(self, node):
        """이미 리스트에 있는 노드를 맨 앞으로 옮긴다. O(1)."""
        if not isinstance(node, Node) or node._owner is not self:
            raise ValueError("node does not belong to this list")
        if node is self._head:
            return node
        # 1) 현재 위치에서 떼어 낸다(크기는 그대로 두기 위해 직접 포인터만 고친다).
        if node.prev is not None:
            node.prev.next = node.next
        if node.next is not None:
            node.next.prev = node.prev
        else:
            self._tail = node.prev
        # 2) 맨 앞에 다시 연결한다.
        node.prev = None
        node.next = self._head
        if self._head is not None:
            self._head.prev = node
        self._head = node
        if self._tail is None:
            self._tail = node
        return node

    # ── 보조 연산 ───────────────────────────────────────────────────────────
    def find(self, data):
        """데이터가 같은 첫 노드를 돌려준다(없으면 None). O(n)."""
        cursor = self._head
        while cursor is not None:
            if cursor.data == data:
                return cursor
            cursor = cursor.next
        return None

    def to_list(self):
        """앞에서 뒤로 데이터를 모아 파이썬 list 로 돌려준다. O(n)."""
        collected = []
        cursor = self._head
        while cursor is not None:
            collected.append(cursor.data)
            cursor = cursor.next
        return collected

    def __len__(self):
        return self._size

    def __iter__(self):
        cursor = self._head
        while cursor is not None:
            yield cursor.data
            cursor = cursor.next

    def __repr__(self):
        return f"DoublyLinkedList(size={self._size}, items={self.to_list()!r})"
