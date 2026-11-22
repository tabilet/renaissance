"""Declared M13 reduced-model controls, not an abundance sample.

Sheet and filament cases are boundary-fed spherical cores. Their labels
preserve provenance/feeding hypotheses, not measured fluxes or geometry.
"""
from dataclasses import dataclass
from math import pi, sqrt
from scipy.constants import G, k, m_p, parsec
from experiments.m12.cooling import HE_H, MYR

MSUN = 1.98847e30


@dataclass(frozen=True)
class Case:
    name: str
    reference: str | None
    purpose: str
    options: dict


def registry():
    cases = []

    def add(name, purpose, values=None, reference=None):
        old = next(c.options for c in cases if c.name == reference) if reference else {}
        cases.append(Case(name, reference, purpose, old | (values or {})))

    seed = dict(mass_msun=15000., radius_pc=9., T_initial_K=350.,
                radial_velocity_kms=-.12, duration_myr=8., z_start=25.)
    add("compact", "Isolated compact candidate: thermal and binding histories.", seed)
    add("compact_warm_start", "Initially warm and gas-energy positive; test whether radiative loss precedes sustained binding.",
        dict(T_initial_K=650., xH2_initial=3e-5, duration_myr=12.), "compact")
    add("compact_deadline", "Same start; early evaluation censors the persistence window.",
        dict(duration_myr=.12), "compact")
    add("compact_redshift_deadline", "End at a specified cosmological redshift rather than a fixed proper duration.",
        dict(z_floor=24.9), "compact")
    add("compact_earlier", "Same proper history clock length and inputs; vary only the CMB history by starting earlier.",
        dict(z_start=40.), "compact")
    add("compact_fixed_cmb", "Same start with the CMB temperature frozen at onset, as in M12.",
        dict(fixed_cmb=True), "compact")
    add("compact_rotation", "Isolate the angular momentum support sensitivity.",
        dict(rotation_edge_kms=4.), "compact")
    add("compact_turbulence", "Isolate adiabatic nonthermal support sensitivity.",
        dict(sigma_turb_kms=1.5), "compact")
    add("compact_residence", "The physical model is evaluated only while the patch is persistent.",
        dict(residence_myr=.12), "compact")
    add("compact_cold_expansion", "The cold molecular cut already passes; outward motion can carry gas away.",
        dict(T_initial_K=200., xH2_initial=2e-4, radial_velocity_kms=7.), "compact")

    mass, radius, temp = 2800., 6., 210.
    rho = mass*MSUN/((4*pi/3)*(radius*parsec)**3)
    n_h = rho/(m_p*(1+4*HE_H))/1e6
    gpot = G*mass*MSUN/(radius*parsec)
    p_ext = (1+HE_H)*n_h*temp - .2*rho*gpot/k/1e6
    omega = sqrt(5*k*1e6*p_ext/(rho*(radius*parsec)**2))*MYR
    atm = dict(mass_msun=mass, radius_pc=radius, T_initial_K=temp,
               xH2_initial=2.0e-4, xe_initial=0., radial_velocity_kms=0.,
               duration_myr=8., z_start=25.)
    add("pressure_kept", "Cold positive gas energy; balance initial virial force with surface pressure.",
        atm | dict(external_pressure_over_kB_K_cm3=p_ext))
    add("pressure_released", "Repeat the pressure fixture, releasing it at 2 proper Myr.",
        dict(release_myr=2.), "pressure_kept")
    add("host_kept", "Identical parcel with an imposed harmonic host instead of surface pressure.",
        atm | dict(host_omega_myr_inv=omega))
    add("host_released", "Repeat the host fixture, releasing it at 2 proper Myr.",
        dict(release_myr=2.), "host_kept")

    # Boundary accretion onto an already-defined compact control volume;
    # the two profiles have the same total scheduled mass, different rates.
    inlet = dict(mass_msun=7000., radius_pc=11., T_initial_K=290.,
                 radial_velocity_kms=-.25, duration_myr=12., z_start=25.,
                 incoming_T_K=160., incoming_xe=2e-4, incoming_xH2=1e-4,
                 incoming_radial_kms=-1.5)
    add("sheet_supply", "Broad supply proxy: 12,000 solar masses over 8 Myr, then release.",
        inlet | dict(accretion_msun_per_myr=1500., supply_stop_myr=8.))
    add("sheet_later_deadline", "Same feeding and release history; extend only the evaluation deadline.",
        dict(duration_myr=16.), "sheet_supply")
    add("sheet_adiabatic_control", "The same 16 Myr case with net radiative energy exchange disabled; chemistry still evolves.",
        dict(cooling=False), "sheet_later_deadline")
    add("sheet_low_seed_H2", "Use the M12 baseline initial H₂ fraction for the core; leave the incoming composition unchanged.",
        dict(xH2_initial=2e-6), "sheet_later_deadline")
    add("sheet_cut", "Identical broad supply up to 1 Myr, then remove it.",
        dict(supply_stop_myr=1.), "sheet_later_deadline")
    add("filament_supply", "Focused supply proxy: the same added mass over 4 Myr, then release.",
        dict(accretion_msun_per_myr=3000., supply_stop_myr=4.), "sheet_supply")
    add("filament_cut", "Identical focused supply up to 1 Myr, then remove it.",
        dict(supply_stop_myr=1.), "filament_supply")
    add("filament_warm_supply", "Same focused inlet mass/momentum, with warmer incoming gas.",
        dict(incoming_T_K=500.), "filament_supply")
    add("filament_larger_boundary", "Same nominal mass and input, 20% larger physical aperture; not a pure density or numerical-resolution test.",
        dict(radius_pc=1.2*inlet["radius_pc"]), "filament_supply")

    # M11 retained Jeans-missed input aperture, not its prescribed late states.
    add("m11_jeans_missed_aperture",
        "Re-use the 50,000 Msun, 60 proper pc, 300 K aperture from M11 as a single isolated sphere. No assumed mass funnel.",
        dict(mass_msun=50000., radius_pc=60., T_initial_K=300.,
             radial_velocity_kms=0., duration_myr=30., z_start=25.))
    return cases
