import json
import os
import tempfile
import unittest
from pathlib import Path

from experiments.s4 import archive


class ArchiveIntegrity(unittest.TestCase):
    def test_archived_files_keep_their_bytes(self):
        self.assertEqual(archive.check_hashes(), {})

    def test_plan_is_the_accepted_draft(self):
        freeze = json.loads((archive.HERE / "plan-freeze.json").read_text())
        self.assertEqual(archive.sha256(archive.ROOT / freeze["plan"]), freeze["plan_sha256"])

    def test_tolerances_transcribe_plan(self):
        tol = archive.tolerances()
        self.assertEqual(tol["continuous_relative"], 1e-10)
        self.assertEqual(tol["continuous_absolute"], 1e-12)
        self.assertEqual(tol["continuous_absolute_where_archived_below"], 1e-6)


class Comparator(unittest.TestCase):
    def test_discrete_must_match(self):
        diffs, _ = archive.compare({"a": 1, "b": "x", "c": True}, {"a": 1, "b": "y", "c": True})
        self.assertEqual(len(diffs), 1)
        diffs, _ = archive.compare({"a": True}, {"a": 1})
        self.assertEqual(len(diffs), 1)
        diffs, _ = archive.compare([1, 2], [1, 2, 3])
        self.assertEqual(len(diffs), 1)

    def test_float_tolerances(self):
        self.assertEqual(archive.compare(1.0, 1.0 + 5e-11)[0], [])
        self.assertEqual(len(archive.compare(1.0, 1.0 + 5e-10)[0]), 1)
        self.assertEqual(archive.compare(1e-8, 1e-8 + 5e-13)[0], [])
        self.assertEqual(len(archive.compare(1e-8, 1e-8 + 5e-12)[0]), 1)

    def test_missing_key(self):
        self.assertEqual(len(archive.compare({"a": 1}, {})[0]), 1)


@unittest.skipUnless(os.environ.get("S4_REPRODUCE") == "1",
                     "set S4_REPRODUCE=1 to rerun the archived M10 and M11 (about a minute)")
class Reproduction(unittest.TestCase):
    def test_archive_reproduces(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = archive.reproduce(Path(tmp) / "out")
        self.assertTrue(report["passed"], json.dumps(report["files"], indent=1)[:4000])


if __name__ == "__main__":
    unittest.main()
