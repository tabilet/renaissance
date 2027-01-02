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
            tv.enzo_like_dump(cwd, number, c, z_at(c), time_=float(c), name="DD")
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
        self.enzo = ChunkEnzo(self.t)
        self.reload = tv.FakeRestart()

    def tearDown(self):
        self.tmp.cleanup()

    def new_adapter(self, enzo=None):
        def make(tag, stop_s_for):
            fake = enzo or self.enzo
            secs = []

            def execute(argv, cwd, timeout=None, on_start=None):
                t0 = self.t[0]
                rc = fake(argv, cwd, timeout, on_start)
                secs.append(self.t[0] - t0)
                return rc
            a = ec.Segment1Enzo(os.path.join(self.scratch, tag), "/opt/enzo", 8, self.text, PH,
                                final_z=problems.Z_CHUNK_END, execute=execute, clock=lambda: self.t[0],
                                alive=lambda p, b: False, group_alive=lambda p: False, marked=lambda d: [],
                                file_time=lambda d, default: max(default, self.t[0]), stop_s_for=stop_s_for)
            return a, secs
        return make

    def make_verify(self, sample):
        return ev.make_verifier(tv.FAKE_H5PY, lambda p: os.path.dirname(os.path.dirname(p)), "/enzo", 8,
                                os.path.join(self.scratch, "ev"), self.reload, mode="fletcher32",
                                free_bytes=lambda p: 10 ** 12, sample=sample, clock=lambda: self.t[0])

    def state(self, n):
        prm = ec.read_params(n)
        return {"cycle": int(prm["InitialCycleNumber"]), "time": float(prm["InitialTime"]),
                "z": float(prm["CosmologyCurrentRedshift"])}

    def corrupt(self, n):
        g = ev.parse_hierarchy(n)[0]
        ds = f"Grid{g['id']:08d}/Density"
        FakeBackend().flip(g["baryon_file"], ds)
        return (os.path.basename(g["baryon_file"]), ds)

    def checks(self, **kw):
        budget = kw.pop("budget", RD.Budget({self.tmp.name: 10 ** 8}, {self.tmp.name: 10 ** 3}, 1e9,
                                            clock=lambda: self.t[0], free=lambda p: 10 ** 12))
        return RD.chunk_checks(kw.pop("new_adapter", self.new_adapter()), self.make_verify,
                               lambda a, b: ev.compare_dumps(tv.FAKE_H5PY, a, b, schema_kw={}, scratch=os.path.join(self.scratch, "cmp")), self.state,
                               problems.Z_CHUNK_END, self.scratch, budget, clock=lambda: self.t[0],
                               corrupt=kw.pop("corrupt", self.corrupt), leg_bytes=10 ** 5, **kw)


class Chunks(Fixture):
    def test_unbroken_and_split_agree_and_the_fault_leg_moves_nothing(self):
        out = self.checks()
        ca, cap = out["chunk_adapter"], out["cap"]
        self.assertTrue(ca["verdict"], ca["problems"])
        self.assertEqual([s["cycle"] for s in ca["split"]["states"].values()], [10, N])
        self.assertEqual(ca["differences"], [])
        self.assertEqual(ca["split"]["budgets"][0]["stop_s"], 50.0)          # half the unbroken
        self.assertEqual(ca["restart_overhead_s_estimate"], 0.0)            # the stand-in has none
        self.assertTrue(cap["verdict"], {k: v for k, v in cap.items() if k not in ("fault", "interrupted")})
        self.assertTrue(cap["rejected_without_advance"] and cap["rejection_tied_to_the_damage"])
        self.assertEqual(cap["fault"]["states"]["terminal"]["cycle"], N)
        self.assertGreater(cap["fault"]["states"]["terminal"]["time"], cap["fault"]["states"]["split"]["time"])
        for leg in ("unbroken", "split", "fault"):                      # one key per launch, each once
            x = out["legs"][leg]
            self.assertEqual(len(x["ledger_keys"]), len(x["launches"]))
        self.assertTrue(cap["charged_once_each"] and cap["pinned_stops_within_intervals"])

    def test_the_interrupted_driver_reopens_charges_once_and_does_not_relaunch(self):
        out = self.checks()
        d = out["legs"]["interrupted"]
        self.assertTrue(d["stopped"].startswith("Died"))
        reo, again = d["reopen"], d["reopen_again"]
        oid, key = reo["open_attempt"], reo["open_try"]
        self.assertTrue(oid and oid.endswith("attempt-002"))          # the second launch, never settled
        self.assertEqual(key, "s1/try-1")                              # its record names its try
        self.assertEqual(reo["journal_open_try"], key)                 # which the journal holds open
        self.assertEqual(reo["keys_before"], d["first_process_keys"])
        self.assertEqual(reo["keys_before"], ["s1/try-0", "s1/try-1"])
        self.assertIsNone(reo["intervals_before"][key]["end"])         # open in the ledger, its start fixed
        self.assertEqual(reo["keys_after"], reo["keys_before"])        # no new try
        iv = reo["intervals_after"][key]
        self.assertEqual(iv["start"], reo["intervals_before"][key]["start"])
        self.assertTrue(reo["t_reopen"] <= iv["end"] <= reo["t_done"])  # settled once, on the reopen
        self.assertEqual([(i["attempt"], i["try"]) for i in reo["interrupted"]], [(oid, key)])
        self.assertIsNotNone(reo["final_from_journal"])
        self.assertEqual(reo["final"], reo["final_from_journal"])
        self.assertEqual((reo["new_invocations"], reo["enzo_s"], reo["inflight_left"]), (0, [], None))
        # a second reopen over the completed ledger changes nothing
        self.assertEqual((again["open_attempt"], again["journal_open_try"], again["interrupted"],
                          again["new_invocations"]), (None, None, reo["interrupted"], 0))
        self.assertEqual(again["intervals_after"], reo["intervals_after"])
        self.assertTrue(out["cap"]["interrupted_charged_once_and_not_relaunched"])

    def _faulty(self, settle):
        """A ledger whose settle of the interrupted leg's open try (s1/try-1) is replaced."""
        from experiments.stg04_3d.driver import ledger as lg

        class Faulty(lg.Ledger):
            def settle(self, key, owner, end=None):
                if key == "s1/try-1" and os.path.basename(os.path.dirname(self.path)).startswith("interrupted"):
                    return settle(self, super(), key, owner, end)
                return super().settle(key, owner, end)
        return lambda root, budget_s: Faulty(os.path.join(root, "ledger.json"), budget_s,
                                             run={"nonce": "c" * 32, "role": "T1"}, wall=lambda: self.t[0],
                                             boottime=lambda: self.t[0], boot_id=lambda: "t1-clock")

    def test_a_reconciliation_charged_under_another_key_fails_though_the_count_matches(self):
        # another key is settled in the open try's place: the try the record names stays open
        def rekeyed(led, base, key, owner, end):
            base.begin(key + "-wrong", owner, 1.0)
            return base.settle(key + "-wrong", owner, end)
        out = self.checks(ledger_of=self._faulty(rekeyed))
        self.assertFalse(out["cap"]["interrupted_charged_once_and_not_relaunched"])
        self.assertFalse(out["cap"]["verdict"])

    def test_a_reconciliation_charging_the_wrong_time_fails(self):
        # settled at its own start (no time), not at the reopen that proved it gone
        def short(led, base, key, owner, end):
            return base.settle(key, owner, led.st["intervals"][key]["start"])
        out = self.checks(ledger_of=self._faulty(short))
        self.assertFalse(out["cap"]["interrupted_charged_once_and_not_relaunched"])

    def test_without_a_durable_ledger_the_cap_check_fails(self):
        from experiments.stg04_3d.driver import ledger as lg
        out = self.checks(ledger_of=lambda root, budget_s: lg.Ledger(
            os.path.join(root, f"ledger-{len(os.listdir(root))}.json"), budget_s,
            run={"nonce": "c" * 32, "role": "T1"}, wall=lambda: self.t[0], boottime=lambda: self.t[0],
            boot_id=lambda: "t1-clock"))
        self.assertFalse(out["cap"]["interrupted_charged_once_and_not_relaunched"])
        self.assertFalse(out["cap"]["verdict"])

    def test_a_stop_that_is_not_interior_fails(self):
        out = self.checks(new_adapter=self.new_adapter(ChunkEnzo(self.t, stop_at_start=True)))
        self.assertFalse(out["chunk_adapter"]["verdict"])
        self.assertTrue([p for p in out["chunk_adapter"]["problems"] if "strictly advance" in p])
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
        self.assertTrue(out["chunk_adapter"]["verdict"])             # a failure of the cap check alone

    def test_a_faulty_terminal_at_the_same_cycle_fails(self):
        class Same(ChunkEnzo):
            def __call__(self, argv, cwd, timeout=None, on_start=None):
                if "-r" in argv and "/fault/" in cwd + "/":
                    prm = ec.read_params(argv[argv.index("-r") + 1])
                    c = int(prm["InitialCycleNumber"])          # the terminal dump repeats the stop
                    self.t[0] += 1.0
                    tv.enzo_like_dump(cwd, 0, c, problems.Z_CHUNK_END, time_=float(c),
                                      name="RedshiftOutput", dirname="RD")
                    return 0
                return super().__call__(argv, cwd, timeout, on_start)
        out = self.checks(new_adapter=self.new_adapter(Same(self.t)))
        cap = out["cap"]
        self.assertTrue(out["chunk_adapter"]["verdict"], out["chunk_adapter"]["problems"])
        self.assertTrue(cap["rejection_tied_to_the_damage"])
        self.assertFalse(cap["interior_stop"])
        self.assertIn("strictly advance", cap["why"])
        self.assertFalse(cap["verdict"])

    def test_an_unrelated_verifier_failure_is_not_the_planted_rejection(self):
        def elsewhere(n):
            f, ds = self.corrupt(n)
            return (f, ds.replace("Density", "Temperature"))      # the rejection names another dataset
        out = self.checks(corrupt=elsewhere)
        self.assertTrue(out["cap"]["rejected_without_advance"])
        self.assertFalse(out["cap"]["rejection_tied_to_the_damage"])
        self.assertFalse(out["cap"]["verdict"])

    def test_a_breach_after_the_first_checkpoint_stops_before_the_second_invocation(self):
        real = RD.allocated_bytes
        enzo = self.enzo
        RD.allocated_bytes = lambda d: 10 ** 9 if len(enzo.calls) >= 2 else real(d)
        try:
            out = self.checks()
        finally:
            RD.allocated_bytes = real
        self.assertFalse(out["chunk_adapter"]["verdict"])
        self.assertTrue(out["chunk_adapter"]["problems"][0].startswith("breach:"), out["chunk_adapter"]["problems"])
        self.assertEqual(list(out["legs"]), ["unbroken", "split"])     # nothing more scheduled
        self.assertEqual(len(enzo.calls), 2)                           # the split's second never ran
        self.assertEqual(len(out["legs"]["split"]["launches"]), 1)
        self.assertTrue(os.path.exists(out["legs"]["split"]["root"]))  # the evidence stays

    def test_a_breach_only_inside_a_reload_stops_before_the_next_invocation(self):
        reloads = []
        real = self.reload

        def big_reload(argv, cwd, timeout=None, on_start=None):
            rc = real(argv, cwd, timeout, on_start)
            reloads.append(cwd)
            if len(reloads) == 2:                       # the split leg's first checkpoint
                with open(os.path.join(cwd, "scratch.tmp"), "wb") as f:
                    f.write(b"\0" * (8 << 20))           # gone when a passing reload is cleaned up
            return rc
        self.reload = big_reload
        budget = RD.Budget({self.tmp.name: 4 << 20}, {self.tmp.name: 0}, 1e9, clock=lambda: self.t[0],
                           free=lambda p: 10 ** 12)
        out = self.checks(budget=budget)
        probs = out["chunk_adapter"]["problems"]
        self.assertTrue(probs and probs[0].startswith("breach:") and "inside the reload" in probs[0], probs)
        self.assertEqual(len(self.enzo.calls), 2)                      # the split's second never ran
        self.assertEqual(list(out["legs"]), ["unbroken", "split"])
        self.assertEqual(len(out["legs"]["split"]["launches"]), 1)
        self.assertTrue(os.path.exists(out["legs"]["split"]["root"]))

    def test_a_refusal_before_the_planted_damage_is_not_retried(self):
        real = RD.Budget.need
        seen = []

        def need(self_, what, path, nbytes, seconds):
            if what.startswith("planted damage"):
                seen.append(what)
                raise RD.Refused(f"{what}: refused for the test")
            return real(self_, what, path, nbytes, seconds)
        RD.Budget.need = need
        try:
            out = self.checks()
        finally:
            RD.Budget.need = real
        self.assertEqual(len(seen), 1)
        self.assertTrue(out["chunk_adapter"]["problems"][0].startswith("refused:"))
        self.assertEqual(list(out["legs"]), ["unbroken", "split", "fault"])
        self.assertFalse(out["cap"]["verdict"])

    def test_a_pinned_stop_that_cannot_fit_is_refused_before_launch(self):
        old = RD.CHUNK_LEG_S
        RD.CHUNK_LEG_S = 1.0
        try:
            budget = RD.Budget({self.tmp.name: 10 ** 8}, {self.tmp.name: 10 ** 3}, 140.0,
                               clock=lambda: self.t[0], free=lambda p: 10 ** 12)
            out = self.checks(budget=budget)
        finally:
            RD.CHUNK_LEG_S = old
        self.assertTrue([p for p in out["chunk_adapter"]["problems"] if "cannot fit" in p],
                        out["chunk_adapter"]["problems"])
        self.assertEqual(len(self.enzo.calls), 1)                       # only the unbroken leg's
        self.assertFalse(out["cap"]["verdict"])

    def test_a_leg_the_budget_cannot_fund_is_refused(self):
        budget = RD.Budget({self.tmp.name: 10 ** 4}, {self.tmp.name: 0}, 1e9, clock=lambda: self.t[0],
                           free=lambda p: 10 ** 12)
        out = self.checks(budget=budget)
        self.assertTrue(out["chunk_adapter"]["problems"][0].startswith("refused:"))
        self.assertEqual(out["legs"], {})

    def test_every_launch_has_its_timings(self):
        out = self.checks()
        self.assertEqual(len(out["timings"]), sum(len(x["launches"]) for x in out["legs"].values()))
        for t in out["timings"]:
            self.assertTrue(t["first_cycle_s"].startswith("unavailable"))
        ok = [v for v in out["verifications"] if v.get("ok")]
        self.assertTrue(ok and all(v["reload_sample"] for v in ok))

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



class StepWiring(unittest.TestCase):
    def test_the_step_runs_the_chunk_legs_only_with_their_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = os.path.join(tmp, "run")
            os.makedirs(d)
            from experiments.stg04_3d.t1.test_real_dump import three_d
            src = three_d(d)
            frozen = ev.freeze_schema(tv.FAKE_H5PY, src, "b", "T3")
            import time as _t
            r = RD.step([src], frozen, "b", "/enzo", os.path.join(tmp, "hs23"), _t.time() + 3600, 10 ** 8, 10,
                        tv.FakeRestart(), h5py=tv.FAKE_H5PY, backend=FakeBackend())
            self.assertFalse(r["verdict"])
            self.assertTrue(r["verifier"]["verdict"], r["verifier"]["problems"])
            self.assertIn("chunk_64 inputs", r["chunk_adapter"]["why"])
            self.assertIn("chunk_64 inputs", r["cap"]["why"])
            self.assertIn("no chunk_64 records: the chunk legs' timings and samples are missing",
                          r["space_time"]["problems"])

    def test_without_a_backend_the_step_constructs_the_h5py_one(self):
        made = []
        real = RD.H5Backend

        def spy(h5py, ev_):
            made.append((h5py, ev_))
            return FakeBackend()
        RD.H5Backend = spy
        try:
            with tempfile.TemporaryDirectory() as tmp:
                d = os.path.join(tmp, "run")
                os.makedirs(d)
                from experiments.stg04_3d.t1.test_real_dump import three_d
                src = three_d(d)
                frozen = ev.freeze_schema(tv.FAKE_H5PY, src, "b", "T3")
                import time as _t
                r = RD.step([src], frozen, "b", "/enzo", os.path.join(tmp, "hs23"), _t.time() + 3600, 10 ** 8, 10,
                            tv.FakeRestart(), h5py=tv.FAKE_H5PY)
        finally:
            RD.H5Backend = real
        self.assertEqual(len(made), 1)
        self.assertIs(made[0][0], tv.FAKE_H5PY)
        self.assertIs(made[0][1], ev)
        self.assertTrue(r["verifier"]["verdict"], r["verifier"]["problems"])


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
            frozen = ev.freeze_schema(tv.FAKE_H5PY, src, "b", "T3")
            import time as _t
            r = RD.step([src], frozen, "b", "/enzo", os.path.join(tmp, "hs23"), 3600.0, 10 ** 8, 10,
                        execute, h5py=tv.FAKE_H5PY, backend=FakeBackend(), chunk_text=problems.chunk64_text(GAS),
                        ic_dir=ics, phases=PH, leg_bytes=10 ** 5, clock=lambda: t[0])
            for k in RD.SUB_VERDICTS:
                self.assertTrue(r[k]["verdict"], (k, r[k].get("problems") or r[k].get("why")))
            self.assertTrue(r["verdict"])

    def test_space_time_fails_on_a_missing_chunk_timing_or_sample(self):
        budget = RD.Budget({"/": 10}, {"/": 0}, 1e9, clock=lambda: 0.0, free=lambda p: 10 ** 12)
        budget.records.append({"what": "end", "path": "/", "free": 1, "rest_of_t1_kept": True})
        ver = {"observed_allocated_bytes": 1, "clean": [{"seconds": {"clean": 1.0}, "clean": {"reload_s": 1.0}}]}
        good = {"verifications": [{"leg": "split", "dump": "/a/b", "seconds": 1.0, "ok": True, "reload_s": 0.5,
                                   "reload_sample": {"within_allocation": True, "rest_of_t1_kept": True}}],
                "timings": [{"leg": "split", "launch": 0, "enzo_s": 2.0, "launch_to_verified_s": 3.0,
                             "verification_tail_s": 1.0, "first_cycle_s": "unavailable: no timestamp"}],
                "samples": []}
        self.assertTrue(RD.space_time(budget, ver, chunks=good)["verdict"])
        for bad in ({**good, "timings": [{**good["timings"][0], "verification_tail_s": None}]},
                    {**good, "timings": [{**good["timings"][0], "first_cycle_s": 0.0}]},
                    {**good, "timings": []},
                    {**good, "verifications": [{**good["verifications"][0], "reload_sample": None}]},
                    {**good, "samples": [{"where": "x", "within_allocation": False, "rest_of_t1_kept": True}]}):
            self.assertFalse(RD.space_time(budget, ver, chunks=bad)["verdict"], bad)
        self.assertFalse(RD.space_time(budget, ver)["verdict"])


if __name__ == "__main__":
    unittest.main()
