"""Known-answer tests for the M17 collapse code (plan.json known_answer_tests).

Code checks only: a passing test is not evidence for a physical result.
Tolerances are the plan's, frozen before any code; the set-up choices
(grids, truncation, perturbations) are stated in each test and in the README.
"""
from math import exp, log, pi, sqrt
import os
import unittest

import numpy as np
from scipy.linalg import solve_banded

from experiments.m12 import cooling as m12
from experiments.m02.onezone import MYR
from experiments.m14 import spatial, thermo as m14
from experiments.m17 import collapse as cl, eos, vec

G = cl.G


class Track:
    """Largest |E_grav(t) - E_grav(0)| seen, for the plan's ledger scale."""

    def __init__(self, model):
        self.W0 = model.energy()["gravitational"]
        self.dW = 0.

    def __call__(self, model):
        self.dW = max(self.dW, abs(model.energy()["gravitational"]-self.W0))
        return abs(model.energy()["total"]-model.E0)/max(self.dW, 1e-300)


def polytrope(n_index, N=256, truncate=.7, inner=.1):
    """Lane-Emden polytrope truncated at truncate * xi_1, edges log-spaced in radius
    from inner * xi_max; masses from the dense Lane-Emden solution; external
    pressure set so the outer edge is in discrete balance."""
    le = cl.LaneEmden(n_index)
    x1 = le.xi1*truncate
    M, R = cl.MSUN, 7e10
    a = R/le.xi1
    rho_c = M/(4*pi*a**3*le.mass(le.xi1)[0])
    K = 4*pi*G*a**2*rho_c**(1-1/n_index)/(n_index+1)
    xe = np.r_[0., np.geomspace(inner*x1, x1, N)]
    m = le.mass(xe)*4*pi*a**3*rho_c
    m[0] = 0.
    r = xe*a
    dm = np.diff(m)
    rho = dm/(cl.VOL*np.diff(r**3))
    gam = 1+1/n_index
    p = K*rho**gam
    p_out = p[-1]-G*m[-1]*.5*dm[-1]/(4*pi*r[-1]**4)
    return cl.Collapse(r, np.zeros(N+1), dm, u=p/((gam-1)*rho), p_out=p_out,
                       physics=cl.Physics(eos="ideal", gamma=gam, chemistry=False, radiation=False, lines=False))


def bonnor_ebert(xi_max, N, *, grid="logr", inner=.1, m1=1e-6, perturb=1.01, cs=2e4, rho_c=1e-19):
    """Isothermal sphere to xi_max bounded by its equilibrium edge pressure (set so
    the outer edge is in discrete balance), then compressed homologously so every
    density rises by perturb; the external pressure is not changed."""
    le = cl.LaneEmden(None, xi_max=xi_max)
    a = cs/sqrt(4*pi*G*rho_c)
    if grid == "logr":
        xe = np.r_[0., np.geomspace(inner*xi_max, xi_max, N)]
    else:
        mt = le.mass(xi_max)[0]
        xe = le.xi_of_mass(np.r_[0., np.geomspace(m1*mt, mt, N)])
        xe[-1] = xi_max
    m = le.mass(xe)*4*pi*a**3*rho_c
    m[0] = 0.
    r = xe*a
    dm = np.diff(m)
    rho = dm/(cl.VOL*np.diff(r**3))
    p_out = cs*cs*rho[-1]-G*m[-1]*.5*dm[-1]/(4*pi*r[-1]**4)
    r = r*perturb**(-1/3)
    model = cl.Collapse(r, np.zeros(N+1), dm, p_out=p_out,
                        physics=cl.Physics(eos="isothermal", sound_speed=cs, chemistry=False,
                                           radiation=False, lines=False))
    return model, dict(a=a, rho_c=rho_c, cs=cs, R=r[-1], edge_density=rho[-1])


def rms_residual(model):
    _, _, th, gr, _ = model.forces_now()
    return float(np.sqrt(np.mean(((th+gr)/(np.abs(th)+np.abs(gr)))**2)))


class Polytropes(unittest.TestCase):
    """n = 1.5 and 3 held for five sound-crossing times: rms force residual <= 1e-3 at
    the start and <= 5e-3 throughout, central density drift <= 1%."""

    def _hold(self, n_index):
        model = polytrope(n_index)
        self.assertLessEqual(rms_residual(model), 1e-3)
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
        return worst, drift

    def test_n_1_5(self):
        self._hold(1.5)

    def test_n_3(self):
        self._hold(3.)


class BonnorEbert(unittest.TestCase):
    def test_stable_xi_5_holds(self):
        model, s = bonnor_ebert(5., 256)
        tsc = s["R"]/s["cs"]
        rho0 = model.density()[0]/1.01
        track = Track(model)
        worst = ledger = 0.
        while model.t < 5*tsc:
            model.step()
            if model.steps % 10 == 0:
                worst = max(worst, abs(model.density()[0]/rho0-1))
                ledger = max(ledger, track(model))
        self.assertLessEqual(worst, .05)
        self.assertLessEqual(ledger, 1e-2)

    def test_unstable_xi_8_collapses(self):
        # Plan amendment 1 (b): x100 from +1% within 15 central free-fall times.
        model, s = bonnor_ebert(8., 256, inner=.03)
        tff = sqrt(3*pi/(32*G*s["rho_c"]))
        rho0 = model.density()[0]/1.01
        track = Track(model)
        ledger = 0.
        while model.t < 15*tff and model.density()[0] < 100*rho0:
            model.step()
            if model.steps % 10 == 0:
                ledger = max(ledger, track(model))
        self.assertGreaterEqual(model.density()[0], 100*rho0)
        self.assertLess(model.t, 15*tff)
        self.assertLessEqual(max(ledger, track(model)), 1e-2)

    def test_xi_8_eigenmode_grows_at_the_linear_rate(self):
        # Plan amendment 1 (a). Independent of the code: the radial wave equation for a
        # pressure-bounded isothermal sphere (Gamma_1 = 1, Lagrangian delta P = 0 at the
        # edge), sigma^2 = omega^2 / (4 pi G rho_c), solved by shooting.
        xmax = 8.
        mode = linear_mode(xmax)
        self.assertAlmostEqual(linear_mode(6.45)["sigma2"], 0., delta=1e-4)  # marginal sphere
        model, s = bonnor_ebert(xmax, 256, inner=.03, perturb=1.)
        twin, _ = bonnor_ebert(xmax, 256, inner=.03, perturb=1.)   # unperturbed reference
        a = s["a"]
        zeta = np.r_[0., mode["zeta"](model.r[1:]/a)]
        model.r = model.r-1e-4/3*zeta*a        # central compression 1e-4 (zeta = xi near 0)
        model.E0 = model.energy()["total"]
        tff = sqrt(3*pi/(32*G*s["rho_c"]))
        growth = sqrt(-mode["sigma2"]*4*pi*G*s["rho_c"])
        dt = .8*min(model.timestep(), twin.timestep())
        ts, ds = [], []
        while model.t < 14*tff:
            model.step(dt)
            twin.step(dt)
            if model.steps % 20 == 0:
                ts.append(model.t)
                ds.append(model.density()[0]/twin.density()[0]-1)
        ts, ds = np.array(ts), np.array(ds)
        late = ts > 6*tff                       # after the stable modes' transient
        fit = np.polyfit(ts[late], np.log(ds[late]), 1)[0]
        self.assertAlmostEqual(fit/growth, 1., delta=.05)


def linear_mode(xmax):
    """Fundamental radial mode of the isothermal sphere bounded at xmax (see test)."""
    from scipy.integrate import solve_ivp
    from scipy.optimize import brentq

    def rhs(x, y, s2):
        psi, dpsi, z, w = y                 # w = e^-psi x^-2 d(x^2 z)/dx
        return [dpsi, np.exp(-psi)-2*dpsi/x, w*np.exp(psi)-2*z/x,
                -4/x*np.exp(-psi)*dpsi*z-s2*np.exp(-psi)*z]
    x0 = 1e-4
    y0 = [x0**2/6, x0/3, x0, 3*np.exp(-x0**2/6)]

    def solve(s2, dense=False):
        return solve_ivp(rhs, (x0, xmax), y0, args=(s2,), rtol=1e-11, atol=1e-14, method="DOP853",
                         dense_output=dense)
    grid = np.linspace(-.5, .2, 141)
    f = [solve(g).y[3, -1] for g in grid]
    i = next(k for k in range(140) if f[k]*f[k+1] < 0)
    s2 = brentq(lambda g: solve(g).y[3, -1], grid[i], grid[i+1], xtol=1e-12)
    sol = solve(s2, dense=True)
    return dict(sigma2=s2, zeta=lambda x: sol.sol(x)[2])


class LarsonPenston(unittest.TestCase):
    def test_isothermal_collapse_approaches_larson_penston(self):
        # Plan amendment 2: scored at 1e10 of the starting central density. The +10% start
        # and the 1e-7 innermost shell are set-up choices (the plan fixes neither).
        model, s = bonnor_ebert(8., 512, grid="logm", m1=1e-7, perturb=1.1)
        rho0 = model.density()[0]/1.1
        track = Track(model)
        ledger = 0.
        while model.density()[0] < 1e10*rho0:
            model.step()
            if model.steps % 50 == 0:
                ledger = max(ledger, track(model))
            self.assertLess(model.steps, 2000000)
        rho = model.density()
        rc = np.sqrt(model.r[:-1]*model.r[1:])
        x = rho*rc**2/(s["cs"]**2/(2*pi*G))
        dense = rho >= 1e2*s["edge_density"]
        # Longest run of shells inside the dense region with x within 30% of 4.43.
        ok = dense & (np.abs(x/4.43-1) <= .3)
        best, start = 0., None
        for j in range(ok.size):
            if ok[j] and start is None:
                start = j
            if (not ok[j] or j == ok.size-1) and start is not None:
                end = j if ok[j] else j-1
                best = max(best, log(model.r[end+1]/model.r[start])/log(10))
                start = None
        self.assertGreaterEqual(best, 1.)
        infall = -np.min(model.v)/s["cs"]
        self.assertTrue(2.5 <= infall <= 3.6, infall)
        self.assertLessEqual(max(ledger, track(model)), 1e-2)


class Diffusion(unittest.TestCase):
    def test_linear_diffusion_matches_gaussian_solution(self):
        N, R, rho = 256, 1e14, 1e-8
        kappa = 1e6/(rho*R)
        r = np.linspace(0., R, N+1)
        dm = cl.VOL*np.diff(r**3)*rho
        rc = .5*(r[:-1]+r[1:])
        s0, s1 = .03*R, .1*R
        E0 = np.exp(-rc**2/(2*s0**2))
        model = cl.Collapse(r, np.zeros(N+1), dm, u=np.ones(N), E=E0,
                            physics=cl.Physics(eos="ideal", hydro=False, chemistry=False, lines=False,
                                               radiation=True, kappa_rosseland=kappa, kappa_planck=0.))
        D = cl.C_LIGHT/(3*kappa*rho)
        t_end = (s1**2-s0**2)/(2*D)
        steps = 2000
        for _ in range(steps):
            model.step(t_end/steps)
        E = model.eps*rho
        exact = (s0/s1)**3*np.exp(-rc**2/(2*s1**2))
        V = cl.VOL*np.diff(r**3)
        err = sqrt(np.sum(V*(E-exact)**2)/np.sum(V*exact**2))
        self.assertLessEqual(err, .02)
        self.assertLess(3*s1, .31*R)
        self.assertLess(abs(model.energy()["total"]-model.E0)/model.E0, 1e-10)

    def test_solve_keeps_row_excess_far_below_couplings(self):
        # Plan amendment 2026-11-27. Couplings 1e69 against a row excess of 1: assembling
        # the diagonal loses the excess to rounding, but the system is well posed and its
        # exact solution is E = 1 everywhere (rhs = excess, no outer loss).
        n = 64
        excess = np.ones(n)
        coupling = np.full(n-1, 1e69)
        E = cl.diffusion_solve(excess, coupling, excess.copy())
        self.assertLess(np.max(np.abs(E-1.)), 1e-12)
        # An ordinary system: the same answer as banded elimination on the assembled matrix.
        rng = np.random.default_rng(3)
        excess = rng.uniform(.5, 2., n)
        coupling = rng.uniform(0., 3., n-1)
        rhs = rng.uniform(-1., 1., n)
        ab = np.zeros((3, n))
        ab[0, 1:] = -coupling
        ab[1] = excess+np.r_[0., coupling]+np.r_[coupling, 0.]
        ab[2, :-1] = -coupling
        ref = solve_banded((1, 1), ab, rhs)
        self.assertLess(np.max(np.abs(cl.diffusion_solve(excess, coupling, rhs)-ref)), 1e-12)

    def test_flat_field_in_thin_gas_steps_from_recorded_grid(self):
        # be_512 attempt 1's starting grid as built on yixin (fixtures/README note): its
        # first step raised a singular-matrix error in the radiation solve.
        d = np.load(os.path.join(os.path.dirname(__file__), "fixtures", "be_512_yixin_initial.npz"))
        e = cl.envelope(512, "bonnor_ebert_like")
        model = cl.Collapse(d["r"], d["v"], d["dm"], T=e["T"], x2=e["x2"], xe=e["xe"], physics=cl.Physics())
        model.step()
        E = model.eps*model.density()
        self.assertTrue(np.all(np.isfinite(E)) and np.all(E > 0))


def dense_cloud(N=96, n=1e12, T=1000., x2=.3, jeans=10., physics=cl.Physics()):
    rho = n*eos.MASS_PER_H
    c, _ = vec.composition(np.array([n]), np.array([T]))
    cs2 = vec.pressure(rho, T, {k: v for k, v in c.items()})[0]/rho
    MJ = (pi*cs2/G)**1.5/sqrt(rho)
    M = jeans*MJ
    R = (M/(cl.VOL*rho))**(1/3)
    m = cl.mass_grid(N, M, 1e-5*M)
    r = R*(m/M)**(1/3)
    return cl.Collapse(r, np.zeros(N+1), np.diff(m), T=T, x2=x2, xe=1e-8, physics=physics)


class EnergyLedger(unittest.TestCase):
    def test_adiabatic_collapse_conserves_energy(self):
        # Radiation and chemistry off: composition frozen, primordial EOS.
        model = dense_cloud(N=64, n=1e10, T=300., jeans=4., physics=cl.Physics(chemistry=False, radiation=False,
                                                                               lines=False))
        tff = sqrt(3*pi/(32*G*model.density()[0]))
        track = Track(model)
        worst = 0.
        while model.t < 1.2*tff:
            model.step()
            worst = max(worst, track(model))
        self.assertGreater(model.density()[0], 10*1e10*eos.MASS_PER_H)  # it did collapse
        self.assertLessEqual(worst, 1e-3)

    def test_full_physics_ledger(self):
        model = dense_cloud(N=48)
        x2_0 = model.x2.copy()
        tff = sqrt(3*pi/(32*G*model.density()[0]))
        track = Track(model)
        worst = 0.
        while model.t < .9*tff:
            model.step()
            worst = max(worst, track(model))
        self.assertLessEqual(worst, 1e-2)
        self.assertGreater(model.radiated, 0.)
        self.assertGreater(np.max(np.abs(model.x2-x2_0)), 1e-3)

    def test_full_physics_ledger_in_equilibrium_chemistry(self):
        n, T = 1e17, 2000.
        c, _ = vec.composition(np.array([n]), np.array([T]))
        model = dense_cloud(N=48, n=n, T=T, x2=float(c["x2"][0]))
        self.assertTrue(model.equilibrium.all())
        tff = sqrt(3*pi/(32*G*model.density()[0]))
        track = Track(model)
        worst = 0.
        while model.t < .9*tff:
            model.step()
            worst = max(worst, track(model))
        self.assertLessEqual(worst, 1e-2)
        self.assertGreater(model.radiated, 0.)
        self.assertGreater(np.sum(model.dm*model.eps), 0.)


class ChemistryConsistency(unittest.TestCase):
    """Prescribed compression; consistency with M14 and M12 parcels, not physics evidence."""

    def test_reproduces_m14_run(self):
        ref = m14.run()["history"]
        A = sqrt(3*pi/(32*G*eos.MASS_PER_H))
        n0, n1 = ref[0]["n_H_cm3"], ref[-1]["n_H_cm3"]
        lnn = np.linspace(log(n0), log(n1), 3001)
        times = 2*A*(n0**-.5-np.exp(lnn)**-.5)

        def n_of_t(t):
            return (n0**-.5-t/(2*A))**-2
        ph = cl.Physics(ionization=False, forms="m14", radiation=False, lines=False)
        rows, ledger = cl.onezone(n_of_t, times, T0=ref[0]["T_K"], x2=ref[0]["x_H2"], xe=0., physics=ph)
        self.assertLessEqual(abs(ledger["relative_residual"]), 1e-2)
        rows = np.array([row[:4] for row in rows])
        for h in ref:
            ln = log(h["n_H_cm3"])
            T = np.interp(ln, np.log(rows[:, 1]), rows[:, 2])
            x = np.interp(ln, np.log(rows[:, 1]), rows[:, 3])
            self.assertAlmostEqual(T/h["T_K"], 1., delta=.05)
            self.assertLessEqual(abs(x-h["x_H2"]), max(.1*h["x_H2"], 1e-3))

    def test_reproduces_m12_evolve(self):
        cfg = m12.Config(cmb=False)  # M17 has no CMB term
        ref = m12.evolve(cfg)["history"]
        q = log(cfg.n_end_cm3/cfg.n_start_cm3)/cfg.ramp_myr

        def n_of_t(t):
            return cfg.n_start_cm3*exp(q*min(t/MYR, cfg.ramp_myr))
        times = np.r_[np.linspace(0, cfg.ramp_myr, 1001)[:-1],
                      np.linspace(cfg.ramp_myr, cfg.ramp_myr+cfg.hold_myr, 1001)]*MYR
        ph = cl.Physics(radiation=False, lines=True, forms="m12")
        rows, ledger = cl.onezone(n_of_t, times, T0=cfg.T_initial_K, x2=cfg.xH2_initial, xe=cfg.xe_initial,
                                  physics=ph)
        self.assertLessEqual(abs(ledger["relative_residual"]), 1e-2)
        rows = np.array([row[:4] for row in rows])
        for h in ref:
            t = h["t_myr"]*MYR
            self.assertAlmostEqual(np.interp(t, rows[:, 0], rows[:, 2])/h["T_K"], 1., delta=.01)
            self.assertAlmostEqual(np.interp(t, rows[:, 0], rows[:, 3])/h["x_H2"], 1., delta=.01)


class Sink(unittest.TestCase):
    def test_mass_budget_and_ledger_with_sink(self):
        cs = 1e4
        N, M, R = 128, cl.MSUN, 1e17
        m = cl.mass_grid(N, M, 1e-4*M)
        r = R*(m/M)**(1/3)
        model = cl.Collapse(r, np.zeros(N+1), np.diff(m),
                            physics=cl.Physics(eos="isothermal", sound_speed=cs, chemistry=False,
                                               radiation=False, lines=False))
        tff = sqrt(3*pi/(32*G*M/(cl.VOL*R**3)))
        while model.t < .9*tff:
            model.step()
        model.create_sink(.02*R)
        self.assertGreater(model.k, 0)
        track = Track(model)
        worst = 0.
        while model.t < 1.2*tff and model.k < N-4:
            model.step()
            active = float(np.sum(model.dm[model.k:]))
            self.assertLessEqual(abs(model.sink_mass+active-M)/M, 1e-10)
            worst = max(worst, abs(model.energy()["total"]-model.E0)/abs(model.energy()["gravitational"]))
        self.assertGreater(len(model.absorbed), 10)
        masses = [a[2] for a in model.absorbed]
        self.assertTrue(all(b > a for a, b in zip(masses, masses[1:])))
        self.assertLess(worst, 1e-6)


class SupportAndEOS(unittest.TestCase):
    def test_pressure_comes_from_the_coupled_eos(self):
        # Plan B2 eos_check: every shell's pressure is P(rho, T(u), composition).
        model = dense_cloud(N=32)
        for _ in range(20):
            model.step()
        rho = model.density()
        p, _, T = model._pressure_sound(rho, model.u, model.T, slice(None))
        for j in range(0, 32, 5):
            c = {k: float(getattr(model, k)[j]) for k in ("xa", "x2", "xp", "xm", "xe")}
            self.assertAlmostEqual(p[j]/eos.pressure(rho[j]/eos.MASS_PER_H, T[j], c), 1., delta=1e-9)
            self.assertAlmostEqual(eos.energy_per_gram(T[j], c)/model.u[j], 1., delta=1e-6)

    def test_support_thresholds_unchanged(self):
        base = spatial.Config()
        for name in ("max_force_residual", "max_mach_inner", "max_viscous_fraction_rms", "min_outer_infall_mach",
                     "min_core_shells", "min_sound_crossings", "max_retained_radius_spread"):
            self.assertEqual(getattr(cl.SUPPORT, name), getattr(base, name))
        self.assertEqual(cl.SUPPORT.min_core_radius, 0.)

    def test_tracker_confirms_a_held_core(self):
        # A static polytrope core inside a supersonically infalling envelope.
        core = polytrope(1.5, N=40, truncate=.7)
        r_c, dm_c = core.r, core.dm
        rho_edge = core.density()[-1]
        cs = core.sound_speed()[-1]
        r_out = r_c[-1]*np.geomspace(1, 4, 41)[1:]
        r = np.r_[r_c, r_out]
        rho_out = rho_edge*(np.sqrt(r[40:-1]*r[41:])/r_c[-1])**-2
        dm = np.r_[dm_c, cl.VOL*np.diff(r[40:]**3)*rho_out]
        v = np.r_[np.zeros(41), -2*cs*np.ones(40)]
        u = np.r_[core.u, core.u[-1]*np.ones(40)]
        model = cl.Collapse(r, v, dm, u=u, physics=core.ph)
        tracker = cl.SupportTracker()
        d = tracker.update(model, 0.)
        self.assertTrue(d["qualifies"], d)
        # Plan rule: the boundary density is that of the first shell whose inner edge
        # infalls supersonically (shell 41 here); support() counts every shell at
        # least that dense, so the core is shells 0..41.
        self.assertEqual(d["core_shells"], 42)
        for _ in range(12):
            tracker.update(model, .1*d["sound_crossing_time"])
        self.assertIsNotNone(tracker.first_confirmed)


class Diagnostics(unittest.TestCase):
    def test_inflow_bound_entropy_and_restart(self):
        model = dense_cloud(N=32)
        v = -1e4*model.r/model.r[-1]
        model.v = v.copy()
        rho = model.density()
        e = 16
        R = float(model.r[e])
        expect = -4*pi*R**2*.5*(rho[e-1]+rho[e])*v[e]
        self.assertAlmostEqual(model.inflow_rates([R])[R]/expect, 1., delta=1e-9)
        self.assertIsNone(model.inflow_rates([10*model.r[-1]])[10*model.r[-1]])
        # Bound: v^2/2 + thermal + radiation - G m / r < 0 at the shell centre, with m the
        # mass enclosed there (a spherical shell's escape criterion). Most of a cloud of ten
        # Jeans masses is bound; the innermost shells, with little mass inside, are not.
        j = 20
        vc, rc = .5*(v[j]+v[j+1]), .5*(model.r[j]+model.r[j+1])
        mc = .5*(model.m_edge[j]+model.m_edge[j+1])
        c = {k: float(getattr(model, k)[j]) for k in ("xa", "x2", "xp", "xm", "xe")}
        ej = .5*vc*vc+eos.thermal_energy_per_H(float(model.T[j]), c)/eos.MASS_PER_H+model.eps[j]-G*mc/rc
        self.assertAlmostEqual(model.specific_energy()[0][j]/ej, 1., delta=1e-6)  # table vs scalar partition
        e, _ = model.specific_energy()
        self.assertAlmostEqual(model.bound_infalling_mass(), float(np.sum(model.dm[e < 0])), delta=1e-12*np.sum(model.dm))
        self.assertGreater(model.bound_infalling_mass()/float(np.sum(model.dm)), .9)
        self.assertGreater(e[0], 0.)
        model.v = -v
        self.assertEqual(model.bound_infalling_mass(), 0.)
        s = model.entropy_profile(3)
        c = {k: float(getattr(model, k)[1]) for k in ("xa", "x2", "xp", "xm", "xe")}
        self.assertAlmostEqual(s[1], eos.entropy_per_gram_over_R(rho[1]/eos.MASS_PER_H, model.T[1], c), delta=1e-12)
        self.assertFalse(model.model_limited().any())     # 1000 K: every opacity term in range
        hot = dense_cloud(N=8, n=1e18, T=3e4)
        self.assertTrue(hot.model_limited().all())        # helium ionization not modelled
        for _ in range(5):
            model.step()
        import os
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "state.npz")
            model.save(path)
            twin = cl.Collapse.load(path)
        for _ in range(5):
            model.step()
            twin.step()
        self.assertTrue(np.array_equal(model.r, twin.r))
        self.assertTrue(np.array_equal(model.T, twin.T))
        self.assertEqual(model.energy()["total"], twin.energy()["total"])


if __name__ == "__main__":
    unittest.main()
