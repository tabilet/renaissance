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


def diag(euler=0.0, flux=0.0, marked=0.0):
    return {"T1ClipEuler": euler, "T1ClipFluxCorrection": flux, "T1ClipFaceStates": 0.0,
            "T1ColourMarkedMass": marked, "CycleNumber": 0, "Time": 0.0}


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
                        "T1ClipFaceStates = 0\nT1ColourMarkedMass = 2.5\n")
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

    def test_passes_when_raised_cells_are_marked(self):
        # cold dense gas at the finest level: the floor dominates by far
        r = E.floor_acts([collapse_dump(100.0, 1e-6, 1.0, [True, True])], **self.P)
        self.assertTrue(r["verdict"])
        self.assertEqual(r["dumps"][0]["raised"], 8)

    def test_fails_when_a_raised_cell_lacks_phi_or_flag(self):
        phi = np.ones((2, 2, 2))
        phi[1, 1, 1] = 0
        self.assertFalse(E.floor_acts([collapse_dump(100.0, 1e-6, phi, [True, True])], **self.P)["verdict"])
        self.assertFalse(E.floor_acts([collapse_dump(100.0, 1e-6, 1.0, [False, True])], **self.P)["verdict"])
        self.assertFalse(E.floor_acts([collapse_dump(1e-3, 1e3, 0.0, [False, False])], **self.P)["verdict"])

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
        ok = E.conservation([kh_dump(0.5, 0.0), kh_dump(0.5, 0.0, time=2)])
        self.assertTrue(ok["verdict"])
        # clipping added mass: the leaf sum rose by exactly the clipped amount, still too much
        bad = E.conservation([kh_dump(0.5, 0.0), kh_dump(0.5 + 1e-6, 1e-6, time=2)])
        self.assertFalse(bad["verdict"])
        self.assertTrue(bad["detail"]["drift"] < 1e-9)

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
        self.assertTrue(E.mpi_ranks([a], [b])["verdict"])
        self.assertFalse(E.mpi_ranks([a], [kh_dump(0.5 + 1e-9, 0.0)])["verdict"])
        self.assertFalse(E.mpi_ranks([a], [kh_dump(0.5, 0.0, flags=(False, False))])["verdict"])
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
        after = pulse_dump(c, c, [True, False], 0.125, 1.5)
        self.assertTrue(E.pulse_traced([before, after], 1.2)["verdict"])
        self.assertFalse(E.pulse_traced([before, pulse_dump(c, c, [False, False], 0.125, 1.5)], 1.2)["verdict"])
        self.assertFalse(E.pulse_traced([before, pulse_dump(c * 0, c, [True, False], 0.125, 1.5)], 1.2)["verdict"])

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
        a = dump(g0, [1, 2, 3], np.full((3, 3), 0.9), [False] * 3, time=0.0)
        b = dump(g0, [3, 1, 2], np.full((3, 3), 0.4), [False] * 3, time=1.5)
        self.assertTrue(E.periodic_flow([a, b])["verdict"])
        c = dump(g0, [3, 1, 1], np.full((3, 3), 0.4), [False] * 3, time=1.5)
        self.assertFalse(E.periodic_flow([a, c])["verdict"])
        ds = []
        for z in (200.0, 150.0, 100.0):
            v = 5.0 * (1 + z) / 201
            ds.append(dump([grid(1, 0, (0, 0, 0), 2, 0.5, {"Density": 1.0, "x-velocity": v})],
                           [], [], [], redshift=z))
        self.assertTrue(E.streaming_decay(ds)["verdict"])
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
        self.assertTrue(E.compare_fields([a], [b], ("Density", "x-velocity"), tracers=True)["verdict"])
        c = dump([grid(1, 0, (0, 0, 0), 2, 0.5, f)], [1], [[0.1, 0.1, 0.1]], [False])
        self.assertFalse(E.compare_fields([a], [c], ("Density",), tracers=True)["verdict"])
        d = dump([grid(1, 0, (0, 0, 0), 2, 0.5, {"Density": 1.0 + 1e-9, "x-velocity": 0.5})], [], [], [])
        self.assertFalse(E.compare_fields([a], [d], ("Density",))["verdict"])
        e = dump([grid(2, 0, (0, 0, 0), 2, 0.5, f)], [], [], [])
        self.assertFalse(E.compare_fields([a], [e], ("Density",))["verdict"])


if __name__ == "__main__":
    unittest.main()
