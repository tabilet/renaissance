"""Known-answer tests for the scalar helium EOS (plan.json known_answer_tests.helium_saha).

Code checks only; they are not physical evidence.
"""
import hashlib
import json
import unittest
from math import exp, log
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from experiments.m14 import thermo as m14
from experiments.m17 import eos as m17
from experiments.m19 import eos

ROOT = Path(__file__).resolve().parents[2]
PLAN = json.loads((Path(__file__).with_name("plan.json")).read_text())
HE = eos.HE_PER_H


class ReuseTest(unittest.TestCase):
    def test_reused_modules_unchanged(self):
        for path, sha in PLAN["inputs"]["reused_code_sha256"].items():
            self.assertEqual(hashlib.sha256((ROOT/path).read_bytes()).hexdigest(), sha, path)


class HeliumLimitsTest(unittest.TestCase):
    def test_neutral_limit(self):
        for T in (300., 1000., 2000., 2500.):
            for n in 10**np.arange(-2., 24.01, 1.):
                c = eos.composition(n, T)
                self.assertLessEqual(c["y1"]+c["y2"], 1e-20*HE, (n, T))

    def test_ionized_limit(self):
        for n in 10**np.arange(-2., 4.01, 1.):
            c = eos.composition(n, 1e6)
            self.assertGreaterEqual(c["y2"], .999999*HE, n)
            self.assertGreaterEqual(c["xp"], .999999, n)

    def test_helium_off_is_m17(self):
        for n, T in ((1e4, 345.), (1e18, 2e4), (1e22, 1e5)):
            c, c17 = eos.composition(n, T, helium=False), m17.composition(n, T)
            for k, v in c17.items():
                self.assertEqual(c[k], v)
            self.assertEqual(c["y1"]+c["y2"], 0.)


class SahaAndChargeTest(unittest.TestCase):
    def test_ratios_closure_and_charge(self):
        for T in np.geomspace(3000., 1e6, 25):
            ln_sh, ln_sm = m17.saha_constants(T)
            l1, l2 = eos.saha_helium(T)
            K = m14.equilibrium_constant(T)
            for n in 10**np.arange(-2., 24.01, 1.):
                c = eos.composition(n, T)
                xa, x2, xp, xm, xe, y1, y2 = (c[k] for k in ("xa", "x2", "xp", "xm", "xe", "y1", "y2"))
                y0 = c["y0"]
                msg = (n, T)
                self.assertLessEqual(abs(y0+y1+y2-HE), 1e-15*HE, msg)
                self.assertLessEqual(abs(xp-xm+y1+2*y2-xe), 1e-12*.25, msg)
                self.assertLessEqual(abs(xa+2*x2+xp+xm-1), 1e-10, msg)
                if xp > 1e-290 and xa > 1e-290:
                    self.assertAlmostEqual(log(xp)+log(xe*n)-log(xa)-ln_sh, 0., delta=1e-10*(1+abs(ln_sh)), msg=msg)
                if xm > 1e-290 and xa > 1e-290:
                    self.assertAlmostEqual(log(xm)-log(xa*xe*n)-ln_sm, 0., delta=1e-10*(1+abs(ln_sm)), msg=msg)
                if x2 > 1e-290 and xa > 1e-290 and x2 <= .25:
                    self.assertAlmostEqual(x2/(xa*xa*n*K), 1., delta=1e-10, msg=msg)
                if y1 > 1e-290 and y0 > 1e-290:
                    self.assertAlmostEqual(log(y1)+log(xe*n)-log(y0)-l1, 0., delta=1e-10*(1+abs(l1)), msg=msg)
                if y2 > 1e-290 and y1 > 1e-290:
                    self.assertAlmostEqual(log(y2)+log(xe*n)-log(y1)-l2, 0., delta=1e-10*(1+abs(l2)), msg=msg)

    def test_saha_constants(self):
        T = 4e4
        nq = (2*np.pi*eos.M_E*eos.KB*T/eos.PLANCK**2)**1.5
        l1, l2 = eos.saha_helium(T)
        self.assertAlmostEqual(exp(l1)/(4*nq*exp(-eos.CHI_HE1/(eos.KB*T))), 1., delta=1e-12)
        self.assertAlmostEqual(exp(l2)/(nq*exp(-eos.CHI_HE2/(eos.KB*T))), 1., delta=1e-12)
        self.assertAlmostEqual(eos.CHI_HE1/1.602176634e-12, 24.587389, delta=1e-9)
        self.assertAlmostEqual(eos.CHI_HE2/1.602176634e-12, 54.417763, delta=1e-9)


class EnergyOnceTest(unittest.TestCase):
    def test_energy_counted_once(self):
        ev = 1.602176634e-12
        for T in np.geomspace(3000., 1e6, 13):
            for n in 10**np.arange(-2., 24.01, 2.):
                c = eos.composition(n, T)
                chem = (-c["x2"]*4.48*ev+c["xp"]*13.598434*ev-c["xm"]*.754195*ev
                        +c["y1"]*24.587389*ev+c["y2"]*(24.587389+54.417763)*ev)
                thermal = eos.thermal_energy_per_H(T, c)
                got = eos.energy_per_gram(T, c)*eos.MASS_PER_H-thermal
                # Relative to the energy per H; a double count would be off by |chem|.
                self.assertAlmostEqual(got, chem, delta=1e-12*(abs(chem)+thermal), msg=(n, T))
                self.assertAlmostEqual(eos.chemical_energy_per_H(c), chem, delta=1e-12*abs(chem), msg=(n, T))

    def test_adiabat_entropy(self):
        """A reversible equilibrium adiabat across H, He I and He II ionization keeps s constant."""
        n, T = 1e16, 3000.
        c = eos.composition(n, T)
        s0 = eos.entropy_per_gram_over_R(n, T, c)
        e0 = eos.energy_per_gram(T, c)
        steps = 2000
        h = log(10)/steps
        p, rho = eos.pressure(n, T, c), eos.rho_of(n)
        seen = dict(y1=0., y2=0., xp=0.)
        for _ in range(8*steps):
            n1 = n*exp(h)
            rho1 = eos.rho_of(n1)
            p1 = p
            for _ in range(3):
                work = .5*(p/rho**2+p1/rho1**2)*(rho1-rho)
                T1 = brentq(lambda t: eos.equilibrium_energy_per_gram(n1, t)-(e0+work), .9*T, 1.2*T,
                            xtol=1e-13*T, rtol=1e-14)
                c1 = eos.composition(n1, T1)
                p1 = eos.pressure(n1, T1, c1)
            e0 += work
            n, T, p, rho = n1, T1, p1, rho1
            for k in seen:
                seen[k] = max(seen[k], c1[k])
        s = eos.entropy_per_gram_over_R(n, T, c1)
        self.assertLessEqual(abs(s-s0), 1e-5*abs(s0))
        # The path crosses all three ionizations.
        self.assertGreater(seen["xp"], .9)
        self.assertGreater(seen["y1"], .5*HE)
        self.assertGreater(seen["y2"], .9*HE)


class IdealGasLimitTest(unittest.TestCase):
    def test_flags(self):
        c = eos.composition(1e4, 1e4)
        self.assertFalse(eos.ideal_gas_limited(1e4, 1e4, c))
        self.assertTrue(eos.ideal_gas_limited(1e4, 1.1e6, eos.composition(1e4, 1.1e6)))
        cold = dict(xa=0., x2=0., xp=1., xm=0., xe=1., y1=0., y2=0.)
        # Degenerate: n_e lambda^3 / 2 >= 1 at n_e = 1e26, T = 1e4 K.
        self.assertGreaterEqual(eos.electron_degeneracy(1e26, 1e4, cold), 1.)
        self.assertTrue(eos.ideal_gas_limited(1e26, 1e4, cold))
        # Gamma_e = e^2 / (a k T) at n_e = 1e24, T = 1e4: a = (3 / 4 pi 1e24)^(1/3).
        a = (3/(4*np.pi*1e24))**(1/3)
        self.assertAlmostEqual(eos.electron_coupling(1e24, 1e4, cold), eos.E_CHARGE**2/(a*eos.KB*1e4), delta=1e-12)


if __name__ == "__main__":
    unittest.main()
