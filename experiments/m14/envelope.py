"""M13-to-M14 envelope provenance and matched boundary sensitivity controls."""
import argparse
from dataclasses import replace
import gzip
import hashlib
import json
from pathlib import Path
from math import pi, sqrt

from scipy.constants import G, k, m_p
from experiments.m13.diagnostics import assess
from experiments.m13.dynamics import Config, evolve, MSUN_KG
from experiments.m12.cooling import HE_H, NMAX

HERE = Path(__file__).resolve().parents[1] / "m13"
M13_COMMIT = "00473203096adc9c27380d1df98790aeebe2863b"
M13_SUMMARY_SHA256 = "754885de330271fa63c1c10dd5ef12d50d1bad61319bb4aacacdf0ff32b2f715"
FIELDS = ("t_myr","cosmic_age_myr","z","mass_msun","radius_pc","radial_velocity_kms",
          "n_H_cm3","T_K","x_e","x_H2","t_ff_myr","E_self_erg","gas_binding_ratio",
          "external_active","supply_msun_per_myr")


def read_archive(directory=HERE):
    # The summary contains the archived initial conditions and identifies
    # the history digest; checking only that the two files agree does not
    # establish which M13 result is in use.
    raw_summary = (directory/"binding-results.json").read_bytes()
    if hashlib.sha256(raw_summary).hexdigest() != M13_SUMMARY_SHA256:
        raise ValueError("M13 summary hash mismatch for the declared source commit")
    summary = json.loads(raw_summary)
    trajectory_file = (directory/"binding-histories.json.gz").read_bytes()
    digest = hashlib.sha256(trajectory_file).hexdigest()
    if digest != summary["history_sha256"]:
        raise ValueError("M13 archive hash mismatch")
    return digest, summary, json.loads(gzip.decompress(trajectory_file))


def state(row):
    # Neutral H/He isothermal convention used only for a diagnostic scale.
    # Does not make the Jeans sphere a tracked mass or central enclosed mass.
    mass_factor = 1+4*HE_H
    mu = mass_factor/(1+HE_H)
    density = row["n_H_cm3"]*1e6*mass_factor*m_p
    cs = sqrt(k*row["T_K"]/(mu*m_p))
    jeans_mass = pi**2.5*cs**3/(6*G**1.5*sqrt(density)*MSUN_KG)
    return {**{key: row[key] for key in FIELDS},
            "neutral_isothermal_jeans_mass_msun": jeans_mass,
            "envelope_edge_mach_isothermal": abs(row["radial_velocity_kms"])*1000/cs}


def create():
    digest, summary, histories = read_archive()
    nominal = next(a for a in summary["cases"] if a["name"] == "filament_supply")
    history = histories[nominal["name"]]
    strict = [row for row in history if row["n_H_cm3"] < NMAX and row["t_myr"] < history[-1]["t_myr"]][-1]
    if nominal["outcome"]["label"] != "unresolved_model_limit":
        raise ValueError("expected M13 density boundary outcome")
    if nominal["dynamics"]["reason"] != "density_upper_boundary":
        raise ValueError("expected M13 density boundary event")
    cfg = Config(**nominal["config"])
    alternatives = []
    for name, changes in (
        ("low_initial_H2",dict(xH2_initial=2e-6)),
        ("low_initial_and_incoming_H2",dict(xH2_initial=2e-6,incoming_xH2=2e-6)),
        ("turbulent_support",dict(sigma_turb_kms=1.)),
        ("rotational_support",dict(rotation_edge_kms=1.)),
        ("warmer_incoming_gas",dict(incoming_T_K=350.)),
        ("no_incoming_coherent_speed",dict(incoming_radial_kms=0.)),
    ):
        soln = evolve(replace(cfg, **changes))
        decision = assess(soln)
        alternatives.append(dict(name=name, changed_inputs=changes, endpoint=decision["label"],
                                 persistence_before_end=decision["modeled_persistent_criterion_met_through_last_valid_time"],
                                 envelope_state=state(soln["history"][-1])))
    return dict(
        m13_commit=M13_COMMIT, source_summary_sha256=M13_SUMMARY_SHA256,
        source_history_sha256=digest, source_case_config=nominal["config"],
        boundary_reported=state(history[-1]),
        last_strict_in_range=state(strict),
        nominal_endpoint=nominal["outcome"]["label"],
        persistence_met_in_range=nominal["outcome"]["modeled_persistent_criterion_met_through_last_valid_time"],
        matched_envelope_alternatives=alternatives,
        scope=("M13 coherent envelope, not a measurement of core mass, radius, density profile, "
               "boundary flux or time remaining until hydrostatic support. These alternatives "
               "do not define starting radial profiles in the independent inner experiment."),
    )


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    args.out.write_text(json.dumps(create(),indent=2,sort_keys=True,allow_nan=False)+"\n")


if __name__=="__main__":
    main()
