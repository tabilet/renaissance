"""The vectorized ports reproduce their scalar originals; code checks, not physical evidence."""
import unittest

import numpy as np

from experiments.m02 import onezone as m02
from experiments.m12 import cooling as m12
from experiments.m14 import thermo as m14
from experiments.m17 import eos, opacity as op, vec

STATES = [(1e4, 345.), (1e12, 900.), (1e16, 1500.), (1e18, 2000.), (1e20, 3000.), (1e21, 4500.),
          (1e22, 1e4), (1e15, 1.5e4), (1e10, 2e4), (1e24, 3e4), (1e3, 100.), (1e19, 2600.)]


def _arrays(states):
    return np.array([s[0] for s in states]), np.array([s[1] for s in states])


class Thermo(unittest.TestCase):
    def test_partition_table(self):
        T = np.geomspace(20., 1e6, 501)
        lnq, mean, cv = vec.partition(T)
        ex = np.array([m14.partition(t) for t in T])
        self.assertLess(np.max(np.abs(np.exp(lnq)/ex[:, 0]-1)), 1e-6)
        self.assertLess(np.max(np.abs(mean-ex[:, 1])/np.maximum(ex[:, 1], 1.)), 2e-6)
        self.assertLess(np.max(np.abs(cv-ex[:, 2])/np.maximum(ex[:, 2], 1e-3)), 2e-6)

    def test_composition_matches_eos(self):
        n, T = _arrays(STATES)
        c, y = vec.composition(n, T)
        for i, (nn, tt) in enumerate(STATES):
            e = eos.composition(nn, tt)
            for k in ("xa", "x2", "xp", "xm", "xe"):
                self.assertAlmostEqual(c[k][i], e[k], delta=1e-7*e[k]+1e-14, msg=(nn, tt, k))
        # Warm start from a nearby solution gives the same answer.
        c2, _ = vec.composition(n, T, y0=y+.3)
        self.assertTrue(np.allclose(c2["x2"], c["x2"], rtol=1e-12, atol=1e-15))

    def test_neutral_composition_matches_m14(self):
        n, T = _arrays([(1e14, 1500.), (1e18, 2000.), (1e19, 2500.), (1e9, 800.)])
        c, _ = vec.composition(n, T, ionization=False)
        for i in range(n.size):
            self.assertAlmostEqual(c["x2"][i]/m14.equilibrium_H2(n[i], T[i]), 1., delta=1e-6)
            self.assertEqual(c["xp"][i], 0.)

    def test_energy_and_inversions(self):
        n, T = _arrays(STATES)
        c, y = vec.composition(n, T)
        u = vec.energy_per_gram(T, c)
        for i, (nn, tt) in enumerate(STATES):
            ce = eos.composition(nn, tt)
            self.assertAlmostEqual(u[i]/eos.energy_per_gram(tt, ce), 1., delta=1e-6)
            self.assertAlmostEqual(vec.pressure(nn*eos.MASS_PER_H, tt, c)[i]/eos.pressure(nn, tt, ce), 1., delta=1e-6)
            self.assertAlmostEqual(vec.gamma_frozen(tt, {k: v[i] for k, v in c.items()}), eos.gamma_frozen(tt, ce),
                                   delta=1e-5)
        self.assertTrue(np.allclose(vec.temperature_frozen(u, c, T*1.3), T, rtol=1e-11))
        Tq, cq, _ = vec.temperature_equilibrium(u, n, T*.8)
        self.assertTrue(np.allclose(Tq, T, rtol=1e-9))

    def test_equilibrium_heat_capacity_includes_latent_heat(self):
        n, T = np.array([1e18]), np.array([2500.])
        c, y = vec.composition(n, T)
        eq = vec.cv_equilibrium(n, T, c, y)[0]
        frozen = vec.cv_per_gram(T, c)[0]
        self.assertGreater(eq, 2*frozen)  # dissociation absorbs heat
        h = 1e-4
        e1 = eos.equilibrium_energy_per_gram(1e18, 2500.*(1+h))
        e0 = eos.equilibrium_energy_per_gram(1e18, 2500.)
        self.assertAlmostEqual(eq/((e1-e0)/(2500.*h)), 1., delta=1e-3)


class Rates(unittest.TestCase):
    def test_m12_coefficients(self):
        for T in (20., 300., 301., 1000., 4000., 9000.):
            ours = vec.m12_coefficients(np.array([T]))
            theirs = m12.reaction_coefficients(T)
            for v, k in zip(ours, ("attach", "associate", "neutralize", "recombine")):
                self.assertAlmostEqual(v[0]/theirs[k], 1., delta=1e-13)

    def test_line_powers(self):
        for T, n in ((50., 1e2), (345., 1e4), (1000., 1e8), (5000., 1e12)):
            self.assertAlmostEqual(vec.h2_power_per_molecule(np.array([T]), n)[0]/m02.h2_power_per_molecule(T, n), 1.,
                                   delta=1e-12)
            self.assertAlmostEqual(vec.line_lte_power_per_molecule(np.array([T]))[0]/m14.line_lte_power_per_molecule(T),
                                   1., delta=1e-12)

    def test_three_body_and_relaxation(self):
        for n, T, x in ((1e10, 800., .01), (1e13, 1500., .4), (1e16, 2500., .45)):
            form, D = vec.three_body_rates(np.array([n]), np.array([T]), np.array([x]), np.array([1-2*x]))
            f0, d0 = m14.chemical_rates(n, T, x)
            self.assertAlmostEqual(form[0]/f0, 1., delta=1e-6)
            self.assertAlmostEqual(D[0]*x/d0, 1., delta=1e-6)
            c = m14.Config()
            tff = m14._kinematics(c, n, T, x)[1]
            r, _ = vec.relaxation_per_log_density(np.array([n]), np.array([T]), np.array([tff]))
            self.assertAlmostEqual(r[0]/m14._relaxation_per_log_density(c, n, T), 1., delta=1e-6)


class Opacity(unittest.TestCase):
    def test_planck_mean_matches_quadrature(self):
        for nn, tt in STATES:
            e = eos.composition(nn, tt)
            ref = op.means(nn, tt, e)["kappa_P"]
            ours = vec.planck_mean(np.array([nn]), np.array([tt]), {k: np.array([v]) for k, v in e.items()})[0]
            self.assertAlmostEqual(ours/ref, 1., delta=1e-4, msg=(nn, tt))

    def test_rosseland_table(self):
        # At nodes the table equals the quadrature at LTE composition.
        for logn, logt in ((4., 2.5), (12., 2.955), (18., 3.3), (21., 3.65), (22., 4.)):
            nn, tt = 10**logn, 10**logt
            ref = op.means(nn, tt, eos.composition(nn, tt))["kappa_R"]
            self.assertAlmostEqual(vec.rosseland_mean(np.array([nn]), np.array([tt]))[0]/ref, 1., delta=1e-6)
        # Between nodes, bilinear interpolation in log errs by at most 2% (H- onset is steepest).
        worst = 0.
        for nn, tt in [(10**l, 10**m) for l in np.arange(4.05, 24, 1.3) for m in np.arange(2.5025, 4.4, .0913)]:
            ref = op.means(nn, tt, eos.composition(nn, tt))["kappa_R"]
            worst = max(worst, abs(vec.rosseland_mean(np.array([nn]), np.array([tt]))[0]/ref-1))
        self.assertLess(worst, .02)

    def test_cia_bracket_scales_only_rosseland(self):
        n, T = np.array([1e18]), np.array([1500.])
        base = vec.rosseland_mean(n, T, 1.)[0]
        hi = vec.rosseland_mean(n, T, 10.)[0]
        ref = op.means(1e18, 1500., eos.composition(1e18, 1500.), cia_rosseland_scale=10.)["kappa_R"]
        self.assertAlmostEqual(hi/ref, 1., delta=1e-3)
        self.assertGreater(hi, 3*base)


if __name__ == "__main__":
    unittest.main()
