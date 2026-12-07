"""Phone notes server: real stdio round trips against a throwaway vault."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import avion_memory  # noqa: E402


class PhoneServerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.vault = self.base / "vault"
        (self.vault / "A").mkdir(parents=True)
        (self.vault / ".hidden").mkdir()
        (self.vault / "A" / "n.md").write_text("# Plan\nThe violet kite flies\n")
        (self.vault / ".hidden" / "h.md").write_text("violet hidden")
        (self.base / "secret.md").write_text("violet outside")
        os.symlink(self.base / "secret.md", self.vault / "link.md")
        os.symlink(self.base, self.vault / "dirlink")

    def rpc(self, method, params):
        request = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}) + "\n"
        done = subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "avion_phone_mcp.py"), str(self.vault)],
                              input=request.encode(), capture_output=True, timeout=30, check=True)
        return json.loads(done.stdout)["result"]

    def call(self, name, **arguments):
        result = self.rpc("tools/call", {"name": name, "arguments": arguments})
        return result["isError"], json.loads(result["content"][0]["text"])

    def test_only_search_read_and_capture_exist(self):
        names = [tool["name"] for tool in self.rpc("tools/list", {})["tools"]]
        self.assertEqual(names, ["search_notes", "read_note", "save_capture"])
        self.assertTrue(self.call("write_file", path="A/n.md")[0])

    def test_search_skips_hidden_and_linked_files(self):
        failed, found = self.call("search_notes", query="violet")
        self.assertFalse(failed)
        self.assertEqual([hit["note"] for hit in found["results"]], ["A/n.md"])

    def test_read_stays_inside_the_vault(self):
        self.assertIn("violet kite", self.call("read_note", path="A/n.md")[1]["text"])
        for path in ("../secret.md", "/etc/hosts", "link.md", "dirlink/secret.md", ".hidden/h.md", "A/../A/n.md"):
            with self.subTest(path=path):
                self.assertTrue(self.call("read_note", path=path)[0])

    def test_capture_is_a_new_note_avion_can_recall(self):
        failed, saved = self.call("save_capture", text="buy guitar strings")
        self.assertFalse(failed)
        self.assertEqual(avion_memory.recall(self.vault, "guitar", [saved["saved"]])["matching_passages"], 1)
        self.assertTrue(self.call("save_capture", text="x", path="A/n.md")[0])
        self.assertEqual((self.vault / "A" / "n.md").read_text(), "# Plan\nThe violet kite flies\n")


if __name__ == "__main__":
    unittest.main()
