#!/usr/bin/env python3
"""Where the energy check fails in a run (read-only, standard library only). Amendment 4 follow-up.

  python3 -m experiments.s08.energy RUN_DIR [--bin 0.25]

S06's energy check is s05_max_rel_E_err_Ldt <= 1e-3: the running maximum, over accepted steps, of
|MESA's error_in_energy_conservation| / |L(1) dt|. This reads the retained history and reports:
  - the first model at which that running maximum passes 1e-4, 1e-3 and 1e-2, with its age, mass,
    step and retries so far, and the first models with 1, 10 and 100 retries (where stalling starts);
  - each step's own error, from the change of s05_run_E_err_erg, and its ratio to L dt;
  - per mass bin: steps, retries added, median step, median and largest per-step ratio, the share
    of steps over 1e-3, median |error| per step in erg and median L dt in erg, so a ratio that grows
    because L dt shrinks can be told from an error that grows, and the median share of
    s05_L_other_internal_lsun (MESA's accretion term eps_mdot; no deposited heat on the cold
    boundary) in L;
  - the ten steps with the largest per-step ratio.
It changes no file and computes no verdict.
"""
import argparse
import json
import statistics
from pathlib import Path

from experiments.s08 import reader

LSUN = 3.828e33
SECYER = 3.1556926e7
THRESHOLDS = (1e-4, 1e-3, 1e-2)


def steps(rows):
    """Per accepted step after the first: model, age, mass, dt_yr, retries, per-step error, L dt."""
    out = []
    for a, b in zip(rows, rows[1:]):
        dt_yr = 10**b["log_dt"] if "log_dt" in b else b["star_age"]-a["star_age"]
        ldt = abs(b["s05_L_intrinsic_lsun"]*LSUN*dt_yr*SECYER)
        de = b["s05_run_E_err_erg"]-a["s05_run_E_err_erg"]
        out.append({"model": int(b["model_number"]), "age_yr": b["star_age"], "mass_msun": b["star_mass"],
                    "dt_yr": dt_yr, "retries": b.get("num_retries", 0.0), "err_erg": de, "L_dt_erg": ldt,
                    "ratio": abs(de)/max(ldt, 1e-99), "running_max": b["s05_max_rel_E_err_Ldt"],
                    "other_share": (b["s05_L_other_internal_lsun"]/b["s05_L_intrinsic_lsun"]
                                    if b.get("s05_L_intrinsic_lsun") else None)})
    return out


def where(st, key, value):
    for s in st:
        if s[key] >= value:
            return {k: s[k] for k in ("model", "age_yr", "mass_msun", "dt_yr", "retries", "running_max")}
    return None


def bins(st, width):
    groups = {}
    for s in st:
        groups.setdefault(int(s["mass_msun"]//width), []).append(s)
    out, prev_retries = [], st[0]["retries"] if st else 0.0
    for k in sorted(groups):
        g = groups[k]
        r = [s["ratio"] for s in g]
        shares = [s["other_share"] for s in g if s["other_share"] is not None]
        out.append({"mass_from": round(k*width, 6), "steps": len(g), "retries_added": g[-1]["retries"]-prev_retries,
                    "median_dt_yr": statistics.median(s["dt_yr"] for s in g),
                    "median_ratio": statistics.median(r), "max_ratio": max(r),
                    "share_over_1e-3": sum(x > 1e-3 for x in r)/len(r),
                    "median_abs_err_erg": statistics.median(abs(s["err_erg"]) for s in g),
                    "median_L_dt_erg": statistics.median(s["L_dt_erg"] for s in g),
                    "median_other_share_of_L": statistics.median(shares) if shares else None})
        prev_retries = g[-1]["retries"]
    return out


def energy(run, width=0.25):
    rows, rewinds = reader.retained(reader.parse(Path(run)/"LOGS"/"history.data"))
    st = steps(rows)
    return {"run": str(run), "rows_retained": len(rows), "rewinds": len(rewinds),
            "final": {"model": int(rows[-1]["model_number"]), "mass_msun": rows[-1]["star_mass"],
                      "age_yr": rows[-1]["star_age"], "running_max": rows[-1]["s05_max_rel_E_err_Ldt"]},
            "running_max_first_over": {f"{t:g}": where(st, "running_max", t) for t in THRESHOLDS},
            "retries_first_reach": {str(n): where(st, "retries", n) for n in (1, 10, 100)},
            "by_mass": bins(st, width),
            "largest_steps": sorted(st, key=lambda s: -s["ratio"])[:10]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--bin", type=float, default=0.25, help="mass bin width, Msun")
    a = ap.parse_args()
    print(json.dumps(energy(a.run, a.bin), indent=1))


if __name__ == "__main__":
    main()
