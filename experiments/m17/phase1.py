"""M17 row 4: the phase 1 record. Verifies the run copies in runs/ against the hashes
taken on yixin (runs/SHA256SUMS), applies the plan's qualification rule to each run,
scores B3's seed terms with run.score unchanged, and writes phase1-results.json.

    python -m experiments.m17.phase1            # write phase1-results.json
    python -m experiments.m17.phase1 --check    # recompute; fail if the committed file differs

The rotation numbers are information. The plan's B2 angular-momentum verdict concerns
the material that reaches the sink in phase 2 (row 5); here the same centrifugal
radius is given for the seed's own material at first confirmed support.
"""
import argparse
import gzip
import hashlib
import json
import os
import sys

import numpy as np

from experiments.m17 import collapse as cl, run

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "phase1-results.json")
LEDGER_LIMIT = 1e-2   # plan known_answer_tests.energy_ledger: every scored run
WARM_START = "y"      # collapse.py: equilibrium solver's warm start, NaN until a shell first enters equilibrium


def verify(base=HERE):
    """Every file in runs/SHA256SUMS: 'ok' when present with that hash (history.json is
    stored gzipped and checked after decompression), 'not copied' when absent. A
    mismatch raises."""
    out = {}
    with open(os.path.join(base, "runs", "SHA256SUMS")) as fh:
        for line in fh:
            digest, path = line.rstrip("\n").split("  ", 1)
            full = os.path.join(base, path)
            if os.path.exists(full):
                with open(full, "rb") as f:
                    data = f.read()
            elif os.path.exists(full+".gz"):
                with gzip.open(full+".gz", "rb") as f:
                    data = f.read()
            else:
                out[path] = "not copied"
                continue
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError(f"{path}: hash differs from runs/SHA256SUMS")
            out[path] = "ok"
    return out


def qualify(result, state, dm_initial):
    """Plan qualification, phase 1: energy ledger within the plan limit, no shell crossing,
    no non-finite state, and the mass budget (no sink in phase 1, so every shell keeps
    its mass). The warm-start array may be NaN only on shells never in equilibrium."""
    bad = [a for a in cl.Collapse._ARRAYS if a != WARM_START
           and not np.all(np.isfinite(np.asarray(getattr(state, a), dtype=float)))]
    y = np.asarray(state.y, dtype=float)
    if np.any(~np.isfinite(y) & np.asarray(state.equilibrium, dtype=bool)):
        bad.append(WARM_START)
    out = dict(ledger_worst=float(result["ledger_worst"]),
               ledger_within_limit=bool(result["ledger_worst"] <= LEDGER_LIMIT),
               non_finite=bad,
               radii_increasing=bool(np.all(np.diff(state.r) > 0)),
               shell_masses_unchanged=bool(np.array_equal(state.dm, dm_initial) and state.sink_mass == 0))
    out["qualifies"] = (out["ledger_within_limit"] and not bad and out["radii_increasing"]
                        and out["shell_masses_unchanged"])
    return out


def rotation(seed, initial):
    """Centrifugal radius j^2 / (G m) of each seed shell, j conserved from the start (plan
    physics.rotation) and m the enclosed mass at the shell centre, against the seed radius.
    Gives the largest over the seed for each v_edge, and the v_edge at which that largest
    equals the seed radius (j scales as v_edge, so the radius as v_edge^2)."""
    k = seed["shells"]
    m_edge = np.r_[0., np.cumsum(initial["dm"])]
    mc = .5*(m_edge[:k]+m_edge[1:k+1])
    out = {}
    for v in run.V_EDGE_KMS:
        j = initial[f"j_{v:g}kms"][:k]
        rc = float(np.max(j*j/(cl.G*mc)))
        out[f"{v:g}"] = dict(max_centrifugal_radius_cm=rc, over_seed_radius=rc/seed["radius_cm"])
    v = max(run.V_EDGE_KMS)
    out["v_edge_kms_at_seed_radius"] = float(v/np.sqrt(out[f"{v:g}"]["over_seed_radius"]))
    return out


def summarize(base=HERE):
    files = verify(base)
    results, runs = [], {}
    for name in sorted(run.RUNS):
        d = os.path.join(base, "runs", name)
        with open(os.path.join(d, "result.json")) as fh:
            r = json.load(fh)
        initial = np.load(os.path.join(d, "initial.npz"))
        state = cl.Collapse.load(os.path.join(d, "final_state.npz"))
        seed = r["seed"]
        row = dict(reason=r["reason"], label="seed" if seed else "no seed by deadline",
                   steps=r["steps"], t_over_tff=r["t_over_tff"], wall_s=r["wall_s"], retries=r["retries"],
                   resumes=r["resumes"], collapse_sha256=r["code"]["collapse.py"], central_at_end=r["central"],
                   qualification=qualify(r, state, initial["dm"]))
        if seed:
            s = seed["entropy_per_gram_over_R"]
            row["seed"] = {key: seed[key] for key in ("mass_msun", "radius_cm", "radius_rsun", "shells", "rho_c",
                                                      "n_c", "T_c", "model_limited_mass_fraction",
                                                      "saha_forced_shells")}
            row["seed"].update(entropy_centre_over_R=s[0], entropy_edge_over_R=s[-1])
            row["rotation_information"] = rotation(seed, initial)
        if row["qualification"]["qualifies"]:
            results.append(r)
        runs[name] = row
    return dict(
        files=dict(ok=sum(v == "ok" for v in files.values()),
                   not_copied=sorted(p for p, v in files.items() if v != "ok")),
        runs=runs,
        b3_seed_terms=run.score(results),
        notes=["B3 seed terms only: the sink-rate windows are scored in phase 2 (row 5).",
               "Only qualified runs enter B3 (plan qualification).",
               "rotation_information is not the B2 verdict, which uses the material reaching the sink in phase 2."])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="recompute and compare with the committed file")
    a = ap.parse_args(argv)
    text = json.dumps(summarize(), indent=1, sort_keys=True)+"\n"
    if a.check:
        with open(RESULTS) as fh:
            same = fh.read() == text
        print("phase1-results.json matches" if same else "phase1-results.json differs")
        sys.exit(0 if same else 1)
    with open(RESULTS, "w") as fh:
        fh.write(text)


if __name__ == "__main__":
    main()
