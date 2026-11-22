"""Archive the M13 paired controls and their time-resolved trajectories."""
from __future__ import annotations
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path

from experiments.m13 import cases, dynamics, diagnostics

PRIMARY = dict(rtol=1e-9, samples_per_segment=241, max_step_myr=.08)
ROBUSTNESS = dict(rtol=1e-7, samples_per_segment=121, max_step_myr=.16)


def execute(numerics=PRIMARY, *, selected=None):
    summaries, histories = [], {}
    for case in cases.registry():
        if selected is not None and case.name not in selected:
            continue
        cfg = dynamics.Config(**(case.options | numerics))
        solution = dynamics.evolve(cfg)
        endpoint = diagnostics.assess(solution)
        summaries.append(dict(name=case.name, reference=case.reference, purpose=case.purpose,
                              config=solution["config"], dynamics=solution["summary"],
                              outcome=endpoint))
        histories[case.name] = solution["history"]
    return summaries, histories


def make_archive(out: Path, *, csv_out: Path, histories_out: Path):
    summaries, histories = execute()
    reference, _ = execute(ROBUSTNESS)
    comparisons = []
    for a, b in zip(summaries, reference, strict=True):
        assert a["name"] == b["name"]
        c, v = a["outcome"], b["outcome"]
        comparisons.append(dict(name=a["name"], same_label=c["label"] == v["label"],
                                primary=c["label"], alternate=v["label"],
                                delta_last_radius_pc=abs(a["dynamics"]["final_radius_pc"]-
                                                         b["dynamics"]["final_radius_pc"]),
                                delta_last_elapsed_myr=abs(a["dynamics"]["elapsed_myr"]-
                                                           b["dynamics"]["elapsed_myr"])))
    packed = gzip.compress(json.dumps(histories, sort_keys=True, separators=(",", ":"),
                                      allow_nan=False).encode(), mtime=0)
    histories_out.write_bytes(packed)
    out.write_text(json.dumps(dict(model="M13 homologous, one-zone spherical core; imposed feeding/confinement",
                                   numerics=PRIMARY, alternate_numerics=ROBUSTNESS,
                                   numerical_comparison=comparisons, cases=summaries,
                                   history_sha256=hashlib.sha256(packed).hexdigest()),
                              indent=2, sort_keys=True, allow_nan=False)+"\n")
    with csv_out.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("case", "reference", "endpoint", "purpose"))
        writer.writerows((a["name"], a["reference"], a["outcome"]["label"], a["purpose"])
                         for a in summaries)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--csv", type=Path, required=True)
    p.add_argument("--histories", type=Path, required=True)
    args = p.parse_args()
    make_archive(args.out, csv_out=args.csv, histories_out=args.histories)


if __name__ == "__main__":
    main()
