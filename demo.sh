#!/usr/bin/env bash
# ==============================================================================
# B5-1 CLI Mini Redis — 평가자용 대화형 시연 러너
#
#   Step 1  자료구조 밑바닥 — 이중 연결 리스트 · 체이닝 해시맵 · 최소 힙
#   Step 2  String 명령 6종 — SET / GET / DEL / EXISTS / DBSIZE / KEYS
#   Step 3  메모리 관리와 LRU 자동 제거 — CONFIG SET maxmemory · INFO memory
#   Step 4  TTL — EXPIRE · TTL (실제 시간 경과 후 만료)
#   Step 5  보너스 5종 — 동적 배열 · 이진 트리 · BST · Pub/Sub
#   Step 6  자체 채점 — test/verify_b5_1.py (100점 무인)
#
# 사용법:
#   bash demo.sh                     # 엔터(Enter)를 누르며 단계 및 CLI 명령별 진행
#   bash demo.sh --non-interactive   # 무인 스모크 테스트 (CI/자동 검증용)
# ==============================================================================
set -e

CYAN='\033[0;36m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BOLD='\033[1m'
NC='\033[0m'

INTERACTIVE=1
for arg in "$@"; do
    case "$arg" in
        --non-interactive|-y|--yes) INTERACTIVE=0 ;;
        -h|--help)
            echo "사용법: bash demo.sh [--non-interactive]"
            exit 0 ;;
    esac
done

if command -v python3 >/dev/null 2>&1; then
    PYTHON=python3
elif command -v python >/dev/null 2>&1; then
    PYTHON=python
else
    echo "[FAIL] Python 3가 필요합니다." >&2
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

pause_step() {
    echo ""
    if [ "$INTERACTIVE" -eq 1 ] && [ -t 0 ]; then
        printf "${YELLOW}▶ [엔터(Enter)]를 누르면 다음 단계로 진행합니다...${NC}\n"
        read -r
    else
        printf "${CYAN}▶ (비대화형 모드 — 자동 진행)${NC}\n"
    fi
}

step_banner() {
    echo ""
    printf "${BOLD}${CYAN}======================================================================${NC}\n"
    printf "${BOLD}${CYAN} %s${NC}\n" "$1"
    printf "${BOLD}${CYAN}======================================================================${NC}\n"
}

# 실제 CLI execute()를 호출하며 명령별 프롬프트와 응답을 표시한다.
run_commands() {
    "$PYTHON" - "$INTERACTIVE" "$1" <<'PY_CLI'
import sys
from miniredis.cli import PROMPT, execute
from miniredis.engine import MiniRedis

engine = MiniRedis()
terminal = None
if sys.argv[1] == "1":
    try:
        terminal = open("/dev/tty", "r")
    except OSError:
        pass
print("\n[새 MiniRedis 세션 — 빈 저장소, 기본 설정]", flush=True)
try:
    for command in sys.argv[2].splitlines():
        if terminal is not None:
            print("▶ [Enter] 다음 명령 실행: " + command, flush=True)
            if not terminal.readline():
                raise SystemExit(130)
        print(PROMPT + command, flush=True)
        lines, should_exit = execute(engine, command)
        for line in lines:
            print(line, flush=True)
        if should_exit:
            break
finally:
    if terminal is not None:
        terminal.close()
PY_CLI
}

printf "${BOLD}${CYAN}======================================================================${NC}\n"
printf "${BOLD}${CYAN} 🧰 B5-1 CLI Mini Redis — 자료구조 밑바닥 · LRU · TTL 시연${NC}\n"
printf "${BOLD}${CYAN}    dict/set/collections 없이 직접 구현한 키-값 저장소${NC}\n"
printf "${BOLD}${CYAN}======================================================================${NC}\n"
printf "  Python : %s\n" "$($PYTHON --version 2>&1)"
printf "  작업 경로: %s\n" "$SCRIPT_DIR"
printf "  금지 자료형 검사: Step 6에서 확인\n"

pause_step

# ── Step 1 / 6 ───────────────────────────────────────────────────────────────
step_banner "Step 1 / 6 — 자료구조 밑바닥: 이중 연결 리스트 · 체이닝 해시맵 · 최소 힙"
printf "${YELLOW}[이중 연결 리스트] 여섯 연산은 모두 O(1) — 포인터만 바꾼다${NC}\n"
"$PYTHON" - <<'PY'
from miniredis.linked_list import DoublyLinkedList

listed = DoublyLinkedList()
listed.insert_back("b")
listed.insert_front("a")
listed.insert_back("c")
print("  insert_front/insert_back →", listed.to_list())

node = listed.head.next          # 'b' 노드
listed.move_to_front(node)
print("  move_to_front('b')       →", listed.to_list(), "(head =", listed.head.data, ")")

listed.remove_node(listed.tail)  # 마지막 노드 O(1) 제거
print("  remove_node(tail)        →", listed.to_list(), f"(size={listed.size()})")
PY

printf "\n${YELLOW}[체이닝 해시맵] 직접 만든 해시 + 버킷 2배 리해싱 (로드 팩터 0.75)${NC}\n"
"$PYTHON" - <<'PY'
from miniredis.hashmap import HashMap

table = HashMap(4)
for index in range(3):
    table.put(f"user:{index}", index)
print(f"  3개 삽입: 버킷 {table.bucket_count()}개, 로드 팩터 {table.load_factor():.2f}")
table.put("user:3", 3)
print(f"  4개 삽입: 버킷 {table.bucket_count()}개로 2배 확장, 재해싱 {table.rehash_count()}회")

# 같은 버킷에 떨어지는 두 키를 찾아 충돌 체이닝을 보여 준다.
seen = [None] * 8
pair = None
for index in range(400):
    candidate = f"collide:{index}"
    slot = HashMap.hash_key(candidate) % 8
    if seen[slot] is not None:
        pair = (seen[slot], candidate, slot)
        break
    seen[slot] = candidate
probe = HashMap(8)
if pair:
    left, right, slot = pair
    probe.put(left, "L")
    probe.put(right, "R")
    print(f"  충돌 쌍 {left} / {right} → 버킷[{slot}] 체인 길이 {probe.bucket_length(slot)} (둘 다 조회 가능: {probe.get(left)}, {probe.get(right)})")
PY

printf "\n${YELLOW}[최소 힙] 루트가 항상 최솟값 — TTL 만료 시각 관리에 사용${NC}\n"
"$PYTHON" - <<'PY'
from miniredis.minheap import MinHeap

heap = MinHeap()
for value in (5, 3, 8, 1):
    heap.push(value)
popped = []
while heap.size() > 0:
    popped.append(heap.pop())
print("  push 5,3,8,1 → pop 순서:", popped)

ttl_heap = MinHeap()
ttl_heap.push((300.0, "user:3"))
ttl_heap.push((100.0, "user:1"))
ttl_heap.push((200.0, "user:2"))
print("  (expire_at, key) 힙 peek →", ttl_heap.peek(), "(가장 빨리 만료되는 키)")
PY
printf "\n${GREEN}✔ 세 자료구조 모두 내장 dict/set 없이 동작하며, 삽입·삭제가 O(1)/O(log n) 입니다.${NC}\n"
pause_step

# ── Step 2 / 6 ───────────────────────────────────────────────────────────────
step_banner "Step 2 / 6 — String 명령 6종: SET · GET · DEL · EXISTS · DBSIZE · KEYS"
run_commands 'SET user:1 "Alice"
SET user:2 Bob
GET user:1
GET user:2
EXISTS user:1
EXISTS user:9
DBSIZE
KEYS
DEL user:2
DEL user:2
DBSIZE
SET greeting "Hello World"
GET greeting
GET user:9
HELLO
GET
CONFIG SET maxmemory abc'
printf "\n${GREEN}✔ 값은 큰따옴표/공백 없이 모두 허용되고, 출력은 Redis 스타일(OK/\"value\"/(integer) N/(nil))입니다.${NC}\n"
pause_step

# ── Step 3 / 6 ───────────────────────────────────────────────────────────────
step_banner "Step 3 / 6 — 메모리 관리 + LRU 자동 제거 (미션 §8 예시 그대로)"
printf "maxmemory=30 에 11+9+13=33 바이트를 넣으면, 가장 오래된 user:1(11바이트)이 제거되어 22 바이트가 남습니다.\n"
run_commands 'CONFIG SET maxmemory 30
SET user:1 "Alice"
SET user:2 "Bob"
SET user:3 "Charlie"
GET user:1
INFO memory
KEYS
DBSIZE'
printf "\n${YELLOW}[LRU 순서 확인] GET 으로 최근 사용을 바꾸면 제거 대상이 달라집니다${NC}\n"
run_commands 'CONFIG SET maxmemory 18
SET a 1111
SET b 2222
SET c 3333
GET a
SET d 4444
KEYS
INFO memory'
printf "${YELLOW}[OOM] 단일 엔트리가 maxmemory 보다 크면 저장하지 않습니다${NC}\n"
run_commands 'CONFIG SET maxmemory 5
SET huge-key huge-value
INFO memory'
printf "\n${GREEN}✔ used_memory = Σ(len(utf8(key))+len(utf8(value))) 이고, 초과분은 LRU tail 부터 제거됩니다.${NC}\n"
pause_step

# ── Step 4 / 6 ───────────────────────────────────────────────────────────────
step_banner "Step 4 / 6 — TTL: EXPIRE · TTL (힙 기반 만료 관리)"
printf "EXPIRE 2 후 TTL 을 확인하고, 실제로 2.2초를 기다린 뒤 같은 세션에서 다시 조회합니다.\n"
"$PYTHON" - "$INTERACTIVE" <<'PY'
import sys
import time
from miniredis.cli import PROMPT, execute
from miniredis.engine import MiniRedis

engine = MiniRedis()
terminal = None
if sys.argv[1] == "1":
    try:
        terminal = open("/dev/tty", "r")
    except OSError:
        pass

def pause(description):
    print("▶ " + ("[Enter] " if terminal else "") + description, flush=True)
    if terminal and not terminal.readline():
        raise SystemExit(130)

def send(command):
    print(PROMPT + command, flush=True)
    lines, _ = execute(engine, command)
    for line in lines:
        print(line, flush=True)

try:
    print("[새 MiniRedis 세션 — 빈 저장소, 기본 설정]")
    pause("session 저장")
    send("SET session token")
    pause("만료 설정 및 최초 TTL 조회 (연속 실행)")
    send("EXPIRE session 2")
    send("TTL session")
    print("  (2.2초 대기…)", flush=True)
    time.sleep(2.2)
    for command in ("GET session", "TTL session", "EXISTS session",
                    "EXPIRE ghost 10", "SET permanent value", "TTL permanent",
                    "EXPIRE permanent 60", "SET permanent value2", "TTL permanent", "exit"):
        pause("다음 명령 실행: " + command)
        send(command)
finally:
    if terminal:
        terminal.close()
PY
printf "\n${GREEN}✔ 만료된 키는 조회 시 삭제되고 (nil)/-2 로 처리되며, 만료 없음은 -1 입니다.${NC}\n"
pause_step

# ── Step 5 / 6 ───────────────────────────────────────────────────────────────
step_banner "Step 5 / 6 — 보너스 5종: 동적 배열 · 이진 트리 · BST · Pub/Sub"
printf "${YELLOW}[보너스 1] 동적 배열의 capacity 2배 확장${NC}\n"
"$PYTHON" - <<'PY'
from miniredis.dynamic_array import DynamicArray

array = DynamicArray(2)
print(f"  시작 capacity={array.capacity()}")
array.append("a"); array.append("b")
print(f"  2개 → capacity={array.capacity()} (아직 가득)")
array.append("c")
print(f"  3개 → capacity={array.capacity()} (2배 확장), items={array.to_list()}")
PY

printf "\n${YELLOW}[보너스 3] 이진 트리 순회 (스택·큐를 직접 구현한 리스트로)${NC}\n"
"$PYTHON" - <<'PY'
from miniredis.binary_tree import BinaryTree

tree = BinaryTree()
for value in ("A", "B", "C", "D", "E", "F", "G"):
    tree.insert_level_order(value)
print("  레벨 순서 삽입:", tree.level_order())
print("  전위:", tree.preorder())
print("  중위:", tree.inorder())
print("  후위:", tree.postorder())
print("  높이:", tree.height())
PY

printf "\n${YELLOW}[보너스 4] BST 삽입/삭제 후 중위 순회 = 오름차순${NC}\n"
"$PYTHON" - <<'PY'
from miniredis.bst import BST

tree = BST()
for key in ("m", "c", "x", "a", "f"):
    tree.insert(key, key.upper())
print("  삽입 후 중위:", tree.inorder_keys())
tree.delete("m")
print("  delete('m') 후 중위:", tree.inorder_keys())
print("  search('c') =", tree.search("c"), "/ min =", tree.min_key(), "/ max =", tree.max_key())
PY

printf "\n${YELLOW}[보너스 5] Pub/Sub — 구독자별 버퍼는 직접 구현한 큐${NC}\n"
run_commands 'SUBSCRIBE news
SUBSCRIBE news
PUBLISH news "hello subscribers"
PUBSUB CHANNELS
PUBSUB NUMSUB news
PUBSUB QUEUE news
PUBSUB DRAIN news
PUBSUB QUEUE news
PUBLISH empty-channel hello'
printf "${YELLOW}[확장] SORTEDKEYS — BST 중위 순회로 키 정렬${NC}\n"
run_commands 'SET user:10 x
SET user:2 y
SET user:1 z
KEYS
SORTEDKEYS'
printf "\n${GREEN}✔ 보너스 5종이 코드와 CLI 양쪽에서 확인되었습니다.${NC}\n"
pause_step

# ── Step 6 / 6 ───────────────────────────────────────────────────────────────
step_banner "Step 6 / 6 — 자체 검증: test/verify_b5_1.py (100점 무인 채점)"
"$PYTHON" test/verify_b5_1.py

echo ""
printf "${BOLD}${CYAN}======================================================================${NC}\n"
printf "${BOLD}${CYAN} ✅ 시연 완료 — 필수 명령 10종과 보너스 5종이 모두 동작했습니다.${NC}\n"
printf "${BOLD}${CYAN}======================================================================${NC}\n"
echo ""
if [ "$INTERACTIVE" -eq 1 ] && [ -t 0 ]; then
    printf "${YELLOW}▶ [엔터(Enter)]를 누르면 시연을 종료합니다...${NC}\n"
    read -r
fi
printf "${GREEN}✔ 종료.${NC}\n"
