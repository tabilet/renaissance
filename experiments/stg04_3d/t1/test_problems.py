"""T1's problem files and runner plan: complete, from the pinned source's names, each build
carrying only its own keys, stage B refused without phi_c and the pulse window, and the runner
acting only with --execute."""
import io
import os
import tempfile
import math
import unittest
from contextlib import redirect_stdout

from experiments.stg04_3d.params import generator as g
from experiments.stg04_3d.t1 import problems as P
from experiments.stg04_3d.t1 import run as R
from experiments.stg04_3d.t1 import stages as S

GAS = {"T": 410.0, "x_e": 2.3e-4, "x_h2": 4e-7}


def _all():
    for name, (_, builds, _, st) in P.REGISTRY.items():
        for b in builds:
            kw = {"phi_c": 2e-3, "pulse": (1.0, 1.2)} if st == "B" else {}
            if name == "ic_64":
                kw["gas_state"] = GAS
            yield name, b, P.enzo_params(name, b, **kw)


class Problems(unittest.TestCase):
    def test_every_problem_complete_and_typed_from_source(self):
        types = {"floor_acts": "27", "no_floor_control": "27", "unchanged_hydro": "27",
                 "diag_equivalence": "27", "pulse_traced": "27", "pulse_untraced": "27",
                 "diag_equivalence_kh": "8", "two_rank_clamp": "8",
                 "mixing_leakage": "8", "refine_derefine": "8", "mpi_1_and_8": "8", "restart": "8",
                 "periodic_flow": "8", "pancake": "20", "tracer_restart": "20",
                 "streaming_decay": "22", "ic_64": "30", "tracer_leaf_static": "8",
                 "tracer_leaf_moving": "8", "dump_model_stop": "22",
                 "dump_model_coincident": "22", "cpu_dump_split": "22",
                 "tracer_ghost_source": "8", "tracer_removed_child_seam": "8", "tracer_right_face": "8"}
        seen = set()
        for name, b, p in _all():
            self.assertEqual(p["ProblemType"], types[name], name)
            P.render(p)                       # refuses any placeholder
            self.assertEqual(p["FileDirectedOutput"], "0")
            seen.add(name)
        self.assertEqual(seen, set(types))
        self.assertEqual(set(P.REGISTRY) - P.EXTRA_PROBLEMS, set(g.T1_PROBLEMS))

    def test_tracer_leaf_cases(self):
        s = P.enzo_params("tracer_leaf_static", "diag")
        m = P.enzo_params("tracer_leaf_moving", "diag")
        self.assertEqual((s["KHBulkVelocity"], m["KHBulkVelocity"]), ("0", "1.0"))
        for p in (s, m):
            self.assertEqual(p["T1FloorColourRegionFlagTracers"], "0")
            self.assertEqual((p["StaticHierarchy"], p["MaximumRefinementLevel"]), ("1", "2"))
            self.assertEqual((p["KHVelocityJump"], p["KHPerturbationAmplitude"]), ("0", "0"))
            self.assertEqual(p["KHInnerDensity"], p["KHOuterDensity"])
            self.assertEqual(p["UseMinimumPressureSupport"], "0")
            # the tracer lattice: odd multiples of 1/128, never on an edge of a 1/64 cell
            self.assertEqual(float(p["TracerParticleCreationSpacing"]), 1 / 64)
        self.assertEqual(P.ranks("tracer_leaf_moving"), (1, 2, 8))
        # the box's x edges against the cell centres at each level (the comment in problems)
        lo, hi = 0.41, 0.6
        inside = lambda c: lo <= c < hi
        self.assertTrue(inside(0.59375) and not inside(0.609375))
        self.assertTrue(not inside(0.40625) and inside(0.4140625))

    def test_compiled_leaf_cases(self):
        """HS-20 to HS-22 (source notes §35): the stagings' numbers, from the parameters."""
        g20 = P.enzo_params("tracer_ghost_source", "diag")
        self.assertEqual((g20["KHBulkVelocity"], g20["T1LeafDecisionLog"]), ("-1.0", "1"))
        self.assertEqual(P.ranks("tracer_ghost_source"), (2, 8))
        hi = float(g20["T1FloorColourRegionRight"].split()[0])
        self.assertEqual(hi, 31 / 64)                       # a level-2 face
        dx2 = 1 / 64
        landing, neighbour = 0.5 - dx2 / 2, 0.5 - 1.5 * dx2  # centres 0.4921875 and 0.4765625
        self.assertTrue(neighbour < hi < landing)
        lo_x = float(g20["TracerParticleCreationLeftEdge"].split()[0])
        self.assertEqual(lo_x, 0.5)                          # every tracer starts right of the seam

        s21 = P.enzo_params("tracer_removed_child_seam", "diag")
        self.assertEqual((s21["CellFlaggingMethod"], s21["MaximumRefinementLevel"]), ("12 0", "1"))
        self.assertEqual(s21["MustRefineRegionFile"], P.SEAM_TIME_FILE)
        rows = [l.split() for l in P.extra_files("tracer_removed_child_seam")[P.SEAM_TIME_FILE].splitlines()]
        self.assertTrue(all(len(r) == 8 for r in rows))
        times = [float(r[0]) for r in rows]
        self.assertEqual(times, sorted(times))
        self.assertEqual(times[0], 0.0)
        self.assertGreater(times[-1], float(s21["StopTime"]))
        self.assertEqual([r[7] for r in rows], ["1", "1", "0", "0"])
        self.assertTrue(all(" ".join(r[1:7]) == "0 0 0 0.125 1 1" for r in rows))
        # T_OFF before the first root cycle can end: CFL x root dx / (|v| + c_s)
        cs = (1.4 * float(s21["KHOuterPressure"]) / float(s21["KHOuterDensity"])) ** 0.5
        dt_min = float(s21["CourantSafetyNumber"]) * (1 / 16) / (1 + cs)
        self.assertLess(P.SEAM_T_OFF, dt_min)
        spacing = float(s21["TracerParticleCreationSpacing"])
        self.assertLess(spacing, dt_min * 1.0)               # crossings in every root cycle
        self.assertEqual(P.extra_files("tracer_right_face"), {})

        f22 = P.enzo_params("tracer_right_face", "diag")
        self.assertEqual(f22["KHBulkVelocity"], "0")
        self.assertEqual([tuple(float(x) for x in f22[f"T1TracerPosition[{k}]"].split()) for k in (0, 1)],
                         list(P.RIGHT_FACE_TRACERS))
        self.assertEqual(P.ranks("tracer_right_face"), (1, 2, 8))
        # the colour box against the child's cells at the wrapped positions
        box = [float(x) for x in f22["T1FloorColourRegionRight"].split()]
        for (x, y, z), want in zip(P.RIGHT_FACE_TRACERS, P.RIGHT_FACE_EXPECT):
            cx, cy = 1 / 64, (int(y * 32) + 0.5) / 32
            self.assertEqual(cx < box[0] and cy < box[1], want)

    def test_the_run_builds_carry_no_leaf_record(self):
        """The decision record and the tracer placement are in the diagnostic diff only."""
        import os
        here = os.path.dirname(os.path.dirname(os.path.abspath(P.__file__)))
        with open(os.path.join(here, "enzo-patch", "stg04-floor-history.diff")) as f:
            floor = f.read()
        for name in ("T1LeafDecisionLog", "T1TracerPosition", "t1leaf."):
            self.assertNotIn(name, floor)

    def test_the_run_binaries_are_checked_for_diagnostic_names(self):
        from experiments.stg04_3d.t1 import run as R
        good = {"patched": b"enzo", "unpatched": b"enzo", "diag": b"x T1LeafDecisionLog y T1TracerPosition"}
        r = R.diag_only_check(("patched", "unpatched", "diag"), binary=lambda b: b, read=good.get)
        self.assertTrue(r["ok"], r)
        bad = dict(good, patched=b"T1TracerPosition")
        self.assertFalse(R.diag_only_check(("patched", "unpatched", "diag"), binary=lambda b: b, read=bad.get)["ok"])
        lacking = dict(good, diag=b"T1LeafDecisionLog")
        self.assertFalse(R.diag_only_check(("patched", "unpatched", "diag"), binary=lambda b: b, read=lacking.get)["ok"])

    def test_unequal_dimensions_and_event_log(self):
        for name in ("mixing_leakage", "refine_derefine", "mpi_1_and_8", "restart",
                     "diag_equivalence_kh", "two_rank_clamp"):
            p = P.enzo_params(name, "diag")
            self.assertEqual(p["TopGridDimensions"], "32 24 16", name)
            self.assertEqual(p["DomainRightEdge"], "1 0.75 0.5", name)    # cubic cells
        self.assertEqual(P.enzo_params("floor_acts", "diag")["T1FloorEventLog"], "1")
        self.assertEqual(P.enzo_params("pulse_traced", "diag", phi_c=1e-3, pulse=(1, 2))["T1FloorEventLog"], "1")
        # the KH equivalence check runs the tests' evolved setup with every addition off
        self.assertEqual(P.enzo_params("diag_equivalence_kh", "diag"),
                         P.enzo_params("diag_equivalence_kh", "patched"))
        c = P.enzo_params("two_rank_clamp", "diag")
        self.assertEqual(c["StaticRefineRegionLevel[0]"], "0")
        self.assertEqual(P.ranks("two_rank_clamp"), (1, 2))
        self.assertEqual(P.enzo_params("periodic_flow", "patched")["dtDataDump"], "0.25")

    def test_build_keys(self):
        for name, b, p in _all():
            has_floor_keys = "FloorHistory" in p
            self.assertEqual(has_floor_keys, b != "unpatched", (name, b))
            if b != "unpatched":
                self.assertEqual(p["WriteFletcher32"], "1")
            self.assertEqual(p["NumberOfParticleAttributes"], "1")
            t1keys = [k for k in p if k.startswith("T1")]
            if b != "diag":
                self.assertEqual(t1keys, [], (name, b))

    def test_floor_only_where_the_test_needs_it(self):
        on = {n for n, b, p in _all() if p["UseMinimumPressureSupport"] == "1"}
        # ic_64 is the run's own file, which carries the run's floor
        self.assertEqual(on, {"floor_acts", "unchanged_hydro", "diag_equivalence", "pulse_traced",
                              "pulse_untraced", "ic_64"})
        self.assertEqual(P.enzo_params("floor_acts", "diag")["MaximumRefinementLevel"], "8")

    def test_unchanged_hydro_differs_only_in_the_patch_keys(self):
        a = P.enzo_params("unchanged_hydro", "patched")
        b = P.enzo_params("unchanged_hydro", "unpatched")
        self.assertEqual({k for k in set(a) | set(b) if a.get(k) != b.get(k)},
                         {"FloorHistory", "FloorHistoryThreshold", "FloorHistoryTracerAttribute",
                          "WriteFletcher32"})
        d = P.enzo_params("diag_equivalence", "diag")
        self.assertEqual(d, P.enzo_params("diag_equivalence", "patched"))

    def test_mixing_flags_the_inner_stream(self):
        p = P.enzo_params("mixing_leakage", "diag")
        self.assertEqual(p["T1FloorColourRegionLeft"], "0 0.25 0")
        self.assertEqual(p["T1FloorColourRegionRight"], "1 0.75 1")
        self.assertEqual(p["UseMinimumPressureSupport"], "0")

    def test_stage_b_needs_phi_c_and_window(self):
        with self.assertRaises(ValueError):
            P.enzo_params("pulse_traced", "diag")
        with self.assertRaises(ValueError):
            P.enzo_params("pulse_traced", "diag", phi_c=1e-3)
        with self.assertRaises(ValueError):
            P.enzo_params("pulse_traced", "diag", phi_c=1e-3, pulse=(2.0, 2.0))
        p = P.enzo_params("pulse_untraced", "diag", phi_c=2e-3, pulse=(1.0, 1.25))
        self.assertEqual(p["FloorHistoryThreshold"], "0.002")
        self.assertEqual(float(p["dtDataDump"]), 0.25)
        self.assertEqual(p["T1ColourMarkFloored"], "1")
        self.assertEqual(p["TracerParticleCreationRightEdge"], "0.25 1 1")   # no tracer at the sphere
        with self.assertRaises(ValueError):
            P.enzo_params("pulse_traced", "patched", phi_c=1e-3, pulse=(1.0, 1.1))

    def test_stage_b_outputs_sparse_before_the_pulse(self):
        """Source notes §42 (Dots' 20:32 UTC review): timed outputs start at the pulse's end, not
        at t = 0; before it, outputs come by cycle as in floor test 1."""
        t0, t1 = 5.1582410054288, 5.1582410054288 + 3 * 2.207e-4       # the rehearsal's window
        p = P.enzo_params("pulse_traced", "diag", phi_c=1e-3, pulse=(t0, t1))
        w, base = float(p["dtDataDump"]), float(p["TimeLastDataDump"])
        self.assertAlmostEqual(w, t1 - t0, places=15)
        self.assertGreaterEqual(base + w, t1)                    # the first timed output: at t1 or after
        self.assertLess(math.nextafter(base, -math.inf) + w, t1)  # and no later than needed
        self.assertEqual(p["CycleSkipDataDump"], str(P.COLLAPSE_DUMP_CYCLES))
        timed = int((float(p["StopTime"]) - base) / w)
        self.assertLessEqual(timed, 6)
        for t1_ in (1.0, 1.25, 1e3 + 1e-9, 7.123456789):
            b = P.pulse_first_output_base(t1_, 0.1)
            self.assertGreaterEqual(b + 0.1, t1_)
            self.assertLess(math.nextafter(b, -math.inf) + 0.1, t1_)

    def test_ic64_needs_the_gas_state_and_stops_at_cycle_0(self):
        with self.assertRaises(ValueError):
            P.enzo_params("ic_64", "patched")
        p = P.enzo_params("ic_64", "patched", gas_state=GAS)
        self.assertEqual(p["TopGridDimensions"], "64 64 64")
        self.assertEqual(p["StopCycle"], "0")
        self.assertNotIn("StopCPUTime", p)
        self.assertEqual(p["TracerParticleCreationSpacing"], "0.015625")

    def test_streaming_offset_is_the_plans(self):
        p = P.enzo_params("streaming_decay", "patched")
        self.assertAlmostEqual(float(p["AdiabaticExpansionInitialVelocity"]), 30 * 201 / 1021, 5)


class Runner(unittest.TestCase):
    def test_build_plan(self):
        cmds = R.build_commands()
        labels = [c[0] for c in cmds]
        for b in ("patched", "unpatched", "diag"):
            self.assertIn(f"enzo {b} configure", labels)
        self.assertNotIn("enzo unpatched apply stg04-floor-history.diff", labels)
        self.assertIn("enzo diag apply stg04-t1-diagnostics.diff", labels)
        i = labels.index("enzo diag apply stg04-floor-history.diff")
        self.assertLess(i, labels.index("enzo diag apply stg04-t1-diagnostics.diff"))
        for _, argv, _ in R.fetch_commands() + cmds:
            self.assertIsInstance(argv, list)
        self.assertEqual(R.SOURCES["enzo-dev"][1], g.ENZO_COMMIT)

    def test_patch_hashes_match(self):
        R.check_patch_hashes()

    def test_one_cap_across_steps_and_restarts(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            now = [1000.0]
            c = R.Cap(os.path.join(d, "cap.json"), clock=lambda: now[0])
            self.assertEqual(c.timeout(3 * 3600), 3 * 3600)
            now[0] += 5 * 3600                                  # builds, stage A, a pause
            again = R.Cap(os.path.join(d, "cap.json"), clock=lambda: now[0])   # a new process
            self.assertEqual(again.started, 1000.0)
            self.assertEqual(again.timeout(2 * 3600), 3600.0)   # clipped to what is left
            now[0] += 3600
            with self.assertRaises(R.CapReached):
                again.timeout(60)                               # nothing starts past the cap

    def test_over_cap_command_is_stopped(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            c = R.Cap(os.path.join(d, "cap.json"), cap_s=0.5)
            with self.assertRaises(R.CapReached):
                R.execute(["sleep", "30"], d, os.path.join(d, "x.log"), 3600, the_cap=c)
            c2 = R.Cap(os.path.join(d, "cap2.json"))
            r = R.execute(["sleep", "30"], d, os.path.join(d, "y.log"), 0.5, the_cap=c2)
            self.assertTrue(r["timed_out"])                     # its own limit, not the cap
            self.assertEqual(R.execute(["true"], d, os.path.join(d, "z.log"), 10,
                                       the_cap=c2)["returncode"], 0)

    def test_in_process_work_bounded_by_the_cap(self):
        import tempfile
        import time as _t
        with tempfile.TemporaryDirectory() as d:
            c = R.Cap(os.path.join(d, "cap.json"), cap_s=0.4)
            t0 = _t.time()
            with self.assertRaises(R.CapReached):
                c.bounded("a long judge", lambda: [_t.sleep(0.05) for _ in range(200)])
            self.assertLess(_t.time() - t0, 2.0)
            c2 = R.Cap(os.path.join(d, "cap2.json"))
            self.assertEqual(c2.bounded("quick", lambda x: x + 1, 1), 2)
            # a command started inside bounded work is stopped with it, not left running
            c3 = R.Cap(os.path.join(d, "cap3.json"), cap_s=0.5)
            pids = []
            real = R.subprocess.Popen

            def spy(*a, **kw):
                p = real(*a, **kw)
                pids.append(p.pid)
                return p
            R.subprocess.Popen = spy
            try:
                with self.assertRaises(R.CapReached):
                    c3.bounded("judging", R.execute, ["sleep", "30"], d,
                               os.path.join(d, "w.log"), 3600, the_cap=R.Cap(
                                   os.path.join(d, "cap4.json")))
            finally:
                R.subprocess.Popen = real
            with self.assertRaises(ProcessLookupError):
                os.killpg(pids[0], 0)

    def test_refuses_without_execute(self):
        with self.assertRaises(SystemExit):
            R.main(["stageA"])
        buf = io.StringIO()
        with redirect_stdout(buf):
            R.main(["plan"])
        self.assertIn("run restart diag ranks=8 -resumed", buf.getvalue())

    def test_restart_runs_and_mpi_ranks(self):
        runs = R.plan_runs("A")
        tags = {(r[0], r[3]) for r in runs}
        for n in ("restart", "tracer_restart"):
            self.assertTrue({(n, ""), (n, "-half"), (n, "-resumed")} <= tags)
        self.assertEqual(sorted(r[2] for r in runs if r[0] == "mpi_1_and_8"), [1, 8])
        self.assertEqual(R.run_commands("x", "diag", 8)[:3], ["mpirun", "-np", "8"])
        self.assertEqual(R.run_commands("x", "patched", 8, restart_from="DD/DD")[-2:], ["-r", "DD/DD"])

    def test_pulse_window(self):
        a = {"floor_acts": {"verdict": True, "event_times": [2.0, 2.1, 2.2, 2.35]}}
        t0, t1 = R.pulse_window(a, steps=3)
        self.assertEqual(t0, 2.0)
        self.assertAlmostEqual(t1, 2.0 + 3 * 0.1)
        with self.assertRaises(ValueError):
            R.pulse_window({"floor_acts": {"verdict": False, "event_times": [1.0, 2.0]}})
        with self.assertRaises(ValueError):
            R.pulse_window({"floor_acts": {"verdict": True, "event_times": [1.0]}})

    def test_every_leg_must_finish(self):
        runs = [{"problem": "x", "build": "diag", "ranks": 8, "tag": "", "run": {"returncode": 0}},
                {"problem": "x", "build": "diag", "ranks": 8, "tag": "-half",
                 "run": {"returncode": 0, "timed_out": True}},          # TERM can leave exit 0
                {"problem": "y", "build": "diag", "ranks": 8, "tag": "", "run": {"returncode": 1}}]
        self.assertTrue(S.leg_ok(runs, ("x", "diag", 8, "")))
        self.assertFalse(S.leg_ok(runs, ("x", "diag", 8, "-half")))
        self.assertFalse(S.leg_ok(runs, ("y", "diag", 8, "")))
        self.assertFalse(S.leg_ok(runs, ("z", "diag", 8, "")))           # never ran
        r = S.require({"verdict": True, "why": "fine"}, [(("x", "diag", 8, ""), True),
                                                         (("x", "diag", 8, "-half"), False)])
        self.assertFalse(r["verdict"])
        self.assertIn("-half", r["why"])
        self.assertEqual(S.intended_end("restart", "diag", "-half"), {"end_time": 1.0})
        self.assertEqual(S.intended_end("floor_acts", "diag", "")["end_cycle"], P.COLLAPSE_STOP_CYCLE)
        self.assertEqual(S.intended_end("tracer_restart", "patched", "-half"), {"end_redshift": 5.0})

    def test_set_param_on_a_restart_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "DD0004")
            with open(p, "w") as f:
                f.write("StopTime = 1.0\nCycleNumber = 40\n")
            S.set_param(p, "StopTime", "2.0")
            S.set_param(p, "CosmologyFinalRedshift", "3")
            with open(p) as f:
                text = f.read()
        self.assertIn("StopTime                         = 2.0", text)
        self.assertIn("CycleNumber = 40", text)
        self.assertIn("CosmologyFinalRedshift", text)


if __name__ == "__main__":
    unittest.main()


class Attempt3Fixes(unittest.TestCase):
    """T1 attempt 3 (source notes §41): the rescaled collapse units and the ordered receives."""

    def test_collapse_units_keep_gravity_and_jeans_number(self):
        u = P.COLLAPSE_UNITS
        rho, L, t = float(u["DensityUnits"]), float(u["LengthUnits"]), float(u["TimeUnits"])
        self.assertAlmostEqual(rho * L ** 2 / (1.673e-20 * 3.0857e18 ** 2), 1.0, places=4)
        self.assertAlmostEqual(rho * t ** 2 / (1.673e-20 * 3.1557e11 ** 2), 1.0, places=4)
        self.assertEqual(u["GravitationalConstant"], "1.39698e-3")
        finest_pc = L / 3.0857e18 / 16 / 2 ** 8
        self.assertTrue(0.5 < finest_pc < 1.0, finest_pc)

    def test_collapse_stops_on_cycle_with_dumps_after_the_floor(self):
        p = P.enzo_params("floor_acts", "diag")
        self.assertEqual(p["StopCycle"], str(P.COLLAPSE_STOP_CYCLE))
        self.assertEqual(p["CycleSkipDataDump"], str(P.COLLAPSE_DUMP_CYCLES))
        self.assertGreater(int(p["StopCPUTime"]), 0)
        self.assertEqual(S.intended_end("floor_acts", "diag", ""), {"end_cycle": 40, "end_time": 1000.0})

    def test_every_build_has_the_ordered_receives(self):
        for build, patches in R.ENZO_BUILDS.items():
            self.assertEqual(patches[0], R.ORDER_PATCH, build)
        self.assertEqual(R.ENZO_BUILDS["unpatched"], (R.ORDER_PATCH,))
        self.assertEqual(R.sha256(R.ORDER_PATCH), R.ORDER_SHA256)
        with open(R.ORDER_PATCH) as f:
            text = f.read()
        self.assertIn("MPI_Waitall(TotalReceives, CommunicationReceiveMPI_Request,", text)
        # Dots, 20:32 UTC review: a failed wait or request stops the run, and so does a pass
        # that handles nothing while receives are left.
        self.assertIn('ENZO_FAIL("MPI_Waitall failed in CommunicationReceiveHandler.");', text)
        self.assertIn("if (ReceivesCompletedToDate == 0)", text)
        self.assertIn("receives left that no pass can handle", text)
        self.assertNotIn("MPI_ERRORS_RETURN", text)

    def test_tracer_wrap_by_whole_periods(self):
        """Source notes §42: a one-grid run never wraps particles, so a tracer reached
        x = 2.0011 in a unit box; the leaf search wraps by whole periods."""
        with open(R.PATCH) as f:
            text = f.read()
        self.assertIn("pos[dim] -= w * floor((pos[dim] - DomainLeftEdge[dim]) / w);", text)
        self.assertIn("+#include <math.h>", text)
        def wrap(x, lo=0.0, hi=1.0):      # the patch's rule, in Python
            w = hi - lo
            if x >= hi or x < lo:
                x -= w * math.floor((x - lo) / w)
            if x >= hi:
                x = lo
            if x < lo:
                x = lo
            return x
        for x, want in ((2.0010738427522803, 0.0010738427522803), (-1.25, 0.75), (1.0, 0.0),
                        (0.5, 0.5), (3.0, 0.0), (-1e-17, 0.0)):
            got = wrap(x)
            self.assertTrue(0.0 <= got < 1.0, x)
            self.assertAlmostEqual(got, want, places=12, msg=x)
