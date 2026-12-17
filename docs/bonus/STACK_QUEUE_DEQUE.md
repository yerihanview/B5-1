# 스택 · 큐 · 덱 — 개념, 복잡도, 그리고 Mini Redis 에서의 재활용

> 미션 §5 보너스 2 요구 문서다. 스택/큐/덱의 개념과 연산을 정리하고,
> 이 저장소가 **직접 구현한 이중 연결 리스트·동적 배열만으로** 세 구조를 어떻게 만들어 쓰는지
> 실제 코드 위치와 함께 보여 준다.
> `collections.deque`, `dict`, `set` 은 쓰지 않는다(미션 §7).

---

## 1. 한눈에 보기

| 특성 | 스택(Stack) | 큐(Queue) | 덱(Deque, Double-Ended Queue) |
|---|---|---|---|
| 삽입 위치 | 한쪽 끝(top/뒤) | 한쪽 끝(뒤) | **양쪽 끝 모두** |
| 삭제 위치 | 같은 쪽 끝(뒤) | 반대쪽 끝(앞) | **양쪽 끝 모두** |
| 원칙 | LIFO (Last In First Out) | FIFO (First In First Out) | 양방향 |
| 삽입 | O(1) | O(1) | O(1) |
| 삭제 | O(1) | O(1) | O(1) |
| 조회 | O(1) (맨 위) | O(1) (맨 앞) | O(1) (양쪽) |
| 공간 | O(n) | O(n) | O(n) |
| 대표 용도 | 되돌리기, 괄호 검사, DFS | 작업 대기열, BFS, 메시지 버퍼 | LRU, 슬라이딩 윈도우 |

세 구조는 "어디서 넣고 어디서 빼는가"만 다르다. 그래서 **양쪽 끝 삽입·삭제가 모두 O(1)인
이중 연결 리스트 하나**면 스택·큐·덱을 전부 만들 수 있다. 이 저장소가 그렇게 했다.

---

## 2. 스택 (LIFO)

### 2.1 정의와 연산

가장 최근에 넣은 값을 가장 먼저 꺼낸다. 접시를 쌓고 위에서부터 꺼내는 것과 같다.

| 연산 | 하는 일 | 이 저장소의 대응 | 복잡도 |
|---|---|---|---|
| `push(x)` | 맨 위에 넣기 | `DoublyLinkedList.insert_front(x)` | O(1) |
| `pop()` | 맨 위에서 꺼내기 | `DoublyLinkedList.remove_front()` | O(1) |
| `peek()` | 맨 위 보기 | `DoublyLinkedList.front()` | O(1) |
| `is_empty()` / `size()` | 비었는지 / 개수 | `is_empty()` / `size()` | O(1) |

### 2.2 실제 사용처 — 트리 순회 스택

`miniredis/binary_tree.py` 의 전위·중위·후위 순회는 **재귀 대신 이 스택**을 쓴다.
재귀 깊이 제한이 없고, 방문 순서를 코드에 그대로 드러낼 수 있다.

```python
# miniredis/binary_tree.py — preorder 발췌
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
```

### 2.3 확장 아이디어 — 커맨드 히스토리

REPL 에 "직전 명령 다시 실행"을 붙인다면 같은 스택을 그대로 쓸 수 있다.

```python
from miniredis.linked_list import DoublyLinkedList

class CommandHistory:
    """스택으로 구현한 명령 히스토리(확장 예시)."""

    def __init__(self):
        self._stack = DoublyLinkedList()

    def push(self, command):
        self._stack.insert_front(command)

    def pop(self):
        if self._stack.is_empty():
            return None
        return self._stack.remove_front()

    def peek(self):
        if self._stack.is_empty():
            return None
        return self._stack.front()
```

> 이 클래스는 설명용 예시이며 저장소의 공식 산출물 경로에는 넣지 않았다(미션 범위 밖).

---

## 3. 큐 (FIFO)

### 3.1 정의와 연산

먼저 넣은 값을 먼저 꺼낸다. 은행 대기열과 같다. BFS(너비 우선 탐색)의 핵심 도구다.

| 연산 | 하는 일 | 이 저장소의 대응 | 복잡도 |
|---|---|---|---|
| `enqueue(x)` | 맨 뒤에 넣기 | `insert_back(x)` | O(1) |
| `dequeue()` | 맨 앞에서 꺼내기 | `remove_front()` | O(1) |
| `peek()` | 맨 앞 보기 | `front()` | O(1) |
| `is_empty()` / `size()` | 비었는지 / 개수 | `is_empty()` / `size()` | O(1) |

> 파이썬 `list` 로 큐를 만들면 `pop(0)` 이 O(n) 이다(앞을 지우고 전체를 한 칸씩 당김).
> 그래서 이 저장소는 큐가 필요한 모든 곳에서 `DoublyLinkedList` 를 쓴다.

### 3.2 실제 사용처 ① — Pub/Sub 구독자 메시지 버퍼

`miniredis/pubsub.py` 의 `Subscription.buffer` 가 큐다.

```python
# miniredis/pubsub.py — 발행(큐에 넣기)
for subscription in subscriptions:
    subscription.buffer.insert_back(message)   # enqueue, O(1)

# miniredis/pubsub.py — 소비(큐에서 꺼내기)
while not subscription.buffer.is_empty():
    collected.append(subscription.buffer.remove_front())   # dequeue, O(1)
```

구독자마다 버퍼를 따로 두므로, 한 채널에 구독자가 늘어도 서로의 메시지를 섞지 않는다.

### 3.3 실제 사용처 ② — 레벨 순회(BFS)

`miniredis/binary_tree.py` 의 `level_order()` 는 큐로 트리를 층별로 훑는다.
힙 내부 배열의 순서와 정확히 같은 순서가 나온다(완전 이진 트리 = 배열 표현).

```python
queue = DoublyLinkedList()
queue.insert_back(self._root)
while not queue.is_empty():
    current = queue.remove_front()
    visited.append(current.data)
    if current.left is not None:
        queue.insert_back(current.left)
    if current.right is not None:
        queue.insert_back(current.right)
```

### 3.4 실제 사용처 ③ — 해시맵 리해싱

`miniredis/hashmap.py` 의 `_rehash` 는 옛 버킷 체인을 **순서대로 소비**하며 새 버킷에 옮긴다.
체인은 이중 연결 리스트이므로 앞에서부터 꺼내는 이 루프가 곧 큐 소비다.

```python
for entry in old_buckets.get(bucket_index):   # 앞 → 뒤 순회(이터레이터)
    target = self._buckets.get(self._bucket_index(entry.key, new_capacity))
    target.insert_front(entry)
```

---

## 4. 덱 (양방향)

### 4.1 정의와 연산

양쪽 끝에서 넣고 뺄 수 있어 스택과 큐를 모두 흉내 낼 수 있다.

| 연산 | 이 저장소의 대응 | 복잡도 |
|---|---|---|
| `push_front(x)` | `insert_front(x)` | O(1) |
| `push_back(x)` | `insert_back(x)` | O(1) |
| `pop_front()` | `remove_front()` | O(1) |
| `pop_back()` | `remove_back()` | O(1) |
| `peek_front()` / `peek_back()` | `front()` / `back()` | O(1) |
| `move_to_front(node)` | `move_to_front(node)` | O(1) |
| `remove_node(node)` | `remove_node(node)` | O(1) |

`move_to_front`/`remove_node` 는 **노드 포인터를 이미 들고 있을 때** 인덱스 탐색 없이
O(1) 로 끝난다는 점이 덱 이상의 장점이다. LRU 가 정확히 이 성질에 기댄다.

### 4.2 실제 사용처 — LRU 추적 (`miniredis/engine.py`)

```python
# 접근한 키를 MRU(맨 앞)로 올린다 — O(1)
node = self._lru_index.get(key)      # 해시맵: 키 → 노드
self._lru.move_to_front(node)        # 덱: 맨 앞으로 이동

# 메모리 초과 시 가장 오래된 키를 뒤에서 꺼낸다 — O(1)
victim = self._lru.tail.data
self._remove_key(victim)
```

`HashMap(키 → 노드)` 와 `DoublyLinkedList(사용 순서)` 의 조합이 LRU 를 O(1) 로 만든다.
키만 있고 노드 포인터가 없으면 매번 리스트를 훑어야 하므로 O(n) 이 된다.

---

## 5. 같은 리스트, 세 가지 사용법

```python
from miniredis.linked_list import DoublyLinkedList

values = DoublyLinkedList()

# 스택: 뒤에 넣고 뒤에서 뺀다
values.insert_back("a"); values.insert_back("b")
stack_pop = values.remove_back()        # "b"

# 큐: 뒤에 넣고 앞에서 뺀다
values.insert_back("c"); values.insert_back("d")
queue_pop = values.remove_front()       # "a"

# 덱: 양쪽 모두 자유롭게
values.insert_front("front"); values.insert_back("back")
deque_front = values.remove_front()     # "front"
deque_back = values.remove_back()       # "back"
```

---

## 6. 왜 내장 컬렉션을 쓰지 않는가

| 금지 자료형 | 이 저장소의 대체 | 이유 |
|---|---|---|
| `dict` | `HashMap`(체이닝 + `DoublyLinkedList`) | 해시 함수·충돌 해결·리해싱을 직접 구현해야 학습 목표가 성립 |
| `set` | `HashMap`(값 없이 키만 사용) | 존재 확인이 목적이면 해시맵 하나로 충분 |
| `collections.deque` | `DoublyLinkedList` | 양 끝 O(1) 연산을 직접 구현 |
| `list` 로 큐/덱 대체 | `DoublyLinkedList` | `pop(0)`/`insert(0, x)` 가 O(n) 이라 LRU·큐에 부적합 |
| `list` (동적 배열) | `DynamicArray` | capacity 2배 확장 로직을 직접 구현(보너스 1) |

`list` 는 **고정 길이 버퍼·인덱스 접근**에만 쓴다(`DynamicArray` 내부, 해시맵 버킷 배열,
힙 내부 배열). 내장 컬렉션으로 해시맵이나 캐시를 대신하지 않는다.

---

## 7. 복잡도 요약과 실무 감각

| 구조 | 삽입 | 삭제 | 조회 | 이 저장소의 구현 |
|---|---|---|---|---|
| 스택 | O(1) | O(1) | O(1) | `binary_tree` 순회 스택 |
| 큐 | O(1) | O(1) | O(1) | `pubsub` 버퍼, `level_order`, `_rehash` |
| 덱 | O(1) | O(1) | O(1) | `engine` LRU |
| 해시맵 | 평균 O(1) / 최악 O(n) | 평균 O(1) | 평균 O(1) | `hashmap` (체인 길이만큼) |
| 최소 힙 | O(log n) | O(log n) | O(1) (최솟값) | `minheap` TTL 만료 힙 |

- 스택/큐/덱의 O(1) 은 **"원소를 찾지 않는다"**는 전제 위에 성립한다. 값을 넣거나 뺄 위치를
  포인터로 이미 알고 있기 때문이다.
- 반대로 `HashMap` 은 키를 해시해 버킷을 찾고, 그 체인을 훑는다. 체인이 길어지면 O(n) 이 되므로
  로드 팩터 0.75 초과 시 버킷을 2배로 늘려 평균 O(1) 을 유지한다.
- `MinHeap` 은 TTL 만료 시각처럼 **최솟값만 자주 필요할 때** 배열 기반 완전 이진 트리로 O(log n) 을 낸다.
