"""Planck and Rosseland means with helium (plan.json physics.opacity_additions).

M17's terms (experiments/m17/opacity.py, imported unchanged) plus:

- He II bound-free: hydrogenic Kramers cross-sections for Z = 2, levels
  1..8 populated as M17 populates H (Rybicki & Lightman Eq. 10.56 scaled by
  Z^4, Gaunt factor 1);
- He free-free on He+ (Z = 1) and He++ (Z^2 = 4), Kramers form as M17's H
  free-free;
- He I bound-free (plan amendment 2): ground-state photoionization from the
  analytic fit of Verner, Ferland, Korista & Yakovlev 1996, ApJ 465, 487,
  Eq. 1 with the He I row of Table 1, a fit to the Samson et al. 1994
  measurements, applied from M19's threshold chi_1 = 24.587389 eV. It is a
  cited term within its range; above the fit's E_max = 50 keV it counts as
  out of range, which the means here never reach (T <= 1e6 K).

M17's monochromatic() reads the electron density as x_p - x_m, which omits
helium's electrons, and M17's means() calls it, so this module writes its own
monochromatic() and means(): the same M17 cross-section functions and the same
quadrature, with the stored electron abundance and the helium terms. M17's
helium flag (T > 2e4 K) is not used: helium ionization is modelled here.
"""
import numpy as np

from experiments.m17 import eos as e17, opacity as op
from experiments.m19 import eos

KB = op.KB
HP = op.HP
C = op.C
NU_LYMAN = op.NU_LYMAN
H_LEVELS = op.H_LEVELS
HE_LEVELS = 8
NU_HE1 = eos.CHI_HE1/HP
EV = 1.602176634e-12
# Verner et al. 1996 Table 1, He I (Z = 2, N = 2): E_0 (eV), sigma_0 (Mb), y_a, P, y_w, y_0, y_1, E_max (eV).
VERNER_HE1 = dict(E0=13.61, sigma0=949.2, ya=1.469, P=3.188, yw=2.039, y0=.4434, y1=2.136, Emax=5.0e4)
NU_HE1_MAX = VERNER_HE1["Emax"]*EV/HP

TERMS = op.TERMS+("he2_bf", "he_ff", "he1_bf")
SCATTERING = op.SCATTERING


def he2_bf_cross_section(nu, level):
    """Kramers sigma_n for Z = 2: K Z^4 / (n^5 nu^3) above Z^2 nu_L / n^2."""
    nu = np.asarray(nu, dtype=float)
    return np.where(nu >= 4*NU_LYMAN/level**2, 16*op.KRAMERS_BF/(level**5*nu**3), 0.)


def he2_bf_levels(nu, T):
    """Sum over He+ levels of g_n / g_1 exp(-chi_2 (1 - 1/n^2) / kT) sigma_n, per He+ ion."""
    return sum(lvl**2*np.exp(-eos.CHI_HE2*(1-1/lvl**2)/(KB*T))*he2_bf_cross_section(nu, lvl)
               for lvl in range(1, HE_LEVELS+1))


def he1_bf_cross_section(nu):
    """Verner et al. 1996 Eq. 1: sigma = sigma_0 F(y) Mb, x = E / E_0 - y_0, y = sqrt(x^2 + y_1^2),
    F = [(x - 1)^2 + y_w^2] y^(P/2 - 5.5) (1 + sqrt(y / y_a))^-P, in cm^2, zero below chi_1 / h."""
    nu = np.asarray(nu, dtype=float)
    v = VERNER_HE1
    x = nu*HP/EV/v["E0"]-v["y0"]
    y = np.sqrt(x*x+v["y1"]**2)
    F = ((x-1)**2+v["yw"]**2)*y**(.5*v["P"]-5.5)*(1+np.sqrt(y/v["ya"]))**-v["P"]
    return np.where(nu >= NU_HE1, v["sigma0"]*1e-18*F, 0.)


def h_bf_levels(nu, T):
    return sum(lvl**2*np.exp(-op.CHI_H*(1-1/lvl**2)/(KB*T))*op.h_bf_cross_section(nu, lvl)
               for lvl in range(1, H_LEVELS+1))


def edges(T):
    nus = list(op.edges(T)*KB*T/HP)
    nus += [NU_HE1]+[4*NU_LYMAN/n**2 for n in range(1, HE_LEVELS+1)]
    return np.unique(np.array(nus))*HP/(KB*T)


def frequency_grid(T, n=1200, x_lo=1e-3, x_hi=60.):
    """M17's grid with helium's edges added on both sides."""
    base = np.geomspace(x_lo, x_hi, n)
    e = edges(T)
    e = e[(e > x_lo) & (e < x_hi)]
    side = np.concatenate([e*(1-1e-9), e*(1+1e-9)])
    return np.unique(np.concatenate([base, side]))


def species_densities(n_H, c):
    xa, x2, xp, xm, xe, y1, y2 = eos._get(c)
    return dict(a=xa*n_H, h2=x2*n_H, p=xp*n_H, m=xm*n_H, e=xe*n_H,
                he0=c.get("y0", eos.HE_PER_H-y1-y2)*n_H, he1=y1*n_H, he2=y2*n_H)


def monochromatic(nu, n_H, T, c, *, terms=TERMS):
    """Absorption and scattering coefficients (cm^-1) per term, all free electrons counted."""
    d = species_densities(n_H, c)
    x = HP*nu/(KB*T)
    stim = -np.expm1(-x)
    lam_um = C/nu*1e4
    out = {}
    if "hm_bf" in terms:
        out["hm_bf"] = d["m"]*op.hm_bf_cross_section(lam_um)*stim
    if "hm_ff" in terms:
        out["hm_ff"] = op.hm_ff_coefficient(lam_um, T)*d["a"]*d["e"]*KB*T
    if "h_bf" in terms:
        out["h_bf"] = d["a"]*h_bf_levels(nu, T)*stim
    if "h_ff" in terms:
        out["h_ff"] = op.KRAMERS_FF*T**-.5*d["e"]*d["p"]*nu**-3*stim
    if "cia" in terms:
        rho = eos.rho_of(n_H)
        out["cia"] = np.full_like(nu, op.cia_planck_per_gram(rho, c["x2"])*rho)
    if "rayleigh_h" in terms:
        out["rayleigh_h"] = d["a"]*op.rayleigh_h_cross_section(nu)
    if "thomson" in terms:
        out["thomson"] = np.full_like(nu, d["e"]*op.SIGMA_T)
    if "he2_bf" in terms:
        out["he2_bf"] = d["he1"]*he2_bf_levels(nu, T)*stim
    if "he_ff" in terms:
        out["he_ff"] = op.KRAMERS_FF*T**-.5*d["e"]*(d["he1"]+4*d["he2"])*nu**-3*stim
    if "he1_bf" in terms:
        out["he1_bf"] = d["he0"]*he1_bf_cross_section(nu)*stim
    return out


def means(n_H, T, c, *, cia_rosseland_scale=1., terms=TERMS, grid=None):
    """Planck and Rosseland means (cm^2/g) with per-term shares: M17's means() on this module's terms."""
    xg = frequency_grid(T) if grid is None else grid
    nu = xg*KB*T/HP
    mono = monochromatic(nu, n_H, T, c, terms=terms)
    rho = eos.rho_of(n_H)
    planck_w = xg**3/np.expm1(xg)
    ross_w = xg**4*np.exp(-xg)/np.expm1(-xg)**2
    absorb = sum((v for kk, v in mono.items() if kk not in SCATTERING), np.zeros_like(nu))
    total = absorb+sum((v*(cia_rosseland_scale-1) if kk == "cia" else 0. for kk, v in mono.items()), np.zeros_like(nu))
    total = total+sum((v for kk, v in mono.items() if kk in SCATTERING), np.zeros_like(nu))
    pn = op._trapz(planck_w, xg)
    rn = op._trapz(ross_w, xg)
    kappa_P = op._trapz(absorb*planck_w, xg)/pn/rho
    with np.errstate(divide="ignore"):
        inv = np.where(total > 0, 1/total, np.inf)
    rint = op._trapz(inv*ross_w, xg)/rn
    kappa_R = (1/rint)/rho if np.isfinite(rint) else 0.
    share_P, share_R = {}, {}
    for kk, v in mono.items():
        share_P[kk] = op._trapz(v*planck_w, xg)/pn/rho/kappa_P if kk not in SCATTERING and kappa_P > 0 else 0.
        vr = v*cia_rosseland_scale if kk == "cia" else v
        with np.errstate(invalid="ignore", divide="ignore"):
            frac = np.where(total > 0, vr/total, 0.)
        share_R[kk] = op._trapz(frac*inv*ross_w, xg)/rn/rint if np.isfinite(rint) and rint > 0 else 0.
    return dict(kappa_P=kappa_P, kappa_R=kappa_R, share_P=share_P, share_R=share_R,
                out_of_range=out_of_range(T))


def out_of_range(T):
    """M17's validity ranges (H- free-free, CIA); no helium flag. The He I fit holds to 50 keV,
    above any frequency these means weight at T <= 1e6 K (plan amendment 2), so it is not listed."""
    return [t for t in op.out_of_range(T) if t != "helium_ionization"]


def model_limited(result, optical_depth, *, share_limit=.01, depth_limit=.01):
    """Plan model_limited (d), as amended: an out-of-range term carrying at least
    1% of either mean in a shell whose Planck optical depth to the edge is at least 0.01."""
    if optical_depth < depth_limit:
        return False
    return any(max(result["share_P"].get(t, 0.), result["share_R"].get(t, 0.)) >= share_limit
               for t in result["out_of_range"])


# --- tabulated means for the collapse code -----------------------------------
_PLANCK_LNT = np.linspace(np.log(10.), np.log(1e6), 2001)


def _planck_he_terms(T):
    """Planck numerators per unit species product: he2_bf per n(He+), he1_bf per n(He),
    he_ff per n_e (n(He+) + 4 n(He++))."""
    xg = frequency_grid(T)
    nu = xg*KB*T/HP
    w = xg**3/np.expm1(xg)
    norm = op._trapz(w, xg)
    stim = -np.expm1(-xg)
    terms = (he2_bf_levels(nu, T)*stim, he1_bf_cross_section(nu)*stim, op.KRAMERS_FF*T**-.5*nu**-3*stim)
    return [op._trapz(t*w, xg)/norm for t in terms]


_PLANCK_HE = None


def _planck_table():
    global _PLANCK_HE
    if _PLANCK_HE is None:
        _PLANCK_HE = np.log(np.maximum(np.array([_planck_he_terms(t) for t in np.exp(_PLANCK_LNT)]).T, 1e-300))
    return _PLANCK_HE


def planck_mean(n, T, c, xm=None):
    """Planck mean (cm^2/g): M17's vec.planck_mean (which reads the stored xe) plus helium's terms."""
    from experiments.m17 import vec as v17
    base = v17.planck_mean(n, T, c, xm=xm)
    tab = _planck_table()
    x = np.log(np.clip(T, 10., 1e6))
    p = [np.exp(np.interp(x, _PLANCK_LNT, row)) for row in tab]
    y1 = c.get("y1")
    y2 = c.get("y2")
    if y1 is None:
        y1 = np.zeros_like(np.asarray(n, dtype=float))
        y2 = y1
    rho = n*e17.MASS_PER_H
    alpha = y1*n*p[0]+(eos.HE_PER_H-y1-y2)*n*p[1]+c["xe"]*(y1+4*y2)*n*n*p[2]
    return base+alpha/rho


_ROSS_LOGN = np.arange(0., 26.0001, .1)
_ROSS_LOGT = np.arange(1., 6.00001, .005)
_ROSS_CACHE = {}


def _rosseland_column(T, logn, scale):
    """ln kappa_R at LTE composition with helium (vec.composition) on one temperature column."""
    from experiments.m19 import vec
    n = 10**logn
    c, _ = vec.composition(n, np.full_like(n, T))
    xg = frequency_grid(T)
    nu = xg*KB*T/HP
    w = xg**4*np.exp(-xg)/np.expm1(-xg)**2
    norm = op._trapz(w, xg)
    stim = -np.expm1(-xg)
    lam = C/nu*1e4
    col = {k: c[k][:, None]*n[:, None] for k in ("xa", "xe", "xm", "xp", "y1", "y2")}
    na, ne, nm, npr, n1, n2 = (col[k] for k in ("xa", "xe", "xm", "xp", "y1", "y2"))
    n0 = eos.HE_PER_H*n[:, None]-n1-n2
    rho = n*eos.MASS_PER_H
    total = (nm*op.hm_bf_cross_section(lam)*stim+op.hm_ff_coefficient(lam, T)*na*ne*KB*T
             +na*h_bf_levels(nu, T)*stim+op.KRAMERS_FF*T**-.5*ne*(npr+n1+4*n2)*nu**-3*stim
             +scale*(op.cia_planck_per_gram(rho, c["x2"])*rho)[:, None]
             +na*op.rayleigh_h_cross_section(nu)+ne*op.SIGMA_T
             +n1*he2_bf_levels(nu, T)*stim+n0*he1_bf_cross_section(nu)*stim)
    f = w/total
    inv = np.sum(.5*(f[:, 1:]+f[:, :-1])*np.diff(xg), axis=1)/norm
    return np.log(1/inv/rho)


def rosseland_table(scale=1.):
    if scale not in _ROSS_CACHE:
        _ROSS_CACHE[scale] = np.array([_rosseland_column(T, _ROSS_LOGN, scale) for T in 10**_ROSS_LOGT]).T
    return _ROSS_CACHE[scale]


def rosseland_mean(n, T, scale=1.):
    """Rosseland mean (cm^2/g) at LTE composition with helium, bilinear in (log n, log T) of ln kappa (M17's scheme)."""
    tab = rosseland_table(scale)
    ln = np.clip(np.log10(n), _ROSS_LOGN[0], _ROSS_LOGN[-1])
    lt = np.clip(np.log10(T), _ROSS_LOGT[0], _ROSS_LOGT[-1])
    fi = (ln-_ROSS_LOGN[0])/(_ROSS_LOGN[1]-_ROSS_LOGN[0])
    fj = (lt-_ROSS_LOGT[0])/(_ROSS_LOGT[1]-_ROSS_LOGT[0])
    i = np.minimum(fi.astype(int), len(_ROSS_LOGN)-2)
    j = np.minimum(fj.astype(int), len(_ROSS_LOGT)-2)
    a, b = fi-i, fj-j
    v = ((1-a)*(1-b)*tab[i, j]+a*(1-b)*tab[i+1, j]+(1-a)*b*tab[i, j+1]+a*b*tab[i+1, j+1])
    return np.exp(v)
