"""The IC pipeline on stand-ins: CAMB's parameters and outputs through a fake `camb` module, the
13-column table MUSIC v2 reads, MUSIC's configuration, Enzo's velocity unit and the boost
applied once, and MUSIC's stored white noise read back."""
import math
import os
import struct
import tempfile
import types
import unittest

import numpy as np

from experiments.stg04_3d.common import clock
from experiments.stg04_3d.inputs import ic_pipeline as icp
from experiments.stg04_3d.inputs import streaming
from experiments.stg04_3d.params import generator as g


def fake_camb(version="2.0.5", kmax=1300.0):
    calls = {}

    class Init:
        def set_params(self, **kw):
            calls["init"] = kw

    class Reion:
        Reionization = True

    class Params:
        def __init__(self):
            self.InitPower, self.Reion = Init(), Reion()

        def set_cosmology(self, **kw):
            calls["cosmo"] = kw

        def set_matter_power(self, redshifts, kmax):
            calls["power"] = (redshifts, kmax)

    class Results:
        def get_matter_transfer_data(self):
            k = np.geomspace(1e-4, kmax, 50)
            data = np.ones((13, 50, 2))
            data[0] = k[:, None]
            return types.SimpleNamespace(transfer_data=data, transfer_z=np.array([200.0, 0.0]))

        def get_sigma8_0(self):
            return 0.8102

        transfer_redshifts = np.array([200.0, 0.0])

        def get_sigma8(self):
            return np.array([0.0041, 0.8102])

        def get_matter_power_interpolator(self, **kw):
            calls["pk_interp"] = kw
            return types.SimpleNamespace(P=lambda z, k: np.full_like(np.asarray(k, float), 1e-3))

        def get_background_redshift_evolution(self, z, names, format):
            return {"x_e": np.array([0.01]), "T_b": np.array([520.0])}

    m = types.SimpleNamespace(CAMBparams=Params, get_results=lambda p: Results(), __version__=version)
    return m, calls


class Camb(unittest.TestCase):
    def test_parameters_and_outputs(self):
        camb, calls = fake_camb()
        out = icp.camb_outputs(camb)
        self.assertEqual(calls["init"], {"As": 2.10e-9, "ns": 0.965, "pivot_scalar": 0.05})
        self.assertEqual(calls["cosmo"]["ombh2"], clock.PLAN.ombh2)
        self.assertEqual(calls["cosmo"]["YHe"], 0.245)
        self.assertEqual(calls["power"][0], [200.0, 0.0])
        self.assertGreaterEqual(calls["power"][1], 1200 * 0.674)
        self.assertEqual(out["table"].shape, (50, 13))
        self.assertEqual((out["sigma8"], out["x_e"], out["T_gas"]), (0.8102, 0.01, 520.0))
        self.assertEqual(out["check_a"]["sigma8_z"], 0.0041)              # CAMB's, at z = 200
        self.assertEqual(calls["pk_interp"]["nonlinear"], False)
        self.assertEqual(len(out["check_a"]["pk"]), 50)

    def test_refusals(self):
        with self.assertRaises(ValueError):
            icp.camb_outputs(fake_camb(version="1.5.0")[0])
        with self.assertRaises(ValueError):
            icp.camb_outputs(fake_camb(kmax=800.0)[0])

    def test_table_file(self):
        with tempfile.TemporaryDirectory() as d:
            t = np.column_stack([np.geomspace(1e-4, 2e3, 5)] + [np.ones(5)] * 12)
            icp.write_camb_table(os.path.join(d, "t.dat"), t)
            back = np.loadtxt(os.path.join(d, "t.dat"))
            self.assertTrue(np.allclose(back, t, rtol=1e-9))
            with self.assertRaises(ValueError):
                icp.write_camb_table(os.path.join(d, "u.dat"), t[::-1])
            with self.assertRaises(ValueError):
                icp.write_camb_table(os.path.join(d, "u.dat"), t[:, :7])


class Music(unittest.TestCase):
    def test_config(self):
        cfg = g.VARIANTS["T2"]
        text = icp.music_config(cfg, "/x/camb.dat", 0.8102, "/x/ics")
        for line in ("boxlength = 0.5", "zstart = 200", "levelmin = 7", "levelmax = 7",
                     "baryons = yes", "use_2LPT = yes", "transfer = camb_file",
                     "transfer_file = /x/camb.dat", f"seed[7] = {cfg.seed}", "disk_cached = yes",
                     "format = enzo", "sigma_8 = 0.810200", "nspec = 0.965"):
            self.assertIn(line + "\n", text)
        self.assertNotIn("ztarget", text)        # sigma_8 is normalized at z = 0
        with self.assertRaises(ValueError):
            icp.music_config(cfg, "/x/camb.dat", "@IC_SIGMA8_FROM_CAMB@", "/x/ics")


class Boost(unittest.TestCase):
    def test_velocity_unit_and_boost(self):
        u = icp.velocity_unit_kms(1.0, 0.31347, 200.0)
        self.assertAlmostEqual(u, 122.475 * math.sqrt(0.31347 * 201), 9)
        cfg = g.VARIANTS["T2"]
        dv = icp.boost_code_units(cfg)
        self.assertAlmostEqual(dv * icp.velocity_unit_kms(0.5, 0.31347, 200), streaming.v_bc(200), 9)

    def test_apply_once(self):
        store = {"GridVelocities_x": np.zeros((2, 2, 2))}

        class DS:
            def __init__(self, name):
                self.name, self.attrs = name, {}

            def __getitem__(self, s):
                return store[self.name]

            def __setitem__(self, s, v):
                store[self.name] = np.asarray(v)

        dsets = {"GridVelocities_x": DS("GridVelocities_x")}

        class File:
            def __init__(self, path, mode):
                assert mode == "r+"

            def __enter__(self):
                return dsets

            def __exit__(self, *a):
                return False

        h5 = types.SimpleNamespace(File=File)
        r = icp.apply_boost(h5, "f", 0.01)
        self.assertAlmostEqual(r["mean_after"] - r["mean_before"], 0.01)
        with self.assertRaises(ValueError):
            icp.apply_boost(h5, "f", 0.01)
        with self.assertRaises(ValueError):
            icp.apply_boost(h5, "f", -1.0)


class Noise(unittest.TestCase):
    def test_read_back_both_precisions(self):
        with tempfile.TemporaryDirectory() as d:
            for dt in ("<f4", "<f8"):
                a = np.arange(27, dtype=dt).reshape(3, 3, 3)
                p = os.path.join(d, f"wnoise{dt[-1]}.bin")
                with open(p, "wb") as f:
                    f.write(struct.pack("<3I", 3, 3, 3))
                    f.write(a.tobytes())
                self.assertTrue(np.array_equal(icp.read_wnoise(p), a.astype(float)))
            with open(os.path.join(d, "bad.bin"), "wb") as f:
                f.write(struct.pack("<3I", 3, 3, 3) + b"\0" * 10)
            with self.assertRaises(ValueError):
                icp.read_wnoise(os.path.join(d, "bad.bin"))


if __name__ == "__main__":
    unittest.main()
