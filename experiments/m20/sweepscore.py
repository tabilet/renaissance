"""M20 sweep scorer (sweep-plan.json labels, convergence_subset, sensitivity_subset, map).

    python -m experiments.m20.sweepscore score --runs DIR [--write experiments/m20/sweep-score.json]

Validates every record before scoring (SHA256SUMS beside the run directories, each run's plan
hash, name, spec and code identity, and the files it must hold; sweep amendment 4 admits the
code identity before it as well as today's), as recheck amendment 1 did,
and exits 2 without scoring when any record is invalid. Labels follow the plan's order; a run
that ends at a deadline without a seed is labelled 'no seed by deadline' and never
'resolution-limited' (FND-04). Row 5 recomputes the labels independently from the saved states.
"""
import argparse
import hashlib
import json
import os
import sys

import numpy as np

from experiments.m20 import sweep as sw

FILES = ("result.json", "history.json", "final_state.npz", "tracker.pkl")
SEED_FILE = "seed_state.npz"
CONVERGENCE = .2            # plan convergence_subset.rule
SENSITIVITY = .1            # plan sensitivity_subset.rule
MODEL_LIMITED = .1          # plan labels.model_limited
SINK_TIMES_YR = (10., 100., 1000.)
YEAR = sw.YEAR
MSUN = sw.MSUN
DEADLINES = ("deadline_time", "deadline_steps", "deadline_wall")


# --- validation ---------------------------------------------------------------------------
def _sums(runs_dir):
    path = os.path.join(runs_dir, "SHA256SUMS")
    if not os.path.exists(path):
        return None
    out = {}
    with open(path) as fh:
        for line in fh:
            digest, rel = line.rstrip("\n").split("  ", 1)
            out[rel] = digest
    return out


def validate(runs_dir, runs=None):
    """Problems with the records, empty when every run is valid."""
    runs = sw.RUNS if runs is None else runs
    sums = _sums(runs_dir)
    if sums is None:
        return ["no SHA256SUMS beside the run directories"]
    plan = sw.plan_hash()
    codes = (sw.code_hashes(), sw.prior_code_hashes())     # sweep amendment 4
    problems = []
    for name, spec in runs.items():
        d = os.path.join(runs_dir, name)
        try:
            with open(os.path.join(d, "result.json")) as fh:
                r = json.load(fh)
        except (OSError, ValueError) as exc:
            problems.append(f"{name}: no readable result.json ({exc.__class__.__name__})")
            continue
        need = FILES+((SEED_FILE,) if r.get("seed") is not None else ())
        for f in need:
            rel = f"{name}/{f}"
            p = os.path.join(d, f)
            if not os.path.exists(p):
                problems.append(f"{name}: {f} missing")
            elif sums.get(rel) != sw.sha256(p):
                problems.append(f"{name}: {f} does not match SHA256SUMS")
        if r.get("plan_sha256") != plan:
            problems.append(f"{name}: result from another plan")
        if r.get("run") != name or r.get("spec") != spec:
            problems.append(f"{name}: result does not match the run's name and spec")
        if r.get("code") not in codes:
            problems.append(f"{name}: result from other code")
    return problems


# --- per-run summaries --------------------------------------------------------------------
def sink_mass_at(r, history, t_yr):
    """Sink mass (Msun) t_yr after sink creation, linear in the saved rows; None past the end."""
    rows = history.get("inflow") or []
    if r.get("inflow") is None or not rows:
        return None
    t = np.array([row["t_since_sink"] for row in rows])
    m = np.array([row["sink_mass"] for row in rows])
    x = t_yr*YEAR
    if x > t[-1]:
        return None
    return float(np.interp(x, t, m)/MSUN)


def summary(name, r, history):
    s = r.get("seed")
    inflow = r.get("inflow")
    out = dict(run=name, seed_reason=r["seed_reason"], seed_qualifies=bool(r["seed_qualifies"]),
               resumes=r["resumes"], T_retries=r.get("T_retries"))
    if s is not None:
        out.update(mass_msun=s["mass_msun"], radius_cm=s["radius_cm"], rho_c=s["rho_c"], T_c=s["T_c"],
                   support_time_s=s["support_time_s"], m19_fraction=s["model_limited_mass_fraction"],
                   m20_fraction=s["m20_rule"]["model_limited_mass_fraction"])
    if inflow is not None:
        out["inflow"] = dict(reason=inflow["reason"], qualifies=bool(inflow["qualifies"]),
                             sink_mass_msun=inflow["sink_mass_msun"], supply_end_s=inflow["supply_end_s"],
                             supply_end_lower_bound_s=inflow["supply_end_lower_bound_s"],
                             sink_mass_at_yr={f"{t:g}": sink_mass_at(r, history, t) for t in SINK_TIMES_YR})
    return out


def _has_seed(s):
    return s is not None and s["seed_qualifies"] and s["seed_reason"] == "confirmed_support"


def _rel(x, ref):
    return abs(x-ref)/abs(ref)


def convergence(point, S):
    """Plan convergence_subset.rule for one point: N = 3,072 against 2,048, 1,024 beside."""
    mid, hi, lo = S.get(point), S.get(f"{point}_3072"), S.get(f"{point}_1024")
    out = dict(evaluable=_has_seed(mid) and _has_seed(hi), tolerance=CONVERGENCE)
    if out["evaluable"]:
        out.update(mass=_rel(hi["mass_msun"], mid["mass_msun"]), radius=_rel(hi["radius_cm"], mid["radius_cm"]))
        out["within"] = out["mass"] <= CONVERGENCE and out["radius"] <= CONVERGENCE
    if _has_seed(mid) and _has_seed(lo):
        out["n1024"] = dict(mass=_rel(lo["mass_msun"], mid["mass_msun"]), radius=_rel(lo["radius_cm"], mid["radius_cm"]))
    inflow = {}
    a, b = (mid or {}).get("inflow"), (hi or {}).get("inflow")
    if a and b and a["qualifies"] and b["qualifies"]:
        for t in SINK_TIMES_YR:
            x, y = a["sink_mass_at_yr"][f"{t:g}"], b["sink_mass_at_yr"][f"{t:g}"]
            inflow[f"sink_mass_{t:g}yr"] = None if x is None or y is None or x == 0 else _rel(y, x)
        x, y = a["supply_end_s"], b["supply_end_s"]
        inflow["supply_end"] = None if x is None or y is None else _rel(y, x)
        done = [v for v in inflow.values() if v is not None]
        inflow["within"] = bool(done) and all(v <= CONVERGENCE for v in done)
        inflow["compared"] = len(done)
    out["inflow"] = inflow or None
    return out


def sensitivity(point, S):
    """Plan sensitivity_subset.rule for one point."""
    ref = S.get(point)
    out = dict(tolerance=SENSITIVITY, by_run={})
    for tag in ("x0", "x10"):
        s = S.get(f"{point}_{tag}")
        d = dict(evaluable=_has_seed(ref) and _has_seed(s))
        if d["evaluable"]:
            d.update(mass=_rel(s["mass_msun"], ref["mass_msun"]), radius=_rel(s["radius_cm"], ref["radius_cm"]))
            d["within"] = d["mass"] <= SENSITIVITY and d["radius"] <= SENSITIVITY
        else:
            d["within"] = False
        out["by_run"][tag] = d
    out["passes"] = all(d["within"] for d in out["by_run"].values())
    return out


def label(point, S, conv=None):
    """The plan's label for a point and its qualifiers; None while its run is unqualified."""
    s = S.get(point)
    q = []
    if s is None or not s["seed_qualifies"]:
        return None, ["unqualified: scored quantities not reported"]
    if s["seed_reason"] in DEADLINES:
        return "no seed by deadline", ["censored at " + s["seed_reason"]]
    if s["seed_reason"] != "confirmed_support":
        return None, [f"ended {s['seed_reason']}"]
    if s["m19_fraction"] > MODEL_LIMITED and s["m20_fraction"] <= MODEL_LIMITED:
        q.append("waiver-dependent")
    if s["m20_fraction"] > MODEL_LIMITED:
        return "model-limited", q
    if point in sw.CONVERGENCE_POINTS:
        if conv is None or not conv["evaluable"]:
            q.append("convergence not evaluable")
        elif not conv["within"]:
            return "resolution-limited", q
    else:
        q.append("resolution checked on the subset only")
    inflow = s.get("inflow")
    if inflow is None or not inflow["qualifies"]:
        q.append("inflow unqualified")
    elif inflow["supply_end_s"] is None:
        q.append("supply end censored (lower bound)")
    if conv is not None and conv.get("inflow") is not None and not conv["inflow"]["within"]:
        q.append("inflow not converged")
    return "seed", q


def control_check(S, H):
    """FND-05: base_control against base on their shared seed history rows."""
    a, b = H.get("base"), H.get("base_control")
    if a is None or b is None:
        return None
    rows_a = {row["steps"]: row for row in a["seed"]}
    shared = [(rows_a[row["steps"]], row) for row in b["seed"] if row["steps"] in rows_a]
    worst = {}
    for f in ("t", "n_c", "T_c", "x2_c", "xe_c"):
        d = [abs(x[f]-y[f])/max(abs(x[f]), abs(y[f]), 1e-300) for x, y in shared]
        worst[f] = max(d) if d else None
    sa, sb = S.get("base"), S.get("base_control")
    seed = None
    if _has_seed(sa) and _has_seed(sb):
        seed = dict(mass=_rel(sb["mass_msun"], sa["mass_msun"]), radius=_rel(sb["radius_cm"], sa["radius_cm"]))
    return dict(shared_rows=len(shared), worst_relative=worst, seed=seed,
                same_machine=sw.RUNS["base"]["machine"] == sw.RUNS["base_control"]["machine"])


def score_records(results, histories):
    S = {name: summary(name, r, histories[name]) for name, r in results.items()}
    conv = {p: convergence(p, S) for p in sw.CONVERGENCE_POINTS}
    sens = {p: sensitivity(p, S) for p in sw.SENSITIVITY_POINTS}
    points = {}
    for p, d in sw.POINTS.items():
        lab, q = label(p, S, conv.get(p))
        points[p] = dict(label=lab, qualifiers=q, cloud=d["cloud"], setting=d["setting"], halo=d["halo"],
                         record=S.get(p))
    return dict(plan_sha256=sw.plan_hash(), points=points, convergence=conv, sensitivity=sens,
                control=control_check(S, histories), runs=S,
                thresholds=dict(model_limited=MODEL_LIMITED, convergence=CONVERGENCE, sensitivity=SENSITIVITY))


def score(runs_dir):
    problems = validate(runs_dir)
    if problems:
        return dict(valid=False, problems=problems)
    results, histories = {}, {}
    for name in sw.RUNS:
        with open(os.path.join(runs_dir, name, "result.json")) as fh:
            results[name] = json.load(fh)
        with open(os.path.join(runs_dir, name, "history.json")) as fh:
            histories[name] = json.load(fh)
    return dict(valid=True, problems=[], score=score_records(results, histories))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("score")
    s.add_argument("--runs", required=True)
    s.add_argument("--write")
    a = ap.parse_args(argv)
    out = score(a.runs)
    text = json.dumps(out, indent=1, default=float)+"\n"
    print(text)
    if not out["valid"]:
        sys.exit(2)
    if a.write:
        with open(a.write, "w") as fh:
            fh.write(text)


if __name__ == "__main__":
    main()
