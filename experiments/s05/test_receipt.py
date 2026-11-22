import tempfile
import unittest
from pathlib import Path

from experiments.s05.receipt import check_artifacts, digest
from experiments.s05.test_validate import fixture
from experiments.s05.validate import ID_HASHES


class Artifacts(unittest.TestCase):
    def make(self, root):
        record=fixture("engine_output")
        manifest={}
        for key in ID_HASHES:
            path=root/(key+".txt")
            path.write_text(key+"\n")
            record["provenance"][key]=digest(path)
            manifest[key]=path.name
        return record,manifest

    def test_only_confirm_bytes_not_engine_reproduction(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            record,manifest=self.make(root)
            result=check_artifacts(record,root=root,manifest=manifest)
            self.assertTrue(result["pass"])
            self.assertFalse(result["independent_reproduction_verified"])
            self.assertFalse(result["ignition_assessed"])
            (root/manifest["native_output_sha256"]).write_text("different\n")
            self.assertEqual(check_artifacts(record,root=root,manifest=manifest)["status"],
                             "artifact_hash_mismatch")

    def test_reject_synthetic_and_outside_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/"root"
            root.mkdir()
            record,manifest=self.make(root)
            key="engine_sha256"
            outside=root.parent/"external"
            outside.write_text(key+"\n")
            (root/"escape").symlink_to(outside)
            manifest[key]="escape"
            self.assertEqual(check_artifacts(record,root=root,manifest=manifest)["status"],
                             "missing_or_outside_artifact")
            record["artifact_kind"]="synthetic_fixture"
            self.assertEqual(check_artifacts(record,root=root,manifest=manifest)["status"],
                             "synthetic_fixture_ineligible")


if __name__=="__main__":
    unittest.main()
