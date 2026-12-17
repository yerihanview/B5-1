# B5-1 · CLI Mini Redis — 정보를 엄청 빠르게 찾아주는 작은 저장소

> Redis 의 핵심을 **내장 `dict`/`set`/`collections` 없이** 직접 구현한 CLI 기반 Mini Redis 입니다.
> 이중 연결 리스트 · 체이닝 해시맵 · 최소 힙 · 동적 배열을 밑바닥부터 만들고, 그 위에
> String 명령 6종, 메모리 제한과 LRU 자동 제거, 힙 기반 TTL, Pub/Sub 을 얹었습니다.
> 보너스 5종(동적 배열, 스택/큐/덱 문서, 이진 트리, BST, Pub/Sub)을 모두 포함합니다.

---

## 1. 미션 정보

### 1-1. 미션 요약
- **분야**: AI/SW 기초 · **구분**: 자료구조와 알고리즘 · **학습시간**: 80시간 · **필수/선택**: 필수
- **과제명**: 정보를 엄청 빠르게 찾아주는 작은 저장소 만들기 (B5-1)
- **주요 내용**: 키-값 저장소를 CLI REPL 로 제공하고, 저장·조회·삭제·존재 확인·크기·목록 조회,
  최대 메모리 제한과 LRU 자동 제거, 만료 시간(TTL)을 힙으로 관리한다.

### 1-2. 미션의 학습 목표
1. **해시맵**: 직접 설계한 해시 함수와 체이닝 충돌 해결을 코드로 설명할 수 있다.
2. **O(1) LRU**: 이중 연결 리스트와 해시맵을 조합하면 왜 O(1) 추적이 되는지 설명할 수 있다.
3. **힙과 TTL**: 가장 이른 만료를 O(1) 로 찾고 삽입·삭제를 O(log n) 으로 유지하는 이유를 설명할 수 있다.
4. **메모리 제한 흐름**: `SET` → `used_memory` 갱신 → LRU 제거 → `evicted_keys` 누적의 전체 흐름을 설명할 수 있다.

### 1-3. 개발 환경 및 제약
- **언어/런타임**: Python 3.8+ (검증 환경 Python 3.12.16), 표준 라이브러리만 사용
- **실행**: `python3 main.py` (`PYTHONPATH` 설정 불필요 — `main.py` 가 스스로 경로를 보정)
- **금지**: `dict` 리터럴/`dict()`/dict 컴프리헨션, `set` 리터럴/`set()`/set 컴프리헨션,
  `import collections`/`from collections import ...`. `test/verify_b5_1.py` 가 AST 로 0건을 강제한다.
- **허용**: `list` 는 고정 길이 버퍼·인덱스 접근에만 사용(동적 배열 내부, 해시맵 버킷 배열, 힙 내부 배열)
- **범위 제외**: 네트워크 통신, 데이터 영속성, Redis 복잡 자료형(List/Set/Sorted Set), 동시성

---

## 2. 수행 결과

### 2-1. 산출물 목록
| 구분 | 파일 경로 | 설명 |
|---|---|---|
| **진입점** | [`main.py`](main.py) | REPL 실행 엔트리 포인트 |
| **동적 배열** | [`miniredis/dynamic_array.py`](miniredis/dynamic_array.py) | `append/get/set/remove`, capacity 2배 확장 (보너스 1) |
| **이중 연결 리스트** | [`miniredis/linked_list.py`](miniredis/linked_list.py) | `Node(prev·next·data)`, 여섯 O(1) 연산 |
| **체이닝 해시맵** | [`miniredis/hashmap.py`](miniredis/hashmap.py) | FNV-1a 변형 해시, 체이닝, 로드 팩터 0.75 → 버킷 2배 |
| **최소 힙** | [`miniredis/minheap.py`](miniredis/minheap.py) | `(expire_at, key)` 엔트리, `_heapify_up/_heapify_down` |
| **이진 트리** | [`miniredis/binary_tree.py`](miniredis/binary_tree.py) | 전위/중위/후위/레벨 순회 (보너스 3) |
| **이진 탐색 트리** | [`miniredis/bst.py`](miniredis/bst.py) | 삽입/탐색/삭제 3케이스 + 중위 정렬 (보너스 4) |
| **Pub/Sub** | [`miniredis/pubsub.py`](miniredis/pubsub.py) | 채널 → 구독자 목록, 구독자별 리스트 큐 (보너스 5) |
| **엔진** | [`miniredis/engine.py`](miniredis/engine.py) | 저장소·메모리·LRU·TTL 조립 |
| **CLI** | [`miniredis/cli.py`](miniredis/cli.py) | 직접 구현한 인용부호 파서, 디스패치, Redis 스타일 출력 |
| **검증기** | [`test/verify_b5_1.py`](test/verify_b5_1.py) | AST 정적 분석 + 9블록 100점 무인 채점 |
| **시연 러너** | [`demo.sh`](demo.sh) | 6단계 Enter 진행 시연 (`--non-interactive` 지원) |
| **문서** | [`docs/`](docs/) | 미션 원문·지시서·RTM·제출서·매니페스트·시연·감사·보너스 문서 |
| **파이프라인** | [`pipeline/`](pipeline/) | 코디세이 API 초안 생성·이종 모델 교차 심사(키는 환경변수) |

### 2-2. 리포지토리 폴더 구조
```text
B5-1/
├── main.py                        # 진입점 (python3 main.py)
├── README.md                      # 본 문서
├── CONTRIBUTING.md                # 저장소 운영·검증 규칙
├── demo.sh                        # 6단계 시연 러너
├── miniredis/                     # 🧰 구현 패키지
│   ├── __init__.py                # 공개 심볼
│   ├── dynamic_array.py           # 동적 배열 (버킷·힙 내부 배열)
│   ├── linked_list.py             # 이중 연결 리스트 (LRU·체인·큐·스택)
│   ├── hashmap.py                 # 체이닝 해시맵
│   ├── minheap.py                 # 최소 힙 (TTL 만료)
│   ├── binary_tree.py             # 이진 트리 + 4순회
│   ├── bst.py                     # 이진 탐색 트리
│   ├── pubsub.py                  # Pub/Sub 브로커
│   ├── engine.py                  # 메모리·LRU·TTL 엔진
│   └── cli.py                     # 파서·디스패치·출력
├── test/
│   ├── verify_b5_1.py             # 100점 무인 채점기
│   └── INTERNAL_TEST_REPORT.md    # 내부 검증·초안 결함 보정 기록
├── pipeline/
│   ├── generate.py                # 무인 초안 생성(키는 환경변수)
│   ├── cross_audit.py             # 이종 모델 적대적 교차 심사
│   ├── build_manifest.py          # PROJECT_MANIFEST.json 생성
│   ├── drafts/                    # 생성 초안(커밋 제외)
│   └── runs/*.json                # 호출 메타데이터(키 제외)
└── docs/
    ├── MISSION.md                 # 미션 원문(텍스트)
    ├── ORDER_SHEET.md             # 내부 작업 지시서 (DoD 13대)
    ├── RTM.md                     # 요구사항 추적 매트릭스
    ├── SUBMISSION.md              # 제출 서약·산출물 링크
    ├── PROJECT_MANIFEST.json      # 산출물 해시·검증 이력
    ├── DEMO_SCENARIO.md           # 자동/수동 시연 절차
    ├── AUDIT_REPORT.md            # 이종 모델 적대적 교차 심사 기록
    ├── audit/                     # 심사 원문
    └── bonus/STACK_QUEUE_DEQUE.md  # 스택/큐/덱 문서 (보너스 2)
```

### 2-3. 명령 요약
| 명령 | 동작 | 출력 |
|---|---|---|
| `SET key value` | 저장(기존 TTL 초기화, LRU MRU) | `OK` / `(error) OOM ...` |
| `GET key` | 조회(성공 시에만 LRU 갱신) | `"value"` / `(nil)` |
| `DEL key` | 데이터·TTL·LRU 동시 삭제 | `(integer) 1` / `(integer) 0` |
| `EXISTS key` | 존재 확인 | `(integer) 1` / `(integer) 0` |
| `DBSIZE` | 키 수(만료 정리 반영) | `(integer) N` |
| `KEYS` | 키 목록 | `1. "key"` … / `(empty array)` |
| `CONFIG SET maxmemory N` | 메모리 제한(0=무제한) | `OK` / 정수 오류 |
| `INFO memory` | `used_memory`/`maxmemory`/`evicted_keys` | 3줄 |
| `EXPIRE key seconds` | 만료 설정(0 이하 즉시 삭제) | `(integer) 0` / `(integer) 1` |
| `TTL key` | 남은 초 | `(integer) N` / `-1` / `-2` |
| `PUBLISH channel message` | 채널 발행 | `(integer) N`(전달 구독자 수) |
| `SUBSCRIBE channel` | 채널 구독 | `(integer) N`(그 채널 구독자 수) |
| `PUBSUB CHANNELS｜NUMSUB ch｜QUEUE ch｜DRAIN ch` | Pub/Sub 조회 | 배열/정수 |
| `SORTEDKEYS` | BST 중위 순회로 키 오름차순 | 배열 |
| `HELP` · `EXIT`/`QUIT` | 도움말 · 종료 | — |

> `PUBSUB`, `SORTEDKEYS`, `HELP` 는 **미션에 없는 확장 명령**입니다(보너스 구조를 CLI 에서 확인하기 위한 것).
> 미션 요구 명령의 출력 형식은 건드리지 않았습니다.

---

## 3. 개발 과정에서 추가로 결정한 사항

1. **해시 함수는 FNV-1a 32bit 변형을 직접 구현했다.**
   바이트마다 `xor` 후 소수(16777619)를 곱하고 32bit 로 마스킹한 뒤, 상위 비트를 하위로 섞는다.
   UTF-8 바이트 기준이라 한글 키도 고르게 퍼진다. `hash_key("abc") = 440922956`(고정값, 플랫폼 독립).
2. **해시맵 버킷 배열도 동적 배열이다.**
   버킷을 `DynamicArray` 로 두어 "capacity 2배 확장" 개념이 해시맵·힙 양쪽에 그대로 적용된다.
   실제로 3개 삽입 시 버킷 4개(로드 팩터 0.75), 4번째에서 8개로 늘고 재해싱 1회가 일어난다.
3. **LRU 는 "리스트 + 노드 인덱스 해시맵" 두 겹이다.**
   키만 리스트에 두면 접근할 때마다 O(n) 탐색이 필요하다. `HashMap(키 → 노드)` 를 함께 두어
   `move_to_front(node)` 를 O(1) 로 만든다.
4. **TTL 은 힙 + 지연 삭제(lazy deletion).**
   `SET` 덮어쓰기나 `DEL` 로 TTL 이 사라져도 힙에는 낡은 엔트리가 남는다. 힙에서 꺼낼 때
   `현재 TTL == 꺼낸 만료 시각` 일 때만 실제 삭제한다. 힙 크기가 유효 TTL 수의 두 배에 64를 더한 값을 넘으면 현재 TTL로 힙을 재구성한다.
5. **TTL 은 남은 시간의 올림(ceil)으로 통일했다.**
   `EXPIRE key 30` 직후 `TTL` 은 `(integer) 30`, 10초 뒤에는 `(integer) 20` 이다.
   단조 시계의 정수 나노초로 마감 시각과 남은 시간을 계산한다.
   미션 §8 예시의 `(integer) 2` 는 `EXPIRE 3` 후 1초 가까이 지난 시점의 값으로, 올림 규칙과 모순되지 않는다.
6. **시계를 주입할 수 있게 만들었다(`MiniRedis(clock=...)`).**
   TTL 은 시간에 의존하므로 실시간 테스트는 불안정하다. 채점기는 가짜 시계를 넣어
   만료 전후를 결정적으로 판정한다(`test/verify_b5_1.py` 블록 7).
7. **정수 파싱을 엄격하게 만들었다.**
   `int()` 는 `+5`, ` 5 `, `1_000` 을 받아 주지만 Redis 는 거부한다. ASCII 숫자와 선택적 `-` 만
   허용하고 64bit 범위를 넘으면 `value is not an integer or out of range` 로 처리한다.
8. **`KEYS` 순서는 요구하지 않으므로 버킷 순회 순서를 그대로 쓴다.**
   정렬이 필요할 때를 위해 보너스 4의 BST 를 이용한 `SORTEDKEYS` 확장을 두었다.
9. **Pub/Sub 은 네트워크 대신 버퍼 모델로 바꿨다.**
   미션은 네트워크를 금지하므로, `SUBSCRIBE` 는 구독자(`subscriber-N`)를 만들고 `PUBLISH` 는
   그 구독자의 리스트 큐에 메시지를 넣는다. `PUBSUB QUEUE`/`DRAIN` 으로 확인·소비한다.

### 3-1. 한계 (Limitations)
1. **`INFO memory` 는 3줄만 출력한다.** 미션 최소 요구(used_memory/maxmemory/evicted_keys)에 맞춘 것으로,
   실제 Redis 의 섹션 헤더·다른 지표는 넣지 않았다.
2. **`CONFIG SET maxmemory` 는 다음 `SET` 부터 적용된다.** 현재 사용량이 새 한도를 넘어도 즉시 제거하지 않는다
   (미션 §4-3 의 "SET 이후 초과하면 제거" 규칙을 따른 결과).
3. **`KEYS` 는 패턴 매칭을 지원하지 않는다.** 미션 §2 가 명시적으로 제외했다.
4. **Pub/Sub 은 소켓 푸시가 아니라 버퍼 적재다.** 위 설계 결정 9 참조.
5. **해시맵 최악의 경우는 O(n) 이다.** 모든 키가 한 버킷에 몰리면 체인을 훑는다(로드 팩터로 완화).
6. **영속성이 없다.** 프로세스가 끝나면 데이터가 사라진다(미션 §7 요구).
7. **`used_memory()` 는 호출할 때마다 전체 키를 합산한다(O(n)).** 정확성을 우선한 선택이다.
   `SET` 한 번이 키 수에 비례해 느려지므로, 수십만 키 규모라면 누적 변수로 바꿔야 한다
   (대신 갱신 누락 위험이 생긴다).
8. **`_purge_due()` 를 `SET`/`DBSIZE`/`KEYS`/`INFO` 마다 호출한다.** 만료 정리를 미루지 않아
   결과가 항상 일관되지만, 힙 크기만큼의 확인 비용이 붙는다(지연 삭제 엔트리는 버린다).

---

## 4. 미션 목표 충족 매트릭스
| 미션 요구 | 세부 요구 | 구현 | 검증 증거 |
|---|---|---|---|
| 이중 연결 리스트 | `prev`/`next`/`data`, 여섯 연산 O(1) | `miniredis/linked_list.py` | 채점 블록 2(값·순서 + 반복문 0건 AST) |
| 체이닝 해시맵 | `put/get/remove/contains/keys/size`, 직접 해시, 체이닝, 0.75→2배 | `miniredis/hashmap.py` | 블록 3(충돌 체인 길이 2, 버킷 4→8) |
| 최소 힙 | `push/pop/peek/size`, `_heapify_up/down`, `(expire_at,key)` | `miniredis/minheap.py` | 블록 4(정렬 순서·힙 성질·튜플 비교) |
| String 6종 | SET/GET/DEL/EXISTS/DBSIZE/KEYS, Redis 스타일 | `engine.py`, `cli.py` | 블록 5(출력 형식 8항목) |
| 만료 선확인 | 만료 키 삭제 후 없는 키로 처리, GET 은 성공 시에만 LRU | `engine._purge_if_expired` | 블록 5(만료 시나리오·LRU 불변) |
| 메모리 관리 | `CONFIG SET maxmemory`, `INFO memory`, used_memory 공식 | `engine.config_set_maxmemory`, `info_memory` | 블록 6(미션 §8 수치 22/30/1) |
| LRU 자동 제거 | 초과 시 tail 부터 제거, `evicted_keys` 누적, 단일 초과 OOM | `engine._evict_until_fit`, `set` | 블록 6(순서·OOM·누적) |
| TTL 관리 | `EXPIRE`/`TTL`, -1/-2, 0 이하 즉시 삭제, 힙 기반 | `engine.expire/ttl`, `minheap` | 블록 7(가짜 시계로 결정적 판정) |
| CLI·에러 | 프롬프트, exit/quit, 따옴표 값, 표준 에러 4종 | `cli.py`, `main.py` | 블록 8(문구 글자 단위 일치) |
| 보너스 1 | 동적 배열 + capacity 2배 | `dynamic_array.py` | 블록 9(capacity 2→4) |
| 보너스 2 | 스택/큐/덱 문서화 | `docs/bonus/STACK_QUEUE_DEQUE.md` | 블록 9(문서 존재·복잡도 표) |
| 보너스 3 | 이진 트리 + 4순회 | `binary_tree.py` | 블록 9(전위/중위/후위/레벨 7노드 일치) |
| 보너스 4 | BST 삽입/탐색/삭제 + 중위 정렬 | `bst.py` | 블록 9(삭제 후 inorder) |
| 보너스 5 | `PUBLISH`/`SUBSCRIBE`, 리스트 큐 재활용 | `pubsub.py`, `cli.py` | 블록 9(전달 수 2, CLI 출력) |
| 제약 | dict/set/collections 금지, 모듈 분리, docstring | 전체 | 블록 1(AST 0건·모듈 분리·docstring) |

---

## 5. 실행 방법

### 5-1. REPL 실행
```bash
python3 main.py
```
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
mini-redis> EXPIRE user:2 3
(integer) 1
mini-redis> TTL user:2
(integer) 3
mini-redis> exit
```
> 마지막 `TTL` 값이 예시의 `2` 대신 `3` 인 것은 올림(ceil) 규칙을 택했기 때문이다(3.1 항목 5).
> 1초 뒤에 조회하면 `(integer) 2` 가 된다. 위 출력은 실제 실행 결과다.

### 5-2. 단계별 시연 (Enter 로 진행)
```bash
bash demo.sh                     # 단계마다 Enter 를 눌러 진행(6단계)
bash demo.sh --non-interactive   # 무인 실행(CI·검증용)
```
Step 1 자료구조 → Step 2 String 6종 → Step 3 메모리·LRU → Step 4 TTL(실제 2.2초 대기)
→ Step 5 보너스 5종 → Step 6 자체 채점.

### 5-3. 자체 검증 (100점 무인 채점)
```bash
python3 test/verify_b5_1.py
# TOTAL 100/100 — ALL PASS   (exit 0)
```
9블록 구성: ① 산출물·정적 규칙(15) ② 이중 연결 리스트(10) ③ 체이닝 해시맵(12) ④ 최소 힙(8)
⑤ String 명령 6종(15) ⑥ 메모리·LRU(15) ⑦ TTL(10) ⑧ CLI·에러 표준(8) ⑨ 보너스 5종(7).

---

## 6. 검증·감사 상태
- **자체 채점**: `python3 test/verify_b5_1.py` → **100/100 ALL PASS**
- **시연**: `bash demo.sh --non-interactive` → **exit 0**
- **정적 규칙**: `dict`/`set`/`collections` AST **0건**, 외부 라이브러리 **0건**
- **API 키**: 키 접두사 문자열 검색 → **0건** (명령은 `CONTRIBUTING.md` §4)
- **이종 모델 교차 심사**: [`docs/AUDIT_REPORT.md`](docs/AUDIT_REPORT.md) 참조

---

## 7. 외부 문서 링크
- **요구사항 추적**: [`docs/RTM.md`](docs/RTM.md) — 미션 요구 ↔ 구현 ↔ 검증 1:1 대응
- **시연 절차**: [`docs/DEMO_SCENARIO.md`](docs/DEMO_SCENARIO.md) — 자동·수동 시연 가이드
- **교차 심사**: [`docs/AUDIT_REPORT.md`](docs/AUDIT_REPORT.md) — 다른 모델의 적대적 심사 기록
- **보너스 2 문서**: [`docs/bonus/STACK_QUEUE_DEQUE.md`](docs/bonus/STACK_QUEUE_DEQUE.md)
- **내부 검증 기록**: [`test/INTERNAL_TEST_REPORT.md`](test/INTERNAL_TEST_REPORT.md)
