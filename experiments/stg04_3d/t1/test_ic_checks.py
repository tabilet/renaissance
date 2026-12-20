"""stages.ic_checks wired end to end on a 16^3 box: a fake MUSIC writes ICs made by the separate
forward model in inputs/test_music_check, and a fake h5py reads them."""
import math
import os
import shutil
import struct
import tempfile
import unittest
from dataclasses import replace

import numpy as np

from experiments.stg04_3d.inputs import ic_pipeline as icp
from experiments.stg04_3d.inputs import music_check as mc
from experiments.stg04_3d.inputs import test_music_check as tm
from experiments.stg04_3d.t1 import problems, stages


class FakeH5:
    """h5py.File for files saved as .npy: f[name][...] gives the array."""

    class File:
        def __init__(self, path, mode="r"):
            self.a = np.load(path + ".npy")

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def __getitem__(self, key):
            return self.a

        @property
        def dtype(self):
            return self.a.dtype


def write_noise(path, noise):
    with open(path, "wb") as f:
        f.write(struct.pack("<3I", *noise.shape))
        noise.astype("<f8").tofile(f)


def write_log(path, log):
    with open(path, "w") as f:
        f.write("List of all configuration options:\n")
        for k, v in sorted(dict(log, **{"setup/no_shift": "yes"}).items()):
            f.write(f"{k:>28} = {v}\n")


def write_ics(ics, fields):
    os.makedirs(ics, exist_ok=True)
    for k, v in fields.items():
        np.save(os.path.join(ics, k + ".npy"), v)


class ICChecks(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d)
        self.cfg = replace(problems.ic64_config(), root_grid=tm.N)
        self.t = tm.synthetic_table()
        icp.write_camb_table(f"{self.d}/camb_z200.dat", self.t)
        self.noise = np.random.default_rng(3).standard_normal((tm.N,) * 3)
        self.conf = icp.music_config(self.cfg, f"{self.d}/camb_z200.dat", 0.81, f"{self.d}/ics")
        with open(f"{self.d}/music.conf", "w") as f:
            f.write(self.conf)
        self.log = self.music_log(self.conf)
        self.lin = tm.enzo_fields(self.noise, self.t, self.log)
        self.run = tm.enzo_fields(self.noise, self.t, self.log, lpt2=True)
        self.name = f"wnoise_{int(math.log2(tm.N)):04d}.bin"
        write_noise(f"{self.d}/{self.name}", self.noise)
        write_log(f"{self.d}/music.conf_log.txt", self.log)
        write_ics(f"{self.d}/ics", self.run)
        h = icp.clock.PLAN.H0 / 100.0
        kh, pk = mc.power_from_table(mc.read_table(f"{self.d}/camb_z200.dat"), h)
        self.out = {"sigma8": 0.81, "check_a": {"sigma8_z": mc.sigma_r(kh, pk),
                                                "k_h": kh.tolist(), "pk": pk.tolist()}}
        self.calls = []

    def music_log(self, conf):
        """What MUSIC's log would show for this configuration: its keys, and pnorm and vfact
        as the declared cosmology gives them."""
        log = dict(mc.declared_config(conf))
        exp = mc.expected_normalization(self.t, log)
        log.update({"cosmology/pnorm": repr(exp["pnorm"]), "cosmology/vfact": repr(exp["vfact"])})
        return log

    def music(self, noise=None, rc=0, fields=None, log=None):
        def execute(argv, cwd, logfile, timeout):
            self.calls.append((argv, cwd))
            with open(argv[1]) as f:
                conf = f.read()
            self.assertIn("use_2LPT = no", conf)
            self.assertIn(f"filename = {cwd}/ics", conf)
            write_noise(os.path.join(cwd, self.name), self.noise if noise is None else noise)
            write_log(argv[1] + "_log.txt", log or self.music_log(conf))
            write_ics(os.path.join(cwd, "ics"), self.lin if fields is None else fields)
            return {"returncode": rc, "timed_out": False}
        return execute

    def test_all_pass_and_the_2lpt_term_is_reported(self):
        r = stages.ic_checks(self.d, self.out, self.cfg, FakeH5, execute=self.music())
        self.assertTrue(r["verdict"], r)
        self.assertEqual(len(r["b_2lpt"]["fields"]["fields"]), 10)
        self.assertEqual(len(r["b_linear"]["fields"]["fields"]), 10)
        for part in ("declared", "normalization", "precision"):
            self.assertTrue(r["b_2lpt"][part]["verdict"] and r["b_linear"][part]["verdict"], part)
        self.assertEqual(self.calls[0][1], os.path.join(self.d, "linear"))
        self.assertTrue(all(v > 0 for v in r["second_order_share"].values()))

    def test_a_different_noise_in_the_linear_run_fails(self):
        other = np.random.default_rng(4).standard_normal((tm.N,) * 3)
        r = stages.ic_checks(self.d, self.out, self.cfg, FakeH5, execute=self.music(noise=other))
        self.assertFalse(r["verdict"])
        self.assertIn("white noise differs", r["b_linear"]["why"])
        self.assertTrue(r["a"]["verdict"] and r["b_2lpt"]["verdict"])

    def test_a_failed_linear_run_fails(self):
        r = stages.ic_checks(self.d, self.out, self.cfg, FakeH5, execute=self.music(rc=1))
        self.assertFalse(r["verdict"])
        self.assertIn("failed", r["b_linear"]["why"])

    def test_linear_fields_that_carry_a_2lpt_term_fail(self):
        r = stages.ic_checks(self.d, self.out, self.cfg, FakeH5,
                             execute=self.music(fields=self.run))
        self.assertFalse(r["b_linear"]["verdict"])
        self.assertTrue(r["b_linear"]["fields"]["fields"]["GridDensity"]["ok"])

    def test_the_run_must_carry_the_2lpt_term(self):
        write_ics(f"{self.d}/ics", self.lin)
        r = stages.ic_checks(self.d, self.out, self.cfg, FakeH5, execute=self.music())
        self.assertFalse(r["b_2lpt"]["verdict"])
        self.assertFalse(r["b_2lpt"]["fields"]["fields"]["ParticleVelocities_x"]["ok"])

    def test_an_echo_that_differs_from_the_configuration_fails(self):
        bad = dict(self.log, **{"cosmology/vfact": repr(float(self.log["cosmology/vfact"]) * 1.01)})
        write_log(f"{self.d}/music.conf_log.txt", bad)
        r = stages.ic_checks(self.d, self.out, self.cfg, FakeH5, execute=self.music())
        self.assertFalse(r["b_2lpt"]["normalization"]["verdict"])
        bad = dict(self.log, **{"setup/zstart": "199"})
        write_log(f"{self.d}/music.conf_log.txt", bad)
        shutil.rmtree(f"{self.d}/linear")
        r = stages.ic_checks(self.d, self.out, self.cfg, FakeH5, execute=self.music())
        self.assertFalse(r["b_2lpt"]["declared"]["verdict"])

    def test_single_precision_files_fail(self):
        write_ics(f"{self.d}/ics", {k: v.astype(np.float32) for k, v in self.run.items()})
        r = stages.ic_checks(self.d, self.out, self.cfg, FakeH5, execute=self.music())
        self.assertFalse(r["b_2lpt"]["precision"]["verdict"])

    def test_a_wrong_camb_spectrum_fails_check_a(self):
        self.out["check_a"]["pk"] = [p * 1.02 for p in self.out["check_a"]["pk"]]
        r = stages.ic_checks(self.d, self.out, self.cfg, FakeH5, execute=self.music())
        self.assertFalse(r["a"]["verdict"])
        self.assertFalse(r["verdict"])

    def test_missing_camb_data_and_log_are_failures_with_a_reason(self):
        os.remove(f"{self.d}/music.conf_log.txt")
        r = stages.ic_checks(self.d, {"sigma8": 0.81}, self.cfg, FakeH5, execute=self.music())
        self.assertFalse(r["a"]["verdict"])
        self.assertIn("could not check", r["a"]["why"])
        self.assertIn("could not check", r["b_2lpt"]["why"])
        self.assertTrue(r["b_linear"]["verdict"])
        self.assertFalse(r["verdict"])


if __name__ == "__main__":
    unittest.main()
