"""M20 acting recheck (recheck-plan.json treatment): H- free-free above its fit's range, scaled.

At or below 10,080 K (the top of John 1988's range, M17 opacity.HM_FF_T_RANGE) the term is
M19's. Above it the term is s times M19's continued fit, s a run constant: 1 is M19's central
value and 0 and 10 are the plan's imposed bounds. Every other term is M19's.

At s = 1 each function here returns M19's own function's result, so the s = 1 model is M19's
bit for bit. M17 and M19 code is imported, never edited.
"""
import numpy as np

from experiments.m17 import eos as e17, opacity as op, vec as v17
from experiments.m19 import eos, opacity as o

T_FIT_MAX = op.HM_FF_T_RANGE[1]
CENTRAL = 1.
BOUNDS = (0., 10.)


def hm_ff_factor(T, scale):
    """1 at or below 10,080 K, the run's scale above it."""
    return np.where(np.asarray(T, dtype=float) > T_FIT_MAX, float(scale), 1.)


def planck_mean(n, T, c, xm=None, *, scale=CENTRAL):
    """M19's Planck mean with the H- free-free share above 10,080 K multiplied by scale.
    M17's table row 1 is that term per n(H) n_e; M19's mean holds it once."""
    base = o.planck_mean(n, T, c, xm=xm)
    if scale == CENTRAL:
        return base
    x = np.log(np.clip(T, 10., 1e6))
    p1 = np.exp(np.interp(x, v17._PLANCK_LNT, v17._PLANCK_TABLE[1]))
    rho = n*e17.MASS_PER_H
    return base+(hm_ff_factor(T, scale)-1)*c["xa"]*c["xe"]*n*n*p1/rho


def _rosseland_column(T, logn, cia_scale, scale):
    """M19's opacity._rosseland_column with the H- free-free term times hm_ff_factor(T, scale)."""
    from experiments.m19 import vec
    n = 10**logn
    c, _ = vec.composition(n, np.full_like(n, T))
    xg = o.frequency_grid(T)
    nu = xg*o.KB*T/o.HP
    w = xg**4*np.exp(-xg)/np.expm1(-xg)**2
    norm = op._trapz(w, xg)
    stim = -np.expm1(-xg)
    lam = o.C/nu*1e4
    col = {k: c[k][:, None]*n[:, None] for k in ("xa", "xe", "xm", "xp", "y1", "y2")}
    na, ne, nm, npr, n1, n2 = (col[k] for k in ("xa", "xe", "xm", "xp", "y1", "y2"))
    n0 = eos.HE_PER_H*n[:, None]-n1-n2
    rho = n*eos.MASS_PER_H
    f = float(hm_ff_factor(T, scale))
    total = (nm*op.hm_bf_cross_section(lam)*stim+f*op.hm_ff_coefficient(lam, T)*na*ne*o.KB*T
             +na*o.h_bf_levels(nu, T)*stim+op.KRAMERS_FF*T**-.5*ne*(npr+n1+4*n2)*nu**-3*stim
             +cia_scale*(op.cia_planck_per_gram(rho, c["x2"])*rho)[:, None]
             +na*op.rayleigh_h_cross_section(nu)+ne*op.SIGMA_T
             +n1*o.he2_bf_levels(nu, T)*stim+n0*o.he1_bf_cross_section(nu)*stim)
    g = w/total
    inv = np.sum(.5*(g[:, 1:]+g[:, :-1])*np.diff(xg), axis=1)/norm
    return np.log(1/inv/rho)


_ROSS_CACHE = {}


def rosseland_table(cia_scale=1., scale=CENTRAL):
    key = (cia_scale, scale)
    if key not in _ROSS_CACHE:
        _ROSS_CACHE[key] = np.array([_rosseland_column(T, o._ROSS_LOGN, cia_scale, scale)
                                     for T in 10**o._ROSS_LOGT]).T
    return _ROSS_CACHE[key]


def rosseland_mean(n, T, cia_scale=1., *, scale=CENTRAL):
    """M19's Rosseland mean, from a table with the scaled H- free-free term (M19's interpolation)."""
    if scale == CENTRAL:
        return o.rosseland_mean(n, T, cia_scale)
    tab = rosseland_table(cia_scale, scale)
    ln = np.clip(np.log10(n), o._ROSS_LOGN[0], o._ROSS_LOGN[-1])
    lt = np.clip(np.log10(T), o._ROSS_LOGT[0], o._ROSS_LOGT[-1])
    fi = (ln-o._ROSS_LOGN[0])/(o._ROSS_LOGN[1]-o._ROSS_LOGN[0])
    fj = (lt-o._ROSS_LOGT[0])/(o._ROSS_LOGT[1]-o._ROSS_LOGT[0])
    i = np.minimum(fi.astype(int), len(o._ROSS_LOGN)-2)
    j = np.minimum(fj.astype(int), len(o._ROSS_LOGT)-2)
    a, b = fi-i, fj-j
    v = ((1-a)*(1-b)*tab[i, j]+a*(1-b)*tab[i+1, j]+(1-a)*b*tab[i, j+1]+a*b*tab[i+1, j+1])
    return np.exp(v)


def means(n_H, T, c, *, cia_rosseland_scale=1., scale=CENTRAL, grid=None):
    """M19's means() and per-term shares with the H- free-free term scaled above 10,080 K."""
    if scale == CENTRAL:
        return o.means(n_H, T, c, cia_rosseland_scale=cia_rosseland_scale, grid=grid)
    xg = o.frequency_grid(T) if grid is None else grid
    nu = xg*o.KB*T/o.HP
    mono = o.monochromatic(nu, n_H, T, c)
    mono["hm_ff"] = mono["hm_ff"]*float(hm_ff_factor(T, scale))
    rho = eos.rho_of(n_H)
    planck_w = xg**3/np.expm1(xg)
    ross_w = xg**4*np.exp(-xg)/np.expm1(-xg)**2
    absorb = sum((v for kk, v in mono.items() if kk not in o.SCATTERING), np.zeros_like(nu))
    total = absorb+sum((v*(cia_rosseland_scale-1) if kk == "cia" else 0. for kk, v in mono.items()),
                       np.zeros_like(nu))
    total = total+sum((v for kk, v in mono.items() if kk in o.SCATTERING), np.zeros_like(nu))
    pn = op._trapz(planck_w, xg)
    rn = op._trapz(ross_w, xg)
    kappa_P = op._trapz(absorb*planck_w, xg)/pn/rho
    with np.errstate(divide="ignore"):
        inv = np.where(total > 0, 1/total, np.inf)
    rint = op._trapz(inv*ross_w, xg)/rn
    kappa_R = (1/rint)/rho if np.isfinite(rint) else 0.
    share_P, share_R = {}, {}
    for kk, v in mono.items():
        share_P[kk] = op._trapz(v*planck_w, xg)/pn/rho/kappa_P if kk not in o.SCATTERING and kappa_P > 0 else 0.
        vr = v*cia_rosseland_scale if kk == "cia" else v
        with np.errstate(invalid="ignore", divide="ignore"):
            frac = np.where(total > 0, vr/total, 0.)
        share_R[kk] = op._trapz(frac*inv*ross_w, xg)/rn/rint if np.isfinite(rint) and rint > 0 else 0.
    return dict(kappa_P=kappa_P, kappa_R=kappa_R, share_P=share_P, share_R=share_R,
                out_of_range=o.out_of_range(T))


def counted_out_of_range(T, rule):
    """Terms rule (d) counts at T: M19's list, or under the M20 rule (applied only if the
    recheck's sensitivity passes) the same list without H- free-free above 10,080 K."""
    bad = o.out_of_range(T)
    if rule == "m19":
        return bad
    if rule == "m20":
        return [t for t in bad if not (t == "hm_ff" and T > T_FIT_MAX)]
    raise ValueError(rule)
