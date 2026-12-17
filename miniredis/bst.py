"""이진 탐색 트리(BST) — 보너스 4.

미션 §5 요구: BST 삽입/탐색/삭제와 **중위 순회 정렬 결과**를 구현한다.
"추후 키 정렬/범위 조회 같은 확장 기능의 기반"이 되므로, 이 저장소에서는
`SORTEDKEYS` 확장 명령이 현재 키 목록으로 BST 를 만들어 중위 순회 결과를 출력한다.

삭제는 세 경우를 모두 다룬다.
1. 자식이 없음 → 부모의 링크를 끊는다.
2. 자식이 하나 → 그 자식으로 대체한다.
3. 자식이 둘 → 오른쪽 서브트리의 최솟값(후보자·successor) 키/값을 복사하고, 후보자 노드를 지운다.

탐색·삽입·삭제는 반복문으로 구현해 정렬된 키를 연속 삽입해도 재귀 깊이에 걸리지 않는다.
`dict`/`set`/`collections` 는 사용하지 않는다.
"""


from .linked_list import DoublyLinkedList


class BSTNode:
    """BST 노드: 키 + 값(선택) + 왼쪽/오른쪽 자식."""

    __slots__ = ("key", "value", "left", "right")

    def __init__(self, key, value=None):
        self.key = key
        self.value = value
        self.left = None
        self.right = None

    def __repr__(self):
        return f"BSTNode({self.key!r})"


class BST:
    """이진 탐색 트리.

    >>> tree = BST()
    >>> [tree.insert(key) for key in ("m", "c", "x", "a")]
    [True, True, True, True]
    >>> tree.inorder_keys()
    ['a', 'c', 'm', 'x']
    >>> tree.search("c"), tree.search("z")
    ('c', None)
    >>> tree.delete("m"), tree.inorder_keys()
    (True, ['a', 'c', 'x'])
    """

    def __init__(self):
        self._root = None
        self._size = 0

    @property
    def root(self):
        """루트 노드(없으면 None)."""
        return self._root

    def size(self):
        """노드 수."""
        return self._size

    def is_empty(self):
        """비었으면 True."""
        return self._root is None

    # ── 삽입·탐색 ───────────────────────────────────────────────────────────
    def insert(self, key, value=None):
        """키를 넣는다. 새 키면 True, 이미 있으면 값을 갱신하고 False."""
        if self._root is None:
            self._root = BSTNode(key, value)
            self._size = 1
            return True
        current = self._root
        while True:
            if key == current.key:
                current.value = value
                return False
            if key < current.key:
                if current.left is None:
                    current.left = BSTNode(key, value)
                    self._size += 1
                    return True
                current = current.left
            else:
                if current.right is None:
                    current.right = BSTNode(key, value)
                    self._size += 1
                    return True
                current = current.right

    def search(self, key):
        """키에 대응하는 값을 돌려준다(없으면 None)."""
        current = self._root
        while current is not None:
            if key == current.key:
                return current.value
            current = current.left if key < current.key else current.right
        return None

    def contains(self, key):
        """키가 있으면 True."""
        current = self._root
        while current is not None:
            if key == current.key:
                return True
            current = current.left if key < current.key else current.right
        return False

    # ── 삭제 ────────────────────────────────────────────────────────────────
    def delete(self, key):
        """키를 지운다. 지웠으면 True(자식 0·1·2개 세 경우 모두 처리)."""
        parent = None
        current = self._root
        while current is not None and current.key != key:
            parent = current
            current = current.left if key < current.key else current.right
        if current is None:
            return False
        self._size -= 1
        if current.left is not None and current.right is not None:
            # 경우 3: 자식이 둘 — 오른쪽 서브트리의 최솟값을 끌어올린다.
            successor_parent = current
            successor = current.right
            while successor.left is not None:
                successor_parent = successor
                successor = successor.left
            current.key = successor.key
            current.value = successor.value
            if successor_parent.left is successor:
                successor_parent.left = successor.right
            else:
                successor_parent.right = successor.right
            return True
        # 경우 1·2: 자식이 없거나 하나 — 그 자식으로 대체한다.
        child = current.left if current.left is not None else current.right
        if parent is None:
            self._root = child
        elif parent.left is current:
            parent.left = child
        else:
            parent.right = child
        return True

    # ── 순회·정보 ───────────────────────────────────────────────────────────
    def inorder_keys(self):
        """중위 순회한 키 목록(= 오름차순)."""
        ordered = []
        stack = DoublyLinkedList()
        current = self._root
        while current is not None or not stack.is_empty():
            while current is not None:
                stack.insert_front(current)
                current = current.left
            current = stack.remove_front()
            ordered.append(current.key)
            current = current.right
        return ordered

    def min_key(self):
        """가장 작은 키(비었으면 None)."""
        if self._root is None:
            return None
        current = self._root
        while current.left is not None:
            current = current.left
        return current.key

    def max_key(self):
        """가장 큰 키(비었으면 None)."""
        if self._root is None:
            return None
        current = self._root
        while current.right is not None:
            current = current.right
        return current.key

    def height(self):
        """트리 높이(루트만 있으면 1, 비었으면 0)."""
        if self._root is None:
            return 0
        queue = DoublyLinkedList()
        queue.insert_back(self._root)
        height = 0
        while not queue.is_empty():
            height += 1
            for _ in range(queue.size()):
                node = queue.remove_front()
                if node.left is not None:
                    queue.insert_back(node.left)
                if node.right is not None:
                    queue.insert_back(node.right)
        return height
