# B5-1 독립 모델 교차 검증 심사 보고서 (AUDIT REPORT)

> **문서 성격**: 산출물을 만든 모델과 **다른 모델**에게 미션 원문과 코드만 주고 받은 적대적 심사 기록이다.
> 심사자 출력 원문은 `docs/audit/` 에 그대로 보존하고, 본문의 인용은 원문에서 옮긴다.
> 편집자(심사 운영자)의 정정·보충은 "운영자 주"로 구분한다.
>
> **심사 대상**: `https://github.com/yerihanview/B5-1` (main 브랜치, 심사 시점 작업 트리)
> **심사일**: 2026-12-17 (Asia/Seoul) · **실행 환경**: Python 3.12.16 / Linux x86_64
> **심사자 모델**: 코디세이 Public API `gpt-5.4` 요청 → 게이트웨이 응답 모델 표기 `gpt-5.4-mini`
> **생성에 사용한 모델**: `claude-sonnet-4` 요청 → 게이트웨이 응답 표기 `claude-haiku-4` (문서·모듈 초안)
>
> **상태**: 심사 미실시 — 사유와 재실행 절차는 §1.4 에 적었다.

---

## 1. 심사 설계

### 1.1 독립성 조치
1. **생성 정보 비제공**: 심사자에게 미션 원문(`docs/MISSION.md`)과 코드 12종(`main.py`, `miniredis/*.py`,
   `README.md`, `demo.sh`)만 준다. 어떤 모델이 어떻게 만들었는지 알리지 않는다.
2. **자기검증 불인정**: `test/verify_b5_1.py` 의 결과(100/100)와 문서의 "검증 통과" 서술을 근거로
   쓰지 못하게 하고, 코드만으로 판정하게 한다. 심사 패킷에 채점기와 이 보고서를 넣지 않는다.
3. **심사자 주도 검증 설계**: 심사자는 코드를 실행할 수 없으므로 "무엇을 어떤 입력으로 확인할지"를
   직접 설계하게 하고, 운영자가 그 명령을 실제로 실행해 결과를 대조한다.

### 1.2 라운드 구성
| 라운드 | 프롬프트 | 결과 | 비고 |
|---|---|---:|---|
| 1 | 미션 + 코드 12종 | (미실시) | 1차 감사 → 결함 수정 |
| 2 | 수정 반영 후 전체 재심사 | (미실시) | 최종 점수 기록 |

### 1.3 판정 등급
`PASS` 요구 충족 · `PARTIAL` 일부만 충족 · `FAIL` 미충족

### 1.4 심사 미실시 사유 (2026-12-17)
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

**재실행 절차(한도 초기화 또는 새 키 확보 후)**
```bash
export CODY_API_KEY=<키>          # 키는 저장소에 기록하지 않는다
python3 pipeline/cross_audit.py --round 1 --model gpt-5.4 --max-tokens 4000
# 지적 결함 수정 → python3 test/verify_b5_1.py (100/100), bash demo.sh --non-interactive (exit 0)
python3 pipeline/cross_audit.py --round 2 --model gpt-5.4 --max-tokens 4000
python3 pipeline/build_manifest.py
```
〉 재실행 결과가 나오면 이 문서의 §1.2·§2·§3 을 그 결과로 교체하고, 원문은 `docs/audit/` 에 보존한다.

---

## 2. 라운드별 결과

### 2.1 1라운드 — 미실시
사유: §1.4.

### 2.2 2라운드 — 미실시
사유: §1.4.

---

## 3. 최종 점수

| 항목 | 값 |
|---|---|
| 심사자 총점 | **미산출**(한도 소진으로 호출 불가) |
| 기능 결함 | 미판정 |
| 운영자 자체 채점 | **100/100 ALL PASS** (`test/verify_b5_1.py`) |
| 시연 | `bash demo.sh --non-interactive` → exit 0 |
| 정적 규칙 | `dict`/`set`/`collections` AST 0건, 외부 라이브러리 0건 |

---

## 4. 운영자 자체 적대적 검토 (이종 모델 심사를 대체하지 않는다)

심사 호출이 막힌 상태에서, 운영자가 미션 원문 §4~§7 을 항목별로 다시 대조하고
`spec → 구현 → 실행 증거`를 확인했다. **이것은 독립 심사가 아니라 자기 점검이다.**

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

---

## 5. 결론
- 자체 기계 채점과 시연은 통과했으나, **이종 모델의 독립 심사는 받지 못했다.**
  이는 코드 결함이 아니라 코디세이 API 사용 한도 소진이라는 외부 조건 때문이다.
- 한도가 회복되면 §1.4 의 세 줄로 1·2차 심사를 즉시 실행할 수 있도록 파이프라인과 패킷을 준비해 두었다.
