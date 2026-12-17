# B5-1 Lean MBO Order Sheet (내부 작업 지시서) v1.0

> **수석 아키텍트**: 우광택 (@yerihanview)
> **발행 주체**: 오케스트레이터 에이전트 토토 (Pickle)
> **수행 에이전트**: 코디세이 Public API (`claude-sonnet-4` 요청, 게이트웨이가 `claude-haiku-4`로 응답)
> **과제명**: 정보를 엄청 빠르게 찾아주는 작은 저장소 만들기 — CLI Mini Redis (B5-1)
> **적용 방법론**: 린 에이전틱 개발 방법론 META_GUIDE v3.5 (ADR-004, ADR-008, ADR-014, ADR-015, ADR-016, ADR-018)
> **발행일**: 2026-12-17

> 이 문서는 **평가 대상 산출물이 아닌 내부 작업 계약서(RFC)**다 (ADR-018 원칙 1).
> 평가자는 `README.md`, `docs/`, `main.py`와 실제 실행 결과만 본다.

---

## 1. Objective (북극성)

Redis의 핵심을 내장 `dict`/`set`/`collections` 없이 직접 구현한 CLI 기반 Mini Redis를 납품한다.
이중 연결 리스트·체이닝 해시맵·최소 힙·동적 배열을 밑바닥부터 만들고, 그 위에 String 명령 6종,
메모리 제한과 LRU 자동 제거, 힙 기반 TTL, Pub/Sub을 얹는다. 평가자는 별도 설치 없이
`python3 main.py`로 `mini-redis>` REPL을 열어 미션지 §8의 예시 시나리오를 그대로 재현할 수 있어야 하고,
`python3 test/verify_b5_1.py` 한 줄로 100점 만점 기계 채점, `bash demo.sh` 한 줄로 Enter를 누르며
진행하는 단계별 시연이 재현되어야 한다.

---

## 2. Definition of Done (DoD 13대)

### [DoD-1] 진입점·실행 환경
- 루트 `main.py`: `python3 main.py` 즉시 실행, `PYTHONPATH` 설정 불필요(스스로 `sys.path` 보정).
- Python 3.8+ 표준 라이브러리만 사용. 외부 패키지·네트워크·파일 영속성 없음.
- `README.md` 1개 + `miniredis/` 패키지 import 가능 구조.

### [DoD-2] 금지 자료형 (미션 §7)
- `dict` 리터럴·`dict()` 호출·dict 컴프리헨션, `set` 리터럴·`set()` 호출·set 컴프리헨션,
  `import collections` / `from collections import ...` **전부 0건**.
- `test/verify_b5_1.py`가 `ast`로 `ast.Dict`, `ast.DictComp`, `ast.Set`, `ast.SetComp`,
  `Call(func=Name('dict'|'set'))`, `Import/ImportFrom(collections)`를 전수 검사한다.
- 예외: 고정 길이/인덱스 접근용 파이썬 `list`만 저장소 원소로 허용(동적 배열 내부 버퍼, 해시맵 버킷 배열,
  힙 내부 배열). 리스트로 해시맵/캐시를 대체하지 않는다.

### [DoD-3] 모듈 분리
- `miniredis/dynamic_array.py`, `linked_list.py`, `hashmap.py`, `minheap.py`,
  `binary_tree.py`, `bst.py`, `pubsub.py`, `engine.py`, `cli.py` — 자료구조·엔진·인터페이스 분리.
- 각 모듈의 공개 클래스·메서드에 docstring(한국어)과 핵심 주석. `miniredis/__init__.py`는 공개 심볼 재노출.

### [DoD-4] 이중 연결 리스트
- `Node(prev, next, data)`, `DoublyLinkedList`: `insert_front`, `insert_back`, `remove_front`,
  `remove_back`, `remove_node(node)`, `move_to_front(node)` — 모두 O(1).
- 보조: `head`, `tail`, `size()`, `is_empty()`, `to_list()`, 이터레이션. 순회 메서드 안에 `for`/`while` 없음
  (O(1) 구조적 증거, 채점기가 AST로 확인).

### [DoD-5] 체이닝 해시맵
- 직접 설계한 해시 함수(FNV-1a 32bit 변형 + 마스킹), 버킷 배열은 `DynamicArray`,
  각 버킷은 `DoublyLinkedList`(충돌 체이닝) 재사용.
- `put`, `get`, `remove`, `contains`, `keys`, `size`. 로드 팩터 `0.75` 초과 시 버킷 2배 확장 + 전체 재해싱.
- 삭제 시 체인에서 노드를 O(1)로 떼어 낸다(버킷 순회는 키 탐색에만).

### [DoD-6] 최소 힙
- `MinHeap(DynamicArray 기반)`: `push`, `pop`, `peek`, `size`, `_heapify_up`, `_heapify_down`.
- `(expire_at, key)` 튜플 엔트리 비교 지원. TTL 힙은 **lazy deletion**: pop 시 현재 TTL과 불일치하면 버린다.

### [DoD-7] String 명령 6종
- `SET`/`GET`/`DEL`/`EXISTS`/`DBSIZE`/`KEYS`, 출력 `OK`, `"value"`, `(integer) N`, `(nil)`, `(empty array)`,
  `1. "key"` 형식.
- 모든 키 명령은 실행 전 만료 여부 선확인(만료 키 삭제 후 없는 키로 처리). GET 성공 시에만 LRU 갱신.
- SET 덮어쓰기 시 기존 TTL 삭제. DEL은 데이터·TTL·LRU 세 구조에서 동시 제거.

### [DoD-8] 메모리·LRU
- `CONFIG SET maxmemory <bytes>`: 0 이상 정수(0=무제한), 실패 시 정수 오류 표준.
- `INFO memory`: `used_memory:<n>` / `maxmemory:<n>` / `evicted_keys:<n>` 3줄.
- `used_memory = Σ(len(utf8(key)) + len(utf8(value)))`, 구조 오버헤드 제외.
- SET 후 초과 시 tail(가장 오래된 키)부터 제거, `evicted_keys` 누적.
- 단일 엔트리가 maxmemory 초과면 저장하지 않고 OOM 에러.

### [DoD-9] TTL
- `EXPIRE key seconds`: 키 없음 `(integer) 0`, `seconds <= 0` 즉시 삭제 후 `(integer) 1`, 정상 `(integer) 1`.
- `TTL key`: 없음 `(integer) -2`, 만료 없음 `(integer) -1`, 남은 초 `(integer) N`(천장/ceil 일관).
- 만료 판정은 힙(`_expiry`)에서 가장 이른 만료를 확인하고, 실제 삭제는 지연 삭제(lazy).

### [DoD-10] CLI·에러 표준
- 프롬프트 `mini-redis> `, `exit`/`quit`/EOF 종료 코드 0.
- 직접 작성한 인용부호 인식 파서(`"Hello World"` 지원, 닫히지 않은 따옴표는 프로토콜 오류).
- 표준 에러 4종 문구를 **글자 단위로** 일치시킨다:
  `(error) ERR unknown command '<cmd>'`,
  `(error) ERR wrong number of arguments for '<cmd>' command`,
  `(error) ERR value is not an integer or out of range`,
  `(error) OOM command not allowed when used_memory > 'maxmemory'`.
- 확장 명령(`HELP`, `PUBSUB ...`)은 README에 확장으로 명시한다.

### [DoD-11] 보너스 5종 (필수 편입, 미션 §5)
1. `DynamicArray`: `append`, `get`, `set`, `remove`, capacity 2배 확장 — 해시맵 버킷·힙 내부 배열에 적용.
2. `docs/bonus/STACK_QUEUE_DEQUE.md`: 스택/큐/덱 개념·복잡도·이 저장소에서의 재활용(Pub/Sub 버퍼, 커맨드 히스토리).
3. `BinaryTree`: 전위/중위/후위/레벨 순회 + 높이·노드 수.
4. `BST`: 삽입/탐색/삭제(3케이스) + 중위 순회 정렬 결과.
5. Pub/Sub: `PUBLISH <channel> <message>`, `SUBSCRIBE <channel>` — 구독자별 버퍼를 이중 연결 리스트로 구현.

### [DoD-12] 검증·시연
- `test/verify_b5_1.py`: 9블록 100점 무인 채점기(정적 AST + 모듈 import 관측 + CLI subprocess).
  100/100이면 exit 0, 아니면 1.
- `demo.sh`: `pause_step`으로 **Enter를 누를 때마다** 단계가 진행되고, `--non-interactive`도 지원. exit 0.

### [DoD-13] 거버넌스·이력
- `docs/ORDER_SHEET.md`, `docs/MISSION.md`, `docs/RTM.md`, `docs/SUBMISSION.md`, `docs/PROJECT_MANIFEST.json`,
  `docs/DEMO_SCENARIO.md`, `docs/AUDIT_REPORT.md`, `docs/bonus/STACK_QUEUE_DEQUE.md`.
- `pipeline/generate.py` 실행 로그(`pipeline/runs/*.json`, 키 제외)와 `pipeline/cross_audit.py` 심사 원문(`docs/audit/`).
- Conventional Commits, `yerihanview/B5-1` `main` 푸시, fresh clone 재현 검증.

---

## 3. 절대 준수 규칙

1. API 키(코디세이가 발급한 비밀 키) 평문을 저장소에 커밋되는 어떤 파일에도 남기지 않는다.
   푸시 전 키 접두사 문자열 검색(`CONTRIBUTING.md` §4 명령) 0건.
2. `dict`/`set`/`collections` 금지. 위반은 미션 실격 사유다.
3. 네트워크 통신·데이터 영속성·복잡 자료형(List/Set/Sorted Set)·동시성은 구현하지 않는다.
4. 문서의 수치는 실제 실행 결과와 일치해야 한다. 실행하지 않은 값을 꾸며 적지 않는다.
5. 주요 함수·클래스에 docstring과 한국어 주석을 남긴다.

---

## 4. 산출물 목록

| 구분 | 경로 | 설명 |
|---|---|---|
| 진입점 | `main.py` | REPL 실행 |
| 패키지 | `miniredis/dynamic_array.py` | 동적 배열(보너스 1) |
| 패키지 | `miniredis/linked_list.py` | 이중 연결 리스트 |
| 패키지 | `miniredis/hashmap.py` | 체이닝 해시맵 |
| 패키지 | `miniredis/minheap.py` | 최소 힙 |
| 패키지 | `miniredis/binary_tree.py` | 이진 트리·순회(보너스 3) |
| 패키지 | `miniredis/bst.py` | 이진 탐색 트리(보너스 4) |
| 패키지 | `miniredis/pubsub.py` | Pub/Sub(보너스 5) |
| 패키지 | `miniredis/engine.py` | 저장소·메모리·LRU·TTL 엔진 |
| 패키지 | `miniredis/cli.py` | 파서·디스패치·출력 |
| 검증 | `test/verify_b5_1.py` | 100점 무인 채점기 |
| 시연 | `demo.sh` | 단계별(Enter) 시연 러너 |
| 파이프라인 | `pipeline/generate.py` | 무인 초안 생성(키는 환경변수) |
| 파이프라인 | `pipeline/cross_audit.py` | 이종 모델 적대적 교차 심사 |
| 문서 | `docs/*` | 원문·계약·RTM·제출서·매니페스트·시연·감사·보너스 |

---

## 5. 검증 계획

1. 로컬: `python3 test/verify_b5_1.py` → 100/100 ALL PASS.
2. 시연: `bash demo.sh --non-interactive` → exit 0.
3. 이종 모델 적대적 교차 심사: 생성에 쓰지 않은 OpenAI 계열 모델(`gpt-5.4` 요청, 게이트웨이 표기 `gpt-5.4-mini`)에
   미션 원문 + 코드 + README만 제공하고, 자체 채점기 결과를 배제한 채 항목별 PASS/FAIL·100점 점수를 받는다.
   1차 지적 → 코드·문서 수정 → 재검증 → 2차 재감사 → `docs/AUDIT_REPORT.md` 기록.
4. Fresh clone: `/tmp/b5-1-fresh`에서 1·2 재실행.
