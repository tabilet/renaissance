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
            "cosmology/Omega_m": str(OM), "cosmology/Omega_b": str(OB), "poisson/grad_order": "6"}


def _freq(n):
    i = np.fft.fftfreq(n, 1.0 / n)
    return np.meshgrid(i, i, i, indexing="ij")


def _poisson(f):
    """An inverse Laplacian with full complex transforms: f_k / (2 pi n)^2, k = 0 removed."""
    nx, ny, nz = _freq(f.shape[0])
    k2 = (2 * math.pi) ** 2 * (nx ** 2 + ny ** 2 + nz ** 2)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.fft.ifftn(np.where(k2 > 0, np.fft.fftn(f) / k2, 0)).real


def _grad(u, comp):
    n = u.shape[0]
    nd = _freq(n)[comp]
    gk = np.where(np.abs(nd) == n // 2, 0, 2j * math.pi * nd * np.fft.fftn(u))
    return np.fft.ifftn(gk).real


def _source_2lpt(u):
    """MUSIC's order-4/6 stencil written out on a periodically padded array, by slicing."""
    n = u.shape[0]
    P = np.pad(u, 4, mode="wrap")

    def at(dx=0, dy=0, dz=0):
        return P[4 + dx:4 + dx + n, 4 + dy:4 + dy + n, 4 + dz:4 + dz + n]
    h = n * n / 144.0

    def axis(d):
        v = lambda m: at(**{("dx", "dy", "dz")[d]: m})
        return (v(-4) + v(4) - 16 * (v(-3) + v(3)) + 64 * (v(-2) + v(2)) + 16 * (v(-1) + v(1))
                - 130 * v(0)) * h

    def mixed(a, b):
        def q(x, y):
            kw = {("dx", "dy", "dz")[a]: x, ("dx", "dy", "dz")[b]: y}
            return at(**kw)
        c11 = q(-1, -1) - q(-1, 1) - q(1, -1) + q(1, 1)
        c21 = q(-2, -1) - q(2, -1) - q(-2, 1) + q(2, 1) + q(-1, -2) - q(-1, 2) - q(1, -2) + q(1, 2)
        c22 = q(-2, -2) - q(-2, 2) - q(2, -2) + q(2, 2)
        return (64 * c11 - 8 * c21 + c22) * h
    d00, d11, d22 = axis(0), axis(1), axis(2)
    d01, d02, d12 = mixed(0, 1), mixed(0, 2), mixed(1, 2)
    s = d00 * d11 - d01 ** 2 + d00 * d22 - d02 ** 2 + d11 * d22 - d12 ** 2
    return s - s.mean()


def forward(noise, table, log, kind_type, what, comp=0, lpt2=False):
    """An independent forward model: complex FFT of the noise, the kernel, DC removed; for
    gradients the potential and its gradient by full complex transforms, the Nyquist index
    along the gradient dropped; with lpt2 the 2LPT term added to the potential."""
    n = noise.shape[0]
    box, pnorm = float(log["setup/boxlength"]), float(log["cosmology/pnorm"])
    nspec = float(log["cosmology/nspec"])
    tr = mc.MusicTransfer(table, kind_type)
    nx, ny, nz = _freq(n)
    nn = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
    k = 2 * math.pi / box * np.where(nn > 0, nn, 1.0)
    K = math.sqrt(pnorm) * k ** (nspec / 2) * tr(k)
    dk = np.fft.fftn(noise) * K * (2 * math.pi) ** 1.5 / box ** 1.5 / n ** 1.5 * n ** 3
    dk[0, 0, 0] = 0
    f = np.fft.ifftn(dk).real
    if what == "density":
        return f
    u = _poisson(f)
    if lpt2:
        u = u + (6 / 7 if what == "velocity" else 3 / 7) * _poisson(_source_2lpt(u))
    g = _grad(u, comp)
    if what == "velocity":
        g = g * float(log["cosmology/vfact"])
    return g


def enzo_fields(noise, table, log, boost=0.0, lpt2=False):
    """MUSIC's Enzo files as the forward model gives them, in Enzo's (z, y, x) layout."""
    a = 1 / (1 + float(log["setup/zstart"]))
    om, ob = float(log["cosmology/Omega_m"]), float(log["cosmology/Omega_b"])
    vunit = 1 / (122.5 * math.sqrt(om / a))
    out = {"GridDensity": (1 + forward(noise, table, log, "baryon", "density")) * ob / om}
    for c, ax in enumerate("xyz"):
        out[f"GridVelocities_{ax}"] = forward(noise, table, log, "v_baryon", "velocity", c,
                                              lpt2) * vunit
        out[f"ParticleVelocities_{ax}"] = forward(noise, table, log, "v_cdm", "velocity", c,
                                                  lpt2) * vunit
        out[f"ParticleDisplacements_{ax}"] = forward(noise, table, log, "cdm", "displacement", c,
                                                     lpt2)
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

    def test_means_are_gated(self):
        a = 1 / (1 + Z0)
        boost = 30.0 / (122.5 * math.sqrt(OM / a))   # a uniform v_bc in Enzo's units
        boosted = enzo_fields(self.noise, self.t, self.log, boost=boost)
        r = mc.check_b(self.noise, self.t, self.log, boosted)
        self.assertFalse(r["fields"]["GridVelocities_x"]["mean_ok"])
        self.assertTrue(mc.check_b(self.noise, self.t, self.log, boosted,
                                   offsets={"GridVelocities_x": boost})["verdict"])
        # a gas density whose mean is off, read with matching factors, fails on its mean
        f = dict(self.fields, GridDensity=self.fields["GridDensity"] * 1.001)
        r = mc.check_b(self.noise, self.t, self.log, f)
        self.assertFalse(r["fields"]["GridDensity"]["mean_ok"])
        # and the mean is held to the declared cosmology, not to the log's echo
        r = mc.check_b(self.noise, self.t, self.log, self.fields,
                       declared={"Omega_m": OM, "Omega_b": OB * 1.001})
        self.assertFalse(r["fields"]["GridDensity"]["ok"])
        self.assertTrue(mc.check_b(self.noise, self.t, self.log, self.fields,
                                   declared={"Omega_m": OM, "Omega_b": OB})["verdict"])

    def test_the_2lpt_branch_is_gated_field_by_field(self):
        f2 = enzo_fields(self.noise, self.t, self.log, lpt2=True)
        r = mc.check_b(self.noise, self.t, self.log, f2, linear=False)
        self.assertTrue(r["verdict"], r)
        self.assertEqual(len(r["fields"]), 10)
        # the 2LPT fields are not the linear ones, and each branch fails on the other's fields
        share = mc.second_order_share(f2, self.fields)
        self.assertTrue(all(v > 1e-6 for v in share.values()), share)
        self.assertFalse(mc.check_b(self.noise, self.t, self.log, f2, linear=True)["verdict"])
        r = mc.check_b(self.noise, self.t, self.log, self.fields, linear=False)
        self.assertFalse(r["verdict"])
        self.assertTrue(r["fields"]["GridDensity"]["ok"])      # written before the 2LPT term
        # a 2LPT term with the wrong coefficient fails
        bad = dict(f2)
        lin = self.fields["ParticleVelocities_y"]
        bad["ParticleVelocities_y"] = lin + (f2["ParticleVelocities_y"] - lin) * 0.5
        self.assertFalse(mc.check_b(self.noise, self.t, self.log, bad,
                                    linear=False)["fields"]["ParticleVelocities_y"]["ok"])

    def test_the_2lpt_source_by_hand(self):
        # u = cos(2 pi x) cos(2 pi y): with exact derivatives the source is
        # (2pi)^4 [cos^2 x cos^2 y - sin^2 x sin^2 y], mean removed; the stencil is 8th order
        n = 32
        x = (np.arange(n) + 0.5) / n
        X, Y, Z = np.meshgrid(x, x, x, indexing="ij")
        u = np.cos(2 * math.pi * X) * np.cos(2 * math.pi * Y)
        exact = (2 * math.pi) ** 4 * (np.cos(2 * math.pi * X) ** 2 * np.cos(2 * math.pi * Y) ** 2
                                      - np.sin(2 * math.pi * X) ** 2 * np.sin(2 * math.pi * Y) ** 2)
        exact -= exact.mean()
        s = mc.music_2lpt_source(u, 6)
        np.testing.assert_allclose(s, _source_2lpt(u), rtol=0, atol=1e-9 * np.abs(s).max())
        self.assertLess(float(np.abs(s - exact).max() / np.abs(exact).max()), 1e-3)
        with self.assertRaises(ValueError):
            mc.music_2lpt_source(u, 3)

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


class Declared(unittest.TestCase):
    CONF = "[setup]\nboxlength = 0.5\nzstart = 200\nuse_2LPT = yes\n[cosmology]\nOmega_m = 0.315000\n" \
           "Omega_b = 0.049300\nH0 = 67.4000\nsigma_8 = 0.810000\nnspec = 0.965\n" \
           "transfer = camb_file\n[poisson]\ngrad_order = 6\n"

    def test_log_against_the_configuration(self):
        log = {"setup/boxlength": "0.5", "setup/zstart": "200", "setup/use_2LPT": "yes",
               "cosmology/Omega_m": "0.315", "cosmology/Omega_b": "0.0493", "cosmology/H0": "67.4",
               "cosmology/sigma_8": "0.81", "cosmology/nspec": "0.965",
               "cosmology/transfer": "camb_file", "poisson/grad_order": "6"}
        self.assertTrue(mc.check_declared(log, self.CONF)["verdict"])
        r = mc.check_declared(dict(log, **{"setup/use_2LPT": "no"}), self.CONF)
        self.assertFalse(r["verdict"])
        self.assertEqual(list(r["differs"]), ["setup/use_2LPT"])
        log.pop("cosmology/sigma_8")
        self.assertFalse(mc.check_declared(log, self.CONF)["verdict"])

    def test_growth_by_hand(self):
        D, f = mc.lcdm_growth(0.25, 1.0)              # Einstein-de Sitter: D = a, f = 1
        self.assertAlmostEqual(D, 0.25, places=12)
        self.assertAlmostEqual(f, 1.0, places=10)
        D, f = mc.lcdm_growth(1.0, 0.3)
        self.assertAlmostEqual(D, 1.0, places=12)
        self.assertAlmostEqual(f, 0.3 ** 0.55, delta=0.01)     # Linder's f ~ Omega_m^0.55
        D, _ = mc.lcdm_growth(1 / 201, 0.3)
        self.assertAlmostEqual(D * 0.779 * 201, 1.0, delta=0.01)   # Carroll et al.'s g(0)

    def test_normalization_against_the_log(self):
        t = synthetic_table()
        exp = mc.expected_normalization(t, mc.declared_config(self.CONF))
        # sigma_8 enters squared, the growth factor squared
        exp2 = mc.expected_normalization(t, mc.declared_config(self.CONF.replace("0.810000", "1.620000")))
        self.assertAlmostEqual(exp2["pnorm"] / exp["pnorm"], 4.0, places=10)
        log = {"cosmology/pnorm": repr(exp["pnorm"]), "cosmology/vfact": repr(exp["vfact"])}
        self.assertTrue(mc.check_normalization(t, log, self.CONF)["verdict"])
        for key, factor in (("cosmology/pnorm", 1.001), ("cosmology/vfact", 0.999)):
            bad = dict(log, **{key: repr(float(log[key]) * factor)})
            self.assertFalse(mc.check_normalization(t, bad, self.CONF)["verdict"])
        # vfact = f a H(a) / h at a = 1/201
        a = 1 / 201
        D, f = mc.lcdm_growth(a, 0.315)
        self.assertAlmostEqual(exp["vfact"], f * a * 100 * math.sqrt(0.315 / a ** 3 + 0.685), places=8)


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
