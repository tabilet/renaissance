"""HS-23 sub-verdicts 2 and 3, the chunk_64 legs (source notes §34), through the real segment-1
adapter (driver/enzo_chunk.Segment1Enzo) and runner, with a stand-in for Enzo that integrates a
fixed number of cycles, stops on its StopCPUTime with a CPU-time dump, restarts from it, and
writes its redshift dump at the final redshift, deterministically, so an unbroken and a split
run agree. Synthetic: no Enzo runs here."""
import json
import os
import tempfile
import unittest

from experiments.stg04_3d.driver import enzo_chunk as ec, enzo_output as eo, enzo_verify as ev
from experiments.stg04_3d.driver import test_run_and_verify as tv
from experiments.stg04_3d.t1 import problems, real_dump as RD
from experiments.stg04_3d.t1.test_real_dump import FakeBackend

GAS = {"T": 200.0, "x_e": 1e-4, "x_h2": 4e-10}
PH = eo.Phases(startup_s=1.0, compute_s=1.0, post_sample_s=0.1, write_s=0.1, verify_s=0.1)
N, FULL_S, Z0 = 20, 100.0, 200.0


def z_at(cycle):
    return Z0 - (Z0 - problems.Z_CHUNK_END) * cycle / N


class ChunkEnzo:
    """Each call: from cycle 0 (a fresh start) or the restart dump's cycle, run to cycle N in
    FULL_S simulated seconds overall; a StopCPUTime shorter than what is left stops early at the
    cycle it reaches, with a CPU-time dump there; reaching N writes the redshift dump."""

    def __init__(self, t, stop_at_start=False):
        self.t, self.calls, self.stop_at_start = t, [], stop_at_start

    def __call__(self, argv, cwd, timeout=None, on_start=None):
        self.calls.append(argv)
        if "-r" in argv:
            prm = ec.read_params(argv[argv.index("-r") + 1])
            c0, number = int(prm["InitialCycleNumber"]), 2
        else:
            prm = ec.read_params(argv[-1])
            c0, number = 0, 1
        stop = float(prm["StopCPUTime"])
        left = (N - c0) * FULL_S / N
        if stop < left:
            c = c0 + int(stop / (FULL_S / N))
            if self.stop_at_start:
                c = c0
            self.t[0] += stop
            tv.enzo_like_dump(cwd, number, c, z_at(c), time_=float(c))
        else:
            self.t[0] += left
            tv.enzo_like_dump(cwd, 0, N, problems.Z_CHUNK_END, time_=float(N), name="RedshiftOutput", dirname="RD")
        return 0


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.scratch = os.path.join(self.tmp.name, "chunk")
        os.makedirs(self.scratch)
        self.t = [0.0]
        self.text = problems.chunk64_text(GAS)

    def tearDown(self):
        self.tmp.cleanup()

    def new_adapter(self, enzo=None):
        def make(tag, stop_s_for):
            fake = enzo or ChunkEnzo(self.t)
            secs = []

            def execute(argv, cwd, timeout=None, on_start=None):
                t0 = self.t[0]
                rc = fake(argv, cwd, timeout, on_start)
                secs.append(self.t[0] - t0)
                return rc
            a = ec.Segment1Enzo(os.path.join(self.scratch, tag), "/opt/enzo", 8, self.text, PH,
                                final_z=problems.Z_CHUNK_END, execute=execute, clock=lambda: self.t[0],
                                alive=lambda p, b: False, group_alive=lambda p: False, marked=lambda d: [],
                                stop_s_for=stop_s_for)
            return a, secs
        return make

    def verifier(self):
        return ev.make_verifier(tv.FAKE_H5PY, lambda p: os.path.dirname(os.path.dirname(p)), "/enzo", 8,
                                os.path.join(self.tmp.name, "ev"), tv.FakeRestart(), mode="fletcher32",
                                free_bytes=lambda p: 10 ** 12)

    def state(self, n):
        prm = ec.read_params(n)
        return {"cycle": int(prm["InitialCycleNumber"]), "z": float(prm["CosmologyCurrentRedshift"])}

    def corrupt(self, n):
        g = ev.parse_hierarchy(n)[0]
        FakeBackend().flip(g["baryon_file"], f"Grid{g['id']:08d}/Density")

    def checks(self, **kw):
        v = self.verifier()
        budget = kw.pop("budget", RD.Budget({self.tmp.name: 10 ** 8}, {self.tmp.name: 10 ** 3}, 1e9,
                                            clock=lambda: self.t[0], free=lambda p: 10 ** 12))
        return RD.chunk_checks(kw.pop("new_adapter", self.new_adapter()), lambda n: bool(v(n).ok),
                               lambda a, b: ev.compare_dumps(tv.FAKE_H5PY, a, b), self.state,
                               problems.Z_CHUNK_END, self.scratch, budget, clock=lambda: self.t[0],
                               corrupt=kw.pop("corrupt", self.corrupt), leg_bytes=10 ** 5)


class Chunks(Fixture):
    def test_unbroken_and_split_agree_and_the_fault_leg_moves_nothing(self):
        out = self.checks()
        ca, cap = out["chunk_adapter"], out["cap"]
        self.assertTrue(ca["verdict"], ca["problems"])
        self.assertEqual(ca["split"]["cycles"], {"start": 0, "split": 10, "final": N})
        self.assertEqual(ca["differences"], [])
        self.assertEqual(ca["split"]["budgets"][0]["stop_s"], 50.0)          # half the unbroken
        self.assertEqual(ca["restart_overhead_s_estimate"], 0.0)            # the stand-in has none
        self.assertTrue(cap["verdict"], cap)
        self.assertTrue(cap["rejected_without_advance"] and cap["terminal_kept_as_evidence"])
        self.assertEqual(cap["reopen"]["resume"], out["legs"]["fault"]["lineage"][0])
        self.assertIsNone(cap["reopen"]["final"])
        self.assertTrue(cap["charged_once"])

    def test_a_stop_that_is_not_interior_fails(self):
        out = self.checks(new_adapter=self.new_adapter(ChunkEnzo(self.t, stop_at_start=True)))
        self.assertFalse(out["chunk_adapter"]["verdict"])
        self.assertTrue([p for p in out["chunk_adapter"]["problems"] if "not interior" in p])
        self.assertFalse(out["cap"]["verdict"])

    def test_a_split_run_that_differs_fails(self):
        class Drift(ChunkEnzo):
            def __call__(self, argv, cwd, timeout=None, on_start=None):
                rc = super().__call__(argv, cwd, timeout, on_start)
                if "-r" in argv:                         # the resumed chunk ends one tracer off
                    for root, _, files in os.walk(cwd):
                        for f in files:
                            if f.endswith(".cpu0000") and f.startswith("RedshiftOutput"):
                                q = os.path.join(root, f)
                                with open(q) as h:
                                    ds = json.load(h)
                                k = next(k for k in ds if k.endswith("particle_position_x"))
                                ds[k]["data"][0] += 1e-12
                                with open(q, "w") as h:
                                    json.dump(ds, h)
                return rc
        out = self.checks(new_adapter=self.new_adapter(Drift(self.t)))
        self.assertFalse(out["chunk_adapter"]["verdict"])
        self.assertTrue(out["chunk_adapter"]["differences"])

    def test_without_the_planted_fault_the_cap_check_fails(self):
        out = self.checks(corrupt=lambda n: None)                  # nothing damaged: the leg finishes
        self.assertFalse(out["cap"]["verdict"])
        self.assertFalse(out["cap"]["rejected_without_advance"])

    def test_a_breach_stops_the_step_and_keeps_its_evidence(self):
        budget = RD.Budget({self.tmp.name: 10 ** 5}, {self.tmp.name: 0}, 1e9, clock=lambda: self.t[0],
                           free=lambda p: 10 ** 12)
        real = RD.allocated_bytes
        RD.allocated_bytes = lambda d: 10 ** 6                  # observed over the allocation
        try:
            out = self.checks(budget=budget)
        finally:
            RD.allocated_bytes = real
        self.assertFalse(out["chunk_adapter"]["verdict"])
        self.assertTrue(out["chunk_adapter"]["problems"][0].startswith("breach:"))
        self.assertEqual(list(out["legs"]), ["unbroken"])          # nothing more scheduled
        self.assertTrue(os.path.exists(out["legs"]["unbroken"]["root"]))

    def test_a_leg_the_budget_cannot_fund_is_refused(self):
        budget = RD.Budget({self.tmp.name: 10 ** 4}, {self.tmp.name: 0}, 1e9, clock=lambda: self.t[0],
                           free=lambda p: 10 ** 12)
        out = self.checks(budget=budget)
        self.assertTrue(out["chunk_adapter"]["problems"][0].startswith("refused:"))
        self.assertEqual(out["legs"], {})

    def test_hard_links_are_counted_once(self):
        d = os.path.join(self.tmp.name, "links")
        os.makedirs(d)
        with open(os.path.join(d, "a"), "wb") as f:
            f.write(os.urandom(1 << 16))
        os.link(os.path.join(d, "a"), os.path.join(d, "b"))
        self.assertEqual(RD.allocated_bytes(d), os.lstat(os.path.join(d, "a")).st_blocks * 512)


class Problem(unittest.TestCase):
    def test_chunk_64_is_pinned_and_keeps_the_stop_placeholder(self):
        t = problems.chunk64_text(GAS)
        self.assertEqual(t.count(eo.STOP_PLACEHOLDER), 1)
        prm = {l.split("=", 1)[0].strip(): l.split("=", 1)[1].strip() for l in t.splitlines()
               if "=" in l and not l.startswith("#")}
        self.assertEqual(float(prm["CosmologyFinalRedshift"]), problems.Z_CHUNK_END)
        self.assertEqual([k for k in prm if k.startswith("CosmologyOutputRedshift[")], ["CosmologyOutputRedshift[0]"])
        self.assertNotIn("StopCycle", prm)
        with self.assertRaises(ValueError):
            problems.chunk64_text(None)


if __name__ == "__main__":
    unittest.main()


class StepWiring(unittest.TestCase):
    def test_the_step_runs_the_chunk_legs_only_with_their_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = os.path.join(tmp, "run")
            os.makedirs(d)
            from experiments.stg04_3d.t1.test_real_dump import three_d
            src = three_d(d)
            frozen = {"build": "b", "role": "T3", "field_itemsize": 8, "particle_float_itemsize": 8,
                      "index_itemsize": 8, "type_itemsize": 8, "extra": [], "required_fields": [],
                      "min_attributes": 0, "memory_dtypes": [], "source": {}}
            import time as _t
            r = RD.step([src], frozen, "b", "/enzo", os.path.join(tmp, "hs23"), _t.time() + 3600, 10 ** 8, 10,
                        tv.FakeRestart(), h5py=tv.FAKE_H5PY, backend=FakeBackend())
            self.assertFalse(r["verdict"])
            self.assertTrue(r["verifier"]["verdict"], r["verifier"]["problems"])
            self.assertIn("chunk_64 inputs", r["chunk_adapter"]["why"])
            self.assertIn("chunk_64 inputs", r["cap"]["why"])


class WholeStep(unittest.TestCase):
    def test_all_four_sub_verdicts_through_the_step(self):
        from experiments.stg04_3d.t1.test_real_dump import three_d
        with tempfile.TemporaryDirectory() as tmp:
            d = os.path.join(tmp, "run")
            os.makedirs(d)
            src = three_d(d)
            ics = os.path.join(tmp, "ics")
            os.makedirs(ics)
            t = [0.0]
            chunk, reload_ = ChunkEnzo(t), tv.FakeRestart()

            def execute(argv, cwd, timeout=None, on_start=None):
                if "-r" in argv:
                    prm = ec.read_params(argv[argv.index("-r") + 1])
                    if prm.get("StopCycle") == prm.get("InitialCycleNumber"):
                        return reload_(argv, cwd, timeout, on_start)        # the verifier's reload
                return chunk(argv, cwd, timeout, on_start)
            frozen = {"build": "b", "role": "T3", "field_itemsize": 8, "particle_float_itemsize": 8,
                      "index_itemsize": 8, "type_itemsize": 8, "extra": [], "required_fields": [],
                      "min_attributes": 0, "memory_dtypes": [], "source": {}}
            import time as _t
            r = RD.step([src], frozen, "b", "/enzo", os.path.join(tmp, "hs23"), 3600.0, 10 ** 8, 10,
                        execute, h5py=tv.FAKE_H5PY, backend=FakeBackend(), chunk_text=problems.chunk64_text(GAS),
                        ic_dir=ics, phases=PH, leg_bytes=10 ** 5, clock=lambda: t[0])
            for k in RD.SUB_VERDICTS:
                self.assertTrue(r[k]["verdict"], (k, r[k].get("problems") or r[k].get("why")))
            self.assertTrue(r["verdict"])
