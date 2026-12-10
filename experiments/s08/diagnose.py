#!/usr/bin/env python3
"""Read-only diagnosis of a stopped S08 run (plan amendment 2, stage A). Standard library only.

  python3 -m experiments.s08.diagnose RUN_DIR [--zones 73 100]

Prints, as JSON: retries against model, age and mass on the retained branch (MESA's num_retries
is a run total), radius, luminosity and L over the electron-scattering Eddington luminosity at the
same rows, and the cells named by --zones in the run's last profile (mass, radius, T, rho, P).
Information only: it chooses nothing and computes no classifier output.
"""
import argparse
import json
import math
from pathlib import Path

from experiments.s08 import reader

X_H = 0.753                                       # accretion_h1 in every S08 inlist
KAPPA_ES = 0.2 * (1 + X_H)                        # cm^2/g
LEDD_PER_MSUN = 4*math.pi*6.6743e-8*1.98847e33*2.99792458e10/KAPPA_ES/3.828e33


def history_rows(rows, n=20):
    """About n evenly spaced retained rows plus the last, with retries and the Eddington ratio."""
    step = max(1, len(rows)//n)
    pick = rows[::step] + ([rows[-1]] if (len(rows)-1) % step else [])
    out = []
    for r in pick:
        row = {"model": int(r["model_number"]), "age_yr": r["star_age"], "mass_msun": r["star_mass"],
               "num_retries": r.get("num_retries")}
        if "log_L" in r:
            row["log_L"] = r["log_L"]
            row["L_over_LEdd_es"] = 10**r["log_L"] / (LEDD_PER_MSUN*r["star_mass"])
        if "log_R" in r:
            row["log_R"] = r["log_R"]
        out.append(row)
    return out


def retries_by_mass(rows, edges=(1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 10, 20, 50, 100, 1e9)):
    """Retries added inside each mass bin of the retained branch."""
    out, prev = [], None
    for lo, hi in zip(edges, edges[1:]):
        inside = [r for r in rows if lo <= r["star_mass"] < hi and "num_retries" in r]
        if not inside:
            continue
        start = prev if prev is not None else inside[0]["num_retries"]
        out.append({"mass_from": lo, "mass_to": hi, "models": len(inside),
                    "retries": int(inside[-1]["num_retries"] - start)})
        prev = inside[-1]["num_retries"]
    return out


def parse_profile(path):
    """Header values and zone rows of one MESA profile file."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    head = dict(zip(lines[1].split(), lines[2].split()))
    i = next(i for i, l in enumerate(lines) if l.split()[:1] == ["zone"])
    names = lines[i].split()
    rows = [dict(zip(names, map(float, l.split()))) for l in lines[i+1:] if len(l.split()) == len(names)]
    return head, rows


def last_profile(logs):
    """The highest-numbered profile file in LOGS, or None."""
    files = sorted(Path(logs).glob("profile*.data"), key=lambda p: int(p.stem[7:] or 0))
    return files[-1] if files else None


def zones(rows, wanted, keys=("mass", "logR", "logT", "logRho", "logP")):
    out = []
    for z in wanted:
        r = next((r for r in rows if int(r["zone"]) == z), None)
        if r is not None:
            out.append({"zone": z, "of": len(rows), **{k: r[k] for k in keys if k in r}})
    return out


def diagnose(run, wanted=(73, 100)):
    run = Path(run)
    rows, rewinds = reader.retained(reader.parse(run/"LOGS"/"history.data"))
    out = {"run": str(run), "note": "clues only: Newton-iterate messages and a global electron-scattering "
           "Eddington ratio do not prove which layer failed or that the envelope is super-Eddington",
           "rows_retained": len(rows), "rewinds": len(rewinds),
           "last": history_rows(rows[-1:])[0], "history": history_rows(rows),
           "retries_by_mass": retries_by_mass(rows)}
    prof = last_profile(run/"LOGS")
    if prof is not None:
        head, prows = parse_profile(prof)
        out["profile"] = {"file": prof.name, "model": head.get("model_number"), "star_mass": head.get("star_mass"),
                          "zones_numbered_from_surface": len(prows), "zones": zones(prows, wanted)}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--zones", type=int, nargs="*", default=[73, 100])
    a = ap.parse_args()
    print(json.dumps(diagnose(a.run, a.zones), indent=1))


if __name__ == "__main__":
    main()
