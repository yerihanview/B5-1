"""최소 힙(Min Heap) — TTL 만료 시간 관리용.

미션 §4-1 요구: `push`, `pop`, `peek`, `size`, `_heapify_up`, `_heapify_down`,
그리고 `(expire_at, key)` 형태의 요소를 다룰 수 있어야 한다.

왜 힙인가
---------
TTL 이 걸린 키가 수만 개일 때 "가장 빨리 만료되는 키"를 찾으려고 전체를 훑으면 O(n) 이다.
최소 힙은 루트가 항상 최솟값이므로 삽입·삭제 **O(log n)**, 최솟값 확인 **O(1)** 로 끝난다.
`(expire_at, key)` 튜플은 파이썬 튜플 비교(앞 원소 우선, 동률이면 뒤 원소)를 그대로 쓰므로,
만료 시각이 같아도 키 순서로 결정적(deterministic)인 순서가 만들어진다.

내부 배열은 보너스 1의 `DynamicArray` 를 쓴다(배열 확장 개념 적용).
`dict`/`set`/`collections` 와 표준 `heapq` 는 사용하지 않는다.
"""

from .dynamic_array import DynamicArray


class MinHeap:
    """배열 기반 최소 힙.

    >>> heap = MinHeap()
    >>> heap.push((5, "b")), heap.push((1, "a")), heap.push((3, "c"))
    (None, None, None)
    >>> heap.peek()
    (1, 'a')
    >>> heap.pop()
    (1, 'a')
    """

    def __init__(self):
        self._items = DynamicArray()

    # ── 조회 ────────────────────────────────────────────────────────────────
    def size(self):
        """힙에 담긴 요소 수."""
        return self._items.size()

    def is_empty(self):
        """비었으면 True."""
        return self._items.is_empty()

    def peek(self):
        """최솟값을 꺼내지 않고 본다(비었으면 None)."""
        if self._items.is_empty():
            return None
        return self._items.get(0)

    # ── 삽입·삭제 ───────────────────────────────────────────────────────────
    def push(self, item):
        """요소를 넣고 위로 올리며 자리를 찾는다. O(log n)."""
        self._items.append(item)
        self._heapify_up(self._items.size() - 1)

    def pop(self):
        """최솟값을 꺼낸다. O(log n). 비었으면 IndexError."""
        if self._items.is_empty():
            raise IndexError("pop from empty MinHeap")
        top = self._items.get(0)
        last = self._items.pop()
        if not self._items.is_empty():
            self._items.set(0, last)
            self._heapify_down(0)
        return top

    # ── 힙 성질 복구 ────────────────────────────────────────────────────────
    def _heapify_up(self, index):
        """`index` 요소를 부모와 비교하며 위로 올린다."""
        cursor = index
        while cursor > 0:
            parent = (cursor - 1) // 2
            if not self._less(self._items.get(cursor), self._items.get(parent)):
                break
            self._swap(cursor, parent)
            cursor = parent

    def _heapify_down(self, index):
        """`index` 요소를 자식과 비교하며 아래로 내린다."""
        cursor = index
        count = self._items.size()
        while True:
            left = cursor * 2 + 1
            right = cursor * 2 + 2
            smallest = cursor
            if left < count and self._less(self._items.get(left), self._items.get(smallest)):
                smallest = left
            if right < count and self._less(self._items.get(right), self._items.get(smallest)):
                smallest = right
            if smallest == cursor:
                break
            self._swap(cursor, smallest)
            cursor = smallest

    @staticmethod
    def _less(left, right):
        """두 요소의 대소 비교. `(expire_at, key)` 튜플이면 튜플 비교가 그대로 쓰인다."""
        return left < right

    def _swap(self, first, second):
        """배열의 두 칸을 맞바꾼다."""
        left_value = self._items.get(first)
        right_value = self._items.get(second)
        self._items.set(first, right_value)
        self._items.set(second, left_value)

    # ── 관측용 ──────────────────────────────────────────────────────────────
    def depth(self):
        """힙의 층수(루트만 있으면 1, 비었으면 0) — 완전 이진 트리 관점 확인용."""
        count = self._items.size()
        levels = 0
        covered = 0
        while covered < count:
            levels += 1
            covered = covered * 2 + 1
        return levels

    def to_list(self):
        """내부 배열을 복사해 돌려준다(힙 성질 검증용)."""
        return self._items.to_list()

    def __len__(self):
        return self._items.size()

    def __repr__(self):
        return f"MinHeap(size={self._items.size()}, items={self.to_list()!r})"
