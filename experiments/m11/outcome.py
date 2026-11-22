"""Independent later endpoint for a prescribed M11 parcel benchmark.

M02 one-zone chemistry and imposed proper density provide late thermal
measurements. Sphere energetics use separately prescribed mass, dispersion
and retention. None depend on the early predictor scores.
"""
from dataclasses import dataclass
from functools import lru_cache
from math import isfinite, pi, sqrt

from scipy.constants import G, m_p, parsec
from experiments.m02.onezone import CV_H, MYR, integrate

MSUN = 1.98847e30
HE_TO_H = .083
ASSESS_MYR = (3.5, 6.)
FIELDS = ("mass_msun", "radius_pc", "sigma_kms", "n_H_cm3", "T_K", "x_H2")


@dataclass(frozen=True)
class OutcomeConfig:
    min_n_H_cm3: float = 100.
    max_T_K: float = 500.
    min_x_H2: float = 1e-4
    max_binding_ratio: float = 1.
    min_retained_fraction: float = .5
    min_separation_ff: float = .25


@lru_cache(maxsize=256)
def _thermal(ramp_myr, hold_myr, cooling, steps):
    return integrate(ramp_myr, cooling, steps, hold_myr=hold_myr)


def radius_from_mass(mass_msun, n_H_cm3):
    """Proper uniform-sphere radius from H-nucleus number density."""
    rho = n_H_cm3 * 1e6 * (1+4*HE_TO_H)*m_p
    return (3*mass_msun*MSUN/(4*pi*rho))**(1/3)/parsec


def parcel(*, ramp_myr=2., hold_myr=6., mass_msun=5500., late_sigma_kms=.2,
           retained_fraction=.85, cooling=True, available=True, resolved=True,
           identity_known=True, steps=1000):
    """Construct fixed late observations for one prescribed lineage.

    At ramp end the gas enters the M02 n_H=300 plateau until hold_myr elapses.
    After release no condensation is present in this fixture. Retained
    fraction is imposed traced mass overlap; the second mass has no added gas.
    """
    if not all(isfinite(x) for x in (ramp_myr, hold_myr, mass_msun, late_sigma_kms, retained_fraction)):
        raise ValueError("nonfinite parcel clock or state")
    if not (0 < ramp_myr <= min(ASSESS_MYR) and hold_myr >= 0 and
            mass_msun > 0 and late_sigma_kms >= 0 and 0 <= retained_fraction <= 1):
        raise ValueError("inadmissible parcel parameter or observation before ramp end")
    snapshots = []
    for i, t in enumerate(ASSESS_MYR):
        row = dict(t_myr=t, observed=bool(available))
        if not available:
            snapshots.append(row)
            continue
        mass = mass_msun*(1. if i == 0 else retained_fraction)
        delay = t-ramp_myr
        row["present"] = bool(delay <= hold_myr and mass > 0)
        if row["present"]:
            state = _thermal(ramp_myr, delay, bool(cooling), steps)
            row.update(resolved=bool(resolved), mass_msun=mass,
                       radius_pc=radius_from_mass(mass, state["n_H_cm3"]),
                       sigma_kms=late_sigma_kms,
                       **{k: state[k] for k in (
                           "T_K", "x_H2", "n_H_cm3", "x_e", "H2_cooling_time_Myr",
                           "energy_relative_residual", "pdv_work_erg_per_H",
                           "radiated_erg_per_H", "proxy_first_cross_Myr")})
        snapshots.append(row)
    return dict(snapshots=snapshots,
                retained_overlap_fraction=retained_fraction if identity_known else None,
                history_known=bool(available),
                fixture=dict(ramp_myr=ramp_myr, hold_myr=hold_myr,
                             assumptions="prescribed density + COM-frame dispersion; late uniform sphere",
                             cooling=bool(cooling)))


def energies(mass_msun, radius_pc, T_K, sigma_kms):
    """K with isotropic 1-D COM-frame sigma; U and gas-only W in joules."""
    m = mass_msun*MSUN
    r = radius_pc*parsec
    K = 1.5*m*(1e3*sigma_kms)**2
    U = CV_H*1e-7*T_K*m/((1+4*HE_TO_H)*m_p)  # M02 erg per H nucleus -> J
    W = -3*G*m*m/(5*r)
    return dict(K_J=K, U_J=U, W_gas_J=W, gas_binding_ratio=(K+U)/abs(W))


def evaluate(history, config=OutcomeConfig()):
    """Evaluate only measured later snapshots and identified mass overlap."""
    if not history.get("history_known") or len(history["snapshots"]) != len(ASSESS_MYR):
        return dict(status="indeterminate", reason="missing_time_coverage", snapshots=[])
    if [s.get("t_myr") for s in history["snapshots"]] != list(ASSESS_MYR):
        raise ValueError("all arms must use the fixed later observation times")
    measurements = []
    unknown, failures = [], []
    for s in history["snapshots"]:
        key = str(s["t_myr"])
        row = dict(s)
        if not s.get("observed") or "present" not in s:
            unknown.append("missing_panel_t"+key)
        elif not s["present"]:
            failures.append("no_late_condensation_t"+key)
        elif not s.get("resolved"):
            unknown.append("unresolved_t"+key)
        elif any(k not in s or not isfinite(s[k]) for k in FIELDS):
            unknown.append("missing_state_t"+key)
        else:
            m, r, sig, density, T, h2 = (s[k] for k in FIELDS)
            if min(m, r, density, T) <= 0 or sig < 0 or not 0 <= h2 <= .5:
                raise ValueError("invalid late physical state")
            row.update(energies(m, r, T, sig))
            rho = density*1e6*(1+4*HE_TO_H)*m_p
            row["t_ff_myr"] = sqrt(3*pi/(32*G*rho))/MYR
            row["cold_molecular"] = (T <= config.max_T_K and density >= config.min_n_H_cm3 and h2 >= config.min_x_H2)
            row["gas_self_bound"] = row["gas_binding_ratio"] < config.max_binding_ratio
            if not row["cold_molecular"]:
                failures.append("thermal_or_chemical_cut_t"+key)
            if not row["gas_self_bound"]:
                failures.append("energy_cut_t"+key)
        measurements.append(row)
    retained = history.get("retained_overlap_fraction")
    if not unknown and not failures:
        dt = measurements[1]["t_myr"]-measurements[0]["t_myr"]
        if dt < config.min_separation_ff*max(s["t_ff_myr"] for s in measurements):
            unknown.append("insufficient_time_separation")
        if retained is None:
            unknown.append("missing_material_identity")
        elif not isfinite(retained) or not 0 <= retained <= 1:
            raise ValueError("invalid tracked overlap fraction")
        elif retained < config.min_retained_fraction:
            failures.append("retention_cut")
    status = "indeterminate" if unknown else ("no_core" if failures else "qualified_core")
    return dict(status=status, reason=";".join(unknown or failures) or "all_late_cuts",
                snapshots=measurements, retained_overlap_fraction=retained)
