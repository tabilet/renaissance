"""M17's collapse code with helium ionization and an optional host halo (plan.json physics).

`Collapse` subclasses M17's Collapse, which is imported and never edited or
patched. Each overridden method and its difference from M17's is listed in
README.md. In short:

- helium=True (the default): equilibrium shells carry He+ and He++ by Saha
  (vec.composition), and every EOS, opacity and heat-capacity call reads
  M19's vec and opacity modules; kinetic shells keep helium neutral, as in
  M17. helium=False runs M17's own methods unchanged (the host-off test).
- host: Host(setting, halo) with setting "none", "acting" or "control". An
  acting halo adds -(psi(r1) - psi(r0)) / (r1 - r0) to every moving edge's
  acceleration (halo.Halo.acceleration) and the ledger term
  sum(dual x psi(r)); a control halo is booked in energy()["halo"] but adds
  no force and is not part of the total, so its dynamics are those of "none".
- self_gravity=False removes the gas's own gravity (force, ledger and the
  support test's gravity); it exists only for the plan's hydrostatic test of
  gas in a fixed halo potential.

Starting profiles (plan physics.starting_profiles) are built by cloud().

Code checks are in test_collapse.py; they are not physical evidence.
"""
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from experiments.m14 import spatial
from experiments.m17 import collapse as cl, vec as v17
from experiments.m19 import eos, halo as hl, opacity as o, vec

G = cl.G
MSUN = cl.MSUN
PC = cl.PC
VOL = cl.VOL
Physics = cl.Physics
Numerics = cl.Numerics
SETTINGS = ("none", "acting", "control")
PLAN = Path(__file__).with_name("plan.json")


@dataclass(frozen=True)
class Host:
    setting: str = "none"
    halo: hl.Halo | None = None

    def __post_init__(self):
        if self.setting not in SETTINGS:
            raise ValueError(self.setting)
        if self.setting != "none" and self.halo is None:
            raise ValueError("a halo setting needs a halo")

    @property
    def acting(self):
        return self.setting == "acting"

    def to_dict(self):
        return dict(setting=self.setting, halo=None if self.halo is None else self.halo.to_dict())

    @classmethod
    def from_dict(cls, d):
        return cls(d["setting"], None if d["halo"] is None else hl.Halo(**d["halo"]))


class Collapse(cl.Collapse):
    _ARRAYS = cl.Collapse._ARRAYS+("y1", "y2")

    def __init__(self, r, v, dm, *, host=Host(), helium=True, self_gravity=True, **kw):
        ph = kw.get("physics", Physics())
        self.host = host
        self.self_gravity = bool(self_gravity)
        self.helium = bool(helium) and ph.eos == "primordial"
        if self.helium and (not ph.ionization or ph.forms != "m17"):
            raise ValueError("helium ionization needs hydrogen ionization and M17's own forms")
        N = np.asarray(dm).size
        self.y1 = np.zeros(N)
        self.y2 = np.zeros(N)
        super().__init__(r, v, dm, **kw)

    # --- composition and EOS -------------------------------------------------
    def comp(self, sl=slice(None)):
        c = super().comp(sl)
        if self.helium:
            c.update(y1=self.y1[sl], y2=self.y2[sl])
        return c

    def _pressure_sound(self, rho, u, T0, sl):
        if not self.helium:
            return super()._pressure_sound(rho, u, T0, sl)
        c = self.comp(sl)
        T = vec.temperature_frozen(u, c, T0)
        p = vec.pressure(rho, T, c)
        return p, np.sqrt(vec.gamma_frozen(T, c)*p/rho), T

    # --- energy ledger ---------------------------------------------------------
    def halo_energy(self):
        """sum(dual x psi(r)) over moving edges; zero without a halo."""
        if self.host.halo is None:
            return 0.
        e0 = self.k+1
        return float(np.sum(self.dual[e0:]*self.host.halo.psi(self.r[e0:])))

    def energy(self):
        d = super().energy()
        if not self.self_gravity:
            d["total"] -= d["gravitational"]
            d["gravitational"] = 0.
        d["halo"] = self.halo_energy()
        if self.host.acting:
            d["total"] += d["halo"]
        return d

    # --- hydro -------------------------------------------------------------------
    def _forces(self, r0, r1, v, u, eps, T0):
        th, gr, vi, extra = super()._forces(r0, r1, v, u, eps, T0)
        if not self.self_gravity:
            gr = np.zeros_like(gr)
        if self.host.acting:
            k = self.k
            gr = gr+self.host.halo.acceleration(r0[k+1:], r1[k+1:])
        return th, gr, vi, extra

    def hydro(self, dt):
        if not self.helium:
            return super().hydro(dt)
        # M17's hydro with M19's frozen-composition temperature at the end.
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
            dV = cl._dvol(r0[k:], r1[k:])
            u1 = u0.copy()
            eps1 = eps0.copy()
            u1[k:] = u0[k:]-(p+q)*dV/self.dm[k:]
            eps1[k:] = eps0[k:]-prad*dV/self.dm[k:]
            dr_change = np.max(np.abs(r1[k+1:]-r_prev[k+1:])/np.diff(r0[k:]))
            du_change = np.max(np.abs(u1[k:]-u_prev[k:])/np.maximum(np.abs(u1[k:]), 1e-300))
            if it >= 1 and dr_change < 1e-12 and du_change < 1e-12:
                break
        else:
            raise cl.FixedPointError("hydro fixed point did not converge")
        sl = slice(k, None)
        T = vec.temperature_frozen(u1[sl], self.comp(sl), Tm)   # before committing anything
        self.r, self.v, self.u, self.eps = r1, v1, u1, eps1
        self.T[sl] = T

    # --- chemistry -----------------------------------------------------------------
    def _update_modes(self, n, force=False):
        super()._update_modes(n, force)
        if self.helium:
            kin = ~self.equilibrium
            self.y1[kin] = 0.
            self.y2[kin] = 0.

    def _equilibrate(self, n):
        if not self.helium:
            return super()._equilibrate(n)
        idx = np.flatnonzero(self.equilibrium)
        idx = idx[idx >= self.k]
        if idx.size == 0:
            return
        y0 = self.y[idx]
        y0 = None if np.any(~np.isfinite(y0)) else y0
        T, c, y = vec.temperature_equilibrium(self.u[idx], n[idx], self.T[idx], y0)
        self.T[idx] = T
        self.y[idx] = y
        for key in ("xa", "x2", "xp", "xm", "xe", "y1", "y2"):
            getattr(self, key)[idx] = c[key]

    # --- radiation -----------------------------------------------------------------
    def opacities(self, n, sl):
        if not self.helium:
            return super().opacities(n, sl)
        if self.ph.kappa_planck is not None:
            kP = np.full(n[sl].size, self.ph.kappa_planck)
        else:
            xm = np.where(self.equilibrium[sl], self.xm[sl], self.hminus_steady(n, sl))
            kP = o.planck_mean(n[sl], self.T[sl], self.comp(sl), xm=xm)
        if self.ph.kappa_rosseland is not None:
            kR = np.full(n[sl].size, self.ph.kappa_rosseland)
        else:
            kR = o.rosseland_mean(n[sl], self.T[sl], self.ph.cia_rosseland_scale)
        return kP, kR

    def radiation(self, dt):
        if not self.helium:
            return super().radiation(dt)
        # M17's radiation with M19's heat capacities (helium's latent heat in equilibrium shells).
        k = self.k
        sl = slice(k, None)
        rho = self.density()
        n = rho/eos.MASS_PER_H
        dm = self.dm[sl]
        T = self.T[sl]
        cv = np.where(self.equilibrium[sl], 0., vec.cv_per_gram(T, self.comp(sl)))
        eqi = np.flatnonzero(self.equilibrium[sl])
        if eqi.size:
            idx = eqi+k
            cv[eqi] = vec.cv_equilibrium(n[idx], self.T[idx], self.comp(idx), self.y[idx])
        kP, kR = self.opacities(n, sl) if (self.ph.radiation or self.ph.lines) else (None, None)
        if self.ph.lines:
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
        aT4 = A_RAD*T**4
        b4 = 4*A_RAD*T**3
        if self.ph.kappa_planck == 0.:
            kap = np.zeros(T.size)
        D = cv+dt*(kap*b4+dlam)
        Bc = kap*(cv+dt*dlam)/D
        Ac = kap*(aT4*(cv+dt*dlam)-b4*dt*lam)/D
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
        Cint = 4*np.pi*r[1:-1]**2*C_LIGHT*lim/chi_e/dist
        dout = r[-1]-rc[-1]
        Rout = min(1/(chi[-1]*dout), 1e150)
        lout = (2+Rout)/(6+3*Rout+Rout*Rout) if self.ph.flux_limiter else 1/3
        Cout = 4*np.pi*r[-1]**2*C_LIGHT*lout/chi[-1]/dout
        excess = V/dt+dm*Bc
        excess[-1] += Cout
        rhs = V*E_old/dt+dm*Ac
        E = cl.diffusion_solve(excess, Cint, rhs)
        X = Ac-Bc*E
        dT = -dt*(kap*(aT4-E)+lam)/D
        lam_act = np.maximum(0., lam+dlam*dT)
        self.u[sl] -= dt*(X+lam_act)
        self.dT_frac = float(np.max(np.abs(dT)/T)) if T.size else 0.
        self.eps[sl] = E/rho[sl]
        self.radiated += dt*(Cout*float(E[-1])+float(np.sum(dm*lam_act)))

    # --- diagnostics -----------------------------------------------------------------
    def forces_now(self):
        rho, cs, th, gr, vi = super().forces_now()
        if not self.self_gravity:
            gr = np.zeros_like(gr)
        if self.host.acting:
            gr = gr-self.host.halo.gravity(self.r[1:])
        return rho, cs, th, gr, vi

    def specific_energy(self):
        """M17's per-shell specific energy with M19's thermal energy, without the gas's
        gravity when self_gravity is off, and with psi at the shell centre when the halo acts."""
        k = self.k
        sl = slice(k, None)
        vc = .5*(self.v[k:-1]+self.v[k+1:])
        rc = .5*(self.r[k:-1]+self.r[k+1:])
        mc = .5*(self.m_edge[k:-1]+self.m_edge[k+1:])
        if self.ph.eos == "primordial":
            th = vec.thermal_per_H(self.T[sl], self.comp(sl))/eos.MASS_PER_H
        else:
            th = self.u[sl]
        e = .5*vc*vc+th+self.eps[sl]
        if self.self_gravity:
            e = e-G*mc/rc
        if self.host.acting:
            e = e+self.host.halo.psi(rc)
        return e, vc

    def _shell_comp(self, j):
        return {key: float(getattr(self, key)[j]) for key in ("xa", "x2", "xp", "xm", "xe", "y1", "y2")}

    def limitations(self, shells=None):
        """Plan model_limited rules (a)-(d) per active shell (or the given shell indices):
        a list of reasons per shell, empty when the shell is not limited."""
        k = self.k
        sl = slice(k, None)
        rho = self.density()
        n = rho/eos.MASS_PER_H
        kP, _ = self.opacities(n, sl)
        tau = self.optical_depth(rho, kP, sl)
        idx = np.arange(k, self.dm.size) if shells is None else np.asarray(shells, dtype=int)
        out = []
        for j in idx:
            c = self._shell_comp(j)
            nj, Tj = float(n[j]), float(self.T[j])
            why = []
            if Tj > eos.T_MAX:
                why.append("a: T > 1e6 K")
            if eos.electron_degeneracy(nj, Tj, c) >= 1:
                why.append("b: degenerate electrons")
            if eos.electron_coupling(nj, Tj, c) >= 1:
                why.append("c: coupled electrons")
            if tau[j-k] >= .01 and Tj <= eos.T_MAX:
                res = o.means(nj, Tj, c, cia_rosseland_scale=self.ph.cia_rosseland_scale)
                for t in res["out_of_range"]:
                    share = max(res["share_P"].get(t, 0.), res["share_R"].get(t, 0.))
                    if share >= .01:
                        why.append(f"d: {t} carries {share:.3g} of a mean")
            out.append(why)
        return out

    def model_limited(self):
        if not self.helium:
            return super().model_limited()
        return np.array([bool(w) for w in self.limitations()])

    def entropy_profile(self, shells):
        if not self.helium:
            return super().entropy_profile(shells)
        rho = self.density()
        return np.array([eos.entropy_per_gram_over_R(float(rho[j]/eos.MASS_PER_H), float(self.T[j]),
                                                     self._shell_comp(j)) for j in range(shells)])

    # --- state for restarts -------------------------------------------------------------
    def save(self, path):
        data = {a: getattr(self, a) for a in self._ARRAYS}
        meta = {a: getattr(self, a) for a in self._SCALARS}
        meta.update(sink_radius=self.sink_radius, rho_inner=getattr(self, "rho_inner", None),
                    physics=self.ph.__dict__, numerics=self.nu.__dict__, absorbed=self.absorbed,
                    host=self.host.to_dict(), helium=self.helium, self_gravity=self.self_gravity)
        np.savez(path, meta=json.dumps(meta), **data)

    @classmethod
    def load(cls, path):
        self = super().load(path)
        self.host = Host.from_dict(self.host)
        return self


C_LIGHT = cl.C_LIGHT
A_RAD = cl.A_RAD


# --- starting profiles (plan physics.starting_profiles) ----------------------------------
def cloud(N, *, mass, radius, T, x2, xe, density="uniform", v_edge=0., omega=0.):
    """Cloud of mass (g) and radius (cm) on M17's grid: edges uniform in log m from
    m_1 = 2e-5 Msun x (256 / N) to the mass, plus m_0 = 0. density "uniform" or
    "bonnor_ebert_like" (the isothermal Lane-Emden shape to xi_max = 6.451); velocity
    v = v_edge r / R (0: static); spin j = (2/3) Omega r^2 per shell (diagnostic only)."""
    m = cl.mass_grid(N, mass, 2e-5*MSUN*(256/N))
    if density == "uniform":
        r = radius*(m/mass)**(1/3)
    elif density == "bonnor_ebert_like":
        le = cl.LaneEmden(None, xi_max=6.451)
        r = le.xi_of_mass(m/mass*le.mass(le.xi1)[0])*radius/le.xi1
        r[-1] = radius
    else:
        raise ValueError(density)
    v = v_edge*r/radius
    dm = np.diff(m)
    rho = dm/(VOL*np.diff(r**3))
    j = cl.specific_angular_momentum(r, rho, omega)
    return dict(r=r, v=v, dm=dm, T=T, x2=x2, xe=xe, j=j, mass=mass, radius=radius)


def pilot_cloud(N, *, density="uniform"):
    """The plan's pilot cloud: M17's baseline values from M14's envelope file, hash-checked."""
    plan = json.loads(PLAN.read_text())
    path = Path(__file__).resolve().parents[2]/"experiments/m14/envelopes.json"
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    want = "7b4c685ad6429390e5f1fec91b03451fa6fe142e1843cc7b5757fdf72fccbc4f"
    if want not in plan["inputs"]["pilot_cloud_values"] or sha != want:
        raise ValueError("envelope file does not match the plan")
    b = json.loads(path.read_text())["boundary_reported"]
    return cloud(N, mass=b["mass_msun"]*MSUN, radius=b["radius_pc"]*PC, T=b["T_K"], x2=b["x_H2"],
                 xe=b["x_e"], density=density, v_edge=b["radial_velocity_kms"]*1e5)


def build(start, *, host=Host(), helium=True, physics=Physics(), numerics=Numerics()):
    return Collapse(start["r"], start["v"], start["dm"], T=start["T"], x2=start["x2"], xe=start["xe"],
                    physics=physics, numerics=numerics, host=host, helium=helium)
