import importlib.util
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "verify_repo.py"
spec = importlib.util.spec_from_file_location("verify_repo", SCRIPT)
assert spec and spec.loader
verify_repo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify_repo)


class RepositorySafetyTests(unittest.TestCase):
    def test_current_repository_passes_publication_gate(self):
        self.assertEqual([], verify_repo.scan())

    def test_scanner_detects_token_pattern(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fake_token = "gh" + "p_" + "abcdefghijklmnopqrstuvwxyz123456"
            (root / "bad.txt").write_text(fake_token, encoding="utf-8")
            original = verify_repo.ROOT
            try:
                verify_repo.ROOT = root
                errors = verify_repo.scan()
            finally:
                verify_repo.ROOT = original
            self.assertTrue(any("GitHub token" in error for error in errors))

    def test_scanner_detects_live_runtime_filename(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "auth.json").write_text("{}", encoding="utf-8")
            original = verify_repo.ROOT
            try:
                verify_repo.ROOT = root
                errors = verify_repo.scan()
            finally:
                verify_repo.ROOT = original
            self.assertIn("denied path: auth.json", errors)


if __name__ == "__main__":
    unittest.main()
