"""Local ideal-sheet and infinite isothermal cylinder controls, not core labels."""
import json
from math import ceil, floor, isfinite, log, pi, sqrt

import numpy as np

G = 4.30091727003628e-3  # pc (km/s)^2 / Msun
KMS_PC_TO_MYR_INV = 1.022712165045695
REFERENCES = {
    "sheet_rotation": "https://doi.org/10.1093/mnras/130.2.97",
    "sheet_thickness": "https://doi.org/10.1088/0004-637X/761/2/131",
    "cylinder_equilibrium": "https://articles.adsabs.harvard.edu/pdf/1964ApJ...140.1056O",
    "cylinder_linear_modes": "https://doi.org/10.1143/PTP.77.635",
    "cylinder_fragmentation_scope": "https://articles.adsabs.harvard.edu/pdf/1992ApJ...388..392I",
}


def _check(positive, nonnegative=()):
    if (not all(isfinite(v) and v>0 for v in positive) or
        not all(isfinite(v) and v>=0 for v in nonnegative)):
        raise ValueError("nonfinite or out-of-range stability input")


def clock(growth_myr_inv, residence_myr, seed_fraction):
    """Ideal exponential linear-growth extrapolation to fractional amplitude 1."""
    _check((seed_fraction,), (growth_myr_inv, residence_myr))
    if not seed_fraction < 1:
        raise ValueError("seed_fraction must be less than 1")
    need = -log(seed_fraction)
    have = growth_myr_inv * residence_myr
    return {"required_e_folds":need, "e_folds_available":have,
            "growth_time_myr": 1/growth_myr_inv if growth_myr_inv else None,
            "linear_extrapolation_to_unit_myr": need/growth_myr_inv if growth_myr_inv else None,
            "clock_status":("sufficient_in_ideal_clock" if have>=need else
                            "insufficient_in_ideal_clock" if growth_myr_inv else "no_growing_mode")}


def sheet_omega2(k_pc_inv, sigma_msun_pc2, sound_kms, *, scale_height_pc=0.,
                 kappa_myr_inv=0.):
    """Axisymmetric local dispersion (Myr^-2); k is angular physical k.

    Optional F(kH) averages the Fourier Poisson kernel exp(-k|z-z'|)
    over source and receiver profiles both fixed as exp(-|z|/H)/(2H).
    This is a prescribed vertical reduction, not a stratified eigenmode solve.
    """
    _check((sigma_msun_pc2,sound_kms), (scale_height_pc,kappa_myr_inv))
    k = abs(np.asarray(k_pc_inv,dtype=float))
    if not np.all(np.isfinite(k)):
        raise ValueError("nonfinite wavenumber")
    x = scale_height_pc*k
    reduction = (2+x)/(2*(1+x)**2)
    return kappa_myr_inv**2 + KMS_PC_TO_MYR_INV**2 * (
        (sound_kms*k)**2 - 2*pi*G*sigma_msun_pc2*k*reduction)


def sheet_modes(sigma_msun_pc2, sound_kms, length_pc, min_wavelength_pc, *,
                scale_height_pc=0., kappa_myr_inv=0., residence_myr=0.,
                seed_fraction=.1):
    """Finite allowed periodic modes along a declared in-plane direction."""
    _check((length_pc,min_wavelength_pc))
    nmax = floor(length_pc/min_wavelength_pc)
    if nmax>100000:
        raise ValueError("fixture mode count safety cap exceeded")
    modes = np.arange(1,nmax+1)
    wave = length_pc/modes
    omega_squared = sheet_omega2(2*pi/wave,sigma_msun_pc2,sound_kms,
        scale_height_pc=scale_height_pc,kappa_myr_inv=kappa_myr_inv)
    significant = omega_squared < -32*np.finfo(float).eps*np.max(abs(omega_squared),initial=0.)
    pick = int(np.argmin(omega_squared)) if np.any(significant) else None
    growth = sqrt(-omega_squared[pick]) if pick is not None else 0.
    return {
        "modes_sampled":int(nmax), "growing_periodic_modes":int(significant.sum()),
        "fastest_mode_n":int(modes[pick]) if pick is not None else None,
        "fastest_wavelength_pc":float(wave[pick]) if pick is not None else None,
        "fastest_growth_myr_inv":growth,
        "sheet_model":"local axisymmetric thin sheet" if scale_height_pc==0 else
                      "local axisymmetric frozen double-exponential thickness kernel",
        **clock(growth,residence_myr,seed_fraction),
    }


def ostriker_rho(r_pc, central_rho_msun_pc3, sound_kms):
    """Untruncated nonmagnetic isothermal equilibrium profile."""
    _check((central_rho_msun_pc3,sound_kms))
    h = sound_kms/sqrt(4*pi*G*central_rho_msun_pc3)
    r = np.asarray(r_pc)
    return central_rho_msun_pc3/(1+r**2/(8*h**2))**2


def cylinder_reference(line_mass_msun_pc, central_rho_msun_pc3, sound_kms,
                       length_pc, min_wavelength_pc, *, residence_myr=0.,
                       seed_fraction=.1):
    """Compare transverse equilibrium and axial feasibility/bounds separately.

    Infinite Ostriker model has a fixed line mass. Its axial eigenvalue peak is
    a literature estimate. Checking periodic wavelengths on a finite segment
    does not solve end effects or evaluate a finite-length growth rate.
    """
    _check((line_mass_msun_pc,central_rho_msun_pc3,sound_kms,length_pc,min_wavelength_pc))
    crit = 2*sound_kms**2/G
    ratio = line_mass_msun_pc/crit
    h = sound_kms/sqrt(4*pi*G*central_rho_msun_pc3)
    growth_est = .339*sqrt(4*pi*G*central_rho_msun_pc3)*KMS_PC_TO_MYR_INV
    # Infinite model: Nagasawa peak. Inutsuka–Miyama Fig. 9 independently
    # shows peak kH≈.8 and neutral kH≈1.6, with their H=√8 h.
    peak = 2*pi*h/.284
    long_wave = 2*pi*h/.56
    at_equilibrium = abs(ratio-1.)<1e-6
    count = floor(length_pc/min_wavelength_pc)
    # Require λ_n > λ_min, not ≥; neutral eigenmode is not growing.
    possible = min(count,max(0,ceil(length_pc/long_wave)-1)) if at_equilibrium else None
    bound_clock = clock(growth_est,residence_myr,seed_fraction)
    if not at_equilibrium:
        reason = "axial_reference_not_applicable_to_non_equilibrium_line_mass"
    elif not possible:
        reason = "no_resolved_growing_periodic_wavelength_in_infinite_model"
    elif bound_clock["e_folds_available"]<bound_clock["required_e_folds"]:
        reason = "too_short_even_at_infinite_model_peak"
    else:
        reason = "not_ruled_out_by_ideal_peak_bound"
    return {
        "line_mass_critical_msun_pc":crit, "line_mass_over_critical":ratio,
        "transverse_status":("untruncated_equilibrium_line_mass" if at_equilibrium else
            "above_isothermal_thermal_support_limit" if ratio>1 else "below_limit_needs_boundary_model"),
        "scale_height_pc":h,
        "infinite_model_min_growing_wavelength_pc_approx":long_wave,
        "infinite_model_peak_wavelength_pc_approx":peak,
        "infinite_model_peak_growth_myr_inv_approx":growth_est,
        "growing_periodic_wavelengths_approx":possible,
        "fastest_growth_myr_inv":None, "fastest_wavelength_pc":None,
        "e_folds_available":None,
        "upper_bound_e_folds_at_infinite_peak":bound_clock["e_folds_available"] if possible else None,
        "clock_status":reason, "required_e_folds":bound_clock["required_e_folds"],
    }


def build_report():
    common = dict(sigma_msun_pc2=100.,sound_kms=2.,length_pc=80.,
                  min_wavelength_pc=.5,residence_myr=5.)
    cylinder = dict(central_rho_msun_pc3=10.,sound_kms=2.,length_pc=100.,
                    min_wavelength_pc=.5,residence_myr=5.)
    crit = 2*cylinder["sound_kms"]**2/G
    return {"scope":"linear local static controls; no late outcome label, counts, or actual axial solver",
            "references":REFERENCES,
            "sheet_inputs_proper_units":common,
            "cylinder_inputs_proper_units":cylinder,
            "sheet":{
                "thin":sheet_modes(**common),
                "too_short":sheet_modes(**(common|{"length_pc":8.})),
                "scale_height_2pc":sheet_modes(**common,scale_height_pc=2.),
                "kappa_0p75":sheet_modes(**common,kappa_myr_inv=.75),
            },
            "cylinder":{
                "critical":cylinder_reference(crit,**cylinder),
                "critical_short":cylinder_reference(crit,**(cylinder|{"length_pc":20.})),
                "critical_short_residence":cylinder_reference(crit,**(cylinder|{"residence_myr":1.})),
                "critical_long_residence":cylinder_reference(crit,**(cylinder|{"residence_myr":12.})),
                "subcritical":cylinder_reference(.8*crit,**cylinder),
                "supercritical":cylinder_reference(1.2*crit,**cylinder),
            }}


if __name__=="__main__":
    print(json.dumps(build_report(),indent=2,sort_keys=True))
