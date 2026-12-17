"""이진 트리와 순회 알고리즘 — 보너스 3.

미션 §5 요구: 이진 트리를 구현하고 **전위/중위/후위/레벨 순회**를 구현한다.
"힙이 완전 이진 트리를 배열로 표현한다"는 관점을 단단히 하는 것이 목적이므로,
`insert_level_order` 로 **완전 이진 트리**를 만들고, 레벨 순회는 오른쪽 이웃부터 채워지는
배열 표현(힙 내부 배열)과 같은 순서가 된다.

구현 노트
---------
- 순회는 재귀 대신 **직접 구현한 이중 연결 리스트를 스택/큐로** 쓴다.
  (스택: `insert_front`+`remove_front`, 큐: `insert_back`+`remove_front`)
  재귀 깊이 제한이 없고, 보너스 2의 스택/큐 문서와 코드가 그대로 연결된다.
- `dict`/`set`/`collections` 는 사용하지 않는다.
"""

from .linked_list import DoublyLinkedList


class TreeNode:
    """이진 트리 노드: 값 + 왼쪽/오른쪽 자식."""

    __slots__ = ("data", "left", "right")

    def __init__(self, data):
        self.data = data
        self.left = None
        self.right = None

    def __repr__(self):
        return f"TreeNode({self.data!r})"


class BinaryTree:
    """완전 이진 트리 형태로 값을 채우는 이진 트리.

    >>> tree = BinaryTree()
    >>> [tree.insert_level_order(value) for value in ("A", "B", "C")]
    [0, 1, 2]
    >>> tree.level_order()
    ['A', 'B', 'C']
    >>> tree.preorder(), tree.inorder(), tree.postorder()
    (['A', 'B', 'C'], ['B', 'A', 'C'], ['B', 'C', 'A'])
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
        """노드가 없으면 True."""
        return self._size == 0

    # ── 삽입 ────────────────────────────────────────────────────────────────
    def insert_level_order(self, data):
        """레벨 순서(위→아래, 왼→오른쪽)로 첫 빈 자리에 값을 넣는다. 넣은 위치(0부터)를 돌려준다."""
        node = TreeNode(data)
        if self._root is None:
            self._root = node
            self._size = 1
            return 0
        queue = DoublyLinkedList()
        queue.insert_back(self._root)
        position = 0
        while not queue.is_empty():
            current = queue.remove_front()
            position += 1
            if current.left is None:
                current.left = node
                self._size += 1
                return position
            queue.insert_back(current.left)
            position += 1
            if current.right is None:
                current.right = node
                self._size += 1
                return position
            queue.insert_back(current.right)
        raise RuntimeError("완전 이진 트리 삽입에 실패했습니다")

    # ── 순회 ────────────────────────────────────────────────────────────────
    def preorder(self):
        """전위 순회(루트 → 왼쪽 → 오른쪽)."""
        visited = []
        if self._root is None:
            return visited
        stack = DoublyLinkedList()
        stack.insert_front(self._root)
        while not stack.is_empty():
            current = stack.remove_front()
            visited.append(current.data)
            # 스택이므로 오른쪽을 먼저 넣어야 왼쪽이 먼저 나온다.
            if current.right is not None:
                stack.insert_front(current.right)
            if current.left is not None:
                stack.insert_front(current.left)
        return visited

    def inorder(self):
        """중위 순회(왼쪽 → 루트 → 오른쪽)."""
        visited = []
        stack = DoublyLinkedList()
        current = self._root
        while current is not None or not stack.is_empty():
            while current is not None:
                stack.insert_front(current)
                current = current.left
            current = stack.remove_front()
            visited.append(current.data)
            current = current.right
        return visited

    def postorder(self):
        """후위 순회(왼쪽 → 오른쪽 → 루트)."""
        visited = []
        if self._root is None:
            return visited
        stack = DoublyLinkedList()
        stack.insert_front(self._root)
        while not stack.is_empty():
            current = stack.remove_front()
            visited.append(current.data)
            if current.left is not None:
                stack.insert_front(current.left)
            if current.right is not None:
                stack.insert_front(current.right)
        # 위 결과는 (루트 → 오른쪽 → 왼쪽)이므로 뒤집으면 후위 순회가 된다.
        reversed_order = []
        cursor = len(visited) - 1
        while cursor >= 0:
            reversed_order.append(visited[cursor])
            cursor -= 1
        return reversed_order

    def level_order(self):
        """레벨 순회(위 → 아래, 왼 → 오른쪽). 힙 내부 배열의 순서와 같다."""
        visited = []
        if self._root is None:
            return visited
        queue = DoublyLinkedList()
        queue.insert_back(self._root)
        while not queue.is_empty():
            current = queue.remove_front()
            visited.append(current.data)
            if current.left is not None:
                queue.insert_back(current.left)
            if current.right is not None:
                queue.insert_back(current.right)
        return visited

    # ── 구조 정보 ───────────────────────────────────────────────────────────
    def height(self):
        """트리 높이(루트만 있으면 1, 비었으면 0)."""
        if self._root is None:
            return 0
        queue = DoublyLinkedList()
        queue.insert_back(self._root)
        height = 0
        while not queue.is_empty():
            level_size = queue.size()
            height += 1
            counter = 0
            while counter < level_size:
                current = queue.remove_front()
                if current.left is not None:
                    queue.insert_back(current.left)
                if current.right is not None:
                    queue.insert_back(current.right)
                counter += 1
        return height

    def count_nodes(self):
        """레벨 순회로 노드 수를 센다(힙 배열 길이와 대조할 때 쓴다)."""
        return len(self.level_order())
