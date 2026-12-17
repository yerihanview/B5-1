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
| `KEYS` | 만료 정리 후 키 목록 | `1. "key"` … / `(empty array)` |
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

### 2-4. 표준 오류

| 조건 | 출력 |
|---|---|
| 알 수 없는 명령 | `(error) ERR unknown command '<command>'` |
| 잘못된 인자 수 | `(error) ERR wrong number of arguments for '<command>' command` |
| 정수 형식 또는 범위 오류 | `(error) ERR value is not an integer or out of range` |
| 한도보다 큰 단일 엔트리 | `(error) OOM command not allowed when used_memory > 'maxmemory'` |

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
7. **메모리 합계는 증분 갱신한다.** SET과 공통 삭제 경로가 UTF-8 바이트 합계를 갱신한다. 메모리 조회는 현재 합계를 O(1)에 읽는다.
8. **만료 정리는 명령 실행 중 이뤄진다.** SET·DBSIZE·KEYS·INFO는 힙의 만료된 항목을 정리한다. 한 번에 처리할 항목이 많으면 해당 명령의 지연이 커질 수 있다.

### 3-2. 조회·퇴거·만료 흐름

- **GET** → 요청 키의 만료 여부 확인 → 만료됐으면 삭제 후 `(nil)` → 살아 있으면 값을 찾아 LRU 맨 앞으로 이동한다. 해시맵이 LRU 노드를 찾아 주므로 목록을 순회할 필요가 없다. 노드를 찾은 뒤에는 앞뒤 링크와 머리·꼬리만 바꾸므로 이동과 연결 해제는 O(1)이다. 해시 조회 비용은 키 해싱과 버킷 체인 길이에 좌우된다.
- **SET** → 만료 정리 → 단일 엔트리 크기 검사 → 저장·기존 TTL 해제·MRU 이동 → 바이트 합계 갱신 → 한도 이내까지 LRU 꼬리 삭제. 양수 한도보다 새 엔트리 자체가 크면 OOM을 반환하고 살아 있는 기존 값과 TTL을 보존한다. 덮어쓰기는 새 크기와 기존 크기의 차이를 반영한다. 퇴거 때마다 삭제한 엔트리의 바이트를 빼고 `evicted_keys`를 1 올린다. TTL 만료와 명시적 DEL은 퇴거 횟수에 포함하지 않는다.
- **TTL** → EXPIRE가 현재 시각에 설정 초를 더해 정수 나노초 마감 시각을 저장 → TTL은 양수인 남은 나노초를 초로 올림한다. 예를 들어 3초로 설정하고 1.2초가 지나면 1.8초가 남아 `(integer) 2`다. 3초에 도달하면 키를 삭제하며 TTL은 `(integer) -2`를 반환한다. 만료 시간을 재설정하면 힙에 새 항목을 넣고, 예전 마감에 꺼낸 항목은 현재 마감과 다르면 버린다.

**체이닝과 재해싱 예시.** `abc`의 해시값 440922956을 버킷 수로 나눈 나머지는 버킷 4개일 때 0, 8개일 때 4다. 초기 버킷 4개에 `abc`, `a`, `b`를 넣으면 `abc`와 `a`가 버킷 0의 체인을 공유한다. 네 번째 키 `c`를 넣으면 로드 팩터가 0.75를 넘고 버킷이 8개로 늘어 `a`는 0에, `abc`는 4에 배치된다. 키 삭제는 해당 체인에서 일치하는 노드를 찾고 이웃 링크를 고쳐 떼어 낸다.

### 3-3. LFU로 전환할 경우

빈도를 키별로 저장하고 신규 키의 빈도를 1로 시작한다. 성공한 GET과 기존 키를 덮어쓰는 SET에서 빈도를 올린다. 퇴거는 최소 빈도부터 하고, 동률이면 해당 빈도 안의 LRU를 제거한다. 현재 LRU 목록을 `빈도 → 이중 연결 리스트` 해시맵으로 바꾸고, 키 인덱스에 노드와 빈도를 저장하면 접근 때 기존 목록에서 다음 빈도 목록으로 이동할 수 있다. 비어 있는 빈도 버킷을 지우고, DEL·만료·퇴거에서도 최소 빈도를 정확히 유지해야 한다. 이를 위해 유효 빈도 버킷을 순서대로 연결해 첫 버킷을 즉시 찾을 수 있다.

트래픽이 바뀌어도 과거 인기 키가 높은 빈도를 계속 유지하는 문제는 주기적 감쇠로 완화할 수 있다. 예를 들어 일정 주기마다 카운터를 절반으로 줄이면 병합되는 버킷의 동률 순서를 다시 정해야 하고, 전체 키 재분류가 해당 주기의 지연을 높인다. 이 절은 전환 설계이며 현재 엔진의 퇴거 정책은 LRU다.

### 3-4. 10만 키에서 확인할 병목

| 경로 | 병목 가설 | 실측 방법 |
|---|---|---|
| GET·SET | 키 해싱과 체인 탐색, SET 도중 버킷 확장과 재해싱 | 같은 키 길이·접근 분포에서 명령별 p50/p95/p99 지연을 기록하고 확장이 걸린 SET을 따로 기록한다. |
| TTL 및 다중 퇴거 | 한 명령에 만료 항목 pop, 힙 재구성, 꼬리 삭제가 몰릴 수 있음 | 만료가 분산된 경우와 동일 시각에 집중된 경우를 비교하고 정리·퇴거 건수를 함께 기록한다. |
| KEYS | 버킷 순회, 결과 문자열 생성, CLI 출력이 누적됨 | 엔진의 키 열거, CLI 포맷팅, 파일 또는 터미널 출력 시간을 각각 측정한다. |

고정 시드로 키 10만 개와 동일한 요청 순서를 만들고, 값 크기·TTL 분포·메모리 한도·Python 버전·출력 대상을 기록한다. 여러 차례 실행해 편차도 비교한다. 아래 실측은 그중 KEYS 경로를 대상으로 한다.

확장 설계에서 키 해시로 프로세스를 샤딩하면 각 샤드에서 독립 키 명령을 병렬 처리할 수 있다. 샤드별 LRU와 한도는 조정 비용이 낮지만, 전역 LRU와 단일 한도를 그대로 적용하려면 샤드 사이에 사용량 및 접근 순서를 조정해야 한다. KEYS는 모든 샤드의 응답을 모으며 IPC와 최종 출력 비용이 추가된다. 현 CLI는 단일 명령 흐름으로 결과를 출력하므로 엔진을 병렬화해도 터미널 출력 속도가 전체 처리량을 제한할 수 있다.

#### KEYS 10만 키 실측

저장소 루트에서 `python3 -m pipeline.benchmark_keys`를 실행한다. 측정 환경은 Python 3.12.14, Linux x86_64, AMD EPYC 9V74 기반 클라우드 인스턴스다. `key:000000`부터 `key:099999`까지 100,000개 키에 값 `v`를 저장했다. TTL과 메모리 제한은 설정하지 않았다. 데이터 적재를 제외하고 5회 예열 뒤 단계별로 30회 측정했다. 한 번 출력할 때 100,000줄, 1,988,895바이트를 기록했다.

| 단계 | p50 (ms) | p95 (ms) | p99 (ms) |
|---|---:|---:|---:|
| 엔진 키 열거 | 108.89 | 119.29 | 126.44 |
| CLI 포맷팅 | 40.21 | 46.86 | 61.04 |
| `/dev/null` 쓰기 | 7.45 | 8.26 | 8.61 |
| 임시 파일 쓰기 | 15.01 | 18.11 | 18.46 |

출력 단계는 REPL처럼 줄마다 텍스트를 쓰고 끝에 한 번 flush한다. 파일 수치는 버퍼와 운영체제 캐시를 포함하며 디스크 영속화나 터미널 렌더링 지연은 측정 범위 밖이다. 두 출력 대상은 각각 포맷팅 결과를 받아 측정하므로 실제 명령 한 번의 비용을 계산할 때 둘을 더하지 않는다. 이 환경에서는 열거가 가장 오래 걸렸고 임시 파일 쓰기 중앙값은 `/dev/null`의 약 2배였다. 30개 표본에서 최근접 순위법 p99는 최댓값이므로 환경 간 비교에서는 더 많은 표본이 필요하다.

### 3-5. 메모리 회계 기준과 채점 영향

한도가 10인 빈 저장소에서 `SET 한 글`은 UTF-8 기준 키 3바이트와 값 3바이트를 더해 6바이트를 기록한다.

| INFO memory 항목 | 예시 출력 | 산정 근거 |
|---|---|---|
| 사용량 | `used_memory:6` | 저장된 키와 값의 UTF-8 바이트 합 |
| 한도 | `maxmemory:10` | CONFIG에서 설정한 바이트 한도 |
| 퇴거 | `evicted_keys:0` | 메모리 한도 때문에 제거한 키의 누적 수 |

실제 메모리에는 버킷 여유 용량, 해시 엔트리, LRU와 TTL 구조, 만료 힙의 낡은 항목 및 Python 객체 비용이 더해진다. 메모리 비교에서는 페이로드 바이트와 별도의 지표를 함께 기록한다. 같은 Python 버전·플랫폼·키와 값·TTL 분포에서 빈 프로세스를 기준으로 RSS 증가분을 비교하고, 객체 할당량을 추적할 경우 같은 시점에 측정한다. 여러 구조가 참조하는 같은 키 객체는 객체별 추정에서 중복 합산하지 않는다. 샤딩 비교에는 동일한 총 메모리 예산과 요청 순서를 사용한다.

구조 비용을 `used_memory`에 합산하면 같은 `maxmemory`에서도 퇴거 시점, 생존 키, 단일 엔트리 OOM 결과가 달라질 수 있다. 미션의 페이로드 산식과 정확한 INFO 값 및 퇴거 결과를 검증하는 채점 항목의 기대값도 달라진다. 현재 계약을 유지하면서 물리 비용을 관찰하려면 별도 벤치마크에서 측정한다.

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
