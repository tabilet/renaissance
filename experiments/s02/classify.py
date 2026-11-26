#!/usr/bin/env python3
"""Classify sustained central hydrogen burning on one MESA history, by the frozen
plan.json. Standard library only.

  classify.py RUN_DIR            baseline verdict, sensitivity grid, published marks
                                 and the evidence at onset, as JSON

Reads RUN_DIR/LOGS/history.data written by the S06 run extras. A verdict is
'sustained', 'transient', 'deadline-limited', 'none' or 'model-limited'. Masses
are those of saved rows (S06 saves every model); published marks interpolate a
bracketed crossing, as S06 does.
"""
import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN = json.loads((HERE/"plan.json").read_text(encoding="utf-8"))
sys.path.insert(0, str(HERE.parent/"s06"))
from score import read_history, bookkeeping, marks as s06_marks  # noqa: E402

R = PLAN["rule"]
C = PLAN["constants"]
REQUIRED = ("star_age", "star_mass", "log_LH", "s05_L_intrinsic_lsun", "s05_dh1_nuc_rate_msun_yr",
            "s05_h1_central_msun", "s05_t_kh_yr")


def evidence(rows):
    """Per row: share, central concentration and fuel used, as plan.json defines them."""
    h0 = rows[0]["s05_h1_central_msun"]
    q = C["Q_H_erg_per_g"]*C["Msun_g"]/C["yr_s"]/C["Lsun_erg_s"]   # Lsun per (Msun/yr)
    out = []
    for r in rows:
        lh = 10**r["log_LH"]
        pc = max(0.0, -r["s05_dh1_nuc_rate_msun_yr"])*q
        gamma = (pc/C["central_region_msun"])/(lh/r["star_mass"]) if lh > 0 else 0.0
        out.append({"share": lh/r["s05_L_intrinsic_lsun"], "gamma": gamma,
                    "fuel": (h0-r["s05_h1_central_msun"])/h0, "P_c_lsun": pc, "L_H_lsun": lh})
    return out


def episodes(rows, ev, f, k):
    """Maximal runs of rows with share >= f and gamma >= gamma_min, each tagged."""
    n, out, i = len(rows), [], 0
    ok = [e["share"] >= f and e["gamma"] >= R["gamma_min"] for e in ev]
    while i < n:
        if not ok[i]:
            i += 1
            continue
        j, tau, confirm = i, 0.0, None
        while j < n and ok[j]:
            if j > i:
                dt = rows[j]["star_age"]-rows[j-1]["star_age"]
                tau += 0.5*dt*(1/rows[j-1]["s05_t_kh_yr"]+1/rows[j]["s05_t_kh_yr"])
            if confirm is None and tau >= k and ev[j]["fuel"] >= R["fuel_min"]:
                confirm = (j, tau)
            j += 1
        end = j-1
        tag = "sustained" if confirm else ("deadline-limited" if end == n-1 else "transient")
        e = {"tag": tag, "start_row": i, "end_row": end, "start_mass_msun": rows[i]["star_mass"],
             "end_mass_msun": rows[end]["star_mass"], "start_age_yr": rows[i]["star_age"],
             "thermal_times": tau, "qualifiers": []}
        if confirm:
            c = confirm[0]
            e.update(confirm_row=c, confirm_mass_msun=rows[c]["star_mass"], confirm_age_yr=rows[c]["star_age"])
            span = rows[c]["star_age"]-rows[i]["star_age"]
            steps = [rows[m+1]["star_age"]-rows[m]["star_age"] for m in range(i, c)]
            if c-i+1 < R["sampling"]["min_rows"] or (steps and max(steps) > R["sampling"]["max_step_fraction"]*span):
                e["qualifiers"].append("sampling-limited")
            b = bookkeeping(rows[:c+1])
            if not (b["energy_pass"] and b["central_h1_pass"]):
                e["qualifiers"].append("model-limited")
        out.append(e)
        i = j
    return out


def verdict(rows, f, k):
    missing = [c for c in REQUIRED if c not in rows[0]]
    if missing:
        return {"verdict": "model-limited", "missing_columns": missing, "episodes": []}
    ev = evidence(rows)
    eps = episodes(rows, ev, f, k)
    first = next((e for e in eps if e["tag"] == "sustained"), None)
    v = first["tag"] if first else (eps[-1]["tag"] if eps else "none")
    res = {"verdict": v, "share_min": f, "thermal_times": k, "episodes": eps}
    if first:
        res.update(onset_mass_msun=first["start_mass_msun"], confirm_mass_msun=first["confirm_mass_msun"],
                   qualifiers=first["qualifiers"])
    return res


def crossing(rows, g, stays=False):
    """Mass at the first bracketed crossing of g from < 0 to >= 0; with stays, the
    crossing after which g stays >= 0 to the last row."""
    vals = [g(r) for r in rows]
    if None in vals:
        return None
    idx = [i for i in range(1, len(rows)) if vals[i-1] < 0 <= vals[i]]
    if stays:
        idx = [i for i in idx if all(v >= 0 for v in vals[i:])]
    if not idx:
        return None
    i = idx[0]
    w = -vals[i-1]/(vals[i]-vals[i-1])
    return rows[i-1]["star_mass"]+w*(rows[i]["star_mass"]-rows[i-1]["star_mass"])


def published(rows):
    """Published marks as plan.json words them, at all masses (no 20 Msun floor)."""
    x0 = rows[0]["center_h1"]
    tacc = lambda r: r["star_mass"]/10**r["log_abs_mdot"] if r["log_abs_mdot"] > -50 else None
    out = {
        "share_0.8_stays": crossing(rows, lambda r: 10**r["log_LH"]/r["s05_L_intrinsic_lsun"]-0.8, stays=True),
        "share_nuc_1.0": crossing(rows, lambda r: r["s05_L_nuclear_net_lsun"]/r["s05_L_intrinsic_lsun"]-1.0),
        "fuel_relative_1e-3": crossing(rows, lambda r: 0.999*x0-r["center_h1"], stays=True),
        "fuel_absolute_1e-3": crossing(rows, lambda r: (x0-0.001)-r["center_h1"], stays=True),
        "cno_over_pp": crossing(rows, lambda r: r["cno"]-r["pp"]),
        "tkh_eq_tacc": crossing(rows, lambda r: None if tacc(r) is None else tacc(r)-r["s05_t_kh_yr"]),
    }
    # Joining proxy: the radius turning point (minimum of log_R) after t_KH = t_acc,
    # or after the largest radius when that mark is missing; none if the minimum is
    # the last row (still contracting).
    start = max(range(len(rows)), key=lambda i: rows[i]["log_R"])
    if out["tkh_eq_tacc"] is not None:
        start = next(i for i, r in enumerate(rows) if r["star_mass"] >= out["tkh_eq_tacc"])
    tail = range(start, len(rows))
    m = min(tail, key=lambda i: rows[i]["log_R"])
    out["joining_radius_turn"] = None if m == len(rows)-1 else rows[m]["star_mass"]
    return out


def at_onset(rows, i):
    r = rows[i]
    keys = ("star_mass", "star_age", "s05_L_intrinsic_lsun", "s05_L_nuclear_net_lsun", "s05_L_gravothermal_lsun",
            "s05_L_other_internal_lsun", "s05_L_shock_scale_lsun", "pp", "cno", "tri_alpha", "center_h1",
            "center_c12", "center_o16", "log_cntr_T", "s05_t_kh_yr", "log_R", "s05_R_core", "mass_conv_core")
    return {key: r.get(key) for key in keys}


def classify(rows):
    base = verdict(rows, R["share_min"], R["thermal_times"])
    grid = {f"{f}/{k}": {key: v for key, v in verdict(rows, f, k).items() if key != "episodes"}
            for f in R["sensitivity"]["share_min"] for k in R["sensitivity"]["thermal_times"]}
    out = {"plan": "experiments/s02/plan.json", "baseline": base, "grid": grid, "published_marks_msun": published(rows),
           "s06_marks_msun": s06_marks(rows), "rows": len(rows), "final_mass_msun": rows[-1]["star_mass"],
           "final_age_yr": rows[-1]["star_age"]}
    if base["verdict"] == "sustained":
        e = next(e for e in base["episodes"] if e["tag"] == "sustained")
        out["evidence_at_onset"] = at_onset(rows, e["start_row"])
        out["evidence_at_confirm"] = at_onset(rows, e["confirm_row"])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", type=Path)
    a = ap.parse_args()
    print(json.dumps(classify(read_history(a.run/"LOGS"/"history.data")), indent=1, default=float))


if __name__ == "__main__":
    main()
