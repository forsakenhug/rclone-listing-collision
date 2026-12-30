import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from audit_listing import audit


def row(path, is_dir, **other):
    return {"Path": path, "IsDir": is_dir, **other}


class AuditTests(unittest.TestCase):
    def test_file_then_dir(self):
        self.assertEqual(audit([row("Weekly photos", False), row("Weekly photos", True)])["mixed_kind_collisions"],
                         [{"path": "Weekly photos", "files": 1, "directories": 1}])

    def test_dir_then_file(self):
        self.assertEqual(audit([row("x", True), row("x", False)])["path_and_kind_keys"], 2)

    def test_exact_path_not_basename(self):
        self.assertFalse(audit([row("a/x", True), row("b/x", False)])["mixed_kind_collisions"])

    def test_preserve_case(self):
        self.assertFalse(audit([row("A", True), row("a", False)])["mixed_kind_collisions"])

    def test_preserve_unicode_forms(self):
        self.assertFalse(audit([row("é", True), row("e\u0301", False)])["mixed_kind_collisions"])

    def test_same_kind_file(self):
        result = audit([row("a", False), row("a", False)])
        self.assertFalse(result["mixed_kind_collisions"])
        self.assertEqual(result["same_kind_repeats"], [{"path": "a", "kind": "file", "rows": 2}])

    def test_same_kind_dir(self):
        self.assertEqual(audit([row("a", True), row("a", True)])["same_kind_repeats"][0]["kind"], "directory")

    def test_distinct_ids_not_identity_claim(self):
        self.assertEqual(audit([row("a", False, ID="1"), row("a", False, ID="2")])["same_kind_repeats"][0]["rows"], 2)

    def test_counts_with_repeats(self):
        data = audit([row("a", False), row("a", False), row("a", True), row("b", True)])
        self.assertEqual((data["rows"], data["path_only_keys"], data["path_and_kind_keys"]), (4, 2, 3))

    def test_empty_array(self):
        self.assertEqual(audit([])["path_and_kind_keys"], 0)

    def test_deterministic_order(self):
        data = [row("z", False), row("z", True), row("a", False), row("a", True)]
        self.assertEqual(audit(data), audit(list(reversed(data))))

    def test_bad_root(self):
        with self.assertRaises(ValueError):
            audit({"Path": "a"})

    def test_missing_isdir(self):
        with self.assertRaises(ValueError):
            audit([{"Path": "a"}])

    def test_isdir_numeric_not_bool(self):
        with self.assertRaises(ValueError):
            audit([row("a", 1)])

    def test_bad_row(self):
        with self.assertRaises(ValueError):
            audit(["x"])

    def test_bad_path(self):
        with self.assertRaises(ValueError):
            audit([row(None, False)])

    def test_cli_exit_and_readonly(self):
        script = Path(__file__).with_name("audit_listing.py")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "listing.json"
            payload = json.dumps([row("x", False), row("x", True)]).encode()
            p.write_bytes(payload)
            proc = subprocess.run([sys.executable, str(script), str(p)], capture_output=True)
            self.assertEqual(proc.returncode, 1)
            self.assertEqual(json.loads(proc.stdout)["path_and_kind_keys"], 2)
            self.assertEqual(p.read_bytes(), payload)

    def test_cli_stdin_clean(self):
        script = Path(__file__).with_name("audit_listing.py")
        proc = subprocess.run([sys.executable, str(script), "-"], input=b"[]", capture_output=True)
        self.assertEqual(proc.returncode, 0)

    def test_cli_bad_input(self):
        script = Path(__file__).with_name("audit_listing.py")
        proc = subprocess.run([sys.executable, str(script), "-"], input=b"not json", capture_output=True)
        self.assertEqual(proc.returncode, 2)

    def test_utf8_bom(self):
        script = Path(__file__).with_name("audit_listing.py")
        proc = subprocess.run([sys.executable, str(script), "-"], input=b"\xef\xbb\xbf[]", capture_output=True)
        self.assertEqual(proc.returncode, 0)


if __name__ == "__main__":
    unittest.main()
