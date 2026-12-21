#!/usr/bin/env bash
# B5-1 — 하나의 MiniRedis로 연속 시연
set -e
INTERACTIVE=1
for arg in "$@"; do
    case "$arg" in
        --non-interactive|-y|--yes) INTERACTIVE=0 ;;
        -h|--help) echo "사용법: bash demo.sh [--non-interactive]"; exit 0 ;;
        *) echo "Unknown option: $arg" >&2; exit 2 ;;
    esac
done
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"
if command -v python3 >/dev/null 2>&1; then
    PYTHON=python3
elif command -v python >/dev/null 2>&1; then
    PYTHON=python
else
    echo "Python 3가 필요합니다." >&2; exit 1
fi
"$PYTHON" - "$INTERACTIVE" <<'PY_DEMO'
import sys
from miniredis.cli import PROMPT, execute
from miniredis.engine import MiniRedis
from miniredis.hashmap import HashMap

# 설명 중 실제 시간이 지나 TTL이 만료되지 않도록 명시적인 시연용 시계를 사용한다.
class DemoClock:
    def __init__(self):
        self.seconds = 0

    def __call__(self):
        return self.seconds

clock = DemoClock()
engine = MiniRedis(clock=clock)
terminal = None
if sys.argv[1] == "1":
    try:
        terminal = open("/dev/tty", "r")
    except OSError:
        pass

def pause(description):
    print("\n▶ " + ("[Enter] " if terminal else "") + description, flush=True)
    if terminal and not terminal.readline():
        raise SystemExit(130)

def banner(title):
    print("\n" + "=" * 68)
    print(title)
    print("=" * 68, flush=True)

def snapshot(detail=""):
    # 관측 자체가 GET/LRU 갱신이나 만료 정리를 일으키지 않도록
    # engine의 명령 메서드 대신 자료구조를 읽기만 한다.
    data = engine._data
    print("  [내부 상태 — CLI 응답과 별도]")
    entries = ", ".join(f"{key}={data.get(key)!r}" for key in sorted(data.keys()))
    print("  저장 데이터:", entries or "(empty)")
    print("  키 수:", data.size())
    print("  LRU (HEAD → TAIL):", " ↔ ".join(engine.lru_keys()) or "(empty)")
    print(f"  memory: used={engine.used_memory()} B, max={engine.maxmemory()} B (0=무제한), evicted={engine.evicted_keys()}")
    if detail == "hash":
        count = data.bucket_count()
        print(f"  HashMap: buckets={count}, load={data.load_factor():.2f}, rehash={data.rehash_count()}")
        for index in range(count):
            chain = data._buckets.get(index)
            print(f"    [{index}] " + (" ↔ ".join(f"{entry.key}={entry.value!r}" for entry in chain) or "-"))
    if detail == "ttl":
        ttl = engine._ttl
        now = engine._now_ns()
        print(f"  시연 시계: {clock.seconds:g}초")
        print("  TTL map:", [(key, ttl.get(key) / 1e9) for key in sorted(ttl.keys())])
        print("  MinHeap 배열 (만료 시각 초, key, 상태):",
              [(deadline / 1e9, key, "stale" if ttl.get(key) != deadline else
                "due" if deadline <= now else "live")
               for deadline, key in engine._expiry.to_list()])
    if detail == "pubsub":
        channels = engine._pubsub._channels
        for channel in sorted(channels.keys()):
            print(f"  채널 {channel}:")
            for sub in channels.get(channel):
                print(f"    {sub.subscriber_id}: queue={sub.buffer.to_list()!r}, delivered={sub.delivered}")
    print(flush=True)

def run(number, command, description, detail=""):
    pause(f"[{number}] {description}")
    print(PROMPT + command, flush=True)
    lines, should_exit = execute(engine, command)
    for line in lines:
        print(line, flush=True)
    if not should_exit:
        snapshot(detail)

def main():
    banner("B5-1 MiniRedis — 하나의 저장소로 연속 시연")
    print("내부 상태는 실제 객체에서 읽으며 명령 실행과 구분해 표시한다.")
    snapshot("hash")

    banner("Step 1/8 — 기본 저장 및 조회")
    run("1-1", "SET a 1111", "첫 데이터 저장", "hash")
    run("1-2", "SET b 2222", "두 번째 데이터 저장", "hash")
    run("1-3", "GET a", "저장한 값 조회", "hash")
    run("1-4", "EXISTS ghost", "존재하지 않는 키 확인")
    run("1-5", "DBSIZE", "저장된 키 개수 확인")

    banner("Step 2/8 — 해시 충돌과 리해싱")
    print(f"hash(a) % 4 = {HashMap.hash_key('a') % 4}, hash(e) % 4 = {HashMap.hash_key('e') % 4}")
    run("2-1", "SET e 3333", "같은 버킷에 새 키 저장 (충돌)", "hash")
    run("2-2", "SET c 4444", "네 번째 키 저장 (로드 팩터 임계값 초과)", "hash")
    run("2-3", "KEYS", "리해싱 후 키 목록 확인", "hash")
    run("2-4", "GET e", "충돌했던 키 조회", "hash")

    banner("Step 3/8 — LRU 순서와 삭제")
    run("3-1", "GET a", "최근 사용 순서 변경")
    run("3-2", "EXISTS b", "존재 확인과 LRU 순서 비교")
    run("3-3", "DEL c", "키 삭제와 메모리 변화")
    run("3-4", "DEL c", "이미 삭제한 키 다시 삭제")
    run("3-5", "GET ghost", "없는 키 조회")

    banner("Step 4/8 — 메모리 한도와 LRU 자동 제거")
    run("4-1", "CONFIG SET maxmemory 15", "현재 15바이트를 메모리 한도로 설정")
    run("4-2", "SET d 4444", "한도 초과 삽입과 LRU 제거")
    run("4-3", "INFO memory", "메모리와 제거 횟수 확인")
    run("4-4", "GET b", "제거된 키 조회")
    run("4-5", "SET huge-key huge-value", "단일 엔트리 크기 초과 (OOM)")
    run("4-6", "CONFIG SET maxmemory 0", "후속 시연을 위해 메모리 한도 해제")

    banner("Step 5/8 — TTL과 최소 힙")
    print("TTL은 시연용 시계 주입: 실제 엔진 만료 로직을 사용하며 시간은 명시적으로 전진한다.")
    run("5-1", "SET session token", "만료 대상 저장", "ttl")
    run("5-2", "EXPIRE session 5", "session 만료 설정", "ttl")
    run("5-3", "EXPIRE a 2", "더 빠른 만료 시각 삽입", "ttl")
    run("5-4", "TTL a", "남은 시간 조회", "ttl")
    pause("[5-5] 시연 시계를 3초 전진 (Redis 명령 아님)")
    clock.seconds += 3
    snapshot("ttl")
    run("5-6", "GET a", "만료 키 접근과 지연 삭제", "ttl")
    run("5-7", "TTL a", "삭제된 키 TTL 확인", "ttl")
    run("5-8", "TTL session", "아직 유효한 키 TTL 확인", "ttl")
    run("5-9", "SET session token2", "덮어쓰기로 TTL 초기화", "ttl")
    run("5-10", "TTL session", "만료 없음 확인", "ttl")
    pause("[5-11] 시연 시계를 3초 더 전진 (Redis 명령 아님)")
    clock.seconds += 3
    snapshot("ttl")
    run("5-12", "DBSIZE", "힙의 만료 및 낡은 항목 정리", "ttl")
    run("5-13", "EXPIRE ghost 10", "없는 키에 만료 설정", "ttl")

    banner("Step 6/8 — 키 정렬 (BST 확장)")
    run("6-1", "SET user:10 x", "정렬 비교용 키 저장")
    run("6-2", "SET user:2 y", "두 번째 정렬 비교용 키 저장")
    run("6-3", "SET user:1 z", "세 번째 정렬 비교용 키 저장")
    run("6-4", "KEYS", "해시 버킷 순서 조회", "hash")
    run("6-5", "SORTEDKEYS", "실제 BST 중위 순회 결과 비교")

    banner("Step 7/8 — Pub/Sub")
    run("7-1", "SUBSCRIBE news", "첫 번째 구독자 등록", "pubsub")
    run("7-2", "SUBSCRIBE news", "두 번째 구독자 등록", "pubsub")
    run("7-3", 'PUBLISH news "hello world"', "첫 메시지 발행", "pubsub")
    run("7-4", 'PUBLISH news "second message"', "두 번째 메시지 발행", "pubsub")
    run("7-5", "PUBSUB CHANNELS", "채널 목록", "pubsub")
    run("7-6", "PUBSUB NUMSUB news", "구독자 수 확인", "pubsub")
    run("7-7", "PUBSUB QUEUE news", "대기 메시지 조회", "pubsub")
    run("7-8", "PUBSUB DRAIN news", "FIFO 소비 후 큐 변화", "pubsub")
    run("7-9", "PUBLISH empty-channel hello", "구독자 없는 채널 발행", "pubsub")

    banner("Step 8/8 — 표준 오류 및 종료")
    run("8-1", "HELLO", "잘못된 명령")
    run("8-2", "GET", "잘못된 인자 수")
    run("8-3", "CONFIG SET maxmemory abc", "잘못된 정수")
    run("8-4", "exit", "종료")
    banner("시연 완료")
    print("별도 자동 검증: python3 test/verify_b5_1.py")

try:
    main()
except KeyboardInterrupt:
    print("\n시연 종료")
    sys.exit(130)
finally:
    if terminal:
        terminal.close()
PY_DEMO
