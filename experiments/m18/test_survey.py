"""M18 survey: the gate is M05's, unchanged; the manifest is complete and cited; the
ranking and the search log follow the frozen protocol; the committed result is current."""
import copy
import json
import os
import re
import shutil
import tempfile
import unittest

from experiments.m18 import survey as S

PROTOCOL = S.load_json("protocol.json")
MANIFEST = S.load_json("assessments.json")
LOG = S.load_json("search-log.json")
GATE, REQ = S.gate(PROTOCOL)


class Gate(unittest.TestCase):
    def test_changed_gate_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            for key in ("requirements", "decision_rule"):
                os.makedirs(os.path.join(d, os.path.dirname(PROTOCOL["gate"][key])), exist_ok=True)
                shutil.copy(os.path.join(S.ROOT, PROTOCOL["gate"][key]), os.path.join(d, PROTOCOL["gate"][key]))
            with open(os.path.join(d, PROTOCOL["gate"]["decision_rule"]), "a") as fh:
                fh.write("\n")
            root = S.ROOT
            try:
                S.ROOT = d
                with self.assertRaises(ValueError):
                    S.gate(PROTOCOL)
            finally:
                S.ROOT = root

    def test_decision_is_the_gate_s(self):
        decision = GATE.qualify(REQ, MANIFEST["candidates"])
        self.assertEqual(S.summarize()["decision"], decision)
        self.assertFalse(decision["any_science_route_qualified"])


class Manifest(unittest.TestCase):
    def test_every_check_is_stated_and_cited(self):
        for c in MANIFEST["candidates"]:
            self.assertEqual(set(c["checks"]), set(REQ), c["id"])
            self.assertIn(c["release"], S.RELEASE_ORDER, c["id"])
            for key, check in c["checks"].items():
                ev = check["evidence"]
                cited = re.search(r"https://\S+", ev) and "2026-11-29" in ev
                carried = "M05" in ev and "2026-11-21" in ev
                self.assertTrue(cited or carried, f"{c['id']}/{key}")

    def test_documentation_never_verifies_raw_fields(self):
        for c in MANIFEST["candidates"]:
            if c["id"] != "yt-enzo-prefix":            # M05's own file read, carried forward
                self.assertNotEqual(c["checks"]["raw_fields_read"]["state"], "verified", c["id"])

    def test_m05_candidates_and_peter_s_lead_are_assessed(self):
        ids = {c["id"] for c in MANIFEST["candidates"]}
        m05 = {c["id"] for c in S.load_json("../m05/assessments.json")["candidates"]}
        self.assertLessEqual(m05, ids)
        self.assertIn("camels", ids)


class Ranking(unittest.TestCase):
    def test_rule(self):
        def cand(name, release, states):
            checks = {k: {"state": "not_verified", "evidence": "x"} for k in REQ}
            for k, v in states.items():
                checks[k]["state"] = v
            return dict(id=name, kind="target_simulation", release=release, access="", source="", checks=checks)
        m = dict(candidates=[cand("b", "forthcoming", {}), cand("a", "released", {"precursor_cadence": "inadequate"}),
                             cand("c", "released", {}), dict(cand("d", "released", {}), kind="later_benchmark")])
        rows = S.rank(m, GATE.qualify(REQ, m["candidates"]))
        self.assertEqual([r["id"] for r in rows], ["c", "b", "a"])
        self.assertEqual(rows[2]["inadequate"], ["precursor_cadence"])


class Log(unittest.TestCase):
    def test_frozen_format_and_limits(self):
        out = S.check_log(PROTOCOL, LOG)
        self.assertEqual(out["frozen_searches"], 10)
        self.assertLessEqual(out["page_reads"], PROTOCOL["limits"]["page_reads"])

    def test_bad_entries_are_refused(self):
        bad = copy.deepcopy(LOG)
        bad[3]["outcome"] = "guessed"
        with self.assertRaises(ValueError):
            S.check_log(PROTOCOL, bad)
        bad = copy.deepcopy(LOG)
        self.assertEqual(bad[10]["candidates"], ["lumina-summaries"])   # Lumina already has two extra searches
        bad.insert(10, dict(bad[10]))
        for i, e in enumerate(bad, 1):
            e["seq"] = i
        with self.assertRaisesRegex(ValueError, "limit"):       # a third extra search for one candidate
            S.check_log(PROTOCOL, bad)


class Committed(unittest.TestCase):
    def test_result_is_current(self):
        with open(S.RESULTS) as fh:
            self.assertEqual(json.load(fh), json.loads(json.dumps(S.summarize(), sort_keys=True)))


if __name__ == "__main__":
    unittest.main()
