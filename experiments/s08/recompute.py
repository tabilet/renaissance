#!/usr/bin/env python3
"""Independent recomputation of S02's verdicts on an S08 history (plan.json checks.recomputation).
Standard library only. It imports neither S02's classify.py nor S06's score.py nor S08's
reader, online code or driver; it reads S02's plan.json for the thresholds only.

  python -m experiments.s08.recompute RUN_DIR      # nine-pair verdicts as JSON

The retained branch is found by scanning the file backwards and keeping a row only when its
model number is below every row kept so far, which is the branch MESA continued; this differs
in method from reader.py's forward scan on purpose.
"""
import argparse
import json
from pathlib import Path

S02 = json.loads((Path(__file__).resolve().parent.parent/"s02"/"plan.json").read_text(encoding="utf-8"))
RULE, K = S02["rule"], S02["constants"]


def branch(path):
    text = Path(path).read_text(encoding="utf-8").splitlines()
    i = next(n for n, l in enumerate(text) if l.split() and l.split()[0] == "model_number")
    cols = text[i].split()
    rows = [l.split() for l in text[i+1:]]
    rows = [{c: float(v) for c, v in zip(cols, r)} for r in rows if len(r) == len(cols)]
    kept, low = [], float("inf")
    for r in reversed(rows):
        if r["model_number"] < low:
            kept.append(r)
            low = r["model_number"]
    kept.reverse()
    return kept


def tests(rows):
    """Per row (share, gamma, fuel): S02 plan rule.quantities, computed afresh. Each product
    and quotient is taken in the order S02's classify.py takes it, so that a value lying
    exactly on a threshold falls on the same side in both."""
    lsun_per_msun_yr = K["Q_H_erg_per_g"]*K["Msun_g"]/K["yr_s"]/K["Lsun_erg_s"]
    first = rows[0]["s05_h1_central_msun"]
    out = []
    for r in rows:
        l_h = 10.0**r["log_LH"]
        p_c = max(0.0, -r["s05_dh1_nuc_rate_msun_yr"])*lsun_per_msun_yr
        g = (p_c/K["central_region_msun"])/(l_h/r["star_mass"]) if l_h > 0 else 0.0
        out.append((l_h/r["s05_L_intrinsic_lsun"], g, (first-r["s05_h1_central_msun"])/first))
    return out


def books(rows):
    """S06's two bookkeeping checks, written out again: per-step energy error and the central
    H-1 change against the run's own nuclear plus mixing integrals, both <= 1e-3."""
    e_ok = max(r["s05_max_rel_E_err_Ldt"] for r in rows) <= 1e-3
    a = rows[0]
    worst = 0.0
    for r in rows:
        nuc = r["s05_run_dh1_nuc_msun"]-a["s05_run_dh1_nuc_msun"]
        mix = r["s05_run_dh1_mix_msun"]-a["s05_run_dh1_mix_msun"]
        if abs(nuc) > 1e-9:
            obs = r["s05_h1_central_msun"]-a["s05_h1_central_msun"]
            worst = max(worst, abs(obs-nuc-mix)/abs(nuc))
    return e_ok and worst <= 1e-3


def pair(rows, ev, f, k):
    """Verdict for one (share cut, thermal times) pair."""
    last_tag, n = "none", len(rows)
    i = 0
    while i < n:
        if not (ev[i][0] >= f and ev[i][1] >= RULE["gamma_min"]):
            i += 1
            continue
        start, tau, j = i, 0.0, i
        while True:
            if tau >= k and ev[j][2] >= RULE["fuel_min"]:
                c = j
                span = rows[c]["star_age"]-rows[start]["star_age"]
                widest = max((rows[m+1]["star_age"]-rows[m]["star_age"] for m in range(start, c)), default=0.0)
                q = []
                if c-start+1 < RULE["sampling"]["min_rows"] or widest > RULE["sampling"]["max_step_fraction"]*span:
                    q.append("sampling-limited")
                if not books(rows[:c+1]):
                    q.append("model-limited")
                return {"verdict": "sustained", "onset_mass_msun": rows[start]["star_mass"],
                        "confirm_mass_msun": rows[c]["star_mass"], "qualifiers": q}
            if j+1 >= n or not (ev[j+1][0] >= f and ev[j+1][1] >= RULE["gamma_min"]):
                break
            # same floating-point order as S02's trapezoid, so exact ties at a threshold agree
            tau += 0.5*(rows[j+1]["star_age"]-rows[j]["star_age"])*(1/rows[j]["s05_t_kh_yr"]+1/rows[j+1]["s05_t_kh_yr"])
            j += 1
        last_tag = "deadline-limited" if j == n-1 else "transient"
        i = j+1
    return {"verdict": last_tag}


def recompute(rows):
    ev = tests(rows)
    return {f"{f}/{k}": pair(rows, ev, f, k)
            for f in RULE["sensitivity"]["share_min"] for k in RULE["sensitivity"]["thermal_times"]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", type=Path)
    a = ap.parse_args()
    rows = branch(a.run/"LOGS"/"history.data")
    print(json.dumps({"rows": len(rows), "grid": recompute(rows)}, indent=1))


if __name__ == "__main__":
    main()
