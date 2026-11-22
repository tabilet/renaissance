"""Run the M14 physical audits and archive time-resolved profiles."""
from __future__ import annotations
import argparse
from dataclasses import replace
import gzip
import hashlib
import json
from pathlib import Path

from experiments.m14 import spatial, thermo


def chemistry_cases():
    base = thermo.Config()
    return (
        ("nominal", base),
        ("faster_compression", replace(base, collapse_time_ff=.6*base.collapse_time_ff)),
        ("slower_compression", replace(base, collapse_time_ff=1.6*base.collapse_time_ff)),
        ("slower_three_body", replace(base, rate_multiplier=.5*base.rate_multiplier)),
        ("faster_three_body", replace(base, rate_multiplier=2.*base.rate_multiplier)),
        ("lines_artificially_thin", replace(base, line_trapping=False)),
        ("cie_omitted", replace(base, cie_cooling=False)),
        ("continuum_artificially_thin", replace(base, continuum_trapping=False)),
    )


def spatial_cases():
    base = spatial.Config()
    return (
        ("stiff_branch", base),
        ("lower_resolution", replace(base, n_shells=base.n_shells//2)),
        ("higher_resolution", replace(base, n_shells=2*base.n_shells)),
        ("unstiffened", replace(base, stiffening=False)),
        ("unstiffened_lower_resolution", replace(base, n_shells=base.n_shells//2, stiffening=False)),
        ("unstiffened_higher_resolution", replace(base, n_shells=2*base.n_shells, stiffening=False)),
        ("monatomic_gamma_ceiling", replace(base, gamma_stiff=5/3)),
        ("lower_numerical_viscosity", replace(base, viscosity_linear=.5*base.viscosity_linear,
                                             viscosity_quadratic=.5*base.viscosity_quadratic)),
        ("slower_initial_infall", replace(base, initial_infall=.5*base.initial_infall)),
    )


def spatial_audit():
    """Save sensitivity summaries without duplicating the full profile archive."""
    base = spatial.Config()
    changes = (
        ("half_cfl", dict(cfl=.5*base.cfl)),
        ("half_cfl_soft", dict(cfl=.5*base.cfl, stiffening=False)),
        ("half_cfl_more_snapshots", dict(cfl=.5*base.cfl, snapshot_count=257)),
        ("tighter_retained_radius", dict(max_retained_radius_spread=.12)),
    )
    results = {}
    for name, variation in changes:
        case = spatial.evolve(replace(base, **variation), keep_profiles=False)
        results[name] = {key: case[key] for key in ("config","summary")}
    return results


def archive(out: Path, histories: Path):
    if out.resolve() == histories.resolve():
        raise ValueError("summary and history must be written to different paths")
    results, details = {}, {}
    for family, cases, solver, payload in (
        ("thermochemistry", chemistry_cases(), thermo.run, "history"),
        ("radial_barotrope", spatial_cases(), spatial.evolve, "snapshots"),
    ):
        results[family], details[family] = {}, {}
        for name, case in cases:
            record = solver(case)
            details[family][name] = record[payload]
            results[family][name] = {key: value for key,value in record.items() if key != payload}
    packed = gzip.compress(json.dumps(details, sort_keys=True, separators=(",",":"),
                                      allow_nan=False).encode(), mtime=0)
    summary=json.dumps(dict(
        experiments=results, radial_summary_only_audit=spatial_audit(),
        history_sha256=hashlib.sha256(packed).hexdigest(),
        interpretation=("Thermochemistry is a prescribed one-zone compression with no force test. "
                        "The radial barotrope is an independently initialized, dimensionless dynamical "
                        "support experiment, not a calibrated M13-to-first-star continuation. "
                        "See envelopes.json for physical M13 outer conditions."),
    ),indent=2,sort_keys=True,allow_nan=False)+"\n"
    histories.write_bytes(packed)
    out.write_text(summary)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--histories",type=Path,required=True)
    args=p.parse_args()
    archive(args.out, args.histories)


if __name__=="__main__":
    main()
