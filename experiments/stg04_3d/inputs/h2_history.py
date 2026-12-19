"""Recomputation of the initial x_H2 (docs/drafts/stg04-3d-xh2-recompute-plan.md, steps 2 to 5).
Written on Peter's "Write the code" (2026-12-19 19:59 UTC); nothing here runs CAMB, and no value
from it replaces the figure value (inputs/x_h2_source.py) until Peter approves the CAMB runs and
the plan's wording change.

The network is the hydrogen part of Galli & Palla (1998, A&A 335, 403; arXiv:astro-ph/9803315)
Table 1, transcribed on 2026-12-19 from the arXiv HTML rendering of the paper: the reactions in
bold there, which their section 5 calls the minimal model for H2, plus H6 (H- + H+ -> H2+ + e)
and H11 (H2+ dissociative recombination). Rates are in cm^3/s (two-body) or 1/s (photo), with
Tg the gas and Tr the radiation temperature (K):

  H3  H + e -> H- + photon         1.4e-18 Tg^0.928 exp(-Tg/16200)                       (DJ)
  H4  H- + photon -> H + e         1.1e-1 Tr^2.13 exp(-8823/Tr)                          (DJ)
  H5  H- + H -> H2 + e             1.5e-9 (Tg <= 300); 4.0e-9 Tg^-0.17 (Tg > 300)        (LDZ)
  H6  H- + H+ -> H2+ + e           6.9e-9 Tg^-0.35 (Tg <= 8000); 9.6e-7 Tg^-0.9          (Po)
  H7  H- + H+ -> 2H                5.7e-6 Tg^-0.5 + 6.3e-8 - 9.2e-11 Tg^0.5 + 4.4e-13 Tg (MAP)
  H8  H + H+ -> H2+ + photon       dex[-19.38 - 1.523 lg Tg + 1.118 (lg Tg)^2
                                        - 0.1269 (lg Tg)^3], 1 <= Tg <= 32000            (RP, SBD)
  H9  H2+ + photon -> H + H+       LTE: 1.63e7 exp(-32400/Tr)  (their standard choice)   (Ar, St)
                                   v = 0: 2.0e1 Tr^1.59 exp(-82000/Tr)                   (Du)
  H10 H2+ + H -> H2 + H+           6.4e-10                                               (KAH)
  H11 H2+ + e -> 2H                2.0e-7 Tg^-0.5 (v = 0)                                (SDGR)
  H15 H2 + H+ -> H2+ + H           3.0e-10 exp(-21050/Tg) (Tg <= 1e4); 1.5e-10 exp(-14000/Tg)

Galli & Palla 1998 adopt the LTE rate for H9 in their standard model and say the true H2 history
lies between their v = 9 and LTE curves; the v = 0 rate here is a sensitivity comparison, not a
proven bound on a level-resolved solution (Dots, H2 review item 3). The CMB rates here are
thermal only. Left out, and to be named as limits of the result: the helium route through HeH+ (their Table 3),
the 2013 review's updates to these rates, and non-thermal photons from recombination (Hirata &
Padmanabhan 2006), which suppress H- further.

Method: x_e and T_gas come from a tabulated recombination history (CAMB's x_e and T_b, read by
`camb_history`), not evolved; H+ is taken as x_e, valid once helium has recombined, so the
integration starts at z = 1500 with x_H2 = 0. H- and H2+ are in steady state by default; `full`
integrates them too. The step is backward Euler in ln(1 + z), the species solved in turn
(Gauss-Seidel) and each step's linear equations solved exactly, so stiff photo-rates are stable.
The number of steps is doubled until x_H2 at the last redshift changes by under 0.1%."""
import math
from dataclasses import dataclass

import numpy as np

from experiments.stg04_3d.common import clock

M_H = 1.6735575e-24              # g
RHO_CRIT_H2 = 1.87847e-29        # g cm^-3 for h = 1
MYR_S = clock.MYR_S
X_PLAN = 0.755

# Validation targets (plan step 4), at the source papers' own cosmologies. Coppola et al. 2011's
# cosmological parameters are to be read from that paper before the validation runs; until they
# are, its check refuses to run.
TARGETS = {
    "galli_palla_2013": {"x_h2_z10": 6.3e-7, "cosmology": {"h": 0.704, "omega_b": 0.0455,
                                                            "omega_dm": 0.228}},
    "coppola_2011": {"x_h2_z10": 5.76e-7, "cosmology": None},
}
TARGET_RTOL = 0.10


def k3(Tg):
    return 1.4e-18 * Tg ** 0.928 * np.exp(-Tg / 16200.0)


def k4(Tr):
    return 1.1e-1 * Tr ** 2.13 * np.exp(-8823.0 / Tr)


def k5(Tg):
    Tg = np.asarray(Tg, float)
    return np.where(Tg <= 300.0, 1.5e-9, 4.0e-9 * Tg ** -0.17)


def k6(Tg):
    Tg = np.asarray(Tg, float)
    return np.where(Tg <= 8000.0, 6.9e-9 * Tg ** -0.35, 9.6e-7 * Tg ** -0.9)


def k7(Tg):
    return 5.7e-6 * Tg ** -0.5 + 6.3e-8 - 9.2e-11 * Tg ** 0.5 + 4.4e-13 * Tg


def k8(Tg):
    lg = np.log10(np.clip(Tg, 1.0, 32000.0))
    return 10.0 ** (-19.38 - 1.523 * lg + 1.118 * lg ** 2 - 0.1269 * lg ** 3)


def k9(Tr, variant="LTE"):
    if variant == "LTE":
        return 1.63e7 * np.exp(-32400.0 / Tr)
    if variant == "v0":
        return 2.0e1 * Tr ** 1.59 * np.exp(-82000.0 / Tr)
    raise ValueError(variant)


K10 = 6.4e-10


def k11(Tg):
    return 2.0e-7 * Tg ** -0.5


def k15(Tg):
    Tg = np.asarray(Tg, float)
    return np.where(Tg <= 1e4, 3.0e-10 * np.exp(-21050.0 / Tg), 1.5e-10 * np.exp(-14000.0 / Tg))


@dataclass(frozen=True)
class Background:
    """The cosmology the history is computed for: H0 (km/s/Mpc), Omega_b h^2, Omega_c h^2,
    T_CMB (K) and the hydrogen mass fraction."""
    H0: float = 67.4
    ombh2: float = 0.0224
    omch2: float = 0.120
    T_cmb: float = 2.7255
    X: float = X_PLAN

    def cosmology(self):
        return clock.Cosmology(H0=self.H0, ombh2=self.ombh2, omch2=self.omch2, T_cmb=self.T_cmb)

    def n_H(self, z):
        """Hydrogen nuclei per proper cm^3."""
        return self.X * RHO_CRIT_H2 * self.ombh2 / M_H * (1.0 + np.asarray(z, float)) ** 3

    def hubble_s(self, z):
        c = self.cosmology()
        zp = 1.0 + np.asarray(z, float)
        E = np.sqrt(c.omega_r * zp ** 4 + c.omega_m * zp ** 3 + c.omega_l)
        return self.H0 * E / clock.MPC_KM

    @classmethod
    def from_paper(cls, h, omega_b, omega_dm, T_cmb=2.725, X=X_PLAN):
        return cls(H0=100.0 * h, ombh2=omega_b * h ** 2, omch2=omega_dm * h ** 2, T_cmb=T_cmb, X=X)


@dataclass(frozen=True)
class History:
    """A recombination history: z (decreasing), x_e = n_e / n_H and T_gas (K) at each."""
    z: np.ndarray
    x_e: np.ndarray
    T_gas: np.ndarray

    def __post_init__(self):
        z = np.asarray(self.z, float)
        if z.ndim != 1 or z.size < 2 or np.any(np.diff(z) >= 0):
            raise ValueError("z must be a decreasing sequence")
        for a in (self.x_e, self.T_gas):
            a = np.asarray(a, float)
            if a.shape != z.shape or not np.all(np.isfinite(a)) or np.any(a <= 0):
                raise ValueError("x_e and T_gas must be positive and finite at every z")

    def at(self, z):
        lz = np.log1p(np.asarray(self.z, float))[::-1]
        q = np.log1p(z)
        xe = np.exp(np.interp(q, lz, np.log(np.asarray(self.x_e, float))[::-1]))
        tg = np.exp(np.interp(q, lz, np.log(np.asarray(self.T_gas, float))[::-1]))
        return float(xe), float(tg)


def camb_history(camb, background=Background(), z_hi=1500.0, z_lo=10.0, n=3000):
    """x_e and T_b from CAMB (the M07 CAMB 2.0.5 build), on a grid even in ln(1 + z). Runs CAMB,
    so it is called only where Peter has approved CAMB runs."""
    version = getattr(camb, "__version__", None)
    if version != "2.0.5":
        raise ValueError(f"CAMB 2.0.5 required, found {version}")
    p = camb.CAMBparams()
    p.set_cosmology(H0=background.H0, ombh2=background.ombh2, omch2=background.omch2,
                    TCMB=background.T_cmb, YHe=1.0 - background.X, nnu=clock.N_EFF, mnu=0.0,
                    omk=0.0)
    p.Reion.Reionization = False
    p.WantCls = p.Want_CMB = False
    res = camb.get_background(p)
    z = np.expm1(np.linspace(math.log1p(z_hi), math.log1p(z_lo), n))
    ev = res.get_background_redshift_evolution(z, ["x_e", "T_b"], format="dict")
    return History(z=z, x_e=np.asarray(ev["x_e"], float), T_gas=np.asarray(ev["T_b"], float))


def _photo(Tr, variant, cmb_photo):
    """The CMB photo-rates H4 and H9, or zero for both (Grackle's case, recompute plan §1)."""
    return (k4(Tr), k9(Tr, variant)) if cmb_photo else (0.0, 0.0)


def _steady(n, xe, xh, xh2, Tg, Tr, variant, cmb_photo=True):
    """Steady-state H- and H2+ fractions per H nucleus."""
    xp = xe
    p4, p9 = _photo(Tr, variant, cmb_photo)
    hm = k3(Tg) * n * xh * xe / (p4 + n * (k5(Tg) * xh + (k6(Tg) + k7(Tg)) * xp))
    form = n * (k8(Tg) * xh * xp + k6(Tg) * hm * xp + k15(Tg) * xh2 * xp)
    h2p = form / (p9 + n * (K10 * xh + k11(Tg) * xe))
    return float(hm), float(h2p)


def integrate(history, background=Background(), z_start=None, z_end=None, steps=2000,
              variant="LTE", full=False, x_h2_start=0.0, cmb_photo=True):
    """x_H2(z) per H nucleus from z_start down to z_end. Returns {"z", "x_h2", "x_hm",
    "x_h2p", "hydrogen"} arrays; "hydrogen" is the sum of hydrogen nuclei per nucleus, H0 + H+
    + 2 H2 + H- + 2 H2+, which is 1 by construction and checked."""
    z_start = float(history.z[0] if z_start is None else z_start)
    z_end = float(history.z[-1] if z_end is None else z_end)
    q = np.linspace(math.log1p(z_start), math.log1p(z_end), steps + 1)
    zs = np.expm1(q)
    x2, hm, h2p = float(x_h2_start), 0.0, 0.0
    out = {k: np.empty(steps + 1) for k in ("x_h2", "x_hm", "x_h2p", "hydrogen")}
    xe0, tg0 = history.at(zs[0])
    n0 = float(background.n_H(zs[0]))
    hm, h2p = _steady(n0, xe0, 1.0 - xe0, x2, tg0, background.T_cmb * (1 + zs[0]), variant,
                      cmb_photo)

    def record(i, xe):
        out["x_h2"][i], out["x_hm"][i], out["x_h2p"][i] = x2, hm, h2p
        xh = 1.0 - xe - 2 * x2 - hm - 2 * h2p
        out["hydrogen"][i] = xh + xe + 2 * x2 + hm + 2 * h2p
    record(0, xe0)
    for i in range(1, steps + 1):
        z = zs[i]
        dt = (q[i - 1] - q[i]) / float(background.hubble_s(z))       # dt = -dln(1+z) / H
        xe, Tg = history.at(z)
        Tr = background.T_cmb * (1 + z)
        n = float(background.n_H(z))
        xh = 1.0 - xe - 2 * x2 - hm - 2 * h2p
        xp = xe
        p4, p9 = _photo(Tr, variant, cmb_photo)
        if full:
            hm_prev, h2p_prev = out["x_hm"][i - 1], out["x_h2p"][i - 1]
            for _ in range(3):                                   # Gauss-Seidel, implicit each
                hm = float((hm_prev + dt * k3(Tg) * n * xh * xe) /
                           (1 + dt * (p4 + n * (k5(Tg) * xh + (k6(Tg) + k7(Tg)) * xp))))
                form = n * (k8(Tg) * xh * xp + k6(Tg) * hm * xp + k15(Tg) * x2 * xp)
                h2p = float((h2p_prev + dt * form) /
                            (1 + dt * (p9 + n * (K10 * xh + k11(Tg) * xe))))
        else:
            hm, h2p = _steady(n, xe, xh, x2, Tg, Tr, variant, cmb_photo)
        prod = n * (k5(Tg) * hm * xh + K10 * h2p * xh)
        loss = n * k15(Tg) * xp
        x2 = float((out["x_h2"][i - 1] + dt * prod) / (1 + dt * loss))
        record(i, xe)
    out["z"] = zs
    if np.max(np.abs(out["hydrogen"] - 1.0)) > 1e-12:
        raise AssertionError("hydrogen nuclei not conserved")
    return out


CHECK_Z = (200.0, 150.0, 100.0, 30.0)


def converged(history, background=Background(), steps=1000, rtol=1e-3, max_doublings=8,
              check_z=CHECK_Z, **kw):
    """Doubles the step count until x_H2 changes by under rtol at every check redshift inside
    the run (z = 200, through the fast rise, and the plateau) and at its last point. Returns
    (result, steps used, largest relative change)."""
    prev = integrate(history, background, steps=steps, **kw)
    for _ in range(max_doublings):
        steps *= 2
        cur = integrate(history, background, steps=steps, **kw)
        zs = [z for z in check_z if cur["z"][-1] <= z <= cur["z"][0]]
        pairs = [(x_h2_at(cur, z), x_h2_at(prev, z)) for z in zs] + \
                [(cur["x_h2"][-1], prev["x_h2"][-1])]
        change = max(abs(a / b - 1) if b > 0 else (0.0 if a == 0 else math.inf) for a, b in pairs)
        if change < rtol:
            return cur, steps, change
        prev = cur
    raise RuntimeError(f"no convergence to {rtol} in {steps} steps")


def x_h2_at(result, z):
    q = np.log1p(result["z"])[::-1]
    return float(np.exp(np.interp(math.log1p(z), q, np.log(np.maximum(result["x_h2"], 1e-300))[::-1])))


def validate(result, target):
    """A run at a source paper's own cosmology against its z = 10 freeze-out value."""
    t = TARGETS[target]
    if t["cosmology"] is None:
        raise ValueError(f"{target}: its cosmology is to be read from the paper first")
    got = x_h2_at(result, 10.0)
    rel = got / t["x_h2_z10"] - 1
    return {"target": target, "x_h2_z10": got, "expected": t["x_h2_z10"], "rel": rel,
            "verdict": abs(rel) <= TARGET_RTOL}


def recompute(history_for, background=Background()):
    """Step 5: x_H2 at z = 200 for the plan's cosmology with the LTE rate, and with the v = 0 rate
    as a sensitivity comparison (not a bound), each converged. `history_for(background)` supplies the recombination history
    (camb_history on yixin)."""
    h = history_for(background)
    lte, n_lte, c_lte = converged(h, background, variant="LTE")
    v0, n_v0, c_v0 = converged(h, background, variant="v0")
    return {"x_h2_z200": x_h2_at(lte, 200.0), "x_h2_z200_v0": x_h2_at(v0, 200.0),
            "steps": {"LTE": n_lte, "v0": n_v0}, "last_change": {"LTE": c_lte, "v0": c_v0},
            "unit": "n_H2 / n_H",
            "network": "Galli & Palla 1998 Table 1, hydrogen minimal model with H6 and H11"}
