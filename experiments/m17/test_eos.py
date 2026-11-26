"""Known-answer and consistency checks for the M17 EOS; code checks, not physical evidence."""
from math import exp, log, sqrt
import unittest

import numpy as np

from experiments.m14 import thermo as m14
from experiments.m17 import eos

STATES = [(1e4, 345.), (1e12, 900.), (1e16, 1500.), (1e18, 2000.), (1e20, 3000.),
          (1e21, 4500.), (1e22, 1e4), (1e15, 1.5e4), (1e10, 2e4)]


class Composition(unittest.TestCase):
    def test_closure_and_charge(self):
        for n, T in STATES:
            c = eos.composition(n, T)
            self.assertAlmostEqual(c["xa"]+2*c["x2"]+c["xp"]+c["xm"], 1., delta=1e-12)
            self.assertAlmostEqual(c["xe"], c["xp"]-c["xm"], delta=1e-15+1e-12*c["xp"])
            self.assertGreaterEqual(c["xe"], 0.)

    def test_saha_closed_form_in_the_atomic_limit(self):
        # Hot and dilute: H2 and H- negligible, xp^2 / (1 - xp) = S_H / n_H.
        n, T = 1e15, 1.5e4
        s = exp(eos.saha_constants(T)[0])/n
        xp = (-s+sqrt(s*s+4*s))/2
        c = eos.composition(n, T)
        self.assertLess(2*c["x2"]+c["xm"], 1e-8)
        self.assertAlmostEqual(c["xp"]/xp, 1., delta=1e-7)

    def test_ionization_limits(self):
        self.assertGreater(eos.composition(1e8, 2e4)["xp"], 1-1e-6)
        self.assertLess(eos.composition(1e18, 3000.)["xp"], 1e-10)

    def test_dissociation_matches_m14_when_ionization_is_negligible(self):
        for n, T in [(1e14, 1500.), (1e18, 2000.), (1e19, 2500.)]:
            self.assertAlmostEqual(eos.composition(n, T)["x2"]/m14.equilibrium_H2(n, T), 1., delta=1e-9)

    def test_chemical_potentials_balance_at_equilibrium(self):
        # Checks the Saha constants, M14's equilibrium constant and the entropy
        # weights against one another: mu(H2) = 2 mu(H), mu(H) = mu(H+) + mu(e),
        # mu(H-) = mu(H) + mu(e).
        for n, T in STATES[1:]:
            mu = eos.chemical_potentials(n, T, eos.composition(n, T))
            self.assertAlmostEqual(mu["x2"], 2*mu["xa"], delta=1e-7)
            if np.isfinite(mu["xp"]):
                self.assertAlmostEqual(mu["xa"], mu["xp"]+mu["xe"], delta=1e-7)
                self.assertAlmostEqual(mu["xm"], mu["xa"]+mu["xe"], delta=1e-7)


class Energy(unittest.TestCase):
    def test_thermal_energy_matches_m14_without_ions(self):
        for T, x in [(300., .5), (2000., .3), (5000., .01)]:
            c = dict(x2=x, xp=0., xm=0.)
            self.assertAlmostEqual(eos.thermal_energy_per_H(T, c)/(eos.KB*m14.thermal_energy_over_kb(T, x)), 1., delta=1e-12)

    def test_binding_energies_counted_once(self):
        T = 3000.
        base = eos.energy_per_gram(T, dict(x2=0., xp=0., xm=0.))*eos.MASS_PER_H
        mol = eos.energy_per_gram(T, dict(x2=.5, xp=0., xm=0.))*eos.MASS_PER_H
        ion = eos.energy_per_gram(T, dict(x2=0., xp=1., xm=0.))*eos.MASS_PER_H
        _, mean, _ = m14.partition(T)
        # Thermal parts differ by particle count and H2 levels; binding is the rest.
        thermal_mol = eos.KB*(1.5*(.5+eos.HE_PER_H)*T+.5*mean)
        thermal_atom = eos.KB*1.5*(1+eos.HE_PER_H)*T
        thermal_ion = eos.KB*1.5*(2+eos.HE_PER_H)*T
        self.assertAlmostEqual((mol-thermal_mol)-(base-thermal_atom), -.5*eos.E_DISS, delta=1e-6*eos.E_DISS)
        self.assertAlmostEqual((ion-thermal_ion)-(base-thermal_atom), eos.CHI_H, delta=1e-6*eos.CHI_H)

    def test_temperature_inversion(self):
        for n, T in STATES:
            c = eos.composition(n, T)
            self.assertAlmostEqual(eos.temperature_from_energy(eos.energy_per_gram(T, c), n, c)/T, 1., delta=1e-10)


class AdiabaticIndex(unittest.TestCase):
    def test_atomic_limit_is_five_thirds(self):
        for T in (500., 5000.):
            self.assertAlmostEqual(eos.gamma_frozen(T, dict(x2=0., xp=0., xm=0.)), 5/3, delta=1e-12)

    def test_molecular_limit_is_seven_fifths(self):
        # Pure H2 (no He) once rotation is classical and vibration frozen.
        _, _, cv = m14.partition(500.)
        self.assertAlmostEqual(1+.5/(.75+.5*cv), 7/5, delta=.005*7/5)
        # The He mixture against its classical value.
        n = .5+eos.HE_PER_H
        expected = 1+n/(1.5*n+.5)
        self.assertAlmostEqual(eos.gamma_frozen(500., dict(x2=.5, xp=0., xm=0.)), expected, delta=.005*expected)

    def test_dissociation_dip(self):
        for n in (1e16, 1e18, 1e20, 1e22):
            Ts = np.linspace(1200., 9000., 40)
            g = [eos.gamma_equilibrium(n, T) for T in Ts]
            i = int(np.argmin(g))
            self.assertLess(g[i], 4/3)
            f_mol = 2*eos.composition(n, Ts[i])["x2"]
            self.assertTrue(.05 < f_mol < .99, (n, Ts[i], f_mol))

    def test_equilibrium_equals_frozen_far_from_reactions(self):
        n, T = 1e4, 345.
        self.assertAlmostEqual(eos.gamma_equilibrium(n, T), eos.gamma_frozen(T, eos.composition(n, T)), delta=1e-5)
        n, T = 1e8, 2e4
        self.assertAlmostEqual(eos.gamma_equilibrium(n, T), eos.gamma_frozen(T, eos.composition(n, T)), delta=1e-3)


class Entropy(unittest.TestCase):
    def test_entropy_is_constant_on_an_equilibrium_adiabat(self):
        for n, T in [(1e12, 900.), (1e18, 2500.), (1e21, 4500.), (1e22, 1e4)]:
            n1 = n*exp(1e-3)
            rho, rho1 = eos.rho_of(n), eos.rho_of(n1)
            c0 = eos.composition(n, T)
            p0 = eos.pressure(n, T, c0)
            e0 = eos.energy_per_gram(T, c0)
            p1 = p0
            from scipy.optimize import brentq
            for _ in range(5):
                work = .5*(p0/rho**2+p1/rho1**2)*(rho1-rho)
                T1 = brentq(lambda t: eos.equilibrium_energy_per_gram(n1, t)-(e0+work), .5*T, 2*T, xtol=1e-13*T)
                p1 = eos.pressure(n1, T1, eos.composition(n1, T1))
            s0 = eos.entropy_per_gram_over_R(n, T, c0)
            s1 = eos.entropy_per_gram_over_R(n1, T1, eos.composition(n1, T1))
            self.assertAlmostEqual(s1-s0, 0., delta=1e-6*abs(s0), msg=(n, T, s0, s1))

    def test_helium_flag(self):
        self.assertFalse(eos.helium_limited(1.9e4))
        self.assertTrue(eos.helium_limited(2.1e4))


if __name__ == "__main__":
    unittest.main()
