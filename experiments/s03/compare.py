#!/usr/bin/env python3
"""Compare a bursty and a smooth quarter-rate track by the frozen plan.json.
Standard library only.

  compare.py --smooth Q0 Q_MESH Q_DT --bursty B0 B_MESH B_DT

Each argument is a MESA run directory with LOGS/history.data written by the
S06 run extras. The onset is the S02 classifier's, unchanged. Prints the
summaries, U, D, the difference and the verdict as JSON.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = json.loads((HERE/"plan.json").read_text(encoding="utf-8"))
sys.path.insert(0, str(HERE.parent/"s02"))
import classify as s02  # noqa: E402  (also puts experiments/s06 on the path)
from score import read_history, bookkeeping, planned_mass  # noqa: E402

B = PLAN["histories"]["bursty"]
MEAN = B["mean_mdot_msun_yr"]
TOL = 1e-6
ONSET_TYPE = ("share_0.8_stays", "share_nuc_1.0", "fuel_relative_1e-3", "fuel_absolute_1e-3", "cno_over_pp")
STOP = 100.0


def planned(t, bursty):
    return planned_mass(t, B) if bursty else MEAN*t


def matching(rows, bursty):
    """Largest gap between delivered and planned mass over all rows."""
    m0, t0 = rows[0]["star_mass"], rows[0]["star_age"]
    worst = max(abs(r["star_mass"]-m0-(planned(r["star_age"], bursty)-planned(t0, bursty))) for r in rows)
    return {"worst_msun": worst, "pass": worst <= TOL}


def summarize(rows, bursty):
    c = s02.classify(rows)
    base, b = c["baseline"], bookkeeping(rows)
    first = next((e for e in base["episodes"] if e["tag"] == "sustained"), None)
    m = matching(rows, bursty)
    return {"bursty": bursty, "rows": len(rows), "final_mass_msun": rows[-1]["star_mass"],
            "final_age_yr": rows[-1]["star_age"], "reaches_stop": rows[-1]["star_mass"] >= STOP,
            "verdict": base["verdict"], "onset_mass_msun": base.get("onset_mass_msun"),
            "onset_age_yr": first["start_age_yr"] if first else None,
            "confirm_mass_msun": base.get("confirm_mass_msun"), "qualifiers": base.get("qualifiers", []),
            "episodes": [{k: e[k] for k in ("tag", "start_mass_msun", "end_mass_msun", "thermal_times")}
                         for e in base["episodes"]],
            "grid": c["grid"], "published_marks_msun": c["published_marks_msun"],
            "matching": m, "energy_pass": b["energy_pass"], "central_h1_pass": b["central_h1_pass"],
            "max_rel_energy_error": b["max_rel_energy_error"],
            "qualified": m["pass"] and b["energy_pass"] and b["central_h1_pass"]}


def spread(s, keys):
    """Range of the named published marks and the nine grid onsets, over the onset."""
    vals = [s["published_marks_msun"][k] for k in keys if s["published_marks_msun"].get(k) is not None]
    vals += [g["onset_mass_msun"] for g in s["grid"].values() if g.get("onset_mass_msun") is not None]
    return {"low_msun": min(vals), "high_msun": max(vals), "fraction": (max(vals)-min(vals))/s["onset_mass_msun"]}


def decide(s):
    """s maps q0, q_mesh, q_dt, b0, b_mesh, b_dt to summaries."""
    q0, b0 = s["q0"], s["b0"]
    if not (q0["qualified"] and b0["qualified"]):
        return {"verdict": "unqualified", "q0_qualified": q0["qualified"], "b0_qualified": b0["qualified"]}
    if q0["verdict"] != "sustained" or b0["verdict"] != "sustained":
        return {"verdict": "classifier_differs", "q0": q0["verdict"], "b0": b0["verdict"]}
    shifts, missing = {}, []
    for base, v in (("q0", "q_mesh"), ("q0", "q_dt"), ("b0", "b_mesh"), ("b0", "b_dt")):
        r = s[v]
        if r["qualified"] and r["reaches_stop"] and r["verdict"] == "sustained":
            shifts[v] = abs(r["onset_mass_msun"]-s[base]["onset_mass_msun"])
        else:
            missing.append(v)
    onset = q0["onset_mass_msun"]
    n = max(shifts.values()) if shifts else None
    u = max(0.2*onset, 3*n) if n is not None else 0.2*onset
    d = spread(q0, ONSET_TYPE)
    d_plan = spread(q0, tuple(q0["published_marks_msun"]))
    delta = b0["onset_mass_msun"]-onset
    big = abs(delta) > u and abs(delta) > d["fraction"]*onset
    marks = {k: (b0["published_marks_msun"][k]-v if v is not None and b0["published_marks_msun"].get(k) is not None
                 else None) for k, v in q0["published_marks_msun"].items()}
    return {"verdict": "difference" if big else "null",
            "qualifiers": [f"bursty numerical shift not measured: {v}" for v in missing if v.startswith("b_")]
            + [f"smooth numerical shift not measured: {v}" for v in missing if v.startswith("q_")],
            "delta_msun": delta, "delta_fraction": delta/onset,
            "delta_age_yr": b0["onset_age_yr"]-q0["onset_age_yr"],
            "U_msun": u, "U_fraction": u/onset, "n_msun": n, "shifts_msun": shifts,
            "D": d, "D_plan": d_plan, "mark_differences_msun": marks}


def at_age(rows, t, key):
    """Linear interpolation of a column in age; None outside the track."""
    if not rows[0]["star_age"] <= t <= rows[-1]["star_age"]:
        return None
    lo, hi = 0, len(rows)-1
    while hi-lo > 1:
        mid = (lo+hi)//2
        lo, hi = (mid, hi) if rows[mid]["star_age"] <= t else (lo, mid)
    a, b = rows[lo], rows[hi]
    w = 0.0 if b["star_age"] == a["star_age"] else (t-a["star_age"])/(b["star_age"]-a["star_age"])
    return a[key]+w*(b[key]-a[key])


COLS = ("star_mass", "log_R", "s05_L_intrinsic_lsun", "log_cntr_T", "center_h1", "s05_t_kh_yr", "log_LH")


def common_time(rows_s, rows_b, ages):
    out = []
    for t in ages:
        row = {"age_yr": t}
        for name, rows in (("q0", rows_s), ("b0", rows_b)):
            v = {k: at_age(rows, t, k) for k in COLS}
            if v["log_LH"] is not None:
                v["share"] = 10**v["log_LH"]/v["s05_L_intrinsic_lsun"]
            row[name] = v
        out.append(row)
    return out


def bloating(rows, until_age):
    """Per period before until_age: radius at the period's start and largest radius in its burst."""
    out, p, on = [], B["period_yr"], B["burst_duration_yr"]
    k = 0
    while k*p < until_age:
        start = at_age(rows, k*p, "log_R")
        burst = [r["log_R"] for r in rows if k*p <= r["star_age"] <= k*p+on]
        if start is not None and burst:
            out.append({"period": k, "mass_msun": at_age(rows, k*p, "star_mass"), "R_start_rsun": 10**start,
                        "R_burst_max_rsun": 10**max(burst)})
        k += 1
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--smooth", type=Path, nargs=3, required=True, metavar=("Q0", "Q_MESH", "Q_DT"))
    ap.add_argument("--bursty", type=Path, nargs=3, required=True, metavar=("B0", "B_MESH", "B_DT"))
    a = ap.parse_args()
    names = ("q0", "q_mesh", "q_dt", "b0", "b_mesh", "b_dt")
    rows = {n: read_history(p/"LOGS"/"history.data") for n, p in zip(names, a.smooth+a.bursty)}
    s = {n: summarize(rows[n], n.startswith("b")) for n in names}
    out = {"plan": "experiments/s03/plan.json", "runs": s, "comparison": decide(s)}
    onsets = [s[n]["onset_age_yr"] for n in ("q0", "b0") if s[n]["onset_age_yr"] is not None]
    ages = sorted(set(range(0, int(min(rows["q0"][-1]["star_age"], rows["b0"][-1]["star_age"]))+1, 5000))
                  | set(onsets))
    out["common_time"] = common_time(rows["q0"], rows["b0"], ages)
    out["bloating_b0"] = bloating(rows["b0"], max(onsets) if onsets else rows["b0"][-1]["star_age"])
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
