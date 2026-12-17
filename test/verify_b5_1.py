#!/usr/bin/env python3
"""B5-1 'Mini Redis' 100점 무인 기계 채점기 (Zero-Dependency).

`python3 test/verify_b5_1.py` 한 줄로 아래 9개 블록을 채점한다.
100점이면 종료 코드 0, 아니면 1.

  1. 산출물·정적 규칙            (15)  필수 파일 16종, 모듈 분리, dict/set/collections 0건(AST), 외부 라이브러리 0건
  2. 이중 연결 리스트            (10)  여섯 O(1) 연산, 앞/뒤/중간 조작, 메서드 내부 반복문 0건
  3. 체이닝 해시맵               (12)  put/get/remove/contains/keys/size, 충돌 체이닝, 로드팩터 0.75 → 버킷 2배
  4. 최소 힙                     ( 8)  push/pop/peek/size, (expire_at, key) 튜플, heapify_up/down, 힙 성질
  5. String 명령 6종             (15)  SET/GET/DEL/EXISTS/DBSIZE/KEYS, 만료 선확인, TTL 초기화, LRU 갱신 조건
  6. 메모리 + LRU               (15)  CONFIG SET/INFO memory, used_memory 공식, LRU 제거 순서, OOM, evicted
  7. TTL                        (10)  EXPIRE/TTL, -2/-1, 즉시 만료, 결정적 시계, 힙 lazy deletion
  8. CLI·에러 표준               ( 8)  프롬프트, exit/quit, 따옴표, 표준 에러 4종, 대소문자 무시
  9. 보너스 5종                  ( 7)  동적 배열, 스택/큐/덱 문서, 이진 트리 순회, BST, Pub/Sub

이 채점기는 제출자가 쓴 다른 산출물의 주장을 신뢰하지 않는다. 모듈을 직접 import 해 관측한 값과,
`python3 main.py` 를 subprocess 로 실행해 얻은 출력만으로 판정한다. TTL 은 가짜 시계를 주입해
시간 의존 없이 판정한다.
"""

from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

BASE = Path(__file__).resolve().parent.parent
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

PYTHON = sys.executable
PROMPT = "mini-redis> "

#: 미션 §7 이 금지한 내장 자료형/모듈
FORBIDDEN_NAMES = ("dict", "set", "frozenset", "collections", "defaultdict", "OrderedDict", "Counter")
#: 표준 라이브러리 허용 목록(외부 패키지 0건 확인)
ALLOWED_IMPORTS = {
    "sys",
    "os",
    "time",
    "math",
    "re",
    "json",
    "ast",
    "subprocess",
    "pathlib",
    "typing",
    "datetime",
    "urllib",
    "argparse",
    "hashlib",
    "miniredis",  # 자체 패키지
}

REQUIRED_FILES = [
    "main.py",
    "README.md",
    "CONTRIBUTING.md",
    "demo.sh",
    "miniredis/__init__.py",
    "miniredis/dynamic_array.py",
    "miniredis/linked_list.py",
    "miniredis/hashmap.py",
    "miniredis/minheap.py",
    "miniredis/binary_tree.py",
    "miniredis/bst.py",
    "miniredis/pubsub.py",
    "miniredis/engine.py",
    "miniredis/cli.py",
    "test/verify_b5_1.py",
    "docs/MISSION.md",
    "docs/ORDER_SHEET.md",
    "docs/RTM.md",
    "docs/SUBMISSION.md",
    "docs/DEMO_SCENARIO.md",
    "docs/AUDIT_REPORT.md",
    "docs/PROJECT_MANIFEST.json",
    "docs/bonus/STACK_QUEUE_DEQUE.md",
    "pipeline/generate.py",
    "pipeline/cross_audit.py",
]

DATA_STRUCTURE_MODULES = [
    "miniredis/dynamic_array.py",
    "miniredis/linked_list.py",
    "miniredis/hashmap.py",
    "miniredis/minheap.py",
    "miniredis/binary_tree.py",
    "miniredis/bst.py",
    "miniredis/pubsub.py",
]


class Grader:
    """블록별 감점 방식을 쓰는 간단한 채점기."""

    BLOCK_TITLES = [
        "산출물·정적 규칙",
        "이중 연결 리스트",
        "체이닝 해시맵",
        "최소 힙",
        "String 명령 6종",
        "메모리 + LRU",
        "TTL",
        "CLI·에러 표준",
        "보너스 5종",
    ]

    def __init__(self) -> None:
        self.results: List[Tuple[int, int, str, bool, str]] = []

    def check(self, block: int, points: int, name: str, ok: bool, detail: str = "") -> bool:
        """항목 하나를 기록한다(블록 번호, 배점, 이름, 통과 여부, 근거)."""
        self.results.append((block, points, name, bool(ok), detail))
        return bool(ok)

    def block_score(self, block: int) -> Tuple[int, int]:
        earned = 0
        total = 0
        for b, points, _name, ok, _detail in self.results:
            if b != block:
                continue
            total += points
            if ok:
                earned += points
        return earned, total

    def total(self) -> Tuple[int, int]:
        earned = 0
        total = 0
        for block in range(1, len(self.BLOCK_TITLES) + 1):
            block_earned, block_total = self.block_score(block)
            earned += block_earned
            total += block_total
        return earned, total

    def report(self) -> int:
        print("=" * 78)
        print(" B5-1 Mini Redis — 100점 무인 기계 채점")
        print(f" 대상: {BASE}")
        print(f" Python: {sys.version.split()[0]}")
        print("=" * 78)
        for block in range(1, len(self.BLOCK_TITLES) + 1):
            earned, total = self.block_score(block)
            mark = "PASS" if earned == total else "FAIL"
            print(f"\n[{block}/{len(self.BLOCK_TITLES)}] {self.BLOCK_TITLES[block - 1]} — {earned}/{total}점 [{mark}]")
            for b, points, name, ok, detail in self.results:
                if b != block:
                    continue
                sign = "✔" if ok else "✘"
                suffix = f"  ({detail})" if detail else ""
                print(f"  {sign} {name} [{points}점]{suffix}")
        earned, total = self.total()
        print("\n" + "=" * 78)
        if earned == total == 100:
            print(" TOTAL 100/100 — ALL PASS")
        else:
            print(f" TOTAL {earned}/{total} — FAIL (미충족 항목을 확인하세요)")
        print("=" * 78)
        return 0 if earned == total == 100 else 1


# ── 실행·파싱 도우미 ─────────────────────────────────────────────────────────

def run_commands(commands: Sequence[str], timeout: int = 120) -> List[str]:
    """REPL 에 명령 목록을 표준입력으로 넣고, 명령별 출력 블록 목록을 돌려준다."""
    script = "\n".join(commands) + "\n"
    completed = subprocess.run(
        [PYTHON, "main.py"],
        input=script,
        capture_output=True,
        text=True,
        cwd=str(BASE),
        timeout=timeout,
    )
    stdout = completed.stdout
    chunks = stdout.split(PROMPT)
    outputs = []
    for chunk in chunks[1:]:
        outputs.append(chunk.rstrip("\n"))
    return outputs


def run_raw(commands: Sequence[str], timeout: int = 120):
    """REPL 을 실행하고 (stdout, stderr, 종료코드) 를 그대로 돌려준다."""
    script = "\n".join(commands) + "\n"
    completed = subprocess.run(
        [PYTHON, "main.py"],
        input=script,
        capture_output=True,
        text=True,
        cwd=str(BASE),
        timeout=timeout,
    )
    return completed.stdout, completed.stderr, completed.returncode


class FakeClock:
    """TTL 을 결정적으로 검증하기 위한 가짜 시계."""

    def __init__(self, start: float = 1000.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def module_path(relative: str) -> Path:
    return BASE / relative


def read_source(relative: str) -> str:
    return module_path(relative).read_text(encoding="utf-8")


# ── 블록 1: 산출물·정적 규칙 ─────────────────────────────────────────────────

def block_artifacts(grader: Grader) -> None:
    missing = [path for path in REQUIRED_FILES if not module_path(path).is_file()]
    grader.check(1, 2, "필수 산출물 25종 존재", not missing, "누락: " + ", ".join(missing) if missing else "")

    modules_missing = [path for path in DATA_STRUCTURE_MODULES if not module_path(path).is_file()]
    grader.check(
        1,
        2,
        "자료구조별 독립 모듈 분리(7모듈 + engine/cli)",
        not modules_missing,
        "누락: " + ", ".join(modules_missing) if modules_missing else "",
    )

    targets = ["main.py"] + [
        f"miniredis/{name}" for name in sorted(os.listdir(BASE / "miniredis")) if name.endswith(".py")
    ]
    hits: List[str] = []
    import_hits: List[str] = []
    for relative in targets:
        tree = ast.parse(read_source(relative))
        for node in ast.walk(tree):
            if isinstance(node, ast.Dict):
                hits.append(f"{relative}:{node.lineno} dict 리터럴")
            elif isinstance(node, ast.DictComp):
                hits.append(f"{relative}:{node.lineno} dict 컴프리헨션")
            elif isinstance(node, ast.Set):
                hits.append(f"{relative}:{node.lineno} set 리터럴")
            elif isinstance(node, ast.SetComp):
                hits.append(f"{relative}:{node.lineno} set 컴프리헨션")
            elif isinstance(node, ast.Name) and node.id in FORBIDDEN_NAMES:
                hits.append(f"{relative}:{node.lineno} 이름 {node.id}")
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    if root == "collections":
                        hits.append(f"{relative}:{node.lineno} import collections")
                    elif root not in ALLOWED_IMPORTS:
                        import_hits.append(f"{relative}:{node.lineno} import {alias.name}")
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    continue
                root = (node.module or "").split(".")[0]
                if root == "collections":
                    hits.append(f"{relative}:{node.lineno} from collections import ...")
                elif root not in ALLOWED_IMPORTS:
                    import_hits.append(f"{relative}:{node.lineno} from {node.module}")
    grader.check(1, 5, "dict/set/collections 사용 0건(AST)", not hits, "; ".join(hits[:4]))
    grader.check(1, 2, "외부 라이브러리 0건(표준 라이브러리만)", not import_hits, "; ".join(import_hits[:4]))

    stdout, _stderr, code = run_raw(["exit"])
    grader.check(
        1,
        3,
        "`python3 main.py` 즉시 실행 + 프롬프트",
        code == 0 and PROMPT in stdout,
        f"exit={code}, 프롬프트={'있음' if PROMPT in stdout else '없음'}",
    )

    docstring_missing: List[str] = []
    for relative in ["main.py"] + [f"miniredis/{name}" for name in sorted(os.listdir(BASE / "miniredis")) if name.endswith(".py")]:
        tree = ast.parse(read_source(relative))
        if not ast.get_docstring(tree):
            docstring_missing.append(f"{relative}: 모듈")
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and not ast.get_docstring(node):
                docstring_missing.append(f"{relative}: {node.name}")
    grader.check(1, 1, "모듈·클래스 docstring", not docstring_missing, "; ".join(docstring_missing[:4]))


# ── 블록 2: 이중 연결 리스트 ─────────────────────────────────────────────────

def block_linked_list(grader: Grader) -> None:
    from miniredis.linked_list import DoublyLinkedList

    listed = DoublyLinkedList()
    node_b = listed.insert_back("b")
    listed.insert_front("a")
    listed.insert_back("c")
    grader.check(
        2,
        2,
        "insert_front/insert_back + head/tail 순서",
        listed.to_list() == ["a", "b", "c"] and listed.head.data == "a" and listed.tail.data == "c",
        f"{listed.to_list()}",
    )

    front_value = listed.remove_front()
    back_value = listed.remove_back()
    grader.check(
        2,
        2,
        "remove_front/remove_back 값과 크기",
        (front_value, back_value, listed.size(), listed.to_list()) == ("a", "c", 1, ["b"]),
        f"{front_value}/{back_value}/{listed.to_list()}",
    )

    middle = DoublyLinkedList()
    for value in ("1", "2", "3", "4"):
        middle.insert_back(value)
    target = middle.head.next.next  # 3
    removed = middle.remove_node(target)
    grader.check(
        2,
        2,
        "remove_node(O(1)) 중간 노드 제거",
        removed == "3" and middle.to_list() == ["1", "2", "4"] and middle.size() == 3,
        f"{middle.to_list()}",
    )

    moved = DoublyLinkedList()
    for value in ("x", "y", "z"):
        moved.insert_back(value)
    tail_node = moved.tail
    moved.move_to_front(tail_node)
    grader.check(
        2,
        2,
        "move_to_front 로 MRU 이동",
        moved.to_list() == ["z", "x", "y"] and moved.head.data == "z" and moved.tail.data == "y",
        f"{moved.to_list()}",
    )

    tree = ast.parse(read_source("miniredis/linked_list.py"))
    looped: List[str] = []
    wanted = {"insert_front", "insert_back", "remove_front", "remove_back", "remove_node", "move_to_front"}
    for node in tree.body:
        if not isinstance(node, ast.ClassDef) or node.name != "DoublyLinkedList":
            continue
        for item in node.body:
            if not isinstance(item, ast.FunctionDef) or item.name not in wanted:
                continue
            for inner in ast.walk(item):
                if isinstance(inner, (ast.For, ast.While, ast.ListComp, ast.GeneratorExp)):
                    looped.append(f"{item.name}:{inner.lineno}")
    grader.check(2, 2, "여섯 핵심 연산 내부 반복문 0건(O(1) 구조 증거)", not looped, "; ".join(looped[:4]))


# ── 블록 3: 체이닝 해시맵 ────────────────────────────────────────────────────

def block_hashmap(grader: Grader) -> None:
    from miniredis.hashmap import HashMap

    table = HashMap()
    table.put("user:1", "Alice")
    table.put("user:2", "Bob")
    updated = table.put("user:1", "Alicia")
    grader.check(
        3,
        2,
        "put/get + 같은 키 갱신",
        table.get("user:1") == "Alicia" and table.get("user:2") == "Bob" and updated is False,
        f"user:1={table.get('user:1')}, updated={updated}",
    )

    removed = table.remove("user:2")
    grader.check(
        3,
        2,
        "remove/contains/size",
        removed is True
        and table.contains("user:2") is False
        and table.contains("user:1") is True
        and table.size() == 1,
        f"size={table.size()}",
    )

    many = HashMap()
    for index in range(10):
        many.put(f"k{index}", index)
    keys = many.keys()
    grader.check(
        3,
        2,
        "keys() 전체 키 반환",
        len(keys) == 10 and "k0" in keys and "k9" in keys and many.get("k7") == 7,
        f"{len(keys)} keys",
    )

    # 충돌: 같은 버킷에 떨어지는 두 키를 찾아 체인 길이로 확인한다.
    colliding = HashMap(8)
    by_index: dict = {}
    first_pair = None
    for index in range(400):
        candidate = f"collide:{index}"
        slot = HashMap.hash_key(candidate) % 8
        if slot in by_index:
            first_pair = (by_index[slot], candidate, slot)
            break
        by_index[slot] = candidate
    if first_pair is None:
        grader.check(3, 2, "충돌 체이닝(같은 버킷 체인 길이 2)", False, "충돌 쌍을 찾지 못함")
    else:
        left, right, slot = first_pair
        colliding.put(left, "L")
        colliding.put(right, "R")
        grader.check(
            3,
            2,
            "충돌 체이닝(같은 버킷 체인 길이 2)",
            colliding.bucket_length(slot) == 2
            and colliding.get(left) == "L"
            and colliding.get(right) == "R"
            and colliding.size() == 2,
            f"bucket[{slot}]={colliding.bucket_length(slot)}",
        )

    growth = HashMap(4)
    growth.put("a", 1)
    growth.put("b", 2)
    growth.put("c", 3)
    before = growth.bucket_count()
    growth.put("d", 4)
    after = growth.bucket_count()
    grader.check(
        3,
        3,
        "로드 팩터 0.75 초과 시 버킷 2배 + 재해싱",
        before == 4 and after == 8 and growth.rehash_count() == 1 and len(growth.keys()) == 4,
        f"{before}→{after}, rehash={growth.rehash_count()}",
    )

    grader.check(
        3,
        1,
        "직접 설계 해시 함수(결정적·분산)",
        isinstance(HashMap.__dict__.get("hash_key"), staticmethod)
        and HashMap.hash_key("abc") == HashMap.hash_key("abc")
        and HashMap.hash_key("abc") != HashMap.hash_key("abd")
        and HashMap.hash_key("가") != HashMap.hash_key("나"),
        f"hash('abc')={HashMap.hash_key('abc')}",
    )


# ── 블록 4: 최소 힙 ──────────────────────────────────────────────────────────

def block_minheap(grader: Grader) -> None:
    from miniredis.minheap import MinHeap

    heap = MinHeap()
    for value in (5, 1, 9, 3, 7, 2):
        heap.push(value)
    ordered = [heap.pop(), heap.pop(), heap.pop(), heap.pop(), heap.pop(), heap.pop()]
    grader.check(
        4,
        3,
        "push/pop/peek/size 오름차순",
        ordered == [1, 2, 3, 5, 7, 9] and heap.size() == 0 and heap.peek() is None,
        f"{ordered}",
    )

    ttl_heap = MinHeap()
    ttl_heap.push((300.0, "user:3"))
    ttl_heap.push((100.0, "user:1"))
    ttl_heap.push((200.0, "user:2"))
    first = ttl_heap.pop()
    grader.check(
        4,
        2,
        "(expire_at, key) 튜플 엔트리 비교",
        first == (100.0, "user:1") and ttl_heap.peek() == (200.0, "user:2"),
        f"first={first}",
    )

    grader.check(
        4,
        2,
        "_heapify_up/_heapify_down 구현",
        hasattr(MinHeap, "_heapify_up") and hasattr(MinHeap, "_heapify_down") and callable(getattr(MinHeap, "_heapify_down")),
        "",
    )

    bulk = MinHeap()
    for value in (13, 4, 8, 1, 17, 6, 11, 2, 9, 5):
        bulk.push(value)
    array = bulk.to_list()
    ok = True
    index = 0
    while index < len(array):
        left = index * 2 + 1
        right = index * 2 + 2
        if left < len(array) and array[left] < array[index]:
            ok = False
        if right < len(array) and array[right] < array[index]:
            ok = False
        index += 1
    grader.check(4, 1, "힙 성질(부모 ≤ 자식) 유지", ok, f"depth={bulk.depth()}")


# ── 블록 5: String 명령 6종 ──────────────────────────────────────────────────

def block_string_commands(grader: Grader) -> None:
    outputs = run_commands(
        [
            'SET greeting "Hello World"',
            "SET user:1 Alice",
            "GET greeting",
            "GET user:1",
            "GET missing",
            "DEL user:1",
            "DEL user:1",
            "EXISTS greeting",
            "EXISTS user:1",
            "DBSIZE",
            "KEYS",
            "SET greeting v2",
            "EXPIRE greeting 100",
            "SET greeting v3",
            "TTL greeting",
            "exit",
        ]
    )

    grader.check(
        5,
        2,
        "SET + 따옴표 값 + GET",
        outputs[0] == "OK" and outputs[1] == "OK" and outputs[2] == '"Hello World"' and outputs[3] == '"Alice"',
        f"{outputs[2]!r}, {outputs[3]!r}",
    )
    grader.check(5, 1, "GET 없는 키 (nil)", outputs[4] == "(nil)", outputs[4])
    grader.check(
        5,
        2,
        "DEL 1/0",
        outputs[5] == "(integer) 1" and outputs[6] == "(integer) 0",
        f"{outputs[5]} / {outputs[6]}",
    )
    grader.check(
        5,
        1,
        "EXISTS 1/0",
        outputs[7] == "(integer) 1" and outputs[8] == "(integer) 0",
        f"{outputs[7]} / {outputs[8]}",
    )
    grader.check(5, 2, "DBSIZE", outputs[9] == "(integer) 1", outputs[9])
    grader.check(
        5,
        2,
        'KEYS 형식(1. "key")',
        outputs[10].strip() == '1. "greeting"',
        outputs[10].replace("\n", " | "),
    )
    grader.check(
        5,
        2,
        "SET 덮어쓰기 시 TTL 초기화",
        outputs[12] == "(integer) 1" and outputs[14] == "(integer) -1",
        f"EXPIRE={outputs[12]}, TTL={outputs[14]}",
    )

    empty = run_commands(["KEYS", "exit"])
    grader.check(5, 1, "KEYS 비었을 때 (empty array)", empty[0].strip() == "(empty array)", empty[0])

    # 만료 선확인 + GET 성공 시에만 LRU 갱신(엔진 직접 관측)
    from miniredis.engine import MiniRedis

    clock = FakeClock()
    engine = MiniRedis(clock=clock)
    engine.set("temp", "v")
    engine.expire("temp", 5)
    clock.advance(6)
    expired_value = engine.get("temp")
    grader.check(
        5,
        1,
        "만료 키 GET → (nil) + 구조에서 삭제",
        expired_value is None and engine.dbsize() == 0 and engine.ttl("temp") == -2,
        f"value={expired_value}, dbsize={engine.dbsize()}",
    )

    lru_engine = MiniRedis()
    lru_engine.set("a", "1")
    lru_engine.set("b", "2")
    before_order = lru_engine.lru_keys()
    lru_engine.get("a")
    after_order = lru_engine.lru_keys()
    lru_engine.get("missing")
    after_miss = lru_engine.lru_keys()
    grader.check(
        5,
        1,
        "GET 성공 시에만 LRU 갱신(실패는 불변)",
        before_order == ["b", "a"] and after_order == ["a", "b"] and after_miss == ["a", "b"],
        f"{before_order}→{after_order}, miss={after_miss}",
    )


# ── 블록 6: 메모리 + LRU ─────────────────────────────────────────────────────

def block_memory(grader: Grader) -> None:
    outputs = run_commands(
        [
            "CONFIG SET maxmemory 30",
            'SET user:1 "Alice"',
            'SET user:2 "Bob"',
            'SET user:3 "Charlie"',
            "GET user:1",
            "INFO memory",
            "KEYS",
            "DBSIZE",
            "exit",
        ]
    )
    grader.check(6, 1, "CONFIG SET maxmemory 30 → OK", outputs[0] == "OK", outputs[0])
    info_lines = outputs[5].strip().split("\n")
    grader.check(
        6,
        4,
        "미션 §8 시나리오(used_memory 22 / evicted 1 / user:1 nil)",
        outputs[4] == "(nil)"
        and info_lines[0] == "used_memory:22"
        and info_lines[2] == "evicted_keys:1"
        and sorted(outputs[6].strip().split("\n")) == ['1. "user:2"', '2. "user:3"'],
        " | ".join(info_lines),
    )
    grader.check(
        6,
        2,
        "INFO memory 3항목 형식",
        len(info_lines) == 3
        and info_lines[0].startswith("used_memory:")
        and info_lines[1] == "maxmemory:30"
        and info_lines[2].startswith("evicted_keys:"),
        " | ".join(info_lines),
    )

    from miniredis.engine import MiniRedis, OutOfMemoryError

    engine = MiniRedis()
    engine.set("가나다", "라마바")  # UTF-8 3바이트 × 6글자 = 18
    expected = len("가나다".encode("utf-8")) + len("라마바".encode("utf-8"))
    grader.check(
        6,
        2,
        "used_memory = Σ(len(utf8(key))+len(utf8(value)))",
        engine.used_memory() == expected == 18,
        f"used={engine.used_memory()}, expected={expected}",
    )

    order_engine = MiniRedis()
    order_engine.config_set_maxmemory("18")
    order_engine.set("a", "1111")  # 5
    order_engine.set("b", "2222")  # 5
    order_engine.set("c", "3333")  # 5
    order_engine.get("a")  # a 를 MRU 로
    order_engine.set("d", "4444")  # 20 > 18 → LRU(b) 제거
    kept = order_engine.keys()
    grader.check(
        6,
        2,
        "LRU(가장 오래된 키)부터 제거",
        "b" not in kept and "a" in kept and "c" in kept and "d" in kept and order_engine.evicted_keys() == 1,
        f"keys={sorted(kept)}, evicted={order_engine.evicted_keys()}",
    )

    oom_engine = MiniRedis()
    oom_engine.config_set_maxmemory("5")
    raised = False
    try:
        oom_engine.set("long-key", "long-value")
    except OutOfMemoryError:
        raised = True
    grader.check(
        6,
        2,
        "단일 엔트리 초과 → 저장 안 함 + OOM",
        raised and oom_engine.dbsize() == 0 and oom_engine.used_memory() == 0,
        f"raised={raised}, dbsize={oom_engine.dbsize()}",
    )

    shrink = MiniRedis()
    shrink.set("k", "v")
    before = shrink.used_memory()
    shrink.delete("k")
    grader.check(6, 1, "DEL 후 used_memory 감소", before == 2 and shrink.used_memory() == 0, f"{before}→{shrink.used_memory()}")

    repeat = MiniRedis()
    repeat.config_set_maxmemory("6")
    repeat.set("a", "1111")
    repeat.set("b", "2222")
    repeat.set("c", "3333")
    repeat.set("a", "1111")
    grader.check(
        6,
        1,
        "evicted_keys 누적 카운트",
        repeat.evicted_keys() >= 2,
        f"evicted={repeat.evicted_keys()}",
    )


# ── 블록 7: TTL ──────────────────────────────────────────────────────────────

def block_ttl(grader: Grader) -> None:
    from miniredis.engine import MiniRedis

    clock = FakeClock()
    engine = MiniRedis(clock=clock)
    engine.set("session", "token")

    grader.check(
        7,
        1,
        "TTL 만료 시간 없음 → -1",
        engine.ttl("session") == -1,
        f"ttl={engine.ttl('session')}",
    )
    grader.check(
        7,
        1,
        "EXPIRE 없는 키 → 0",
        engine.expire("ghost", 10) == 0,
        "",
    )

    set_result = engine.expire("session", 30)
    immediate = engine.ttl("session")
    grader.check(
        7,
        2,
        "EXPIRE 1 + TTL 남은 초(올림)",
        set_result == 1 and immediate == 30,
        f"expire={set_result}, ttl={immediate}",
    )

    clock.advance(10)
    mid = engine.ttl("session")
    grader.check(7, 1, "시간 경과 후 TTL 감소", mid == 20, f"ttl={mid}")

    clock.advance(25)
    grader.check(
        7,
        2,
        "만료 후 TTL → -2 (데이터 정리)",
        engine.ttl("session") == -2 and engine.exists("session") == 0 and engine.dbsize() == 0,
        f"ttl={engine.ttl('session')}, dbsize={engine.dbsize()}",
    )

    immediate_engine = MiniRedis(clock=clock)
    immediate_engine.set("now", "v")
    zero = immediate_engine.expire("now", 0)
    negative_engine = MiniRedis(clock=clock)
    negative_engine.set("now", "v")
    negative = negative_engine.expire("now", -5)
    grader.check(
        7,
        2,
        "EXPIRE 0/음수 → 즉시 삭제 + 1",
        zero == 1 and negative == 1 and immediate_engine.exists("now") == 0 and negative_engine.exists("now") == 0,
        f"zero={zero}, negative={negative}",
    )

    heap_engine = MiniRedis(clock=clock)
    heap_engine.set("a", "1")
    heap_engine.expire("a", 10)
    heap_engine.set("a", "2")  # 덮어쓰기 → TTL 초기화(힙에는 낡은 엔트리)
    stale_ok = heap_engine.ttl("a") == -1
    clock.advance(20)
    stale_ok = stale_ok and heap_engine.exists("a") == 1
    grader.check(
        7,
        1,
        "힙 lazy deletion(덮어쓴 뒤 낡은 만료 엔트리 무시)",
        stale_ok,
        f"ttl={heap_engine.ttl('a')}, heap_size={heap_engine.ttl_heap_size()}",
    )


# ── 블록 8: CLI·에러 표준 ────────────────────────────────────────────────────

def block_cli(grader: Grader) -> None:
    stdout, _stderr, code = run_raw(["exit"])
    grader.check(8, 1, "프롬프트 `mini-redis> ` + exit 0", PROMPT in stdout and code == 0, f"exit={code}")

    _quit_stdout, _quit_stderr, quit_code = run_raw(["QUIT"])
    lower_stdout, _lower_stderr, lower_code = run_raw(["set lower:1 v", "get lower:1", "keys", "quit"])
    grader.check(
        8,
        1,
        "exit/quit 종료 + 명령 대소문자 무시",
        quit_code == 0
        and lower_code == 0
        and '"v"' in lower_stdout
        and '1. "lower:1"' in lower_stdout,
        f"quit={quit_code}, lower={lower_code}",
    )

    outputs = run_commands(
        [
            'SET "quoted key" "Hello World"',
            'GET "quoted key"',
            "HELLO",
            "GET",
            "CONFIG SET maxmemory abc",
            "EXPIRE missing abc",
            "CONFIG SET maxmemory 5",
            "SET big-entry-here 0123456789",
            'SET "unbalanced',
            "exit",
        ]
    )
    grader.check(8, 1, "큰따옴표·공백 값 파싱", outputs[1] == '"Hello World"', outputs[1])
    grader.check(
        8,
        1,
        "unknown command 문구",
        outputs[2] == "(error) ERR unknown command 'HELLO'",
        outputs[2],
    )
    grader.check(
        8,
        1,
        "wrong number of arguments 문구",
        outputs[3] == "(error) ERR wrong number of arguments for 'GET' command",
        outputs[3],
    )
    grader.check(
        8,
        1,
        "정수 오류 문구(CONFIG·EXPIRE)",
        outputs[4] == "(error) ERR value is not an integer or out of range"
        and outputs[5] == "(error) ERR value is not an integer or out of range",
        f"{outputs[4]} / {outputs[5]}",
    )
    grader.check(
        8,
        1,
        "OOM 문구",
        outputs[7] == "(error) OOM command not allowed when used_memory > 'maxmemory'",
        outputs[7],
    )
    grader.check(
        8,
        1,
        "닫히지 않은 따옴표 → (error) 프로토콜 오류",
        outputs[8].startswith("(error)"),
        outputs[8],
    )


# ── 블록 9: 보너스 5종 ───────────────────────────────────────────────────────

def block_bonus(grader: Grader) -> None:
    from miniredis.binary_tree import BinaryTree
    from miniredis.bst import BST
    from miniredis.dynamic_array import DynamicArray

    array = DynamicArray(2)
    array.append("a")
    array.append("b")
    grew = array.capacity()
    array.append("c")
    array.set(0, "A")
    removed = array.remove(1)
    grader.check(
        9,
        2,
        "동적 배열 append/get/set/remove + capacity 2배",
        grew == 2
        and array.capacity() == 4
        and array.get(0) == "A"
        and array.get(1) == "c"
        and removed == "b"
        and array.size() == 2,
        f"capacity {grew}→{array.capacity()}, items={array.to_list()}",
    )

    document = module_path("docs/bonus/STACK_QUEUE_DEQUE.md")
    text = document.read_text(encoding="utf-8") if document.is_file() else ""
    lowered = text.lower()
    grader.check(
        9,
        1,
        "STACK_QUEUE_DEQUE.md (스택/큐/덱 + 복잡도)",
        len(text) > 1500
        and all(token in lowered for token in ("스택", "큐", "덱"))
        and ("o(1)" in lowered or "o(n)" in lowered),
        f"{len(text)}자",
    )

    tree = BinaryTree()
    for value in ("A", "B", "C", "D", "E", "F", "G"):
        tree.insert_level_order(value)
    grader.check(
        9,
        1,
        "이진 트리 4순회(전위/중위/후위/레벨)",
        tree.preorder() == ["A", "B", "D", "E", "C", "F", "G"]
        and tree.inorder() == ["D", "B", "E", "A", "F", "C", "G"]
        and tree.postorder() == ["D", "E", "B", "F", "G", "C", "A"]
        and tree.level_order() == ["A", "B", "C", "D", "E", "F", "G"]
        and tree.height() == 3,
        f"level={tree.level_order()}",
    )

    search_tree = BST()
    for key in ("m", "c", "x", "a", "f"):
        search_tree.insert(key, key.upper())
    deleted = search_tree.delete("m")
    grader.check(
        9,
        1,
        "BST 삽입/탐색/삭제 + 중위 정렬",
        deleted is True
        and search_tree.search("c") == "C"
        and search_tree.contains("x") is True
        and search_tree.search("zzz") is None
        and search_tree.inorder_keys() == ["a", "c", "f", "x"]
        and search_tree.delete("zzz") is False,
        f"inorder={search_tree.inorder_keys()}",
    )

    from miniredis.pubsub import PubSubBroker

    broker = PubSubBroker()
    broker.subscribe("news")
    broker.subscribe("news")
    delivered = broker.publish("news", "hello")
    pending = broker.pending("news")
    drained = broker.drain("news")
    cli_outputs = run_commands(
        [
            "SUBSCRIBE news",
            "PUBLISH news hello",
            "PUBSUB QUEUE news",
            "PUBLISH other hello",
            "exit",
        ]
    )
    grader.check(
        9,
        2,
        "Pub/Sub(리스트 버퍼·PUBLISH/SUBSCRIBE CLI)",
        delivered == 2
        and len(pending) == 2
        and len(drained) == 2
        and broker.pending("news") == []
        and cli_outputs[0] == "(integer) 1"
        and cli_outputs[1] == "(integer) 1"
        and "subscriber-1 <- hello" in cli_outputs[2]
        and cli_outputs[3] == "(integer) 0",
        f"delivered={delivered}, cli={cli_outputs[:4]}",
    )


def main() -> int:
    grader = Grader()
    runners = [
        block_artifacts,
        block_linked_list,
        block_hashmap,
        block_minheap,
        block_string_commands,
        block_memory,
        block_ttl,
        block_cli,
        block_bonus,
    ]
    for runner in runners:
        try:
            runner(grader)
        except Exception as error:  # 채점 중 예외는 해당 블록 실패로 기록한다.
            block = runners.index(runner) + 1
            grader.check(block, 0, f"{runner.__name__} 실행 예외", False, f"{type(error).__name__}: {error}")
    return grader.report()


if __name__ == "__main__":
    sys.exit(main())
