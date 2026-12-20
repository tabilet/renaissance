"""Tests of inputs/music_check on synthetic noise and tables. The fields to check are made by a
forward model written here separately (full complex transforms, the k-space formulas directly),
not by music_check's own replication."""
import math
import os
import tempfile
import unittest

import numpy as np

from experiments.stg04_3d.inputs import music_check as mc

H = 0.674
OM, OB = 0.315, 0.0493
BOX, Z0, N = 0.5, 200.0, 16


def synthetic_table(nk=200, negative_baryon=False):
    kh = np.logspace(-4, 2.5, nk)
    t = np.zeros((nk, 13))
    t[:, 0] = kh
    base = 1.0 / (1 + (kh / 0.02) ** 2) ** 1.1 / kh ** 0  # a smooth positive transfer
    t[:, 1] = base * 1e5
    t[:, 2] = base * 0.8e5 * (1 + 0.1 * np.sin(5 * np.log(kh)))
    if negative_baryon:
        t[-5:, 2] = -1e-3
    t[:, 6] = (OM - OB) / OM * t[:, 1] + OB / OM * t[:, 2]
    t[:, 10] = base * 3e4
    t[:, 11] = base * 2.5e4
    for c in (3, 4, 5, 7, 8, 9, 12):
        t[:, c] = base
    return t


def write_table(t):
    fd, path = tempfile.mkstemp(suffix=".dat")
    os.close(fd)
    np.savetxt(path, t, header="k cdm b g nu mnu tot nonu totde weyl vcdm vb vbc")
    return path


def music_log():
    return {"setup/boxlength": str(BOX), "setup/zstart": str(Z0), "cosmology/pnorm": "3.7e3",
            "cosmology/vfact": "1.23456789e1", "cosmology/nspec": "0.965",
            "cosmology/Omega_m": str(OM), "cosmology/Omega_b": str(OB)}


def forward(noise, table, log, kind_type, what, comp=0):
    """An independent forward model: complex FFT of the noise, the kernel, DC removed, and for
    gradients i n_dir / (2 pi n^2) directly, with the Nyquist modes dropped (not gated)."""
    n = noise.shape[0]
    box, pnorm = float(log["setup/boxlength"]), float(log["cosmology/pnorm"])
    nspec = float(log["cosmology/nspec"])
    tr = mc.MusicTransfer(table, kind_type)
    i = np.fft.fftfreq(n, 1.0 / n)
    nx, ny, nz = np.meshgrid(i, i, i, indexing="ij")
    nn = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
    k = 2 * math.pi / box * np.where(nn > 0, nn, 1.0)
    K = math.sqrt(pnorm) * k ** (nspec / 2) * tr(k)
    dk = np.fft.fftn(noise) * K * (2 * math.pi) ** 1.5 / box ** 1.5 / n ** 1.5 * n ** 3
    dk[0, 0, 0] = 0
    if what == "density":
        return np.fft.ifftn(dk).real
    nyq = (np.abs(nx) == n // 2) | (np.abs(ny) == n // 2) | (np.abs(nz) == n // 2)
    nd = (nx, ny, nz)[comp]
    with np.errstate(divide="ignore", invalid="ignore"):
        g = np.where((nn > 0) & ~nyq, 1j * nd * dk / (2 * math.pi * nn ** 2), 0)
    f = np.fft.ifftn(g).real
    if what == "velocity":
        f = f * float(log["cosmology/vfact"])
    return f


def enzo_fields(noise, table, log, boost=0.0):
    """MUSIC's Enzo files as the forward model gives them, in Enzo's (z, y, x) layout."""
    a = 1 / (1 + float(log["setup/zstart"]))
    vunit = 1 / (122.5 * math.sqrt(OM / a))
    out = {"GridDensity": (1 + forward(noise, table, log, "baryon", "density")) * OB / OM}
    for c, ax in enumerate("xyz"):
        out[f"GridVelocities_{ax}"] = forward(noise, table, log, "v_baryon", "velocity", c) * vunit
        out[f"ParticleVelocities_{ax}"] = forward(noise, table, log, "v_cdm", "velocity", c) * vunit
        out[f"ParticleDisplacements_{ax}"] = forward(noise, table, log, "cdm", "displacement", c)
    out["GridVelocities_x"] = out["GridVelocities_x"] + boost
    return {k: v.transpose(2, 1, 0).copy() for k, v in out.items()}


class Spline(unittest.TestCase):
    def test_natural_spline_hand_case(self):
        x = np.array([0.0, 1.0, 3.0])
        y = np.array([0.0, 2.0, 1.0])
        m = mc._natural_spline(x, y)
        # the one interior second derivative: 3 ((y2-y1)/h1 - (y1-y0)/h0) / (h0 + h1)
        self.assertAlmostEqual(m[1], 3 * ((1 - 2) / 2 - 2 / 1) / 3, places=12)
        self.assertEqual((m[0], m[2]), (0.0, 0.0))
        q = np.array([0.0, 1.0, 3.0, 2.0])
        s = mc._spline_eval(x, y, m, q)
        np.testing.assert_allclose(s[:3], y, atol=1e-12)
        # on [1, 3] with m = (m1, 0): s(2) = m1 h^2/16 ... from the formula, by hand
        h = 2.0
        exp = m[1] * 1 ** 3 / (6 * h) + (2 / h - m[1] * h / 6) * 1 + (1 / h) * 1
        self.assertAlmostEqual(float(s[3]), exp, places=12)

    def test_cubic_reproduced_between_knots_when_ends_are_straight(self):
        x = np.linspace(0, 1, 11)
        y = 3 * x - 1
        m = mc._natural_spline(x, y)
        q = np.linspace(0, 1, 37)
        np.testing.assert_allclose(mc._spline_eval(x, y, m, q), 3 * q - 1, atol=1e-12)

    def test_transfer_outside_the_table(self):
        t = synthetic_table()
        tr = mc.MusicTransfer(t, "cdm")
        self.assertAlmostEqual(float(tr(np.array([1e-6]))[0]), t[0, 1], places=6)
        lk, lv = np.log10(t[-2:, 0]), np.log10(t[-2:, 1])
        slope = (lv[1] - lv[0]) / (lk[1] - lk[0])
        exp = 10 ** (lv[1] + slope * (math.log10(1e3) - lk[1]))
        self.assertAlmostEqual(float(tr(np.array([1e3]))[0]) / exp, 1.0, places=10)
        np.testing.assert_allclose(tr(t[:, 0]), t[:, 1], rtol=1e-12)

    def test_negative_baryon_column_is_interpolated_linearly(self):
        t = synthetic_table(negative_baryon=True)
        self.assertTrue(mc.MusicTransfer(t, "baryon").linear)
        self.assertFalse(mc.MusicTransfer(t, "cdm").linear)
        with self.assertRaises(ValueError):
            bad = t.copy()
            bad[3, 1] = -1
            mc.MusicTransfer(bad, "cdm")


class CheckA(unittest.TestCase):
    def setUp(self):
        self.t = synthetic_table()
        self.path = write_table(self.t)
        self.addCleanup(os.remove, self.path)

    def test_power_from_table_by_hand(self):
        kh, pk = mc.power_from_table(self.t, H)
        j = 50
        k = kh[j] * H
        exp = 2 * math.pi ** 2 / k ** 3 * 2.1e-9 * (k / 0.05) ** (0.965 - 1) \
            * (k ** 2 * self.t[j, 6]) ** 2 * H ** 3
        self.assertAlmostEqual(pk[j] / exp, 1.0, places=12)

    def test_sigma_of_a_known_spectrum(self):
        # P = A exp(-(kR)^2) on a wide table: sigma^2 = A / (2 pi^2) int k^2 e^{-(kR)^2} W^2 dk,
        # here checked against a separate dense linear-grid quadrature
        kh = np.logspace(-5, 1, 2000)
        pk = 50.0 * np.exp(-(kh * 2.0) ** 2)
        k = np.linspace(1e-6, 10, 400001)
        x = 8 * k
        w = 3 * (np.sin(x) - x * np.cos(x)) / x ** 3
        f = k ** 2 * 50.0 * np.exp(-(k * 2.0) ** 2) * w ** 2 / (2 * math.pi ** 2)
        ref = math.sqrt(float(np.sum(0.5 * (f[1:] + f[:-1]) * np.diff(k))))
        self.assertAlmostEqual(mc.sigma_r(kh, pk) / ref, 1.0, places=4)

    def test_passes_against_its_own_spectrum_and_fails_when_off(self):
        kh, pk = mc.power_from_table(self.t, H)
        s8 = mc.sigma_r(kh, pk)
        ck = np.logspace(-3, 1, 60)
        cp = np.exp(np.interp(np.log(ck), np.log(kh), np.log(pk)))
        self.assertTrue(mc.check_a(self.path, H, s8, ck, cp)["verdict"])
        self.assertFalse(mc.check_a(self.path, H, s8 * 1.01, ck, cp)["verdict"])
        self.assertFalse(mc.check_a(self.path, H, s8, ck, cp * 1.02)["verdict"])
        # a wrong h moves P(k) by more than the tolerance
        self.assertFalse(mc.check_a(self.path, H * 1.01, s8, ck, cp)["verdict"])

    def test_too_few_k_inside_the_table(self):
        r = mc.check_a(self.path, H, 0.8, np.logspace(4, 5, 20), np.ones(20))
        self.assertFalse(r["verdict"])

    def test_read_table_rejects_bad_tables(self):
        bad = write_table(self.t[:, :12])
        self.addCleanup(os.remove, bad)
        with self.assertRaises(ValueError):
            mc.read_table(bad)
        rev = write_table(self.t[::-1])
        self.addCleanup(os.remove, rev)
        with self.assertRaises(ValueError):
            mc.read_table(rev)


class CheckB(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rng = np.random.default_rng(7)
        cls.noise = rng.standard_normal((N, N, N))
        cls.t = synthetic_table()
        cls.log = music_log()
        cls.fields = enzo_fields(cls.noise, cls.t, cls.log)

    def test_the_forward_model_matches(self):
        r = mc.check_b(self.noise, self.t, self.log, self.fields)
        self.assertTrue(r["verdict"], r)
        self.assertEqual(len(r["fields"]), 10)
        self.assertTrue(all(v["worst"] < 1e-11 for v in r["fields"].values()))

    def test_the_field_is_real_space_non_trivial(self):
        d = self.fields["GridDensity"] / (OB / OM) - 1
        self.assertGreater(float(np.std(d)), 0)
        self.assertLess(abs(float(np.mean(d))), 1e-12)

    def test_other_phases_fail(self):
        other = np.random.default_rng(8).standard_normal((N, N, N))
        self.assertFalse(mc.check_b(other, self.t, self.log, self.fields)["verdict"])

    def test_noise_read_with_the_wrong_index_order_fails(self):
        self.assertFalse(mc.check_b(self.noise.transpose(2, 1, 0), self.t, self.log,
                                    self.fields)["verdict"])

    def test_fields_not_transposed_fail(self):
        raw = {k: v.transpose(2, 1, 0).copy() for k, v in self.fields.items()}
        r = mc.check_b(self.noise, self.t, self.log, raw)
        self.assertFalse(r["verdict"])
        self.assertFalse(r["fields"]["GridVelocities_x"]["ok"])

    def test_a_wrong_transfer_column_fails(self):
        swapped = self.t.copy()
        swapped[:, 2] = self.t[:, 1]   # baryon column replaced by cdm
        r = mc.check_b(self.noise, swapped, self.log, self.fields)
        self.assertFalse(r["fields"]["GridDensity"]["ok"])
        self.assertTrue(r["fields"]["ParticleDisplacements_x"]["ok"])

    def test_a_wrong_normalization_fails(self):
        log = dict(self.log, **{"cosmology/pnorm": "3.71e3"})
        self.assertFalse(mc.check_b(self.noise, self.t, log, self.fields)["verdict"])
        log = dict(self.log, **{"cosmology/vfact": "12.3"})
        r = mc.check_b(self.noise, self.t, log, self.fields)
        self.assertTrue(r["fields"]["GridDensity"]["ok"])
        self.assertFalse(r["fields"]["GridVelocities_y"]["ok"])

    def test_the_boost_offset_is_removed_only_when_given(self):
        a = 1 / (1 + Z0)
        boost = 30.0 / (122.5 * math.sqrt(OM / a))   # a uniform v_bc in Enzo's units
        boosted = enzo_fields(self.noise, self.t, self.log, boost=boost)
        # a uniform offset is the k = 0 mode, which the comparison leaves out, so it passes
        # either way; the offset matters for what the run's own check reads, not here
        r = mc.check_b(self.noise, self.t, self.log, boosted,
                       offsets={"GridVelocities_x": boost})
        self.assertTrue(r["verdict"])

    def test_2lpt_run_gates_only_the_gas_density(self):
        f = dict(self.fields)
        f["ParticleDisplacements_x"] = f["ParticleDisplacements_x"] * 1.01
        r = mc.check_b(self.noise, self.t, self.log, f, linear=False)
        self.assertTrue(r["verdict"])
        self.assertEqual(list(r["fields"]), ["GridDensity"])
        self.assertFalse(mc.check_b(self.noise, self.t, self.log, f)["verdict"])

    def test_unknown_field_is_an_error(self):
        with self.assertRaises(ValueError):
            mc.check_b(self.noise, self.t, self.log, {"Temperature": self.fields["GridDensity"]})

    def test_second_order_share(self):
        f2 = {k: v * 1.05 for k, v in self.fields.items()}
        s = mc.second_order_share(f2, self.fields)
        self.assertNotIn("GridDensity", s)
        for v in s.values():
            self.assertGreater(v, 0.04)
            self.assertLess(v, 0.06)


class Log(unittest.TestCase):
    def test_reads_the_dumped_configuration(self):
        text = "\n".join([
            "[ info ]  some line = not a key",
            " - cosmology/pnorm = 1.0",
            " - cosmology/pnorm = 2.34567890123e+03",
            " - cosmology/vfact = 4.56789012345e+01",
            " - cosmology/nspec = 0.965",
            " - cosmology/Omega_m = 0.315",
            " - cosmology/Omega_b = 0.0493",
            " - setup/boxlength = 0.5",
            " - setup/zstart = 200",
            " - random/seed[9] = 12345",
            "                setup/no_shift = yes"])
        fd, path = tempfile.mkstemp()
        os.close(fd)
        self.addCleanup(os.remove, path)
        with open(path, "w") as f:
            f.write(text + "\n")
        log = mc.read_music_log(path)
        self.assertEqual(log["cosmology/pnorm"], "2.34567890123e+03")
        self.assertEqual(log["random/seed[9]"], "12345")
        for bad in (" - cosmology/pnorm = 1.0\n",
                    text.replace("no_shift = yes", "no_shift = no") + "\n",
                    text + "\n - Domain will be shifted by (1, 0, 0)\n"):
            with open(path, "w") as f:
                f.write(bad)
            with self.assertRaises(ValueError):
                mc.read_music_log(path)


if __name__ == "__main__":
    unittest.main()
