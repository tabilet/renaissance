"""The evaluation glue on synthetic dumps that pass and that fail: leaf cells and tracer cells
from grids, the floor-raised cells, conservation with and without the clipping record, the
leakage table, flags kept, derefinement, rank and restart identity, the pulses, the pancake in
Enzo's own convention, the periodic seam, the streaming decay and the IC energy."""
import math
import os
import tempfile
import unittest

import numpy as np

from experiments.stg04_3d.t1 import collect, evaluate as E


def grid(gid, level, left, n, dx, fields, leaf=None):
    shape = (n, n, n)
    return {"id": gid, "level": level, "left": np.array(left, float),
            "right": np.array(left, float) + n * dx, "dx": np.full(3, dx),
            "leaf": np.ones(shape, bool) if leaf is None else leaf,
            "fields": {k: np.full(shape, v, float) if np.isscalar(v) else np.asarray(v, float)
                       for k, v in fields.items()}}


def dump(grids, tr_ids, tr_pos, tr_flag, time=1.0, cycle=10, redshift=float("nan"), diag=None):
    pos = np.asarray(tr_pos, float).reshape(-1, 3)
    gid, cell = collect.tracer_cells(grids, pos)
    d = {"time": time, "cycle": cycle, "redshift": redshift, "grids": grids,
         "leaf": collect.leaf_cells(grids),
         "tracers": {"id": np.asarray(tr_ids, np.int64), "pos": pos,
                     "flag": np.asarray(tr_flag, bool), "grid": gid, "cell": cell}}
    if diag is not None:
        d["t1diag"] = diag
    return d


def diag(euler=0.0, flux=0.0, marked=0.0, left=None, right=0.0, counted=0.0, excluded=0.0):
    return {"T1ClipEuler": euler, "T1ClipFluxCorrection": flux, "T1ClipFaceStates": 0.0,
            "T1ColourMarkedMass": marked, "CycleNumber": 0, "Time": 0.0,
            "T1ClipFluxLeft": flux if left is None else left, "T1ClipFluxRight": right,
            "T1ClipFluxCounted": counted, "T1ClipFluxExcluded": excluded, "T1FlushRemoved": 0.0}


class Collect(unittest.TestCase):
    def test_leaf_cells_skip_covered_and_tracers_find_the_finest(self):
        leaf = np.ones((2, 2, 2), bool)
        leaf[0, 0, 0] = False                                # covered by the child
        root = grid(1, 0, (0, 0, 0), 2, 0.5, {"Density": 1.0, "Floor_Colour": 0.0}, leaf)
        child = grid(2, 1, (0, 0, 0), 2, 0.25, {"Density": 2.0, "Floor_Colour": 2.0})
        lv = collect.leaf_cells([root, child])
        self.assertEqual(len(lv["mass"]), 7 + 8)
        self.assertAlmostEqual(float(lv["mass"].sum()), 7 * 0.125 + 8 * 2 * 0.25 ** 3)
        self.assertTrue(np.all(lv["phi"][lv["level"] == 1] == 1))
        g, c = collect.tracer_cells([root, child], [[0.1, 0.1, 0.1], [0.9, 0.1, 0.1], [1.5, 0, 0]])
        self.assertEqual(g.tolist(), [2, 1, -1])

    def test_t1diag_sidecar(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "DD0001")
            with open(p + ".t1diag", "w") as f:
                f.write("CycleNumber = 3\nTime = 0.5\nT1ClipEuler = 1e-20\nT1ClipFluxCorrection = 0\n"
                        "T1ClipFaceStates = 0\nT1ColourMarkedMass = 2.5\nT1ClipFluxLeft = 0\n"
                        "T1ClipFluxRight = 0\nT1ClipFluxCounted = 0\nT1ClipFluxExcluded = 0\nT1FlushRemoved = 0\n")
            r = collect.read_t1diag(p)
            self.assertEqual(r["CycleNumber"], 3)
            with open(p + ".t1diag", "w") as f:
                f.write("CycleNumber = 3\n")
            with self.assertRaises(ValueError):
                collect.read_t1diag(p)


def collapse_dump(rho_fine, e_fine, phi_fine, flags, time=1.0, cycle=10):
    root = grid(1, 0, (0, 0, 0), 2, 0.5, {"Density": 1.0, "GasEnergy": 1.0, "Floor_Colour": 0.0},
                np.array([[[False, True], [True, True]], [[True, True], [True, True]]]))
    fine = grid(2, 8, (0, 0, 0), 2, 0.25,
                {"Density": rho_fine, "GasEnergy": e_fine, "Floor_Colour": np.asarray(phi_fine) * rho_fine})
    return dump([root, fine], [1, 2], [[0.1, 0.1, 0.1], [0.4, 0.4, 0.4]], flags, time, cycle)


class Floor(unittest.TestCase):
    P = {"gamma": 5 / 3, "G": 1.0, "K": 16.0, "max_level": 8}

    def test_floor_pressure_formula(self):
        p = E.floor_pressure(2.0, 0.25, 5 / 3, 1.0, 16.0)
        C = 1.0 / (4 * math.pi) / (math.pi * (5 / 3) * (2 / 3)) * 16 * 0.0625
        self.assertAlmostEqual(float(p), C * (2 / 3) * 4)

    def ev(self, time, tracers, dx=1 / 32 / 2 ** 8, phi_min=1.0, n_active=4, mass=1.0):
        return {"time": time, "dx": dx, "n_all": 4, "n_active": n_active, "mass_active": mass,
                "phi_min": phi_min, "tracers": set(tracers), "rank": 0}

    def test_events_are_the_verdict(self):
        dx = 1 / 32 / 2 ** 8
        d1 = collapse_dump(100.0, 1e-6, 1.0, [True, False], time=1.0, cycle=10)
        d2 = collapse_dump(100.0, 1e-6, 1.0, [True, True], time=2.0, cycle=20)
        ok = E.floor_acts([d1, d2], **self.P, events=[self.ev(0.9, [1]), self.ev(1.5, [2])],
                          finest_dx=dx)
        self.assertTrue(ok["verdict"], ok["why"])
        self.assertEqual(ok["checks"], 3)               # event 1 against both dumps, event 2 once
        self.assertEqual(ok["event_times"], [0.9, 1.5])
        self.assertEqual(ok["candidates"][0]["raised"], 8)   # reported only
        # a reached tracer unflagged after the event's step: fails, even though the dump's
        # pressure ratio would call every cell raised and marked
        bad = E.floor_acts([d1, d2], **self.P, events=[self.ev(0.9, [2])], finest_dx=dx)
        self.assertFalse(bad["verdict"])
        # an event at the dump's own time is judged against the later dumps only
        same = E.floor_acts([d1, d2], **self.P, events=[self.ev(1.0, [2])], finest_dx=dx)
        self.assertTrue(same["verdict"])
        self.assertFalse(E.floor_acts([d1], **self.P, events=[self.ev(0.9, [1], phi_min=0.5)],
                                      finest_dx=dx)["verdict"])
        self.assertFalse(E.floor_acts([d1], **self.P, events=[self.ev(0.9, [])], finest_dx=dx)["verdict"])
        self.assertFalse(E.floor_acts([d1], **self.P, events=[self.ev(0.9, [1], dx=0.5)],
                                      finest_dx=dx)["verdict"])            # not the finest level
        self.assertIsNone(E.floor_acts([d1], **self.P)["verdict"])        # no log: unverified
        # one early exposure with a good dump does not hide a later one with no dump after it
        late = E.floor_acts([d1, d2], **self.P, events=[self.ev(0.9, [1]), self.ev(2.5, [2])],
                            finest_dx=dx)
        self.assertFalse(late["verdict"])
        self.assertEqual(late["events_without_a_later_dump"], [2.5])
        # nor past the logs' last common CHECK
        self.assertFalse(E.floor_acts([d1, d2], **self.P, events=[self.ev(1.5, [2])], finest_dx=dx,
                                      checked_until=1.0)["verdict"])
        for bad in (self.ev(0.9, [1], n_active=0), self.ev(0.9, [1], mass=0.0),
                    self.ev(0.9, [1], phi_min=float("nan"))):
            self.assertFalse(E.floor_acts([d1, d2], **self.P, events=[bad], finest_dx=dx)["verdict"])

    def test_floor_physics_and_marking_from_a_real_log(self):
        """Unmocked: the decoded log routes a non-finite colour to the marking (Q-02) and a
        failed action to the physics (HS-18) (Dots, 18:39 UTC review, item 2)."""
        from experiments.stg04_3d.t1 import stages
        dx = 1 / 32 / 2 ** 8
        d1 = collapse_dump(100.0, 1e-6, 1.0, [True, False], time=1.0, cycle=10)
        d2 = collapse_dump(100.0, 1e-6, 1.0, [True, True], time=2.0, cycle=20)
        logs = {"nonfinite colour": f"EVENT 0.9 {dx!r} 4 3 0.25 1 2 1\nTRACER 0.9 1\nCHECK 1.0 10 1 1\nCHECK 2.0 20 0 0\n",
                "nan colour": f"EVENT 0.9 {dx!r} 4 3 0.25 nan 0 1\nTRACER 0.9 1\nCHECK 1.0 10 1 1\nCHECK 2.0 20 0 0\n",
                "no active cells": f"EVENT 0.9 {dx!r} 4 0 0 1 0 1\nTRACER 0.9 1\nCHECK 1.0 10 1 1\nCHECK 2.0 20 0 0\n",
                "good": f"EVENT 0.9 {dx!r} 4 3 0.25 1 0 1\nTRACER 0.9 1\nCHECK 1.0 10 1 1\nCHECK 2.0 20 0 0\n"}
        got = {}
        for name, text in logs.items():
            with tempfile.TemporaryDirectory() as d:
                with open(os.path.join(d, "t1floor_events.0000.txt"), "w") as f:
                    f.write(text)
                events, until = E.read_floor_events(d, 1, dumps=[d1, d2])
            got[name] = E.floor_acts([d1, d2], **self.P, events=events, finest_dx=dx,
                                     checked_until=until)
        self.assertTrue(got["good"]["floor_physics"]["verdict"] and got["good"]["marking"]["verdict"])
        for name in ("nonfinite colour", "nan colour"):
            self.assertTrue(got[name]["floor_physics"]["verdict"], name)
            self.assertFalse(got[name]["marking"]["verdict"], name)
        self.assertFalse(got["no active cells"]["floor_physics"]["verdict"])

        def gates(r):
            from experiments.stg04_3d.t1.test_phi_c import passing_stage_a
            rec = passing_stage_a()
            rec["judged"]["floor_acts"] = r
            return stages.stage_a_gates(rec)["outcome"]
        self.assertEqual(gates(got["nonfinite colour"]), "fallback")
        self.assertEqual(gates(got["nan colour"]), "fallback")
        self.assertEqual(gates(got["no active cells"]), "stop_for_peter")
        self.assertEqual(gates(got["good"]), "stage_b")

    def test_event_log_reader(self):
        def write(d, r, text):
            with open(os.path.join(d, f"t1floor_events.{r:04d}.txt"), "w") as f:
                f.write(text)
        good0 = ("EVENT 1.5 0.001 4 3 0.25 1 0 2\nTRACER 1.5 7\nTRACER 1.5 9\nCHECK 2.0 20 1 2\n"
                 "EVENT 2.5 0.001 1 1 0.1 1 0 0\nCHECK 3.0 30 1 0\n")
        with tempfile.TemporaryDirectory() as d:
            write(d, 0, good0)
            write(d, 1, "CHECK 2.0 20 0 0\nCHECK 3.0 30 0 0\n")        # an empty rank still checks
            ev, until = E.read_floor_events(d, 2)
            self.assertEqual([e["time"] for e in ev], [1.5, 2.5])
            self.assertEqual(set(ev[0]["tracers"].tolist()), {7, 9})
            self.assertEqual(until, 3.0)
            with self.assertRaises(ValueError):
                E.read_floor_events(d, 3)                              # rank 2 missing
        cases = {"truncated list": "EVENT 1.5 0.001 4 3 0.25 1 0 2\nTRACER 1.5 7\nCHECK 2.0 20 1 1\n",
                 "truncated tail": "CHECK 1.0 10 0 0\nEVENT 1.5 0.001 4 3 0.25 1 0 2\nTRACER 1.5 7\n",
                 "count mismatch": "EVENT 1.5 0.001 4 3 0.25 1 0 0\nCHECK 2.0 20 2 0\n",
                 "no check": "EVENT 1.5 0.001 4 3 0.25 1 0 0\n",
                 "wrong time": "EVENT 1.5 0.001 4 3 0.25 1 0 1\nTRACER 9.0 3\nCHECK 2.0 20 1 1\n",
                 "malformed": "EVENT 1.5 0.001\nCHECK 2.0 20 1 0\n",
                 # impossible counts (Dots' 19:00 UTC review of 182edc8, item 1)
                 "more nonfinite than acted": "EVENT 1.5 0.001 4 3 0.25 1 5 0\nCHECK 2.0 20 1 0\n",
                 "negative nonfinite": "EVENT 1.5 0.001 4 3 0.25 1 -1 0\nCHECK 2.0 20 1 0\n",
                 "more active than acted": "EVENT 1.5 0.001 4 5 0.25 1 0 0\nCHECK 2.0 20 1 0\n",
                 "no acted cells": "EVENT 1.5 0.001 0 0 0 1 0 0\nCHECK 2.0 20 1 0\n"}
        for what, text in cases.items():
            with self.subTest(what), tempfile.TemporaryDirectory() as d:
                write(d, 0, text)
                with self.assertRaises(ValueError):
                    E.read_floor_events(d, 1)

    def test_event_logs_match_every_judged_sample(self):
        def write(d, r, text):
            with open(os.path.join(d, f"t1floor_events.{r:04d}.txt"), "w") as f:
                f.write(text)
        samples = [{"cycle": 10, "time": 1.0}, {"cycle": 20, "time": 2.0}, {"cycle": 30, "time": 3.0}]
        full = "CHECK 1.0 10 0 0\nCHECK 2.0 20 0 0\nCHECK 3.0 30 0 0\n"
        with tempfile.TemporaryDirectory() as d:
            write(d, 0, full)
            write(d, 1, full.replace("CHECK 2.0 20 0 0", "CHECK 2.0 20 0 0\nCHECK 2.0 20 0 0"))
            ev, until = E.read_floor_events(d, 2, dumps=samples)    # a coincident CHECK merged
            self.assertEqual(until, 3.0)
            # one rank stopped at cycle 20 (its last CHECK block gone) while the dumps reach 30
            write(d, 1, "CHECK 1.0 10 0 0\nCHECK 2.0 20 0 0\n")
            with self.assertRaises(ValueError):
                E.read_floor_events(d, 2, dumps=samples)
            self.assertEqual(E.read_floor_events(d, 2)[1], 2.0)     # unchecked, it would pass
            write(d, 1, full)
            with self.assertRaises(ValueError):                       # times must match too
                E.read_floor_events(d, 2, dumps=[dict(s, time=s["time"] + 0.5) for s in samples])
            write(d, 1, full + "EVENT 3.5 0.001 1 1 0.1 1 0 0\n")    # an unclosed tail
            with self.assertRaises(ValueError):
                E.read_floor_events(d, 2, dumps=samples)
            write(d, 1, full.replace("CHECK 2.0 20 0 0", "EVENT 1.5 0.001 1 1 0.1 1 0 0\n"
                                     "CHECK 2.0 20 1 0\nCHECK 2.0 20 0 1"))
            with self.assertRaises(ValueError):                       # a second CHECK counting
                E.read_floor_events(d, 2, dumps=samples)

    def test_check_times_finite_and_duplicates_agree(self):
        def write(d, r, text):
            with open(os.path.join(d, f"t1floor_events.{r:04d}.txt"), "w") as f:
                f.write(text)
        samples = [{"cycle": 10, "time": 1.0}, {"cycle": 20, "time": 2.0}]
        for text in ("CHECK 1.0 10 0 0\nCHECK nan 20 0 0\n",
                     "CHECK 1.0 10 0 0\nCHECK 2.0 20 0 0\nCHECK 2.5 20 0 0\n",
                     "EVENT inf 0.001 1 1 0.1 1 0 0\nCHECK 1.0 10 1 0\nCHECK 2.0 20 0 0\n"):
            with self.subTest(text), tempfile.TemporaryDirectory() as d:
                write(d, 0, text)
                with self.assertRaises(ValueError):
                    E.read_floor_events(d, 1, dumps=samples)
        with tempfile.TemporaryDirectory() as d:
            write(d, 0, "CHECK 1.0 10 0 0\nCHECK 2.0 20 0 0\n")
            with self.assertRaises(ValueError):
                E.read_floor_events(d, 1, dumps=[samples[0], {"cycle": 20, "time": float("nan")}])

    def test_flag_lost_at_the_last_dump_fails(self):
        d1 = collapse_dump(1.0, 1.0, 0.0, [True, True], time=2.0, cycle=20)
        d2 = collapse_dump(1.0, 1.0, 0.0, [True, False], time=3.0, cycle=30)   # lost at 30
        ev = {"time": 1.5, "dx": 1.0, "n_all": 1, "n_active": 1, "mass_active": 0.1,
              "phi_min": 1.0, "tracers": {1, 2}, "rank": 0}
        r = E.exposed_flagged_after([ev], [d1, d2], checked_until=3.0)
        self.assertFalse(r[0])

    def test_no_floor_control(self):
        self.assertTrue(E.no_floor_control([collapse_dump(1.0, 1.0, 0.0, [False, False])])["verdict"])
        self.assertFalse(E.no_floor_control([collapse_dump(1.0, 1.0, 0.0, [True, False])])["verdict"])


def kh_dump(phi_mass, clip=None, time=1.0, cycle=1, flags=(True, False)):
    rho = np.ones((4, 4, 4))
    fc = np.zeros((4, 4, 4))
    fc[:, :2, :] = phi_mass / (32 * (1 / 4) ** 3)
    g = grid(1, 0, (0, 0, 0), 4, 0.25, {"Density": rho, "Floor_Colour": fc})
    return dump([g], [5, 6], [[0.1, 0.1, 0.1], [0.9, 0.9, 0.9]], flags, time, cycle,
                diag=None if clip is None else diag(euler=clip))


class Mixing(unittest.TestCase):
    def test_conservation_needs_the_clip_record(self):
        r = E.conservation([kh_dump(0.5), kh_dump(0.5, time=2)])
        self.assertIsNone(r["verdict"])
        self.assertIsNone(r["clip_adjusted"]["residual_series"])
        ok = E.conservation([kh_dump(0.5, 0.0), kh_dump(0.5, 0.0, time=2)])
        self.assertTrue(ok["verdict"])
        # clipping added mass: the leaf sum rose by exactly the clipped amount, still too much
        bad = E.conservation([kh_dump(0.5, 0.0), kh_dump(0.5 + 1e-6, 1e-6, time=2)])
        self.assertFalse(bad["verdict"])
        self.assertTrue(bad["detail"]["drift"] < 1e-9)
        # raw drift and the clip-adjusted residual are reported apart
        self.assertGreater(bad["raw"]["worst"], 1e-7)
        self.assertLess(bad["clip_adjusted"]["worst"], 1e-9)
        self.assertGreater(bad["clip_adjusted"]["clip_added"][-1], 0)

    def test_two_rank_clamp_counters(self):
        def mk(cycle, left=0.0, right=0.0, euler=0.0, counted=0.0):
            return kh_dump(0.5, 0.0, time=cycle, cycle=cycle) | {"t1diag": diag(
                euler=euler, flux=left + right, left=left, right=right, counted=counted)}
        one = [mk(1), mk(2, 2e-9, 1e-9, counted=5)]
        self.assertTrue(E.clamp_counters(one, [mk(1), mk(2, 2e-9, 1e-9, counted=5)])["verdict"])
        r = E.clamp_counters(one, [mk(1), mk(2, 2e-9, 1e-9, counted=5)])
        self.assertEqual((r["shows"], r["coverage_mask_verified"]), ("rank agreement only", False))
        self.assertFalse(E.clamp_counters(one, [mk(1), mk(2, 3e-9, 1e-9, counted=5)])["verdict"])
        self.assertFalse(E.clamp_counters(one, [mk(1), mk(2, 2e-9, 1e-9, counted=6)])["verdict"])
        # Euler clipping alone, or one reflux site only, is not evidence
        e_only = [mk(1), mk(2, euler=1e-9)]
        self.assertIsNone(E.clamp_counters(e_only, e_only)["verdict"])
        left_only = [mk(1), mk(2, 2e-9, 0.0, counted=3)]
        self.assertIsNone(E.clamp_counters(left_only, left_only)["verdict"])
        self.assertFalse(E.clamp_counters(one, one[:1])["verdict"])                # samples differ
        self.assertFalse(E.clamp_counters(one, one, ok_2=False)["verdict"])        # a run failed

    def test_matched_samples_rules(self):
        a, b = kh_dump(0.5, 0.0, time=1, cycle=1), kh_dump(0.5, 0.0, time=2, cycle=2)
        self.assertIsNotNone(E.matched_samples([a, b], [a, b])[0])
        dup = kh_dump(0.5, 0.0, time=2, cycle=1)
        self.assertIsNone(E.matched_samples([a, dup], [a, dup])[0])            # repeated cycle
        same_t = kh_dump(0.5, 0.0, time=1, cycle=2)
        self.assertIsNone(E.matched_samples([a, same_t], [a, same_t])[0])      # time stands still
        b_late = kh_dump(0.5, 0.0, time=2.5, cycle=2)
        self.assertIsNone(E.matched_samples([a, b], [a, b_late])[0])           # times differ
        self.assertIsNone(E.matched_samples([a, b], [a, b], end={"end_time": 3.0})[0])  # stopped early
        self.assertIsNotNone(E.matched_samples([a, b], [a, b], end={"end_time": 2.0})[0])
        self.assertTrue(E.reaches([a, b], end_cycle=2, end_time=99.0))         # either stop counts
        with self.assertRaises(ValueError):
            E.reaches([a, b])

    def test_leakage_table_and_sticky(self):
        d = kh_dump(0.5, 0.0, time=2.0)
        r = E.leakage([d])
        self.assertIsNone(r["verdict"])
        self.assertEqual(set(r["per_crossing"]), {f"{c:g}" for c in E.PHI_C_GRID})
        self.assertEqual(r["crossings"], 2.0)
        self.assertTrue(E.sticky([kh_dump(0.5, 0.0), kh_dump(0.5, 0.0, flags=(True, True))])["verdict"])
        self.assertFalse(E.sticky([kh_dump(0.5, 0.0), kh_dump(0.5, 0.0, flags=(False, True))])["verdict"])

    def test_derefinement_seen(self):
        leaf = np.ones((2, 2, 2), bool)
        leaf[0, 0, 0] = False
        a = dump([grid(1, 0, (0, 0, 0), 2, 0.5, {"Density": 1.0}, leaf),
                  grid(2, 1, (0, 0, 0), 2, 0.25, {"Density": 1.0})], [], [], [])
        b = dump([grid(1, 0, (0, 0, 0), 2, 0.5, {"Density": 1.0})], [], [], [], cycle=20)
        self.assertTrue(E.derefined([a, b])["verdict"])
        self.assertFalse(E.derefined([b, b])["verdict"])

    def test_ranks_and_restart_identity(self):
        a, b = kh_dump(0.5, 0.0), kh_dump(0.5, 0.0)
        a2, b2 = kh_dump(0.5, 0.0, time=2, cycle=2), kh_dump(0.5, 0.0, time=2, cycle=2)
        self.assertTrue(E.mpi_ranks([a, a2], [b, b2])["verdict"])
        self.assertFalse(E.mpi_ranks([a], [b])["verdict"])                 # one sample only
        self.assertFalse(E.mpi_ranks([a, a2], [b])["verdict"])             # samples differ
        self.assertFalse(E.mpi_ranks([a, a2], [b, b2], ok_8=False)["verdict"])
        self.assertFalse(E.mpi_ranks([a, a2], [b, kh_dump(0.5 + 1e-9, 0.0, time=2, cycle=2)])["verdict"])
        self.assertFalse(E.mpi_ranks([a, a2], [b, kh_dump(0.5, 0.0, time=2, cycle=2,
                                                          flags=(False, False))])["verdict"])
        self.assertTrue(E.restarted(a, b)["verdict"])
        self.assertFalse(E.restarted(a, kh_dump(0.5, 0.0, time=3.0))["verdict"])


def pulse_dump(colour, phi, flags, marked, time):
    rho = np.ones((2, 2, 2))
    g = grid(1, 0, (0, 0, 0), 2, 0.5, {"Density": rho, "Floor_Colour": np.asarray(phi) * rho,
                                       "T1_Colour": np.asarray(colour) * rho})
    return dump([g], [1, 2], [[0.1, 0.1, 0.1], [0.9, 0.9, 0.9]], flags, time, diag=diag(marked=marked))


class Pulses(unittest.TestCase):
    def test_traced(self):
        c = np.zeros((2, 2, 2))
        c[0, 0, 0] = 1
        before = pulse_dump(c, c, [True, False], 0.125, 1.0)
        # tracer 1 was reached during the window; its gas has since diluted (colour 0.1 < 0.5),
        # which the colour selector would have dropped: the event log still tracks it by ID
        after = pulse_dump(c * 0.1, c, [True, False], 0.125, 1.5)
        ev = [{"time": 1.1, "tracers": {1}}]
        r = E.pulse_traced([before, after], 1.2, events=ev, t_start=1.0)
        self.assertTrue(r["verdict"], r["why"])
        self.assertEqual(r["tracers"], 1)
        out = ev + [{"time": 1.3, "tracers": {2}}]                       # the floor acted after the window
        self.assertFalse(E.pulse_traced([before, after], 1.2, events=out, t_start=1.0)["verdict"])
        self.assertEqual(E.outside_window(out, 1.0, 1.2), [1.3])
        self.assertFalse(E.pulse_traced([before, pulse_dump(c, c, [False, False], 0.125, 1.5)], 1.2,
                                        events=ev, t_start=1.0)["verdict"])
        self.assertFalse(E.pulse_traced([before, after], 1.2, events=[{"time": 1.1, "tracers": set()}],
                                        t_start=1.0)["verdict"])                  # reached none
        self.assertFalse(E.pulse_traced([before, after], 1.2, events=[{"time": 1.1, "tracers": {9}}],
                                        t_start=1.0)["verdict"])                  # one went missing
        self.assertIsNone(E.pulse_traced([before, after], 1.2)["verdict"])        # no log

    def test_untraced_missed_mass(self):
        c = np.zeros((2, 2, 2))
        c[0, 0, 0] = 1
        phi = c.copy()
        ok = E.pulse_untraced([pulse_dump(c, phi, [False, False], 0.125, 1.5)], 1.2, 1e-3)
        self.assertTrue(ok["verdict"])
        self.assertEqual(ok["missed_fraction"], 0.0)
        # the floored gas has mixed below phi_c and holds no flagged tracer: all of it is missed
        bad = E.pulse_untraced([pulse_dump(c, phi * 1e-4, [False, False], 0.125, 1.5)], 1.2, 1e-3)
        self.assertFalse(bad["verdict"])
        self.assertAlmostEqual(bad["missed_fraction"], 1.0)
        # a flagged tracer in that cell catches it
        held = E.pulse_untraced([pulse_dump(c, phi * 1e-4, [True, False], 0.125, 1.5)], 1.2, 1e-3)
        self.assertTrue(held["verdict"])
        # colour lost: the marked mass is not recovered
        lost = E.pulse_untraced([pulse_dump(c * 0.5, phi, [False, False], 0.125, 1.5)], 1.2, 1e-3)
        self.assertFalse(lost["verdict"])


class KnownFlows(unittest.TestCase):
    def test_pancake_in_enzos_convention(self):
        n, zc = 32, 1.0
        k = 2 * math.pi / n
        q = np.linspace(-15.5, 15.5, 32)

        def pos(z, err=0.0):
            A = (1 + zc) / (1 + z)
            x = q - A * np.sin(k * q) / k + err
            p = np.zeros((len(q), 3))
            p[:, 0] = (x + 0.5 * n) / n
            return p

        g0 = [grid(1, 0, (0, 0, 0), 2, 0.5, {"Density": 1.0})]
        mk = lambda z, err=0.0: dump(g0, np.arange(32), pos(z, err), np.zeros(32, bool), redshift=z)
        self.assertTrue(E.pancake_positions([mk(20), mk(10), mk(3)], n, zc)["verdict"])
        self.assertFalse(E.pancake_positions([mk(20), mk(10), mk(3, err=0.2)], n, zc)["verdict"])
        self.assertFalse(E.pancake_positions([mk(20), mk(0.5)], n, zc)["verdict"])  # past the caustic only

    def test_periodic_and_streaming(self):
        g0 = [grid(1, 0, (0, 0, 0), 2, 0.5, {"Density": 1.0})]
        x0 = np.array([0.1, 0.5, 0.9])

        def run(shift=lambda t: t, ids=lambda k: [1, 2, 3]):
            out = []
            for k in range(7):                                  # dumps every 0.25 to t = 1.5
                tt = 0.25 * k
                p = np.zeros((3, 3))
                p[:, 0] = (x0 + shift(tt)) % 1.0
                order = [2, 0, 1] if k % 2 else [0, 1, 2]       # IDs in another order each dump
                out.append(dump(g0, np.array(ids(k))[order], p[order], [False] * 3, time=tt, cycle=k))
            return out
        r = E.periodic_flow(run())
        self.assertTrue(r["verdict"], r["why"])
        self.assertEqual(r["min_crossings"], 1)
        self.assertFalse(E.periodic_flow(run(shift=lambda t: 0.0))["verdict"])    # stationary
        self.assertFalse(E.periodic_flow(run(shift=lambda t: 0.8 * t))["verdict"])  # too slow
        self.assertFalse(E.periodic_flow(run(ids=lambda k: [1, 2, 3] if k < 6 else [3, 1, 1]))["verdict"])
        self.assertFalse(E.periodic_flow(run(ids=lambda k: [1, 2, 3] if k != 3 else [1, 2, 2]))["verdict"])
        ds = []
        for k, z in enumerate((200.0, 150.0, 100.0)):
            v = 5.0 * (1 + z) / 201
            ds.append(dump([grid(1, 0, (0, 0, 0), 2, 0.5, {"Density": 1.0, "x-velocity": v})],
                           [], [], [], redshift=z, cycle=10 * k))
        self.assertTrue(E.streaming_decay(ds)["verdict"])
        self.assertFalse(E.streaming_decay(ds[-1:])["verdict"])   # the final row alone
        self.assertFalse(E.streaming_decay(ds[1:])["verdict"])    # no initial sample
        ds[-1]["leaf"]["x-velocity"] *= 1.05
        self.assertFalse(E.streaming_decay(ds)["verdict"])

    def test_ic_energy(self):
        f = {"Density": 1.0, "GasEnergy": 2.0, "x-velocity": 1.0, "y-velocity": 0.0, "z-velocity": 0.0,
             "TotalEnergy": 2.5}
        d = dump([grid(1, 0, (0, 0, 0), 2, 0.5, f)], [], [], [])
        self.assertTrue(E.ic_energy(d)["verdict"])
        f["TotalEnergy"] = 2.4
        self.assertFalse(E.ic_energy(dump([grid(1, 0, (0, 0, 0), 2, 0.5, f)], [], [], []))["verdict"])

    def test_compare_fields(self):
        f = {"Density": 1.0, "x-velocity": 0.5}
        a = dump([grid(1, 0, (0, 0, 0), 2, 0.5, f)], [1], [[0.1, 0.1, 0.1]], [True])
        b = dump([grid(1, 0, (0, 0, 0), 2, 0.5, f)], [1], [[0.1, 0.1, 0.1]], [True])
        a0 = dump([grid(1, 0, (0, 0, 0), 2, 0.5, f)], [1], [[0.1, 0.1, 0.1]], [True], cycle=0,
                  time=0.5)
        names = ("Density", "x-velocity")
        self.assertTrue(E.compare_fields([a0, a], [a0, b], names, tracers=True)["verdict"])
        # a common first cycle alone (0, 10 against 0) or one sample is not enough
        self.assertFalse(E.compare_fields([a0, a], [a0], names)["verdict"])
        self.assertFalse(E.compare_fields([a], [b], names)["verdict"])
        self.assertFalse(E.compare_fields([a0, a], [a0, b], names, ok_b=False)["verdict"])
        c = dump([grid(1, 0, (0, 0, 0), 2, 0.5, f)], [1], [[0.1, 0.1, 0.1]], [False])
        self.assertFalse(E.compare_fields([a0, a], [a0, c], ("Density",), tracers=True)["verdict"])
        d = dump([grid(1, 0, (0, 0, 0), 2, 0.5, {"Density": 1.0 + 1e-9, "x-velocity": 0.5})], [], [], [])
        self.assertFalse(E.compare_fields([a0, a], [a0, d], ("Density",))["verdict"])
        e = dump([grid(2, 0, (0, 0, 0), 2, 0.5, f)], [], [], [])
        self.assertFalse(E.compare_fields([a0, a], [a0, e], ("Density",))["verdict"])


if __name__ == "__main__":
    unittest.main()


class ExposedByIntervals(unittest.TestCase):
    """Source notes §41: the interval form of exposed_flagged_after gives the event-by-event
    verdicts and counts."""

    @staticmethod
    def by_events(events, dumps, until=None):
        misses, unc, checked = 0, 0, 0
        for e in events:
            if not e["tracers"]:
                continue
            later = [d for d in dumps if d["time"] > e["time"] and (until is None or d["time"] <= until)]
            if not later:
                unc += 1
                continue
            for d in later:
                checked += 1
                fl = set(np.asarray(d["tracers"]["id"])[np.asarray(d["tracers"]["flag"], bool)].tolist())
                misses += bool(set(e["tracers"]) - fl)
        return (not misses and not unc), checked

    def test_matches_event_by_event(self):
        rng = np.random.default_rng(41)
        for trial in range(200):
            n_dumps = int(rng.integers(1, 5))
            dumps = []
            for j in range(n_dumps):
                ids = np.arange(30)
                dumps.append({"time": float(j + 1), "cycle": j,
                              "tracers": {"id": ids, "flag": rng.random(30) < (0.97 if trial % 2 else 0.6)}})
            events = [{"time": float(rng.uniform(0, n_dumps + 0.5)),
                       "tracers": set(rng.choice(30, int(rng.integers(0, 4)), replace=False).tolist())}
                      for _ in range(int(rng.integers(0, 6)))]
            events.sort(key=lambda e: e["time"])
            until = None if trial % 3 else float(n_dumps)
            ok, det = E.exposed_flagged_after(events, dumps, checked_until=until)
            ok2, checked2 = self.by_events(events, dumps, until)
            self.assertEqual(ok, ok2, trial)
            self.assertEqual(det["checks"], checked2, trial)


class ZeroActiveEvents(unittest.TestCase):
    """Source notes §41: events with no active uncovered cell are allowed beside valid ones,
    and never start the pulse window."""

    def ev(self, t, n_active, mass, tracers=()):
        return {"time": t, "dx": 1.0, "n_all": 5, "n_active": n_active, "mass_active": mass,
                "phi_min": 1.0, "n_nonfinite": 0, "tracers": set(tracers), "rank": 0}

    def test_series(self):
        self.assertTrue(E.valid_events([self.ev(1.0, 0, 0.0), self.ev(1.1, 2, 0.5)]))
        self.assertFalse(E.valid_events([self.ev(1.0, 0, 0.0)]))              # nothing active
        self.assertFalse(E.valid_events([self.ev(1.0, 2, 0.0), self.ev(1.1, 2, 0.5)]))
        self.assertFalse(E.valid_events([self.ev(1.0, 0, 0.3), self.ev(1.1, 2, 0.5)]))
        self.assertFalse(E.valid_events([]))


class RequiredFields(unittest.TestCase):
    """Dots' 20:32 UTC review item 3: a missing required field fails, never defaults."""

    def test_missing_field_fails(self):
        g = {"id": 1, "level": 0, "left": (0, 0, 0), "right": (1, 1, 1),
             "fields": {"Density": np.ones(4)}}
        d0 = {"cycle": 0, "time": 0.0, "grids": [g]}
        d1 = {"cycle": 1, "time": 1.0, "grids": [g]}
        r = E.compare_fields([d0, d1], [d0, d1], ("Density", "GasEnergy"))
        self.assertFalse(r["verdict"])
        self.assertIn("missing", r["why"])
        self.assertTrue(E.compare_fields([d0, d1], [d0, d1], ("Density",))["verdict"])


class SummaryMatchesEvents(unittest.TestCase):
    """Source notes §42: floor test 1 from the streaming summary gives the verdicts and counts
    of floor test 1 from the events, on random logs."""

    def test_random_logs(self):
        P = Floor.P
        dx = 1 / 32 / 2 ** 8
        rng = np.random.default_rng(42)
        for trial in range(60):
            n_d = int(rng.integers(2, 5))
            dumps = [collapse_dump(100.0, 1e-6, 1.0, list(rng.random(2) < (0.9 if trial % 2 else 0.5)),
                                   time=float(j + 1), cycle=10 * (j + 1)) for j in range(n_d)]
            lines = []
            n_ev = n_tr = 0
            blocks = []
            for j in range(n_d):
                lo, hi = (0.0 if j == 0 else float(j)), float(j + 1)
                k = int(rng.integers(0, 4))
                for _ in range(k):
                    t = float(rng.uniform(lo, hi - 1e-3))
                    ids = sorted(set(rng.integers(1, 3, int(rng.integers(0, 3))).tolist()))
                    active = int(rng.integers(0, 3))
                    mass = 0.0 if active == 0 else 0.25
                    phimin = 1.0 if rng.random() > 0.1 else 0.5
                    blocks.append(f"EVENT {t!r} {dx!r} 4 {active} {mass} {phimin} 0 {len(ids)}\n"
                                  + "".join(f"TRACER {t!r} {i}\n" for i in ids))
                    n_ev += 1
                    n_tr += len(ids)
                blocks.append(f"CHECK {hi!r} {10 * (j + 1)} {n_ev} {n_tr}\n")
                n_ev = n_tr = 0
            text = "".join(blocks)
            with tempfile.TemporaryDirectory() as d:
                with open(os.path.join(d, "t1floor_events.0000.txt"), "w") as f:
                    f.write(text)
                events, until = E.read_floor_events(d, 1, dumps=dumps)
                S = E.floor_event_summary(d, 1, dumps, dx)
            a = E.floor_acts(dumps, **P, events=events, finest_dx=dx, checked_until=until)
            b = E.floor_acts_from_summary(dumps, **P, S=S)
            for key in ("verdict", "why", "events", "zero_active_events", "exposed_tracers",
                        "first_time", "checks"):
                self.assertEqual(a.get(key), b.get(key), (trial, key))
            for part in ("floor_physics", "marking"):
                self.assertEqual(a[part]["verdict"], b[part]["verdict"], (trial, part))
            self.assertEqual(bool(a.get("misses")), bool(b.get("misses")), trial)


class EventTimesInTheirInterval(unittest.TestCase):
    """Dots' 05:41 UTC review, item 7: an EVENT (with its TRACERs) whose time lies outside its
    enclosing CHECK interval is refused, though the counts still match."""

    def write(self, d, text):
        with open(os.path.join(d, "t1floor_events.0000.txt"), "w") as f:
            f.write(text)

    def test_shifted_event(self):
        dx = 1 / 32 / 2 ** 8
        good = (f"CHECK 1.0 10 0 0\nEVENT 1.5 {dx!r} 4 3 0.25 1 0 1\nTRACER 1.5 7\n"
                f"CHECK 2.0 20 1 1\nEVENT 2.0 {dx!r} 4 3 0.25 1 0 0\nCHECK 3.0 30 1 0\n")
        late = good.replace("EVENT 1.5", "EVENT 2.5").replace("TRACER 1.5", "TRACER 2.5")
        early = good.replace("EVENT 1.5", "EVENT 0.5").replace("TRACER 1.5", "TRACER 0.5")
        with tempfile.TemporaryDirectory() as d:
            self.write(d, good)
            ev, until = E.read_floor_events(d, 1)
            self.assertEqual([e["time"] for e in ev], [1.5, 2.0])    # equal to the CHECK: allowed
            for bad in (late, early):
                self.write(d, bad)
                with self.assertRaises(ValueError):
                    E.read_floor_events(d, 1)
                with self.assertRaises(ValueError):
                    E._scan_floor_events(d, 1, lambda e: None)


class TracerListedTwiceInAnEvent(unittest.TestCase):
    """Dots' 07:47 UTC review: an EVENT that lists one tracer twice is refused; the same tracer
    in two events is allowed."""

    def test_duplicate(self):
        dx = 1 / 32 / 2 ** 8
        good = (f"CHECK 1.0 10 0 0\nEVENT 1.5 {dx!r} 4 3 0.25 1 0 2\nTRACER 1.5 7\n"
                f"TRACER 1.5 8\nEVENT 1.6 {dx!r} 4 3 0.25 1 0 1\nTRACER 1.6 7\n"
                f"CHECK 2.0 20 2 3\n")
        bad = good.replace("TRACER 1.5 8", "TRACER 1.5 7")
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "t1floor_events.0000.txt")
            with open(path, "w") as f:
                f.write(good)
            seen = []
            E._scan_floor_events(d, 1, lambda e: seen.append(e["tracers"].tolist()))
            self.assertEqual(seen, [[7, 8], [7]])
            with open(path, "w") as f:
                f.write(bad)
            with self.assertRaises(ValueError):
                E._scan_floor_events(d, 1, lambda e: None)


class PulseSummaryMatchesEvents(unittest.TestCase):
    """Dots' 05:41 UTC review, item 6: stage B's streaming window summary gives pulse_traced's
    verdict, tracer count and missing/unflagged lists on random logs."""

    def test_random(self):
        dx = 1 / 32 / 2 ** 8
        rng = np.random.default_rng(7)
        for trial in range(60):
            dumps = [collect_dump_like(j, rng) for j in range(3)]
            blocks, n_ev, n_tr = [], 0, 0
            for j in range(3):
                lo, hi = (0.0 if j == 0 else float(j)), float(j + 1)
                for _ in range(int(rng.integers(0, 4))):
                    t = float(rng.uniform(lo, hi - 1e-3))
                    ids = sorted(set(rng.integers(1, 3, int(rng.integers(0, 3))).tolist()))
                    blocks.append(f"EVENT {t!r} {dx!r} 4 2 0.25 1 0 {len(ids)}\n"
                                  + "".join(f"TRACER {t!r} {i}\n" for i in ids))
                    n_ev += 1
                    n_tr += len(ids)
                blocks.append(f"CHECK {hi!r} {10 * (j + 1)} {n_ev} {n_tr}\n")
                n_ev = n_tr = 0
            t0, t1 = sorted(rng.uniform(0, 2.5, 2).tolist())
            with tempfile.TemporaryDirectory() as d:
                with open(os.path.join(d, "t1floor_events.0000.txt"), "w") as f:
                    f.write("".join(blocks))
                ev, _ = E.read_floor_events(d, 1, dumps=dumps)
                S = E.pulse_window_summary(d, 1, dumps, t0, t1)
            try:
                a = E.pulse_traced(dumps, t1, events=ev, t_start=t0)
            except ValueError as e:                # no output after the pulse
                with self.assertRaises(ValueError):
                    E.pulse_traced_from_summary(dumps, t1, S)
                continue
            b = E.pulse_traced_from_summary(dumps, t1, S)
            for k in ("verdict", "why", "tracers", "unflagged", "missing", "events"):
                self.assertEqual(a.get(k), b.get(k), (trial, k))


def collect_dump_like(j, rng):
    d = collapse_dump(100.0, 1e-6, 1.0, list(rng.random(2) < 0.7), time=float(j + 1), cycle=10 * (j + 1))
    return d
