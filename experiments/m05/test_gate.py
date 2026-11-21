import copy
import json
from pathlib import Path
import unittest

from gate import qualify

HERE = Path(__file__).parent
REQ = json.loads((HERE/"requirements.json").read_text())["requirements"]
COMPLETE = {"id": "test-target", "kind": "target_simulation",
            "checks": {k: {"state": "verified", "evidence": "trusted unit-test fixture"} for k in REQ}}


class GateTest(unittest.TestCase):
    def test_hypothetical_complete_target_passes(self):
        self.assertTrue(qualify(REQ, [COMPLETE])["any_science_route_qualified"])

    def test_each_required_item_is_a_hard_gate(self):
        for name in REQ:
            candidate = copy.deepcopy(COMPLETE)
            candidate["checks"][name]["state"] = "not_verified"
            result = qualify(REQ, [candidate])
            self.assertFalse(result["any_science_route_qualified"])
            self.assertEqual(result["candidates"][0]["unmet"], {name: "not_verified"})

    def test_target_fixture_does_not_get_promoted(self):
        candidate = dict(COMPLETE, kind="reader_fixture")
        self.assertFalse(qualify(REQ, [candidate])["any_science_route_qualified"])

    def test_rejects_missing_evidence_or_duplicate_ids(self):
        candidate = copy.deepcopy(COMPLETE)
        candidate["checks"][next(iter(REQ))]["evidence"] = ""
        with self.assertRaises(ValueError):
            qualify(REQ, [candidate])
        with self.assertRaises(ValueError):
            qualify(REQ, [COMPLETE, COMPLETE])

    def test_recorded_result_reproduces(self):
        candidates = json.loads((HERE/"assessments.json").read_text())["candidates"]
        expected = json.loads((HERE/"gate-results.json").read_text())
        self.assertEqual(qualify(REQ, candidates), expected)
