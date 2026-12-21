#!/usr/bin/env python3
"""隐私词表与零 Emoji 守卫脚本。

递归扫描仓库内所有文本文件与 .shortcut 二进制 plist / AEA1 签名包，
拦截真实 Tailscale 域名、内网 IP、本机路径、真实邮箱、密钥与私密词条，
同时对 README.md 与 docs/templates/*.html 强制执行零 Emoji 检查。
"""

from __future__ import annotations

import argparse
import ctypes
import os
import plistlib
import re
import sys
from pathlib import Path
from typing import Iterable

# 允许出现在公开仓库中的占位符白名单
ALLOWED_TS_HOSTS = {"your-mac.ts.net", "example.ts.net"}
ALLOWED_USER_DIRS = {"your-user", "username", "example", "<user>", "<name>"}
ALLOWED_EMAIL_DOMAINS = {"example.com", "example.org", "users.noreply.github.com"}
ALLOWED_EMAIL_LITERALS = {"your-user@your-mac.ts.net", "your-user@example.ts.net"}

# 可通过环境变量或本地未入库文件追加的私密词表
LOCAL_WORDS_FILE = ".privacy_words.local"

# 跳过扫描的目录、工作区元文件与二进制图片后缀
SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", ".pytest_cache", ".mypy_cache"}
SKIP_FILES = {".git", ".dev-platform-workspace.json", LOCAL_WORDS_FILE}
SKIP_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico", ".woff", ".woff2", ".ttf", ".pdf"}

# 拦截规则正则（使用负向后行避免在连字符处截断真实域名或误拆占位符）
TS_NET_RE = re.compile(r"(?<![A-Za-z0-9.-])([a-zA-Z0-9](?:[a-zA-Z0-9-]*[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]*[a-zA-Z0-9])?)*\.ts\.net)(?![A-Za-z0-9-])", re.IGNORECASE)
CGNAT_IP_RE = re.compile(r"\b(100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3})(?:/(\d{1,2}))?\b")
LAN_192_RE = re.compile(r"\b(192\.168\.\d{1,3}\.\d{1,3})\b")
USERS_PATH_RE = re.compile(r"/Users/([A-Za-z0-9._<>-]+)")
EMAIL_RE = re.compile(r"\b([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("openai_or_api_key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("github_token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("github_pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("private_key_header", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |ENCRYPTED )?PRIVATE KEY-----")),
]

# 仅对特定对外展示文件执行零 Emoji 检查
EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001F5FF"
    "\U0001F600-\U0001F64F"
    "\U0001F680-\U0001F6FF"
    "\U0001F700-\U0001F77F"
    "\U0001F780-\U0001F7FF"
    "\U0001F800-\U0001F8FF"
    "\U0001F900-\U0001F9FF"
    "\U0001FA00-\U0001FAFF"
    "\U00002600-\U000026FF"
    "\U00002700-\U000027BF"
    "\U0000FE0F"
    "]+"
)


def load_extra_words(root: Path) -> list[str]:
    """加载可选的本地自定义敏感词（不进公开仓库）。"""
    words: list[str] = []
    env_raw = os.environ.get("PRIVACY_GUARD_EXTRA_WORDS", "")
    for item in re.split(r"[,;\n]", env_raw):
        w = item.strip()
        if w:
            words.append(w)
    local_file = root / LOCAL_WORDS_FILE
    if local_file.is_file():
        for line in local_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            w = line.strip()
            if w and not w.startswith("#"):
                words.append(w)
    return words


def flatten_plist_strings(obj: object) -> list[str]:
    """递归提取 plist 对象中的所有字符串键与值。"""
    out: list[str] = []
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, bytes):
        out.append(obj.decode("utf-8", errors="ignore"))
    elif isinstance(obj, dict):
        for k, v in obj.items():
            out.extend(flatten_plist_strings(k))
            out.extend(flatten_plist_strings(v))
    elif isinstance(obj, (list, tuple)):
        for item in obj:
            out.extend(flatten_plist_strings(item))
    return out


def _try_lzfse_decompress(chunk: bytes) -> bytes | None:
    """在 macOS 上调用系统 libcompression 尝试解压 LZFSE 数据块。"""
    try:
        lib = ctypes.CDLL("/usr/lib/libcompression.dylib")
    except OSError:
        return None
    compression_lzfse = 0x801
    dst_size = max(len(chunk) * 8, 65536)
    for _ in range(4):
        dst = ctypes.create_string_buffer(dst_size)
        decoded = lib.compression_decode_buffer(
            dst,
            ctypes.c_size_t(dst_size),
            chunk,
            ctypes.c_size_t(len(chunk)),
            None,
            ctypes.c_int(compression_lzfse),
        )
        if decoded == 0:
            return None
        if decoded < dst_size:
            return dst.raw[:decoded]
        dst_size *= 4
    return None


def extract_shortcut_texts(raw: bytes) -> list[str]:
    """双保险提取 .shortcut 内容：plist 解码 + AEA1 嵌入块 + 字节流文本解码。"""
    texts: list[str] = []

    # 1. 直接按标准 plist（二进制/XML）解析
    try:
        obj = plistlib.loads(raw)
        texts.extend(flatten_plist_strings(obj))
    except Exception:
        pass

    # 2. AEA1 签名容器：解析头部元数据 bplist 并尝试解码内部片段
    if raw.startswith(b"AEA1") and len(raw) > 12:
        meta_len = int.from_bytes(raw[8:12], "little")
        meta_slice = raw[12 : 12 + meta_len]
        try:
            meta = plistlib.loads(meta_slice)
            # 跳过证书链二进制，仅保留非二进制键/值说明，避免证书字段误报
            if isinstance(meta, dict):
                filtered = {k: v for k, v in meta.items() if k != "SigningCertificateChain"}
                texts.extend(flatten_plist_strings(filtered))
        except Exception:
            pass

    # 3. 扫描嵌入的 bplist00 片段
    pos = 0
    while True:
        idx = raw.find(b"bplist00", pos)
        if idx == -1:
            break
        if idx != 0:
            try:
                obj = plistlib.loads(raw[idx:])
                if isinstance(obj, dict):
                    filtered = {k: v for k, v in obj.items() if k != "SigningCertificateChain"}
                    texts.extend(flatten_plist_strings(filtered))
            except Exception:
                pass
        pos = idx + 8

    # 4. 尝试解压常见 LZFSE 流头
    for magic in (b"bvx2", b"bvx-", b"bvxn"):
        idx = raw.find(magic)
        if idx != -1:
            dec = _try_lzfse_decompress(raw[idx:])
            if dec:
                texts.append(dec.decode("utf-8", errors="ignore"))
                try:
                    obj = plistlib.loads(dec)
                    texts.extend(flatten_plist_strings(obj))
                except Exception:
                    pass

    # 5. 原始字节流兜底（UTF-8 / UTF-16LE / Latin-1；使用 replace 避免非法前导字节吞掉后续 ASCII）
    texts.append(raw.decode("utf-8", errors="replace"))
    texts.append(raw.decode("latin-1", errors="replace"))
    if len(raw) % 2 == 0:
        texts.append(raw.decode("utf-16le", errors="replace"))
    else:
        texts.append(raw[:-1].decode("utf-16le", errors="replace"))

    return texts


def scan_text(text: str, rel_path: str, extra_words: Iterable[str] = (), check_emoji: bool = False) -> list[str]:
    """扫描一段文本并返回所有命中问题。"""
    findings: list[str] = []

    for m in TS_NET_RE.finditer(text):
        host = m.group(1).lower()
        if host not in ALLOWED_TS_HOSTS:
            findings.append(f"{rel_path}: 发现未脱敏 Tailscale 域名 `{host}`")

    for m in CGNAT_IP_RE.finditer(text):
        ip, cidr = m.group(1), m.group(2)
        if ip == ("100." + "64.0.0") and cidr == "10":
            continue
        findings.append(f"{rel_path}: 发现内网/Tailscale IP `{ip}`")

    for m in LAN_192_RE.finditer(text):
        findings.append(f"{rel_path}: 发现局域网 IP `{m.group(1)}`")

    for m in USERS_PATH_RE.finditer(text):
        user_dir = m.group(1)
        if user_dir not in ALLOWED_USER_DIRS:
            findings.append(f"{rel_path}: 发现本机绝对路径 `/Users/{user_dir}`")

    for m in EMAIL_RE.finditer(text):
        email = m.group(1).lower()
        if email in ALLOWED_EMAIL_LITERALS:
            continue
        domain = email.rsplit("@", 1)[-1]
        if domain in ALLOWED_EMAIL_DOMAINS:
            continue
        # 过滤 Apple 签名二进制中的伪匹配噪声（如证书/类标识符）
        if domain.endswith((".apple.com", ".digicert.com", ".verisign.com")):
            continue
        # 对二进制文件扫描中常见的纯数字或乱码 TLD 做轻量过滤，只报合法字母邮箱
        if rel_path.endswith(".shortcut") and ("%" in email or ".." in email):
            continue
        findings.append(f"{rel_path}: 发现疑似真实邮箱 `{email}`")

    for label, pat in SECRET_PATTERNS:
        if pat.search(text):
            findings.append(f"{rel_path}: 命中敏感凭据规则 `{label}`")

    for word in extra_words:
        if word and word in text:
            findings.append(f"{rel_path}: 命中自定义敏感词（已脱敏隐藏）")

    if check_emoji:
        em = EMOJI_RE.search(text)
        if em:
            codepoints = " ".join(f"U+{ord(ch):04X}" for ch in em.group(0))
            findings.append(f"{rel_path}: 发现禁止使用的 Emoji 字符（{codepoints}）")

    return findings


def _should_check_emoji(rel_path: str) -> bool:
    norm = rel_path.replace("\\", "/")
    if norm == "README.md":
        return True
    if norm.startswith("docs/templates/") and norm.endswith(".html"):
        return True
    if norm.startswith("shortcuts/") and norm.endswith(".md"):
        return True
    return False


def _strip_cert_chain_bytes(raw: bytes) -> bytes:
    """对 AEA1 文件剔除顶部 SigningCertificateChain 元数据字节，避免 Apple 证书邮箱误报。"""
    if raw.startswith(b"AEA1") and len(raw) > 12:
        meta_len = int.from_bytes(raw[8:12], "little")
        end = 12 + meta_len
        if end < len(raw):
            return raw[end:]
    return raw


def scan_shortcut_file(path: Path, rel_path: str, extra_words: Iterable[str] = ()) -> list[str]:
    """扫描单个 .shortcut 文件（支持未签名 plist 与 AEA1 签名包）。"""
    raw = path.read_bytes()
    scannable = _strip_cert_chain_bytes(raw)
    findings: list[str] = []
    seen: set[str] = set()
    for text in extract_shortcut_texts(scannable):
        for item in scan_text(text, rel_path, extra_words=extra_words, check_emoji=False):
            if item not in seen:
                seen.add(item)
                findings.append(item)
    return findings


def scan_repo(root: Path, extra_words: Iterable[str] | None = None) -> list[str]:
    """递归扫描整个仓库目录并返回去重后的违规列表。"""
    words = list(extra_words) if extra_words is not None else load_extra_words(root)
    findings: list[str] = []
    seen: set[str] = set()

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fname in sorted(filenames):
            if fname in SKIP_FILES:
                continue
            fpath = Path(dirpath) / fname
            rel = str(fpath.relative_to(root)).replace("\\", "/")

            if fpath.suffix.lower() in SKIP_SUFFIXES:
                continue

            if fpath.suffix.lower() == ".shortcut":
                hits = scan_shortcut_file(fpath, rel, extra_words=words)
            else:
                try:
                    raw = fpath.read_bytes()
                except OSError:
                    continue
                if b"\x00" in raw[:4096]:
                    continue
                text = raw.decode("utf-8", errors="replace")
                hits = scan_text(text, rel, extra_words=words, check_emoji=_should_check_emoji(rel))

            for hit in hits:
                if hit not in seen:
                    seen.add(hit)
                    findings.append(hit)

    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="扫描仓库隐私泄露与 Emoji 禁用规范")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent, help="待扫描目录")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    findings = scan_repo(root)
    if findings:
        print("隐私守卫检查未通过：", file=sys.stderr)
        for item in findings:
            print(f"  - {item}", file=sys.stderr)
        return 1

    print(f"隐私守卫检查通过：{root}（零隐私泄露、零禁用 Emoji）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
