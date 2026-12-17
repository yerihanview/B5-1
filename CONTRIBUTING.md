# B5-1 저장소 운영 및 기여 가이드 (Contributing Guide)

본 저장소는 **린 에이전틱 개발 방법론**에 기반해 운영됩니다. 아키텍트의 수동 감시 없이도
산출물의 무결성을 공학적으로 보증하는 것이 목표이며, 아래 규칙은 문서의 약속이 아니라
**실행되는 검사**로 강제됩니다.

---

## 1. 디렉토리 구조 및 역할 분담 (SSOT)

* **루트 (`/`)**
  - `main.py`: REPL 진입점. 실행에 필요한 패키지 경로를 스스로 보정한다(`PYTHONPATH` 불필요).
  - `README.md`: 개요·산출물·설계 결정·한계·실행 방법·요구 충족 매트릭스.
  - `CONTRIBUTING.md`: 저장소 운영 및 검증 규칙(본 문서).
  - `demo.sh`: 평가자용 6단계 시연 러너(대화형/비대화형).
  - `.gitignore`: `__pycache__`, 생성 초안(`pipeline/drafts`), 실행 로그 배제.
* **`miniredis/` (핵심 구현)**
  - 자료구조: `dynamic_array.py`, `linked_list.py`, `hashmap.py`, `minheap.py`,
    `binary_tree.py`, `bst.py`, `pubsub.py`.
  - 조립: `engine.py`(저장소·메모리·LRU·TTL), `cli.py`(파서·디스패치·출력).
  - 자료구조 로직은 CLI 와 분리되어 있어 단위 검증이 가능하다.
* **`test/` (검증)**
  - `verify_b5_1.py`: AST 정적 분석 + 9블록 100점 무인 채점기.
  - `INTERNAL_TEST_REPORT.md`: 채점 결과, 파이프라인 초안 결함과 보정 기록.
* **`pipeline/` (무인 생성·심사)**
  - `generate.py`: 코디세이 API 로 초안 생성(키는 환경변수만, 초안은 `drafts/` 에만).
  - `cross_audit.py`: 생성에 쓰지 않은 모델로 적대적 교차 심사.
  - `build_manifest.py`: 산출물 해시·검증 이력을 `docs/PROJECT_MANIFEST.json` 으로 갱신.
  - `runs/*.json`: 호출 메타데이터(요청/응답 모델·토큰·지연). 키는 기록하지 않는다.
* **`docs/` (설계·거버넌스)**
  - `MISSION.md`(원문), `ORDER_SHEET.md`(내부 계약), `RTM.md`(추적 매트릭스),
    `SUBMISSION.md`(제출 서약), `PROJECT_MANIFEST.json`, `DEMO_SCENARIO.md`,
    `AUDIT_REPORT.md`, `audit/`(심사 원문), `bonus/STACK_QUEUE_DEQUE.md`.

---

## 2. 코드 변경 규칙

1. **금지 자료형은 예외가 없다.**
   `dict` 리터럴/`dict()`/컴프리헨션, `set` 리터럴/`set()`/컴프리헨션,
   `import collections`/`from collections import ...` 를 쓰지 않는다.
   키-값 저장이 필요하면 `miniredis/hashmap.py` 의 `HashMap` 을 쓴다.
   ```python
   from miniredis.hashmap import HashMap

   index = HashMap()          # dict() 대신
   index.put("user:1", 1)
   index.get("user:1")
   ```
2. **`list` 는 저장소 원소로만 쓴다.** 고정 길이 버퍼·인덱스 접근(동적 배열 내부, 해시맵 버킷,
   힙 내부 배열)에 한정하고, 리스트로 해시맵·캐시·큐를 대신하지 않는다.
3. **자료구조는 자기 모듈에 둔다.** 탐색·해싱·힙 연산을 `cli.py` 에 넣지 않는다.
4. **O(1) 연산에 반복문을 넣지 않는다.** `DoublyLinkedList` 의 여섯 핵심 연산은 포인터만 바꾼다.
   채점기가 AST 로 메서드 내부 `for`/`while` 0건을 확인한다.
5. **에러 문구는 표준 목록만 쓴다.** 새 문구가 필요하면 `cli.py` 상단 상수와 `docs/RTM.md` 를
   함께 갱신한다. 표준 4종(unknown command / wrong number of arguments / value is not an integer /
   OOM)은 글자 단위로 유지한다.
6. **TTL 계산 규칙을 바꾸지 않는다.** `seconds_ceiling`(올림, `TTL_EPSILON` 흡수)은 채점기와
   문서가 공유하는 계약이다. 바꾸면 블록 7 기대값을 함께 고친다.

---

## 3. 변경 시 필수 검증 (Definition of Done)

```bash
python3 test/verify_b5_1.py          # 1) 100/100 ALL PASS (exit 0)
bash demo.sh --non-interactive       # 2) 시연 전체 exit 0
PATTERN="sk-cody-""live-"            # 3) API 키 평문 0건 (접두사는 붙여 쓰지 않는다)
grep -rn "$PATTERN" .
```

1. **기능 변경**: 위 1)·2)를 모두 통과해야 한다. 채점기를 고쳐서 통과시키는 변경은 금지한다
   (요구가 바뀐 경우에만 RTM 과 함께 수정).
2. **문서 수치 변경**: 실행 출력을 복사해 붙인다. 실행하지 않은 값을 꾸며 적지 않는다.
3. **매니페스트 갱신**: `python3 pipeline/build_manifest.py` 로 `docs/PROJECT_MANIFEST.json` 을 다시 만든다.
4. **커밋 규칙**: Conventional Commits(`feat:`, `fix:`, `docs:`, `test:`, `chore:`) 단위로 나누고,
   커밋 메시지에 검증 결과(예: `test: 100/100 ALL PASS`)를 남긴다.

---

## 4. 보안 규칙

- 코디세이 API 키는 **환경변수 `CODY_API_KEY` 로만** 전달한다. 코드·문서·로그·JSON 어디에도
  평문을 남기지 않는다.
- 푸시 전 위 `PATTERN` 검색 결과가 0건인지 확인한다. 문서에 키 접두사를 붙여 쓰면 그 문서 자체가
  검색에 걸리므로, 접두사는 항상 나눠 쓴다.
- 생성 초안(`pipeline/drafts/`)과 실행 로그는 커밋하지 않는다.
