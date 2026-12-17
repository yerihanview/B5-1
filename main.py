#!/usr/bin/env python3
"""B5-1 Mini Redis 실행 진입점.

`python3 main.py` 한 줄로 `mini-redis>` REPL 이 열린다. `PYTHONPATH` 설정이 필요 없도록
이 파일이 있는 디렉터리를 `sys.path` 앞에 직접 넣는다(어느 작업 디렉터리에서 실행해도 동작).
"""

import os
import sys

# 같은 폴더의 miniredis 패키지를 찾을 수 있게 경로를 보정한다.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from miniredis.cli import main  # noqa: E402  (경로 보정 뒤에 import 해야 한다)

if __name__ == "__main__":
    sys.exit(main())
