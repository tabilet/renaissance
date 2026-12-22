"""HS-19 (t1/reducer_pancake.py) on a synthetic pancake series in Enzo's layout (revised for Dots'
14:49 UTC reviews): a 16^3 root in two tiles holding the analytic Zel'dovich state (cell-averaged
density, Enzo's starting adiabat with its 1 K minimum, Enzo's written Temperature), tracers at
x(q), written at the run's own schedule (cycle 0 at z = 20, after z = 10, 5 and 3, the last at
z = 2) with OutputLog and the runner's write-time record; then each check broken in turn."""
import copy
import hashlib
import json
import math
import os
import tempfile
import unittest
from unittest import mock

import numpy as np

from experiments.stg04_3d.readers import enzo as E
from experiments.stg04_3d.readers import floor as F
from experiments.stg04_3d.readers import test_enzo_reader as TR
from experiments.stg04_3d.t1 import reducer_pancake as RP

N = 16
ZC = 1.0
GAMMA = 1.6667
MU = 0.6
T_INIT = 100.0
X = 0.76
ATTEMPT = ({"attempt_id": "t1-attempt-x", "inputs": {"x_h2": 4e-10, "camb_sha256": "2" * 64},
            "binding": {"binaries": {"patched": "a" * 64, "unpatched": "c" * 64}, "commit": "d" * 40}},
           "e" * 64)
RUN_PARAMS = {"TopGridDimensions": f"{N} {N} {N}", "CosmologyHubbleConstantNow": "0.5",
              "CosmologyComovingBoxSize": "64", "CosmologyInitialRedshift": "20", "CosmologyFinalRedshift": "2",
              "CosmologyOutputRedshift[0]": "10", "CosmologyOutputRedshift[1]": "5",
              "CosmologyOutputRedshift[2]": "3", "ZeldovichPancakeOmegaBaryonNow": "1",
              "ZeldovichPancakeInitialTemperature": f"{T_INIT:g}", "FloorHistoryThreshold": "1e-3",
              "ProblemType": "20"}
SCHEDULE = [(20.0, 0), (9.95, 30), (4.97, 60), (2.99, 90), (2.0, 120)]
MODE = E.Mode(0, 1, True, production=False)


def cell_average(a, n=N):
    """The analytic cell-averaged contrast of each x cell, (q(x + 1/2) - q(x - 1/2)) in zones."""
    xs = (np.arange(n) + 0.5) - 0.5 * n
    return RP.lagrangian(xs + 0.5, a, n) - RP.lagrangian(xs - 0.5, a, n)


def pancake_dump(z, cycle, i, t_scale=1.0, rho_scale=1.0, written_unclamped=False, written_scale=1.0,
                 drop_output_temperature=False, dataset=None):
    d = TR.Dump(tiles=2)
    d.params.update({"CosmologyCurrentRedshift": f"{z:.6f}", "TopGridDimensions": f"{N} {N} {N}",
                     "MultiSpecies": "0", "InitialCycleNumber": str(cycle), "Gamma": str(GAMMA),
                     "Mu": str(MU), "HydrogenFractionByMass": f"{X:f}", "OutputTemperature": "1",
                     "MetaDataDatasetUUID": dataset or f"dset-{i}"})
    if drop_output_temperature:
        d.params.pop("OutputTemperature")
    a = (1 + ZC) / (1 + z)
    u = E.units(d.params)
    delta = cell_average(a) * rho_scale
    model = MU * T_INIT * ((1 + z) / 21.0) ** (3 * (GAMMA - 1)) * (delta / rho_scale) ** (GAMMA - 1) * t_scale
    T = np.maximum(model, 1.0)
    e = model / (u["temperature"] * MU * (GAMMA - 1))
    d.grids = []
    for gid, (lo, hi) in enumerate([(0, N // 2), (N // 2, N)], start=1):
        dims = np.array([hi - lo, N, N])
        shape = tuple(reversed(tuple(int(v) for v in dims)))

        def slab(v):
            return np.pad(np.broadcast_to(v[lo:hi][None, None, :], shape).copy(), TR.NG, mode="edge")
        zero = np.zeros(N)
        tw = (model if written_unclamped else T) * written_scale
        f = {"Density": slab(delta), "x-velocity": slab(zero), "y-velocity": slab(zero), "z-velocity": slab(zero),
             "GasEnergy": slab(e), "TotalEnergy": slab(e), "Floor_Colour": slab(delta * 1e-4), "Temperature": slab(tw)}
        d.grids.append({"id": gid, "level": 0, "left": np.array([lo / N, 0, 0]), "right": np.array([hi / N, 1, 1]),
                        "dims": dims, "ghost": TR.NG, "fields": f})
    k = 2 * math.pi / N
    qs = np.arange(N) + 0.5 - 0.5 * N
    xt = (qs - a * np.sin(k * qs) / k + 0.5 * N) / N
    pos = np.stack([xt, np.full(N, 0.53), np.full(N, 0.47)], 1)
    left = pos[:, 0] < 0.5
    d.particles = {}
    for gid, sel in ((1, left), (2, ~left)):
        if sel.any():
            d.particles[gid] = {"pos": pos[sel], "type": [3] * int(sel.sum()), "id": list(np.flatnonzero(sel) + 1),
                                "ct": [-99999.0] * int(sel.sum())}
    return d


class Series:
    """A run directory: t1.enzo, the dumps, OutputLog and the runner's write-time record."""

    def __init__(self, tmp, dumps):
        os.makedirs(tmp, exist_ok=True)
        self.dir = tmp
        self.param = os.path.join(tmp, "t1.enzo")
        with open(self.param, "w") as f:
            for k, v in RUN_PARAMS.items():
                f.write(f"{k} = {v}\n")
        self.files, self.paths, rows = {}, [], []
        for i, d in enumerate(dumps):
            p, h5 = d.write(os.path.join(tmp, f"d{i}"))
            self.files.update(h5.files)
            self.paths.append(p)
            rows.append((os.path.relpath(p, tmp), int(d.params["InitialCycleNumber"])))
        with open(os.path.join(tmp, "OutputLog"), "w") as f:
            for rel, c in rows:
                f.write(f"DATASET WRITTEN {rel} {c} 1.0 0\n")
        self.record = RP.output_record(tmp, ATTEMPT, "a" * 64, self.param)

    def judge(self, record=None, attempt=ATTEMPT):
        from experiments.stg04_3d.t1 import collect
        return RP.judge(collect.strict_dump_paths(self.dir), TR.FakeH5(self.files), 1e-3, attempt, self.param,
                        self.record if record is None else record, MODE, E.read_params(self.param), ZC)


def series(at=3, **kw):
    return [pancake_dump(z, c, i, **(kw if i == at else {})) for i, (z, c) in enumerate(SCHEDULE)]


class HS19(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.n = 0

    def tearDown(self):
        self.tmp.cleanup()

    def run_dir(self):
        self.n += 1
        return os.path.join(self.tmp.name, f"run{self.n}")

    def test_the_analytic_pancake_passes(self):
        r = Series(self.run_dir(), series()).judge()
        self.assertTrue(r["verdict"], json.dumps(r, default=str)[:3000])
        an = r["analytic"]
        self.assertLess(an["worst"]["density"]["value"], 1e-3)          # the sampled mean is 1 to 2e-4
        self.assertLess(an["worst"]["mean"]["value"], 1e-3)
        self.assertLess(an["worst"]["temperature"]["value"], 1e-3)
        self.assertGreater(an["worst"]["sampling"]["value"], 0.005)     # centre and cell average differ at z = 2
        self.assertGreater(an["counts"]["unclamped"], 0)
        self.assertGreater(an["counts"]["clamped"], 0)                  # the outer cells at z = 2 sit at 1 K
        self.assertIn("not a T1 stage B record", r["provenance"]["kind"])
        for x in r["dumps"]:
            self.assertTrue(x["native"]["verdict"] and x["temperature"]["verdict"] and x["paths"]["verdict"], x)
            self.assertFalse(x["paths"]["chemistry"]["available"])

    def test_a_global_scale_error_fails(self):
        r = Series(self.run_dir(), series(rho_scale=1.05)).judge()
        self.assertFalse(r["verdict"])
        self.assertGreater(r["analytic"]["worst"]["mean"]["value"], 1e-3)

    def test_a_temperature_off_the_adiabat_fails(self):
        r = Series(self.run_dir(), series(t_scale=1.1)).judge()
        self.assertTrue(all(x["temperature"]["verdict"] for x in r["dumps"]))   # written and read agree
        self.assertFalse(r["analytic"]["verdict"])
        self.assertGreater(r["analytic"]["worst"]["temperature"]["value"], 0.05)

    def test_a_clamped_cell_not_at_the_minimum_fails(self):
        r = Series(self.run_dir(), series(at=4, written_unclamped=True)).judge()
        self.assertFalse(r["verdict"])
        self.assertFalse(r["dumps"][4]["temperature"]["verdict"])

    def test_enzo_temperature_disagreeing_or_not_asked_for(self):
        r = Series(self.run_dir(), series(written_scale=1 + 1e-4)).judge()
        self.assertFalse(r["dumps"][3]["temperature"]["verdict"])
        self.assertFalse(r["verdict"])
        r = Series(self.run_dir(), series(at=2, drop_output_temperature=True)).judge()
        self.assertFalse(r["dumps"][2]["temperature"]["verdict"])
        self.assertFalse(r["verdict"])

    def test_a_totals_preserving_swap_fails(self):
        s = Series(self.run_dir(), series())
        real = E.read_snapshot

        def swapped(*a, **k):
            snap = real(*a, **k)
            m = snap.gas["mass"]
            m[[0, 1280]] = m[[1280, 0]]                # the same total, two cells of other x exchanged
            return snap
        with mock.patch.object(E, "read_snapshot", swapped):
            r = s.judge()
        self.assertFalse(r["verdict"])
        self.assertFalse(r["dumps"][0]["native"]["verdict"])

    def test_a_missing_intermediate_output(self):
        r = Series(self.run_dir(), [d for i, d in enumerate(series()) if i != 2]).judge()
        self.assertFalse(r["verdict"])
        self.assertIn("the schedule asks for 5", r["series"]["why"])

    def test_a_reused_dataset_uuid(self):
        ds = [pancake_dump(z, c, i, dataset="same" if i in (1, 2) else None) for i, (z, c) in enumerate(SCHEDULE)]
        self.assertIn("reused", Series(self.run_dir(), ds).judge()["series"]["why"])

    def test_a_duplicate_cycle_in_distinct_paths(self):
        ds = [pancake_dump(z, 60 if i == 3 else c, i) for i, (z, c) in enumerate(SCHEDULE)]
        self.assertIn("strictly increasing", Series(self.run_dir(), ds).judge()["series"]["why"])

    def test_a_uniformly_substituted_series(self):
        s = Series(self.run_dir(), series())
        o = Series(self.run_dir(), [pancake_dump(z, c, i, dataset=f"other-{i}") for i, (z, c) in enumerate(SCHEDULE)])
        for mine, theirs in zip(s.paths, o.paths):         # every file replaced after the record was written
            for suffix in ("", ".hierarchy"):
                with open(theirs + suffix) as f, open(mine + suffix, "w") as g:
                    g.write(f.read())
        r = s.judge()
        self.assertFalse(r["verdict"])
        self.assertIn("is not the file recorded", r["series"]["why"])

    def test_another_attempt_or_no_record(self):
        s = Series(self.run_dir(), series())
        other = (dict(ATTEMPT[0], attempt_id="t1-attempt-y"), ATTEMPT[1])
        self.assertIn("another attempt", s.judge(attempt=other)["series"]["why"])
        self.assertIn("no write-time output record", s.judge(record={})["series"]["why"])

    def test_one_dump_is_not_a_series(self):
        self.assertFalse(Series(self.run_dir(), series()[:1]).judge()["verdict"])

    def test_the_test_provenance_cannot_authorize_a_production_reduction(self):
        floor, ident, test, raw = RP.provenance(1e-3, ATTEMPT, __file__, "u")
        with self.assertRaises(ValueError):
            F.from_t1_bytes(raw, hashlib.sha256(raw).hexdigest())
        with self.assertRaises(ValueError):
            F.load(F.Launch(hashlib.sha256(raw).hexdigest(), "f" * 64), raw, b"{}")
        with self.assertRaises(ValueError):                    # and production mode never lacks chemistry
            E.Mode(0, 1, True, production=True).check()

    def test_the_stage_refuses_an_unverified_leg(self):
        from experiments.stg04_3d.t1 import stages
        self.assertFalse(stages.reducer_pancake(False, None, [])["verdict"])


if __name__ == "__main__":
    unittest.main()
