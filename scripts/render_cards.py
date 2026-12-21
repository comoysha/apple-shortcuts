#!/usr/bin/env python3
"""渲染 Bento 卡片的 Python 入口（复用 dev-platform 统一浏览器工具）。"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

BROWSER_ENTRY = Path.home() / ".local/share/dev-platform/current/tools/browser/browser.cjs"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="渲染亮/暗双版 2x 高清 Bento PNG 卡片")
    parser.add_argument("--issue", default="MU-890", help="关联的 Multica 任务编号")
    args = parser.parse_args(argv)

    script_path = Path(__file__).resolve().parent / "render_cards.cjs"
    if not BROWSER_ENTRY.is_file():
        print(f"未找到底座浏览器入口：{BROWSER_ENTRY}", file=sys.stderr)
        return 1

    cmd = [
        "node",
        str(BROWSER_ENTRY),
        "--issue",
        args.issue,
        "--headless",
        "--script",
        str(script_path),
    ]
    return subprocess.run(cmd).returncode


if __name__ == "__main__":
    raise SystemExit(main())
