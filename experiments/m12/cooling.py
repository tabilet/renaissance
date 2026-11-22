"""Reduced trace-chemistry molecular cooling control in cgs.

Density and shock deposition are imposed. Outputs describe a parcel, not
gravitational binding, fragmentation, or a protostellar trajectory.
"""
from dataclasses import asdict, dataclass
from math import exp, isfinite, log, log10, sqrt

import numpy as np
from scipy.constants import c, m_e, m_p, parsec, physical_constants, sigma
from scipy.integrate import solve_ivp

from experiments.m02.onezone import CV_H, KB, MYR, h2_power_per_molecule

TMIN, TMAX = 10., 4000.
NMAX = 1e4
HE_H = .083
PC_CM = parsec * 100
A_RAD_CGS = 4*sigma/c*10
M_E_G = 1000*m_e
C_CMS = 100*c
SIGMA_T_CM2 = 1e4*physical_constants["Thomson cross section"][0]
M_H2_G = 2000*m_p
TCMB0 = 2.7255
SHIELD_NMAX = 1e20

REFERENCES = {
    "attachment_detachment_neutralization_and_H2_low_density": "https://arxiv.org/html/astro-ph/9803315",
    "case_B_and_H2_LTE": "https://academic.oup.com/mnras/article/453/3/2901/1079636",
    "WG11_shielding": "https://arxiv.org/html/1106.3523#S3.SS1",
    "HD_low_density_and_radiation_caveat": "https://arxiv.org/html/astro-ph/0503682#S3",
    "HD_ionized_history_caveat": "https://arxiv.org/abs/0803.1768",
}


@dataclass(frozen=True)
class Config:
    ramp_myr: float = 2.
    hold_myr: float = 6.
    n_start_cm3: float = 3.
    n_end_cm3: float = 300.
    T_initial_K: float = 300.
    xe_initial: float = 2e-4
    xH2_initial: float = 2e-6
    z: float = 20.
    k_LW_thin_s: float = 0.
    k_Hminus_detach_s: float = 0.
    shield_length_pc: float = 0.
    shock_delta_T_K: float = 0.
    shock_at_myr: float | None = None
    cooling: bool = True
    cmb: bool = True
    mutual_neutralization: bool = True
    rtol: float = 2e-8
    samples_per_segment: int = 200


def _check(config):
    c = config
    if not all(isfinite(x) for x in (
        c.ramp_myr, c.hold_myr, c.n_start_cm3, c.n_end_cm3, c.T_initial_K,
        c.xe_initial, c.xH2_initial, c.z, c.k_LW_thin_s, c.k_Hminus_detach_s,
        c.shield_length_pc, c.shock_delta_T_K, c.rtol,
    )):
        raise ValueError("all model parameters must be finite")
    if not (c.ramp_myr > 0 and c.hold_myr >= 0 and 0 < c.n_start_cm3 <= c.n_end_cm3 <= NMAX
            and TMIN < c.T_initial_K < TMAX and 0 <= c.xe_initial <= .02
            and 0 <= c.xH2_initial <= .02 and 3 <= c.z <= 100 and 0 < c.rtol < .01
            and c.samples_per_segment >= 4 and c.k_LW_thin_s >= 0
            and c.k_Hminus_detach_s >= 0 and c.shield_length_pc >= 0
            and c.shock_delta_T_K >= 0):
        raise ValueError("outside tested trace-neutral-gas parameter domain")
    if c.k_LW_thin_s and c.xH2_initial*c.n_start_cm3*c.shield_length_pc*PC_CM >= SHIELD_NMAX:
        raise ValueError("initial LW shielding column outside adopted fit")
    if c.shock_delta_T_K and not (c.shock_at_myr is not None and
                                 0 <= c.shock_at_myr <= c.ramp_myr+c.hold_myr):
        raise ValueError("shock heating requires a time in the integration interval")


def reaction_coefficients(T):
    """Rate coefficients in cm³/s; GP98 H3, H5, H7; Hui–Gnedin case B."""
    if not TMIN <= T <= 1e4:
        raise ValueError("temperature outside adopted rate evaluation range")
    attach = 1.4e-18*T**.928*exp(-T/16200)
    associate = 1.5e-9 if T <= 300 else 4.e-9*T**(-.17)
    neutralize = 5.7e-6*T**(-.5)+6.3e-8-9.2e-11*sqrt(T)+4.4e-13*T
    lam = 315614./T
    recombine = 2.753e-14*lam**1.5/(1+(lam/2.740)**.407)**2.242
    return dict(attach=attach, associate=associate, neutralize=neutralize, recombine=recombine)


def shielding(column, T, alpha=1.1):
    """WG11 Eq. 10 static-column shielding, normalized at zero column."""
    if not (0 <= column <= SHIELD_NMAX and TMIN <= T <= 5000):
        raise ValueError("outside adopted shielding range")
    x = column/5e14
    b5 = sqrt(2*KB*T/M_H2_G)/1e5
    root = sqrt(1+x)
    raw = .965/(1+x/b5)**alpha+.035/root*exp(-8.5e-4*root)
    return raw/(.965+.035*exp(-8.5e-4))


def hd_diagnostic(T, n_HI, xH2, Tcmb, *, prepared_ionized_history, hd_over_h2=10**(-2.4)):
    """Static low-density Lipovka et al. (2005) illustration, never used in ODE.

    Fixed illustrative fractionation ratio as in their Figure 3. No prediction
    of HD chemistry or CMB-suppressed HD line transfer. The H-collider
    low-density fit is shown only when CMB absorption is expected to be weak.
    """
    if not prepared_ionized_history:
        return {"applicable": False, "reason": "no_enhanced_ionization_preparation_given"}
    if not (100. <= T <= 200. and 1. <= n_HI <= 1000. and 0 < xH2 <= .02
            and 1e-3 <= hd_over_h2 <= 1e-2 and xH2*hd_over_h2 <= 2.5e-5):
        return {"applicable": False, "reason": "outside_declared_cool_low_density_or_D_budget_domain"}
    if not (0 < Tcmb <= .25*T):
        return {"applicable": False, "reason": "CMB_too_warm_for_optically_thin_weak_bath_limit"}
    x = log10(T)
    # Lipovka Eq. 7 low-density power per HD molecule at n_H=1 cm^-3;
    # low-density excitation scales linearly with H-collider abundance.
    P = 10**(-42.45906+x*(21.90083+x*(-10.1954+x*(2.19788-.17286*x))))*n_HI
    H2 = xH2*h2_power_per_molecule(T, n_HI)
    HD = xH2*hd_over_h2*P
    return dict(applicable=True, T_K=T, n_HI_cm3=n_HI, Tcmb_K=Tcmb, x_H2=xH2,
                assigned_HD_over_H2=hd_over_h2, H2_power_erg_s_per_H=H2,
                HD_power_erg_s_per_H=HD, HD_over_H2_power=HD/H2,
                H2_plus_HD_cooling_myr=CV_H*T/(H2+HD)/MYR,
                model="external fixed HD/H2 ratio; HD excluded from all evolved runs")


def state_rates(config, T, xe, xH2, nH, dlnn_per_myr):
    """Instantaneous rates at a given parcel state; thermal power per H nucleus."""
    c = config
    # Guard numerical trial stages, not reported histories. Terminal events
    # enforce the stricter adopted model/column domains on accepted output.
    T_rate = float(np.clip(T, TMIN, TMAX))
    xe_r, x2_r = max(0., xe), max(0., xH2)
    xhi = max(0., 1-xe_r-2*x2_r)
    coeff = reaction_coefficients(T_rate)
    raw_attach = coeff["attach"]*nH*xhi*xe_r
    ad = coeff["associate"]*nH*xhi
    mn = coeff["neutralize"]*nH*xe_r if c.mutual_neutralization else 0.
    sink = ad+mn+c.k_Hminus_detach_s
    ad_survival = ad/sink if sink else 0.
    n2_col = x2_r*nH*c.shield_length_pc*PC_CM
    fsh = shielding(min(n2_col, SHIELD_NMAX), T_rate) if c.k_LW_thin_s and n2_col else 1.
    dxe = -coeff["recombine"]*nH*xe_r**2-(raw_attach*mn/sink if sink else 0.)
    dx2 = raw_attach*ad_survival-c.k_LW_thin_s*fsh*x2_r
    compress = CV_H*(2/3)*T*dlnn_per_myr/MYR
    Tcmb = TCMB0*(1+c.z)
    h2_loss = 0.
    if c.cooling:
        baseline = h2_power_per_molecule(T_rate, nH*xhi)
        back = h2_power_per_molecule(Tcmb, nH*xhi) if c.cmb else 0.
        h2_loss = x2_r*(baseline-back)
    compton = 0.
    if c.cooling and c.cmb:
        rate = 8*SIGMA_T_CM2*A_RAD_CGS*Tcmb**4/(3*M_E_G*C_CMS)
        rate *= xe_r/(1+HE_H+xe_r)
        compton = CV_H*rate*(T-Tcmb)  # positive = loss
    return dict(dx_e_per_s=dxe, dx_H2_per_s=dx2, Hminus_to_H2_fraction=ad_survival,
                Hminus_lifetime_myr=1/(sink*MYR) if sink else None, H2_column_cm2=n2_col,
                LW_shield_factor=fsh, H2_formation_per_s=raw_attach*ad_survival,
                H2_photodestruction_per_s=c.k_LW_thin_s*fsh*x2_r,
                compress_erg_s_per_H=compress, H2_net_erg_s_per_H=h2_loss,
                Compton_net_erg_s_per_H=compton)


def _cold_margin(T, xH2, nH):
    return min((500.-T)/500., (xH2-1e-4)/1e-4, (nH-100.)/100.)


def evolve(config=Config()):
    """Return sampled history, exact-jump ledger and first continuous proxy crossing."""
    _check(config)
    c = config
    q = log(c.n_end_cm3/c.n_start_cm3)/c.ramp_myr
    end = c.ramp_myr+c.hold_myr
    shock_t = c.shock_at_myr if c.shock_delta_T_K else None
    points = sorted(set([0., c.ramp_myr, end] + ([shock_t] if shock_t is not None else [])))
    # Integrated thermal energies use K-equivalent bookkeeping for scale; we
    # convert to erg/H only for reporting and keep signed radiation exchange.
    state = np.array([c.T_initial_K, c.xe_initial, c.xH2_initial, 0., 0., 0.])
    history = []
    first = None
    shock_ledger = 0.
    reason = None
    cool_before = None

    def n_at(t):
        return c.n_end_cm3 if t >= c.ramp_myr else c.n_start_cm3*exp(q*t)

    def measure(t, y, compress_rate, phase):
        rate = state_rates(c, *y[:3], n_at(t), compress_rate)
        net = rate["H2_net_erg_s_per_H"]+rate["Compton_net_erg_s_per_H"]
        row = dict(t_myr=float(t), n_H_cm3=n_at(t), T_K=float(y[0]), x_e=float(y[1]),
                   x_H2=float(y[2]), phase=phase,
                   pdv_work_erg_per_H=float(CV_H*y[3]), shock_erg_per_H=shock_ledger,
                   H2_exchange_erg_per_H=float(CV_H*y[4]),
                   Compton_exchange_erg_per_H=float(CV_H*y[5]),
                   radiated_erg_per_H=float(CV_H*(y[4]+y[5])),
                   instantaneous_radiative_cooling_myr=CV_H*y[0]/(MYR*net) if net > 0 else None,
                   thermal_exchange_minus_work_erg_s_per_H=net-rate["compress_erg_s_per_H"],
                   cold_molecular=_cold_margin(y[0], y[2], n_at(t)) >= -1e-12,
                   **rate)
        history.append(row)

    for i, left in enumerate(points):
        compress_rate = q if left < c.ramp_myr else 0.
        if shock_t == left:
            if not history:
                measure(left, state, compress_rate, "pre_shock")
            else:
                history[-1]["phase"] = "pre_shock"
            if state[0]+c.shock_delta_T_K >= TMAX:
                reason = "imposed_shock_exceeds_temperature_domain"
                break
            state[0] += c.shock_delta_T_K
            shock_ledger += CV_H*c.shock_delta_T_K
            measure(left, state, compress_rate, "post_shock")
        elif i == 0:
            measure(left, state, compress_rate, "ramp")
        if first is None and _cold_margin(state[0], state[2], n_at(left)) >= -1e-12:
            first = left
        if i+1 == len(points):
            break
        right = points[i+1]

        def rhs(t, y):
            p = state_rates(c, *y[:3], n_at(t), compress_rate)
            cp = p["compress_erg_s_per_H"]*MYR/CV_H
            h2 = p["H2_net_erg_s_per_H"]*MYR/CV_H
            cmp = p["Compton_net_erg_s_per_H"]*MYR/CV_H
            return np.array([cp-h2-cmp, p["dx_e_per_s"]*MYR, p["dx_H2_per_s"]*MYR, cp, h2, cmp])

        def cold(t, y):
            return _cold_margin(y[0], y[2], n_at(t))

        def bounds(t, y):
            return min(y[0]-TMIN, TMAX-y[0], (.02-y[2])*1e4,
                       1-y[2]*n_at(t)*c.shield_length_pc*PC_CM/SHIELD_NMAX
                       if c.k_LW_thin_s and c.shield_length_pc else 1.)
        cold.direction = 1
        bounds.direction = -1
        bounds.terminal = True
        ans = solve_ivp(rhs, (left, right), state, method="Radau",
                        atol=np.array([1e-8,1e-13,1e-13,1e-8,1e-8,1e-8])*(c.rtol/2e-8),
                        rtol=c.rtol, max_step=.1, dense_output=True, events=(cold, bounds))
        if not ans.success:
            raise RuntimeError(ans.message)
        if len(ans.t_events[0]) and first is None:
            first = float(ans.t_events[0][0])
        t_last = float(ans.t[-1])
        for t in np.linspace(left, t_last, c.samples_per_segment+1)[1:]:
            measure(t, ans.sol(t), compress_rate, "ramp" if left < c.ramp_myr else "hold")
        state = ans.y[:, -1].copy()
        if len(ans.t_events[1]):
            reason = "trace_chemical_or_thermal_or_shield_column_domain_reached"
            break
        if right == c.ramp_myr:
            cool_before = dict(T_K=float(state[0]), x_e=float(state[1]), x_H2=float(state[2]))

    last = history[-1]
    U = CV_H*(last["T_K"]-c.T_initial_K)
    max_terms = max(abs(U), abs(last["pdv_work_erg_per_H"]), abs(shock_ledger),
                    abs(last["radiated_erg_per_H"]), 1e-60)
    residual = (U-last["pdv_work_erg_per_H"]-shock_ledger+last["radiated_erg_per_H"])/max_terms
    if min(min(p["x_e"],p["x_H2"]) for p in history) < -2e-11:
        raise ValueError("solver produced negative trace abundance")
    return dict(config=asdict(c), history=history, summary=dict(
        valid=reason is None, status="completed" if reason is None else "model_domain_exit",
        reason=reason, cold_cross_myr=first, T_K=last["T_K"], x_H2=last["x_H2"],
        hottest_K=max(p["T_K"] for p in history),
        max_LW_column_cm2=max(p["H2_column_cm2"] for p in history) if c.k_LW_thin_s else None,
        max_Hminus_lifetime_myr=max((p["Hminus_lifetime_myr"] or 0.) for p in history),
        x_e=last["x_e"], n_H_cm3=last["n_H_cm3"], elapsed_myr=last["t_myr"],
        Tcmb_K=TCMB0*(1+c.z), at_ramp_end=cool_before,
        cold_molecular=last["cold_molecular"], thermal_change_erg_per_H=U,
        pdv_work_erg_per_H=last["pdv_work_erg_per_H"], shock_erg_per_H=shock_ledger,
        radiated_erg_per_H=last["radiated_erg_per_H"],
        H2_exchange_erg_per_H=last["H2_exchange_erg_per_H"],
        Compton_exchange_erg_per_H=last["Compton_exchange_erg_per_H"],
        energy_relative_residual=abs(residual)))
