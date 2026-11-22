"""Matched M08 branch comparisons using signed transfers and M07 apertures.

All branches use the same primordial normalization. Percent changes in a
signed transfer use test/reference - 1 and are suppressed at reference
zeros. Separately report the RMS of the *difference field*, distinct from
the change in the two fields' individual RMS values.
"""

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from experiments.m07.stats import DEFAULT_MASSES, FIELDS, summarize

SOURCE_FIELDS = (*FIELDS, "delta_T")
DEFAULT_Z = (10., 15., 20., 30., 50., 70., 100., 120., 150., 200.)
TARGET_K = (1., 10., 30., 100., 300., 600.)
RMS_FIELDS = (*FIELDS, "Theta_b_minus_Theta_c")
RELATIVE_FLOOR = 1e-8
ABSOLUTE_FLOOR = 1e-15

PAIR_NAMES = {
    "baryon_gravity": ("no_baryon", "full"),
    "thermal_closure": ("closure_only", "full"),
    "reduced_vs_boltzmann": ("full", "reference"),
}

OPTIONAL_PAIR_NAMES = {
    "full_tolerance": ("tight_full", "full"),
    "no_baryon_tolerance": ("tight_no_baryon", "no_baryon"),
    "closure_only_tolerance": ("tight_closure_only", "closure_only"),
}


def _fraction(test, reference):
    return float(100 * (test / reference - 1)) if reference else None


def _max_abs(values):
    defined = [abs(v) for v in values if v is not None]
    return max(defined) if defined else None


def _field_pointwise(test, ref, samples):
    floor = max(ABSOLUTE_FLOOR, RELATIVE_FLOOR * float(np.max(np.abs(ref))))
    valid = np.abs(ref) >= floor
    raw_dt = test - ref
    pct = np.divide(raw_dt, ref, out=np.zeros_like(ref), where=valid) * 100
    flips = valid & (test != 0) & (np.signbit(test) != np.signbit(ref))
    return {
        "normalized_reference_floor": floor,
        "excluded_reference_count": int(np.count_nonzero(~valid)),
        "fractional_max_abs_percent": float(np.max(np.abs(pct[valid]))) if valid.any() else None,
        "largest_abs_transfer_change": float(np.max(np.abs(raw_dt))),
        "sign_reversal_count": int(np.count_nonzero(flips)),
        "samples": [{
            "index": int(j), "reference": float(ref[j]), "test": float(test[j]),
            "signed_transfer_change": float(raw_dt[j]),
            "transfer_fractional_change_percent": float(pct[j]) if valid[j] else None,
            "sign_reversal": bool(flips[j]) if valid[j] else None,
        } for j in samples],
    }


def compare_fields(k, test, reference, *, stat_args, sample_indices):
    """One exact (matching, report) coordinate of the matched controls."""
    pointwise = {field: _field_pointwise(test[field], reference[field], sample_indices)
                 for field in SOURCE_FIELDS}
    delta = {field: test[field] - reference[field] for field in FIELDS}
    controls = [summarize(k, dataset, **stat_args) for dataset in (test, reference, delta)]
    out = []
    for tst, ref, diff in zip(*(control["scales"] for control in controls)):
        row = {"mass_msun": ref["mass_msun"], "radius_mpc": ref["radius_mpc"], "fields": {}}
        for field in RMS_FIELDS:
            b, a, d = (block["sigma"][field] for block in (tst, ref, diff))
            row["fields"][field] = {
                "reference_sigma": a, "test_sigma": b, "difference_sigma": d,
                "sigma_change_percent": _fraction(b, a),
                "difference_sigma_percent_of_reference": float(100 * d / a) if a else None,
            }
        out.append(row)
    return {"pointwise": pointwise, "apertures": out}


def _grid(data, key):
    arr = np.asarray(data[key], dtype=float)
    if (arr.ndim != 1 or not arr.size or not np.all(np.isfinite(arr))
            or not np.all(np.diff(arr) > 0)):
        raise ValueError(f"{key} must be finite, 1D, nonempty and strictly increasing")
    return arr


def _select_exact(grid, targets):
    selected = [int(np.searchsorted(grid, z)) for z in targets]
    for i, z in zip(selected, targets):
        if i == len(grid) or grid[i] != z:
            raise ValueError(f"requires exact output redshift {z}")
    return selected


def _compare_aperture_responses(left, right):
    """Difference between already paired RMS changes (percentage points)."""
    out = []
    for a, b in zip(left["apertures"], right["apertures"]):
        by_field = {}
        for field in RMS_FIELDS:
            earlier = a["fields"][field]["sigma_change_percent"]
            later = b["fields"][field]["sigma_change_percent"]
            by_field[field] = float(earlier - later) if earlier is not None and later is not None else None
        out.append({"mass_msun": a["mass_msun"], "sigma_change_difference_pp": by_field})
    return out


def build_report(data, *, omega_m_h2, A_s, n_s, pivot_mpc=.05, report_z=DEFAULT_Z):
    k, z, match = (_grid(data, s) for s in ("k_mpc", "z", "z_match"))
    if k.size < 2 or k[0] < 1 or z[0] < 0:
        raise ValueError("k grid must be within the M07 k>=1 Mpc^-1 band; z must be nonnegative")
    matches = _select_exact(z, match)
    idx = _select_exact(z, sorted(set(report_z)))
    if not idx:
        raise ValueError("at least one reporting redshift required")
    shape = (len(match), len(z), len(k))
    samples = sorted(set(int(np.argmin(np.abs(np.log(k / v)))) for v in TARGET_K
                         if k[0] <= v <= k[-1]))
    pairs = dict(PAIR_NAMES)
    keys = set(data.keys())
    for label, pair in OPTIONAL_PAIR_NAMES.items():
        if all(f"{branch}_{field}" in keys for branch in pair for field in SOURCE_FIELDS):
            pairs[label] = pair
    branches = {branch for pair in pairs.values() for branch in pair}
    views = {}
    for branch in sorted(branches):
        stack = np.asarray([data[f"{branch}_{f}"] for f in SOURCE_FIELDS], dtype=float)
        if stack.shape != (len(SOURCE_FIELDS), *shape):
            raise ValueError(f"{branch} must have axes (matching redshift, output redshift, k)")
        views[branch] = stack
        for i, j in enumerate(matches):
            if not np.isfinite(stack[:, i, :j + 1, :]).all():
                raise ValueError(f"{branch} contains nonfinite values at active z")
    arg = dict(omega_m_h2=omega_m_h2, A_s=A_s, n_s=n_s, pivot_mpc=pivot_mpc,
               masses_msun=DEFAULT_MASSES)
    initial = {}
    for i, j in enumerate(matches):
        start = {}
        for tag, (test, ref) in pairs.items():
            initial_difference = views[test][:, i, j] - views[ref][:, i, j]
            start[tag] = {f: float(np.max(np.abs(v)))
                          for f, v in zip(SOURCE_FIELDS, initial_difference)}
        initial[str(float(match[i]))] = start
    cases = []
    for i, j in enumerate(matches):
        rows = []
        for a in idx:
            if a > j:
                continue
            arrays = {branch: dict(zip(SOURCE_FIELDS, stack[:, i, a, :]))
                      for branch, stack in views.items()}
            result = {name: compare_fields(k, arrays[test], arrays[ref], stat_args=arg,
                                           sample_indices=samples)
                      for name, (test, ref) in pairs.items()}
            rows.append({"z": float(z[a]), "at_match": a == j, "comparisons": result})
        cases.append({"z_match": float(match[i]), "redshifts": rows})
    sensitivity = []
    for low, high in zip(cases, cases[1:]):
        later = {row["z"]: row for row in low["redshifts"] if not row["at_match"]}
        earlier = {row["z"]: row for row in high["redshifts"] if not row["at_match"]}
        values = []
        for redshift in sorted(later.keys() & earlier.keys()):
            row = {x: _compare_aperture_responses(earlier[redshift]["comparisons"][x],
                                                 later[redshift]["comparisons"][x])
                   for x in ("baryon_gravity", "thermal_closure")}
            values.append({"z": redshift, "comparisons": row})
        sensitivity.append({"early_z_match": high["z_match"], "late_z_match": low["z_match"],
                            "convention": "earlier minus later match response, in percentage points",
                            "redshifts": values})
    maxima = {}
    for tag in pairs:
        chosen = [row["comparisons"][tag] for case in cases for row in case["redshifts"]
                  if not row["at_match"]]
        maxima[tag] = {
            "max_abs_sigma_change_percent": {
                field: _max_abs(scale["fields"][field]["sigma_change_percent"] for obs in chosen
                                for scale in obs["apertures"])
                for field in RMS_FIELDS
            },
            "max_difference_sigma_percent_of_reference": {
                field: _max_abs(scale["fields"][field]["difference_sigma_percent_of_reference"]
                                for obs in chosen for scale in obs["apertures"])
                for field in RMS_FIELDS
            },
        }
    return {"aperture_k_mpc": [float(k[0]), float(k[-1])], "samples_k": int(k.size),
            "pointwise_k_mpc": [float(k[j]) for j in samples],
            "pointwise_k_indices": samples,
            "pointwise_floor_rel_max_abs_ref": RELATIVE_FLOOR,
            "pointwise_floor_absolute": ABSOLUTE_FLOOR,
            "comparisons": {key: list(pair) for key, pair in pairs.items()},
            "primordial_and_density_inputs": arg, "initial_max_abs_transfer_differences": initial,
            "maxima_excluding_matching_epoch": maxima,
            "matching_sensitivity": sensitivity, "matching_cases": cases}


def convergence(data, *, nominal=None, omega_m_h2, A_s, n_s, pivot_mpc=.05, report_z=DEFAULT_Z):
    """Measure numerical/support effects on the paired response, in pp.

    Half-grid is quadrature only (it thins the exported k samples); the
    upper cutoff is a band-sensitivity check. Optional nominal is a
    separate loose ODE-tolerance integration on the identical k/z grids.
    """
    k = np.asarray(data["k_mpc"])
    z = np.asarray(data["z"])
    match = np.asarray(data["z_match"])
    indexes = np.arange(k.size)
    masks = {"half_grid": np.unique(np.r_[indexes[::2], indexes[-1]])}
    top = np.flatnonzero(k <= k[-1] / 2)
    if top.size >= 2:
        masks["drop_top_octave"] = top
    if nominal is not None:
        for key in ("k_mpc", "z", "z_match"):
            if not np.array_equal(data[key], nominal[key]):
                raise ValueError("nominal integration must have identical coordinates")
        masks["loose_ode_tolerance"] = indexes
    retained = {name: [float(k[mask[0]]), float(k[mask[-1]]), int(len(mask))]
                for name, mask in masks.items()}
    args = dict(omega_m_h2=omega_m_h2, A_s=A_s, n_s=n_s, pivot_mpc=pivot_mpc)
    cases = {name: pair for name, pair in PAIR_NAMES.items() if name != "reduced_vs_boltzmann"}
    maxima = {name: {case: {field: None for field in RMS_FIELDS} for case in cases}
              for name in masks}

    def ratio(k_in, data_in, mask, i, j, branch_a, branch_b):
        moments = [summarize(k_in, {f: data_in[f"{branch}_{f}"][i, j, mask]
                                   for f in FIELDS}, **args)["scales"]
                   for branch in (branch_a, branch_b)]
        return [{f: _fraction(a["sigma"][f], b["sigma"][f]) for f in RMS_FIELDS}
                for a, b in zip(*moments)]

    for i, z_match in enumerate(match):
        for j in _select_exact(z, sorted(set(report_z))):
            if z[j] >= z_match:
                continue
            for case, (test, ref) in cases.items():
                base = ratio(k, data, indexes, i, j, test, ref)
                for name, mask in masks.items():
                    varied = ratio(k[mask], nominal if name == "loose_ode_tolerance" else data,
                                   mask, i, j, test, ref)
                    for mass, a, b in zip(DEFAULT_MASSES, base, varied):
                        for field in RMS_FIELDS:
                            if a[field] is None or b[field] is None:
                                continue
                            value = abs(a[field] - b[field])
                            saved = maxima[name][case][field]
                            if saved is None or value > saved["absolute_change_pp"]:
                                maxima[name][case][field] = {
                                    "absolute_change_pp": float(value), "mass_msun": mass,
                                    "z_match": float(z_match), "z": float(z[j])}
    return {"full_k_support_and_samples": [float(k[0]), float(k[-1]), int(len(k))],
            "alternative_k_support_and_samples": retained,
            "max_absolute_change_of_paired_response_in_percentage_points": maxima}


def write_csv(path, report):
    with Path(path).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["z_match", "z", "at_match", "comparison", "mass_msun", "radius_mpc",
                         "field", "reference_sigma", "test_sigma", "difference_sigma",
                         "sigma_change_percent", "difference_sigma_percent_of_reference"])
        for case in report["matching_cases"]:
            for row in case["redshifts"]:
                for name, comparison in row["comparisons"].items():
                    for block in comparison["apertures"]:
                        for field, values in block["fields"].items():
                            writer.writerow([case["z_match"], row["z"], row["at_match"], name,
                                             block["mass_msun"], block["radius_mpc"], field,
                                             *values.values()])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--nominal", type=Path, help="optional looser ODE tolerance archive")
    parser.add_argument("--omega-m-h2", type=float, default=.1424)
    parser.add_argument("--A-s", type=float, default=2.1e-9)
    parser.add_argument("--n-s", type=float, default=.965)
    parser.add_argument("--pivot-mpc", type=float, default=.05)
    args = parser.parse_args()
    params = dict(omega_m_h2=args.omega_m_h2, A_s=args.A_s,
                  n_s=args.n_s, pivot_mpc=args.pivot_mpc)
    with np.load(args.archive, allow_pickle=False) as source:
        data = {key: source[key] for key in source.files}
    nominal = None
    if args.nominal:
        with np.load(args.nominal, allow_pickle=False) as source:
            nominal = {key: source[key] for key in source.files}
    report = build_report(data, **params)
    report["aperture_convergence"] = convergence(data, nominal=nominal, **params)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    if args.csv:
        write_csv(args.csv, report)


if __name__ == "__main__":
    main()
