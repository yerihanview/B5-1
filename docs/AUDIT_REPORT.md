# B5-1 ChatGPT 교차 감사 보고서

| 항목 | 결과 |
|---|---|
| 심사 모델 | 1차 ChatGPT Codex(GPT-6 기반), 2차 동일 모델 계열의 별도 Codex 서브에이전트 |
| 1차 기준 | `27ccba4` · **81/100** · 치명 1건, 보통 5건, 경미 2건 |
| 수정 | `75b841a`에서 1차 지적 8건 수정, `a7f0af9`에서 2차 지적 1건 수정 |
| 2차 최종 | `a7f0af9` · **100/100** · 감사 범위 내 잔여 결함 미발견 |

감사 기준은 `docs/MISSION.md`와 `docs/ORDER_SHEET.md`다. 코드 범위는 `main.py`,
`miniredis/*.py` 및 보너스 문서이며, 원격 `main`에서 최종 수정본을 새로 복제해 검증했다.
[1차 기준 커밋][baseline] · [1차 수정 커밋][fixes] · [최종 검수 커밋][final]

## 1. 1차 감사와 수정

코드를 명세에 대조하고 CLI 재현과 자료구조 검사를 수행했다. 당시 저장소 자체 채점은
100/100이었으며, 아래 **81/100**은 추가 재현을 반영한 교차 감사 점수다.

| 심각도 | 1차 지적 사항 | 수정 내역 |
|---|---|---|
| 치명 | `engine.py` 정수 파서가 4,301자리 입력에서 `ValueError`를 전파해 REPL을 종료함 | 범위를 제한한 누산으로 변환하고, 범위 초과 시 표준 정수 오류를 반환해 다음 명령을 처리한다. |
| 보통 | `engine.py`가 퇴거마다 전체 키를 재집계해 1,000개 퇴거 시 엔트리 501,501회 방문 | SET과 공통 삭제 경로에서 UTF-8 바이트 합계를 증분 갱신한다. |
| 보통 | `engine.py`에서 유효 TTL 1개에 EXPIRE를 반복하면 힙에 낡은 항목이 누적됨 | 힙 크기가 유효 TTL 수의 두 배에 64를 더한 값을 넘으면 현재 TTL로 힙을 재구성한다. |
| 보통 | `engine.py`가 signed 64-bit 최솟값을 거부하고 최댓값의 TTL을 부동소수 연산으로 1초 크게 표시함 | 부호별 범위를 적용하고 단조 시계의 정수 나노초로 마감 시각과 남은 초의 올림을 계산한다. |
| 보통 | `linked_list.py`의 공개 연산이 다른 리스트 소속 노드를 받아 구조를 훼손함 | 소속을 O(1)로 검사하고, 제거한 노드의 소속 정보를 해제한다. |
| 보통 | `bst.py`의 중위 순회와 높이 계산이 가변 길이 내장 리스트를 내부 작업 저장소로 사용함 | 이중 연결 리스트를 스택과 큐로 재사용한다. |
| 경미 | `cli.py`가 값이나 키에 포함된 큰따옴표와 역슬래시를 출력에서 이스케이프하지 않음 | GET, KEYS, Pub/Sub에 공통 인용 규칙을 적용한다. |
| 경미 | `STACK_QUEUE_DEQUE.md`가 실제로 체인을 순회하는 재해싱을 FIFO 소비로 설명함 | 해당 설명을 삭제하고 Pub/Sub과 레벨 순회를 FIFO 사례로 유지한다. |

회귀 테스트 7개를 `test/test_audit_regressions.py`에 추가했다. [1차 수정 커밋][fixes]

## 2. 독립 2차 검수와 최종 점수

별도 Codex 서브에이전트가 `75b841a`에서 1차 지적 8건의 수정을 확인했다. 참조 모델과
무작위 명령 20,000회를 대조했고, 키 집합, LRU 순서, TTL, 메모리 사용량, 퇴거 횟수가 일치했다.
DoD-2를 엄격하게 적용한 중간 점수는 **99/100**이었다. 잔여 지적은 `binary_tree.py`의
후위 순회가 역순 결과를 두 번째 가변 배열에 복사하는 부분이었다.

`a7f0af9`에서 단일 결과 목록을 제자리에서 뒤집도록 수정했다. 같은 서브에이전트가 이 변경과
회귀 테스트를 재검수해 **100/100**을 부여했다. 감사 범위 내 잔여 결함은 발견되지 않았다.
[최종 검수 커밋][final]

| 최종 검증 | 결과 |
|---|---|
| 서브에이전트 독립 최종 검수 | 100/100 |
| `python3 test/verify_b5_1.py` | 100/100 ALL PASS |
| `python3 -m unittest discover -s test -p 'test_*.py'` | 7개 통과 |
| `bash demo.sh --non-interactive` | 종료 코드 0 |

독립 검수 점수는 코드와 재현 결과에 대한 판단이다. 자체 채점과 시연은 원격 `main`을 새로
복제한 뒤 Python 3.12에서 확인했다. Python 3.8은 문법 호환성을 확인했다.

## 3. 기존 코디세이 공개 API 심사 기록

기존 계획은 공개 API에 `gpt-5.4`를 요청하는 방식이었다. 당시 기록에는 게이트웨이 모델
표기가 `gpt-5.4-mini`로 남아 있다. 문서·모듈 초안 생성 요청은 `claude-sonnet-4`,
게이트웨이 표기는 `claude-haiku-4`였다. 아래 HTTP 429 기록은 실패한 공개 API 시도에
해당한다. 위 두 라운드의 점수는 ChatGPT Codex에서 수행한 감사 결과다.

코디세이 공개 API 의 **이번 달 사용 한도가 100% 소진**되어, 심사 호출이 아래와 같이 거부되었다.

```text
POST https://copa.codyssey.kr/v1/chat/completions
HTTP 429 {"error":{"message":"Budget limit exceeded. (required 3368 / remaining 0 normalized tokens)
이번 달 공개 API 사용률 100.0%. 한도는 매월 1일 초기화됩니다(다음 초기화: 2027-01-01). ...",
"type":"rate_limit_error","code":"budget_exceeded"}}
```

- 모델 무관 확인: `claude-sonnet-4`, `claude-haiku-4`, `gpt-5.4-mini`, `gemini-3-flash`,
  `gemini-3.1-flash-lite` 모두 `required 4 / remaining 0` 으로 동일하게 429 를 돌려주었다.
- 생성 단계 4건(`readme`, `demo_scenario`, `submission`, `stack_deque_doc`)은 한도 소진 **이전에**
  성공했고 메타데이터는 `pipeline/runs/` 에 남아 있다. 그 뒤 `hashmap_module` 호출부터 429 가 발생해,
  나머지 모듈 초안은 생성하지 못했다(최종 코드는 운영자가 직접 작성·보정).

## 4. 이전 운영자 점검 기록

공개 API 시도가 막힌 시점에 운영자가 미션 원문 §4~§7을 구현 및 실행 결과와 대조했다.

| 확인 항목 | 방법 | 결과 |
|---|---|---|
| 미션 §4-1 세 자료구조의 메서드 이름·인자 | `ast` 로 메서드 목록 대조 | 일치 |
| 여섯 연산 O(1) | 메서드 본문에 `for`/`while` 없음(AST) | 일치 |
| 로드 팩터 0.75 → 버킷 2배 | 4번째 삽입에서 4→8, `rehash_count=1` | 일치 |
| `(expire_at, key)` 힙 엔트리 | 튜플 비교 순서 확인 | 일치 |
| 만료 선확인·GET 성공 시에만 LRU | 가짜 시계 시나리오 + `lru_keys()` 관측 | 일치 |
| SET 덮어쓰기 TTL 초기화 | `EXPIRE` 뒤 `SET` → `TTL -1` | 일치 |
| used_memory 공식 | 한글 키 3자+값 3자 = 18바이트 | 일치 |
| LRU 제거 순서·evicted 누적 | GET 으로 순서 바꾼 뒤 제거 대상 확인 | 일치 |
| 단일 엔트리 초과 OOM | `maxmemory 5` + 24바이트 엔트리 → 미저장 | 일치 |
| TTL -1/-2/즉시 만료 | 가짜 시계로 4가지 경로 | 일치 |
| 표준 에러 4종 문구 | CLI 출력 글자 단위 비교 | 일치 |
| 금지 자료형 | AST(`Dict/DictComp/Set/SetComp/Name/import`) | 0건 |
| 확장 명령이 요구 출력을 바꾸지 않음 | `HELP`/`SORTEDKEYS`/`PUBSUB` 만 추가 | 일치 |

검토 중 실제로 고친 결함 4건(근거: `test/INTERNAL_TEST_REPORT.md` §4):
`PUBSUB CHANNELS` 인자 검사, 엔진에 정수 인자를 넘길 때의 `TypeError`,
TTL 부동소수 1초 오차, `move_to_front` 의 크기 오차.

[baseline]: https://github.com/yerihanview/B5-1/commit/27ccba416ffc8294b422f624c2b73f03d0d56789
[fixes]: https://github.com/yerihanview/B5-1/commit/75b841a4139e8ca611c57c700f35364b7ddef1e7
[final]: https://github.com/yerihanview/B5-1/commit/a7f0af9a289ee1c63269da5af5cac81b67d01b36
