"""Vectorized helium EOS against the scalar reference (plan.json known_answer_tests.helium_saha).

Code checks only; they are not physical evidence.
"""
import unittest
from math import exp

import numpy as np

from experiments.m17 import vec as v17
from experiments.m19 import eos, vec

HE = eos.HE_PER_H
KEYS = ("xa", "x2", "xp", "xm", "xe", "y1", "y2", "y0")


def _table_K(T):
    return exp(float(v17.ln_equilibrium_constant(np.array([T]))[0]))


def _grid(step=.5, Tn=60, T_lo=300.):
    n, T = np.meshgrid(10**np.arange(-2., 24.01, step), np.geomspace(T_lo, 1e6, Tn))
    return n.ravel(), T.ravel()


class CompositionTest(unittest.TestCase):
    def test_independent_solve(self):
        """Log-space Newton (vec) against brentq on the charge balance (eos), same H2 constant."""
        n, T = _grid()
        c, _ = vec.composition(n, T)
        for i in range(n.size):
            s = eos.composition(n[i], T[i], K=_table_K)
            for k in KEYS:
                a, b = s[k], c[k][i]
                if max(abs(a), abs(b)) > 1e-30:
                    self.assertLessEqual(abs(a-b), 1e-9*max(abs(a), abs(b)), (n[i], T[i], k, a, b))

    def test_against_exact_constants(self):
        """Against the scalar EOS with M14's exact H2 constant, at M17's vec tolerance."""
        n, T = _grid(2., 12)
        c, _ = vec.composition(n, T)
        for i in range(n.size):
            s = eos.composition(n[i], T[i])
            for k in KEYS:
                self.assertAlmostEqual(c[k][i], s[k], delta=1e-7*abs(s[k])+1e-14, msg=(n[i], T[i], k))

    def test_charge_and_ratios(self):
        n, T = _grid(1., 40, 3000.)
        c, _ = vec.composition(n, T)
        self.assertLessEqual(np.max(np.abs(c["xp"]-c["xm"]+c["y1"]+2*c["y2"]-c["xe"])), 1e-12*.25)
        self.assertLessEqual(np.max(np.abs(c["xa"]+2*c["x2"]+c["xp"]+c["xm"]-1)), 1e-10)
        l1, l2 = vec.saha_helium(T)
        y0 = c["y0"]
        ok = (c["y1"] > 1e-290) & (y0 > 1e-290)
        r1 = np.log(c["y1"][ok])+np.log(c["xe"][ok]*n[ok])-np.log(y0[ok])-l1[ok]
        self.assertLessEqual(np.max(np.abs(r1)/(1+np.abs(l1[ok]))), 1e-10)
        self.assertLessEqual(np.max(np.abs(y0+c["y1"]+c["y2"]-HE)), 1e-13*HE)
        ok = (c["y2"] > 1e-290) & (c["y1"] > 1e-290)
        r2 = np.log(c["y2"][ok])+np.log(c["xe"][ok]*n[ok])-np.log(c["y1"][ok])-l2[ok]
        self.assertLessEqual(np.max(np.abs(r2)/(1+np.abs(l2[ok]))), 1e-10)

    def test_neutral_limit_down_to_10K(self):
        n, T = np.meshgrid(10**np.arange(-2., 24.01, 1.), np.geomspace(10., 2500., 30))
        c, _ = vec.composition(n.ravel(), T.ravel())
        self.assertLessEqual(np.max(c["y1"]+c["y2"]), 1e-20*HE)

    def test_ionized_limit(self):
        n = 10**np.arange(-2., 4.01, .5)
        c, _ = vec.composition(n, np.full_like(n, 1e6))
        self.assertTrue(np.all(c["y2"] >= .999999*HE))
        self.assertTrue(np.all(c["xp"] >= .999999))

    def test_helium_off_is_m17(self):
        n, T = _grid(2., 12)
        c, y = vec.composition(n, T, helium=False)
        c17, y17 = v17.composition(n, T)
        for k in c17:
            np.testing.assert_array_equal(c[k], c17[k])
        np.testing.assert_array_equal(y, y17)
        self.assertEqual(float(np.max(c["y1"]+c["y2"])), 0.)

    def test_warm_start(self):
        n, T = _grid(1., 30)
        c, le = vec.composition(n, T)
        c2, _ = vec.composition(n, T, y0=le+.3)
        for k in KEYS:
            self.assertTrue(np.allclose(c2[k], c[k], rtol=1e-11, atol=1e-300), k)


class EnergyTest(unittest.TestCase):
    def test_functions_match_scalar(self):
        n, T = _grid(2., 15)
        c, _ = vec.composition(n, T)
        u = vec.energy_per_gram(T, c)
        for i in range(n.size):
            s = eos.composition(n[i], T[i])
            self.assertAlmostEqual(u[i]/eos.energy_per_gram(T[i], s), 1., delta=1e-6, msg=(n[i], T[i]))
            self.assertAlmostEqual(vec.pressure(n[i]*eos.MASS_PER_H, T[i], c)[i]/eos.pressure(n[i], T[i], s), 1.,
                                   delta=1e-6)
            self.assertAlmostEqual(vec.electron_coupling(n, T, c)[i]/eos.electron_coupling(n[i], T[i], s), 1.,
                                   delta=1e-6)
            self.assertAlmostEqual(vec.electron_degeneracy(n, T, c)[i]/eos.electron_degeneracy(n[i], T[i], s), 1.,
                                   delta=1e-6)

    def test_inversions(self):
        n, T = _grid(2., 15, 1000.)
        c, y = vec.composition(n, T)
        u = vec.energy_per_gram(T, c)
        self.assertTrue(np.allclose(vec.temperature_frozen(u, c, T*1.3), T, rtol=1e-11))
        Tq, cq, _ = vec.temperature_equilibrium(u, n, T*.7)
        self.assertTrue(np.allclose(Tq, T, rtol=1e-9))
        self.assertTrue(np.allclose(cq["y2"], c["y2"], rtol=1e-6, atol=1e-30))

    def test_cv_equilibrium_includes_latent_heat(self):
        n = np.array([1e20, 1e22])
        T = np.array([5e4, 1.5e5])
        c, y = vec.composition(n, T)
        cv = vec.cv_equilibrium(n, T, c, y)
        for i in range(2):
            h = 1e-4
            e1 = eos.equilibrium_energy_per_gram(n[i], T[i]*(1+h))
            e0 = eos.equilibrium_energy_per_gram(n[i], T[i]*(1-h))
            self.assertAlmostEqual(cv[i]/((e1-e0)/(2*T[i]*h)), 1., delta=1e-3)
        # Helium's latent heat makes cv larger than M17's helium-free value here.
        c17, y17 = v17.composition(n, T)
        self.assertTrue(np.all(cv > v17.cv_equilibrium(n, T, c17, y17)))

    def test_kinetic_shell_reads_neutral_helium(self):
        c = dict(xa=np.array([.9]), x2=np.array([.05]), xp=np.array([1e-4]), xm=np.array([0.]),
                 xe=np.array([1e-4]))
        T = np.array([800.])
        self.assertEqual(vec.energy_per_gram(T, c)[0], v17.energy_per_gram(T, c)[0])
        self.assertEqual(vec.pressure(1e-10, T, c)[0], v17.pressure(1e-10, T, c)[0])


if __name__ == "__main__":
    unittest.main()
