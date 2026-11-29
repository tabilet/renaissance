"""Host-halo profiles (plan.json known_answer_tests.halo.profiles and physics.host_halo).

Code checks only; they are not physical evidence.
"""
import unittest

import numpy as np
from scipy.integrate import quad

from experiments.m19 import halo as hl

XS = np.geomspace(1e-8, 1e2, 41)


def _quad_mass(h, r):
    rs = h.r_scale
    f = lambda lr: 4*np.pi*np.exp(3*lr)*float(h.density(np.array([np.exp(lr)]))[0])
    lo = np.log(1e-16*rs)
    # Below 1e-16 r_s the mass is below 1e-16 of M(1e-8 r_s) for both profiles.
    edges = np.r_[lo, np.log(np.geomspace(1e-14*rs, r, 12))]
    return sum(quad(f, a, b, epsabs=0., epsrel=1e-13, limit=200)[0] for a, b in zip(edges[:-1], edges[1:]))


class ProfilesTest(unittest.TestCase):
    def test_mass_against_quadrature(self):
        for profile in ("nfw", "burkert"):
            h = hl.pilot(profile)
            for x in XS:
                r = x*h.r_scale
                m = float(h.mass(np.array([r]))[0])
                self.assertAlmostEqual(m/_quad_mass(h, r), 1., delta=1e-8, msg=(profile, x))

    def test_gravity_is_minus_dphi_dr(self):
        for profile in ("nfw", "burkert"):
            h = hl.pilot(profile)
            r = XS*h.r_scale
            e = 1e-4
            dpsi = (h.psi(r*(1+e))-h.psi(r*(1-e)))/(2*e*r)
            np.testing.assert_allclose(dpsi, h.gravity(r), rtol=1e-6, err_msg=profile)

    def test_psi_is_phi_minus_central_value(self):
        for profile in ("nfw", "burkert"):
            h = hl.pilot(profile)
            for x in (1e-3, .03, .05, .07, 1., 30.):
                r = x*h.r_scale
                got = float(h.psi(np.array([r]))[0])+h.phi0()
                self.assertAlmostEqual(got/h.phi(r), 1., delta=1e-12, msg=(profile, x))
            # Series and closed form meet at the branch point.
            x = hl.SERIES_X
            lo, hi = h.psi(np.array([x*(1-1e-12), x*(1+1e-12)])*h.r_scale)
            self.assertAlmostEqual(hi/lo, 1., delta=1e-11)

    def test_m200_and_overdensity(self):
        for profile in ("nfw", "burkert"):
            h = hl.pilot(profile)
            self.assertAlmostEqual(float(h.mass(np.array([h.r200]))[0])/h.m200, 1., delta=1e-13)
            mean = h.m200/(4*np.pi/3*h.r200**3)
            self.assertAlmostEqual(mean/(200*hl.critical_density(23.794245570062)), 1., delta=1e-13)

    def test_pilot_values(self):
        """The plan's pilot halo numbers (computed at freeze from the definitions)."""
        h = hl.pilot()
        self.assertAlmostEqual(h.r200/hl.PC, 125.29, delta=.005)
        self.assertAlmostEqual(h.r_scale/hl.PC, 62.65, delta=.005)
        self.assertAlmostEqual(float(h.mass(np.array([2.3974163506*hl.PC]))[0])/hl.MSUN, 1612., delta=.5)

    def test_acceleration_work_is_exact(self):
        h = hl.pilot()
        r0 = np.geomspace(1e-9, 1e-1, 30)*h.r_scale
        for step in (1e-3, -1e-2, 1e-5):
            r1 = r0*(1+step)
            a = h.acceleration(r0, r1)
            np.testing.assert_allclose(-a*(r1-r0), h.psi(r1)-h.psi(r0), rtol=1e-12)
        # Coinciding positions use the gradient.
        a = h.acceleration(r0, r0*(1+1e-7))
        np.testing.assert_allclose(a, -h.gravity(.5*(r0+r0*(1+1e-7))), rtol=0., atol=0.)
        np.testing.assert_allclose(h.acceleration(r0, r0*(1+2e-6)), -h.gravity(r0), rtol=1e-5)


if __name__ == "__main__":
    unittest.main()
