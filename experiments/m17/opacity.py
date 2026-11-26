"""Planck and Rosseland mean opacities of primordial gas from analytic fits.

Terms (plan.json physics.opacity) and their sources, as checked in row 2:

- H- bound-free and free-free: John (1988), A&A 193, 189, Eqs. 3-6 and
  Tables 2, 3a, 3b, checked against the full text on 2026-11-26 (scan
  supplied by Peter). Eq. 6 reproduces John's Table 1 to 1% where free-free
  dominates (lambda >= 1.8 micron); where bound-free dominates, Table 1 is a
  uniform factor 10 above Eqs. 3-4. Eqs. 3-4 are used: they agree with the
  free-free shares stated in John's text and with the Saha constant
  (0.750 = (1/4)(h^2/2 pi m_e k)^1.5 / k).
- H bound-free (levels 1..8) and free-free: hydrogenic Kramers cross-
  sections with Gaunt factors 1, constants computed from CODATA values.
- H2 collision-induced absorption: gray, Planck mean from the thin CIE
  emissivity of Ripamonti & Abel (2004, MNRAS 348, 1019, Eq. 36 with
  A = 0.054, alpha = 4) by Kirchhoff's law; valid 400-7000 K (their H2-H2
  data range) and checked by them to n ~ 1e19 cm^-3.
- Rayleigh scattering by atomic H: Lee & Kim (2004, MNRAS 347, 802;
  astro-ph/0402023) Eq. 14 with Table 1 c_0..c_9, used for omega/omega_l
  <= 0.6 and held at its 0.6 value up to the Lyman limit.
- Thomson scattering by free electrons.

Not included: Rayleigh scattering by H2. Dalgarno & Williams (1962) could
not be retrieved (same ADS failure), so the term is left out under the
plan's citation rule and the omission is reported.
"""
import numpy as np
from scipy.constants import c as C_SI, e as E_SI, epsilon_0, h, k, m_e, physical_constants, sigma

from experiments.m17 import eos

JOHN1988_CHECKED_AGAINST_FULL_TEXT = True

KB = k*1e7
HP = h*1e7
C = C_SI*100
SIGMA_SB = sigma*1e3
SIGMA_T = physical_constants["Thomson cross section"][0]*1e4
M_E = m_e*1e3
E_ESU = E_SI*C_SI*10                       # statcoulomb
CHI_H = eos.CHI_H
NU_LYMAN = CHI_H/HP

# Kramers hydrogenic cross-sections, Gaunt factor 1 (Rybicki & Lightman Eqs. 5.18, 10.56).
KRAMERS_BF = 64*np.pi**4*M_E*E_ESU**10/(3*np.sqrt(3)*C*HP**6)                       # sigma_n = K / (n^5 nu^3)
KRAMERS_FF = 4*E_ESU**6/(3*M_E*HP*C)*np.sqrt(2*np.pi/(3*KB*M_E))                 # alpha = K T^-1/2 n_e n_p nu^-3 (1-e^-x)
H_LEVELS = 8

# John (1988) H- fits (lambda in micron).
HM_LAMBDA0 = 1.6419
HM_BF_LAMBDA_MIN = .125
HM_BF_C = (152.519, 49.534, -118.858, 92.536, -34.194, 4.982)
HM_FF_LONG = np.array([  # n = 2..6 rows of A..F, lambda >= 0.3645
    [2483.346, 285.827, -2054.291, 2827.776, -1341.537, 208.952],
    [-3449.889, -1158.382, 8746.523, -11485.632, 5303.609, -812.939],
    [2200.040, 2427.719, -13651.105, 16755.524, -7510.494, 1132.738],
    [-696.271, -1841.400, 8624.970, -10051.530, 4400.067, -655.020],
    [88.283, 444.517, -1863.864, 2095.288, -901.788, 132.985]])
HM_FF_SHORT = np.array([  # n = 1..4 rows of A..F, 0.1823 < lambda < 0.3645
    [518.1021, -734.8666, 1021.1775, -479.0721, 93.1373, -6.4285],
    [473.2636, 1443.4137, -1977.3395, 922.3575, -178.9275, 12.3600],
    [-482.2089, -737.1616, 1096.8827, -521.1341, 101.7963, -7.0571],
    [115.5291, 169.6374, -245.6490, 114.2430, -21.9972, 1.5097]])
HM_FF_LAMBDA_SPLIT = .3645
HM_FF_LAMBDA_MIN = .1823
HM_FF_T_RANGE = (1400., 10080.)

# Ripamonti & Abel (2004) CIE fit.
CIE_A = .054
CIE_T_RANGE = (400., 7000.)

# Lee & Kim (2004) Table 1, c_p.
LK_C = (1.26537, 3.73766, 8.8127, 19.1515, 39.919, 81.1018, 161.896, 319.001, 622.229, 1203.82)
LK_MAX_RATIO = .6

TERMS = ("hm_bf", "hm_ff", "h_bf", "h_ff", "cia", "rayleigh_h", "thomson")
SCATTERING = ("rayleigh_h", "thomson")


def hm_bf_cross_section(lam_um):
    """John (1988) Eqs. 4-5, Table 2: sigma in cm^2 per H- ion; zero outside 0.125-1.6419 micron."""
    lam = np.asarray(lam_um, dtype=float)
    out = np.zeros_like(lam)
    ok = (lam <= HM_LAMBDA0) & (lam >= HM_BF_LAMBDA_MIN)
    u = 1/lam[ok]-1/HM_LAMBDA0
    f = sum(cn*u**(i/2) for i, cn in enumerate(HM_BF_C))
    out[ok] = 1e-18*lam[ok]**3*u**1.5*f
    return out


def hm_ff_coefficient(lam_um, T):
    """John (1988) Eq. 6: k_ff in cm^4 dyn^-1 per H atom per unit electron pressure.

    John (1988) fits Bell & Berrington (1987) and does not say whether Eq. 6
    includes stimulated emission; it is used as given. Zero below 0.1823 micron.
    """
    lam = np.asarray(lam_um, dtype=float)
    theta = 5040./T
    out = np.zeros_like(lam)
    for table, first_n, mask in ((HM_FF_LONG, 2, lam >= HM_FF_LAMBDA_SPLIT),
                                 (HM_FF_SHORT, 1, (lam > HM_FF_LAMBDA_MIN) & (lam < HM_FF_LAMBDA_SPLIT))):
        l = lam[mask]
        powers = np.stack([l**2, np.ones_like(l), 1/l, l**-2, l**-3, l**-4])
        for i, row in enumerate(table):
            n = first_n+i
            out[mask] += 1e-29*theta**((n+1)/2)*(row@powers)
    return out


def rayleigh_h_cross_section(nu):
    """Lee & Kim (2004) Eq. 14 for omega/omega_l <= 0.6, held constant to the Lyman limit."""
    r = np.minimum(np.asarray(nu, dtype=float)/NU_LYMAN, LK_MAX_RATIO)
    series = sum(cp*r**(2*p) for p, cp in enumerate(LK_C))
    out = SIGMA_T*r**4*series
    return np.where(np.asarray(nu) < NU_LYMAN, out, 0.)


def h_bf_cross_section(nu, level):
    nu = np.asarray(nu, dtype=float)
    return np.where(nu >= NU_LYMAN/level**2, KRAMERS_BF/(level**5*nu**3), 0.)


def cia_planck_per_gram(rho, x2):
    """kappa_P of H2 CIA (cm^2/g) = Lambda_CIE / (4 sigma T^4), Lambda = A X rho f_H2 T^4."""
    return CIE_A*eos.H_MASS_FRACTION*rho*(2*x2)/(4*SIGMA_SB)


def species_densities(n_H, c):
    xa, x2, xp, xm, xe = eos._normalize(c)
    return dict(a=xa*n_H, h2=x2*n_H, p=xp*n_H, m=xm*n_H, e=xe*n_H)


def edges(T):
    """Photon energies x = h nu / kT where a term changes discontinuously."""
    nus = [C/(HM_LAMBDA0*1e-4), C/(HM_BF_LAMBDA_MIN*1e-4), C/(HM_FF_LAMBDA_SPLIT*1e-4),
           C/(HM_FF_LAMBDA_MIN*1e-4), LK_MAX_RATIO*NU_LYMAN]
    nus += [NU_LYMAN/n**2 for n in range(1, H_LEVELS+1)]
    return np.array(nus)*HP/(KB*T)


def frequency_grid(T, n=1200, x_lo=1e-3, x_hi=60.):
    base = np.geomspace(x_lo, x_hi, n)
    e = edges(T)
    e = e[(e > x_lo) & (e < x_hi)]
    side = np.concatenate([e*(1-1e-9), e*(1+1e-9)])
    return np.unique(np.concatenate([base, side]))


def monochromatic(nu, n_H, T, c, *, terms=TERMS):
    """Absorption and scattering coefficients (cm^-1) per term on a frequency grid."""
    d = species_densities(n_H, c)
    x = HP*nu/(KB*T)
    stim = -np.expm1(-x)
    lam_um = C/nu*1e4
    out = {}
    if "hm_bf" in terms:
        out["hm_bf"] = d["m"]*hm_bf_cross_section(lam_um)*stim
    if "hm_ff" in terms:
        out["hm_ff"] = hm_ff_coefficient(lam_um, T)*d["a"]*d["e"]*KB*T
    if "h_bf" in terms:
        levels = sum(lvl**2*np.exp(-CHI_H*(1-1/lvl**2)/(KB*T))*h_bf_cross_section(nu, lvl)
                     for lvl in range(1, H_LEVELS+1))
        out["h_bf"] = d["a"]*levels*stim
    if "h_ff" in terms:
        out["h_ff"] = KRAMERS_FF*T**-.5*d["e"]*d["p"]*nu**-3*stim
    if "cia" in terms:
        rho = eos.rho_of(n_H)
        out["cia"] = np.full_like(nu, cia_planck_per_gram(rho, eos._normalize(c)[1])*rho)
    if "rayleigh_h" in terms:
        out["rayleigh_h"] = d["a"]*rayleigh_h_cross_section(nu)
    if "thomson" in terms:
        out["thomson"] = np.full_like(nu, d["e"]*SIGMA_T)
    return out


def _trapz(y, x):
    return float(np.sum(.5*(y[1:]+y[:-1])*np.diff(x)))


def means(n_H, T, c, *, cia_rosseland_scale=1., terms=TERMS, grid=None):
    """Planck and Rosseland means (cm^2/g) with per-term diagnostics.

    Planck: true absorption only. Rosseland: absorption plus scattering, with
    the gray CIA term scaled by cia_rosseland_scale (plan's bracket).
    Shares are each term's fraction of the Planck numerator and of the
    Rosseland 1/kappa-weighted sum (term_share_R = <alpha_term / alpha_tot>_R).
    """
    xg = frequency_grid(T) if grid is None else grid
    nu = xg*KB*T/HP
    mono = monochromatic(nu, n_H, T, c, terms=terms)
    rho = eos.rho_of(n_H)
    planck_w = xg**3/np.expm1(xg)
    ross_w = xg**4*np.exp(-xg)/np.expm1(-xg)**2
    absorb = sum((v for kk, v in mono.items() if kk not in SCATTERING), np.zeros_like(nu))
    total = absorb+sum((v*(cia_rosseland_scale-1) if kk == "cia" else 0. for kk, v in mono.items()), np.zeros_like(nu))
    total = total+sum((v for kk, v in mono.items() if kk in SCATTERING), np.zeros_like(nu))
    pn = _trapz(planck_w, xg)
    rn = _trapz(ross_w, xg)
    kappa_P = _trapz(absorb*planck_w, xg)/pn/rho
    with np.errstate(divide="ignore"):
        inv = np.where(total > 0, 1/total, np.inf)
    rint = _trapz(inv*ross_w, xg)/rn
    kappa_R = (1/rint)/rho if np.isfinite(rint) else 0.
    share_P, share_R = {}, {}
    for kk, v in mono.items():
        share_P[kk] = _trapz(v*planck_w, xg)/pn/rho/kappa_P if kk not in SCATTERING and kappa_P > 0 else 0.
        vr = v*cia_rosseland_scale if kk == "cia" else v
        with np.errstate(invalid="ignore", divide="ignore"):
            frac = np.where(total > 0, vr/total, 0.)
        share_R[kk] = _trapz(frac*inv*ross_w, xg)/rn/rint if np.isfinite(rint) and rint > 0 else 0.
    return dict(kappa_P=kappa_P, kappa_R=kappa_R, share_P=share_P, share_R=share_R,
                out_of_range=out_of_range(T))


def out_of_range(T):
    """Terms whose stated validity range excludes T (plan.json physics.opacity.validity)."""
    bad = []
    if not HM_FF_T_RANGE[0] <= T <= HM_FF_T_RANGE[1]:
        bad.append("hm_ff")
    if not CIE_T_RANGE[0] <= T <= CIE_T_RANGE[1]:
        bad.append("cia")
    if T > eos.T_HE_IONIZATION_LIMIT:
        bad.append("helium_ionization")
    return bad


def model_limited(result, optical_depth, *, share_limit=.01, depth_limit=.01):
    """Flag rule used by the collapse code (README): an out-of-range term carrying
    at least 1% of either mean in a shell whose Planck optical depth to the edge
    is at least 0.01, or any shell hotter than the helium limit."""
    if "helium_ionization" in result["out_of_range"]:
        return True
    if optical_depth < depth_limit:
        return False
    return any(max(result["share_P"].get(t, 0.), result["share_R"].get(t, 0.)) >= share_limit
               for t in result["out_of_range"])
