# RTM — 요구사항 추적성 매트릭스 (B5-1 CLI Mini Redis)

> **미션**: 정보를 엄청 빠르게 찾아주는 작은 저장소 만들기 (자료구조와 알고리즘)
> **검증 기준**: `python3 test/verify_b5_1.py` → 100/100 ALL PASS (2026-12-17 실측)
> **방법론**: 린 에이전틱 개발 방법론 · ADR-008(교차 감사) · ADR-015(보너스 필수화) · ADR-018(산출물 주도 설계)
> **근거 문서**: `docs/MISSION.md`(미션 원문), `docs/ORDER_SHEET.md`(DoD 13대)

상태 표기: ✅ 검증 통과 · 📄 문서 산출물 · 🔁 자동 생성

---

## 1. 필수 요구사항 (미션 §4)

### 1-1. 기본 자료구조 (미션 §4-1)

| ID | 요구사항 (미션 근거) | 구현 위치 | 검증 방법(채점기 블록) | 상태 |
|---|---|---|---|---|
| R-01 | 노드 구조 `prev`/`next`/`data` (§4-1) | `miniredis/linked_list.py` `Node` | 블록 2 — 노드 조작 | ✅ |
| R-02 | `insert_front`/`insert_back`/`remove_front`/`remove_back`/`remove_node`/`move_to_front` (§4-1) | `DoublyLinkedList` | 블록 2 — 4개 항목 | ✅ |
| R-03 | 여섯 연산이 모두 O(1) (§4-1) | 포인터만 조작 | 블록 2 — 메서드 내부 반복문 0건(AST) | ✅ |
| R-04 | `put`/`get`/`remove`/`contains`/`keys`/`size` (§4-1) | `miniredis/hashmap.py` | 블록 3 — 3개 항목 | ✅ |
| R-05 | 해시 함수 직접 설계 (§4-1) | `HashMap.hash_key`(FNV-1a 32bit 변형) | 블록 3 — 결정성·분산 | ✅ |
| R-06 | 체이닝 충돌 해결, 이중 연결 리스트 재사용 권장 (§4-1) | 버킷 = `DoublyLinkedList` | 블록 3 — 같은 버킷 체인 길이 2 | ✅ |
| R-07 | 로드 팩터 0.75 초과 시 버킷 2배 확장 (§4-1) | `HashMap._rehash` | 블록 3 — 버킷 4→8, 재해싱 1회 | ✅ |
| R-08 | `push`/`pop`/`peek`/`size` + `_heapify_up`/`_heapify_down` (§4-1) | `miniredis/minheap.py` | 블록 4 — 4개 항목 | ✅ |
| R-09 | `(expire_at, key)` 요소 지원 (§4-1) | `MinHeap.push/pop`(튜플 비교) | 블록 4 — 튜플 순서 | ✅ |

### 1-2. String 명령과 공통 규칙 (미션 §4-2)

| ID | 요구사항 (미션 근거) | 구현 위치 | 검증 방법 | 상태 |
|---|---|---|---|---|
| R-10 | 키 명령 실행 전 만료 선확인, 만료 키 삭제 후 없는 키로 처리 (§4-2) | `MiniRedis._purge_if_expired` | 블록 5 — 만료 시나리오 | ✅ |
| R-11 | 출력 형식 `OK`/`(nil)`/`(integer) N`/`(error) ...` (§4-2) | `miniredis/cli.py` | 블록 5·8 | ✅ |
| R-12 | `SET` 성공 시 `OK`, 덮어쓰기 시 기존 TTL 초기화 (§4-2) | `MiniRedis.set` | 블록 5 — TTL 초기화 | ✅ |
| R-13 | `SET` 시 LRU 추적 갱신 (§4-2) | `MiniRedis.set`(`move_to_front`) | 블록 6 — LRU 순서 | ✅ |
| R-14 | `GET` 없음/만료 시 `(nil)`, 존재 시 `"value"` (§4-2) | `MiniRedis.get` | 블록 5 — 2개 항목 | ✅ |
| R-15 | `GET` 이 **반환 성공 시에만** LRU 갱신 (§4-2) | `MiniRedis.get` | 블록 5 — 실패 시 불변 | ✅ |
| R-16 | `DEL` 성공 1/없음 0, 데이터·TTL·LRU 동시 제거 (§4-2) | `MiniRedis.delete`/`_remove_key` | 블록 5 — DEL 1/0 | ✅ |
| R-17 | `EXISTS` 1/0 (§4-2) | `MiniRedis.exists` | 블록 5 | ✅ |
| R-18 | `DBSIZE` 만료 정리 반영 (§4-2) | `MiniRedis.dbsize`(`_purge_due`) | 블록 5·7 | ✅ |
| R-19 | `KEYS` 배열 출력, 비면 `(empty array)` (§4-2) | `MiniRedis.keys`, `format_bulk_array` | 블록 5 — 2개 항목 | ✅ |

### 1-3. 메모리 관리 + LRU (미션 §4-3)

| ID | 요구사항 (미션 근거) | 구현 위치 | 검증 방법 | 상태 |
|---|---|---|---|---|
| R-20 | `CONFIG SET maxmemory bytes`, 0 이상 정수, 0=무제한 (§4-3) | `MiniRedis.config_set_maxmemory` | 블록 6 — OK/정수 오류(블록 8) | ✅ |
| R-21 | `INFO memory` 3항목(used_memory/maxmemory/evicted_keys) (§4-3) | `MiniRedis.info_memory` | 블록 6 — 형식 | ✅ |
| R-22 | `used_memory = Σ(len(utf8(key))+len(utf8(value)))`, 오버헤드 제외 (§4-3) | `MiniRedis.used_memory` | 블록 6 — 한글 6글자 18바이트 | ✅ |
| R-23 | maxmemory 초과 시 LRU 부터 제거, `evicted_keys` 누적 (§4-3) | `MiniRedis._evict_until_fit` | 블록 6 — 순서·누적 | ✅ |
| R-24 | 단일 엔트리 초과 시 저장하지 않고 OOM (§4-3) | `MiniRedis.set`(entry_size 검사) | 블록 6 — 저장 안 함 확인 | ✅ |
| R-25 | 미션 §8 예시 재현(30/11+9+13 → 22, evicted 1) (§8) | 위 조합 | 블록 6 — 수치 일치 | ✅ |

### 1-4. TTL (미션 §4-4)

| ID | 요구사항 (미션 근거) | 구현 위치 | 검증 방법 | 상태 |
|---|---|---|---|---|
| R-26 | `EXPIRE` 키 없음 0 (§4-4) | `MiniRedis.expire` | 블록 7 | ✅ |
| R-27 | `EXPIRE seconds <= 0` 즉시 삭제 후 1 (§4-4) | `MiniRedis.expire` | 블록 7 — 0/음수 | ✅ |
| R-28 | `EXPIRE` 정상 1 (§4-4) | `MiniRedis.expire` | 블록 7 | ✅ |
| R-29 | `TTL` 없음 -2 / 만료 없음 -1 / 남은 초 N (§4-4) | `MiniRedis.ttl`, `MiniRedis._now_ns` | 블록 7 — 3개 항목 | ✅ |
| R-30 | 힙으로 가장 이른 만료를 빠르게 찾기, lazy deletion 허용 (§4-4) | `_expiry`(MinHeap) + `_purge_due` | 블록 7 — 낡은 엔트리 무시 | ✅ |

### 1-5. CLI·에러 (미션 §4-5)

| ID | 요구사항 (미션 근거) | 구현 위치 | 검증 방법 | 상태 |
|---|---|---|---|---|
| R-31 | 프롬프트 `mini-redis> ` (§4-5) | `cli.PROMPT` | 블록 8 | ✅ |
| R-32 | 입력 → 파싱 → 실행 → 출력 반복 (§4-5) | `cli.run_repl` | 블록 8 — 서브프로세스 실행 | ✅ |
| R-33 | `exit`/`quit` 종료 (§4-5) | `cli.execute` | 블록 8 — 종료 코드 0 | ✅ |
| R-34 | 큰따옴표 값 지원 (`"Alice"`, `"Hello World"`) (§4-5) | `cli.tokenize` | 블록 8 — 공백 값 | ✅ |
| R-35 | `(error) ERR unknown command '<cmd>'` (§4-5) | `cli.ERROR_UNKNOWN_COMMAND` | 블록 8 — 글자 일치 | ✅ |
| R-36 | `(error) ERR wrong number of arguments for '<cmd>' command` (§4-5) | `cli.ERROR_WRONG_ARITY` | 블록 8 | ✅ |
| R-37 | `(error) ERR value is not an integer or out of range` (§4-5) | `cli.ERROR_NOT_INTEGER` | 블록 8 — CONFIG/EXPIRE | ✅ |
| R-38 | `(error) OOM command not allowed when used_memory > 'maxmemory'` (§4-5) | `cli.ERROR_OUT_OF_MEMORY` | 블록 8 | ✅ |

## 2. 보너스 요구사항 (미션 §5)

| ID | 요구사항 | 구현 위치 | 검증 방법 | 상태 |
|---|---|---|---|---|
| B-01 | 동적 배열 `append/get/set/remove` + capacity 2배 (§5) | `miniredis/dynamic_array.py` | 블록 9 — capacity 2→4 | ✅ |
| B-02 | 해시맵 버킷·힙 내부 배열에 배열 확장 적용 (§5) | `HashMap._make_buckets`, `MinHeap._items` | 블록 3·4(간접) | ✅ |
| B-03 | 스택/큐/덱 조사·문서화 (`STACK_QUEUE_DEQUE.md`) (§5) | `docs/bonus/STACK_QUEUE_DEQUE.md` 📄 | 블록 9 — 문서 존재·복잡도 | ✅ |
| B-04 | 이진 트리 + 전위/중위/후위/레벨 순회 (§5) | `miniredis/binary_tree.py` | 블록 9 — 7노드 4순회 일치 | ✅ |
| B-05 | BST 삽입/탐색/삭제 + 중위 정렬 결과 (§5) | `miniredis/bst.py` | 블록 9 — 삭제 후 inorder | ✅ |
| B-06 | `PUBLISH`/`SUBSCRIBE` 채널 메시징 (§5) | `miniredis/pubsub.py`, `cli.py` | 블록 9 — 전달 수·CLI | ✅ |
| B-07 | 연결 리스트를 구독자별 메시지 큐로 재활용 (§5) | `Subscription.buffer` | 블록 9 — `pending`/`drain` | ✅ |

## 3. 제약·품질 요구 (미션 §7)

| ID | 요구사항 | 구현/검증 | 상태 |
|---|---|---|---|
| Q-01 | `dict` 리터럴/호출/컴프리헨션 0건 | AST 검사(블록 1) | ✅ |
| Q-02 | `set` 리터럴/호출/컴프리헨션 0건 | AST 검사(블록 1) | ✅ |
| Q-03 | `collections` import 0건 | AST 검사(블록 1) | ✅ |
| Q-04 | 각 자료구조 독립 모듈 분리 | 9개 모듈(블록 1) | ✅ |
| Q-05 | 핵심 클래스·함수 docstring/주석 | 블록 1 — 모듈·클래스 docstring | ✅ |
| Q-06 | 네트워크 통신 미구현 | `engine`/`cli` 에 `socket`·`urllib` 없음 | ✅ |
| Q-07 | 데이터 영속성 미구현 | 프로세스 메모리만 사용 | ✅ |
| Q-08 | 복잡 자료형(List/Set/Sorted Set) 미구현 | String 명령만 제공 | ✅ |
| Q-09 | 동시성 미구현 | 단일 스레드 REPL | ✅ |
| Q-10 | `PYTHONPATH` 없이 `python3 main.py` 실행 | `main.py` 경로 보정 | 블록 1 ✅ |

## 4. 확장 명령 (미션 범위 밖, README 명시)

| ID | 항목 | 구현 | 비고 |
|---|---|---|---|
| X-01 | `PUBSUB CHANNELS/NUMSUB/QUEUE/DRAIN` | `cli.execute` | Pub/Sub 상태 확인용 |
| X-02 | `SORTEDKEYS` | `MiniRedis.sorted_keys`(BST) | 보너스 4 를 CLI 에서 확인 |
| X-03 | `HELP` | `cli.HELP_LINES` | 명령 목록 |
| X-04 | 닫히지 않은 따옴표 → `ERR Protocol error: unbalanced quotes in request` | `cli.tokenize` | 미션에 문구 규정 없음 |
| X-05 | `CONFIG SET` 외 파라미터/서브커맨드 → `ERR Unsupported CONFIG parameter: '<param>'` | `cli.execute`(CONFIG 분기) | 미션은 `maxmemory` 만 규정 |
| X-06 | `INFO` 다른 섹션 → `ERR unsupported INFO section '<section>'` | `cli.execute`(INFO 분기) | 미션은 `INFO memory` 만 규정 |
| X-07 | 알 수 없는 `PUBSUB` 서브커맨드 → `ERR unknown subcommand '<sub>' for PUBSUB` | `cli.execute`(PUBSUB 분기) | 확장 명령 내부 규칙 |

## 5. 검증 인프라 (자체 기준)

| ID | 요구사항 | 구현/검증 | 상태 |
|---|---|---|---|
| V-01 | 정적 분석으로 금지 자료형 0건 강제 | `verify_b5_1.py` 블록 1(AST) | ✅ |
| V-02 | 기능 요구 전수 자동 채점(100점) | `verify_b5_1.py` 블록 2~9 | ✅ |
| V-03 | 채점기가 자기 주장에 의존하지 않음 | CLI `subprocess` 실행 + 모듈 import 관측 | ✅ |
| V-04 | TTL 을 시간 비의존으로 판정 | `FakeClock` 주입 | ✅ |
| V-05 | 원샷 시연 러너 exit 0 | `demo.sh` 6단계 + 자체 채점 | ✅ |
| V-06 | 이종 모델 적대적 교차 심사 | `docs/AUDIT_REPORT.md` | 📄 |
| V-07 | API 키 평문 0건 | 키 접두사 검색(`CONTRIBUTING.md` §4 명령) → 0건 | ✅ |

---

## 6. 변경 이력
| 날짜 | 내용 |
|---|---|
| 2026-12-17 | 최초 작성. 미션 §2~§8 요구를 R-01~R-38, B-01~B-07, Q-01~Q-10, X-01~X-04, V-01~V-07 로 번호화 |
