"""HS-23 sub-verdict 1 and its space and time gate (source notes §34) on Enzo-shaped fake dumps
(driver/test_run_and_verify's JSON stand-in for HDF5) and the fake no-step reload. Synthetic:
no real dump is read here."""
import json
import os
import tempfile
import unittest

from experiments.stg04_3d.driver import enzo_chunk as ec, enzo_verify as ev
from experiments.stg04_3d.driver import test_run_and_verify as tv
from experiments.stg04_3d.t1 import real_dump as RD


class FakeBackend:
    """The corruptions' operations on the JSON stand-in: a flipped payload reads as a failed
    filter, as Fletcher32 makes it."""

    def _load(self, path):
        with open(path) as f:
            return json.load(f)

    def _save(self, path, ds):
        with open(path, "w") as f:
            json.dump(ds, f)

    def float_fields(self, path, grp):
        return [k.split("/", 1)[1] for k, v in self._load(path).items()
                if k.startswith(grp + "/") and v["dtype"] in ("f8", ">f8") and len(v["shape"]) == 3]

    def flip(self, path, dataset, itemsize=None):
        ds = self._load(path)
        if itemsize is not None and ds[dataset]["dtype"] not in ("i8", ">i8"):
            raise ValueError("not 8-byte")
        ds[dataset]["bad"] = True
        self._save(path, ds)

    def empty_group(self, path, grp):
        self._save(path, {k: v for k, v in self._load(path).items() if not k.startswith(grp + "/")})

    def add_dataset(self, path, name):
        ds = self._load(path)
        ds[name] = {"shape": [1], "dtype": "f8", "fletcher32": True, "data": [0.0]}
        self._save(path, ds)


def three_d(cwd, number=0):
    """A dump whose grids are three-dimensional, as Enzo's are."""
    return tv.enzo_like_dump(cwd, number, 10, 25.0, grids=((1, (4, 3, 2), 3), (2, (2, 2, 2), 0)))


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = os.path.join(self.tmp.name, "run")
        os.makedirs(self.d)
        self.src = three_d(self.d)
        self.scratch = os.path.join(self.tmp.name, "scratch")
        os.makedirs(self.scratch)
        self.t = [0.0]

    def tearDown(self):
        self.tmp.cleanup()

    def make_verify(self, restart=None, mode="fletcher32"):
        def make(run_dir_of):
            return ev.make_verifier(tv.FAKE_H5PY, run_dir_of, "/enzo", 8, os.path.join(self.scratch, "ev"),
                                    restart or tv.FakeRestart(), mode=mode, free_bytes=lambda p: 10 ** 12)
        return make

    def budget(self, free=10 ** 12, deadline=1e9):
        return RD.Budget({self.tmp.name: 10 ** 6}, {self.tmp.name: 10 ** 3}, deadline,
                         clock=lambda: self.t[0], free=lambda p: free)

    def run_checks(self, **kw):
        return RD.verifier_checks([self.src], kw.pop("make", self.make_verify()), FakeBackend(), self.scratch,
                                  kw.pop("budget", self.budget()), ev, ec, clock=lambda: self.t[0])


class Verifier(Fixture):
    def test_every_corruption_is_rejected_by_its_intended_check(self):
        rec = self.run_checks()
        self.assertTrue(rec["verdict"], rec)
        self.assertEqual([f["name"] for f in rec["faults"]], [c[0] for c in RD.CORRUPTIONS])
        for f in rec["faults"]:
            self.assertTrue(f["unmutated_ok"], f)
            self.assertTrue(f["rejected"] and f["by_intended"], f)
        self.assertTrue(rec["sources_unchanged"])
        self.assertEqual(os.listdir(self.scratch), ["ev"])          # every copy removed, records kept

    def test_a_common_rejection_alone_earns_no_credit(self):
        # the copy's OutputLog says nothing: every copy fails unmutated, so nothing is credited
        real = RD.fault_copy

        def unlogged(src, scratch, tag, ev_):
            run, p = real(src, scratch, tag, ev_)
            os.remove(os.path.join(run, "OutputLog"))
            return run, p
        RD.fault_copy = unlogged
        try:
            rec = self.run_checks()
        finally:
            RD.fault_copy = real
        self.assertFalse(rec["verdict"])
        self.assertTrue(all(not f["unmutated_ok"] for f in rec["faults"]))
        self.assertFalse(RD.intended("payload", "x.cpu0000: not in the run's OutputLog", ("x.cpu0000", "G/D")))

    def test_a_check_that_misses_a_corruption_fails(self):
        # a verifier that never reads payloads (read-back mode with nothing to compare against)
        # misses both flips, and HS-23 fails
        def make(run_dir_of):
            return ev.make_verifier(tv.FAKE_H5PY, run_dir_of, "/enzo", 8, os.path.join(self.scratch, "ev"),
                                    tv.FakeRestart(), mode="readback", readback_approval="test",
                                    free_bytes=lambda p: 10 ** 12)
        real = FakeBackend.flip

        def silent(self_, path, dataset, itemsize=None):
            pass                                  # read-back credits nothing without a manifest
        FakeBackend.flip = silent
        try:
            rec = self.run_checks(make=make)
        finally:
            FakeBackend.flip = real
        self.assertFalse(rec["verdict"])
        missed = [f["name"] for f in rec["faults"] if not f["rejected"]]
        self.assertEqual(missed, ["flip_float", "flip_particle"])

    def test_a_reload_that_changes_a_particle_value_fails_the_clean_dump(self):
        class Shift(tv.FakeRestart):
            def __call__(self, argv, cwd, timeout=None, on_start=None):
                rc = super().__call__(argv, cwd, timeout, on_start)
                for root, _, files in os.walk(cwd):
                    for f in files:
                        if f.endswith(".cpu0000") and "rcheck" in f:
                            q = os.path.join(root, f)
                            with open(q) as h:
                                ds = json.load(h)
                            k = next(k for k in ds if k.endswith("particle_position_x"))
                            ds[k]["data"][0] += 1e-9              # one tracer moved, counts unchanged
                            with open(q, "w") as h:
                                json.dump(ds, h)
                return rc
        rec = self.run_checks(make=self.make_verify(restart=Shift()))
        self.assertFalse(rec["verdict"])
        self.assertTrue([p for p in rec["clean"][0]["problems"] if "particle values differ by ID" in p])

    def test_a_changed_source_fails(self):
        real = RD.apply

        def on_source(name, p, backend, ev_):
            out = real(name, p, backend, ev_)
            if name == "extra_dataset":
                with open(self.src + ".boundary", "a") as f:
                    f.write("x")
            return out
        RD.apply = on_source
        try:
            rec = self.run_checks()
        finally:
            RD.apply = real
        self.assertFalse(rec["sources_unchanged"])
        self.assertFalse(rec["verdict"])


class BudgetGate(Fixture):
    def test_too_little_space_is_refused_before_anything_is_written(self):
        with self.assertRaises(RD.Refused):
            self.budget(free=10 ** 5)
        b = self.budget(free=10 ** 6 + 10 ** 3)
        with self.assertRaises(RD.Refused):
            b.need("fault copy", self.scratch, 10 ** 6 + 1, 1.0)
        rec = self.run_checks(budget=RD.Budget({self.tmp.name: 10}, {self.tmp.name: 10 ** 3}, 1e9,
                                              clock=lambda: 0.0, free=lambda p: 2000))
        self.assertFalse(rec["verdict"])
        self.assertTrue(rec["problems"][0].startswith("refused: verify"))
        self.assertEqual(os.listdir(self.scratch), [])              # nothing written

    def test_too_little_time_is_refused(self):
        self.t[0] = 1e9 - 10
        rec = self.run_checks()
        self.assertFalse(rec["verdict"])
        self.assertIn("before T1's deadline", rec["problems"][0])

    def test_a_path_off_every_reserved_filesystem_is_refused(self):
        b = self.budget()
        with self.assertRaises(RD.Refused):
            b.need("x", "/elsewhere", 1, 1)

    def test_free_space_is_recorded_at_start_and_end(self):
        b = self.budget()
        b.end()
        self.assertEqual([r["what"] for r in b.records], ["start", "end"])

    def test_an_absent_reload_time_fails(self):
        class NoTiming(tv.FakeRestart):
            pass
        real = ev.restart_check

        def untimed(*a, **kw):
            ok, rec = real(*a, **kw)
            rec.pop("reload_s", None)
            return ok, rec
        ev.restart_check = untimed
        try:
            rec = self.run_checks()
        finally:
            ev.restart_check = real
        self.assertIsNone(rec["clean"][0]["reload_s"])
        self.assertFalse(rec["verdict"])


class VerifierChanges(Fixture):
    def test_a_duplicate_grid_and_another_stem_are_rejected_by_the_verifier(self):
        for name, check in (("duplicate_grid", "grid listed twice"), ("other_stem", "other stem")):
            run, p = RD.fault_copy(self.src, self.scratch, f"x-{name}", ev)
            target = RD.apply(name, p, FakeBackend(), ev)
            v = self.make_verify()(lambda q: run)(p)
            self.assertTrue([x for x in v.problems if RD.intended(check, x, target)], v.problems)


if __name__ == "__main__":
    unittest.main()


class Combined(Fixture):
    def test_hs23_passes_only_with_all_four_sub_verdicts(self):
        from experiments.stg04_3d.t1 import stages
        good = {"verdict": True}
        self.assertTrue(RD.combine({k: good for k in RD.SUB_VERDICTS})["verdict"])
        for k in RD.SUB_VERDICTS:
            parts = {j: good for j in RD.SUB_VERDICTS if j != k}
            self.assertFalse(RD.combine(parts)["verdict"], k)              # one not written
            self.assertFalse(RD.combine(dict(parts, **{k: {"verdict": 1}}))["verdict"], k)
        rec = {"judged": {"real_dump_checks": RD.combine({"verifier": good})}}
        self.assertIn("HS-23", stages.stage_a_gates(rec)["failed"])

    def test_space_and_time_records(self):
        b = self.budget()
        ver = self.run_checks(budget=b)
        b.end()
        st = RD.space_time(b, ver)
        self.assertTrue(st["verdict"], st)
        ver["faults"][0]["verify_s"][1] = None
        self.assertFalse(RD.space_time(b, ver)["verdict"])
        b2 = self.budget()
        self.assertFalse(RD.space_time(b2, ver)["verdict"])                 # no end record

    def test_the_step_fails_without_its_space_estimates(self):
        self.assertFalse(RD.step([self.src], {}, "b", "/enzo", self.scratch, 1e9, None, None, None,
                                 h5py=tv.FAKE_H5PY)["verdict"])


class RepeatedParticles(Fixture):
    def test_a_repeated_particle_id_is_a_difference(self):
        with open(self.src + ".cpu0000") as f:
            ds = json.load(f)
        k = next(k for k in ds if k.endswith("particle_index"))
        ds[k]["data"][1] = ds[k]["data"][0]
        with open(self.src + ".cpu0000", "w") as f:
            json.dump(ds, f)
        self.assertTrue([d for d in ev.compare_states(tv.FAKE_H5PY, self.src, self.src) if "repeats particle IDs" in d])
