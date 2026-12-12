#!/usr/bin/env python3
"""Stage B gate for plan amendment 2's unscored trials (c_slow_t1, _t2, _t3). Standard library only.

  python3 -m experiments.s08.trial RUN_DIR [--prefix ATTEMPT_1_DIR]

Classifier-blind: it reads no S02 share, gamma, pair-mask or sustained column and computes no
verdict (checks.py does, so it is not used on a trial). A trial passes when all of these hold:
  - terminal: it ended at the 20 Msun stop (MESA's star_mass_max_limit; reason 'mesa' in
    LOGS/s08_stop.txt, last retained mass >= 20 Msun), not by a driver stop, and not wall-censored
    by trial.sh's outside clock (exit 124 or 137 in trial.log);
  - wall clock: the extras' own clock under 24 h at the last accepted step;
  - finite: every column used here is finite on every retained row;
  - mass: delivered mass against inflow.dat to 1e-6 relative at every row; no step across an edge;
  - energy: S06's bookkeeping, s05_max_rel_E_err_Ldt <= 1e-3 on every row;
  - central H-1: S06's closure to 1e-3 of the nuclear term, on rows whose cumulative nuclear
    change exceeds 1e-9 Msun; 'unevaluated' (not a failure, not a pass) when no row does.
With --prefix, the trial's retained rows must also reproduce attempt 1's retained rows at every
model number attempt 1 reached (age, mass, step, radius, central T and H-1 where saved) to 1e-10
relative: amendment 2's argument that T1 changes no accepted model before the old cap fired.
"""
import argparse
import json
import math
from pathlib import Path

from experiments.s08 import checks, histories, reader

STOP_MASS = 20.0
WALL_S = 24*3600.0
TOL = 1e-6
PREFIX_TOL = 1e-10
PREFIX_COLS = ("star_age", "star_mass", "log_dt", "log_R", "log_center_T", "center_h1",
               "s05_h1_central_msun", "s05_R_core")
USED = ("star_age", "star_mass", "s05_max_rel_E_err_Ldt", "s05_h1_central_msun", "s05_run_dh1_nuc_msun",
        "s05_run_dh1_mix_msun", "s08_delivered_msun", "s08_wall_s")


def trial_exit(run):
    """The exit code trial.sh recorded last, or None."""
    log = Path(run)/"trial.log"
    ends = [l.split() for l in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []
    ends = [l for l in ends if l[:2] == ["trial", "end"] and "exit" in l]
    return int(ends[-1][ends[-1].index("exit")+1]) if ends else None


CONTROLS = ("atm_option", "atm_T_tau_relation", "atm_T_tau_opacity", "use_superad_reduction", "Pextra_factor",
            "delta_lg_star_mass_limit", "delta_lg_star_mass_hard_limit", "max_number_retries")


def controls(run):
    """The controls amendment 3 asks a trial to report, from the run's inlist_run; 'default' when
    absent (MESA 26.4.1 defaults: atm_option 'T_tau', relation 'Eddington', opacity 'fixed')."""
    path = Path(run)/"inlist_run"
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    found = {}
    for line in text.splitlines():
        line = line.split("!")[0]
        if "=" in line:
            k, v = (x.strip() for x in line.split("=", 1))
            if k in CONTROLS:
                found[k] = v
    return {k: found.get(k, "default") for k in CONTROLS}


def central_h1(rows):
    h0 = rows[0]["s05_h1_central_msun"]
    n0, m0 = rows[0]["s05_run_dh1_nuc_msun"], rows[0]["s05_run_dh1_mix_msun"]
    worst, used = 0.0, 0
    for r in rows:
        nuc, mix = r["s05_run_dh1_nuc_msun"]-n0, r["s05_run_dh1_mix_msun"]-m0
        if abs(nuc) > 1e-9:
            used += 1
            worst = max(worst, abs((r["s05_h1_central_msun"]-h0)-(nuc+mix))/abs(nuc))
    if not used:
        return {"state": "unevaluated", "rows_over_floor": 0}
    return {"state": "pass" if worst <= 1e-3 else "fail", "rows_over_floor": used, "worst": worst}


def prefix(rows, ref_rows):
    """Largest relative difference over attempt 1's retained models, per column."""
    by_model = {int(r["model_number"]): r for r in rows}
    missing = [int(r["model_number"]) for r in ref_rows if int(r["model_number"]) not in by_model]
    worst = {}
    for col in PREFIX_COLS:
        if not all(col in r for r in ref_rows) or not all(col in r for r in rows):
            continue
        d = 0.0
        for a in ref_rows:
            b = by_model.get(int(a["model_number"]))
            if b is not None:
                d = max(d, abs(b[col]-a[col])/max(abs(a[col]), 1e-300))
        worst[col] = d
    ok = not missing and bool(worst) and all(v <= PREFIX_TOL for v in worst.values())
    return {"models_compared": len(ref_rows)-len(missing), "through_model": int(ref_rows[-1]["model_number"]),
            "missing_models": missing[:20], "worst_relative": worst, "tolerance": PREFIX_TOL, "pass": ok}


def check(run, prefix_run=None):
    run = Path(run)
    rows, rewinds = reader.retained(reader.parse(run/"LOGS"/"history.data"))
    last = rows[-1]
    stops_path = run/"LOGS"/"s08_stop.txt"
    stops = stops_path.read_text(encoding="utf-8").splitlines() if stops_path.exists() else []
    reason = stops[-1].split()[0] if stops else None
    ex = trial_exit(run)
    out = {"run": str(run), "rows_retained": len(rows), "rewinds": len(rewinds), "stops": stops,
           "trial_exit": ex, "final_mass_msun": last["star_mass"], "final_age_yr": last["star_age"],
           "final_model": int(last["model_number"]), "retries": last.get("num_retries"),
           "controls": controls(run), "gate": {}}
    g = out["gate"]
    g["wall_censored"] = ex in (124, 137)
    g["terminal"] = (reason == "mesa" and last["star_mass"] >= STOP_MASS*(1-1e-9) and not g["wall_censored"])
    g["wall_under_24h"] = last["s08_wall_s"] < WALL_S
    g["finite"] = all(math.isfinite(r[c]) for r in rows for c in USED if c in r)
    table = histories.load_table(run/"inflow.dat")
    worst = max(abs(r["s08_delivered_msun"]-histories.target(table, r["star_age"]))
                / max(histories.target(table, r["star_age"]), 1e-6) for r in rows)
    out["mass_worst_relative"] = worst
    g["mass"] = worst <= TOL
    cross = checks.edge_crossings(table, rows)
    out["edge_crossings_count"] = len(cross)
    g["no_edge_crossing"] = not cross
    e = max(r["s05_max_rel_E_err_Ldt"] for r in rows)
    out["max_rel_energy_error"] = e
    g["energy"] = e <= 1e-3
    out["central_h1"] = central_h1(rows)
    if prefix_run is not None:
        ref, _ = reader.retained(reader.parse(Path(prefix_run)/"LOGS"/"history.data"))
        out["prefix"] = prefix(rows, ref)
        g["prefix"] = out["prefix"]["pass"]
    out["pass"] = all(g.values()) and out["central_h1"]["state"] != "fail"
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--prefix", help="attempt 1's run directory, for T1's prefix check")
    a = ap.parse_args()
    out = check(a.run, a.prefix)
    print(json.dumps(out, indent=1))
    raise SystemExit(0 if out["pass"] else 1)


if __name__ == "__main__":
    main()
