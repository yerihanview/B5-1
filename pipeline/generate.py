#!/usr/bin/env python3
"""B5-1 무인(Headless) 초안 생성 파이프라인.

린 에이전틱 방법론(META_GUIDE v3.5) Step 3 Mode B 구현체.
내부 작업 지시서(`docs/ORDER_SHEET.md`)와 미션 원문(`docs/MISSION.md`)을
코디세이 Public API에 주입해 문서·모듈 초안을 만들고, 실행 메타데이터(모델·토큰·지연)를
`pipeline/runs/` 에 JSON으로 남긴다. 초안은 `pipeline/drafts/` 에만 쓰며,
사람이 검토·보정한 결과가 저장소의 공식 산출물이 된다.

초안은 생성 직후 `--check` 로 금지 자료형(dict/set/collections) AST 검사를 거친다.
이 검사 결과도 실행 메타데이터에 남겨, "초안을 그대로 믿지 않는다"는 규칙(ADR-008)을
기록으로 증명한다.

사용:
    export CODY_API_KEY=...      # 키는 저장소에 절대 기록하지 않는다 (ADR-016)
    python3 pipeline/generate.py --task all
    python3 pipeline/generate.py --task hashmap_module --model claude-sonnet-4
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

API_BASE = os.environ.get("CODY_API_BASE", "https://copa.codyssey.kr/v1")
#: 주력 → 대체 순. 게이트웨이가 실제 응답 모델을 응답 본문 `model` 필드에 적는다.
MODELS = ["claude-sonnet-4", "gpt-5.4-mini"]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DRAFTS = os.path.join(ROOT, "pipeline", "drafts")

COMMON_RULES = """
[절대 규칙]
- Python 3.8+ 표준 라이브러리만 쓴다. 네트워크·파일 영속성은 구현 범위가 아니다.
- `dict` 리터럴/`dict()`/dict 컴프리헨션, `set` 리터럴/`set()`/set 컴프리헨션, `import collections` 를
  코드에 절대 쓰지 않는다. 해시맵·캐시는 직접 구현한 체이닝 해시맵으로만 만든다.
  고정 길이·인덱스 접근용 `list` 만 저장소 원소로 제한적으로 쓴다.
- 각 자료구조는 독립 모듈로 분리하고, 공개 클래스·메서드에 한국어 docstring 을 단다.
- 문서의 수치는 실제로 실행해 확인한 값만 적는다. 확인하지 않은 값은 예시라고 밝힌다.
- 출력은 아래 형식만 사용한다. 인사말·요약·설명 문장을 덧붙이지 않는다.
- 파일 구분자는 정확히 다음 한 줄이다: === FILE: <상대경로> ===
- 각 파일 본문은 코드 펜스 없이 그대로 출력한다(펜스 금지).
- 한국어로 쓴다. 식별자·명령어·코드는 원문 그대로 둔다.
"""

TASKS = {
    "readme": (
        "README.md 초안을 생성하라.\n"
        "- 구성: 1) 미션 정보(요약·학습 목표·개발 환경/제약) 2) 수행 결과(산출물 표, 폴더 구조)\n"
        "  3) 개발 과정에서 추가로 결정한 사항 4) 한계 5) 미션 목표 충족 매트릭스 6) 실행 방법(REPL·demo·verify)\n"
        "- 실제 명령과 파일 경로만 쓴다: `python3 main.py`, `bash demo.sh`, `python3 test/verify_b5_1.py`\n"
        "- 표는 마크다운 파이프 표로, 요구사항과 구현 파일을 1:1로 연결한다.\n"
        "- 미션 §8 예시 시나리오(CONFIG SET maxmemory 30 → user:1~3 → LRU 제거 → INFO memory → TTL)를 실행 예로 넣는다.\n"
        "출력 파일: README.md"
    ),
    "demo_scenario": (
        "docs/DEMO_SCENARIO.md 초안을 생성하라.\n"
        "- 자동 시연(`bash demo.sh`, `--non-interactive`)과 수동 시연(터미널 직접 입력) 두 절차를 모두 담는다.\n"
        "- 수동 시연은 자료구조 확인 → SET/GET/DEL/EXISTS/DBSIZE/KEYS → CONFIG SET maxmemory/INFO memory\n"
        "  → EXPIRE/TTL → PUBLISH/SUBSCRIBE → 보너스(동적 배열·트리·BST) 순서.\n"
        "- 각 단계마다 '무엇을 확인하는가(검증 포인트)'를 한 줄씩 적는다.\n"
        "- 존재하지 않는 실행 출력을 단정하지 말고, 확인이 필요한 값은 <값> 자리표시자를 쓴다.\n"
        "출력 파일: docs/DEMO_SCENARIO.md"
    ),
    "submission": (
        "docs/SUBMISSION.md 초안을 생성하라.\n"
        "- 제출 서약(직접 구현·dict/set/collections 미사용·API 키 미포함), 산출물 링크 표, 검증 결과 재현 명령 3줄.\n"
        "- 제출자: 우광택 (@yerihanview), 저장소: https://github.com/yerihanview/B5-1\n"
        "출력 파일: docs/SUBMISSION.md"
    ),
    "stack_deque_doc": (
        "docs/bonus/STACK_QUEUE_DEQUE.md 초안을 생성하라(보너스 2).\n"
        "- 스택/큐/덱의 정의·연산·시간복잡도 표를 담는다.\n"
        "- 이 저장소에서의 재활용을 코드로 보여 준다: Pub/Sub 구독자 버퍼(큐), 해시맵 버킷 체인(리스트 순회),\n"
        "  커맨드 히스토리(덱), BFS 레벨 순회(큐). 실제 모듈 이름(DoublyLinkedList/DynamicArray)을 쓴다.\n"
        "- `dict`/`set`/`collections.deque` 를 쓰지 않고 직접 구현한 리스트로 대체했다는 점을 명시한다.\n"
        "출력 파일: docs/bonus/STACK_QUEUE_DEQUE.md"
    ),
    "hashmap_module": (
        "miniredis/hashmap.py 초안을 생성하라.\n"
        "- 체이닝 해시맵: 버킷 배열은 DynamicArray, 각 버킷은 DoublyLinkedList 재사용.\n"
        "- 메서드: put, get, remove, contains, keys, size. 로드 팩터 0.75 초과 시 버킷 2배 확장 + 재해싱.\n"
        "- FNV-1a 32bit 변형 해시 함수를 직접 구현하고 주석으로 근거를 적는다.\n"
        "- dict/set/collections 사용 금지. docstring 필수.\n"
        "출력 파일: miniredis/hashmap.py"
    ),
    "engine_module": (
        "miniredis/engine.py 초안을 생성하라.\n"
        "- MiniRedis 엔진: 데이터(HashMap), TTL(HashMap+MinHeap), LRU(DoublyLinkedList+HashMap 노드 인덱스).\n"
        "- set/get/delete/exists/dbsize/keys/config_set_maxmemory/info_memory/expire/ttl.\n"
        "- used_memory = Σ(len(utf8(key)) + len(utf8(value))). maxmemory 초과 시 tail부터 LRU 제거 + evicted 누적,\n"
        "  단일 엔트리 초과면 OOM 에러(저장 안 함).\n"
        "- 만료 선확인, SET 덮어쓰기 시 TTL 삭제, EXPIRE 0 이하 즉시 삭제.\n"
        "- 시계(clock) 주입 가능하게 만들어 TTL 테스트를 결정적으로 만든다.\n"
        "- dict/set/collections 사용 금지. docstring 필수.\n"
        "출력 파일: miniredis/engine.py"
    ),
    "cli_module": (
        "miniredis/cli.py 초안을 생성하라.\n"
        "- REPL: 프롬프트 `mini-redis> `, exit/quit/EOF 종료.\n"
        "- 큰따옴표 인식 토크나이저 직접 구현(닫히지 않은 따옴표는 프로토콜 오류).\n"
        "- 디스패치: SET/GET/DEL/EXISTS/DBSIZE/KEYS/CONFIG SET maxmemory/INFO memory/EXPIRE/TTL/PUBLISH/SUBSCRIBE/HELP.\n"
        "- 에러 문구 4종을 글자 단위로 일치시킨다: unknown command / wrong number of arguments /\n"
        "  value is not an integer or out of range / OOM command not allowed when used_memory > 'maxmemory'.\n"
        "- dict/set/collections 사용 금지(디스패치는 if/elif 체인). docstring 필수.\n"
        "출력 파일: miniredis/cli.py"
    ),
}

#: 초안 정적 검사에서 찾는 금지 노드
FORBIDDEN_CALLS = ("dict", "set", "frozenset", "defaultdict", "Counter", "OrderedDict")


def call_api(prompt: str, model: str, max_tokens: int = 8000) -> tuple:
    """코디세이 API 한 번 호출. 키는 환경변수에서만 읽는다."""
    key = os.environ.get("CODY_API_KEY", "")
    if not key:
        raise SystemExit("CODY_API_KEY 환경변수가 필요합니다. 키는 저장소에 기록하지 마세요.")
    body = json.dumps(
        {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
            "max_tokens": max_tokens,
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        f"{API_BASE}/chat/completions",
        data=body,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    started = time.time()
    with urllib.request.urlopen(request, timeout=600) as response:
        payload = json.loads(response.read().decode("utf-8"))
    elapsed = round(time.time() - started, 2)
    text = payload["choices"][0]["message"]["content"]
    meta = {
        "requested_model": model,
        "model": payload.get("model", model),
        "latency_s": elapsed,
        "usage": payload.get("usage", {}),
        "finish_reason": payload["choices"][0].get("finish_reason"),
    }
    return text, meta


def call_with_fallback(prompt: str, max_tokens: int = 8000, model: str | None = None) -> tuple:
    """주력 모델 → 대체 모델 순으로 재시도한다."""
    candidates = [model] if model else MODELS
    last_error = "unknown"
    for name in candidates:
        for attempt in range(1, 4):
            try:
                text, meta = call_api(prompt, name, max_tokens)
                meta["attempt"] = attempt
                return text, meta
            except urllib.error.HTTPError as error:
                detail = error.read().decode("utf-8", "replace")[:300]
                last_error = f"{name} HTTP {error.code}: {detail}"
                if error.code in (401, 403):
                    raise SystemExit(f"인증 실패: {last_error}")
                time.sleep(min(2 ** attempt, 8))
            except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError) as error:
                last_error = f"{name} {type(error).__name__}: {error}"
                time.sleep(min(2 ** attempt, 8))
    raise SystemExit(f"모든 모델 호출 실패: {last_error}")


def parse_files(text: str):
    """`=== FILE: path ===` 구분자로 초안 파일을 분리하고 코드 펜스를 제거한다."""
    parts = re.split(r"^===\s*FILE:\s*(.+?)\s*===\s*$", text, flags=re.MULTILINE)
    files = []
    for index in range(1, len(parts) - 1, 2):
        path = parts[index].strip().strip("`")
        body = parts[index + 1].strip("\n")
        body = re.sub(r"^```[a-zA-Z]*\n", "", body)
        body = re.sub(r"\n```\s*$", "", body)
        files.append((path, body.rstrip() + "\n"))
    return files


def static_draft_check(source: str) -> list:
    """초안 코드에 금지 자료형이 있는지 AST로 확인한다(있으면 초안을 그대로 쓰지 않는다)."""
    hits = []
    try:
        tree = ast.parse(source)
    except SyntaxError as error:
        return [f"syntax error: {error.msg} (line {error.lineno})"]
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            hits.append(f"line {node.lineno}: dict 리터럴")
        elif isinstance(node, ast.DictComp):
            hits.append(f"line {node.lineno}: dict 컴프리헨션")
        elif isinstance(node, ast.Set):
            hits.append(f"line {node.lineno}: set 리터럴")
        elif isinstance(node, ast.SetComp):
            hits.append(f"line {node.lineno}: set 컴프리헨션")
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] == "collections":
                    hits.append(f"line {node.lineno}: import collections")
        elif isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] == "collections":
            hits.append(f"line {node.lineno}: from collections import ...")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_CALLS:
            hits.append(f"line {node.lineno}: {node.func.id}() 호출")
    return hits


def write_drafts(files, task: str) -> list:
    """초안을 pipeline/drafts/<task>/ 아래에만 쓴다(공식 산출물을 덮어쓰지 않는다)."""
    written = []
    for path, content in files:
        if ".." in path or path.startswith("/"):
            raise SystemExit(f"비정상 경로 거부: {path}")
        target = os.path.join(DRAFTS, task, path)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
        written.append(os.path.relpath(target, ROOT))
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description="B5-1 무인 초안 생성 파이프라인")
    parser.add_argument("--task", default="all", choices=["all", *TASKS.keys()])
    parser.add_argument("--max-tokens", type=int, default=6000)
    parser.add_argument("--model", default=None, help="주력 모델 강제 지정(기본: claude-sonnet-4)")
    args = parser.parse_args()

    with open(os.path.join(ROOT, "docs", "ORDER_SHEET.md"), encoding="utf-8") as handle:
        order_sheet = handle.read()
    with open(os.path.join(ROOT, "docs", "MISSION.md"), encoding="utf-8") as handle:
        mission = handle.read()

    selected = list(TASKS) if args.task == "all" else [args.task]
    runs = []
    for name in selected:
        prompt = (
            "너는 코디세이 부트캠프 미션의 수석 엔지니어다. 아래 미션 원문과 내부 작업 지시서(ORDER_SHEET)를 "
            "100% 준수해 지정된 초안만 생성하라.\n\n"
            f"{COMMON_RULES}\n\n[MISSION]\n{mission}\n\n[ORDER_SHEET]\n{order_sheet}\n\n"
            f"[이번 작업]\n{TASKS[name]}"
        )
        text, meta = call_with_fallback(prompt, args.max_tokens, args.model)
        files = parse_files(text)
        if not files:
            raise SystemExit(f"[{name}] 파일 구획자를 찾지 못했습니다. 원문 앞부분: {text[:300]}")
        written = write_drafts(files, name)
        checks = []
        for relative in written:
            absolute = os.path.join(ROOT, relative)
            if not absolute.endswith(".py"):
                continue
            with open(absolute, encoding="utf-8") as handle:
                hits = static_draft_check(handle.read())
            checks.append({"file": relative, "forbidden": hits})
        meta.update({"task": name, "drafts": written, "draft_static_check": checks})
        runs.append(meta)
        forbidden_total = sum(len(item["forbidden"]) for item in checks)
        print(
            f"✔ {name}: {', '.join(written)} (요청 {meta['requested_model']} → 응답 {meta['model']}, "
            f"{meta['latency_s']}s, {meta['usage'].get('completion_tokens', '?')} completion tokens, "
            f"금지 노드 {forbidden_total}건)"
        )

    os.makedirs(os.path.join(ROOT, "pipeline", "runs"), exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output = os.path.join(ROOT, "pipeline", "runs", f"generate_{stamp}.json")
    with open(output, "w", encoding="utf-8") as handle:
        json.dump(
            {"generated_at": stamp, "api_base": API_BASE, "runs": runs},
            handle,
            ensure_ascii=False,
            indent=2,
        )
    print(f"실행 메타데이터 기록: {os.path.relpath(output, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
