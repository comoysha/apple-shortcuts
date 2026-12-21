"""privacy_guard.py 单元测试。"""

from __future__ import annotations

import plistlib
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.privacy_guard import scan_repo, scan_shortcut_file, scan_text


class PrivacyGuardTest(unittest.TestCase):
    def test_allows_safe_placeholders(self) -> None:
        sample = (
            "ssh your-user@your-mac.ts.net '/path/to/script.sh'\n"
            "https://example.ts.net/upload\n"
            "Home: /Users/your-user/shortcuts\n"
            "Contact: demo@example.com\n"
            "Range rule: 100.64.0.0/10\n"
        )
        self.assertEqual(scan_text(sample, "README.md", check_emoji=True), [])

    def test_blocks_real_tailscale_host(self) -> None:
        bad_host = "my-private-mac" + ".ts.net"
        hits = scan_text(f"https://{bad_host}:8080", "demo.md")
        self.assertTrue(any("Tailscale" in h for h in hits), hits)

    def test_blocks_private_ips(self) -> None:
        bad_cgnat = "100.64." + "12.34"
        bad_lan = "192.168." + "1.88"
        hits1 = scan_text(bad_cgnat, "a.txt")
        hits2 = scan_text(bad_lan, "b.txt")
        self.assertTrue(any("内网" in h for h in hits1), hits1)
        self.assertTrue(any("局域网" in h for h in hits2), hits2)

    def test_blocks_local_users_path(self) -> None:
        bad_path = "/Users/" + "alice/Documents/secret.txt"
        hits = scan_text(bad_path, "cfg.json")
        self.assertTrue(any("绝对路径" in h for h in hits), hits)

    def test_blocks_real_email_and_secret(self) -> None:
        bad_email = "alice" + "@" + "gmail.com"
        bad_key = "sk-" + "A1B2C3D4E5F6G7H8I9J0K1L2"
        hits = scan_text(f"{bad_email} {bad_key}", "notes.md")
        self.assertTrue(any("邮箱" in h for h in hits), hits)
        self.assertTrue(any("凭据" in h for h in hits), hits)

    def test_blocks_emoji_in_readme_and_templates(self) -> None:
        emoji_char = "\U0001F680"
        hits = scan_text(f"标题 {emoji_char}", "README.md", check_emoji=True)
        self.assertTrue(any("Emoji" in h for h in hits), hits)

    def test_blocks_extra_custom_words(self) -> None:
        secret_word = "INTERNAL_" + "CODENAME_X"
        hits = scan_text(f"mention {secret_word}", "doc.md", extra_words=[secret_word])
        self.assertTrue(any("敏感词" in h for h in hits), hits)

    def test_scans_binary_unsigned_shortcut_plist(self) -> None:
        bad_host = "secret-box" + ".ts.net"
        wf = {
            "WFWorkflowActions": [
                {
                    "WFWorkflowActionIdentifier": "is.workflow.actions.url",
                    "WFWorkflowActionParameters": {"WFURLActionURL": f"https://{bad_host}/hook"},
                }
            ]
        }
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "leak.shortcut"
            p.write_bytes(plistlib.dumps(wf, fmt=plistlib.FMT_BINARY))
            hits = scan_shortcut_file(p, "shortcuts/leak.shortcut")
            self.assertTrue(any("Tailscale" in h for h in hits), hits)

    @unittest.skipUnless(shutil.which("shortcuts"), "需要 macOS shortcuts CLI")
    def test_scans_signed_aea1_shortcut(self) -> None:
        bad_host = "secret-signed-mac" + ".ts.net"
        wf = {
            "WFWorkflowMinimumClientVersionString": "900",
            "WFWorkflowMinimumClientVersion": 900,
            "WFWorkflowClientVersion": "2605.0.5",
            "WFWorkflowIcon": {"WFWorkflowIconStartColor": 4282601983, "WFWorkflowIconGlyphNumber": 59511},
            "WFWorkflowTypes": [],
            "WFWorkflowInputContentItemClasses": ["WFStringContentItem"],
            "WFWorkflowImportQuestions": [],
            "WFWorkflowActions": [
                {
                    "WFWorkflowActionIdentifier": "is.workflow.actions.shownotification",
                    "WFWorkflowActionParameters": {"WFNotificationActionBody": f"http://{bad_host}:9000"},
                }
            ],
        }
        with tempfile.TemporaryDirectory() as d:
            inp = Path(d) / "in.shortcut"
            out = Path(d) / "out.shortcut"
            inp.write_bytes(plistlib.dumps(wf, fmt=plistlib.FMT_BINARY))
            r = subprocess.run(
                ["shortcuts", "sign", "--mode", "anyone", "-i", str(inp), "-o", str(out)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(r.returncode, 0, r.stderr)
            hits = scan_shortcut_file(out, "shortcuts/signed-leak.shortcut")
            self.assertTrue(any("Tailscale" in h for h in hits), hits)

    def test_clean_repo_passes(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "README.md").write_text("# 纯净示例\n\n使用 `your-mac.ts.net`。\n", encoding="utf-8")
            (root / "docs" / "templates").mkdir(parents=True)
            (root / "docs" / "templates" / "hero.html").write_text("<div>全中文无图标</div>", encoding="utf-8")
            self.assertEqual(scan_repo(root), [])


if __name__ == "__main__":
    unittest.main()
