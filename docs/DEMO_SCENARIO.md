# B5-1 시연 시나리오 (DEMO SCENARIO)

> 평가자가 `bash demo.sh` 한 줄로 6단계를 따라가거나, 터미널에서 직접 명령을 입력해
> 요구 기능을 확인하는 절차다. 각 단계에 **무엇을 확인하는가(검증 포인트)** 를 적었다.
> 모든 출력은 실제 실행 결과이며, 값이 실행 시점에 따라 달라지는 곳은 그 사실을 밝힌다.

- 실행 환경: Python 3.8+ (검증 환경 3.12.16), 표준 라이브러리만 사용
- 대화형 시연 시간은 명령별 설명 속도에 따라 달라진다.

---

## 1. 자동 시연 (권장)

```bash
bash demo.sh                     # Enter로 단계 및 CLI 명령별 진행
bash demo.sh --non-interactive   # 무인 실행(CI·자동 검증)
```

`demo.sh`는 단계 사이와 각 CLI 명령 전에 Enter 입력을 기다린다. 실제 CLI의 `execute(engine, command)`와 `PROMPT`를 사용해 `mini-redis> 명령` 및 반환된 응답을 출력한다. 같은 명령 묶음에서는 하나의 MiniRedis를 유지하며, 독립 시나리오를 시작할 때는 새 세션임을 표시한다. 자료구조 직접 시연은 Python 출력으로 구분한다. `--non-interactive`에서는 입력 대기 없이 진행한다. TTL의 EXPIRE 2 및 첫 TTL 조회는 시간 경과에 따른 오해를 막기 위해 연속 실행한다. 마지막 단계는 `test/verify_b5_1.py`의 실제 채점 결과를 표시한다.

| 단계 | 내용 | 검증 포인트 |
|---|---|---|
| Step 1 | 이중 연결 리스트 · 체이닝 해시맵 · 최소 힙 | 여섯 연산 O(1), 충돌 체인 길이 2, 버킷 4→8 확장, 힙 pop 오름차순 |
| Step 2 | String 명령 6종 및 표준 오류 | `OK`/`"value"`/`(integer) N`/`(nil)`, KEYS `1. "key"` 형식 |
| Step 3 | 메모리 + LRU (미션 §8 예시) | `used_memory:22` / `maxmemory:30` / `evicted_keys:1`, `GET user:1` → `(nil)` |
| Step 4 | TTL (실제 2.2초 대기) | `TTL` 남은 초, 만료 후 `(nil)`·`-2`, 만료 없음 `-1` |
| Step 5 | 보너스 5종 및 Pub/Sub DRAIN | 동적 배열 capacity 2배, 트리 4순회, BST 중위 정렬, Pub/Sub 전달 수 |
| Step 6 | 자체 채점 | `TOTAL 100/100 — ALL PASS` |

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
