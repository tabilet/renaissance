"""Common synthetic M11 catalog for two early selectors and one late endpoint.

The nominal factorial crosses geometry, early aperture mass and three
independent late histories. Late histories are identical across geometry at
a given mass and late treatment; the design does not plant a correlation
between the geometric predictor and the independent endpoint.
"""
import argparse
from functools import lru_cache
from itertools import product
import json
from math import pi, sqrt
from pathlib import Path

import numpy as np
from scipy.constants import G, m_p, parsec

from experiments.m02.onezone import CV_H, MYR, h2_power_per_molecule
from experiments.m10.detect import detect
from experiments.m10.scenes import DEVELOPMENT_SEEDS, create_scene
from experiments.m11.outcome import HE_TO_H, MSUN, evaluate, parcel
from experiments.m11.stability import cylinder_reference, sheet_modes

GEOMETRIES = ("nested", "independent_knot", "sheet_only", "disconnected_tracks")
MASS_M_SUN = (50000., 100000., 200000.)
LATE_TREATMENTS = {
    "retained": dict(hold_myr=6., late_sigma_kms=.2, retained_fraction=.85),
    "short_hold": dict(hold_myr=2., late_sigma_kms=.2, retained_fraction=.85),
    "hot_or_supported": dict(hold_myr=6., late_sigma_kms=2.1, retained_fraction=.85),
}
EARLY_RADIUS_PC = 60.
EARLY_T_K = 300.
SEED_FRACTION = .25


def sound_kms(T_K):
    # Neutral H/He isothermal convention, identical in the spherical and
    # sheet comparators. Compression is not actually evolved isothermally.
    k_B = 1.380649e-23
    mu = (1+4*HE_TO_H)/(1+HE_TO_H)
    return sqrt(k_B*T_K/(mu*m_p))/1000


def sphere(mass_msun, radius_pc=EARLY_RADIUS_PC, T_K=EARLY_T_K):
    rho = mass_msun*MSUN/(4*pi*(radius_pc*parsec)**3/3)
    cs = sound_kms(T_K)*1000
    wavelength = 2*pi*cs/sqrt(4*pi*G*rho)
    M_J = (4*pi/3)*rho*(wavelength/2)**3 / MSUN
    return dict(aperture_mass_msun=mass_msun, aperture_radius_pc=radius_pc,
                mean_density_kg_m3=rho, mean_n_H_cm3=rho/(1e6*(1+4*HE_TO_H)*m_p),
                mean_T_K=T_K, lambda_J_proper_pc=wavelength/parsec,
                jeans_mass_msun=M_J, jeans_mass_ratio=mass_msun/M_J)


@lru_cache(maxsize=None)
def geometry_readout(geometry):
    # Measure ranks and links on disclosed, dimensionless M10 fixtures only.
    # Do not import holdout scenes, masks or outcomes into a predictor.
    kind = {"nested":"nested", "independent_knot":"knot",
            "sheet_only":"sheet_only", "disconnected_tracks":"disconnected_crossing"}[geometry]
    source = create_scene(kind, DEVELOPMENT_SEEDS[kind])
    observed = {k: v for k, v in source.items() if k not in ("truth", "pattern_velocity")}
    diagnostic = detect(observed)
    by_id = {o["id"]: o for o in diagnostic}
    chains = []
    for knot in diagnostic:
        if knot["axis_count"] != 3:
            continue
        filament = by_id.get(knot["parent_id"])
        sheet = by_id.get(filament["parent_id"]) if filament else None
        if filament is not None and sheet is not None:
            chains.append([sheet["id"], filament["id"], knot["id"]])
    return dict(scene_kind=kind, scene_seed=DEVELOPMENT_SEEDS[kind],
                rates_absolute_units="dimensionless prescribed geometry, not physical early mass normalization",
                ranks=[o["axis_count"] for o in diagnostic], chains=chains,
                parent_edges=[
                    dict(child=o["id"], parent=o["parent_id"], added_axis=o["parent_added_axis"],
                         minimum_opposed_face_inflow=float(np.min(
                            o["face_flux_parent"][:, o["parent_added_axis"], :])))
                    for o in diagnostic if o["parent_id"] is not None])


def early_physics(geometry, mass, *, radius_pc=EARLY_RADIUS_PC, sound_T=EARLY_T_K,
                  residence_myr=8., sheet_height_pc=1.5, sheet_length_pc=30.,
                  dense_screen_early_x_H2=1.5e-4):
    inferred = geometry_readout(geometry)
    cs = sound_kms(sound_T)
    # Common mean aperture T is used for the ideal sheet coefficient, not
    # assumed to equal the sphere's late temperature.
    sheet_gas_mass = .5*mass
    sheet_axis_other_pc = 24.
    sheet_sigma = sheet_gas_mass/(sheet_length_pc*sheet_axis_other_pc)
    has_sheet = 1 in inferred["ranks"]
    has_filament = 2 in inferred["ranks"]
    p_sheet = sheet_modes(sheet_sigma, cs, sheet_length_pc, 2.,
                          scale_height_pc=sheet_height_pc,
                          residence_myr=residence_myr,
                          seed_fraction=SEED_FRACTION) if has_sheet else None
    # Illustrative filament interior line mass; the supplied profile is
    # generally not the critical equilibrium. Never apply peak axial rate
    # from the infinite cylinder to non-equilibrium configurations.
    line_mass = .35*mass/sheet_length_pc
    cylinder_width_pc = 3.
    central_rho = 2*line_mass/(pi*cylinder_width_pc**2)
    filament_check = cylinder_reference(line_mass, central_rho, cs, sheet_length_pc, 2.,
                       residence_myr=residence_myr, seed_fraction=SEED_FRACTION) if has_filament else None
    score = (p_sheet["e_folds_available"]/p_sheet["required_e_folds"]
             if inferred["chains"] and p_sheet is not None else 0.)
    # Shared secondary screening is from an illustrative early supply
    # element, not the output of the M02 later parcel calculation.
    n_early_supply = 30.
    T_early_supply = 500.
    x_early_supply = dense_screen_early_x_H2
    rate = x_early_supply*h2_power_per_molecule(
        T_early_supply, n_early_supply*(1-2e-4-2*x_early_supply))
    cooling_myr = CV_H*T_early_supply/rate/MYR
    nested = {
        "pass": bool(score >= 1.),
        "score": score,
        "definition": "measured M10 linked rank-1→2→3 chain plus finite sheet e-fold screen",
        "geometry": inferred,
        "residence_guess_myr": residence_myr,
        "sheet_model": p_sheet,
        "sheet_input": dict(sigma_msun_pc2=sheet_sigma, mass_msun=sheet_gas_mass,
                            length_pc=sheet_length_pc, other_span_pc=sheet_axis_other_pc,
                            exponential_scale_height_pc=sheet_height_pc),
        "filament_limiting_check": filament_check,
        "filament_assumptions": dict(line_mass_msun_pc=line_mass,
                                    assumed_central_rho_msun_pc3=central_rho,
                                    reference_width_pc=cylinder_width_pc,
                                    caveat="not an axial-fragment eigenvalue of this fixture"),
    }
    early_shared_gate = {
        "pass": bool(residence_myr >= cooling_myr), "cooling_clock_myr": cooling_myr,
        "available_clock_myr": residence_myr, "T_K": T_early_supply,
        "n_H_cm3": n_early_supply, "x_H2": x_early_supply,
        "scope": "prescribed early supply parcel, H2 loss only, no late state or chemistry",
    }
    return nested, sphere(mass, radius_pc, sound_T), early_shared_gate


def _case(geometry, mass, treatment, variant, *, modifiers=None, late_modifiers=None):
    group = f"{geometry}-{mass/1000:g}k-{treatment}"
    n, s, shared = early_physics(geometry, mass, **(modifiers or {}))
    late = {"mass_msun": .10*mass, **LATE_TREATMENTS[treatment], **(late_modifiers or {})}
    history = parcel(**late)
    return dict(id=f"{group}/{variant}", group=group, variant=variant,
                geometry_case=geometry, early_nested=n, early_spherical=s,
                early_shared_gate=shared["pass"], early_shared_gate_inputs=shared,
                later_parcel_inputs=late, outcome=evaluate(history))


def candidates():
    rows = []
    # Whole factorial. No result-dependent choices or weighting.
    for g, m, outcome_setting in product(GEOMETRIES, MASS_M_SUN, LATE_TREATMENTS):
        rows.append(_case(g, m, outcome_setting, "nominal"))
    # Same material groups; perturb early support or late visibility only.
    for g,m in product(GEOMETRIES, MASS_M_SUN):
        rows.append(_case(g,m,"retained","thicker_shorter_sheet",
                          modifiers=dict(residence_myr=4.5,sheet_height_pc=3.)))
        rows.append(_case(g,m,"retained","larger_aperture_same_mass",
                          modifiers=dict(radius_pc=1.20*EARLY_RADIUS_PC)))
        rows.append(_case(g,m,"retained","reduced_early_molecules",
                          modifiers=dict(dense_screen_early_x_H2=2e-6)))
    # Endpoint-only changes; neither early predictor receives this metadata.
    rows.append(_case("nested",100000.,"retained","missing_identity",late_modifiers=dict(identity_known=False)))
    rows.append(_case("independent_knot",100000.,"retained","missing_coverage",late_modifiers=dict(available=False)))
    rows.append(_case("sheet_only",200000.,"retained","retention_loss",late_modifiers=dict(retained_fraction=.35)))
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    a.out.write_text(json.dumps(candidates(), indent=2, allow_nan=False)+"\n")
