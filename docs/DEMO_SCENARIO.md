# B5-1 시연 시나리오

## 1. 연속 CLI 시연 (권장)

```bash
bash demo.sh
bash demo.sh --non-interactive
```

하나의 MiniRedis 인스턴스를 시작부터 종료까지 유지한다. Enter마다 실제 CLI의 execute()를 호출하고 mini-redis> 명령 및 응답을 출력한다. 그 아래의 내부 상태는 시연 전용 출력이며 CLI 명세의 일부가 아니다. 관측은 엔진의 GET/KEYS 등 상태를 변경할 수 있는 명령을 호출하지 않고 실제 자료구조를 읽는다.

| 단계 | 실행 흐름 | 관측 및 설명 |
|---|---|---|
| 1 | SET a, SET b, GET a, EXISTS, DBSIZE | 빈 저장소에서 키-값 저장, 조회, 해시 버킷 |
| 2 | SET e, SET c, KEYS, GET e | a/e 충돌, 4번째 삽입에서 버킷 4→8, 리해싱 |
| 3 | GET a, EXISTS b, DEL c, DEL c, GET ghost | LRU 갱신 조건, 삭제, 메모리 변화 |
| 4 | maxmemory 15, SET d, INFO memory, GET b, OOM, maxmemory 0 | b 자동 제거, 15바이트 유지, 제거 횟수 1 |
| 5 | SET session, EXPIRE session 5, EXPIRE a 2, TTL, 시간 전진, GET a, TTL, SET session, 시간 전진, DBSIZE | 최소 힙, TTL map, 만료 및 낡은 항목 정리 |
| 6 | SET user:10/user:2/user:1, KEYS, SORTEDKEYS | 해시 순서와 BST 중위 순회 비교 |
| 7 | SUBSCRIBE, PUBLISH, PUBSUB 조회 및 DRAIN | 구독자별 FIFO 큐 및 전달 수 |
| 8 | HELLO, GET, CONFIG SET maxmemory abc, exit | 오류 표준 및 종료 (OOM은 4단계) |

모든 단계에서 키-값, 키 수, LRU 순서, 메모리 정보를 표시한다. 단계별로 실제 해시 체인, TTL map/힙 배열, 구독자별 큐를 추가 표시한다. 데이터 표시 순서는 가독성을 위해 정렬한 것이며 실제 KEYS 순서와 다를 수 있다.

TTL은 설명 시간에 영향을 받지 않도록 엔진의 clock 주입 기능을 사용한다. 시연 시계는 0초에서 시작하여 지정된 단계에서만 전진한다. 이는 Redis 명령이 아니며 실제 TTL 로직 자체는 그대로 실행된다. 실제 시간 경과 검증은 아래 수동 시연 또는 자동 검증을 사용한다.

자료구조 단독 시연과 자동 채점은 본 시연과 분리한다. 다음 수동 예시는 독립적으로 실행할 때의 예시이며 연속 시연의 데이터 상태와는 다르다.

---

## 2. 수동 시연 (터미널 직접 입력)

```bash
python3 main.py
```

### 2-1. 자료구조 확인 (REPL 밖, Python 셸)

```bash
python3 - <<'PY'
from miniredis.linked_list import DoublyLinkedList
from miniredis.hashmap import HashMap
from miniredis.minheap import MinHeap

listed = DoublyLinkedList()
listed.insert_back("b"); listed.insert_front("a"); listed.insert_back("c")
listed.move_to_front(listed.head.next)
print("list:", listed.to_list())                 # ['b', 'a', 'c']

table = HashMap(4)
for i in range(4):
    table.put(f"k{i}", i)
print("buckets:", table.bucket_count(), "rehash:", table.rehash_count())   # 8 1

heap = MinHeap()
for v in (5, 3, 8, 1):
    heap.push(v)
print("heap:", [heap.pop() for _ in range(4)])   # [1, 3, 5, 8]
PY
```
- **검증 포인트**: `move_to_front` 가 노드 포인터로 O(1) 이동하는지, 4번째 삽입에서 버킷이 2배가 되는지,
  힙이 항상 최솟값을 먼저 꺼내는지.

### 2-2. String 명령 6종

```text
mini-redis> SET user:1 "Alice"
OK
mini-redis> SET user:2 Bob
OK
mini-redis> GET user:1
"Alice"
mini-redis> GET user:9
(nil)
mini-redis> EXISTS user:1
(integer) 1
mini-redis> DBSIZE
(integer) 2
mini-redis> KEYS
1. "user:2"
2. "user:1"
mini-redis> DEL user:2
(integer) 1
mini-redis> DEL user:2
(integer) 0
```
- **검증 포인트**: 따옴표 값과 공백 값이 모두 저장되는지, 없는 키가 `(nil)` 인지, `KEYS` 순서는
  요구하지 않으므로 실행마다 달라도 정상인지(여기서는 버킷 순회 순서).

### 2-3. 메모리 관리와 LRU (미션 §8 예시 재현)

```text
mini-redis> CONFIG SET maxmemory 30
OK
mini-redis> SET user:1 "Alice"
OK
mini-redis> SET user:2 "Bob"
OK
mini-redis> SET user:3 "Charlie"
OK
mini-redis> GET user:1
(nil)
mini-redis> INFO memory
used_memory:22
maxmemory:30
evicted_keys:1
mini-redis> KEYS
1. "user:2"
2. "user:3"
```
- **검증 포인트**는 세 번째 SET의 메모리 변화다. SET 직전 **20바이트**(`user:1` 11 + `user:2` 9) → `user:3` 13바이트 반영 직후 **33바이트** → 한도 30을 넘겨 LRU 꼬리의 `user:1` 11바이트 퇴거 → **22바이트**, `evicted_keys` **0 → 1**. 33바이트는 SET 내부의 중간값이며, 완료 후 `INFO memory`에는 22바이트가 표시된다.

```text
mini-redis> CONFIG SET maxmemory 5
OK
mini-redis> SET huge-key huge-value
(error) OOM command not allowed when used_memory > 'maxmemory'
mini-redis> INFO memory
used_memory:0
maxmemory:5
evicted_keys:0
```
- **검증 포인트**: 단일 엔트리가 한도를 넘으면 저장하지 않고 OOM 인지(`used_memory:0`).

### 2-4. TTL

```text
mini-redis> SET session token
OK
mini-redis> EXPIRE session 2
(integer) 1
mini-redis> TTL session
(integer) 2
(2.2초 대기)
mini-redis> GET session
(nil)
mini-redis> TTL session
(integer) -2
mini-redis> SET permanent value
OK
mini-redis> TTL permanent
(integer) -1
mini-redis> EXPIRE ghost 10
(integer) 0
```
- **검증 포인트**: TTL 은 올림(ceil)이라 `EXPIRE 2` 직후 `2`, 만료 뒤에는 `-2`,
  만료 설정이 없는 키는 `-1`, 없는 키에 `EXPIRE` 하면 `0`.
- 참고: `SET` 이 기존 키를 덮어쓰면 TTL 이 사라진다(`SET session token2` → `TTL session` = `-1`).

### 2-5. Pub/Sub (보너스 5)

```text
mini-redis> SUBSCRIBE news
(integer) 1
mini-redis> SUBSCRIBE news
(integer) 2
mini-redis> PUBLISH news "hello subscribers"
(integer) 2
mini-redis> PUBSUB CHANNELS
1. "news"
mini-redis> PUBSUB QUEUE news
1. "subscriber-1 <- hello subscribers"
2. "subscriber-2 <- hello subscribers"
mini-redis> PUBSUB DRAIN news
1. "subscriber-1 <- hello subscribers"
2. "subscriber-2 <- hello subscribers"
mini-redis> PUBLISH no-channel hi
(integer) 0
```
- **검증 포인트**: 구독자별 리스트 큐에 메시지가 FIFO 로 쌓이는지, 구독자가 없는 채널은 `0`.

### 2-6. 보너스 구조 (BST · 이진 트리 · 동적 배열)

```text
mini-redis> SET user:10 x
OK
mini-redis> SET user:2 y
OK
mini-redis> SET user:1 z
OK
mini-redis> KEYS
1. "user:2"
2. "user:1"
3. "user:10"
mini-redis> SORTEDKEYS
1. "user:1"
2. "user:10"
3. "user:2"
```
- **검증 포인트**: `KEYS` 는 버킷 순서(비정렬), `SORTEDKEYS` 는 BST 중위 순회로 사전순 정렬.

```bash
python3 - <<'PY'
from miniredis.binary_tree import BinaryTree
from miniredis.bst import BST
from miniredis.dynamic_array import DynamicArray

tree = BinaryTree()
for value in "ABCDEFG":
    tree.insert_level_order(value)
print(tree.preorder(), tree.inorder())
print(tree.postorder(), tree.level_order())

bst = BST()
for key in ("m", "c", "x", "a", "f"):
    bst.insert(key, key.upper())
bst.delete("m")
print(bst.inorder_keys())

array = DynamicArray(2)
array.append("a"); array.append("b"); array.append("c")
print(array.capacity(), array.to_list())
PY
```
- **검증 포인트**: 전위 `A B D E C F G` / 중위 `D B E A F C G` / 후위 `D E B F G C A` /
  레벨 `A B C D E F G`, BST 삭제 후 `['a', 'c', 'f', 'x']`, 동적 배열 capacity `4`.

### 2-7. 에러 표준

```text
mini-redis> HELLO
(error) ERR unknown command 'HELLO'
mini-redis> GET
(error) ERR wrong number of arguments for 'GET' command
mini-redis> CONFIG SET maxmemory abc
(error) ERR value is not an integer or out of range
mini-redis> SET big 012345678901234567890
(error) OOM command not allowed when used_memory > 'maxmemory'
```
- **검증 포인트**: 네 문구가 미션 §4-5 와 글자 단위로 같은지.
  (마지막은 `CONFIG SET maxmemory 5` 등으로 한도를 먼저 좁혀 두어야 OOM 이 난다.)

### 2-8. 종료

```text
mini-redis> exit
```
`quit` 또는 `Ctrl+D`(EOF) 도 종료 코드 0 으로 끝난다.

---

## 3. 자체 채점

```bash
python3 test/verify_b5_1.py
```

- 9블록 100점. `TOTAL 100/100 — ALL PASS` 이면 종료 코드 0.
- 채점기는 문서의 주장을 믿지 않고 `main.py` 를 서브프로세스로 실행하거나 모듈을 import 해 관측한 값만 쓴다.
- TTL 은 가짜 시계(`FakeClock`)를 주입해 시간 의존 없이 판정한다.
