"""동적 배열(Dynamic Array) — 보너스 1.

미션 §5 "동적 배열 직접 구현" 요구를 만족하는 모듈이다. `append`/`get`/`set`/`remove` 와
capacity 2배 확장 로직을 담고, 이 저장소의 **해시맵 버킷 테이블**과 **최소 힙 내부 배열**의
공통 기반이 된다.

설계 메모
---------
- 원소 저장에는 파이썬 `list` 를 **고정 길이 버퍼**로만 쓴다(미션 §7 이 허용한 "고정 길이/인덱스 접근").
  실제 크기(`_size`)와 버퍼 크기(`_capacity`)를 분리해, 확장은 직접 `_resize` 로 수행한다.
  따라서 `list.append` 같은 내장 컬렉션의 확장 동작에 기대지 않는다.
- 확장은 "가득 찼을 때 2배" 한 가지 규칙만 둔다(상각 O(1) append).
- `dict`/`set`/`collections` 는 사용하지 않는다.
"""


class DynamicArray:
    """capacity 2배 확장을 직접 구현한 배열.

    >>> array = DynamicArray(2)
    >>> array.capacity()
    2
    >>> array.append("a"), array.append("b")
    (None, None)
    >>> array.capacity()
    4
    """

    #: 인자 없이 만들 때의 초기 버퍼 크기.
    DEFAULT_CAPACITY = 4

    def __init__(self, capacity=None):
        if capacity is None or capacity < 1:
            capacity = DynamicArray.DEFAULT_CAPACITY
        #: 원소를 담는 고정 길이 버퍼(초기에는 None 으로 채운다).
        self._items = [None] * capacity
        #: 실제 원소 수.
        self._size = 0
        #: 버퍼 칸 수(2의 거듭제곱으로 2배씩 커진다).
        self._capacity = capacity

    # ── 조회 ────────────────────────────────────────────────────────────────
    def size(self):
        """현재 원소 수를 돌려준다."""
        return self._size

    def capacity(self):
        """현재 버퍼 칸 수를 돌려준다."""
        return self._capacity

    def is_empty(self):
        """원소가 없으면 True."""
        return self._size == 0

    def get(self, index):
        """`index` 위치의 원소를 돌려준다. 음수 인덱스는 뒤에서부터 센다."""
        return self._items[self._normalize(index)]

    def set(self, index, value):
        """`index` 위치의 원소를 `value` 로 바꾼다."""
        self._items[self._normalize(index)] = value

    # ── 변경 ────────────────────────────────────────────────────────────────
    def append(self, value):
        """맨 뒤에 원소를 추가한다. 가득 차 있으면 capacity 를 2배로 늘린다."""
        if self._size == self._capacity:
            self._resize(self._capacity * 2)
        self._items[self._size] = value
        self._size += 1

    def pop(self):
        """맨 뒤 원소를 꺼내 돌려준다(비었으면 IndexError)."""
        if self._size == 0:
            raise IndexError("pop from empty DynamicArray")
        last_index = self._size - 1
        value = self._items[last_index]
        self._items[last_index] = None
        self._size = last_index
        return value

    def remove(self, index):
        """`index` 원소를 지우고 뒤 원소를 한 칸씩 당긴다. 지운 값을 돌려준다(O(n))."""
        position = self._normalize(index)
        removed = self._items[position]
        cursor = position
        while cursor < self._size - 1:
            self._items[cursor] = self._items[cursor + 1]
            cursor += 1
        self._items[self._size - 1] = None
        self._size -= 1
        return removed

    def index_of(self, value):
        """값이 처음 나오는 위치를 돌려준다(없으면 -1)."""
        cursor = 0
        while cursor < self._size:
            if self._items[cursor] == value:
                return cursor
            cursor += 1
        return -1

    def clear(self):
        """모든 원소를 비운다(버퍼 크기는 유지)."""
        self._items = [None] * self._capacity
        self._size = 0

    # ── 내부 도우미 ─────────────────────────────────────────────────────────
    def _normalize(self, index):
        """음수 인덱스를 양수로 바꾸고 범위를 검사한다."""
        position = index
        if position < 0:
            position += self._size
        if position < 0 or position >= self._size:
            raise IndexError(f"DynamicArray index out of range: {index}")
        return position

    def _resize(self, new_capacity):
        """버퍼를 `new_capacity` 칸으로 옮기고 원소를 복사한다(확장의 실체)."""
        if new_capacity < 1:
            new_capacity = 1
        new_items = [None] * new_capacity
        cursor = 0
        while cursor < self._size:
            new_items[cursor] = self._items[cursor]
            cursor += 1
        self._items = new_items
        self._capacity = new_capacity

    # ── 파이썬 연동 ─────────────────────────────────────────────────────────
    def to_list(self):
        """원소를 파이썬 list 로 복사해 돌려준다(디버깅·검증용)."""
        copied = []
        cursor = 0
        while cursor < self._size:
            copied.append(self._items[cursor])
            cursor += 1
        return copied

    def __len__(self):
        return self._size

    def __iter__(self):
        cursor = 0
        while cursor < self._size:
            yield self._items[cursor]
            cursor += 1

    def __getitem__(self, index):
        return self.get(index)

    def __setitem__(self, index, value):
        self.set(index, value)

    def __repr__(self):
        return f"DynamicArray(size={self._size}, capacity={self._capacity}, items={self.to_list()!r})"
