"""Reproduce the M12 prescribed metal-free gas cooling comparison sweep.

Case definitions hold inputs fixed except for the named intervention.
A cold molecular *thermal* tag is not a bound core or a star, and the
prescribed residence/density/shock histories are not hydro trajectories.
"""

import argparse
from dataclasses import asdict, replace
import csv
import gzip
import hashlib
import json
from math import isfinite
from pathlib import Path

N_COLD = 100.
T_COLD = 500.
H2_COLD = 1e-4
STATUS_KEY = "classification"
# These repeat both one solver tolerance and the output-time sampling. Crossing
# validation is an interval measurement, not merely convergence of final T.
PRIMARY_NUMERICS = {"rtol": 2e-9, "samples_per_segment": 240}
COARSER_NUMERICS = {"rtol": 2e-7, "samples_per_segment": 120}
FINAL_FIELDS = ("T_K", "x_H2", "x_e", "n_H_cm3")


def registry(config):
    """Deterministic, explicitly paired cases; no output-driven choices."""
    neutral = config()
    rad_family = replace(neutral, T_initial_K=120.)
    # Radiation controls use a colder initial supply so fully inhibited
    # cooling stays inside the low-temperature chemistry domain.
    cases = [
        ("baseline", neutral, None, "neutral two-body cooling, 2+6 Myr"),
        ("short_residence", replace(neutral, hold_myr=.25), "baseline", "stop after 0.25 Myr residence"),
        ("no_residence", replace(neutral, hold_myr=0.), "baseline", "stop at end of ramp"),
        ("rapid_compression", replace(neutral, ramp_myr=.5), "baseline", "the same compression ratio over 0.5 Myr"),
        ("slow_compression", replace(neutral, ramp_myr=8.), "baseline", "the same compression ratio over 8 Myr"),
        ("lower_final_density", replace(neutral, n_end_cm3=30.), "baseline", "the same clock, smaller compression and H collision rate"),
        (
            "no_radiation_reference", replace(rad_family, cooling=False, cmb=False), "clean_cold_supply",
            "remove radiative thermal source/sink terms for exact adiabatic work check",
        ),
        ("clean_cold_supply", rad_family, None, "identical geometry and clocks for LW/initial electron control"),
        ("zero_electrons", replace(rad_family, xe_initial=0.), "clean_cold_supply", "turn off initial electron catalyst"),
        ("fewer_electrons", replace(neutral, xe_initial=2e-5), "baseline", "decrease residual x_e×0.1"),
        ("partially_ionized", replace(neutral, xe_initial=2e-2), "baseline", "increase initial free electrons; recombination still evolves"),
        (
            "LW_unshielded", replace(rad_family, k_LW_thin_s=3e-13), "clean_cold_supply",
            "turn on fixed local optically thin dissociation (no J21 conversion)",
        ),
        (
            "LW_shield_1pc", replace(rad_family, k_LW_thin_s=3e-13, shield_length_pc=1.), "LW_unshielded",
            "same incident rate with assumed column length 1 proper pc",
        ),
        (
            "LW_shield_30pc", replace(rad_family, k_LW_thin_s=3e-13, shield_length_pc=30.), "LW_unshielded",
            "same incident rate with assumed column length 30 proper pc",
        ),
        (
            "Hminus_detachment", replace(rad_family, k_Hminus_detach_s=1e-7), "clean_cold_supply",
            "imposed strong H- photodetachment as a separate chemical control",
        ),
        ("small_shock", replace(neutral, shock_at_myr=1.5, shock_delta_T_K=700.), "baseline",
         "instant +700 K temperature impulse at 1.5 Myr, with unchanged density trajectory"),
        ("late_shock", replace(neutral, shock_at_myr=7.9, shock_delta_T_K=1100.), "baseline",
         "instant +1100 K late impulse, test loss of prior cold status"),
        ("z55_CMB_on", replace(neutral, z=55.), "baseline",
         "same thermal/chemical initial states and density history at a higher fixed CMB temperature"),
        ("z55_CMB_off", replace(neutral, z=55., cmb=False), "z55_CMB_on",
         "turn off CMB radiation terms at the same fixed redshift"),
        ("strong_shock_domain_probe", replace(neutral, shock_at_myr=1.5, shock_delta_T_K=2e4),
         "baseline", "deliberately leave the fit regime; this tests indeterminate, not physical failure"),
        ("isochoric_rate_benchmark", replace(neutral, ramp_myr=1., hold_myr=1.5,
            n_start_cm3=300., n_end_cm3=300., T_initial_K=1000., xe_initial=0.,
            xH2_initial=5e-4, cmb=False), None,
         "compare fixed-chemistry thermal trajectory to independent quadrature of the M02 loss"),
    ]
    return cases


def _cold_vector(row):
    return (row["n_H_cm3"] - N_COLD, T_COLD - row["T_K"], row["x_H2"] - H2_COLD)


def _cold_geometry(history):
    """Linear interpolation of each threshold over solver output intervals.

    At a discontinuity the solver must report consecutive pre-/post-shock
    rows at the same time. Do not interpolate across separated paths.
    """
    intervals = []
    for a, b in zip(history, history[1:]):
        t0, t1 = float(a["t_myr"]), float(b["t_myr"])
        if t1 < t0:
            raise ValueError("history timestamps must be nondecreasing")
        va, vb = _cold_vector(a), _cold_vector(b)
        if not all(isfinite(x) for x in (*va, *vb)):
            raise ValueError("nonfinite output within declared history")
        low, high = 0., 1.
        for x, y in zip(va, vb):
            if x < 0 and y < 0:
                low, high = 1., 0.
                break
            if x < 0 <= y:
                low = max(low, -x / (y - x))
            if y < 0 <= x:
                high = min(high, -x / (y - x))
        if low <= high:
            t_open, t_close = t0 + low * (t1 - t0), t0 + high * (t1 - t0)
            if intervals and intervals[-1][1] >= t_open - 1e-10:
                intervals[-1][1] = max(intervals[-1][1], t_close)
            else:
                intervals.append([t_open, t_close])
    if not intervals and len(history) == 1 and min(_cold_vector(history[0])) >= 0.:
        intervals.append([history[0]["t_myr"], history[0]["t_myr"]])
    return intervals


def classify(history, *, usable=True):
    """Assign endpoint and record transient crossings without implying binding."""
    if not usable or not history:
        return {STATUS_KEY: "indeterminate", "first_cross_myr": None,
                "cold_intervals_myr": [], "cold_at_end": None, "total_cold_time_myr": None}
    intervals = _cold_geometry(history)
    end = min(_cold_vector(history[-1])) >= 0.
    label = "cold_at_residence_end" if end else ("transient_cold" if intervals else "no_cold_state")
    return {STATUS_KEY: label, "first_cross_myr": intervals[0][0] if intervals else None,
            "cold_intervals_myr": intervals, "cold_at_end": end,
            "total_cold_time_myr": sum(hi - lo for lo, hi in intervals)}


def convergence(primary, coarse):
    """Compare both endpoint flags and times, without dropping domain exits."""
    a, b = (e["thermal_tag"] for e in (primary, coarse))
    p, q = (e.get("final") for e in (primary, coarse))
    rel = {}
    if p is not None and q is not None:
        for field in FINAL_FIELDS:
            x, y = p[field], q[field]
            rel[field] = abs(x-y)/max(abs(x), abs(y), 1e-30)
    ta, tb = a["first_cross_myr"], b["first_cross_myr"]
    exact_a, exact_b = (e.get("solver_summary", {}).get("cold_cross_myr") for e in (primary, coarse))
    return {"primary_classification": a[STATUS_KEY], "coarse_classification": b[STATUS_KEY],
            "same_classification": a[STATUS_KEY] == b[STATUS_KEY],
            "same_crossing_availability": (ta is None) == (tb is None),
            "absolute_first_cross_change_myr": abs(ta-tb) if ta is not None and tb is not None else None,
            "absolute_solver_event_cross_change_myr": abs(exact_a-exact_b)
                if exact_a is not None and exact_b is not None else None,
            "final_relative_changes": rel}


def downward_threshold(history, threshold):
    """Sample-interpolated first downward T crossing for the nature check."""
    if not history:
        return None
    a = history[0]
    if a["T_K"] <= threshold:
        return a["t_myr"]
    for b in history[1:]:
        if a["T_K"] > threshold >= b["T_K"]:
            f = (a["T_K"]-threshold)/(a["T_K"]-b["T_K"])
            return a["t_myr"] + f*(b["t_myr"]-a["t_myr"])
        a = b
    return None


def independent_clock(case):
    """Benchmark integration against direct quadrature at common assumptions."""
    from experiments.m12.cooling_clock import clock
    history, cfg = case["history"], case["config"]
    checks = {}
    x0 = cfg["xH2_initial"]
    for temp in (500., 300., 200.):
        analog = clock(cfg["n_start_cm3"], x0, cfg["T_initial_K"], temp,
                       z=cfg["z"], x_e=cfg["xe_initial"])["trajectory_to_target_myr"]
        result = downward_threshold(history, temp)
        checks[str(int(temp))] = {
            "solver_output_interpolated_myr": result,
            "independent_fixed_chemistry_quadrature_myr": analog,
            "fractional_difference": result/analog-1 if result is not None else None,
        }
    return {"role": "independent integration at comparable rate assumptions, not a second published H2 fit",
            "max_molecular_fraction_relative_change": max(abs(row["x_H2"]/x0-1.)
                                                           for row in history) if history else None,
            "crossings_K": checks}


def _finite(value):
    return value is not None and isfinite(value)


def _rates_in_window(history, ramp, hold, density_ratio):
    """Local times and signed power at matched phases (not trajectory clocks)."""
    from math import log
    def nearest(t):
        return min(history, key=lambda row: abs(row["t_myr"]-t))
    if not history:
        return {}
    end = ramp+hold
    points = {"mid_ramp": .5*ramp, "ramp_end_left": ramp, "residence_end": end}
    if hold > 0:
        points["mid_residence"] = ramp+.5*hold
    snapshots = {}
    for name,t in points.items():
        row = nearest(t)
        local = row.get("instantaneous_radiative_cooling_myr")
        is_ramp = row.get("compress_erg_s_per_H", 0.) > 0.
        compress = 1.5*ramp/log(density_ratio) if is_ramp and density_ratio > 1 else None
        remaining = max(end-row["t_myr"], 0.)
        rad = row.get("H2_net_erg_s_per_H", 0.)+row.get("Compton_net_erg_s_per_H", 0.)
        pdv = row.get("compress_erg_s_per_H", 0.)
        snapshots[name] = {
            **row, "local_compressional_heating_time_myr": compress,
            "local_net_radiative_power_erg_s_per_H": rad,
            "local_radiation_divided_by_PdV": rad/pdv if pdv > 0 else None,
            "local_radiative_time_divided_by_compressional_time": local/compress
                if local is not None and compress else None,
            "remaining_total_clock_myr": remaining,
            "local_radiative_time_divided_by_time_left": local/remaining
                if local is not None and remaining else None,
            "requested_sample_myr": t,
            "reached_requested_sample": abs(row["t_myr"]-t) <= max(ramp, hold, .01)/100,
        }
    return snapshots


def _summarize(evolved, config):
    history = evolved["history"]
    summary = evolved["summary"]
    end = config.ramp_myr + config.hold_myr
    usable = bool(history and abs(history[-1]["t_myr"]-end) < 1e-7
                  and all(_finite(history[-1].get(k)) for k in FINAL_FIELDS))
    status = evolved.get("status", summary.get("status"))
    if status not in (None, "ok", "valid", "complete", "completed", "success"):
        usable = False
    thermal = classify(history, usable=usable)
    thermal["solver_event_first_cross_myr"] = summary.get("cold_cross_myr") if usable else None
    if thermal["first_cross_myr"] is not None:
        thermal["first_cross_since_ramp_end_myr"] = thermal["first_cross_myr"]-config.ramp_myr
        thermal["residence_left_after_first_cross_myr"] = end-max(
            thermal["first_cross_myr"], config.ramp_myr)
    heating = summary.get("pdv_work_erg_per_H", 0.)+summary.get("shock_erg_per_H", 0.)
    energy = {"net_radiative_energy_divided_by_work_and_shock": (
                  summary["radiated_erg_per_H"]/heating if heating > 0 else None),
              "peak_sampled_temperature_K": max(row["T_K"] for row in history) if history else None,
              "completed_history": usable}
    return {"thermal_tag": thermal, "solver_summary": summary, "solver_status": status,
            "energy_comparison": energy,
            "final": {field: history[-1][field] for field in FINAL_FIELDS} if usable else None,
            "phase_samples": _rates_in_window(history, config.ramp_myr, config.hold_myr,
                                                config.n_end_cm3/config.n_start_cm3),
            "last_sample_time_myr": history[-1]["t_myr"] if history else None}


def _paired(rows):
    by_id = {r["name"]: r for r in rows}
    model = []
    for row in rows:
        if row["control"] is None:
            continue
        ref = by_id[row["control"]]
        p, q = row["primary"], ref["primary"]
        dt = {key: p["final"][key]-q["final"][key] for key in FINAL_FIELDS} if (
            p["final"] is not None and q["final"] is not None) else None
        model.append({"case": row["name"], "control": row["control"],
                      "changes_to_case_only": {k: v for k,v in row["config"].items()
                                               if ref["config"][k] != v},
                      "thermal_classifications": [q["thermal_tag"][STATUS_KEY], p["thermal_tag"][STATUS_KEY]],
                      "final_delta_case_minus_control": dt})
    return model


def run(config_type, evolve, cases=None):
    rows = []
    for name, cfg, control, description in (cases or registry(config_type)):
        preferred = replace(cfg, **PRIMARY_NUMERICS)
        coarser = replace(cfg, **COARSER_NUMERICS)
        primary_raw, coarse_raw = evolve(preferred), evolve(coarser)
        primary, coarse = _summarize(primary_raw, preferred), _summarize(coarse_raw, coarser)
        rows.append({"name": name, "control": control, "intervention": description,
                     "config": asdict(preferred), "primary": primary,
                     "convergence": convergence(primary, coarse),
                     "history": primary_raw["history"]})
    out = {
        "scope": ("Prescribed uniform metal-free gas trajectories and radiation. No dynamics, "
                  "self-gravity, gas binding, protostar or abundance calculation."),
        "cold_thermal_only": {"min_n_H_cm3": N_COLD, "max_T_K": T_COLD, "min_x_H2": H2_COLD},
        "numerical_repeat": {"primary": PRIMARY_NUMERICS, "coarser": COARSER_NUMERICS},
        "outcome_counts": {state: sum(r["primary"]["thermal_tag"][STATUS_KEY] == state for r in rows)
                           for state in ("cold_at_residence_end", "transient_cold", "no_cold_state", "indeterminate")},
        "case_comparisons": _paired(rows), "cases": rows,
        "convergence_summary": {
            "same_classification_all_cases": all(r["convergence"]["same_classification"] for r in rows),
            "same_crossing_availability_all_cases": all(
                r["convergence"]["same_crossing_availability"] for r in rows),
            "max_final_relative_change_completed_cases": max(
                (f for r in rows for f in r["convergence"]["final_relative_changes"].values()),
                default=None),
            "max_solver_event_first_cross_difference_myr": max(
                (f for r in rows if (f := r["convergence"]["absolute_solver_event_cross_change_myr"])
                   is not None), default=None),
            "max_sampled_first_cross_difference_myr": max(
                (f for r in rows if (f := r["convergence"]["absolute_first_cross_change_myr"])
                   is not None), default=None),
            "max_energy_ledger_residual_completed_cases": max(
                (r["primary"]["solver_summary"]["energy_relative_residual"] for r in rows
                 if r["primary"]["final"] is not None), default=None),
        },
    }
    if any(r["name"] == "isochoric_rate_benchmark" for r in rows):
        out["isochoric_fixed_chemistry_check"] = independent_clock(
            next(r for r in rows if r["name"] == "isochoric_rate_benchmark"))
    if any(r["name"] == "no_radiation_reference" for r in rows):
        r = next(r for r in rows if r["name"] == "no_radiation_reference")
        cfg = r["config"]
        ideal = cfg["T_initial_K"]*(cfg["n_end_cm3"]/cfg["n_start_cm3"])**(2/3)
        actual = (r["primary"]["final"] or {}).get("T_K")
        out["dry_monatomic_power_law_check"] = {"T_ideal_K": ideal, "T_model_K": actual,
             "fractional_change": actual/ideal-1 if actual is not None else None}
    return out


def write_csv(path, cases):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(("case", "control", "classification", "event_first_cross_myr",
                         "sampled_first_cross_myr", "total_cold_time_myr",
                         "final_T_K", "final_x_H2", "final_x_e", "final_n_H_cm3"))
        for case in cases:
            outcome = case["primary"]["thermal_tag"]
            end = case["primary"]["final"] or {}
            writer.writerow([case["name"], case["control"], outcome[STATUS_KEY],
                             outcome["solver_event_first_cross_myr"],
                             outcome["first_cross_myr"], outcome["total_cold_time_myr"],
                             *(end.get(key) for key in FINAL_FIELDS)])


def _numpy_scalar(value):
    # Solver booleans and some SciPy output times are NumPy number scalars.
    if hasattr(value, "item"):
        return value.item()
    raise TypeError(f"{type(value).__name__} not JSON serializable")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--histories", type=Path,
                        help="save all sampled histories as deterministic gzip JSON")
    args = parser.parse_args()
    from experiments.m12.cooling import Config, REFERENCES, evolve, hd_diagnostic
    report = run(Config, evolve)
    report["separate_static_HD_diagnostic"] = {
        "scope": "Illustrative assigned HD/H2 in prepared ionized gas. Not evolved in any case.",
        "supported_fixture": hd_diagnostic(150., 300., 5e-4, 28., prepared_ionized_history=True),
        "neutral_rejection": hd_diagnostic(150., 300., 5e-4, 28., prepared_ionized_history=False),
        "hot_CMB_rejection": hd_diagnostic(150., 300., 5e-4, 152.6, prepared_ionized_history=True),
    }
    report["model_references"] = REFERENCES
    source = Path(__file__).resolve().parent
    report["provenance_sha256"] = {x.name: hashlib.sha256(x.read_bytes()).hexdigest() for x in
          (source / name for name in ("cooling.py", "run.py", "rates.py", "cooling_clock.py")) if x.exists()}
    histories = {r["name"]: r.pop("history") for r in report["cases"]}
    if args.histories:
        payload = json.dumps({"case_histories": histories, "provenance_sha256": report["provenance_sha256"]},
                             separators=(",",":"), allow_nan=False, default=_numpy_scalar).encode()
        args.histories.write_bytes(gzip.compress(payload, mtime=0))
        report["sampled_history_archive"] = {"file": args.histories.name,
            "sha256": hashlib.sha256(args.histories.read_bytes()).hexdigest(),
            "records": {case: len(history) for case, history in histories.items()}}
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False, default=_numpy_scalar) + "\n",
                        encoding="utf-8")
    if args.csv:
        write_csv(args.csv, report["cases"])


if __name__ == "__main__":
    main()
