# B5-1 내부 검증 기록 (INTERNAL TEST REPORT)

> 이 문서는 **평가 대상 산출물이 아니라 작업 기록**이다. 파이프라인이 만든 초안을 그대로 쓰지 않고
> 어떤 결함을 어떻게 고쳤는지, 채점기가 어떤 이유로 몇 번 틀렸는지를 남긴다(ADR-008: 자기 주장을 증거로 쓰지 않는다).

---

## 1. 생성 파이프라인 실행 기록 (`pipeline/generate.py`)

코디세이 Public API(`https://copa.codyssey.kr/v1`)에 미션 원문 + ORDER_SHEET 를 주입해 초안을 생성했다.
키는 환경변수 `CODY_API_KEY` 로만 전달했고, 저장소에는 남기지 않았다.

| # | 태스크 | 요청 모델 | 응답 모델(게이트웨이 표기) | 지연 | 토큰(prompt/completion) | finish | 초안 경로 |
|---|---|---|---:|---:|---|---|
| 1 | `readme` | claude-sonnet-4 | **claude-haiku-4** | 51.08s | 10,236 / 5,708 | end_turn | `pipeline/drafts/readme/README.md` |
| 2 | `demo_scenario` | claude-sonnet-4 | claude-haiku-4 | 34.50s | 10,199 / 4,000 | length(상한) | `pipeline/drafts/demo_scenario/docs/DEMO_SCENARIO.md` |
| 3 | `submission` | claude-sonnet-4 | claude-haiku-4 | 18.53s | 10,063 / 1,892 | end_turn | `pipeline/drafts/submission/docs/SUBMISSION.md` |
| 4 | `stack_deque_doc` | claude-sonnet-4 | claude-haiku-4 | 40.85s | 10,197 / 5,000 | length(상한) | `pipeline/drafts/stack_deque_doc/docs/bonus/STACK_QUEUE_DEQUE.md` |

실행 메타데이터: `pipeline/runs/generate_20261217T0054*.json` (4건)

### 1.1 중단 지점
5번째 태스크(`hashmap_module`)부터 모든 모델이 아래 429 로 거부되었다.

```text
HTTP 429 Budget limit exceeded. (required 3368 / remaining 0 normalized tokens)
이번 달 공개 API 사용률 100.0%. 한도는 매월 1일 초기화됩니다(다음 초기화: 2027-01-01).
```

→ `hashmap_module`, `engine_module`, `cli_module` 초안은 **생성되지 않았다.**
→ 최종 코드(모듈 9종)는 운영자가 직접 작성·검증했다. 초안이 있던 4건도 그대로 쓰지 않고 아래 §2 처럼 보정했다.

### 1.2 초안 정적 검사
`generate.py --check` 는 초안 중 `.py` 파일만 AST 검사한다. 이번 실행의 초안 4건은 모두 `.md` 였으므로
검사 대상이 0건이었고, 메타데이터의 `forbidden: 0` 은 **"금지 노드 0건"이 아니라 "검사한 파이썬 초안 없음"** 을 뜻한다.
최종 파이썬 코드는 `test/verify_b5_1.py` 블록 1 이 별도로 0건을 확인한다.

---

## 2. 초안 결함과 보정

### 2.1 `README` 초안
| 지적 | 내용 | 보정 |
|---|---|---|
| 채점 블록 번호 불일치 | 초안은 "블록 1=연결 리스트, 5=String, 7=LRU, 9=CLI" 로 적었다. 실제 채점기는 9블록이고 9번이 보너스다 | 실제 `verify_b5_1.py` 블록 구성·배점으로 다시 씀 |
| 실행하지 않은 채점 출력 | `[Block 1] DoublyLinkedList ... PASS (10/10)` 같은 표를 만들어 넣었다 | 실제 실행 출력 형식으로 교체 |
| 없는 문서 참조 | `docs/bonus/BONUS_GUIDE.md` 를 링크했다(그런 파일 없음) | 링크 삭제, 실제 파일만 참조 |
| 금지 예시 코드 | `key in hashmap`, `del self._key_to_node[lru_key]` 같은 `dict` 사용 의사코드 | `HashMap` 기반 실제 구현 코드로 교체 |
| 예시 TTL 값 | `EXPIRE 3` 직후 `(integer) 2` 라고 단정 | 올림(ceil) 규칙과 실제 값(3)으로 고치고 이유를 명시 |

### 2.2 `DEMO_SCENARIO` 초안
| 지적 | 내용 | 보정 |
|---|---|---|
| 길이 상한 초과 | `finish_reason = length` 로 중간에 끊겼다 | 직접 작성, 자동 시연 6단계와 수동 절차를 실제 `demo.sh` 동작에 맞춤 |
| 존재하지 않는 출력 | 대기 시간 없이 TTL 만료를 "확인"하는 서술 | 실제 2.2초 대기 + 같은 세션에서 재조회하는 절차로 교체 |

### 2.3 `SUBMISSION` 초안
| 지적 | 내용 | 보정 |
|---|---|---|
| 검증 수치 미확인 | "100/100" 만 적고 블록 수·재현 명령이 없었다 | 9블록·재현 3줄·정적 검사 결과를 실제 값으로 채움 |
| 심사 서술 | 교차 심사 결과를 있는 것처럼 보이게 쓸 위험 | 심사 상태는 `docs/AUDIT_REPORT.md` 를 참조하도록만 적음 |

### 2.4 `STACK_QUEUE_DEQUE` 초안
| 지적 | 내용 | 보정 |
|---|---|---|
| 클래스명 오기 | `Hashmap`(실제 `HashMap`), `Subscriber`(실제 `Subscription`) | 실제 클래스·메서드명으로 교체 |
| 금지 코드 예시 | `self._key_to_node = {}`, `del self._key_to_node[lru_key]`, `channel not in self._channels` — 모두 `dict` 사용 | 직접 구현한 `HashMap`/`DoublyLinkedList` 기반으로 다시 씀 |
| 의사코드 혼재 | 실제 모듈과 다른 `PubSubEngine` 가상 클래스 | 실제 `pubsub.py` 발췌로 교체 |

---

## 3. 채점기 자체 결함과 보정 (채점기도 처음부터 맞지 않았다)

| 회차 | 결과 | 원인 | 보정 |
|---|---:|---|---|
| 1차 | **78/89** | ① AST 검사가 `.set(` 같은 **메서드 속성명**을 내장 `set` 으로 오탐(2건) ② `from miniredis.cli import main` 을 외부 라이브러리로 오탐 ③ 엔진에 **정수 인자**를 넘기면 `parse_integer` 가 문자열만 받아 `TypeError` ④ BST 테스트가 값 없이 삽입해 `search()` 가 `None` 인데 `"c"` 를 기대 ⑤ `STACK_QUEUE_DEQUE.md` 미작성 | ① `ast.Attribute` 검사 제거(내장 `set()` 호출은 `ast.Name` 으로 잡힌다) ② 허용 목록에 `miniredis` 추가 ③ `parse_integer` 가 정수 객체도 받도록 수정(bool 은 차단) ④ BST 테스트에 값을 넣고 `contains` 도 함께 확인 ⑤ 문서 작성 |
| 2차 | **98/100** | 필수 산출물 8종(README·CONTRIBUTING·demo.sh·RTM·SUBMISSION·DEMO_SCENARIO·AUDIT_REPORT·MANIFEST) 미작성 | 7종 작성 후 `build_manifest.py` 로 매니페스트 생성 |
| 3차 | **100/100** | — | `TOTAL 100/100 — ALL PASS` |

> 채점기를 통과시키려고 요구 수준을 낮춘 것이 아니라, **오탐(내가 만든 코드가 아닌 것을 틀렸다고 판정)** 을 고쳤다.
> ①②는 오탐, ③④는 코드/테스트의 실제 결함, ⑤는 산출물 누락이다.

---

## 4. 기능 결함 발견과 보정 (구현 중)

| 발견 | 증상 | 보정 |
|---|---|---|
| `PUBSUB CHANNELS` 인자 검사 | 채널 없는 `CHANNELS` 서브커맨드가 `wrong number of arguments` 로 거부됨(1개 인자) | 서브커맨드별 인자 수를 분리해 검사 |
| `EXPIRE`/`CONFIG` 정수 인자 | 코드에서 엔진을 직접 호출할 때 `int` 를 넘기면 `TypeError` | `parse_integer` 가 `int` 를 허용하고 범위만 검사 |
| TTL 1초 오차 | 부동소수 누적으로 `EXPIRE 30` 직후 TTL 이 31 이 될 수 있음 | `seconds_ceiling` 에서 `TTL_EPSILON(1e-9)` 을 빼고 올림 |
| `move_to_front` 크기 | 노드를 떼었다 붙이면서 `size` 를 건드리면 -1/+1 오차 | 포인터만 조작하고 `size` 는 유지 |

---

## 5. 최종 검증 결과

| 항목 | 명령 | 결과 |
|---|---|---|
| 자체 채점 | `python3 test/verify_b5_1.py` | **100/100 ALL PASS** (9블록, exit 0) |
| 시연 | `bash demo.sh --non-interactive` | **exit 0** (6단계 + 자체 채점) |
| 금지 자료형 | AST 검사(블록 1) | `main.py` + `miniredis/*.py` 에서 `dict`/`set`/`collections` **0건** |
| 외부 라이브러리 | AST import 검사 | 표준 라이브러리 외 **0건** |
| API 키 | 키 접두사 문자열 검색(`CONTRIBUTING.md` §4) | **0건** |
| 이종 모델 교차 심사 | `pipeline/cross_audit.py` | **미실시**(API 월 한도 소진) — `docs/AUDIT_REPORT.md` §1.4 |
