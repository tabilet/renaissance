"""Helium opacity terms and tabulated means (plan.json physics.opacity_additions).

Code checks only; they are not physical evidence.
"""
import unittest

import numpy as np

from experiments.m17 import eos as e17, opacity as op
from experiments.m19 import eos, opacity as o, vec

HE = eos.HE_PER_H


class TermsTest(unittest.TestCase):
    def test_m17_terms_unchanged_without_helium(self):
        """With helium neutral and M17's grid, M19's means() over M17's terms is M17's."""
        for n, T in ((1e10, 3000.), (1e18, 1.5e4), (1e14, 8000.), (1e4, 345.)):
            c = e17.composition(n, T)
            grid = op.frequency_grid(T)
            ours = o.means(n, T, dict(c, y1=0., y2=0.), terms=op.TERMS, grid=grid)
            theirs = op.means(n, T, c, grid=grid)
            self.assertAlmostEqual(ours["kappa_P"]/theirs["kappa_P"], 1., delta=1e-12)
            self.assertAlmostEqual(ours["kappa_R"]/theirs["kappa_R"], 1., delta=1e-12)

    def test_he_ii_is_hydrogenic(self):
        nu = np.geomspace(1e14, 1e17, 400)
        for lvl in (1, 2, 5):
            np.testing.assert_allclose(o.he2_bf_cross_section(4*nu, lvl), op.h_bf_cross_section(nu, lvl)/4,
                                       rtol=1e-14)

    def test_he_free_free_scaling(self):
        nu = np.geomspace(1e12, 1e16, 50)
        c = dict(xa=0., x2=0., xp=0., xm=0., xe=1., y1=HE, y2=0.)
        one = o.monochromatic(nu, 1e10, 2e4, c, terms=("he_ff",))["he_ff"]
        c2 = dict(c, y1=0., y2=HE)
        four = o.monochromatic(nu, 1e10, 2e4, c2, terms=("he_ff",))["he_ff"]
        np.testing.assert_allclose(four, 4*one, rtol=1e-14)
        h = o.monochromatic(nu, 1e10, 2e4, dict(c, xp=HE, y1=0.), terms=("h_ff",))["h_ff"]
        np.testing.assert_allclose(one, h, rtol=1e-14)

    def test_he_i_estimate(self):
        nu1 = o.NU_HE1
        self.assertEqual(float(o.he1_bf_cross_section(.999999*nu1)), 0.)
        sigma = float(o.he1_bf_cross_section(nu1))
        # Two electrons at Kramers' Z_eff^2 = chi_1 / chi_H: 2 x (Kramers H at threshold) / Z_eff^2.
        self.assertAlmostEqual(sigma/(2*float(op.h_bf_cross_section(op.NU_LYMAN, 1))/o.Z_EFF2_HE1), 1., delta=1e-12)

    def test_electrons_include_helium(self):
        c = eos.composition(1e20, 5e4)
        nu = np.array([1e15])
        d = o.species_densities(1e20, c)
        self.assertAlmostEqual(d["e"]/(1e20*(c["xp"]-c["xm"]+c["y1"]+2*c["y2"])), 1., delta=1e-12)
        th = o.monochromatic(nu, 1e20, 5e4, c, terms=("thomson",))["thomson"][0]
        self.assertAlmostEqual(th/(d["e"]*op.SIGMA_T), 1., delta=1e-14)

    def test_validity(self):
        self.assertIn("he1_bf", o.out_of_range(5000.))
        self.assertNotIn("helium_ionization", o.out_of_range(1e5))
        self.assertIn("hm_ff", o.out_of_range(2e4))
        res = dict(share_P={"he1_bf": .02}, share_R={"he1_bf": 0.}, out_of_range=["he1_bf"])
        self.assertTrue(o.model_limited(res, .02))
        self.assertFalse(o.model_limited(res, .005))
        res = dict(share_P={"he1_bf": .009}, share_R={"he1_bf": .009}, out_of_range=["he1_bf"])
        self.assertFalse(o.model_limited(res, 10.))


class TablesTest(unittest.TestCase):
    def test_planck_mean(self):
        n = np.array([1e10, 1e16, 1e18, 1e20, 1e22, 1e14])
        T = np.array([3000., 8000., 2e4, 5e4, 1e5, 5e5])
        c, _ = vec.composition(n, T)
        kP = o.planck_mean(n, T, c)
        for i in range(n.size):
            ci = {k: float(v[i]) for k, v in c.items()}
            ref = o.means(n[i], T[i], ci)["kappa_P"]
            self.assertAlmostEqual(kP[i]/ref, 1., delta=1e-4, msg=(n[i], T[i]))

    def test_rosseland_table(self):
        # At nodes the table equals the quadrature at LTE composition with helium.
        for ln, lt in ((10., 3.5), (18., 4.3), (20., 4.7), (22., 5.), (16., 5.7), (4., 2.5)):
            nn, tt = 10**ln, 10**lt
            ref = o.means(nn, tt, eos.composition(nn, tt))["kappa_R"]
            self.assertAlmostEqual(o.rosseland_mean(np.array([nn]), np.array([tt]))[0]/ref, 1., delta=1e-6,
                                   msg=(nn, tt))
        worst = 0.
        for nn, tt in ((3.3e11, 4170.), (2.2e17, 9100.), (4.7e19, 3.3e4), (6.1e21, 1.17e5), (2.5e15, 3.1e5)):
            ref = o.means(nn, tt, eos.composition(nn, tt))["kappa_R"]
            worst = max(worst, abs(o.rosseland_mean(np.array([nn]), np.array([tt]))[0]/ref-1))
        self.assertLess(worst, .02)


if __name__ == "__main__":
    unittest.main()
