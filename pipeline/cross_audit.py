#!/usr/bin/env python3
"""Step 5.5 — 이종 모델 적대적 교차 심사 러너 (B5-1).

코드 생성에 쓰지 않은 모델(OpenAI 계열 `gpt-5.4` 요청)에게 미션 원문·코드·README만 주고
항목별 PASS/FAIL·근거·결함·100점 점수를 받는다. 자기검증기(`test/verify_b5_1.py`)
결과나 문서의 주장은 프롬프트에 넣지 않는다(ADR-008).

사용:
    export CODY_API_KEY=...
    python3 pipeline/cross_audit.py                      # 기본: gpt-5.4, 1라운드
    python3 pipeline/cross_audit.py --round 2 --max-tokens 4000
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API_BASE = os.environ.get("CODY_API_BASE", "https://copa.codyssey.kr/v1")
RAW_OUTPUT = os.path.join(ROOT, "docs", "audit")

#: 심사 패킷. 채점기(자기검증기)와 감사 보고서는 제외한다 — 자기 주장을 증거로 쓰지 않게 하기 위함.
CODE_FILES = [
    "main.py",
    "README.md",
    "miniredis/dynamic_array.py",
    "miniredis/linked_list.py",
    "miniredis/hashmap.py",
    "miniredis/minheap.py",
    "miniredis/binary_tree.py",
    "miniredis/bst.py",
    "miniredis/pubsub.py",
    "miniredis/engine.py",
    "miniredis/cli.py",
    "demo.sh",
]

SYSTEM = """너는 코디세이 부트캠프 미션의 독립 심사위원이다. 제출자가 만든 코드를 받아
미션 요구사항 충족 여부를 적대적으로 심사한다.

심사 규칙:
- 제출자의 자기 주장(문서의 "100/100", "검증 통과")은 증거로 인정하지 않는다. 코드만 본다.
- 직접 실행할 수 없으므로, 코드를 읽고 논리적으로 판정하되 "어떤 입력에서 어떻게 확인할지"를 반드시 적는다.
- 요구사항을 빠뜨리지 말고 미션 원문의 항목 번호를 붙여 PASS/FAIL/부분 판정한다.
- 미션의 절대 제약(dict/set/collections 금지, 각 자료구조 모듈 분리, 외부 라이브러리 금지)을
  코드에서 직접 확인하고, 위반이 보이면 실격 사유로 명시한다.
- 발견한 결함은 파일명과 함수/줄 위치를 붙여 구체적으로 적는다. 추측이면 추측이라고 밝힌다.
- 마지막에 100점 만점 점수와 감점 내역을 적는다.

출력 형식(그대로 지킬 것):
## 1. 항목별 판정
| ID | 요구사항 | 판정 | 근거 |
## 2. 결함 목록
1. [파일:함수] 설명 — 확인 방법
## 3. 점수
- 총점: NN/100
- 감점: ...
"""


def read(path: str) -> str:
    with open(os.path.join(ROOT, path), encoding="utf-8") as handle:
        return handle.read()


def build_prompt() -> str:
    mission = read("docs/MISSION.md")
    parts = [
        "아래는 미션 원문과 제출 코드 전체다. 코드에 없는 것은 인정하지 말고, 있는 것만 근거로 심사하라.",
        "",
        "[MISSION]",
        mission,
        "",
        "[CODE]",
    ]
    for path in CODE_FILES:
        parts.append(f"=== FILE: {path} ===")
        parts.append(read(path))
    return "\n".join(parts)


def call(prompt: str, model: str, max_tokens: int):
    key = os.environ.get("CODY_API_KEY", "")
    if not key:
        raise SystemExit("CODY_API_KEY 환경변수가 필요합니다.")
    body = json.dumps(
        {
            "model": model,
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.1,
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
    return payload["choices"][0]["message"]["content"], {
        "requested_model": model,
        "model": payload.get("model", model),
        "latency_s": round(time.time() - started, 2),
        "usage": payload.get("usage", {}),
        "finish_reason": payload["choices"][0].get("finish_reason"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="이종 모델 적대적 교차 심사 (B5-1)")
    parser.add_argument("--model", default="gpt-5.4")
    parser.add_argument("--max-tokens", type=int, default=4000)
    parser.add_argument("--round", default="1")
    args = parser.parse_args()

    prompt = build_prompt()
    print(f"프롬프트 크기: {len(prompt)}자")
    try:
        text, meta = call(prompt, args.model, args.max_tokens)
    except urllib.error.HTTPError as error:
        print(f"HTTP {error.code}: {error.read().decode('utf-8', 'replace')[:400]}")
        return 1

    os.makedirs(RAW_OUTPUT, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%dT%H%M%S")
    reported = meta["model"].replace("/", "-")
    raw_path = os.path.join(RAW_OUTPUT, f"round{args.round}_{reported}_{stamp}.md")
    with open(raw_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text.rstrip() + "\n")

    print(f"✔ 심사 원문 저장: {os.path.relpath(raw_path, ROOT)}")
    print(
        f"  요청={meta['requested_model']} 응답={meta['model']} latency={meta['latency_s']}s "
        f"usage={meta['usage']} finish={meta['finish_reason']}"
    )
    print("-" * 70)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
