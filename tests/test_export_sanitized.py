"""export_sanitized.py 单元测试。"""

from __future__ import annotations

import plistlib
import sqlite3
import tempfile
import unittest
from pathlib import Path

from scripts.export_sanitized import load_workflow_from_db, sanitize_text, sanitize_value


class ExportSanitizedTest(unittest.TestCase):
    def test_sanitize_text_replaces_private_values(self) -> None:
        raw_host = "home-box" + ".ts.net"
        raw_ip = "100.64." + "9.10"
        raw_lan = "192.168." + "0.20"
        raw_path = "/Users/" + "alice/bin/run.sh"
        raw_email = "alice" + "@" + "gmail.com"
        src = f"ssh {raw_host} {raw_ip} {raw_lan} {raw_path} {raw_email}"
        cleaned = sanitize_text(src)
        self.assertNotIn(raw_host, cleaned)
        self.assertNotIn(raw_ip, cleaned)
        self.assertNotIn(raw_lan, cleaned)
        self.assertNotIn(raw_path, cleaned)
        self.assertNotIn(raw_email, cleaned)
        self.assertIn("your-mac.ts.net", cleaned)
        self.assertIn("/Users/your-user", cleaned)

    def test_sanitize_value_recursive(self) -> None:
        raw_host = "dev-node" + ".ts.net"
        data = {"a": [f"https://{raw_host}/api", {"nested": "your-mac.ts.net"}]}
        cleaned = sanitize_value(data)
        self.assertEqual(cleaned["a"][0], "https://your-mac.ts.net/api")
        self.assertEqual(cleaned["a"][1]["nested"], "your-mac.ts.net")

    def test_load_workflow_from_mock_sqlite(self) -> None:
        raw_host = "private-mac" + ".ts.net"
        actions = [
            {
                "WFWorkflowActionIdentifier": "is.workflow.actions.url",
                "WFWorkflowActionParameters": {"WFURLActionURL": f"https://{raw_host}/ping"},
            }
        ]
        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / "Shortcuts.sqlite"
            con = sqlite3.connect(db)
            con.execute("CREATE TABLE ZSHORTCUT (Z_PK INTEGER PRIMARY KEY, ZNAME TEXT, ZTOMBSTONED INTEGER)")
            con.execute("CREATE TABLE ZSHORTCUTACTIONS (ZSHORTCUT INTEGER, ZDATA BLOB)")
            con.execute("INSERT INTO ZSHORTCUT (Z_PK, ZNAME, ZTOMBSTONED) VALUES (1, '演示指令', 0)")
            con.execute("INSERT INTO ZSHORTCUTACTIONS (ZSHORTCUT, ZDATA) VALUES (1, ?)", (plistlib.dumps(actions, fmt=plistlib.FMT_BINARY),))
            con.commit()
            con.close()

            wf = load_workflow_from_db(db, "演示指令")
            self.assertIsNotNone(wf)
            url = wf["WFWorkflowActions"][0]["WFWorkflowActionParameters"]["WFURLActionURL"]
            self.assertEqual(url, "https://your-mac.ts.net/ping")


if __name__ == "__main__":
    unittest.main()
