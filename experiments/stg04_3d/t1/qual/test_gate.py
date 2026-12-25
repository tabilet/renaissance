"""Offline negative controls for the qualification gates (Dots' 10:46 UTC review): each
tampered copy of a real record must fail the strict gate; the untouched record must pass."""
import copy, json, os, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import qualify as q
REC = os.path.join(HERE, "records-025602ad", "late0.json")


class StrictGate(unittest.TestCase):
    def setUp(self):
        self.rec = json.load(open(REC))
        self.verify = os.path.exists(self.rec["binary"])

    def bad(self, mutate, why):
        r = copy.deepcopy(self.rec)
        mutate(r)
        self.assertTrue(q.strict_gate(r, os.path.dirname(REC), verify_files=self.verify), why)

    def test_the_real_record_passes(self):
        self.assertEqual(q.strict_gate(self.rec, os.path.dirname(REC), verify_files=self.verify), [])

    def test_tampered_records_fail(self):
        def drop_dump(r):
            r["dumps"]["unbroken"] = [x for x in r["dumps"]["unbroken"] if x["cycle"] != 0]
        def dup_dump(r):
            r["dumps"]["stopped"].insert(1, copy.deepcopy(r["dumps"]["stopped"][1]))
        def as_late(r):
            r["pair"] = "late"
        def stops_gone(r):
            r["stops"] = []; r["restarts"] = []; r["pair"] = "late"
        cases = {
            "empty schedule maps, summaries kept": lambda r: r["schedule"].update(unbroken_map={}, stopped_map={}),
            "one schedule entry changed": lambda r: r["schedule"]["stopped_map"].__setitem__("5", ["1e-02", "1.0"]),
            "digest changed": lambda r: r["schedule"].__setitem__("sha256_unbroken", "0" * 64),
            "all log counts deleted": lambda r: r["counts"].update(unbroken={}, stopped={}),
            "a planned log missing": lambda r: r["counts"]["stopped"].clear(),
            "a reorder counted": lambda r: r["counts"]["unbroken"]["enzo.log"].__setitem__("writer_reorders", 1),
            "matched nonterminal dump removed from one arm": drop_dump,
            "duplicate dump": dup_dump,
            "matched point marked unequal": lambda r: r["points"][0].__setitem__("equal", False),
            "point phase changed": lambda r: r["points"][0].__setitem__("phases", ["1", "0"]),
            "point path changed": lambda r: r["points"][0].__setitem__("a", "elsewhere/DD0000/DD0000"),
            "point removed": lambda r: r["points"].pop(0),
            "end dump phase changed": lambda r: r["dumps"]["stopped"][-1].__setitem__("phase", "0"),
            "file hash malformed": lambda r: r["dumps"]["unbroken"][0]["files"].__setitem__("DD0000", "x"),
            "file inventory emptied": lambda r: r["dumps"]["unbroken"][0].__setitem__("files", {}),
            "binary hash changed": lambda r: r.__setitem__("binary_sha256", "1" * 64),
            "launched hashes gone": lambda r: r.pop("launched"),
            "revision not clean": lambda r: r["source_revision"].__setitem__("uncommitted_experiment_changes", True),
            "revision unknown": lambda r: r["source_revision"].__setitem__("head", "f" * 40),
            "planned restarts missing (plan has a stop at 90)": as_late,
            "stops and restarts both deleted": stops_gone,
            "ranks changed": lambda r: r.__setitem__("ranks", 8),
            "a leg's exit status": lambda r: r["first_leg"].__setitem__("rc", 1),
            "problems listed": lambda r: r.__setitem__("problems", ["x"]),
        }
        for why, m in cases.items():
            with self.subTest(why):
                self.bad(m, why)

    def test_check_records_fails_on_a_missing_record(self):
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([sys.executable, os.path.join(HERE, "check_records.py"), d, "late0"],
                               capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)




class MaskGate(unittest.TestCase):
    REC = os.path.join(HERE, "records-025602ad", "mask2_collapse_2.json")

    def test_mask_record_and_tampered_copies(self):
        import mask_qual as m
        with open(self.REC) as f:
            rec = json.load(f)
        self.assertEqual(m.check(rec), [])
        def drop_flag_both(r):
            for side in ("unbroken", "restarted"):
                i = next(i for i, x in enumerate(r["keyed"][side]) if x[0][0] == "flag")
                r["keyed"][side].pop(i)
            r["keyed"]["sha256_unbroken"] = m.digest(r["keyed"]["unbroken"])
            r["keyed"]["sha256_restarted"] = m.digest(r["keyed"]["restarted"])
        def dup_flag_both(r):
            for side in ("unbroken", "restarted"):
                x = next(x for x in r["keyed"][side] if x[0][0] == "flag")
                x[1] += 1
            r["keyed"]["sha256_unbroken"] = m.digest(r["keyed"]["unbroken"])
            r["keyed"]["sha256_restarted"] = m.digest(r["keyed"]["restarted"])
        cases = {
            "the same flag entry missing on both sides (digests recomputed)": drop_flag_both,
            "the same flag entry doubled on both sides": dup_flag_both,
            "one side differs": lambda r: r["keyed"]["restarted"][0].__setitem__(1, 5),
            "digest left stale": lambda r: r["keyed"].__setitem__("sha256_unbroken", "0" * 64),
            "census emptied": lambda r: r["census"].__setitem__("keys", []),
            "wrong stop (not the cycle stop)": lambda r: r["stop_dump"].__setitem__("reason", "1"),
            "wrong stop cycle": lambda r: r["stop_dump"].__setitem__("cycle", "36"),
            "field hashes not one per rank": lambda r: r.__setitem__("ranks", 8),
            "a run failed": lambda r: r["runs"][2].__setitem__("rc", 1),
            "launched hashes gone": lambda r: r.pop("launched"),
            "malformed lines": lambda r: r.__setitem__("malformed", [["seg2.err", 1, "STG04MASK flag t=x"]]),
        }
        for why, mut in cases.items():
            with self.subTest(why):
                r = copy.deepcopy(rec)
                mut(r)
                self.assertTrue(m.check(r), why)

    def test_check_masks_fails_on_an_empty_directory(self):
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([sys.executable, os.path.join(HERE, "check_masks.py"), d], capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
