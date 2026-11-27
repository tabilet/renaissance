"""Spherical Lagrangian radiation hydrodynamics for M17 (plan.json physics).

Shells carry mass dm; edges carry position r, velocity v and the dual mass.
Per step (operator split):

1. Hydro: a time-centred leapfrog. Pressure (gas + artificial viscosity +
   radiation E/3), viscosity and gravity are evaluated at the mid-step
   geometry; v and r advance by kick and trapezoid drift; fixed-point
   passes until the geometry and energy repeat to 1e-12 (a step that does
   not converge, or crosses shells, is retried at half the time step). M14's radial_accelerations supplies the pressure and
   viscosity terms, called with the effective radius
   r~^2 = (r0^2 + r0 r1 + r1^2)/3 so that the pressure work equals P dV
   exactly; gravity is -G m / (r0 r1), whose work equals the change of the
   edge potential -G m dual / r exactly. Kinetic + internal + potential
   energy is therefore conserved to the fixed-point convergence.
2. Chemistry at fixed density and fixed total energy per gram u (thermal +
   chemical; the binding energies sit inside u, so chemical heating and
   cooling change T without changing u). Kinetic shells: M12's H- route and
   recombination plus M14's three-body formation and dissociation,
   semi-implicit. Equilibrium shells (M14 relaxation criterion, or
   T >= 5,000 K): composition from eos.composition at (n, T(u)).
3. Radiation: gray two-temperature flux-limited diffusion (Levermore &
   Pomraning 1981) with the Rosseland mean, gas-radiation exchange through
   the Planck mean, and H2 line cooling, implicit and linearized in T;
   the exchanged and radiated energies are booked exactly.

Code checks are in test_collapse.py; they are not physical evidence.
"""
from dataclasses import dataclass, replace
from math import log, pi
from time import monotonic

import numpy as np
from scipy.integrate import solve_ivp

from experiments.m14 import spatial, thermo as m14
from experiments.m17 import eos, opacity as op, vec

G = m14.G_CGS
C_LIGHT = op.C
A_RAD = vec.A_RAD
MSUN = 1.98847e33
PC = 3.0856775814913673e18
AU = 1.495978707e13
YEAR = 365.25*86400
VOL = 4*pi/3
SAHA_T = 5000.          # plan: hydrogen ionization by Saha at T >= 5,000 K
LINE_T_RANGE = (10., 1e4)   # M02 fit range; evaluated at the clipped T outside it
RELAX_ENTER = 1000.     # M14 lte_relaxation_threshold (default)
RELAX_LEAVE = 100.      # M14's "relaxation too slow" exit, 0.1 of the threshold
X_ENTER = .003          # M14's entry closeness |x_eq - x| < 0.003
CENTRAL_SHARE = .6      # share of the central sphere's mass carried by edge 1 (see Collapse)


@dataclass(frozen=True)
class Physics:
    eos: str = "primordial"         # "primordial", "ideal" (gamma law) or "isothermal"
    gamma: float = 5/3              # ideal only
    sound_speed: float = 0.         # isothermal only (cm/s)
    hydro: bool = True
    chemistry: bool = True
    ionization: bool = True
    radiation: bool = True          # flux-limited diffusion and exchange
    lines: bool = True
    cia_rosseland_scale: float = 1.
    kappa_rosseland: float | None = None   # constant opacity (tests)
    kappa_planck: float | None = None
    flux_limiter: bool = True
    forms: str = "m17"              # "m14" or "m12": the one-zone consistency tests only (see onezone)


@dataclass(frozen=True)
class Numerics:
    cfl: float = .24                 # M14
    viscosity_quadratic: float = 3.  # M14
    viscosity_linear: float = .9     # M14
    max_passes: int = 40   # fixed-point passes per step, until converged to 1e-12
    max_halvings: int = 6  # a step that fails to converge or crosses shells is retried at dt/2
    max_fractional_T_change: float = .1
    max_growth: float = 1.5


def _vol(r):
    return VOL*np.diff(r**3)


def _dvol(r0, r1):
    """V(r1) - V(r0) per shell without cancellation."""
    d = (r1-r0)*(r1*r1+r1*r0+r0*r0)
    return VOL*np.diff(d)


class FixedPointError(ArithmeticError):
    pass


def diffusion_solve(excess, coupling, rhs):
    """Solve the diffusion system with rows (excess_i + c_{i-1} + c_i) E_i - c_{i-1} E_{i-1}
    - c_i E_{i+1} = rhs_i (plan amendment 2026-11-27). Gaussian elimination without
    pivoting on that matrix, carrying each eliminated row's excess e_i = d_i - c_i, so the
    excess is never added to and subtracted from couplings that can be 1e50 times larger.
    """
    n = rhs.size
    e = np.empty(n)
    d = np.empty(n)
    y = np.empty(n)
    c = np.r_[coupling, 0.].tolist()
    ex, b = excess.tolist(), rhs.tolist()
    e_prev = d_prev = y_prev = c_prev = 0.
    for i in range(n):
        w = c_prev/d_prev if i else 0.
        ei = ex[i]+w*e_prev
        di = ei+c[i]
        yi = b[i]+w*y_prev
        e[i], d[i], y[i] = ei, di, yi
        e_prev, d_prev, y_prev, c_prev = ei, di, yi, c[i]
    x = np.empty(n)
    x[-1] = y[-1]/d[-1]
    for i in range(n-2, -1, -1):
        x[i] = (y[i]+c[i]*x[i+1])/d[i]
    return x


class Collapse:
    """Lagrangian state and integrator. Arrays: shells j = 0..N-1 between edges j, j+1."""

    def __init__(self, r, v, dm, *, physics=Physics(), numerics=Numerics(), T=None, u=None,
                 x2=None, xe=None, E=None, p_out=0.):
        self.ph, self.nu = physics, numerics
        self.r = np.asarray(r, dtype=float).copy()
        self.v = np.asarray(v, dtype=float).copy()
        self.dm = np.asarray(dm, dtype=float).copy()
        N = self.dm.size
        self.m_edge = np.r_[0., np.cumsum(self.dm)]
        # Edge (dual) masses. M14 splits every shell half and half; for the central
        # sphere that leaves edge 1 about 20% out of hydrostatic balance in a
        # uniform core at any resolution, because the sphere's pressure is its
        # mass average (<r^2> = 3/5 r1^2). Giving edge 1 the share CENTRAL_SHARE
        # of the central shell balances a uniform core as shells become thin;
        # the rest stays on the fixed centre. Total mass is unchanged.
        self.dual = np.r_[(1-CENTRAL_SHARE)*self.dm[0], .5*(self.dm[:-1]+self.dm[1:]), .5*self.dm[-1]]
        self.dual[1] += (CENTRAL_SHARE-.5)*self.dm[0]
        self.p_out = float(p_out)
        self.k = 0                      # first active shell; edge k is the inner boundary
        self.t = 0.
        self.steps = 0
        self.radiated = 0.              # cumulative energy lost (lines, boundary flux, isothermal bath)
        self.sink_mass = 0.
        self.sink_energy = 0.           # cumulative energy carried into the sink
        self.sink_radius = None
        self.absorbed = []              # (shell index, time, sink mass after)
        self.last_dt = None
        self.retries = 0                # steps retried at half the time step
        self.dT_frac = 0.
        rho = self.density()
        n = rho/eos.MASS_PER_H
        self.x2 = np.zeros(N) if x2 is None else np.broadcast_to(np.asarray(x2, float), (N,)).copy()
        self.xe = np.zeros(N) if xe is None else np.broadcast_to(np.asarray(xe, float), (N,)).copy()
        self.xm = np.zeros(N)
        self.xa = 1-2*self.x2-self.xe
        self.xp = self.xe.copy()
        self.equilibrium = np.zeros(N, dtype=bool)
        self.y = np.full(N, np.nan)
        self.saha_forced = np.zeros(N, dtype=bool)
        if self.ph.eos == "primordial":
            T = np.broadcast_to(np.asarray(T, float), (N,)).copy()
            self.T = T
            self.u = vec.energy_per_gram(T, self.comp())
            if self.ph.chemistry:
                self._update_modes(n, force=True)
        elif self.ph.eos == "ideal":
            self.u = np.broadcast_to(np.asarray(u, float), (N,)).copy()
            self.T = np.zeros(N)
        else:
            self.u = np.zeros(N)
            self.T = np.zeros(N)
        self.eps = np.zeros(N) if E is None else np.broadcast_to(np.asarray(E, float), (N,))/rho
        self.E0 = self.energy()["total"]

    # --- composition and EOS ------------------------------------------------
    def comp(self, sl=slice(None)):
        return dict(xa=self.xa[sl], x2=self.x2[sl], xp=self.xp[sl], xm=self.xm[sl], xe=self.xe[sl])

    def density(self):
        k = self.k
        rho = np.zeros(self.dm.size)
        rho[k:] = spatial._density(self.r[k:], self.dm[k:])
        return rho

    def _pressure_sound(self, rho, u, T0, sl):
        """Gas pressure, adiabatic (frozen-composition) sound speed and T at fixed composition."""
        if self.ph.eos == "ideal":
            p = (self.ph.gamma-1)*rho*u
            return p, np.sqrt(self.ph.gamma*p/rho), T0
        if self.ph.eos == "isothermal":
            cs = self.ph.sound_speed
            return cs*cs*rho, np.full_like(rho, cs), T0
        c = self.comp(sl)
        T = vec.temperature_frozen(u, c, T0)
        p = vec.pressure(rho, T, c)
        return p, np.sqrt(vec.gamma_frozen(T, c)*p/rho), T

    # --- energy ledger -----------------------------------------------------
    def energy(self):
        k = self.k
        e0 = k+1
        kin = .5*np.sum(self.dual[e0:]*self.v[e0:]**2)
        pot = -np.sum(G*self.m_edge[e0:]*self.dual[e0:]/self.r[e0:])
        internal = np.sum(self.dm[k:]*self.u[k:])
        rad = np.sum(self.dm[k:]*self.eps[k:])
        external = self.p_out*VOL*self.r[-1]**3   # work against a constant edge pressure
        total = kin+pot+internal+rad+external+self.radiated+self.sink_energy
        return dict(kinetic=kin, gravitational=pot, internal=internal, radiation=rad,
                    external=external, radiated=self.radiated, sink=self.sink_energy, total=total)

    # --- time step -----------------------------------------------------------
    def timestep(self):
        k = self.k
        rho = self.density()[k:]
        sl = slice(k, None)
        _, cs, _ = self._pressure_sound(rho, self.u[sl], self.T[sl], sl)
        cs = np.sqrt(cs**2+4/3*self.eps[sl]/3)  # radiation pressure E/3 = rho eps/3
        dr = np.diff(self.r[k:])
        v = self.v[k:]
        # Plan: Courant number 0.24 on |v| + c_s (the larger edge speed), with M14's
        # compression term kept as well.
        signal = cs+np.maximum(np.maximum(np.abs(v[:-1]), np.abs(v[1:])), np.maximum(0., v[:-1]-v[1:]))
        dt = self.nu.cfl*float(np.min(dr/signal))
        a = self._acceleration_now()
        da = np.abs(np.diff(np.r_[a[0] if k else 0., a]))
        with np.errstate(divide="ignore", over="ignore"):
            dt = min(dt, self.nu.cfl*float(np.min(np.sqrt(dr/da))))
        if self.dT_frac > 0:
            dt = min(dt, self.last_dt*max(.25, self.nu.max_fractional_T_change/self.dT_frac))
        if self.last_dt is not None:
            dt = min(dt, self.nu.max_growth*self.last_dt)
        return dt

    def _acceleration_now(self):
        """Edge accelerations of moving edges at the current state (for the step criterion)."""
        th, gr, vi, _ = self._forces(self.r, self.r, self.v, self.u, self.eps, self.T)
        return th+gr+vi

    # --- hydro ---------------------------------------------------------------
    def _forces(self, r0, r1, v, u, eps, T0):
        k = self.k
        sl = slice(k, None)
        rm = .5*(r0+r1)
        rho = spatial._density(rm[k:], self.dm[k:])
        p, cs, Tm = self._pressure_sound(rho, u[sl], T0[sl], sl)
        prad = rho*eps[sl]/3
        jump = np.maximum(0., v[k:-1]-v[k+1:])
        q = rho*(self.nu.viscosity_quadratic*jump**2+self.nu.viscosity_linear*cs*jump)
        rt = np.sqrt((r0*r0+r0*r1+r1*r1)/3)
        if k > 0:
            # With a sink, the innermost active shell is carried rigidly by its outer
            # edge and exerts no pressure: nothing pushes the active gas from inside.
            p, prad, q = p.copy(), prad.copy(), q.copy()
            p[0] = prad[0] = q[0] = 0.
        th, _, vi = spatial.radial_accelerations(rt[k:], G*self.m_edge[k:], self.dual[k+1:],
                                                 p+prad, q, self.p_out)
        gr = -G*self.m_edge[k+1:]/(r0[k+1:]*r1[k+1:])
        return th, gr, vi, (p, prad, q, Tm)

    def _slave(self, r, v):
        """Place the sink-side edge of the innermost active shell at constant shell volume."""
        k = self.k
        if k:
            r[k] = max(r[k+1]**3-self.dm[k]/(self.rho_inner*VOL), 0.)**(1/3)
            v[k] = v[k+1]

    def hydro(self, dt):
        k = self.k
        e0 = k+1
        r0, v0, u0, eps0 = self.r, self.v, self.u, self.eps
        th, gr, vi, _ = self._forces(r0, r0, v0, u0, eps0, self.T)
        v1 = v0.copy()
        v1[e0:] = v0[e0:]+dt*(th+gr+vi)
        r1 = r0+.5*dt*(v0+v1)
        self._slave(r1, v1)
        u1, eps1 = u0.copy(), eps0.copy()
        for it in range(self.nu.max_passes):
            r_prev, u_prev = r1, u1
            um, em = .5*(u0+u1), .5*(eps0+eps1)
            th, gr, vi, (p, prad, q, Tm) = self._forces(r0, r1, .5*(v0+v1), um, em, self.T)
            v1 = v0.copy()
            v1[e0:] = v0[e0:]+dt*(th+gr+vi)
            r1 = r0+.5*dt*(v0+v1)
            self._slave(r1, v1)
            if np.any(np.diff(r1[k:]) <= 0):
                raise ArithmeticError("Lagrangian shell crossing")
            dV = _dvol(r0[k:], r1[k:])
            u1 = u0.copy()
            eps1 = eps0.copy()
            if self.ph.eos == "isothermal":
                work = (p+q)*dV
            else:
                u1[k:] = u0[k:]-(p+q)*dV/self.dm[k:]
                work = 0.
            eps1[k:] = eps0[k:]-prad*dV/self.dm[k:]
            # Converged when the geometry and energy used for the forces repeat.
            dr_change = np.max(np.abs(r1[k+1:]-r_prev[k+1:])/np.diff(r0[k:]))
            du_change = np.max(np.abs(u1[k:]-u_prev[k:])/np.maximum(np.abs(u1[k:]), 1e-300))
            if it >= 1 and dr_change < 1e-12 and du_change < 1e-12:
                break
        else:
            raise FixedPointError("hydro fixed point did not converge")
        if self.ph.eos == "isothermal":
            self.radiated -= float(np.sum(work))
        self.r, self.v, self.u, self.eps = r1, v1, u1, eps1
        if self.ph.eos == "primordial":
            sl = slice(k, None)
            self.T[sl] = vec.temperature_frozen(self.u[sl], self.comp(sl), Tm)

    # --- chemistry -----------------------------------------------------------
    def _update_modes(self, n, force=False):
        """Switch shells into or out of equilibrium (M14 criteria) and set their composition."""
        k = self.k
        sl = slice(k, None)
        T = self.T[sl]
        rho = n[sl]*eos.MASS_PER_H
        tff = np.sqrt(3*pi/(32*G*rho))
        relax, x_eq = vec.relaxation_per_log_density(n[sl], T, tff)
        eq = self.equilibrium[sl].copy()
        enter = (relax >= RELAX_ENTER) & (np.abs(x_eq-self.x2[sl]) < X_ENTER)
        hot = (T >= SAHA_T) & self.ph.ionization
        leave = eq & (relax < RELAX_LEAVE) & ~hot
        self.saha_forced[sl] = hot & (relax < RELAX_ENTER)
        new_eq = (eq | enter | hot) & ~leave
        if np.any(leave):
            # Composition continues kinetically from its equilibrium values.
            idx = np.flatnonzero(leave)+k
            self.xe[idx] = self.xp[idx]-self.xm[idx]
            self.xp[idx] = self.xe[idx]
            self.xm[idx] = 0.
            self.xa[idx] = 1-2*self.x2[idx]-self.xe[idx]
        self.equilibrium[sl] = new_eq
        if np.any(new_eq):
            self._equilibrate(n)

    def _equilibrate(self, n):
        idx = np.flatnonzero(self.equilibrium)
        idx = idx[idx >= self.k]
        if idx.size == 0:
            return
        y0 = self.y[idx]
        y0 = None if np.any(~np.isfinite(y0)) else y0
        T, c, y = vec.temperature_equilibrium(self.u[idx], n[idx], self.T[idx], y0,
                                              ionization=self.ph.ionization)
        self.T[idx] = T
        self.y[idx] = y
        for key in ("xa", "x2", "xp", "xm", "xe"):
            getattr(self, key)[idx] = c[key]

    def chemistry(self, dt):
        k = self.k
        rho = self.density()
        n = rho/eos.MASS_PER_H
        self._update_modes(n)
        kin = np.flatnonzero(~self.equilibrium)
        kin = kin[kin >= k]
        if kin.size:
            self._kinetic(kin, n[kin], dt)

    def _rates(self, nn, T, x2, xe):
        """Net H2 formation (per H per s) and the electron loss coefficient beta
        (dxe/dt = -beta xe^2): M12's H- route and recombination, M14's three body."""
        Tr = np.clip(T, 10., 4000.)  # M12 state_rates clips T to its rate domain
        xa = np.maximum(0., 1-xe-2*x2)
        att, ass, neu, rec = vec.m12_coefficients(Tr)
        ad = ass*nn*xa
        mn = neu*nn*xe
        sink = ad+mn
        ok = sink > 0
        safe = np.where(ok, sink, 1.)
        surv = np.where(ok, ad/safe, 0.)
        beta = rec*nn+np.where(ok, att*nn*xa*neu*nn/safe, 0.)
        form3, D = vec.three_body_rates(nn, T, x2, xa)
        return att*nn*xa*xe*surv+form3-D*x2, beta

    def _kinetic(self, kin, nn, dt):
        """Backward Euler at fixed u: electrons first (exact for dxe/dt = -beta xe^2 at
        the old T), then x2 from x2' - x2 = dt * net(x2', T(u, x2')). The net rate falls
        as x2' rises, so the root in [0, (1 - xe)/2] is unique (bracketed Newton)."""
        x2, xe, u, T0 = self.x2[kin], self.xe[kin], self.u[kin], self.T[kin]
        _, beta = self._rates(nn, T0, x2, xe)
        xe = xe/(1+beta*xe*dt)
        zero = np.zeros_like(xe)

        def temp(x, Tg):
            c = dict(xa=1-2*x-xe, x2=x, xp=xe, xm=zero, xe=xe)
            return vec.temperature_frozen(u, c, Tg)

        def g(x, Tg):
            T = temp(x, Tg)
            return x-x2-dt*self._rates(nn, T, x, xe)[0], T

        lo, hi = zero.copy(), .5*(1-xe)
        x, Tx = x2.copy(), T0.copy()
        for _ in range(100):
            gx, Tx = g(x, Tx)
            hi = np.where(gx > 0, x, hi)
            lo = np.where(gx < 0, x, lo)
            h = 1e-7*np.maximum(x, 1e-12)
            dg = (g(x+h, Tx)[0]-gx)/h
            with np.errstate(divide="ignore", invalid="ignore"):
                new = x-gx/dg
            bad = ~((new >= lo) & (new <= hi)) | ~np.isfinite(new) | (dg <= 0)
            new = np.where(bad, .5*(lo+hi), new)
            done = (np.abs(new-x) <= 1e-12*np.maximum(x, 1e-12)) | (gx == 0)
            x = new
            if done.all():
                break
        else:
            raise ArithmeticError("kinetic chemistry did not converge")
        Tx = temp(x, Tx)
        self.x2[kin], self.xe[kin], self.xp[kin] = x, xe, xe
        self.xm[kin] = 0.
        self.xa[kin] = 1-2*x-xe
        self.T[kin] = Tx

    def hminus_steady(self, n, sl):
        """M12's steady-state H- abundance for kinetic shells (opacity only)."""
        T = np.clip(self.T[sl], 10., 1e4)
        att, ass, neu, _ = vec.m12_coefficients(T)
        xa, xe = self.xa[sl], self.xe[sl]
        sink = ass*xa+neu*xe
        return np.where(sink > 0, att*xa*xe/np.where(sink > 0, sink, 1.), 0.)

    # --- radiation -------------------------------------------------------------
    def opacities(self, n, sl):
        if self.ph.kappa_planck is not None:
            kP = np.full(n[sl].size, self.ph.kappa_planck)
        else:
            c = self.comp(sl)
            xm = np.where(self.equilibrium[sl], self.xm[sl], self.hminus_steady(n, sl))
            kP = vec.planck_mean(n[sl], self.T[sl], c, xm=xm)
        if self.ph.kappa_rosseland is not None:
            kR = np.full(n[sl].size, self.ph.kappa_rosseland)
        else:
            kR = vec.rosseland_mean(n[sl], self.T[sl], self.ph.cia_rosseland_scale)
        return kP, kR

    def optical_depth(self, rho, kP, sl):
        """Planck optical depth from each shell's centre to the outer edge."""
        dtau = kP*rho[sl]*np.diff(self.r[sl.start:])
        outer = np.cumsum(dtau[::-1])[::-1]-dtau
        return outer+.5*dtau

    def line_cooling(self, n, rho, T, tau, sl):
        """H2 lines per gram: M02's GP98/HM79 bridge x RA04 escape x exp(-tau_cont)."""
        Tc = np.clip(T, *LINE_T_RANGE)
        xa = self.xa[sl]
        power = self.x2[sl]*vec.h2_power_per_molecule(Tc, n[sl]*np.maximum(xa, 0.))
        esc = np.minimum(1., (rho[sl]/m14.LINE_RHO0)**-.45)
        return power*esc*np.exp(-tau)/eos.MASS_PER_H

    def m14_cooling(self, rho, T, sl):
        """M14 _radiation forms per gram: LTE lines x escape fit, and thin CIE x its
        continuum proxy, applied only when 2 x2 >= 0.5 (consistency test only)."""
        x2 = self.x2[sl]
        line = x2*vec.line_lte_power_per_molecule(T)*np.minimum(1., (rho/m14.LINE_RHO0)**-.45)
        tau = (rho/m14.CIE_RHO0)**2.8
        frac = np.where(tau > 0, -np.expm1(-tau)/np.where(tau > 0, tau, 1.), 1.)
        cie = np.where(2*x2 >= m14.CIE_MIN_MOL_NUCLEUS_FRACTION, m14.CIE_A*rho*T**4*m14.M_H_CGS*2*x2*frac, 0.)
        return (line+cie)/eos.MASS_PER_H

    def radiation(self, dt):
        k = self.k
        sl = slice(k, None)
        rho = self.density()
        n = rho/eos.MASS_PER_H
        dm = self.dm[sl]
        T = self.T[sl]
        if self.ph.eos == "primordial":
            cv = np.where(self.equilibrium[sl], 0., vec.cv_per_gram(T, self.comp(sl)))
            eqi = np.flatnonzero(self.equilibrium[sl])
            if eqi.size:
                idx = eqi+k
                cv[eqi] = vec.cv_equilibrium(n[idx], self.T[idx], self.comp(idx), self.y[idx],
                                             ionization=self.ph.ionization)
        else:
            cv = np.full(T.size, np.inf)
        kP, kR = (self.opacities(n, sl) if (self.ph.radiation or self.ph.lines) and self.ph.forms != "m14"
                  else (None, None))
        if self.ph.forms == "m14":
            lam = self.m14_cooling(rho[sl], T, sl)
            lam1 = self.m14_cooling(rho[sl], T*(1+1e-4), sl)
            dlam = np.maximum(0., (lam1-lam)/(1e-4*T))
        elif self.ph.lines and self.ph.eos == "primordial":
            tau = self.optical_depth(rho, kP, sl)
            lam = self.line_cooling(n, rho, T, tau, sl)
            lam1 = self.line_cooling(n, rho, T*(1+1e-4), tau, sl)
            dlam = np.maximum(0., (lam1-lam)/(1e-4*T))
        else:
            lam = np.zeros(T.size)
            dlam = np.zeros(T.size)
        if not self.ph.radiation:
            dT = -dt*lam/(cv+dt*dlam)
            lam_act = np.maximum(0., lam+dlam*dT)
            self.u[sl] -= dt*lam_act
            self.radiated += dt*float(np.sum(dm*lam_act))
            self.dT_frac = float(np.max(np.abs(dT)/T)) if T.size else 0.
            return
        r = self.r[k:]
        V = dm/rho[sl]
        E_old = rho[sl]*self.eps[sl]
        kap = C_LIGHT*kP
        aT4 = A_RAD*T**4 if self.ph.eos == "primordial" else np.zeros(T.size)
        b4 = 4*A_RAD*T**3 if self.ph.eos == "primordial" else np.zeros(T.size)
        if self.ph.kappa_planck == 0. or self.ph.eos != "primordial":
            kap = np.zeros(T.size)
        D = cv+dt*(kap*b4+dlam)
        with np.errstate(invalid="ignore"):
            Bc = np.where(np.isfinite(cv), kap*(cv+dt*dlam)/D, kap)
            Ac = np.where(np.isfinite(cv), kap*(aT4*(cv+dt*dlam)-b4*dt*lam)/D, kap*aT4)
        # Diffusion coefficients on interior edges and the free-streaming outer edge.
        rc = .5*(r[:-1]+r[1:])
        chi = kR*rho[sl]
        Elag = np.maximum(E_old, 1e-300)
        dist = np.diff(rc)
        chi_e = .5*(chi[:-1]+chi[1:])
        grad = np.abs(np.diff(E_old))/dist
        Ee = .5*(Elag[:-1]+Elag[1:])
        with np.errstate(over="ignore", divide="ignore", invalid="ignore"):
            Rr = np.where(grad > 0, np.minimum(grad/chi_e/Ee, 1e150), 0.)
        lim = (2+Rr)/(6+3*Rr+Rr*Rr) if self.ph.flux_limiter else np.full(Rr.size, 1/3)
        Cint = 4*pi*r[1:-1]**2*C_LIGHT*lim/chi_e/dist
        dout = r[-1]-rc[-1]
        Rout = min(1/(chi[-1]*dout), 1e150)
        lout = (2+Rout)/(6+3*Rout+Rout*Rout) if self.ph.flux_limiter else 1/3
        Cout = 4*pi*r[-1]**2*C_LIGHT*lout/chi[-1]/dout
        excess = V/dt+dm*Bc
        excess[-1] += Cout
        rhs = V*E_old/dt+dm*Ac
        E = diffusion_solve(excess, Cint, rhs)
        X = Ac-Bc*E
        if np.isfinite(cv).all():
            dT = -dt*(kap*(aT4-E)+lam)/D
            lam_act = np.maximum(0., lam+dlam*dT)
            self.u[sl] -= dt*(X+lam_act)
            self.dT_frac = float(np.max(np.abs(dT)/T)) if T.size else 0.
        else:
            lam_act = np.zeros(T.size)
        self.eps[sl] = E/rho[sl]
        self.radiated += dt*(Cout*float(E[-1])+float(np.sum(dm*lam_act)))

    # --- step ------------------------------------------------------------------
    def step(self, dt=None):
        dt = self.timestep() if dt is None else dt
        if self.ph.hydro:
            for attempt in range(self.nu.max_halvings+1):
                try:
                    self.hydro(dt)   # commits nothing unless it succeeds
                    break
                except (FixedPointError, ArithmeticError):
                    if attempt == self.nu.max_halvings:
                        raise
                    dt *= .5
                    self.retries += 1
        if self.ph.eos == "primordial" and self.ph.chemistry:
            self.chemistry(dt)
        if self.ph.radiation or self.ph.forms == "m14" or (self.ph.lines and self.ph.eos == "primordial"):
            self.radiation(dt)
            if self.ph.eos == "primordial":
                self._finish_temperature()
        self.t += dt
        self.steps += 1
        self.last_dt = dt
        if self.sink_radius is not None:
            self._absorb()
        return dt

    def _finish_temperature(self):
        k = self.k
        rho = self.density()
        n = rho/eos.MASS_PER_H
        kin = np.flatnonzero(~self.equilibrium)
        kin = kin[kin >= k]
        if kin.size:
            self.T[kin] = vec.temperature_frozen(self.u[kin], self.comp(kin), self.T[kin])
        self._equilibrate(n)

    # --- sink --------------------------------------------------------------------
    def create_sink(self, radius):
        """All shells whose outer edge lies inside radius become the sink (plan phase_2)."""
        self.sink_radius = float(radius)
        self._absorb()

    def _absorb(self):
        """Absorb every shell whose outer edge lies inside the sink radius (plan phase_2).

        The innermost active shell k is then carried rigidly by edge k+1, which holds
        its whole mass plus half the next shell's. The energy of everything that
        leaves the active set, including the velocity change of that carried mass,
        is booked to the sink so that the ledger stays closed by construction."""
        N = self.dm.size
        changed = False
        before = self.energy()
        while self.k < N-1 and (self.r[self.k+1] <= self.sink_radius or (self.k and self.r[self.k] <= 0.)):
            j = self.k
            self.sink_mass += self.dm[j]
            self.k = j+1
            self.absorbed.append((j, self.t, self.sink_mass))
            changed = True
        if changed or (self.k and not hasattr(self, "rho_inner")):
            k = self.k
            self.dual[k+1] = self.dm[k]+(.5*self.dm[k+1] if k+1 < N else 0.)
            self.rho_inner = float(spatial._density(self.r[k:k+2], self.dm[k:k+1])[0])
            self.v[:k+1] = 0.
            self._slave(self.r, self.v)
            after = self.energy()
            self.sink_energy += (before["total"]-before["sink"])-(after["total"]-after["sink"])

    # --- diagnostics ---------------------------------------------------------------
    def sound_speed(self):
        k = self.k
        sl = slice(k, None)
        rho = self.density()
        cs = np.zeros(self.dm.size)
        cs[sl] = self._pressure_sound(rho[sl], self.u[sl], self.T[sl], sl)[1]
        return cs

    def forces_now(self):
        """Thermal, gravity and viscous accelerations on edges 1..N (support test inputs)."""
        if self.k:
            raise ValueError("support test applies before the sink exists")
        rho = self.density()
        sl = slice(None)
        p, cs, _ = self._pressure_sound(rho, self.u, self.T, sl)
        p = p+rho*self.eps/3
        jump = np.maximum(0., self.v[:-1]-self.v[1:])
        q = rho*(self.nu.viscosity_quadratic*jump**2+self.nu.viscosity_linear*cs*jump)
        th, gr, vi = spatial.radial_accelerations(self.r, G*self.m_edge, self.dual[1:], p, q, self.p_out)
        return rho, cs, th, gr, vi


    # --- scored-run diagnostics (plan scoring) ------------------------------------
    def inflow_rates(self, radii):
        """B1: Mdot = -4 pi r^2 rho v on active edges, interpolated linearly in log r."""
        k = self.k
        rho = self.density()
        e = np.arange(k+1, self.dm.size)          # interior active edges
        rho_e = .5*(rho[e-1]+rho[e])
        mdot = -4*pi*self.r[e]**2*rho_e*self.v[e]
        lr = np.log(self.r[e])
        out = {}
        for R in radii:
            x = log(R)
            out[R] = float(np.interp(x, lr, mdot)) if lr[0] <= x <= lr[-1] else None
        return out

    def specific_energy(self):
        """Per active shell: v^2/2 + thermal + radiation - G m / r at the shell centre
        (chemical binding excluded), and the centre velocity."""
        k = self.k
        sl = slice(k, None)
        vc = .5*(self.v[k:-1]+self.v[k+1:])
        rc = .5*(self.r[k:-1]+self.r[k+1:])
        mc = .5*(self.m_edge[k:-1]+self.m_edge[k+1:])
        if self.ph.eos == "primordial":
            th = vec.thermal_per_H(self.T[sl], self.comp(sl))/eos.MASS_PER_H
        else:
            th = self.u[sl]
        return .5*vc*vc+th+self.eps[sl]-G*mc/rc, vc

    def bound_infalling_mass(self):
        e, vc = self.specific_energy()
        return float(np.sum(self.dm[self.k:][(e < 0) & (vc < 0)]))

    def model_limited(self):
        """Plan opacity validity rule (README): per active shell, True when hotter than
        2e4 K, or when an out-of-range term carries >= 1% of either mean and the
        shell's Planck optical depth to the edge is >= 0.01."""
        k = self.k
        sl = slice(k, None)
        rho = self.density()
        n = rho/eos.MASS_PER_H
        T = self.T[sl]
        flags = np.asarray(eos.helium_limited(T)).copy()
        if self.ph.eos != "primordial":
            return flags
        kP, _ = self.opacities(n, sl)
        tau = self.optical_depth(rho, kP, sl)
        for i in np.flatnonzero(~flags & (tau >= .01)):
            if not op.out_of_range(T[i]):
                continue
            j = i+k
            c = {key: float(getattr(self, key)[j]) for key in ("xa", "x2", "xp", "xm", "xe")}
            res = op.means(float(n[j]), float(T[i]), c, cia_rosseland_scale=self.ph.cia_rosseland_scale)
            flags[i] = op.model_limited(res, float(tau[i]))
        return flags

    def entropy_profile(self, shells):
        """B2: s/R per gram (R = k_B / m_H) of the first `shells` shells, eos.entropy_per_gram_over_R."""
        rho = self.density()
        out = []
        for j in range(shells):
            c = {key: float(getattr(self, key)[j]) for key in ("xa", "x2", "xp", "xm", "xe")}
            out.append(eos.entropy_per_gram_over_R(float(rho[j]/eos.MASS_PER_H), float(self.T[j]), c))
        return np.array(out)

    # --- state for restarts ---------------------------------------------------------
    _ARRAYS = ("r", "v", "dm", "m_edge", "dual", "u", "eps", "T", "x2", "xe", "xm", "xa", "xp", "y",
               "equilibrium", "saha_forced")
    _SCALARS = ("p_out", "k", "t", "steps", "radiated", "sink_mass", "sink_energy", "last_dt", "retries",
                "dT_frac", "E0")

    def save(self, path):
        data = {a: getattr(self, a) for a in self._ARRAYS}
        meta = {a: getattr(self, a) for a in self._SCALARS}
        meta.update(sink_radius=self.sink_radius, rho_inner=getattr(self, "rho_inner", None),
                    physics=self.ph.__dict__, numerics=self.nu.__dict__, absorbed=self.absorbed)
        import json
        np.savez(path, meta=json.dumps(meta), **data)

    @classmethod
    def load(cls, path):
        import json
        z = np.load(path)
        meta = json.loads(str(z["meta"]))
        self = cls.__new__(cls)
        self.ph = Physics(**meta.pop("physics"))
        self.nu = Numerics(**meta.pop("numerics"))
        for a in cls._ARRAYS:
            setattr(self, a, z[a].copy())
        self.absorbed = [tuple(x) for x in meta.pop("absorbed")]
        rho_inner = meta.pop("rho_inner")
        if rho_inner is not None:
            self.rho_inner = rho_inner
        for key, value in meta.items():
            setattr(self, key, value)
        return self


# --- support tracking (M14 evolve logic, with M17's two declared input changes) ---
SUPPORT = replace(spatial.Config(), min_core_radius=0.)


def core_boundary_density(r, v, rho, cs):
    """Plan phase_1: density of the first shell, counting outward, whose inner edge
    infalls faster than its sound speed; inf if none."""
    fast = np.flatnonzero(-v[:-1] > cs)
    return float(rho[fast[0]]) if fast.size else float("inf")


class SupportTracker:
    """Applies spatial.support unchanged each step and keeps M14 evolve's window logic:
    tracked shells frozen at the start of a qualifying window, retained radius
    spread at most max_retained_radius_spread, confirmation after
    min_sound_crossings accumulated sound-crossing times."""

    def __init__(self, config=SUPPORT):
        self.c = config
        self.tracked = None
        self.edges = None
        self.window = None
        self.continuous = 0.
        self.start = None
        self.old = None
        self.first_confirmed = None

    def _call(self, model, fixed):
        rho, cs, th, gr, vi = model.forces_now()
        c = replace(self.c, rho_stiff=core_boundary_density(model.r, model.v, rho, cs))
        kw = dict(fixed_inner_shells=self.tracked, fixed_test_edges=self.edges) if fixed else {}
        return spatial.support(model.r, model.v, model.dm, rho, cs, th, gr, vi, c, **kw)

    def update(self, model, dt):
        c = self.c
        d = self._call(model, self.tracked is not None)
        if self.tracked is not None and d["qualifies"]:
            rr = d["tracked_inner_radius"]
            self.window["R_min"] = min(self.window["R_min"], rr)
            self.window["R_max"] = max(self.window["R_max"], rr)
            d["qualifies"] = self.window["R_max"]/self.window["R_min"]-1 <= c.max_retained_radius_spread
        if self.tracked is not None and d["qualifies"]:
            self.continuous += .5*dt*(1/d["sound_crossing_time"]+1/self.old["sound_crossing_time"])
            if self.first_confirmed is None and self.continuous >= c.min_sound_crossings:
                self.first_confirmed = dict(time=model.t, window_start=self.start,
                                            accumulated_sound_crossings=self.continuous, **d)
        else:
            if self.tracked is not None:
                d = self._call(model, False)
            self.tracked = d["core_shells"] if d["qualifies"] else None
            self.edges = d["test_edges"] if d["qualifies"] else None
            self.start = model.t if self.tracked is not None else None
            self.window = (dict(R_min=d["tracked_inner_radius"], R_max=d["tracked_inner_radius"])
                           if self.tracked is not None else None)
            self.continuous = 0.
        self.old = d
        return d


# --- initial conditions ------------------------------------------------------------
class LaneEmden:
    """Lane-Emden solution (polytrope index n, or isothermal) with dense output.

    shape(xi) is theta^n or exp(-psi); mass(xi) = -xi^2 theta' or xi^2 psi'
    (dimensionless enclosed mass); xi_of_mass inverts mass by log-log
    interpolation on a fine grid, refined by Newton on the dense output.
    """

    def __init__(self, n_index=None, xi_max=None):
        self.n, self.iso = n_index, n_index is None
        iso = self.iso

        def rhs(x, y):
            if iso:
                return [y[1], np.exp(-y[0])-2*y[1]/x]
            return [y[1], -max(y[0], 0.)**n_index-2*y[1]/x]
        x0 = 1e-5
        # Series start: psi = x^2/6 - x^4/120; theta = 1 - x^2/6 + n x^4/120.
        y0 = ([x0**2/6-x0**4/120, x0/3-x0**3/30] if iso else
              [1-x0**2/6+n_index*x0**4/120, -x0/3+n_index*x0**3/30])
        events = None
        if not iso:
            def surface(x, y):
                return y[0]
            surface.terminal = True
            events = surface
        sol = solve_ivp(rhs, (x0, xi_max if iso else 20.), y0, events=events, rtol=1e-12,
                        atol=1e-15, dense_output=True, method="DOP853")
        self.sol, self.x0 = sol, x0
        self.xi1 = float(sol.t[-1]) if xi_max is None else float(xi_max)
        grid = np.geomspace(1e-3, self.xi1, 4001)
        self._lx, self._lm = np.log(grid), np.log(self.mass(grid))

    def _y(self, xi):
        xi = np.atleast_1d(np.asarray(xi, dtype=float))
        out = np.empty((2, xi.size))
        small = xi < self.x0
        x = xi[small]
        out[:, small] = ([x**2/6, x/3] if self.iso else [1-x**2/6, -x/3])
        if (~small).any():
            out[:, ~small] = self.sol.sol(np.minimum(xi[~small], self.sol.t[-1]))
        return out

    def shape(self, xi):
        y = self._y(xi)
        return np.exp(-y[0]) if self.iso else np.maximum(y[0], 0.)**self.n

    def mass(self, xi):
        xi = np.atleast_1d(np.asarray(xi, dtype=float))
        y = self._y(xi)
        return xi**2*(y[1] if self.iso else -y[1])

    def xi_of_mass(self, m):
        m = np.atleast_1d(np.asarray(m, dtype=float))
        xi = np.zeros_like(m)
        pos = m > 0
        x = np.exp(np.interp(np.log(m[pos]), self._lm, self._lx, left=-np.inf))
        x = np.where(np.isfinite(x) & (x > 0), x, (3*m[pos])**(1/3))
        for _ in range(4):
            x = x-(self.mass(x)-m[pos])/(x*x*self.shape(x))
        xi[pos] = x
        return xi


def mass_grid(n_shells, total, m1):
    """Plan: edges uniform in log m from m1 to the total, plus m0 = 0."""
    return np.r_[0., np.geomspace(m1, total, n_shells)]


def specific_angular_momentum(r0_edges, rho0, omega):
    """Plan rotation: j of rigid rotation, (2/3) Omega r^2 mass-averaged over each shell."""
    r5 = np.diff(r0_edges**5)
    r3 = np.diff(r0_edges**3)
    del rho0  # uniform within a shell at the start
    return (2/3)*omega*(3/5)*r5/r3


def envelope(n_shells, profile="uniform", envelope_file="experiments/m14/envelopes.json"):
    """The plan's starting state from M13's envelope (inputs.envelope)."""
    import json
    with open(envelope_file) as fh:
        b = json.load(fh)["boundary_reported"]
    M = b["mass_msun"]*MSUN
    R = b["radius_pc"]*PC
    m = mass_grid(n_shells, M, 2e-5*MSUN*(256/n_shells))
    if profile == "uniform":
        r = R*(m/M)**(1/3)
    elif profile == "bonnor_ebert_like":
        le = LaneEmden(None, xi_max=6.451)
        r = le.xi_of_mass(m/M*le.mass(le.xi1)[0])*R/le.xi1
        r[-1] = R
    else:
        raise ValueError(profile)
    v = b["radial_velocity_kms"]*1e5*r/R
    return dict(r=r, v=v, dm=np.diff(m), T=b["T_K"], x2=b["x_H2"], xe=b["x_e"], boundary=b,
                mass=M, radius=R)


def run_until(model, stop, *, max_steps=5_000_000, wall_seconds=24*3600, callback=None):
    """Step until stop(model) returns a reason, or the step or wall limit."""
    t0 = monotonic()
    while True:
        reason = stop(model)
        if reason:
            return reason
        if model.steps >= max_steps:
            return "step_limit"
        if monotonic()-t0 > wall_seconds:
            return "wall_limit"
        dt = model.step()
        if callback is not None:
            callback(model, dt)


def onezone(n_of_t, times, *, T0, x2, xe, physics, record=None):
    """One parcel under prescribed density n_H(t) on the given time grid (consistency tests only).

    forms "m14" uses M14's line and CIE forms; "m12" removes the H2 formation
    heat, which M12's trace-chemistry energy equation does not have.

    Uses the collapse code's EOS, chemistry and cooling on a single shell;
    compression work du = (P / rho^2) d rho with the pressure at the
    step midpoint (one predictor pass). Returns rows (t, n_H, T, x2, xe, mode)
    and the energy ledger per gram (work in, heat given back, radiated).
    """
    ph = replace(physics, hydro=False, radiation=False)
    n0 = n_of_t(0.)
    rho0 = n0*eos.MASS_PER_H
    dm = np.array([1e30])
    R = (dm[0]/(VOL*rho0))**(1/3)
    model = Collapse(np.array([0., R]), np.zeros(2), dm, physics=ph, T=T0, x2=x2, xe=xe)
    times = np.asarray(times, dtype=float)
    rows = []

    def put(t):
        rows.append((t, float(model.density()[0]/eos.MASS_PER_H), float(model.T[0]), float(model.x2[0]),
                     float(model.xe[0]), bool(model.equilibrium[0])))
    put(0.)
    e_start = float(model.u[0])
    work = injected = 0.
    for t0, t1 in zip(times[:-1], times[1:]):
        dt = t1-t0
        rho_a = model.density()[0]
        rho_b = n_of_t(t1)*eos.MASS_PER_H
        p_a = vec.pressure(rho_a, model.T, model.comp())[0]
        u_pred = model.u[0]+p_a/rho_a**2*(rho_b-rho_a)
        T_b = vec.temperature_frozen(np.array([u_pred]), model.comp(), model.T)
        p_b = vec.pressure(rho_b, T_b, model.comp())[0]
        dw = .5*(p_a/rho_a**2+p_b/rho_b**2)*(rho_b-rho_a)
        model.u[0] += dw
        work += dw
        model.r[1] = (dm[0]/(VOL*rho_b))**(1/3)
        model.T = vec.temperature_frozen(model.u, model.comp(), T_b)
        if ph.chemistry:
            chem0 = vec.chemical_per_H(model.comp())[0]
            model.chemistry(dt)
            if ph.forms == "m12":
                # M12's energy equation has no chemical energy: give back the
                # formation (binding) heat so the thermal energy is unchanged.
                give = (vec.chemical_per_H(model.comp())[0]-chem0)/eos.MASS_PER_H
                model.u[0] += give
                injected += give
                model._finish_temperature()
        if ph.lines or ph.forms == "m14":
            model.radiation(dt)
            model._finish_temperature()
        model.t = t1
        put(t1)
        if record is not None and record(model):
            break
    # Ledger per gram: u - u0 = work + injected - radiated.
    radiated = model.radiated/dm[0]
    residual = float(model.u[0])-e_start-work-injected+radiated
    scale = max(abs(work), abs(radiated), abs(injected), 1e-300)
    return rows, dict(work=work, injected=injected, radiated=radiated, relative_residual=residual/scale)
