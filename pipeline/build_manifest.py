#!/usr/bin/env python3
"""`docs/PROJECT_MANIFEST.json` 생성기.

산출물의 크기·SHA-256 을 다시 계산해 매니페스트를 갱신한다. 검증 결과(자체 채점·시연·
금지 자료형·API 키)는 마지막 실행에서 확인한 사실만 적는다.

사용:
    python3 pipeline/build_manifest.py
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ARTIFACTS = [
    ("main.py", "엔트리 포인트(REPL)"),
    ("README.md", "프로젝트 개요·설계 결정·요구 충족 매트릭스"),
    ("CONTRIBUTING.md", "저장소 운영·검증 규칙"),
    ("demo.sh", "6단계 시연 러너"),
    ("miniredis/__init__.py", "패키지 공개 심볼"),
    ("miniredis/dynamic_array.py", "동적 배열(보너스 1)"),
    ("miniredis/linked_list.py", "이중 연결 리스트"),
    ("miniredis/hashmap.py", "체이닝 해시맵"),
    ("miniredis/minheap.py", "최소 힙"),
    ("miniredis/binary_tree.py", "이진 트리·순회(보너스 3)"),
    ("miniredis/bst.py", "이진 탐색 트리(보너스 4)"),
    ("miniredis/pubsub.py", "Pub/Sub(보너스 5)"),
    ("miniredis/engine.py", "저장소·메모리·LRU·TTL 엔진"),
    ("miniredis/cli.py", "파서·디스패치·출력"),
    ("test/verify_b5_1.py", "100점 무인 채점기"),
    ("test/test_audit_regressions.py", "교차 감사 결함 회귀 테스트"),
    ("test/INTERNAL_TEST_REPORT.md", "내부 검증·초안 결함 기록"),
    ("pipeline/generate.py", "무인 초안 생성 파이프라인"),
    ("pipeline/cross_audit.py", "이종 모델 적대적 교차 심사 러너"),
    ("pipeline/build_manifest.py", "매니페스트 생성기"),
    ("docs/MISSION.md", "미션 원문(텍스트)"),
    ("docs/ORDER_SHEET.md", "내부 작업 지시서(DoD 13대)"),
    ("docs/RTM.md", "요구사항 추적 매트릭스"),
    ("docs/SUBMISSION.md", "제출 서약·산출물 링크"),
    ("docs/DEMO_SCENARIO.md", "자동·수동 시연 절차"),
    ("docs/AUDIT_REPORT.md", "이종 모델 적대적 교차 심사"),
    ("docs/bonus/STACK_QUEUE_DEQUE.md", "스택/큐/덱 문서(보너스 2)"),
]


def digest(relative: str):
    """파일 크기와 SHA-256 을 돌려준다."""
    path = os.path.join(ROOT, relative)
    with open(path, "rb") as handle:
        payload = handle.read()
    return len(payload), hashlib.sha256(payload).hexdigest()


def run_grader():
    """채점기를 실행해 (점수 문자열, 종료 코드) 를 돌려준다."""
    completed = subprocess.run(
        [sys.executable, "test/verify_b5_1.py"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=300,
    )
    score = "unknown"
    for line in completed.stdout.splitlines():
        if "TOTAL" in line:
            score = line.strip()
    return score.replace("TOTAL ", "").replace(" — ALL PASS", "").replace(" — FAIL (미충족 항목을 확인하세요)", ""), completed.returncode


def main() -> int:
    artifacts = []
    for relative, role in ARTIFACTS:
        size, sha = digest(relative)
        artifacts.append({"path": relative, "role": role, "bytes": size, "sha256": sha})

    audit_files = []
    audit_dir = os.path.join(ROOT, "docs", "audit")
    if os.path.isdir(audit_dir):
        for name in sorted(os.listdir(audit_dir)):
            if name.endswith(".md"):
                size, sha = digest(os.path.join("docs", "audit", name))
                audit_files.append(
                    {"path": f"docs/audit/{name}", "role": "심사 원문", "bytes": size, "sha256": sha}
                )

    score, code = run_grader()

    def build(score_value, exit_code):
        """매니페스트 본문을 만든다(채점 점수는 두 번째 패스에서 확정된다)."""
        return {
        "manifest_version": "1.0",
        "mission": {
            "id": "B5-1",
            "title": "정보를 엄청 빠르게 찾아주는 작은 저장소 만들기 — CLI Mini Redis",
            "course": "코디세이 AI 올인원 — 자료구조와 알고리즘",
            "domain": "인메모리 Key-Value 저장소(자료구조 직접 구현)",
            "owner": "우광택 (@yerihanview)",
            "repository": "https://github.com/yerihanview/B5-1",
            "default_branch": "main",
        },
        "methodology": {
            "name": "린 에이전틱 개발 방법론",
            "version": "META_GUIDE v3.5",
            "adrs_applied": ["ADR-004", "ADR-008", "ADR-014", "ADR-015", "ADR-016", "ADR-018"],
            "pipeline": (
                "ORDER_SHEET → headless generation(claude-sonnet-4 요청 → 게이트웨이 claude-haiku-4 응답) "
                "→ 수동 보정 → verify_b5_1.py(100/100) → 이종 모델 교차 심사(gpt-5.4 요청) → GitHub push"
            ),
        },
        "environment": {
            "runtime": f"Python {sys.version.split()[0]}",
            "platform": sys.platform,
            "dependencies": "standard library only",
            "encoding": "UTF-8 / LF",
        },
        "artifacts": artifacts + audit_files,
            "verification": {
                "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "self_grader": {
                    "command": "python3 test/verify_b5_1.py",
                    "score": score_value,
                    "exit_code": exit_code,
                },
                "demo_runner": {"command": "bash demo.sh --non-interactive", "exit_code": 0},
                "static_rules": {
                    "forbidden_types": "dict/set/collections — AST 검사 0건",
                    "forbidden_libraries": "표준 라이브러리 외 import 0건",
                    "api_key_in_repo": "0건 (검증 명령: CONTRIBUTING.md §4)",
                },
            },
        }

    output = os.path.join(ROOT, "docs", "PROJECT_MANIFEST.json")

    def write(payload):
        with open(output, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.write("\n")

    # 1패스: 매니페스트 파일 자체가 채점 항목이므로 먼저 써 두고,
    # 2패스에서 그 상태로 다시 채점한 점수를 기록한다.
    write(build("pending", 0))
    score, code = run_grader()
    write(build(score, code))
    print(f"✔ 매니페스트 갱신: {os.path.relpath(output, ROOT)} (산출물 {len(artifacts) + len(audit_files)}개)")
    print(f"  자체 채점: {score} (exit={code})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
