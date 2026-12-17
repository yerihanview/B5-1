# 제출 확인서 — B5-1 CLI Mini Redis

## 1. 제출 정보

| 항목 | 내용 |
|---|---|
| 과제명 | 정보를 엄청 빠르게 찾아주는 작은 저장소 만들기 — CLI Mini Redis |
| 미션 코드 | B5-1 (분야 AI/SW 기초 · 구분 자료구조와 알고리즘 · 필수) |
| 제출자 | 우광택 (@yerihanview) |
| 저장소 | https://github.com/yerihanview/B5-1 |
| 브랜치 | `main` |
| 제출일 | 2026-12-17 |
| 실행 환경 | Python 3.12.16 / 표준 라이브러리만 사용 |

---

## 2. 제출 서약

본 제출물에 대해 아래 사항을 서약합니다.

1. **직접 구현**: 이중 연결 리스트, 체이닝 해시맵, 최소 힙, 동적 배열, 이진 트리, 이진 탐색 트리,
   Pub/Sub 을 외부 라이브러리 없이 직접 구현했습니다. 해시 함수(FNV-1a 32bit 변형)도 직접 설계했습니다.
2. **금지 자료형 미사용**: 소스 전체에서 `dict` 리터럴·`dict()` 호출·dict 컴프리헨션, `set` 리터럴·`set()` 호출·set 컴프리헨션,
   `import collections`·`from collections import ...` 를 사용하지 않았습니다.
   `test/verify_b5_1.py` 가 `ast` 모듈로 `main.py` 와 `miniredis/*.py` 전부를 정적 분석해 0건임을 강제합니다.
3. **`list` 사용 범위 준수**: `list` 는 고정 길이 버퍼·인덱스 접근(동적 배열 내부 버퍼, 해시맵 버킷 배열,
   힙 내부 배열)에만 사용했습니다. 해시맵·캐시·큐를 내장 컬렉션으로 대체하지 않았습니다.
4. **API 키 미포함**: 저장소의 어떤 파일에도 API 키를 평문으로 남기지 않았습니다.
   파이프라인은 환경변수 `CODY_API_KEY` 만 읽고, 실행 로그에는 모델·토큰·지연만 기록합니다.
   푸시 전 키 접두사 문자열 검색(`CONTRIBUTING.md` §4)으로 0건을 확인했습니다.
5. **범위 준수**: 네트워크 통신, 데이터 영속성, Redis 복잡 자료형(List/Set/Sorted Set),
   멀티스레딩/락은 구현하지 않았습니다(메모리 동작).
6. **수치의 정직성**: 문서에 적은 실행 출력·바이트 수·채점 점수는 모두 실제 실행 결과입니다.
   실행하지 않은 값을 꾸며 적지 않았습니다.

---

## 3. 산출물 링크

| 구분 | 경로 | 설명 |
|---|---|---|
| 진입점 | [`main.py`](../main.py) | `python3 main.py` 로 REPL 실행 |
| 이중 연결 리스트 | [`miniredis/linked_list.py`](../miniredis/linked_list.py) | `Node` + 여섯 O(1) 연산 |
| 체이닝 해시맵 | [`miniredis/hashmap.py`](../miniredis/hashmap.py) | 직접 해시, 체이닝, 로드 팩터 0.75 → 버킷 2배 |
| 최소 힙 | [`miniredis/minheap.py`](../miniredis/minheap.py) | `(expire_at, key)`, heapify up/down |
| 동적 배열 | [`miniredis/dynamic_array.py`](../miniredis/dynamic_array.py) | capacity 2배 확장(보너스 1) |
| 이진 트리 | [`miniredis/binary_tree.py`](../miniredis/binary_tree.py) | 4순회(보너스 3) |
| 이진 탐색 트리 | [`miniredis/bst.py`](../miniredis/bst.py) | 삽입/탐색/삭제(보너스 4) |
| Pub/Sub | [`miniredis/pubsub.py`](../miniredis/pubsub.py) | PUBLISH/SUBSCRIBE(보너스 5) |
| 엔진 | [`miniredis/engine.py`](../miniredis/engine.py) | 메모리·LRU·TTL |
| CLI | [`miniredis/cli.py`](../miniredis/cli.py) | 파서·디스패치·출력 |
| 검증기 | [`test/verify_b5_1.py`](../test/verify_b5_1.py) | AST + 9블록 100점 채점 |
| 시연 | [`demo.sh`](../demo.sh) | 6단계 Enter 시연 |
| 문서 | [`README.md`](../README.md), [`docs/RTM.md`](RTM.md), [`docs/DEMO_SCENARIO.md`](DEMO_SCENARIO.md), [`docs/AUDIT_REPORT.md`](AUDIT_REPORT.md), [`docs/bonus/STACK_QUEUE_DEQUE.md`](bonus/STACK_QUEUE_DEQUE.md) | 개요·추적·시연·심사·보너스 |

---

## 4. 재현 명령 (검증 3줄)

```bash
python3 main.py                    # REPL 실행 (HELP 로 명령 목록)
python3 test/verify_b5_1.py        # 100/100 ALL PASS, exit 0
bash demo.sh --non-interactive     # 6단계 시연 + 자체 채점, exit 0
```

---

## 5. 제출 시점 검증 결과

| 항목 | 결과 |
|---|---|
| `python3 test/verify_b5_1.py` | **100/100 ALL PASS** (9블록) |
| `bash demo.sh --non-interactive` | **exit 0** (6단계 + 자체 채점) |
| 금지 자료형 정적 분석 | `dict`/`set`/`collections` **0건** (AST, `main.py` + `miniredis/*.py`) |
| 외부 라이브러리 | 표준 라이브러리 외 import **0건** |
| API 키 평문 검사 | 키 접두사 문자열 검색 → **0건** |
| 이종 모델 교차 심사 | [`docs/AUDIT_REPORT.md`](AUDIT_REPORT.md) 참조 (심사 모델·라운드·점수 기록) |
