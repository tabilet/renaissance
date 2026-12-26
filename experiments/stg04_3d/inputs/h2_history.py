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
`camb_history` from z = 1500 to 10), not evolved; the history is never extrapolated (a redshift
outside the table raises). H+ is taken as x_e. That counts any He+ left as H+: helium's second
recombination is essentially complete by z = 1500, and what H2 forms there is destroyed again
long before z = 200 (the CMB keeps H- and H2+ photodetached and dissociated above z ~ 400), so
the start does not reach the answer; this is tested by starting at 1500 and at 1200 and
requiring x_H2(z = 200) to agree to 0.1%. Where x_e exceeds the hydrogen not in molecules (only
near z = 1500, where CAMB's x_e can pass 1 with helium's electrons), H+ is capped at that
hydrogen and the excess counted as helium's electrons: x_e stays the electron fraction in every
rate, and neutral H is never negative. The integration starts at z = 1500 with x_H2 = 0.

H- and H2+ are in steady state by default; `full` integrates them too. Each step is backward
Euler in ln(1 + z) for the coupled system: H-, H2+, H2 and neutral H (from conservation) are
solved together by iterating the step's equations, each sweep with every species' newest value,
until no species changes by more than 1e-12 of itself (Dots ebd2125 item 6); the step's
residuals are then checked, and every species, neutral H included, must be finite and
nonnegative. The number of steps is doubled until x_H2 changes by under 0.1% at the check
redshifts.

Status: a result is exploratory until both validations (Galli & Palla 2013 at WMAP7, with its
z = 200 range and z = 10 value; Coppola et al. 2011 at its own cosmology) have passed on it;
`recompute` labels it so, and nothing exploratory is a value for --x-h2."""
import math
from dataclasses import asdict, dataclass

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
    """A recombination history: z (decreasing), x_e = n_e / n_H and T_gas (K) at each, bound to
    the background (cosmology and composition) it was computed for and to its source (for CAMB,
    the version and a hash of the table). A history with no background is a stand-in: it can be
    integrated, but nothing computed on it can validate or be released (Dots ebd2125 third
    review, item 7)."""
    z: np.ndarray
    x_e: np.ndarray
    T_gas: np.ndarray
    background: object = None
    source: str = ""

    def table_sha256(self):
        import hashlib
        h = hashlib.sha256()
        for a in (self.z, self.x_e, self.T_gas):
            h.update(np.ascontiguousarray(np.asarray(a, "<f8")).tobytes())
        return h.hexdigest()

    def __post_init__(self):
        z = np.asarray(self.z, float)
        if z.ndim != 1 or z.size < 2 or np.any(np.diff(z) >= 0):
            raise ValueError("z must be a decreasing sequence")
        for a in (self.x_e, self.T_gas):
            a = np.asarray(a, float)
            if a.shape != z.shape or not np.all(np.isfinite(a)) or np.any(a <= 0):
                raise ValueError("x_e and T_gas must be positive and finite at every z")

    def at(self, z):
        zz = np.asarray(self.z, float)
        if not (zz[-1] * (1 - 1e-9) <= z <= zz[0] * (1 + 1e-9)):
            raise ValueError(f"z = {z} is outside the history's {zz[-1]} to {zz[0]}")
        lz = np.log1p(zz)[::-1]
        q = np.log1p(z)
        xe = np.exp(np.interp(q, lz, np.log(np.asarray(self.x_e, float))[::-1]))
        tg = np.exp(np.interp(q, lz, np.log(np.asarray(self.T_gas, float))[::-1]))
        return float(xe), float(tg)


def camb_history(camb, background=Background(), z_hi=1500.0, z_lo=10.0, n=1000):
    """x_e and T_b from CAMB (the M07 CAMB 2.0.5 build), on a grid even in ln(1 + z) with
    Delta ln(1 + z) = ln(1501 / 11) / 999 = 0.0049. Runs CAMB, so it is called only where Peter
    has approved CAMB runs."""
    return _camb_history(camb, background, z_hi, z_lo, n)


def _camb_history(camb, background, z_hi, z_lo, n):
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
    return History(z=z, x_e=np.asarray(ev["x_e"], float), T_gas=np.asarray(ev["T_b"], float),
                   background=background, source=CAMB_SOURCE)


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


ITER_RTOL = 1e-12
ITER_MAX = 200
RESIDUAL_TOL = 1e-8


def _rates(n, xe, xp, xh, x2, hm, Tg, Tr, variant, cmb_photo):
    """Production and loss terms (per H nucleus per second) of H- and H2+; xe electrons, xp H+."""
    p4, p9 = _photo(Tr, variant, cmb_photo)
    hm_prod = k3(Tg) * n * xh * xe
    hm_loss = p4 + n * (k5(Tg) * xh + (k6(Tg) + k7(Tg)) * xp)
    h2p_prod = n * (k8(Tg) * xh * xp + k6(Tg) * hm * xp + k15(Tg) * x2 * xp)
    h2p_loss = p9 + n * (K10 * xh + k11(Tg) * xe)
    return float(hm_prod), float(hm_loss), float(h2p_prod), float(h2p_loss)


def split(xe, x2, hm, h2p):
    """(H+, neutral H) per H nucleus: H+ is x_e capped at the hydrogen not in H2, H- or H2+."""
    free = 1.0 - 2 * x2 - hm - 2 * h2p
    xp = min(xe, free)
    return xp, free - xp


def _step(prev, dt, n, xe, Tg, Tr, variant, cmb_photo, full):
    """One backward-Euler step of the coupled system, iterated to convergence. Returns
    (x2, hm, h2p, iterations, largest scaled residual)."""
    x2_0, hm_0, h2p_0 = prev
    x2, hm, h2p = prev
    for it in range(1, ITER_MAX + 1):
        xp, xh = split(xe, x2, hm, h2p)
        if not (xh >= 0 and math.isfinite(xh)):
            raise ValueError(f"neutral H {xh} at n = {n}")
        hmP, hmL, _, _ = _rates(n, xe, xp, xh, x2, hm, Tg, Tr, variant, cmb_photo)
        hm_new = (hm_0 + dt * hmP) / (1 + dt * hmL) if full else hmP / hmL
        _, _, pP, pL = _rates(n, xe, xp, xh, x2, hm_new, Tg, Tr, variant, cmb_photo)
        h2p_new = (h2p_0 + dt * pP) / (1 + dt * pL) if full else pP / pL
        prod = n * (k5(Tg) * hm_new * xh + K10 * h2p_new * xh)
        loss = n * k15(Tg) * xp
        x2_new = float((x2_0 + dt * prod) / (1 + dt * loss))
        new = (x2_new, float(hm_new), float(h2p_new))
        change = max(abs(a - b) / max(abs(a), 1e-300) for a, b in zip(new, (x2, hm, h2p)))
        x2, hm, h2p = new
        if change <= ITER_RTOL:
            break
    else:
        raise RuntimeError(f"the coupled step did not converge in {ITER_MAX} sweeps")
    xp, xh = split(xe, x2, hm, h2p)
    for name, v in (("H2", x2), ("H-", hm), ("H2+", h2p), ("H", xh), ("H+", xp)):
        if not (math.isfinite(v) and v >= 0):
            raise ValueError(f"{name} fraction {v} is negative or not finite")
    # the step's own equations, evaluated at the solution, each scaled by its largest term
    hmP, hmL, pP, pL = _rates(n, xe, xp, xh, x2, hm, Tg, Tr, variant, cmb_photo)
    prod = n * (k5(Tg) * hm * xh + K10 * h2p * xh)
    loss = n * k15(Tg) * xp
    res = [abs((x2 - x2_0) - dt * (prod - loss * x2)) / max(x2, x2_0, dt * prod, 1e-300)]
    if full:
        res.append(abs((hm - hm_0) - dt * (hmP - hmL * hm)) / max(hm, hm_0, dt * hmP, 1e-300))
        res.append(abs((h2p - h2p_0) - dt * (pP - pL * h2p)) / max(h2p, h2p_0, dt * pP, 1e-300))
    else:
        res.append(abs(hmP - hmL * hm) / max(hmP, 1e-300))
        res.append(abs(pP - pL * h2p) / max(pP, 1e-300))
    return x2, hm, h2p, it, max(res)


def integrate(history, background=Background(), z_start=None, z_end=None, steps=2000,
              variant="LTE", full=False, x_h2_start=0.0, cmb_photo=True):
    """x_H2(z) per H nucleus from z_start down to z_end. Returns {"z", "x_h2", "x_hm",
    "x_h2p", "x_h", "hydrogen", "meta"}; "hydrogen" is the sum of hydrogen nuclei per nucleus,
    H0 + H+ + 2 H2 + H- + 2 H2+, checked to be 1, and "meta" what the run was: its background,
    variant, photo-rates, coverage, steps, sweeps and largest residual."""
    if history.background is not None and history.background != background:
        raise ValueError(f"the history was computed for {history.background}, not {background}")
    z_start = float(history.z[0] if z_start is None else z_start)
    z_end = float(history.z[-1] if z_end is None else z_end)
    q = np.linspace(math.log1p(z_start), math.log1p(z_end), steps + 1)
    zs = np.expm1(q)
    zs[0], zs[-1] = z_start, z_end
    out = {k: np.empty(steps + 1) for k in ("x_h2", "x_hm", "x_h2p", "x_h", "hydrogen")}
    xe0, tg0 = history.at(zs[0])
    n0 = float(background.n_H(zs[0]))
    x2 = float(x_h2_start)
    hm, h2p = 0.0, 0.0
    for _ in range(ITER_MAX):                      # the start's H- and H2+ in steady state
        xp, xh = split(xe0, x2, hm, h2p)
        hmP, hmL, _, _ = _rates(n0, xe0, xp, xh, x2, hm, tg0, background.T_cmb * (1 + zs[0]),
                                variant, cmb_photo)
        _, _, pP, pL = _rates(n0, xe0, xp, xh, x2, hmP / hmL, tg0,
                              background.T_cmb * (1 + zs[0]), variant, cmb_photo)
        new = (hmP / hmL, pP / pL)
        if new == (hm, h2p):
            break
        hm, h2p = new
    sweeps, worst = 0, 0.0

    def record(i, xe):
        xp, xh = split(xe, x2, hm, h2p)
        out["x_h2"][i], out["x_hm"][i], out["x_h2p"][i], out["x_h"][i] = x2, hm, h2p, xh
        out["hydrogen"][i] = xh + xp + 2 * x2 + hm + 2 * h2p
    record(0, xe0)
    for i in range(1, steps + 1):
        z = zs[i]
        dt = (q[i - 1] - q[i]) / float(background.hubble_s(z))       # dt = -dln(1+z) / H
        xe, Tg = history.at(z)
        x2, hm, h2p, it, res = _step((x2, hm, h2p), dt, float(background.n_H(z)), xe, Tg,
                                     background.T_cmb * (1 + z), variant, cmb_photo, full)
        sweeps, worst = max(sweeps, it), max(worst, res)
        record(i, xe)
    out["z"] = zs
    if np.max(np.abs(out["hydrogen"] - 1.0)) > 1e-12:
        raise AssertionError("hydrogen nuclei not conserved")
    if worst > RESIDUAL_TOL:
        raise RuntimeError(f"a step's residual {worst:.2e} is over {RESIDUAL_TOL}")
    out["meta"] = {"background": asdict(background), "variant": variant, "cmb_photo": cmb_photo,
                   "full": full, "z_start": z_start, "z_end": z_end, "steps": steps,
                   "x_h2_start": float(x_h2_start), "max_sweeps": sweeps, "max_residual": worst,
                   "history_z": (float(history.z[0]), float(history.z[-1])),
                   "history_bound": history.background is not None,
                   "history_source": history.source, "history_sha256": history.table_sha256(),
                   "network": NETWORK, "rates_sha256": rates_fingerprint(), "converged": None}
    return out


NETWORK = "Galli & Palla 1998 Table 1, hydrogen minimal model with H6 and H11"


def rates_fingerprint():
    """A hash of every rate at fixed temperatures: evidence made with other rates is refused."""
    import hashlib
    T = np.array([30.0, 100.0, 300.0, 550.0, 1000.0, 3000.0, 9000.0, 20000.0])
    vals = [k3(T), k4(T), k5(T), k6(T), k7(T), k8(T), k9(T, "LTE"), k9(T, "v0"),
            np.full_like(T, K10), k11(T), k15(T)]
    return hashlib.sha256(np.ascontiguousarray(np.stack(vals), "<f8").tobytes()).hexdigest()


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
            cur["meta"]["converged"] = {"steps": steps, "rtol": rtol, "change": change,
                                        "check_z": list(check_z)}
            return cur, steps, change
        prev = cur
    raise RuntimeError(f"no convergence to {rtol} in {steps} steps")


def x_h2_at(result, z):
    zz = result["z"]
    if not (zz[-1] * (1 - 1e-9) <= z <= zz[0] * (1 + 1e-9)):
        raise ValueError(f"z = {z} is outside the result's {zz[-1]} to {zz[0]}")
    q = np.log1p(zz)[::-1]
    return float(np.exp(np.interp(math.log1p(z), q, np.log(np.maximum(result["x_h2"], 1e-300))[::-1])))


def _same_background(meta_bg, cosmology):
    want = asdict(Background.from_paper(**cosmology))
    return all(isinstance(meta_bg.get(k), (int, float))
               and abs(meta_bg[k] - want[k]) <= 1e-9 * max(1.0, abs(want[k]))
               for k in ("H0", "ombh2", "omch2", "T_cmb", "X"))


CAMB_SOURCE = "CAMB 2.0.5, default recombination"
REQUIRED_CHECK_Z = (200.0, 150.0, 100.0, 30.0)
CONVERGENCE_RTOL = 1e-3


def _converged_ok(c):
    """A convergence record as `converged` writes it: the tolerance at most 1e-3, the last
    change under it, and every required check redshift among the checkpoints."""
    return (isinstance(c, dict) and isinstance(c.get("rtol"), (int, float))
            and c["rtol"] <= CONVERGENCE_RTOL and isinstance(c.get("change"), (int, float))
            and 0 <= c["change"] < c["rtol"]
            and set(REQUIRED_CHECK_Z) <= set(float(z) for z in c.get("check_z", ())))


START_TOP, START_LATE, START_Z, START_STEPS = 1500.0, 1200.0, 200.0, 4000


def _start_ok(s, sha):
    """The frozen start check on this very table: runs that actually started at z = 1500 and
    z = 1200, compared at z = 200, the LTE network with the CMB rates, a finite nonnegative
    relative difference within 0.1% (Dots ebd2125 fifth review, item 2)."""
    if not (isinstance(s, dict) and s.get("history_sha256") == sha):
        return False
    eff, rel = s.get("effective_starts"), s.get("rel")
    return (s.get("z_eval") == START_Z and isinstance(eff, (list, tuple)) and len(eff) == 2
            and abs(eff[0] - START_TOP) <= 1e-9 * START_TOP
            and abs(eff[1] - START_LATE) <= 1e-9 * START_LATE
            and s.get("config") == {"variant": "LTE", "cmb_photo": True, "full": False,
                                    "steps": START_STEPS, "network": NETWORK}
            and isinstance(rel, (int, float)) and math.isfinite(rel) and 0 <= rel <= CONVERGENCE_RTOL)


def _accepts(target, ev):
    """Acceptance from the recorded abundances against the current targets (never a flag)."""
    t = TARGETS[target]
    z10, z200 = ev.get("x_h2_z10"), ev.get("x_h2_z200")
    if not isinstance(z10, (int, float)) or not math.isfinite(z10):
        return False
    if abs(z10 / t["x_h2_z10"] - 1) > TARGET_RTOL:
        return False
    if target == "galli_palla_2013":
        from experiments.stg04_3d.inputs import x_h2_source
        src = x_h2_source.record()
        return isinstance(z200, (int, float)) and src["x_h2_low"] <= z200 <= src["x_h2_high"]
    return True


def validate(result, target, start=None):
    """A converged run at a source paper's own cosmology against its published values. The run
    must be the LTE variant with the CMB photo-rates, converged at every required checkpoint,
    on a CAMB table made by `camb_history` for that cosmology and composition, covering z = 200
    to 10 from a start above both, with this module's network and rates, and `start` must be a
    passing `start_check` on that same table. Galli & Palla 2013: x_H2(z = 10) within 10% of
    6.3e-7 and x_H2(z = 200) inside the figure reading's range (inputs/x_h2_source.py). Coppola
    et al. 2011 refuses until its cosmology is transcribed from the paper. The record carries
    the evidence, the abundances included, that `release` judges again."""
    t = TARGETS[target]
    if t["cosmology"] is None:
        raise ValueError(f"{target}: its cosmology is to be read from the paper first")
    m = result.get("meta")
    if m is None:
        raise ValueError("the result has no record of what it was run for")
    problems = []
    if m["variant"] != "LTE" or not m["cmb_photo"]:
        problems.append(f"variant {m['variant']}, photo-rates {m['cmb_photo']}: validation is "
                        "for the LTE rate with the CMB photo-rates")
    if not _same_background(m["background"], t["cosmology"]):
        problems.append(f"background {m['background']} is not {target}'s cosmology")
    if not m.get("history_bound") or m.get("history_source") != CAMB_SOURCE:
        problems.append("the history is not a CAMB table bound to this cosmology")
    if not _converged_ok(m.get("converged")):
        problems.append("the run is not converged at every required checkpoint")
    if not _start_ok(start, m.get("history_sha256")):
        problems.append("no passing start check (two distinct starts) on this table")
    if not (m["z_start"] > 200.0 and m["z_end"] <= 10.0 * (1 + 1e-9)):
        problems.append(f"covers z = {m['z_start']} to {m['z_end']}, not above 200 down to 10")
    ev = {k: m.get(k) for k in ("background", "variant", "cmb_photo", "z_start", "z_end",
                                "history_bound", "history_source", "history_sha256", "network",
                                "rates_sha256", "converged")}
    ev["start_check"] = start
    out = {"target": target, "problems": problems, "evidence": ev}
    if not problems:
        ev["x_h2_z10"] = x_h2_at(result, 10.0)
        ev["x_h2_z200"] = x_h2_at(result, 200.0)
        out.update(x_h2_z10=ev["x_h2_z10"], expected=t["x_h2_z10"],
                   rel=ev["x_h2_z10"] / t["x_h2_z10"] - 1)
        if target == "galli_palla_2013":
            from experiments.stg04_3d.inputs import x_h2_source
            src = x_h2_source.record()
            out.update(x_h2_z200=ev["x_h2_z200"], z200_range=(src["x_h2_low"], src["x_h2_high"]))
    out["verdict"] = bool(not problems and _accepts(target, ev))
    return out


def _evidence_ok(v, tables):
    """A validation record judged again from its evidence: configured target, the CAMB table
    on record for it (`tables`), converged, a start check on that table, this network and
    these rates, and the recorded abundances against the current targets."""
    t = TARGETS.get(v.get("target"))
    ev = v.get("evidence")
    if t is None or t["cosmology"] is None or not isinstance(ev, dict) or v.get("problems"):
        return False
    sha = ev.get("history_sha256")
    zs, ze = ev.get("z_start"), ev.get("z_end")
    covered = (isinstance(zs, (int, float)) and isinstance(ze, (int, float))
               and zs > 200.0 and ze <= 10.0 * (1 + 1e-9))
    return (covered and ev.get("variant") == "LTE" and ev.get("cmb_photo") is True
            and ev.get("history_bound") is True and ev.get("history_source") == CAMB_SOURCE
            and bool(sha) and sha == (tables or {}).get(v["target"])
            and _converged_ok(ev.get("converged")) and _start_ok(ev.get("start_check"), sha)
            and ev.get("network") == NETWORK and ev.get("rates_sha256") == rates_fingerprint()
            and _same_background(ev.get("background") or {}, t["cosmology"])
            and _accepts(v["target"], ev))


def release(validations, tables=None):
    """True only when every target is configured and its validation record, judged again from
    its evidence against the CAMB table on record for it (`tables`: target -> table SHA-256,
    from the approved CAMB runs), passes. Flags in the record are not trusted."""
    if any(t["cosmology"] is None for t in TARGETS.values()):
        return False
    got = {}
    for v in validations or ():
        if v.get("target") in TARGETS:
            got[v["target"]] = got.get(v["target"], True) and _evidence_ok(v, tables)
    return set(got) == set(TARGETS) and all(got.values())


def start_check(history, background):
    """The frozen start comparison: from z = 1500 and from z = 1200, x_H2 at z = 200 must agree
    to 0.1%. It records the starts each run actually began at, the evaluation redshift and the
    configuration, so `_start_ok` can tell it from any other comparison. A table that does not
    reach z = 1500 is refused. To be run on each paper's table and on the plan's table."""
    rec = {"history_sha256": history.table_sha256(), "z_eval": START_Z,
           "config": {"variant": "LTE", "cmb_photo": True, "full": False, "steps": START_STEPS,
                      "network": NETWORK}}
    if float(history.z[0]) < START_TOP * (1 - 1e-9):
        return dict(rec, ok=False, rel=None, effective_starts=None,
                    why=f"the table starts at z = {float(history.z[0])}, below {START_TOP}")
    a = integrate(history, background, z_start=START_TOP, steps=START_STEPS)
    b = integrate(history, background, z_start=START_LATE, steps=START_STEPS)
    rel = abs(x_h2_at(a, START_Z) / x_h2_at(b, START_Z) - 1)
    return dict(rec, effective_starts=(float(a["z"][0]), float(b["z"][0])), rel=rel,
                ok=bool(math.isfinite(rel) and rel <= CONVERGENCE_RTOL))


def recompute(history_for, background=Background(), validations=None, tables=None):
    """Step 5: x_H2 at z = 200 for the plan's cosmology with the LTE rate, and with the v = 0 rate
    as a sensitivity comparison (not a bound), each converged. `history_for(background)` supplies
    the recombination history (camb_history on yixin). Exploratory unless `validations` holds
    both targets' passing results."""
    h = history_for(background)
    lte, n_lte, c_lte = converged(h, background, variant="LTE")
    v0, n_v0, c_v0 = converged(h, background, variant="v0")
    start = start_check(h, background)
    ok = (release(validations, tables) and _start_ok(start, h.table_sha256())
          and h.background is not None and h.source == CAMB_SOURCE)
    return {"x_h2_z200": x_h2_at(lte, 200.0), "x_h2_z200_v0": x_h2_at(v0, 200.0),
            "steps": {"LTE": n_lte, "v0": n_v0}, "last_change": {"LTE": c_lte, "v0": c_v0},
            "unit": "n_H2 / n_H",
            "status": "validated" if ok else "exploratory: not a value for --x-h2",
            "validations": list(validations or ()), "start_check": start,
            "history_source": h.source, "history_sha256": h.table_sha256(),
            "network": NETWORK, "rates_sha256": rates_fingerprint()}
