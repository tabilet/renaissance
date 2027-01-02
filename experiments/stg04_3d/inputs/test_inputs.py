"""Input checks: the streaming boost and energy, the transfer-table checks, and the IC mode
comparison on a synthetic field built from known phases."""
import unittest

import numpy as np

from experiments.stg04_3d.inputs import icmodes, streaming, transfer


class Streaming(unittest.TestCase):
    def test_v_bc_at_200(self):
        self.assertAlmostEqual(streaming.v_bc(200.0), 30 * 201 / 1021)
        self.assertAlmostEqual(streaming.v_bc(200.0), 5.906, places=3)

    def test_total_energy_after_boost(self):
        rng = np.random.default_rng(0)
        v = rng.normal(0, 3, (3, 8, 8, 8))
        e_int = rng.random((8, 8, 8)) * 10
        vx, vy, vz, e_tot = streaming.boost(*v, e_int, 200.0)
        self.assertTrue(np.allclose(vx - v[0], streaming.v_bc(200.0)))
        self.assertTrue(streaming.energy_consistent(vx, vy, vz, e_int, e_tot))
        self.assertFalse(streaming.energy_consistent(vx, vy, vz, e_int, e_tot + 1e-3))


class Transfer(unittest.TestCase):
    def spectrum(self, k):
        return 2e4 * k / (1 + (k / 0.02) ** 2) ** 2

    def test_sigma8_against_an_independent_quadrature(self):
        k = np.logspace(-4, np.log10(2000), 4000)
        got = transfer.sigma_r(k, self.spectrum(k))
        kk = np.linspace(1e-5, 50, 400_001)            # linear grid, simple sum
        x = kk * 8.0
        W = 3 * (np.sin(x) - x * np.cos(x)) / x ** 3
        ref = np.sqrt(np.sum(self.spectrum(kk) * W ** 2 * kk ** 2) * (kk[1] - kk[0]) / (2 * np.pi ** 2))
        self.assertAlmostEqual(got / ref, 1, delta=1e-3)
        self.assertAlmostEqual(transfer.sigma_r(k, 4 * self.spectrum(k)) / got, 2, places=9)

    def test_table_checks(self):
        k = np.logspace(-4, np.log10(2000), 500)
        pk = self.spectrum(k)
        s8 = transfer.sigma_r(k, pk)
        self.assertTrue(transfer.check_table(k, pk, pk, s8)[0])
        ok, why = transfer.check_table(k, pk * 1.02, pk, s8)
        self.assertFalse(ok)
        self.assertEqual(len(why), 2)
        self.assertFalse(transfer.check_table(k[k < 1000], pk[k < 1000], pk[k < 1000])[0])


class ICModes(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(3)
        self.noise = rng.normal(size=(16, 16, 16))
        self.T = lambda k: 1 / (1 + (k / 3.0) ** 2)
        self.W = lambda k: np.sinc(k / (2 * np.pi * 16 / 2.0))

    def test_realized_field_matches_mode_by_mode(self):
        f = icmodes.realize(self.noise, 2.0, self.T, self.W)
        ok, worst = icmodes.compare_modes(f, self.noise, 2.0, self.T, self.W)
        self.assertTrue(ok, worst)

    def test_wrong_phases_or_transfer_detected(self):
        f = icmodes.realize(self.noise, 2.0, self.T, self.W)
        self.assertFalse(icmodes.compare_modes(f * 1.001, self.noise, 2.0, self.T, self.W)[0])
        g = icmodes.realize(np.roll(self.noise, 1, axis=0), 2.0, self.T, self.W)
        self.assertFalse(icmodes.compare_modes(g, self.noise, 2.0, self.T, self.W)[0])
        h = icmodes.realize(self.noise, 2.0, lambda k: self.T(k) ** 1.01, self.W)
        self.assertFalse(icmodes.compare_modes(h, self.noise, 2.0, self.T, self.W)[0])


class VelocityModes(unittest.TestCase):
    """Dots, 0054989 item 10: gas and DM velocities checked mode by mode, each against its own
    velocity transfer, the gas after removing its v_bc boost."""

    def setUp(self):
        rng = np.random.default_rng(5)
        self.noise = rng.normal(size=(16, 16, 16))
        self.Tdm = lambda k: 1 / (1 + (k / 3.0) ** 2)
        self.Tgas = lambda k: 1 / (1 + (k / 2.0) ** 2)          # baryons lag on small scales
        self.W = lambda k: np.sinc(k / (2 * np.pi * 16 / 2.0))
        self.faH = 0.5 * 0.3

    def test_each_species_against_its_own_transfer(self):
        vdm = icmodes.realize_velocity(self.noise, 2.0, self.Tdm, self.W, self.faH)
        vgas = icmodes.realize_velocity(self.noise, 2.0, self.Tgas, self.W, self.faH, offset=(5.9, 0, 0))
        self.assertTrue(icmodes.compare_velocity_modes(vdm, self.noise, 2.0, self.Tdm, self.W, self.faH)[0])
        self.assertTrue(icmodes.compare_velocity_modes(vgas, self.noise, 2.0, self.Tgas, self.W, self.faH,
                                                       offset=(5.9, 0, 0))[0])
        # the gas checked against the DM transfer fails, and so does a missing boost
        self.assertFalse(icmodes.compare_velocity_modes(vgas, self.noise, 2.0, self.Tdm, self.W, self.faH,
                                                        offset=(5.9, 0, 0))[0])
        self.assertFalse(icmodes.compare_velocity_modes(vgas, self.noise, 2.0, self.Tgas, self.W, self.faH)[0])

    def test_power_in_a_forbidden_mode_fails(self):
        # Dots, b31a858 item 7: inject power where the expected field has none
        n = 16
        x = np.indices((n, n, n))
        v = icmodes.realize_velocity(self.noise, 2.0, self.Tdm, self.W, self.faH)
        self.assertTrue(icmodes.compare_velocity_modes(v, self.noise, 2.0, self.Tdm, self.W, self.faH)[0])
        for c in (0, 2):
            bad = v.copy()
            bad[c] = bad[c] + 1e-3 * np.cos(np.pi * x[0])          # the Nyquist plane: no velocity there
            self.assertFalse(icmodes.compare_velocity_modes(bad, self.noise, 2.0, self.Tdm, self.W, self.faH)[0], c)
        cut = lambda k: np.where(k < 10.0, 1.0, 0.0)
        dens = icmodes.realize(self.noise, 2.0, self.Tdm, cut)
        self.assertTrue(icmodes.compare_modes(dens, self.noise, 2.0, self.Tdm, cut)[0])
        spiked = dens + 1e-4 * np.cos(2 * np.pi * 7 * x[0] / n)       # a mode beyond the window's cut
        self.assertFalse(icmodes.compare_modes(spiked, self.noise, 2.0, self.Tdm, cut)[0])

    def test_a_swapped_component_or_sign_is_detected(self):
        v = icmodes.realize_velocity(self.noise, 2.0, self.Tdm, self.W, self.faH)
        self.assertFalse(icmodes.compare_velocity_modes(v[[1, 0, 2]], self.noise, 2.0, self.Tdm, self.W, self.faH)[0])
        self.assertFalse(icmodes.compare_velocity_modes(-v, self.noise, 2.0, self.Tdm, self.W, self.faH)[0])


if __name__ == "__main__":
    unittest.main()


class GasState(unittest.TestCase):
    """Dots b3ca2cb item 6: Enzo's input conventions for T, x_e and x_H2."""

    def setUp(self):
        from experiments.stg04_3d.inputs import gas_state
        self.g = gas_state
        self.om, self.ob, self.h = 0.31347, 0.04931, 0.674

    def test_round_trip(self):
        for T, xe, xh2 in ((350.0, 2.5e-4, 3e-7), (550.0, 1e-3, 1e-6), (100.0, 0.0, 0.0)):
            s = self.g.enzo_settings(T, xe, xh2, self.om, self.ob, self.h)
            r = self.g.recovered(s, self.om, self.ob, self.h)
            self.assertAlmostEqual(r["T"] / T, 1.0, places=8)
            self.assertAlmostEqual(r["x_e"], xe, delta=1e-12 + 1e-8 * xe)
            self.assertAlmostEqual(r["x_h2"], xh2, delta=1e-15 + 1e-8 * xh2)

    def test_default_mu_would_double_the_temperature(self):
        # neutral atomic gas with X = 0.755: mu = 1.2252, so Enzo's 0.6 recovers 2.04 x T_in
        self.assertAlmostEqual(self.g.mu(0.0, 0.0), 1.0 / (0.755 + 0.245 / 4), places=10)
        self.assertAlmostEqual(self.g.mu(0.0, 0.0) / 0.6, 2.042, places=3)
        s = self.g.enzo_settings(400.0, 0.0, 0.0, self.om, self.ob, self.h)
        self.assertAlmostEqual(float(s["CosmologySimulationInitialTemperature"]), 400 * 0.6 / self.g.mu(0, 0), places=5)

    def test_h2_coefficient_is_scaled(self):
        s = self.g.enzo_settings(400.0, 1e-4, 1e-6, self.om, self.ob, self.h)
        f = float(s["CosmologySimulationInitialFractionH2I"])
        self.assertAlmostEqual(f * 301 ** 5.1 * self.om ** 1.5 / (self.ob * self.h) / 1e-6, 1.0, places=8)
        self.assertLess(f, 1e-17)

    def test_refuses_unphysical_inputs(self):
        for args in ((0.0, 1e-4, 1e-6), (400.0, -1e-4, 1e-6), (400.0, 1e-4, 0.6), (float("nan"), 0, 0),
                     (float("inf"), 0, 0), (400.0, 0.9, 0.1), (400.0, 0.5, 0.26), ("400", 0, 0)):
            with self.assertRaises(ValueError):
                self.g.enzo_settings(*args, self.om, self.ob, self.h)
