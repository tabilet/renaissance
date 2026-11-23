"""The smoke replay must check the same native bytes the record and zip hold."""
import hashlib
import json
from pathlib import Path
import re
import unittest
import zipfile

HERE = Path(__file__).resolve().parent


class SmokeHashes(unittest.TestCase):
    def test_script_record_and_zip_agree(self):
        script = (HERE/"engine_smoke.sh").read_text(encoding="utf-8")
        embedded = {star: (float(z), hist, struct) for star, z, hist, struct in re.findall(
            r"'(M\w+) ([0-9.]+) ([0-9a-f]{64}) ([0-9a-f]{64})'", script)}
        cases = json.loads((HERE/"engine-smoke.json").read_text(encoding="utf-8"))["genec"]["cases"]
        self.assertEqual(set(embedded), set(cases))
        with zipfile.ZipFile(HERE/"genec-smoke-native.zip") as archive:
            for star, (z, hist, struct) in embedded.items():
                with self.subTest(star=star):
                    record = cases[star]
                    self.assertEqual((z, hist, struct), (record["requested_Z"],
                                     record["history_sha256"], record["structure_sha256"]))
                    for name, expected in ((f"{star}.g0000001", hist),
                                           (f"{star}_StrucData_0000001.dat", struct)):
                        data = archive.read(f"{star}/{name}")
                        self.assertEqual(hashlib.sha256(data).hexdigest(), expected)

    def test_hashes_are_compared_not_only_printed(self):
        script = (HERE/"engine_smoke.sh").read_text(encoding="utf-8")
        self.assertIn("sha256sum -c expected.sha256", script)
        # A subshell inside an && or || list would run its checks without errexit.
        self.assertNotRegex(script, r"\)\s*(\|\||&&)")


if __name__ == "__main__":
    unittest.main()
