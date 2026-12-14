"""§5.4 continuity check: inputs, traces and extra links."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from experiments.s4 import continuity as ct
from experiments.s4 import flow
from experiments.s4 import tracks as tk
from experiments.m10 import evaluate as ev
from experiments.m10 import scenes


class Inputs(unittest.TestCase):
    def test_archived_scenes(self):
        pairs = ct.archived_scenes()
        self.assertEqual(len(pairs), 27)
        self.assertEqual(len(set(pairs)), 27)

    def test_changed_manifest_refused(self):
        seeds = json.loads(ct.SEEDS.read_text())
        seeds["nested"][0] += 1
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"seeds.json"
            path.write_text(json.dumps(seeds))
            with mock.patch.object(ct, "SEEDS", path), self.assertRaises(ValueError):
                ct.archived_scenes()


class Trace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kind, cls.seed = "nested", 1837351010
        cls.out = ct.revised_flow(cls.kind, cls.seed)
        obs = ev._strict_dataset(scenes.create_scene(cls.kind, seed=cls.seed))
        cls.plain = flow.detect(obs)

    def test_detector_unchanged_by_tracing(self):
        traced, _ = ct._detect_traced(ev._strict_dataset(scenes.create_scene(self.kind, seed=self.seed)))
        self.assertEqual([(o["id"], o["state"], o["parent_id"], o["parent_state"]) for o in traced],
                         [(o["id"], o["state"], o["parent_id"], o["parent_state"]) for o in self.plain])
        self.assertIs(tk.parent_links.__name__, "parent_links")

    def test_decisions_match_detector(self):
        for link in self.out["links"]:
            det = self.plain[link["child_detection"]]
            self.assertEqual(link["decision"]["state"], det["parent_state"])
            if det["parent_state"] == "linked":
                self.assertEqual(link["decision"]["parent"], det["parent_id"])

    def test_geometry_rows_agree_with_verdict(self):
        for link in self.out["links"]:
            for v in link["trace"]["by_factor"].values():
                rows = v["geometry_by_epoch"]
                ok = all(r["present"] and r["orientation_pass"] and r["enclosed_pass"] and r["centre_pass"]
                         for r in rows)
                self.assertEqual(ok, v["geometry_verdict"] == tk.PASS)

    def test_undecided_true_link_not_extra(self):
        undecided = [lk for lk in self.out["links"] if lk["decision"]["state"] != "linked"]
        self.assertTrue(undecided)
        self.assertEqual(self.out["extra_links"], [])
        for lk in undecided:
            self.assertIsNotNone(lk["reason"])


if __name__ == "__main__":
    unittest.main()
