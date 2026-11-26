"""Known-answer and consistency checks for M17 opacities; code checks, not physical evidence."""
from math import exp, pi, sqrt
import unittest

import numpy as np

from experiments.m14 import thermo as m14
from experiments.m17 import eos, opacity as op

STATES = [(1e10, 800.), (1e16, 1500.), (1e20, 2500.), (1e21, 4000.), (1e22, 8000.), (1e22, 1.5e4)]


class Formulas(unittest.TestCase):
    def test_kramers_constants(self):
        # Textbook values (Rybicki & Lightman): 2.815e29 and 3.7e8 cgs.
        self.assertAlmostEqual(op.KRAMERS_BF/2.815e29, 1., delta=1e-3)
        self.assertAlmostEqual(op.KRAMERS_FF/3.692e8, 1., delta=1e-3)

    def test_lyman_edge_without_gaunt_factor(self):
        # Kramers with g = 1 gives 7.91e-18 cm^2 at the Lyman edge; the exact
        # value 6.30e-18 is 20% lower, a stated limit of the Gaunt-1 fit.
        sigma = op.h_bf_cross_section(np.array([op.NU_LYMAN]), 1)[0]
        self.assertAlmostEqual(sigma/7.91e-18, 1., delta=2e-3)
        self.assertEqual(op.h_bf_cross_section(np.array([.99*op.NU_LYMAN]), 1)[0], 0.)

    def test_hminus_bound_free_against_scalar_formula(self):
        for lam in (.3, .85, 1.4):
            u = 1/lam-1/op.HM_LAMBDA0
            f = sum(c*u**(i/2) for i, c in enumerate(op.HM_BF_C))
            expect = 1e-18*lam**3*u**1.5*f
            self.assertAlmostEqual(op.hm_bf_cross_section(np.array([lam]))[0]/expect, 1., delta=1e-12)
        self.assertEqual(op.hm_bf_cross_section(np.array([1.7]))[0], 0.)
        self.assertEqual(op.hm_bf_cross_section(np.array([.1]))[0], 0.)
        # Continuous at threshold: sigma ~ u^1.5, so 100x closer is 1000x smaller.
        near, nearer = op.hm_bf_cross_section(np.array([op.HM_LAMBDA0*(1-1e-6), op.HM_LAMBDA0*(1-1e-8)]))
        self.assertAlmostEqual(near/nearer, 1e3, delta=1.)

    def test_hminus_bound_free_shape(self):
        lam = np.linspace(.2, 1.6, 1401)
        s = op.hm_bf_cross_section(lam)
        i = int(np.argmax(s))
        self.assertTrue(.8 <= lam[i] <= .9)
        self.assertTrue(3.9e-17 <= s[i] <= 4.1e-17)

    def test_hminus_free_free_against_scalar_formula(self):
        T = 3000.
        th = 5040/T
        for lam, table, first in ((1.0, op.HM_FF_LONG, 2), (.3, op.HM_FF_SHORT, 1)):
            expect = 0.
            for i, (A, B, C, D, E, F) in enumerate(table):
                n = first+i
                expect += 1e-29*th**((n+1)/2)*(lam**2*A+B+C/lam+D/lam**2+E/lam**3+F/lam**4)
            self.assertAlmostEqual(op.hm_ff_coefficient(np.array([lam]), T)[0]/expect, 1., delta=1e-12)

    def test_hminus_free_free_ranges_meet(self):
        for T in (2000., 5040., 1e4):
            a, b = op.hm_ff_coefficient(np.array([.3645*(1-1e-9), .3645]), T)
            self.assertAlmostEqual(a/b, 1., delta=.01)

    def test_john_table1_where_free_free_dominates(self):
        # John (1988) Table 1, units 1e-26 cm^4/dyn. John claims Eq. 6 to "1% and
        # better"; against his own Table 1 it misses by up to 1.2% (2.5 micron row,
        # digits re-read at 300 dpi), so the check uses 1.5% and the README records it.
        theta = (.5, .6, .8, 1., 1.2, 1.4, 1.6, 1.8, 2.)
        rows = {1.8: (1.083, 1.308, 1.727, 2.117, 2.470, 2.800, 3.122, 3.424, 3.708),
                2.0: (1.335, 1.610, 2.124, 2.610, 3.029, 3.466, 3.862, 4.237, 4.584),
                2.5: (2.076, 2.494, 3.283, 4.029, 4.677, 5.379, 5.984, 6.570, 7.112),
                3.0: (2.966, 3.562, 4.685, 5.720, 6.694, 7.605, 8.463, 9.276, 10.06)}
        for lam, row in rows.items():
            for th, v in zip(theta, row):
                k = op.hm_ff_coefficient(np.array([lam]), 5040/th)[0]
                self.assertAlmostEqual(k/(v*1e-26), 1., delta=.015, msg=(lam, th))

    @staticmethod
    def _john_eq3(lam, T):
        a = 1.439e8  # John's alpha, with lambda in Angstrom in the exponents
        return (.750*T**-2.5*exp(a/(16419*T))*(1-exp(-a/(lam*1e4*T)))
                *op.hm_bf_cross_section(np.array([lam]))[0])

    def test_john_free_free_shares_stated_in_text(self):
        # "free-free absorption accounts for up to 34% of the total at 10080 K
        # reducing to about 6% at 5040 K and under one percent at 2520 K" (lambda < 0.9 micron).
        def largest_share(T):
            lams = np.linspace(.3, .9, 61)
            ff = op.hm_ff_coefficient(lams, T)
            return max(f/(f+self._john_eq3(l, T)) for l, f in zip(lams, ff))
        self.assertAlmostEqual(largest_share(10080.), .34, delta=.02)
        self.assertAlmostEqual(largest_share(5040.), .06, delta=.02)
        self.assertLess(largest_share(2520.), .01)

    def test_john_table1_bound_free_entries_are_ten_times_eqs_3_4(self):
        # Recorded discrepancy: where bound-free dominates, Table 1 (read in
        # 1e-26 units) is a uniform factor 10 above Eqs. 3-4 + 6. Eqs. 3-4 are used.
        for lam, th, v in ((.8, 2., 3027.), (.5, 1.8, 1208.), (1.2, 2., 2181.)):
            T = 5040/th
            k = self._john_eq3(lam, T)+op.hm_ff_coefficient(np.array([lam]), T)[0]
            self.assertAlmostEqual(k/(v*1e-26), .1, delta=.002)

    def test_john_saha_constant_matches_eos(self):
        for T in (2000., 5040., 1e4):
            ours = exp(eos.saha_constants(T)[1])/(eos.KB*T)
            john = .750*T**-2.5*exp(eos.CHI_HM/(eos.KB*T))
            self.assertAlmostEqual(ours/john, 1., delta=1e-3)

    def test_rayleigh_series(self):
        r = 1e-3
        sigma = op.rayleigh_h_cross_section(np.array([r*op.NU_LYMAN]))[0]
        self.assertAlmostEqual(sigma/(op.SIGMA_T*1.26537*r**4), 1., delta=1e-5)
        r = .5
        expect = op.SIGMA_T*r**4*sum(c*r**(2*p) for p, c in enumerate(op.LK_C))
        self.assertAlmostEqual(op.rayleigh_h_cross_section(np.array([r*op.NU_LYMAN]))[0]/expect, 1., delta=1e-12)
        held = op.rayleigh_h_cross_section(np.array([.6, .7, .99])*op.NU_LYMAN)
        self.assertTrue(np.allclose(held, held[0]))
        self.assertEqual(op.rayleigh_h_cross_section(np.array([1.01*op.NU_LYMAN]))[0], 0.)

    def test_cia_planck_mean_reproduces_m14_thin_cie_power(self):
        for n, T, x in [(1e16, 1500., .5), (1e18, 3000., .3)]:
            rho = eos.rho_of(n)
            power_per_H = op.cia_planck_per_gram(rho, x)*4*op.SIGMA_SB*T**4*eos.MASS_PER_H
            self.assertAlmostEqual(power_per_H/(m14.CIE_A*rho*T**4*m14.M_H_CGS*2*x), 1., delta=1e-9)


class Means(unittest.TestCase):
    def test_quadrature_normalizations(self):
        x = op.frequency_grid(3000.)
        self.assertAlmostEqual(op._trapz(x**3/np.expm1(x), x)/(pi**4/15), 1., delta=1e-4)
        self.assertAlmostEqual(op._trapz(x**4*np.exp(-x)/np.expm1(-x)**2, x)/(4*pi**4/15), 1., delta=1e-4)

    def test_gray_absorber_gives_equal_means(self):
        n, T = 1e18, 2000.
        c = dict(x2=.5, xp=0., xm=0.)
        r = op.means(n, T, c, terms=("cia",))
        gray = op.cia_planck_per_gram(eos.rho_of(n), .5)
        self.assertAlmostEqual(r["kappa_P"]/gray, 1., delta=1e-10)
        self.assertAlmostEqual(r["kappa_R"]/gray, 1., delta=1e-10)
        scaled = op.means(n, T, c, terms=("cia",), cia_rosseland_scale=10.)
        self.assertAlmostEqual(scaled["kappa_R"]/(10*gray), 1., delta=1e-10)
        self.assertAlmostEqual(scaled["kappa_P"]/gray, 1., delta=1e-10)

    def test_thomson_only_rosseland(self):
        n, T = 1e12, 1.5e4
        c = eos.composition(n, T)
        r = op.means(n, T, c, terms=("thomson",))
        self.assertAlmostEqual(r["kappa_R"]/(c["xe"]*n*op.SIGMA_T/eos.rho_of(n)), 1., delta=1e-10)
        self.assertEqual(r["kappa_P"], 0.)

    def test_harmonic_mean_bound(self):
        for n, T in STATES:
            c = eos.composition(n, T)
            r = op.means(n, T, c)
            x = op.frequency_grid(T)
            nu = x*op.KB*T/op.HP
            tot = sum(op.monochromatic(nu, n, T, c).values())
            w = x**4*np.exp(-x)/np.expm1(-x)**2
            arith = op._trapz(tot*w, x)/op._trapz(w, x)/eos.rho_of(n)
            self.assertLessEqual(r["kappa_R"], arith*(1+1e-12))
            self.assertAlmostEqual(sum(r["share_P"].values()), 1., delta=1e-9)
            self.assertAlmostEqual(sum(r["share_R"].values()), 1., delta=1e-9)

    def test_grid_convergence(self):
        for n, T in STATES:
            c = eos.composition(n, T)
            a = op.means(n, T, c)
            b = op.means(n, T, c, grid=op.frequency_grid(T, n=4800))
            self.assertAlmostEqual(a["kappa_P"]/b["kappa_P"], 1., delta=5e-3)
            self.assertAlmostEqual(a["kappa_R"]/b["kappa_R"], 1., delta=5e-3)


class Validity(unittest.TestCase):
    def test_ranges(self):
        self.assertEqual(op.out_of_range(3000.), [])
        self.assertIn("cia", op.out_of_range(350.))
        self.assertIn("hm_ff", op.out_of_range(1e3))
        self.assertIn("helium_ionization", op.out_of_range(2.5e4))

    def test_model_limited_rule(self):
        r = dict(out_of_range=["cia"], share_P=dict(cia=.5), share_R=dict(cia=.5))
        self.assertFalse(op.model_limited(r, 1e-3))      # thin: continuum does not matter
        self.assertTrue(op.model_limited(r, 1.))
        r = dict(out_of_range=["cia"], share_P=dict(cia=.005), share_R=dict(cia=.009))
        self.assertFalse(op.model_limited(r, 10.))
        r = dict(out_of_range=["helium_ionization"], share_P={}, share_R={})
        self.assertTrue(op.model_limited(r, 0.))


if __name__ == "__main__":
    unittest.main()
