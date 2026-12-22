"""HS-19 (t1/reducer_pancake.py) on synthetic pancake dumps in Enzo's layout: a 16^3 root in two
tiles holding the analytic Zel'dovich state (density 1 / (1 - A cos kq), adiabatic temperature,
Enzo's written Temperature equal to the reader's), tracers at x(q), at z = 20 and z = 3; then each
check broken in turn."""
import copy
import math
import os
import tempfile
import unittest

import numpy as np

from experiments.stg04_3d.readers import enzo as E
from experiments.stg04_3d.readers import test_enzo_reader as TR
from experiments.stg04_3d.t1 import reducer_pancake as RP

N = 16
ZC = 1.0
GAMMA = 1.6667
ATTEMPT = ({"attempt_id": "t1-attempt-x", "inputs": {"x_h2": 4e-10, "camb_sha256": "2" * 64},
            "binding": {"binaries": {"patched": "a" * 64, "unpatched": "c" * 64}, "commit": "d" * 40}},
           "e" * 64)


def x_of_q(q, a):
    k = 2 * math.pi / N
    return q - a * np.sin(k * q) / k


def pancake_dump(z, cycle, uuid=TR.UUID, t_scale=1.0, break_written=False, drop_written=False, a_scale=1.0):
    """A two-tile 16^3 pancake at redshift z as a TR.Dump."""
    d = TR.Dump(tiles=2)
    d.params.update({"CosmologyCurrentRedshift": f"{z:.6f}", "TopGridDimensions": f"{N} {N} {N}",
                     "MultiSpecies": "0", "InitialCycleNumber": str(cycle), "Gamma": str(GAMMA),
                     "MetaDataSimulationUUID": uuid})
    a = (1 + ZC) / (1 + z)
    u = E.units(d.params)
    xs = (np.arange(N) + 0.5) - 0.5 * N                 # zone coordinate of each x cell
    q = E_lagrangian(xs, a * a_scale)
    delta = 1.0 / (1 - a * a_scale * np.cos(2 * math.pi / N * q))
    T = 100.0 * ((1 + z) / 21.0) ** 2 * delta ** (GAMMA - 1) * t_scale
    d.grids = []
    for gid, (lo, hi) in enumerate([(0, N // 2), (N // 2, N)], start=1):
        dims = np.array([hi - lo, N, N])
        shape = tuple(reversed(tuple(dims + 2 * TR.NG)))       # (z, y, x) with ghosts
        rho = np.broadcast_to(delta[lo:hi][None, None, :], tuple(reversed(tuple(dims)))).copy()
        e = T / (u["temperature"] * 0.6 * (GAMMA - 1))         # T = Tu * (g - 1) e * Mu
        e = np.broadcast_to(e[lo:hi][None, None, :], rho.shape).copy()

        def pad(a3):
            return np.pad(a3, TR.NG, mode="edge")
        f = {"Density": pad(rho), "x-velocity": pad(np.zeros(rho.shape)), "y-velocity": pad(np.zeros(rho.shape)),
             "z-velocity": pad(np.zeros(rho.shape)), "GasEnergy": pad(e), "TotalEnergy": pad(e),
             "Floor_Colour": pad(rho * 1e-4)}
        tw = pad(np.broadcast_to(T[lo:hi][None, None, :], rho.shape).copy())
        if break_written and gid == 1:
            tw = tw * (1 + 1e-4)
        if not drop_written:
            f["Temperature"] = tw
        assert f["Density"].shape == shape
        d.grids.append({"id": gid, "level": 0, "left": np.array([lo / N, 0, 0]), "right": np.array([hi / N, 1, 1]),
                        "dims": dims, "ghost": TR.NG, "fields": f})
    # tracers on a lattice in q (zone units), placed at x(q)
    qs = np.arange(N) + 0.5 - 0.5 * N
    xt = (x_of_q(qs, a) + 0.5 * N) / N
    pos = np.stack([xt, np.full(N, 0.53), np.full(N, 0.47)], 1)
    left = pos[:, 0] < 0.5
    d.particles = {1: {"pos": pos[left], "type": [3] * int(left.sum()), "id": list(np.flatnonzero(left) + 1),
                       "ct": [-99999.0] * int(left.sum())},
                   2: {"pos": pos[~left], "type": [3] * int((~left).sum()), "id": list(np.flatnonzero(~left) + 1),
                       "ct": [-99999.0] * int((~left).sum())}}
    return d


def E_lagrangian(x, a):
    return RP.lagrangian(np.asarray(x, float), a, N)


class HS19(unittest.TestCase):
    def run_judge(self, dumps):
        with tempfile.TemporaryDirectory() as t:
            paths, files = [], {}
            for i, d in enumerate(dumps):
                sub = os.path.join(t, f"d{i}")
                p, h5 = d.write(sub)
                paths.append(p)
                files.update(h5.files)
            ic = os.path.join(t, "t1.enzo")
            with open(ic, "w") as f:
                f.write("ProblemType = 20\n")
            return RP.judge(paths, TR.FakeH5(files), 1e-3, ATTEMPT, ic, ZC, N, GAMMA)

    def test_the_analytic_pancake_passes(self):
        r = self.run_judge([pancake_dump(20.0, 0), pancake_dump(3.0, 40)])
        self.assertTrue(r["verdict"], r)
        self.assertLess(r["analytic"]["nH_worst"], 1e-3)       # the sampled mean of delta is 1 to 2e-4
        self.assertLess(r["analytic"]["entropy_worst"], 1e-3)
        self.assertIn("not a T1 stage B record", r["provenance"]["kind"])
        for x in r["dumps"]:
            self.assertTrue(x["totals"]["verdict"] and x["temperature"]["verdict"] and x["paths"]["verdict"], x)

    def test_a_density_off_the_solution_fails(self):
        r = self.run_judge([pancake_dump(20.0, 0), pancake_dump(3.0, 40, a_scale=0.8)])
        self.assertFalse(r["analytic"]["verdict"])
        self.assertGreater(r["analytic"]["nH_worst"], 0.05)

    def test_the_stage_refuses_an_unverified_leg(self):
        from experiments.stg04_3d.t1 import stages
        self.assertFalse(stages.reducer_pancake(False, None)["verdict"])

    def test_a_temperature_off_the_adiabat_fails(self):
        r = self.run_judge([pancake_dump(20.0, 0), pancake_dump(3.0, 40, t_scale=1.2)])
        self.assertFalse(r["verdict"])
        self.assertFalse(r["analytic"]["verdict"])

    def test_enzo_temperature_disagreeing_or_missing_fails(self):
        r = self.run_judge([pancake_dump(20.0, 0), pancake_dump(3.0, 40, break_written=True)])
        self.assertFalse(r["dumps"][1]["temperature"]["verdict"])
        self.assertFalse(r["verdict"])
        r = self.run_judge([pancake_dump(20.0, 0, drop_written=True), pancake_dump(3.0, 40)])
        self.assertFalse(r["verdict"])

    def test_a_dump_of_another_simulation_is_refused(self):
        with self.assertRaises(ValueError):
            self.run_judge([pancake_dump(20.0, 0), pancake_dump(3.0, 40, uuid="other")])

    def test_one_dump_is_not_enough(self):
        self.assertFalse(self.run_judge([pancake_dump(20.0, 0)])["verdict"])


if __name__ == "__main__":
    unittest.main()
