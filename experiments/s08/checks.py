#!/usr/bin/env python3
"""S08 driver checks on one MESA run directory (plan.json checks, boundaries.hot, history_reader).
Standard library only.

  python3 -m experiments.s08.checks RUN_DIR            # all checks as JSON; exit 1 on a failure
  python3 -m experiments.s08.checks RUN_DIR --smoke    # also require the driver check's restart

On the retained branch (reader.py): delivered mass against the run's inflow.dat at every row
(1e-6 relative); no step crossing a table edge; the hot boundary's heating integral against
the G M Mdot / R it used (1e-6); the run's online follow-through mask against an independent
recomputation of S02's nine pairs (recompute.py); and the stops the extras recorded.
"""
import argparse
import json
import sys
from pathlib import Path

from experiments.s08 import histories, online, reader, recompute

TOL = 1e-6


def edge_crossings(table, rows):
    """Table edges strictly inside a step (a step that did not end on the edge)."""
    edges = [t for t, _ in table[1:]]
    out, j = [], 0
    for a, b in zip(rows, rows[1:]):
        while j < len(edges) and edges[j] <= a["star_age"]*(1+1e-9):
            j += 1
        if j < len(edges) and edges[j] < b["star_age"]*(1-1e-9):
            out.append({"edge_yr": edges[j], "from_model": int(a["model_number"]), "to_model": int(b["model_number"])})
    return out


def check(run):
    run = Path(run)
    raw = reader.parse(run/"LOGS"/"history.data")
    rows, rewinds = reader.retained(raw)
    out = {"run": str(run), "rows_written": len(raw), "rows_retained": len(rows), "rewinds": rewinds,
           "final_mass_msun": rows[-1]["star_mass"], "final_age_yr": rows[-1]["star_age"], "failures": []}
    if (run/"inflow.dat").exists():
        table = histories.load_table(run/"inflow.dat")
        worst = max(abs(r["s08_delivered_msun"]-histories.target(table, r["star_age"]))
                    / max(histories.target(table, r["star_age"]), 1e-6) for r in rows)
        col = max(abs(r["s08_target_msun"]-histories.target(table, r["star_age"]))
                  / max(histories.target(table, r["star_age"]), 1e-6) for r in rows)
        cross = edge_crossings(table, rows)
        out["mass"] = {"worst_relative": worst, "target_column_worst_relative": col, "pass": worst <= TOL}
        out["edge_crossings"] = cross[:20]
        out["edge_crossings_count"] = len(cross)
        out["edges_reached"] = sum(1 for t, _ in table[1:] if t <= rows[-1]["star_age"]*(1+1e-9))
        if worst > TOL:
            out["failures"].append("mass")
        if cross:
            out["failures"].append("edge_crossing")
    hot = [r for r in rows if r["s08_L_acc_used_lsun"] > 0]
    if hot:
        heat = max(abs(r["s08_L_heat_lsun"]/r["s08_L_acc_used_lsun"]-1) for r in hot)
        end = max(abs(r["s08_L_acc_used_lsun"]/r["s05_L_shock_scale_lsun"]-1) for r in hot)
        out["heat"] = {"rows": len(hot), "integral_worst_relative": heat, "pass": heat <= TOL,
                       "used_vs_end_of_step_worst_relative": end}
        if heat > TOL:
            out["failures"].append("heat_integral")
    masks = [int(r["s08_pairs_mask"]) for r in rows]
    if any(b & a != a for a, b in zip(masks, masks[1:])):
        out["failures"].append("mask_not_monotone")
    rec = recompute.recompute(rows)
    offline = sum(1 << i for i, (f, k) in enumerate(online.PAIRS) if rec[f"{f}/{k}"]["verdict"] == "sustained")
    out["follow_through"] = {"online_mask": masks[-1], "offline_mask": offline, "agree": masks[-1] == offline,
                             "offline": {key: v["verdict"] for key, v in rec.items()}}
    if masks[-1] != offline:
        out["failures"].append("online_offline_disagree")
    stops = run/"LOGS"/"s08_stop.txt"
    out["stops"] = stops.read_text(encoding="utf-8").splitlines() if stops.exists() else []
    out["pass"] = not out["failures"]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", type=Path)
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    out = check(a.run)
    if a.smoke:
        if not out["rewinds"]:
            out["failures"].append("smoke_without_restart")
        if len(out["stops"]) < 2:
            out["failures"].append("smoke_stop_lines")
        if "heat" not in out or not out.get("edges_reached"):
            out["failures"].append("smoke_did_not_exercise_heat_or_edges")
        out["pass"] = not out["failures"]
    print(json.dumps(out, indent=1))
    sys.exit(0 if out["pass"] else 1)


if __name__ == "__main__":
    main()
