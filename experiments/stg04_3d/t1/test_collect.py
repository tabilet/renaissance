"""Finding T1's samples from Enzo's OutputLog with realistic names (Dots ebd2125 third review,
item 1): redshift outputs RD####/RD####, data dumps DD####/DD####, a coincident pair, the
restart test's halves and the run that resumes from a redshift output, and a failure recorded
when the first half wrote nothing. No yt here: read_dump is replaced by the log itself."""
import os
import tempfile
import types
import unittest

import numpy as np
from unittest import mock

from experiments.stg04_3d.t1 import collect, problems, run as runmod, stages


def fake_run(d, outputs):
    """outputs: [(dirname, cycle, time)] in the order Enzo wrote them."""
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "OutputLog"), "a") as log:
        for name, cycle, time_ in outputs:
            os.makedirs(os.path.join(d, name), exist_ok=True)
            open(os.path.join(d, name, name), "w").close()
            log.write(f"DATASET WRITTEN ./{name}/{name} {cycle:8d} {time_!r} 0 1\n")


class Samples(unittest.TestCase):
    def test_pancake_to_z2_has_first_redshifts_and_final_dump(self):
        with tempfile.TemporaryDirectory() as d:
            fake_run(d, [("DD0000", 0, 1.0), ("RD0000", 40, 2.0), ("RD0001", 90, 3.0),
                         ("RD0002", 130, 3.5), ("DD0001", 160, 4.0)])
            names = [os.path.basename(p) for p in collect.dump_paths(d)]
            self.assertEqual(names, ["DD0000", "RD0000", "RD0001", "RD0002", "DD0001"])

    def test_resumed_end_on_a_redshift_output_writes_no_final_dump(self):
        with tempfile.TemporaryDirectory() as d:
            # the half to z = 5: its last cycle wrote RD0001 at z = 5, so no final DD
            fake_run(d, [("DD0000", 0, 1.0), ("RD0000", 40, 2.0), ("RD0001", 90, 3.0)])
            self.assertTrue(collect.dump_paths(d)[-1].endswith("RD0001/RD0001"))

    def test_coincident_pair_keeps_the_redshift_output(self):
        with tempfile.TemporaryDirectory() as d:
            fake_run(d, [("DD0000", 0, 1.0), ("DD0001", 50, 2.0), ("RD0000", 50, 2.0)])
            self.assertEqual([os.path.basename(p) for p in collect.dump_paths(d)],
                             ["DD0000", "RD0000"])

    def test_streaming_samples_and_no_particles(self):
        p = problems.enzo_params("streaming_decay", "patched")
        self.assertEqual(p["TracerParticleOn"], "0")
        self.assertEqual(p["CycleSkipDataDump"], "1000000")
        self.assertEqual((p["RedshiftDumpName"], p["RedshiftDumpDir"]), ("RD", "RD"))
        ds = types.SimpleNamespace(field_list=[("enzo", "Density")],
                                   index=types.SimpleNamespace(grids=[]))
        tr = collect.particles(ds)
        self.assertEqual((tr["id"].size, tr["pos"].shape), (0, (0, 3)))

    def test_missing_logged_dump_and_no_log(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(collect.dump_paths(d), [])
            with open(os.path.join(d, "OutputLog"), "w") as f:
                f.write("DATASET WRITTEN ./RD0004/RD0004 9 1.0 0 1\n")
            with self.assertRaises(ValueError):
                collect.dump_paths(d)


class Restart(unittest.TestCase):
    def test_empty_first_half_is_a_recorded_failure(self):
        with tempfile.TemporaryDirectory() as out:
            with mock.patch.object(runmod, "OUT", out), \
                    mock.patch.object(runmod, "execute") as ex:
                os.makedirs(runmod.run_dir("tracer_restart", "patched", 8, "-half"))
                rec = stages.run_one("tracer_restart", "patched", 8, "-resumed", None, True,
                                     types.SimpleNamespace(), out)
                self.assertIn("no dump", rec["failed"])
                self.assertFalse(stages.leg_ok([rec], ("tracer_restart", "patched", 8, "-resumed")))
                ex.assert_not_called()

    def test_resumes_from_the_half_redshift_output(self):
        with tempfile.TemporaryDirectory() as out:
            with mock.patch.object(runmod, "OUT", out), \
                    mock.patch.object(runmod, "execute", return_value={"returncode": 0}) as ex:
                half = runmod.run_dir("tracer_restart", "patched", 8, "-half")
                fake_run(half, [("DD0000", 0, 1.0), ("RD0000", 40, 2.0), ("RD0001", 90, 3.0)])
                with open(os.path.join(half, "RD0001", "RD0001"), "w") as f:
                    f.write("CosmologyFinalRedshift = 5\n")
                rec = stages.run_one("tracer_restart", "patched", 8, "-resumed", None, True,
                                     types.SimpleNamespace(), out)
                self.assertTrue(rec["resumed_from"].endswith("RD0001/RD0001"))
                argv = ex.call_args[0][0]
                self.assertTrue(any(a.endswith("RD0001/RD0001") for a in argv))
                with open(os.path.join(rec["dir"], "RD0001", "RD0001")) as f:
                    self.assertIn("= 3", f.read())                  # the full run's end, z = 3

    def test_ic_check_starts_at_cycle_0_and_z_init(self):
        z = float(problems.ic64_config().z_init)
        self.assertTrue(stages.starts_at([{"cycle": 0, "redshift": z}], z))
        self.assertFalse(stages.starts_at([{"cycle": 3, "redshift": z}], z))
        self.assertFalse(stages.starts_at([{"cycle": 0, "redshift": z - 1}], z))
        self.assertFalse(stages.starts_at([], z))


class WriteCheck(unittest.TestCase):
    """The schema freeze inside T1's write check (Dots ebd2125 third review, item 2), on the
    driver tests' fake h5py and fake reload."""

    def setUp(self):
        from experiments.stg04_3d.driver import test_run_and_verify as tv
        self.tv = tv

    def _flip(self, h5py, target, name):
        import json
        with open(target) as f:
            ds = json.load(f)
        ds[name.lstrip("/")]["bad"] = True
        os.chmod(target, 0o644)
        with open(target, "w") as f:
            json.dump(ds, f)
        return 17

    def _run(self, d, extra=None, ex=None):
        tv = self.tv
        p = tv.enzo_like_dump(d, 3, 40, 61.0, extra=extra)
        scratch = os.path.join(d, "scratch")
        os.makedirs(scratch)
        return p, stages.write_check_test(p, scratch, build="sha-x", h5py=tv.FAKE_H5PY,
                                          execute=ex or tv.FakeRestart(), binary="/enzo",
                                          flip=self._flip)

    def test_passes_with_the_mandatory_field_and_leaves_the_source(self):
        with tempfile.TemporaryDirectory() as d:
            p, r = self._run(d, extra={"Grid00000001/Floor_Colour": {
                "shape": [2, 3, 4], "dtype": "f8", "data": [0.0] * 24},
                "Grid00000002/Floor_Colour": {"shape": [2, 2, 2], "dtype": "f8",
                                              "data": [0.0] * 8}})
            self.assertTrue(r["verdict"], r["clean_problems"])
            fz = r["frozen_schema"]["T3"]
            self.assertEqual(fz["required_fields"], ["Floor_Colour"])
            self.assertEqual((fz["min_attributes"], fz["type_itemsize"]), (1, 8))
            self.assertTrue(r["source_unchanged"])
            out = os.path.join(d, "pub")
            os.makedirs(out)
            self.assertEqual(stages.publish_schemas(r, False, out), [])        # source leg failed
            self.assertEqual(len(stages.publish_schemas(r, True, out)), 1)

    def test_mandatory_field_absent_everywhere_fails(self):
        with tempfile.TemporaryDirectory() as d:
            _, r = self._run(d)
            self.assertFalse(r["verdict"])
            self.assertTrue(any("Floor_Colour" in x for x in r["clean_problems"]))
            self.assertEqual(stages.publish_schemas(r, True, d), [])

    def test_reload_timeout_fails(self):
        with tempfile.TemporaryDirectory() as d:
            _, r = self._run(d, extra={"Grid00000001/Floor_Colour": {
                "shape": [2, 3, 4], "dtype": "f8", "data": [0.0] * 24},
                "Grid00000002/Floor_Colour": {"shape": [2, 2, 2], "dtype": "f8",
                                              "data": [0.0] * 8}},
                ex=self.tv.FakeRestart(rc=124))
            self.assertFalse(r["verdict"])

    def test_copy_writable_by_the_run_user_source_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "DD0003")
            os.makedirs(src)
            f = os.path.join(src, "DD0003.cpu0000")
            with open(f, "w") as h:
                h.write("x")
            os.chmod(f, 0o444)
            os.chmod(d, 0o777)
            if os.getuid() != 0:
                stages.writable_copy(src, os.path.join(d, "copy"))
                with open(os.path.join(d, "copy", "DD0003.cpu0000"), "r+b") as h:
                    h.write(b"y")
            else:                                   # as an ordinary user, not root
                pid = os.fork()
                if pid == 0:
                    code = 1
                    try:
                        os.setgid(65534)
                        os.setuid(65534)
                        stages.writable_copy(src, os.path.join(d, "copy"))
                        with open(os.path.join(d, "copy", "DD0003.cpu0000"), "r+b") as h:
                            h.write(b"y")
                        try:
                            open(f, "r+b")
                        except PermissionError:
                            code = 0                # the source stays read-only to that user
                    finally:
                        os._exit(code)
                _, status = os.waitpid(pid, 0)
                self.assertEqual(os.waitstatus_to_exitcode(status), 0)
            with open(f) as h:
                self.assertEqual(h.read(), "x")


class Guards(unittest.TestCase):
    """Dots ebd2125 fourth review, item 2: missing samples never crash a stage."""

    def test_judged_records_failures(self):
        legs = [(("pancake", "patched", 8, ""), True)]
        r = stages.judged(lambda: [][0], legs)                       # dumps[0] of nothing
        self.assertFalse(r["verdict"])
        self.assertIn("could not judge", r["why"])
        called = []
        r = stages.judged(lambda: called.append(1), [(("pancake", "patched", 8, ""), False)])
        self.assertFalse(r["verdict"])
        self.assertEqual(called, [])                                 # not judged on a bad leg

    def test_required_samples_from_the_parameters(self):
        full = stages.required_samples("tracer_restart", "patched", "")
        self.assertEqual((full["redshifts"], full["cycle0"]), ([10.0, 5.0, 3.0], True))
        half = stages.required_samples("tracer_restart", "patched", "-half")
        self.assertEqual(half["redshifts"], [10.0, 5.0])
        res = stages.required_samples("tracer_restart", "patched", "-resumed")
        self.assertEqual((res["redshifts"], res["cycle0"]), ([3.0], False))
        sd = stages.required_samples("streaming_decay", "patched", "")
        self.assertEqual(sd["redshifts"], [175.0, 150.0, 125.0])
        ok = [{"cycle": 0, "redshift": 200.0}, {"cycle": 5, "redshift": 174.5},
              {"cycle": 9, "redshift": 149.2}, {"cycle": 14, "redshift": 124.9},
              {"cycle": 20, "redshift": 100.0}]
        self.assertTrue(stages.covers(ok, sd))
        self.assertFalse(stages.covers(ok[-1:], sd))                  # the final row alone
        self.assertFalse(stages.covers(ok[1:], sd))                   # no cycle 0
        self.assertFalse(stages.covers([ok[0], ok[1], ok[3], ok[4]], sd))   # z = 150 missing


class StageB(unittest.TestCase):
    """Dots ebd2125 fifth review, item 3: stage B's sample contract and guarded judgement."""

    def _args(self):
        return types.SimpleNamespace(pulse=(1.0, 2.0), phi_c=1e-3)

    def _rec(self):
        return {"runs": [{"problem": n, "build": "diag", "ranks": 8, "tag": "",
                          "run": {"returncode": 0}} for n in ("pulse_traced", "pulse_untraced")]}

    def test_contract_requires_baseline_and_post_pulse_output(self):
        req = stages.required_samples("pulse_traced", "diag", "",
                                      {"phi_c": 1e-3, "pulse": (1.0, 2.0)})
        self.assertTrue(req["cycle0"])                     # dtDataDump: a dump at the start
        no_baseline = [{"cycle": 4, "time": 1.0, "redshift": float("nan")},
                       {"cycle": 9, "time": 7.0, "redshift": float("nan")}]
        with mock.patch.object(stages, "dumps_of", return_value=no_baseline):
            r, _ = stages._pulse_leg("pulse_traced", self._rec(), self._args(),
                                     {"phi_c": 1e-3, "pulse": (1.0, 2.0)})
        self.assertFalse(r["verdict"])
        self.assertIn("required sample", r["why"])

    def test_every_failure_is_a_record(self):
        a = {"judged": {}}
        for side in (OSError("unreadable dump"), ValueError("bad log")):
            with mock.patch.object(stages, "dumps_of", side_effect=side), \
                    mock.patch.object(stages, "tests_1_to_8", return_value=[False] * 8), \
                    mock.patch.object(stages.judge, "patch_accepted", return_value=False):
                out = stages._judge_stage_b(self._rec(), a, self._args())
            for n in ("pulse_traced", "pulse_untraced"):
                self.assertFalse(out["judged"][n]["verdict"])
                self.assertIn("could not judge", out["judged"][n]["why"])
        good = [{"cycle": 0, "time": 0.0, "redshift": float("nan")},
                {"cycle": 9, "time": 7.0, "redshift": float("nan")}]
        with mock.patch.object(stages, "dumps_of", return_value=good), \
                mock.patch.object(stages.evaluate, "_scan_floor_events",
                                  side_effect=ValueError("rank 3 stopped early")), \
                mock.patch.object(stages, "tests_1_to_8", return_value=[False] * 8), \
                mock.patch.object(stages.judge, "patch_accepted", return_value=False):
            out = stages._judge_stage_b(self._rec(), a, self._args())
        self.assertIn("rank 3", out["judged"]["pulse_traced"]["why"])


class WrapPeriodic(unittest.TestCase):
    """Source notes §42: one-rank tracers stored outside the domain are kept and wrapped."""

    def test_wrap(self):
        pos = [[2.0010738427522803, 0.5, 0.25], [-0.9813, 0.8, -0.01], [1.0, 0.75, 0.5]]
        w = collect.wrap_periodic(pos, (0, 0, 0), (1, 0.75, 0.5), (True, True, True))
        np.testing.assert_allclose(w, [[0.0010738427522803, 0.5, 0.25], [0.0187, 0.05, 0.49],
                                       [0.0, 0.0, 0.0]], atol=1e-12)
        self.assertTrue(np.all((w >= 0) & (w < [1, 0.75, 0.5])))
        same = collect.wrap_periodic(pos, (0, 0, 0), (1, 0.75, 0.5), (False, False, False))
        np.testing.assert_array_equal(same, np.asarray(pos))
        self.assertTrue(np.isnan(collect.wrap_periodic([[np.nan, 0, 0]], (0, 0, 0), (1, 1, 1),
                                                       (True,) * 3)[0, 0]))


class _Q:
    def __init__(self, a):
        self.d = np.asarray(a, float)

    def in_units(self, u):
        return self


class _G:
    def __init__(self, gid, rec, n=None):
        self.id, self.rec = gid, rec
        self.NumberOfParticles = len(rec["particle_index"]) if n is None else n

    def __getitem__(self, key):
        return _Q(self.rec[key[1]])


class _DS:
    def __init__(self, grids):
        self.field_list = [("all", "particle_type")]
        self.index = types.SimpleNamespace(grids=grids)
        self.domain_left_edge = _Q([0, 0, 0])
        self.domain_right_edge = _Q([1, 1, 1])
        self.periodicity = (True, True, True)


def _rec(ids, types_=None, flags=None, x=None):
    n = len(ids)
    return {"particle_type": [3] * n if types_ is None else types_, "particle_index": ids,
            "creation_time": [-99999.0] * n if flags is None else flags,
            "particle_position_x": [0.5] * n if x is None else x,
            "particle_position_y": [0.5] * n, "particle_position_z": [0.5] * n}


class TracerRecords(unittest.TestCase):
    """Dots' 05:41 UTC review, item 5: the grid-wise reader validates before converting."""

    def test_good_and_out_of_domain(self):
        ds = _DS([_G(1, _rec([3, 1], flags=[1.0, -99999.0], x=[1.25, 0.5])), _G(2, _rec([2]))])
        tr = collect.particles(ds)
        self.assertEqual(tr["id"].tolist(), [1, 2, 3])
        self.assertEqual(tr["flag"].tolist(), [False, False, True])
        self.assertEqual(tr["out_of_domain"], 1)
        self.assertAlmostEqual(tr["pos"][2, 0], 0.25)
        self.assertAlmostEqual(tr["pos_raw"][2, 0], 1.25)

    def test_refused(self):
        bad = {"duplicate within a grid": [_G(1, _rec([4, 4]))],
               "duplicate across grids": [_G(1, _rec([4])), _G(2, _rec([4]))],
               "count": [_G(1, _rec([1, 2]), n=3)],
               "fractional id": [_G(1, _rec([1.5]))],
               "flag code": [_G(1, _rec([1], flags=[0.25]))],
               "position": [_G(1, _rec([1], x=[float("nan")]))]}
        for name, grids in bad.items():
            with self.assertRaises(ValueError, msg=name):
                collect.particles(_DS(grids))
        # particles recorded but no particle fields
        ds = _DS([_G(1, _rec([1]))])
        ds.field_list = []
        with self.assertRaises(ValueError):
            collect.particles(ds)
        # outside the domain on a closed axis
        ds = _DS([_G(1, _rec([1], x=[1.25]))])
        ds.periodicity = (False, True, True)
        with self.assertRaises(ValueError):
            collect.particles(ds)
        # a non-tracer's creation time is not a flag code
        tr = collect.particles(_DS([_G(1, _rec([1, 2], types_=[1, 3], flags=[0.25, 1.0]))]))
        self.assertEqual(tr["id"].tolist(), [2])


if __name__ == "__main__":
    unittest.main()
