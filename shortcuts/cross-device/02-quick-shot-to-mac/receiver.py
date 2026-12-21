#!/usr/bin/env python3
"""极简 Mac 图片接收端参考实现（纯 Python 标准库，配合 02-quick-shot-to-mac 使用）。

启动示例：
    export UPLOAD_DIR="./received-shots"
    export UPLOAD_TOKEN="replace-with-random-token"  # 可选；留空则仅靠 Tailscale 私网鉴权
    python3 receiver.py --host 127.0.0.1 --port 8765 --clipboard
"""

from __future__ import annotations

import argparse
import os
import subprocess
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

MAX_FILES = int(os.environ.get("UPLOAD_MAX_FILES", "200"))


def prune_old_files(folder: Path, max_files: int) -> None:
    """保留最近 max_files 份截图，防止目录无限膨胀。"""
    files = sorted(folder.glob("shot-*.png"), key=lambda p: p.stat().st_mtime)
    for old in files[: max(0, len(files) - max_files)]:
        old.unlink(missing_ok=True)


def make_handler(out_dir: Path, token: str, copy_clipboard: bool) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:  # noqa: N802
            if self.path != "/upload":
                self.send_error(404, "Not Found")
                return
            if token and self.headers.get("Authorization") != f"Bearer {token}":
                self.send_error(401, "Unauthorized")
                return
            length = int(self.headers.get("Content-Length", "0"))
            data = self.rfile.read(length)
            out_dir.mkdir(parents=True, exist_ok=True)
            name = f"shot-{datetime.now().strftime('%Y%m%d-%H%M%S-%f')}.png"
            target = out_dir / name
            target.write_bytes(data)
            prune_old_files(out_dir, MAX_FILES)
            if copy_clipboard and os.uname().sysname == "Darwin":
                subprocess.run(
                    ["osascript", "-e", f'set the clipboard to (read (POSIX file "{target}") as «class PNGf»)'],
                    check=False,
                )
            msg = f"已保存 {name}（{len(data)} bytes）".encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(msg)))
            self.end_headers()
            self.wfile.write(msg)

        def log_message(self, format: str, *args: object) -> None:
            print(f"[receiver] {format % args}", flush=True)

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser(description="接收 iPhone 直传截图的极简 HTTP 服务")
    parser.add_argument("--host", default=os.environ.get("UPLOAD_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("UPLOAD_PORT", "8765")))
    parser.add_argument("--dir", type=Path, default=Path(os.environ.get("UPLOAD_DIR", "./received-shots")))
    parser.add_argument("--clipboard", action="store_true", help="接收后写入 macOS 剪贴板")
    args = parser.parse_args()
    token = os.environ.get("UPLOAD_TOKEN", "")
    server = HTTPServer((args.host, args.port), make_handler(args.dir.resolve(), token, args.clipboard))
    print(f"接收端已监听 http://{args.host}:{args.port}/upload -> {args.dir.resolve()}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
