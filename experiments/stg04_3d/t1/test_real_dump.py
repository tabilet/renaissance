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
        def make(run_dir_of, sample=None):
            return ev.make_verifier(tv.FAKE_H5PY, run_dir_of, "/enzo", 8, os.path.join(self.scratch, "ev"),
                                    restart or tv.FakeRestart(), mode=mode, free_bytes=lambda p: 10 ** 12,
                                    sample=sample)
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
            self.assertTrue(f["unmutated"]["ok"], f)
            self.assertTrue(f["rejected"] and f["by_intended"], f)
        self.assertTrue(rec["sources_unchanged"])
        self.assertEqual(os.listdir(self.scratch), ["ev"])          # every copy removed once all passed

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
        self.assertTrue(all(not f["unmutated"]["ok"] for f in rec["faults"]))
        self.assertFalse(RD.intended("payload", "x.cpu0000: not in the run's OutputLog", ("x.cpu0000", "G/D")))

    def test_a_check_that_misses_a_corruption_fails(self):
        # a verifier that never reads payloads (read-back mode with nothing to compare against)
        # misses both flips, and HS-23 fails
        def make(run_dir_of, sample=None):
            return ev.make_verifier(tv.FAKE_H5PY, run_dir_of, "/enzo", 8, os.path.join(self.scratch, "ev"),
                                    tv.FakeRestart(), mode="readback", readback_approval="test",
                                    free_bytes=lambda p: 10 ** 12, sample=sample)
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
        self.assertTrue([p for p in rec["clean"][0]["clean"]["problems"] if "particle values differ by ID" in p])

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
        self.assertIsNone(rec["clean"][0]["clean"]["reload_s"])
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
        chunks = {"verifications": [], "samples": [],
                  "timings": [{"leg": "unbroken", "launch": 0, "enzo_s": 1.0, "launch_to_verified_s": 2.0,
                               "verification_tail_s": 1.0, "first_cycle_s": "unavailable: no timestamp"}]}
        st = RD.space_time(b, ver, chunks=chunks)
        self.assertTrue(st["verdict"], st)
        self.assertFalse(RD.space_time(b, ver)["verdict"])                  # part 2's records missing
        ver["faults"][0]["seconds"]["mutated"] = None
        self.assertFalse(RD.space_time(b, ver, chunks=chunks)["verdict"])
        b2 = self.budget()
        self.assertFalse(RD.space_time(b2, ver, chunks=chunks)["verdict"])  # no end record

    def test_the_step_fails_without_its_space_estimates(self):
        self.assertFalse(RD.step([self.src], {}, "b", "/enzo", self.scratch, 1e9, None, None, None,
                                 h5py=tv.FAKE_H5PY)["verdict"])


class RepeatedParticles(Fixture):
    def test_a_repeated_particle_id_is_a_difference(self):
        with open(self.src + ".cpu0000") as f:
            ds = json.load(f)
        k = next(k for k in ds if k.endswith("particle_index"))
        # two tracers (type 3) with one ID; a dark matter particle and a tracer may share an
        # ID, since the identity is (type, ID) (Dots' 22:18 UTC review)
        ds[k]["data"][2] = ds[k]["data"][1]
        with open(self.src + ".cpu0000", "w") as f:
            json.dump(ds, f)
        self.assertTrue([d for d in ev.compare_states(tv.FAKE_H5PY, self.src, self.src, schema_kw={},
                                                           scratch=os.path.join(self.scratch, "cmp"))
                         if "repeats particle identities" in d])


class ReviewE38c714(Fixture):
    """Dots' review of e38c714."""

    def test_the_reload_leaves_copies_read_only_and_the_step_restores_only_them(self):
        import stat
        real = RD._rewritable
        RD._rewritable = lambda d: None                 # without it, the first mutation is refused
        try:
            rec = self.run_checks()
        finally:
            RD._rewritable = real
        self.assertFalse(rec["verdict"])
        self.assertTrue([p for p in rec["problems"] if "PermissionError" in p], rec["problems"])
        self.assertTrue(rec["faults"][0]["copy"] and os.path.exists(rec["faults"][0]["copy"]))   # kept
        modes = {f: stat.S_IMODE(os.stat(f).st_mode) for f in ec.dump_files(self.src)}
        self.scratch = os.path.join(self.tmp.name, "scratch2")
        os.makedirs(self.scratch)
        rec = self.run_checks()
        self.assertTrue(rec["verdict"], rec["problems"])
        self.assertTrue(rec["source_modes_restored"])
        self.assertEqual({f: stat.S_IMODE(os.stat(f).st_mode) for f in ec.dump_files(self.src)}, modes)

    def test_a_copy_that_fails_unmutated_is_never_mutated(self):
        real = RD.apply
        called = []
        RD.apply = lambda *a: called.append(a) or real(*a)

        class Fails(tv.FakeRestart):
            n = 0

            def __call__(self, argv, cwd, timeout=None, on_start=None):
                Fails.n += 1                                  # the clean source's reload passes,
                if Fails.n > 1:                               # every copy's fails
                    return 1
                return super().__call__(argv, cwd, timeout, on_start)
        try:
            rec = self.run_checks(make=self.make_verify(restart=Fails()))
        finally:
            RD.apply = real
        self.assertFalse(called)
        self.assertFalse(rec["verdict"])
        self.assertTrue(all(not f["unmutated"]["ok"] and "target" not in f for f in rec["faults"]))

    def test_the_last_operation_ending_late_keeps_its_evidence(self):
        real = ev.restart_check
        count = [0]

        def slow(*a, **kw):
            count[0] += 1
            if count[0] == 1 + 2 * len(RD.CORRUPTIONS):  # the last mutated verify's reload... none runs
                self.t[0] = 2e9
            return real(*a, **kw)
        ev.restart_check = slow
        verify_calls = [0]
        orig = self.make_verify()

        def make(run_dir_of, sample=None):
            v = orig(run_dir_of, sample)

            def wrapped(p):
                verify_calls[0] += 1
                out = v(p)
                if verify_calls[0] == 1 + 2 * len(RD.CORRUPTIONS):
                    self.t[0] = 2e9                         # the last verify ends past the deadline
                return out
            return wrapped
        try:
            rec = self.run_checks(make=make)
        finally:
            ev.restart_check = real
        self.assertFalse(rec["verdict"])
        self.assertTrue(rec["problems"][0].startswith("late:"), rec["problems"])
        last = rec["faults"][-1]
        self.assertEqual(last["name"], RD.CORRUPTIONS[-1][0])
        self.assertTrue(last["copy"] and os.path.exists(last["copy"]))     # evidence kept

    def test_a_sibling_path_or_another_device_is_refused(self):
        root = os.path.join(self.tmp.name, "abc")
        sib = os.path.join(self.tmp.name, "abcd")
        os.makedirs(root)
        os.makedirs(sib)
        b = RD.Budget({root: 10 ** 6}, {root: 0}, 1e9, clock=lambda: 0.0, free=lambda p: 10 ** 9)
        with self.assertRaises(RD.Refused):
            b.need("x", os.path.join(sib, "f"), 1, 0)
        b.need("x", os.path.join(root, "f"), 1, 0)
        dev = {os.path.realpath(root): 1}
        b2 = RD.Budget({root: 10 ** 6}, {root: 0}, 1e9, clock=lambda: 0.0, free=lambda p: 10 ** 9,
                       device=lambda p: dev.get(os.path.realpath(p), 2))
        nested = os.path.join(root, "mnt")
        os.makedirs(nested)
        with self.assertRaises(RD.Refused):                   # a nested mount is another device
            b2.need("x", os.path.join(nested, "f"), 1, 0)

    def test_an_operation_over_the_allocation_is_refused_despite_ample_disk(self):
        b = RD.Budget({self.tmp.name: 100}, {self.tmp.name: 0}, 1e9, clock=lambda: 0.0, free=lambda p: 10 ** 12)
        key = b.need("a", self.scratch, 60, 0)
        b.hold(key, 60)
        with self.assertRaises(RD.Refused) as e:
            b.need("b", self.scratch, 60, 0)
        self.assertIn("allocation", str(e.exception))
        rec = self.run_checks(budget=RD.Budget({self.tmp.name: 50}, {self.tmp.name: 0}, 1e9,
                                              clock=lambda: 0.0, free=lambda p: 10 ** 12))
        self.assertFalse(rec["verdict"])
        self.assertIn("allocation", rec["problems"][0])

    def test_peak_holding_is_recorded(self):
        b = self.budget()
        self.run_checks(budget=b)
        b.end()
        self.assertGreater([r for r in b.records if r["what"] == "end"][0]["peak_held_estimate"], 0)

    def test_each_rejection_must_name_the_mutated_file(self):
        t = ("data0000.cpu0000", "Grid00000001/HS23_Extra", 1)
        self.assertFalse(RD.intended("missing file", "other.cpu0000: missing file", t))
        self.assertTrue(RD.intended("missing file", "data0000.cpu0000: missing file", t))
        self.assertFalse(RD.intended("not in the schema", "data0000.cpu0000:Grid00000002/X: not in the schema", t))
        self.assertTrue(RD.intended("not in the schema", "data0000.cpu0000:Grid00000001/HS23_Extra: not in the schema", t))
        self.assertFalse(RD.intended("grid listed twice", "schema: grid 2 is listed twice in the hierarchy", t))

    def test_the_frozen_schema_must_cover_each_source(self):
        frozen = {"field_itemsize": 8, "particle_float_itemsize": 8, "index_itemsize": 8, "type_itemsize": 8,
                  "extra": [], "source": {}}
        ok, cov = RD.schema_covers(ev, tv.FAKE_H5PY, frozen, self.src)
        self.assertTrue(ok, cov)
        rec = RD.verifier_checks([self.src], self.make_verify(), FakeBackend(), self.scratch, self.budget(), ev, ec,
                                 clock=lambda: self.t[0], frozen=dict(frozen, index_itemsize=4), h5py=tv.FAKE_H5PY)
        self.assertFalse(rec["verdict"])
        self.assertTrue([p for p in rec["problems"] if "does not cover" in p])

    def test_the_step_preflights_before_creating_its_directory(self):
        scratch = os.path.join(self.tmp.name, "nope", "real-dump-checks")
        r = RD.step([self.src], {"build": "b", "role": "T3", **{k: 8 for k in ("field_itemsize",
                    "particle_float_itemsize", "index_itemsize", "type_itemsize")}, "extra": [],
                    "required_fields": [], "min_attributes": 0, "memory_dtypes": []}, "b", "/enzo", scratch, 1e9,
                    10, 10, None, h5py=tv.FAKE_H5PY)
        self.assertFalse(r["verdict"])
        self.assertFalse(os.path.exists(os.path.dirname(scratch)))


class Review002d5cf(Fixture):
    """Dots' review of 002d5cf."""

    def test_an_expired_deadline_starts_nothing(self):
        self.t[0] = 2e9
        with self.assertRaises(RD.Refused):
            self.budget()
        scratch = os.path.join(self.tmp.name, "late-step")
        frozen = {"build": "b", "role": "T3", "field_itemsize": 8, "particle_float_itemsize": 8,
                  "index_itemsize": 8, "type_itemsize": 8, "extra": [], "required_fields": [],
                  "min_attributes": 0, "memory_dtypes": []}
        r = RD.step([self.src], frozen, "b", "/enzo", scratch, 0.0, 10 ** 6, 10, None, h5py=tv.FAKE_H5PY)
        self.assertFalse(r["verdict"])
        self.assertFalse(os.path.exists(scratch))

    def test_a_mutation_that_would_grow_past_the_allocation_is_refused_first(self):
        copy = RD.dir_bytes(os.path.dirname(self.src)) + 4096
        reload_ = int(RD.dump_bytes(ec, self.src) * ev.SPACE_FACTOR)
        self.assertGreater(RD.growth_bytes(copy), reload_)
        allowance = copy + RD.growth_bytes(copy) - 1                    # the reloads fit, the growth not
        b = RD.Budget({self.tmp.name: allowance}, {self.tmp.name: 0}, 1e9, clock=lambda: self.t[0],
                      free=lambda p: 10 ** 12)
        rec = self.run_checks(budget=b)
        self.assertFalse(rec["verdict"])
        self.assertIn("mutate flip_float", rec["problems"][0])
        f = rec["faults"][0]
        self.assertNotIn("target", f)                                    # nothing was mutated
        self.assertTrue(os.path.exists(f["copy"]))
        copy_file = os.path.join(f["copy"], "DD0000", "data0000.cpu0000")
        with open(copy_file) as h, open(self.src + ".cpu0000") as g:
            self.assertEqual(h.read(), g.read())

    def test_copy_and_reload_are_held_together_and_the_disk_measured(self):
        b = self.budget()
        rec = self.run_checks(budget=b)
        b.end()
        copy = RD.dir_bytes(os.path.dirname(self.src)) + 4096
        reload_ = int(RD.dump_bytes(ec, self.src) * ev.SPACE_FACTOR)
        end = [r for r in b.records if r["what"] == "end"][0]
        self.assertGreaterEqual(end["peak_held_estimate"], copy + reload_)
        self.assertGreater(rec["observed_allocated_bytes"], 0)
        self.assertEqual(end["held_at_end"], 0)                          # every deletion confirmed

    def test_a_failed_cleanup_is_not_credited(self):
        real = RD._delete
        RD._delete = lambda d: None
        try:
            rec = self.run_checks()
        finally:
            RD._delete = real
        self.assertFalse(rec["verdict"])
        self.assertTrue([p for p in rec["problems"] if "deletion not confirmed" in p])

    def test_a_late_verification_keeps_its_outcome_and_time(self):
        calls = [0]
        orig = self.make_verify()

        def make(run_dir_of, sample=None):
            v = orig(run_dir_of, sample)

            def wrapped(p):
                calls[0] += 1
                out = v(p)
                if calls[0] == 3:                      # the first copy's mutated verification
                    self.t[0] = 2e9
                return out
            return wrapped
        rec = self.run_checks(make=make)
        f = rec["faults"][0]
        self.assertIn("mutated", f)
        self.assertIn("mutated", f["seconds"])
        self.assertTrue(rec["problems"][0].startswith("late:"))
        self.assertTrue(os.path.exists(f["copy"]))


class Review4419f36(Fixture):
    """Dots' review of 4419f36: the occupancy inside the reload."""

    class BigReload(tv.FakeRestart):
        """A reload whose temporary output is far larger than everything the step keeps, and
        which restart_check deletes before it returns."""
        size = 4 << 20

        def __call__(self, argv, cwd, timeout=None, on_start=None):
            rc = super().__call__(argv, cwd, timeout, on_start)
            with open(os.path.join(cwd, "big-temporary-output"), "wb") as f:
                f.write(os.urandom(self.size))
            return rc

    def test_a_large_temporary_reload_is_seen_inside_it(self):
        b = RD.Budget({self.tmp.name: 10 ** 8}, {self.tmp.name: 10 ** 3}, 1e9, clock=lambda: self.t[0],
                      free=lambda p: 10 ** 12)
        rec = self.run_checks(make=self.make_verify(restart=self.BigReload()), budget=b)
        self.assertTrue(rec["verdict"], rec["problems"])
        self.assertGreaterEqual(rec["observed_allocated_bytes"], self.BigReload.size)
        inside = rec["clean"][0]["clean"]["reload_sample"]
        self.assertGreaterEqual(inside["allocated"], self.BigReload.size)
        after = [s for s in rec["samples"] if s["where"] == "after an operation"]
        self.assertTrue(all(s["allocated"] < self.BigReload.size for s in after))   # gone on return
        self.assertIn("lower bound", rec["observed_is"])

    def test_a_reload_over_the_allocation_fails(self):
        b = RD.Budget({self.tmp.name: 10 ** 6}, {self.tmp.name: 10 ** 3}, 1e9, clock=lambda: self.t[0],
                      free=lambda p: 10 ** 12)
        rec = self.run_checks(make=self.make_verify(restart=self.BigReload()), budget=b)
        self.assertFalse(rec["verdict"])
        self.assertFalse(rec["clean"][0]["clean"]["reload_sample"]["within_allocation"])

    def test_a_missing_sample_inside_a_reload_fails(self):
        orig = self.make_verify()
        rec = self.run_checks(make=lambda run_dir_of, sample=None: orig(run_dir_of, None))
        self.assertFalse(rec["verdict"])
        self.assertTrue([p for p in rec["problems"] if "no allocated-byte sample inside it" in p])

    def test_zero_time_left_refuses_even_an_instant_operation(self):
        t = [0.0]
        b = RD.Budget({self.tmp.name: 10}, {self.tmp.name: 0}, 5.0, clock=lambda: t[0], free=lambda p: 10 ** 9)
        t[0] = 5.0
        with self.assertRaises(RD.Refused):
            b.need("instant", self.scratch, 0, 0.0)

    def test_a_cleanup_error_keeps_the_path_in_the_record(self):
        real = RD._delete

        def boom(d):
            raise OSError("device busy")
        RD._delete = boom
        try:
            rec = self.run_checks()
        finally:
            RD._delete = real
        self.assertFalse(rec["verdict"])
        bad = [p for p in rec["problems"] if p.startswith("deleting ") and "device busy" in p]
        self.assertEqual(len(bad), len(RD.CORRUPTIONS))
        self.assertTrue(all(os.path.exists(f["copy"]) for f in rec["faults"]))


class Backend(unittest.TestCase):
    def test_the_real_backend_exists_with_every_operation(self):
        # the HDF5 backend that step() builds (lost in one revision and restored; a test now)
        b = RD.H5Backend(None, ev)
        for name in ("float_fields", "flip", "empty_group", "add_dataset"):
            self.assertTrue(callable(getattr(b, name)), name)
