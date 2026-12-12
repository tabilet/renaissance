"""Known-answer tests for M19's collapse wrapper (plan.json known_answer_tests: halo, host_off,
starting_profiles, ledger_all).

Code checks only; a passing test is not evidence for a physical result.
Tolerances are the plan's; the set-up choices are stated in each test and in the README.
"""
import os
import tempfile
import unittest
from math import pi, sqrt

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

from experiments.m17 import collapse as cl
from experiments.m19 import collapse as c19, eos, halo as hl, vec

G = c19.G
ENVELOPES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "m14", "envelopes.json")


class Track:
    """Largest |W(t) - W(0)|, W = self-gravity + halo energy, for the plan's ledger scale."""

    def __init__(self, model):
        self.W0 = self._w(model)
        self.dW = 0.

    @staticmethod
    def _w(model):
        e = model.energy()
        return e["gravitational"]+(e["halo"] if model.host.acting else 0.)

    def __call__(self, model):
        self.dW = max(self.dW, abs(self._w(model)-self.W0))
        return abs(model.energy()["total"]-model.E0)/max(self.dW, 1e-300)


def rms_residual(model):
    _, _, th, gr, _ = model.forces_now()
    return float(np.sqrt(np.mean(((th+gr)/(np.abs(th)+np.abs(gr)))**2)))


def halo_sphere(self_gravity, N=256, inner=.1, cs=1e5):
    """Isothermal gas in the pilot NFW halo to the pilot cloud's radius R, from the
    hydrostatic ODE d ln rho / dr = -(g_halo + G M / r^2) / cs^2 (the self term only with
    self-gravity); without self-gravity this is rho_c exp(-psi / cs^2). Edges: 0, then
    log-spaced in r from inner x R. Set-up choices, as M17's polytrope test: the edge
    pressure puts the outer edge in discrete balance, and (M19) the central shell's mass is
    set so that edge 1 is in discrete balance. M17's dual-mass split (CENTRAL_SHARE) balances
    gravity that rises linearly from the centre; the NFW cusp's halo gravity is nearly
    constant there, which leaves edge 1 10% out of balance (rms 6e-3 at N = 256) without it.
    rho_c: 1e-20 g cm^-3 without self-gravity; with it, cs / sqrt(4 pi G rho_c) = R / 3."""
    h = hl.pilot()
    R = 2.3974163506*hl.PC
    rho_c = (cs/(R/3))**2/(4*pi*G) if self_gravity else 1e-20

    def rhs(r, y):
        g = h.gravity(np.array([r]))[0]+(G*y[1]/r**2 if self_gravity else 0.)
        return [-g/cs**2, 4*pi*r*r*rho_c*np.exp(y[0])]
    r0 = 1e-8*R
    sol = solve_ivp(rhs, (r0, R), [0., 4*pi/3*rho_c*r0**3], rtol=1e-12, atol=[1e-14, 1e-30*R**3*rho_c],
                    dense_output=True, method="DOP853")
    r = np.r_[0., np.geomspace(inner*R, R, N)]
    dm = np.diff(np.r_[0., sol.sol(r[1:])[1]])
    r1, V1 = r[1], c19.VOL*r[1]**3
    rho1 = dm[1]/(c19.VOL*(r[2]**3-r1**3))
    gh = float(h.gravity(np.array([r1]))[0])

    def balance(d0):
        g = gh+(G*d0/r1**2 if self_gravity else 0.)
        return 4*pi*r1**2*cs*cs*(d0/V1-rho1)-g*(cl.CENTRAL_SHARE*d0+.5*dm[1])
    dm[0] = brentq(balance, .5*dm[0], 2*dm[0], xtol=1e-14*dm[0], rtol=1e-15)
    M = float(np.sum(dm))
    rho = dm/(c19.VOL*np.diff(r**3))
    gR = float(h.gravity(np.array([R]))[0])+(G*M/R**2 if self_gravity else 0.)
    p_out = cs*cs*rho[-1]-gR*.5*dm[-1]/(4*pi*R**2)
    ph = c19.Physics(eos="isothermal", sound_speed=cs, chemistry=False, radiation=False, lines=False)
    return c19.Collapse(r, np.zeros(N+1), dm, physics=ph, host=c19.Host("acting", h),
                        self_gravity=self_gravity, p_out=p_out)


class HaloHydrostatic(unittest.TestCase):
    """Held for five sound-crossing times: rms force residual <= 1e-3 at the start and
    <= 5e-3 throughout, central density drift <= 1%; ledger <= 1e-2 (ledger_all)."""

    def _hold(self, self_gravity):
        model = halo_sphere(self_gravity)
        self.assertLessEqual(rms_residual(model), 1e-3)
        self.assertGreater(model.density()[0]/model.density()[-1], 10.)   # the halo shapes the gas
        tsc = float(np.sum(np.diff(model.r)/model.sound_speed()))
        rho0 = model.density()[0]
        track = Track(model)
        worst = drift = ledger = 0.
        while model.t < 5*tsc:
            model.step()
            if model.steps % 10 == 0:
                worst = max(worst, rms_residual(model))
                drift = max(drift, abs(model.density()[0]/rho0-1))
                ledger = max(ledger, track(model))
        self.assertLessEqual(worst, 5e-3)
        self.assertLessEqual(drift, .01)
        self.assertLessEqual(ledger, 1e-2)

    def test_without_self_gravity(self):
        self._hold(False)

    def test_self_gravitating(self):
        self._hold(True)


def dense_cloud(N=64, n=1e10, T=300., x2=.3, jeans=4., physics=c19.Physics(), host=c19.Host(), xe=1e-8):
    """M17's dense_cloud test set-up with M19's EOS."""
    rho = n*eos.MASS_PER_H
    c, _ = vec.composition(np.array([n]), np.array([T]))
    cs2 = vec.pressure(rho, T, c)[0]/rho
    MJ = (pi*cs2/G)**1.5/sqrt(rho)
    M = jeans*MJ
    R = (M/(c19.VOL*rho))**(1/3)
    m = cl.mass_grid(N, M, 1e-5*M)
    r = R*(m/M)**(1/3)
    return c19.Collapse(r, np.zeros(N+1), np.diff(m), T=T, x2=x2, xe=xe, physics=physics, host=host)


def matched_halo(profile, mass, radius):
    """A halo with r_s = the cloud radius, c = 2 and M(< radius) = the gas mass."""
    unit = hl.Halo(profile, 1., 2*radius, 2.)
    return hl.Halo(profile, mass/float(unit.mass(np.array([radius]))[0]), 2*radius, 2.)


class HaloLedger(unittest.TestCase):
    def test_adiabatic_collapse_with_halo_conserves_energy(self):
        """Radiation and chemistry off; halo acting with as much mass inside the cloud as the gas."""
        ph = c19.Physics(chemistry=False, radiation=False, lines=False)
        for profile in ("nfw", "burkert"):
            gas = dense_cloud(physics=ph)
            host = c19.Host("acting", matched_halo(profile, float(np.sum(gas.dm)), gas.r[-1]))
            model = dense_cloud(physics=ph, host=host)
            tff = sqrt(3*pi/(32*G*model.density()[0]))
            track = Track(model)
            halo0 = model.energy()["halo"]
            worst = 0.
            while model.t < tff:
                model.step()
                worst = max(worst, track(model))
            self.assertGreater(model.density()[0], 10*1e10*eos.MASS_PER_H, profile)   # it did collapse
            self.assertGreater(abs(model.energy()["halo"]-halo0), .1*track.dW, profile)  # the halo did work
            self.assertLessEqual(worst, 1e-3, profile)

    def test_halo_speeds_collapse(self):
        ph = c19.Physics(chemistry=False, radiation=False, lines=False)
        gas = dense_cloud(physics=ph)
        model = dense_cloud(physics=ph, host=c19.Host("acting", matched_halo("nfw", float(np.sum(gas.dm)),
                                                                             gas.r[-1])))
        for _ in range(300):
            gas.step()
        while model.t < gas.t:
            model.step()
        self.assertGreater(model.density()[0], gas.density()[0])


class HostOff(unittest.TestCase):
    """Pilot cloud, N = 64, 2000 steps, full physics."""

    @classmethod
    def setUpClass(cls):
        e = cl.envelope(64, envelope_file=ENVELOPES)
        cls.m17 = cl.Collapse(e["r"], e["v"], e["dm"], T=e["T"], x2=e["x2"], xe=e["xe"])
        s = c19.pilot_cloud(64)
        cls.off = c19.build(s, helium=False)
        cls.none = c19.build(s)
        cls.control = c19.build(s, host=c19.Host("control", hl.pilot()))
        cls.hottest = 0.
        for _ in range(2000):
            for m in (cls.m17, cls.off, cls.none, cls.control):
                m.step()
            cls.hottest = max(cls.hottest, float(cls.none.T.max()))

    def test_control_equals_none(self):
        for a in self.none._ARRAYS:
            np.testing.assert_array_equal(getattr(self.control, a), getattr(self.none, a), err_msg=a)
        for a in self.none._SCALARS:
            if a != "E0":
                self.assertEqual(getattr(self.control, a), getattr(self.none, a), a)
        self.assertNotEqual(self.control.energy()["halo"], 0.)   # booked, not acting

    def _close(self, model, tol):
        for a in ("r", "v", "u", "T"):
            x, y = getattr(self.m17, a), getattr(model, a)
            np.testing.assert_allclose(y, x, rtol=tol, atol=0., err_msg=a)

    def test_helium_off_reproduces_m17(self):
        self._close(self.off, 1e-12)

    def test_helium_on_reproduces_m17_cold(self):
        self.assertLess(self.hottest, 4000.)
        self._close(self.none, 1e-9)

    def test_helium_on_cold_equilibrium_shells(self):
        """Beyond the plan's case: equilibrium chemistry below 4000 K (M17's dense equilibrium cloud)."""
        n, T = 1e17, 2000.
        c, _ = vec.composition(np.array([n]), np.array([T]))
        kw = dict(N=48, n=n, T=T, x2=float(c["x2"][0]), jeans=10.)
        model = dense_cloud(**kw)
        rho = n*eos.MASS_PER_H
        cs2 = vec.pressure(rho, T, c)[0]/rho
        M = 10*(pi*cs2/G)**1.5/sqrt(rho)
        m = cl.mass_grid(48, M, 1e-5*M)
        r = (M/(cl.VOL*rho))**(1/3)*(m/M)**(1/3)
        ref = cl.Collapse(r, np.zeros(49), np.diff(m), T=T, x2=kw["x2"], xe=1e-8)
        self.assertTrue(model.equilibrium.all() and ref.equilibrium.all())
        for _ in range(300):
            ref.step()
            model.step()
        self.assertLess(model.T.max(), 4000.)
        self.assertTrue(model.equilibrium.any())
        for a in ("r", "v", "u", "T"):
            np.testing.assert_allclose(getattr(model, a), getattr(ref, a), rtol=1e-9, atol=0., err_msg=a)


class HeliumLedger(unittest.TestCase):
    def test_full_physics_ledger_through_helium_ionization(self):
        """ledger_all with helium ionizing: equilibrium shells at 1e20 cm^-3 and 3e4 K."""
        n, T = 1e20, 3e4
        c, _ = vec.composition(np.array([n]), np.array([T]))
        model = dense_cloud(N=48, n=n, T=T, x2=float(c["x2"][0]), jeans=10., xe=float(c["xe"][0]))
        self.assertTrue(model.equilibrium.all())
        self.assertGreater(float(model.y1[0]), .01*eos.HE_PER_H)
        tff = sqrt(3*pi/(32*G*model.density()[0]))
        track = Track(model)
        worst = 0.
        y2 = 0.
        while model.t < .9*tff:
            model.step()
            worst = max(worst, track(model))
            y2 = max(y2, float(model.y2.max()))
        self.assertLessEqual(worst, 1e-2)
        self.assertGreater(model.radiated, 0.)
        e = vec.energy_per_gram(model.T, model.comp())
        np.testing.assert_allclose(e, model.u, rtol=1e-9)   # helium's energy is inside u


class StartingProfiles(unittest.TestCase):
    def test_mass_radius_velocity_and_spin(self):
        M, R = 1e3*c19.MSUN, .5*c19.PC
        for N in (64, 512):
            for density in ("uniform", "bonnor_ebert_like"):
                s = c19.cloud(N, mass=M, radius=R, T=300., x2=1e-3, xe=1e-6, density=density, v_edge=-2e5,
                              omega=1e-14)
                self.assertAlmostEqual(np.sum(s["dm"])/M, 1., delta=1e-12)
                self.assertEqual(s["r"][-1], R)
                self.assertEqual(s["r"][0], 0.)
                self.assertAlmostEqual(s["dm"][0]/(2e-5*c19.MSUN*256/N), 1., delta=1e-12)
                np.testing.assert_allclose(s["v"], -2e5*s["r"]/R, rtol=1e-12, atol=0.)
                r0, r1 = s["r"][:-1], s["r"][1:]
                # Rigid rotation, mass-averaged over a uniform shell: <r^2> = (3/5)(r1^5 - r0^5)/(r1^3 - r0^3).
                j = 1e-14*(2/3)*(3/5)*(r1**5-r0**5)/(r1**3-r0**3)
                np.testing.assert_allclose(s["j"], j, rtol=1e-12)
                if density == "uniform":
                    np.testing.assert_allclose(s["dm"]/np.diff(s["r"]**3), M/R**3, rtol=1e-9)
        static = c19.cloud(64, mass=M, radius=R, T=300., x2=1e-3, xe=1e-6)
        self.assertEqual(float(np.max(np.abs(static["v"]))), 0.)
        self.assertEqual(float(np.max(np.abs(static["j"]))), 0.)

    def test_pilot_matches_m17(self):
        for density in ("uniform", "bonnor_ebert_like"):
            s, e = c19.pilot_cloud(512, density=density), cl.envelope(512, density, envelope_file=ENVELOPES)
            for k in ("r", "v", "dm"):
                np.testing.assert_allclose(s[k], e[k], rtol=1e-12, atol=0., err_msg=(density, k))
            for k in ("T", "x2", "xe"):
                self.assertEqual(s[k], e[k])


class Restart(unittest.TestCase):
    def test_save_load_continues_identically(self):
        model = dense_cloud(N=32, n=1e20, T=3e4, x2=1e-6, jeans=10., xe=.9,
                            host=c19.Host("acting", hl.Halo("burkert", 1e33, 1e14, 3.)))
        for _ in range(20):
            model.step()
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "state.npz")
            model.save(path)
            again = c19.Collapse.load(path)
        self.assertEqual(again.host, model.host)
        self.assertTrue(again.helium)
        for _ in range(20):
            model.step()
            again.step()
        for a in model._ARRAYS:
            np.testing.assert_array_equal(getattr(again, a), getattr(model, a), err_msg=a)

    def test_limitations_report_reasons(self):
        model = dense_cloud(N=16, n=1e22, T=1e5, x2=1e-8, jeans=10., xe=1.)
        why = model.limitations()
        flags = model.model_limited()
        self.assertEqual(len(why), 16)
        np.testing.assert_array_equal(flags, [bool(w) for w in why])
        cold = dense_cloud(N=16)
        self.assertFalse(cold.model_limited().any())


if __name__ == "__main__":
    unittest.main()
