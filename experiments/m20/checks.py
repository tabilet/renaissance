"""M20 recheck amendment 1 (draft): the pre-score validation the Dots review of 2026-12-02 asked
for, read-only, and the score it gates.

    python -m experiments.m20.checks score --runs DIR [--write experiments/m20/recheck-score.json]

Every recheck record and M19's central acting_2048 record is validated first; any problem stops
scoring (exit 2) and nothing is scored. This file is outside recheck.code_hashes(), so the
running recheck runs still resume, and recheck.py's frozen score() is called unchanged once the
inputs pass.
"""
import argparse
import hashlib
import json
import math
import os
import pickle
import sys

import numpy as np

from experiments.m19 import checks as ck19, collapse as cl19, run as rn
from experiments.m20 import collapse as cl, recheck as rc

REASONS = ("confirmed_support", "deadline_time", "deadline_steps", "deadline_wall", "failed")
FILES = ("result.json", "history.json", "final_state.npz", "tracker.pkl")
M19_RUNS = os.path.join(rn.HERE, "runs")
M19_SUMS = os.path.join(M19_RUNS, "SHA256SUMS-cloud")


def _number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _sums(path):
    """{relative path: sha256} from a sha256sum file."""
    out = {}
    with open(path) as fh:
        for line in fh:
            sha, name = line.rstrip("\n").split(None, 1)
            out[name.lstrip("*")] = sha
    return out


def _qualification(name, r, p):
    worst = r.get("ledger_worst")
    q = ck19.stored_bool(r.get("qualifies"))
    if q is None:
        p.append(f"{name}: qualifies is not a Boolean or the JSON float 0.0 or 1.0")
    if not _number(worst):
        p.append(f"{name}: ledger_worst is not a finite number")
    if not isinstance(r.get("finite"), (bool, np.bool_)) and r.get("finite") not in (0.0, 1.0):
        p.append(f"{name}: finite is not a Boolean")
    if q is not None and _number(worst):
        want = bool(r.get("reason") != "failed" and ck19.stored_bool(r.get("finite")) is True and worst <= rn.LEDGER)
        if q is not want:
            p.append(f"{name}: qualifies does not match reason, finite and ledger_worst")
    return q


def _seed(name, r, p):
    seed = r.get("seed")
    if r.get("reason") not in REASONS:
        p.append(f"{name}: unknown reason {r.get('reason')!r}")
    if (r.get("reason") == "confirmed_support") != (seed is not None):
        p.append(f"{name}: a seed is recorded if and only if the reason is confirmed_support")
    if seed is None:
        return None
    for key in ck19.SEED_KEYS:
        if not _number(seed.get(key)) or seed[key] <= 0:
            p.append(f"{name}: seed {key} is not a finite positive number")
    if not _number(seed.get("shells")) or seed["shells"] < 1:
        p.append(f"{name}: seed shells is not a positive number")
    return seed


def _fraction(name, label, f, p):
    if not _number(f) or not 0 <= f <= 1:
        p.append(f"{name}: {label} is not a finite number in [0, 1]")


def _recompute(name, out, seed, p, *, m20):
    """Seed mass, radius and model-limited labels recomputed from the saved state and tracker."""
    try:
        model = cl.Collapse.load(os.path.join(out, "final_state.npz"))
        with open(os.path.join(out, "tracker.pkl"), "rb") as fh:
            tracker = pickle.load(fh)
    except Exception as exc:
        p.append(f"{name}: saved state or tracker does not load: {exc!r}")
        return
    first = tracker.first_confirmed or {}
    if first.get("tracked_inner_mass") is None or float(first["tracked_inner_mass"]/cl19.MSUN) != seed["mass_msun"] \
            or float(first["tracked_inner_radius"]) != seed["radius_cm"] \
            or int(first["tracked_inner_shells"]) != seed["shells"]:
        p.append(f"{name}: seed mass, radius or shells differ from the saved tracker")
        return
    k = seed["shells"]
    dm = model.dm[:k]
    rules = (("m19", seed.get("model_limited_mass_fraction"), seed.get("model_limited_reasons")),)
    if m20:
        m = seed.get("m20_rule") or {}
        rules += (("m20", m.get("model_limited_mass_fraction"), m.get("model_limited_reasons")),)
    for rule, frac, reasons in rules:
        _fraction(name, f"{rule} model-limited fraction", frac, p)
        why = model.limitations(range(k), rule=rule)
        got = {str(j): w for j, w in enumerate(why) if w}
        limited = np.array([bool(w) for w in why])
        if got != reasons or float(np.sum(dm[limited])/np.sum(dm)) != frac:
            p.append(f"{name}: {rule} model-limited labels do not recompute from the saved state")


def check_recheck(name, out):
    """Problems with one recheck run directory."""
    p = []
    try:
        with open(os.path.join(out, "result.json")) as fh:
            r = json.load(fh)
    except Exception as exc:
        return [f"{name}: result.json does not load: {exc!r}"]
    if r.get("run") != name or r.get("spec") != rc.RUNS[name]:
        p.append(f"{name}: run or spec does not match the plan")
    if r.get("plan_sha256") != rc.plan_hash():
        p.append(f"{name}: plan hash differs from the frozen recheck plan")
    if r.get("code") != rc.code_hashes():
        p.append(f"{name}: code hashes differ from the recheck code")
    if (r.get("host") or {}).get("setting") != rc.RUNS[name]["setting"]:
        p.append(f"{name}: host does not match the spec")
    _qualification(name, r, p)
    seed = _seed(name, r, p)
    sums = os.path.join(os.path.dirname(out), "SHA256SUMS")
    try:
        listed = _sums(sums)
    except OSError:
        p.append(f"{name}: no SHA256SUMS beside the run directories")
    else:
        for f in FILES:
            path = os.path.join(out, f)
            key = f"{os.path.basename(out)}/{f}"
            if key not in listed or not os.path.exists(path) or _sha(path) != listed[key]:
                p.append(f"{name}: {f} does not match SHA256SUMS")
    if seed is not None and not p:
        _recompute(name, out, seed, p, m20=True)
    return p


def _sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def check_central():
    """Problems with M19's acting_2048, reused as the central run: its preserved hashes, M19's
    own record check, qualification, a seed, and labels recomputed by M20's code at scale 1."""
    p = []
    with open(rc.PLAN) as fh:
        preserved = json.load(fh)["preserved"]["inputs_sha256"]
    for path, sha in preserved.items():
        if _sha(os.path.join(rn.ROOT, path)) != sha:
            p.append(f"central: {path} differs from the plan's preserved hash")
    listed = _sums(M19_SUMS)
    for f in FILES:
        key = f"acting_2048/{f}"
        if listed.get(key) != _sha(os.path.join(M19_RUNS, key)):
            p.append(f"central: {key} does not match M19's SHA256SUMS-cloud")
    out = os.path.join(M19_RUNS, "acting_2048")
    with open(os.path.join(out, "result.json")) as fh:
        r = json.load(fh)
    p += [f"central: {x}" for x in ck19.check_record(r, out)]
    if _qualification("central", r, p) is not True:
        p.append("central: M19's acting_2048 does not qualify")
    seed = _seed("central", r, p)
    if seed is None:
        p.append("central: M19's acting_2048 has no seed")
    elif not p:
        _recompute("central", out, seed, p, m20=False)
    return p


def validate(runs_dir):
    p = check_central()
    for name in rc.RUNS:
        p += check_recheck(name, os.path.join(runs_dir, name))
    return p


CLAIMS = {
    "bounds": "x0 and x10 are an imposed sensitivity range for one coefficient's scale, not physical bounds on H- free-free above 10,080 K.",
    "m20_rule": "If sensitivity passes, H- free-free above 10,080 K stops counting under rule (d) as a conditional, operational waiver for this setting, reported beside M19's unchanged label; the coefficient stays outside its supported range.",
    "convergence": "A pass is agreement of the N = 2,048 and 3,072 seeds' mass and radius within 20%, not an established convergence order or a guarantee for every N >= 2,048 or every cloud.",
    "censored": "A run that ends at a deadline without a seed is censored: the check it feeds is not evaluable and the outcome inconclusive, not evidence of no seed.",
    "scope": "A requalification covers this cloud's seed mass and radius only; it does not qualify support time, thermal structure, later accretion, other clouds or halos, or S08's handoff, and supports at most a labelled exploratory acting sweep under the declared approximation.",
    "open": "Unresolved and carried into the sweep decision: the step switch at 10,080 K, the missing accepted-step temperature limit in the bound runs, CIA outside its fit range, and the N = 1,024 stall.",
}


def score(runs_dir):
    problems = validate(runs_dir)
    if problems:
        return dict(valid=False, problems=problems)
    s = rc.score(runs_dir)
    s["requalified"] = bool(s["requalified"] and s["central"]["qualifies"])
    return dict(valid=True, problems=[], score=s, claims=CLAIMS)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("score")
    s.add_argument("--runs", required=True)
    s.add_argument("--write")
    a = ap.parse_args(argv)
    out = score(a.runs)
    text = json.dumps(out, indent=1, default=float)+"\n"
    if not out["valid"]:
        print(text, file=sys.stderr)
        sys.exit(2)
    if a.write:
        with open(a.write, "w") as fh:
            fh.write(text)
    print(text)


if __name__ == "__main__":
    main()
