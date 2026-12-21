"""Reproduce the conditional contrasts in rule-s-cooling.md using Paper I records."""
import argparse
import csv
import json
import sys
from math import exp, isclose, log
from pathlib import Path
from statistics import mean

from cooling_rule import transfer

DEFAULT = Path(__file__).resolve().parents[2] / "01-h2-chemistry/reproducibility/residence/base"


def pairs(base, profile, speed, axis, solver):
    for z in (20, 30):
        data = json.loads((base / f"{profile}-{z}-{speed}-1.json").read_text())
        if (data["profile"], data["start_z"], data["speed"], data["level"]) != (
                profile, z, speed, 1):
            raise ValueError("wrong input")
        for i in range(3):
            keys = (f"0/{i}", f"2/{i}") if axis == "x" else (f"{i}/0", f"{i}/2")
            lo, hi = [data["cells"][k][solver] for k in keys]
            for row in (lo, hi):
                # Paper I also stores a clipped exposure on censored rows.
                # Only a resolved single spell lasting to the end is usable here.
                if (row["entry_myr"] is None or
                        row["spells"] != [[row["entry_myr"], data["end_myr"]]] or
                        not isclose(row["exposure"], log(row["entry_n"] / 100) / speed,
                                    abs_tol=1e-8)):
                    raise ValueError("unresolved or nonpersistent E1")
            yield lo, hi, data["dense_myr"], data["end_myr"]


def profile_rows(base, profile):
    for speed in (1, 3):
        end = log(10) / speed
        for axis in ("x", "f"):
            for solver in ("coupled", "one", "two"):
                sample = list(pairs(base, profile, speed, axis, solver))
                for ready in (0.0, 0.30, 0.40):
                    for rate in (0.0, 0.25, 1.0, 4.0):
                        # Time in Myr since start for d ln n/dt = speed/t_ff.
                        # Use the observed 100-to-1000 duration.
                        def release_myr(row, dense, stop):
                            u = max(row["exposure"], ready)
                            if not ready or u == row["exposure"]:
                                return row["entry_myr"]
                            return dense + (stop - dense) * (1 - exp(-speed*u/2)) / (1 - 10**-0.5)

                        diffs, lags, low, high = [], [], [], []
                        for lo, hi, dense, stop in sample:
                            probs = [transfer(r["exposure"], ready, end, rate, 1.0)
                                     for r in (lo, hi)]
                            if None in probs:
                                raise ValueError("uncovered release")
                            low.append(probs[0])
                            high.append(probs[1])
                            diffs.append(probs[1] - probs[0])
                            lags.append(release_myr(lo, dense, stop) - release_myr(hi, dense, stop))
                        yield (profile, speed, axis, solver, ready, rate, len(sample),
                               *[format(mean(v), ".10g") for v in (low, high, diffs, lags)])


def rows(base):
    for profile in ("upstream", "narrow"):
        yield from profile_rows(base, profile)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path, nargs="?", default=DEFAULT)
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(("profile", "alpha", "axis", "solver", "B", "lambda", "pairs",
                  "low_q1", "high_q1", "delta_q1", "advance_Myr"))
    out.writerows(rows(parser.parse_args().base))
