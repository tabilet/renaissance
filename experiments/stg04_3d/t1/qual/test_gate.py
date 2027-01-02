"""Offline negative controls for the qualification gates (Dots' 10:46 and 12:00 UTC reviews):
each tampered copy of a real format-3 record must fail; the untouched record must pass."""
import copy, inspect, json, os, shutil, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import qualify as q
import mask_qual as m
F3 = os.path.join(HERE, "records-025602ad-f3")


def load(name):
    with open(os.path.join(F3, name)) as f:
        return json.load(f)


class StrictGate(unittest.TestCase):
    def setUp(self):
        self.rec = load("c2.json")
        self.verify = os.path.exists(self.rec["binary"])

    def bad(self, mutate, why):
        r = copy.deepcopy(self.rec)
        mutate(r)
        self.assertTrue(q.strict_gate(r, F3, verify_files=self.verify), why)

    def test_the_real_record_passes(self):
        self.assertEqual(q.strict_gate(self.rec, F3, verify_files=self.verify), [])

    def test_tampered_records_fail(self):
        def nonterminal(r, arm="unbroken"):
            return next(x for x in r["dumps"][arm] if x["cycle"] == 5)
        def phase_two_both(r):
            for arm in ("unbroken", "stopped"):
                nonterminal(r, arm)["phase"] = "2"
            next(p for p in r["points"] if p["cycle"] == 5)["phases"] = ["2", "2"]
        def drop_cpu(r):
            f = nonterminal(r)["files"]
            f.pop(next(k for k in f if ".cpu" in k))
        def drop_dump(r):
            r["dumps"]["unbroken"] = [x for x in r["dumps"]["unbroken"] if x["cycle"] != 5]
        def dup_dump(r):
            r["dumps"]["stopped"].insert(1, copy.deepcopy(r["dumps"]["stopped"][1]))
        def stops_gone(r):
            r["stops"] = []; r["restarts"] = []
        cases = {
            "equal but invalid phases at a nonterminal matched point": phase_two_both,
            "a .cpu hash removed from a nonterminal dump": drop_cpu,
            "one arm's dump time changed": lambda r: nonterminal(r, "stopped").__setitem__("time", "1.25"),
            "a dump's reason changed": lambda r: nonterminal(r).__setitem__("reason", "2"),
            "schema changed, hash kept": lambda r: r["schema"].__setitem__("build", "other"),
            "comparator hash replaced by another well-formed one": lambda r: r["comparator"].__setitem__(
                "experiments/stg04_3d/driver/enzo_verify.py", "a" * 64),
            "a duplicate logged cycle in the unbroken arm": lambda r: r["schedule"]["duplicates_unbroken"].append(["enzo.log", 3, [], [], "different"]),
            "empty schedule maps, summaries kept": lambda r: r["schedule"].update(unbroken_map={}, stopped_map={}),
            "digest changed": lambda r: r["schedule"].__setitem__("sha256_unbroken", "0" * 64),
            "all log counts deleted": lambda r: r["counts"].update(unbroken={}, stopped={}),
            "a matched nonterminal dump removed from one arm": drop_dump,
            "a duplicate dump": dup_dump,
            "a matched point marked unequal": lambda r: r["points"][1].__setitem__("equal", False),
            "a point's path changed": lambda r: r["points"][1].__setitem__("a", "elsewhere/DD0001/DD0001"),
            "the restart source's hash changed after the restart": lambda r: r["restarts"][0]["sha_after_restart"].__setitem__(
                next(iter(r["restarts"][0]["sha_after_restart"])), "b" * 64),
            "the restart's next stop changed": lambda r: r["restarts"][0]["edits"].__setitem__("StopCycle", "39"),
            "stops and restarts both deleted": stops_gone,
            "ranks changed": lambda r: r.__setitem__("ranks", 8),
            "binary hash changed": lambda r: r.__setitem__("binary_sha256", "1" * 64),
            "launched hashes gone": lambda r: r.pop("launched"),
            "revision unknown": lambda r: r["source_revision"].__setitem__("head", "f" * 40),
            "a leg's exit status": lambda r: r["first_leg"].__setitem__("rc", 1),
            "format changed": lambda r: r.__setitem__("format", 2),
        }
        for why, mut in cases.items():
            with self.subTest(why):
                self.bad(mut, why)

    def test_a_record_under_another_name_fails(self):
        with tempfile.TemporaryDirectory() as d:
            shutil.copy(os.path.join(F3, "c2.json"), os.path.join(d, "c1.json"))
            r = subprocess.run([sys.executable, os.path.join(HERE, "check_records.py"), d, "c1"], capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            r = subprocess.run([sys.executable, os.path.join(HERE, "check_records.py"), d, "late0"], capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)        # missing record

    def test_the_start_pairs_launch_hashes_are_taken_before_each_launch(self):
        src = inspect.getsource(q.pair)
        self.assertLess(src.index("a_launch = sha(a)"), src.index('rec["unbroken"] = mpi(n, [binary, "-r"'))
        self.assertLess(src.index("b_launch = sha(b)"), src.index('rec["first_leg"] = mpi(n, [binary, "-r"'))


class MaskGate(unittest.TestCase):
    def setUp(self):
        self.rec = load("mask2_collapse_2.json")
        self.verify = os.path.exists(self.rec["binary"])

    def test_the_real_record_passes(self):
        self.assertEqual(m.check(self.rec, "collapse_2", verify_files=self.verify), [])

    def test_tampered_records_fail(self):
        def redigest(r):
            r["keyed"]["sha256_unbroken"] = m.digest(r["keyed"]["unbroken"])
            r["keyed"]["sha256_restarted"] = m.digest(r["keyed"]["restarted"])
        def drop_flag_both(r):
            for side in ("unbroken", "restarted"):
                r["keyed"][side].pop(next(i for i, x in enumerate(r["keyed"][side]) if x[0][0] == "flag"))
            redigest(r)
        def double_flag_both(r):
            for side in ("unbroken", "restarted"):
                next(x for x in r["keyed"][side] if x[0][0] == "flag")[1] += 1
            redigest(r)
        def move_tile_both(r):
            for side in ("unbroken", "restarted"):
                x = next(x for x in r["keyed"][side] if x[0][0] == "field")
                x[0][2] = [0.5, 0.5, 0.5]
            redigest(r)
        def no_rc(r):
            r["runs"][1].pop("rc")
        cases = {
            "the stop time alone changed": lambda r: r["stop_dump"].__setitem__("time", "5.0"),
            "the census time changed": lambda r: r["census"].__setitem__("time", "5.0"),
            "a rebuild time changed": lambda r: r["rebuild_times"].__setitem__("start", ["5.0"]),
            "the same flag entry missing on both sides": drop_flag_both,
            "the same flag entry doubled on both sides": double_flag_both,
            "a root tile moved on both sides": move_tile_both,
            "one side differs": lambda r: r["keyed"]["restarted"][0].__setitem__(1, 5),
            "a digest left stale": lambda r: r["keyed"].__setitem__("sha256_unbroken", "0" * 64),
            "census emptied": lambda r: r["census"].__setitem__("keys", []),
            "wrong stop reason": lambda r: r["stop_dump"].__setitem__("reason", "1"),
            "wrong stop cycle": lambda r: r["stop_dump"].__setitem__("cycle", "36"),
            "one run's exit status deleted": no_rc,
            "a run's command changed": lambda r: r["runs"][2]["cmd"].__setitem__(-1, "elsewhere/DD0007/DD0007"),
            "ranks changed": lambda r: r.__setitem__("ranks", 8),
            "launched hash malformed": lambda r: r["launched"].__setitem__("restart", "x"),
            "census hierarchy hash malformed": lambda r: r["census"].__setitem__("hierarchy_sha256", "y"),
            "a hash value malformed": lambda r: r["keyed"]["unbroken"][0][0].__setitem__(5, "zz"),
            "malformed lines": lambda r: r.__setitem__("malformed", [["seg2.err", 1, "STG04MASK flag t=x"]]),
        }
        for why, mut in cases.items():
            with self.subTest(why):
                r = copy.deepcopy(self.rec)
                mut(r)
                self.assertTrue(m.check(r, "collapse_2", verify_files=self.verify), why)
        self.assertTrue(m.check(self.rec, "collapse_8", verify_files=self.verify))   # wrong expected case

    def test_check_masks_binds_names_and_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([sys.executable, os.path.join(HERE, "check_masks.py"), d], capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            shutil.copy(os.path.join(F3, "mask2_collapse_2.json"), os.path.join(d, "mask2_collapse_8.json"))
            r = subprocess.run([sys.executable, os.path.join(HERE, "check_masks.py"), d, "collapse_8"], capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)


class StartSource(unittest.TestCase):
    """The z = 30 -> 25 source rule, for both ways a prior record can name it (Dots' 12:31 UTC)."""
    def setUp(self):
        with open(os.path.join(HERE, "records-025602ad", "l2.json")) as f:
            self.prior = json.load(f)
        self.end = copy.deepcopy(self.prior["dumps"]["unbroken"][-1])
        self.build = self.prior["binary_sha256"]
        self.sha = q.sha(os.path.join(HERE, "records-025602ad", "l2.json"))

    def test_both_ways_of_naming_it_pass(self):
        self.assertEqual(self.sha, q.ACCEPTED_PRIORS["l2"])
        self.assertEqual(q.start_source_problems(self.prior, self.end, self.build, "l2", self.sha), [])
        named = dict(self.prior, z30_source=self.end["path"])     # a record that names it
        self.assertEqual(q.start_source_problems(named, self.end, self.build, "l2", "n" * 64,
                                                 accepted={"l2": "n" * 64}), [])

    def test_the_prior_must_be_the_accepted_record_and_a_z30_redshift_stop(self):
        bad_end = lambda **kw: dict(self.prior, dumps=dict(self.prior["dumps"], unbroken=self.prior["dumps"]["unbroken"][:-1] + [dict(self.end, **kw)]))
        cases = {"no bytes hash": (self.prior, None), "other bytes": (self.prior, "f" * 64),
                 "a CPU-time end": (bad_end(reason="2"), self.sha),
                 "z = 29": (bad_end(redshift="29.0"), self.sha), "z NaN": (bad_end(redshift="nan"), self.sha),
                 "z infinite": (bad_end(redshift="inf"), self.sha), "no z": (bad_end(redshift=None), self.sha),
                 "a format-3 prior failing the strict check": (dict(self.prior, format=q.FORMAT), self.sha)}
        for why, (prior, sha) in cases.items():
            with self.subTest(why):
                end = prior["dumps"]["unbroken"][-1]
                self.assertTrue(q.start_source_problems(prior, end, self.build, "l2", sha), why)

    def test_wrong_sources_fail(self):
        mid = self.prior["dumps"]["unbroken"][-2]
        cases = {
            "a named source that is not the end dump": (dict(self.prior, z30_source=mid["path"]), mid, self.build),
            "a named source missing from the inventory": (dict(self.prior, z30_source="l2/unbroken/RD0000/RedshiftOutput0000"), self.end, self.build),
            "another build": (self.prior, self.end, "0" * 64),
            "the prior did not pass": (dict(self.prior, verdict="fail"), self.end, self.build),
        }
        for k in ("time", "reason", "redshift", "cycle", "phase", "path"):
            e = dict(self.end); e[k] = "x"
            cases[f"source {k} differs"] = (self.prior, e, self.build)
        e = copy.deepcopy(self.end); e["files"][next(iter(e["files"]))] = "c" * 64
        cases["a source file hash differs"] = (self.prior, e, self.build)
        cases["no source at all"] = (self.prior, None, self.build)
        for why, (prior, entry, build) in cases.items():
            with self.subTest(why):
                self.assertTrue(q.start_source_problems(prior, entry, build, "l2", self.sha), why)


if __name__ == "__main__":
    unittest.main()
