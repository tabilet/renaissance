"""M19 plan amendment 5's checks (R2, R3 and R6 of the Dots review), all read-only, and the
scoring that adds R1's time-step condition to run.score's frozen rule, with amendment 6's
N = 1024 fallback when the N = 512 check is not evaluable.

    python -m experiments.m19.checks resume none_1024 --out DIR     # before any --resume
    python -m experiments.m19.checks score --runs DIR1 ... DIR9 --timestep BASE_DIR STRICT_DIR \
        [--timestep-fallback BASE_1024_DIR STRICT_1024_DIR]

resume exits 0 when the checkpoint may be continued and 1 otherwise; it reads the files
and changes none of them. score validates every record first and scores nothing, exit 2,
when any record is invalid. This file is outside run.code_hashes(), so the running pilots
still resume.
"""
import argparse
import json
import math
import os
import pickle
import sys

import numpy as np

from experiments.m19 import collapse as cl, fallback as fb, replay as rp, run as rn

TIMESTEP_TOLERANCE = .1          # amendment 5: seed mass and radius, relative
SEED_KEYS = ("mass_msun", "radius_cm", "rho_c", "T_c", "support_time_s")


def expected(name):
    """(setting, N, temperature limit) of a named run."""
    if name == rp.NAME:
        return rn.RUNS[rp.BASE]["setting"], rn.RUNS[rp.BASE]["N"], rp.STRICT_T_CHANGE
    if name == fb.NAME:
        return rn.RUNS[fb.BASE]["setting"], rn.RUNS[fb.BASE]["N"], fb.STRICT_T_CHANGE
    if name not in rn.RUNS:
        raise KeyError(f"unknown run {name!r}")
    return rn.RUNS[name]["setting"], rn.RUNS[name]["N"], cl.Numerics().max_fractional_T_change


def _state_meta(path):
    with open(path, "rb") as fh, np.load(fh) as z:
        meta = json.loads(str(z["meta"]))
        dm = z["dm"].copy()
    return meta, dm


def _start(name):
    setting, n, _ = expected(name)
    return cl.pilot_cloud(n, density="uniform")


# --- R2 and R3: before a resume -------------------------------------------------------------
def check_resume(name, out):
    """Amendment 5 pre_resume_check: a list of problems, empty when the checkpoint in out may
    be continued as run name."""
    problems = []
    ckpt, state = os.path.join(out, "checkpoint.pkl"), os.path.join(out, "checkpoint_state.npz")
    try:
        setting, n, limit = expected(name)
    except KeyError as exc:
        return [str(exc)]
    try:
        with open(ckpt, "rb") as fh:
            saved = pickle.load(fh)
    except Exception as exc:
        return [f"checkpoint.pkl does not load: {exc!r}"]
    try:
        meta, dm = _state_meta(state)
    except Exception as exc:
        return [f"checkpoint_state.npz does not load: {exc!r}"]
    if saved.get("code") != rn.code_hashes():
        problems.append("code hashes in checkpoint.pkl differ from the frozen code")
    if dm.size != n:
        problems.append(f"checkpoint has {dm.size} shells, {name} has {n}")
    if (meta.get("host") or {}).get("setting") != setting:
        problems.append(f"checkpoint host is {(meta.get('host') or {}).get('setting')!r}, {name} is {setting!r}")
    if (meta.get("numerics") or {}).get("max_fractional_T_change") != limit:
        problems.append(f"checkpoint temperature limit is "
                        f"{(meta.get('numerics') or {}).get('max_fractional_T_change')}, {name} uses {limit}")
    start = _start(name)
    try:
        with open(os.path.join(out, "initial.npz"), "rb") as fh, np.load(fh) as z:
            init = {k: z[k].copy() for k in ("r", "v", "dm", "j")}
    except Exception as exc:
        problems.append(f"initial.npz does not load: {exc!r}")
    else:
        if any(init[k].shape != np.shape(start[k]) or not np.array_equal(init[k], start[k])
               for k in ("r", "v", "dm", "j")):
            problems.append(f"initial.npz is not {name}'s starting state")
        elif dm.shape != init["dm"].shape or not np.array_equal(dm, init["dm"]):
            problems.append("checkpoint shell masses differ from initial.npz")
    if os.path.getmtime(ckpt) < os.path.getmtime(state):
        problems.append("checkpoint.pkl is older than checkpoint_state.npz")
    history = saved.get("history") or []
    if not history:
        problems.append("checkpoint.pkl holds no history")
    else:
        last, steps = int(history[-1]["steps"]), int(meta["steps"])
        if not last <= steps < last+rn.HISTORY_EVERY:
            problems.append(f"checkpoint_state.npz is at step {steps}, its history ends at step {last}: "
                            "the two files are from different checkpoints")
    return problems


# --- R6: before scoring ---------------------------------------------------------------------
def _finite_number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def stored_bool(x):
    """Amendment 7: the Boolean a record stores, or None when it stores none. run.py holds a NumPy
    bool and writes it through json.dump(default=float), so a frozen record holds 1.0 or 0.0; a
    Python or NumPy Boolean and exactly those two floats are accepted, anything else is not."""
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if type(x) is float and x in (0.0, 1.0):
        return x == 1.0
    return None


def check_record(record, out=None):
    """Problems with one pilot or replay record (and its final_state.npz when out is given)."""
    name = record.get("run")
    try:
        setting, n, limit = expected(name)
    except KeyError as exc:
        return [str(exc)]
    p = []
    spec = record.get("spec") or {}
    if spec.get("setting") != setting or spec.get("N") != n:
        p.append(f"{name}: spec {spec} does not match its name")
    if (record.get("host") or {}).get("setting") != setting:
        p.append(f"{name}: host {(record.get('host') or {}).get('setting')!r} does not match its name")
    if record.get("code") != rn.code_hashes():
        p.append(f"{name}: code hashes differ from the frozen code")
    if name in (rp.NAME, fb.NAME) and (record.get("numerics") or {}).get("max_fractional_T_change") != limit:
        p.append(f"{name}: temperature limit is not {limit}")
    if out is not None:
        try:
            meta, dm = _state_meta(os.path.join(out, "final_state.npz"))
        except Exception as exc:
            p.append(f"{name}: final_state.npz does not load: {exc!r}")
        else:
            if dm.size != n:
                p.append(f"{name}: final state has {dm.size} shells, not {n}")
            if (meta.get("host") or {}).get("setting") != setting:
                p.append(f"{name}: final state host does not match its name")
            if (meta.get("numerics") or {}).get("max_fractional_T_change") != limit:
                p.append(f"{name}: final state temperature limit is not {limit}")
    worst = record.get("ledger_worst")
    if not _finite_number(worst):
        p.append(f"{name}: ledger_worst is not a finite number")
    else:
        q = stored_bool(record.get("qualifies"))
        if q is None:
            p.append(f"{name}: qualifies is not a Boolean or the JSON float 0.0 or 1.0")
        elif q is not bool(record.get("reason") != "failed" and record.get("finite") is True and worst <= rn.LEDGER):
            p.append(f"{name}: qualifies does not match reason, finite and ledger_worst")
    for key in ("steps", "t_s"):
        if not _finite_number(record.get(key)):
            p.append(f"{name}: {key} is not a finite number")
    seed = record.get("seed")
    if seed is not None:
        for key in SEED_KEYS:
            if not _finite_number(seed.get(key)) or seed.get(key) <= 0:
                p.append(f"{name}: seed {key} is not a finite positive number")
        f = seed.get("model_limited_mass_fraction")
        if not _finite_number(f) or not 0 <= f <= 1:
            p.append(f"{name}: seed model_limited_mass_fraction is not a finite number in [0, 1]")
    return p


def validate(records, outs=None):
    """Amendment 5 pre_scoring_check over the nine pilot records: a list of problems."""
    outs = outs or [None]*len(records)
    names = [r.get("run") for r in records]
    p = []
    dupes = sorted({x for x in names if names.count(x) > 1}, key=str)
    if dupes:
        p.append(f"duplicate runs: {dupes}")
    missing, extra = sorted(set(rn.RUNS)-set(names)), sorted(set(names)-set(rn.RUNS), key=str)
    if missing:
        p.append(f"missing runs: {missing}")
    if extra:
        p.append(f"runs not in the plan: {extra}")
    for r, out in zip(records, outs):
        p += check_record(r, out)
    return p


# --- R1: the time-step condition ------------------------------------------------------------
def timestep_check(base, strict, n=512):
    """Amendment 5 time_step_check: none_512 against none_512_dt (n = 1024: amendment 6's
    none_1024 against none_1024_dt, by the same rule)."""
    out = dict(N=n, tolerance=TIMESTEP_TOLERANCE, step_temperature=(strict or {}).get("step_temperature"))
    ok = all(r is not None and r.get("qualifies") and r.get("seed") is not None for r in (base, strict))
    if not ok:
        out.update(evaluable=False, converged=False,
                   failed_condition=f"time-step check not evaluable at N = {n}")
        return out
    diffs = {q: rn._rel(strict["seed"][q], base["seed"][q]) for q in ("mass_msun", "radius_cm")}
    conv = all(d <= TIMESTEP_TOLERANCE for d in diffs.values())
    out.update(evaluable=True, converged=conv, relative_difference=diffs,
               failed_condition=None if conv else f"seed not time-step converged at N = {n}")
    return out


def timestep(base, strict, fb_base=None, fb_strict=None):
    """Amendment 6: the N = 512 check decides whenever it is evaluable, converged or not, and the
    N = 1024 pair is then reported only. Only when it is not evaluable does the N = 1024 pair
    decide, by the same rule; if neither is evaluable, the condition names both."""
    primary = timestep_check(base, strict)
    given = fb_base is not None or fb_strict is not None
    fallback = timestep_check(fb_base, fb_strict, n=1024) if given else None
    if primary["evaluable"] or fallback is None:
        return dict(primary, decided_by="N = 512", fallback_reported_only=fallback)
    if fallback["evaluable"]:
        return dict(fallback, decided_by="N = 1024", primary=primary)
    return dict(fallback, decided_by=None, primary=primary,
                failed_condition="time-step check not evaluable at N = 512 or N = 1024")


def score(records, base, strict, fb_base=None, fb_strict=None):
    """run.score's frozen rule, then the time-step condition (amendments 5 and 6) on every setting."""
    out = rn.score(records)
    ts = timestep(base, strict, fb_base, fb_strict)
    out["time_step"] = ts
    for s in rn.SETTINGS:
        if ts["failed_condition"]:
            out[s]["failed_conditions"].append(ts["failed_condition"])
            out[s]["fit_for_m20"] = False
    return out


def _load(d):
    with open(os.path.join(d, "result.json")) as fh:
        return json.load(fh)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("resume")
    r.add_argument("run")
    r.add_argument("--out", required=True)
    s = sub.add_parser("score")
    s.add_argument("--runs", nargs="+", required=True)
    s.add_argument("--timestep", nargs=2, metavar=("BASE_DIR", "STRICT_DIR"), required=True)
    s.add_argument("--timestep-fallback", nargs=2, metavar=("BASE_DIR", "STRICT_DIR"))
    a = ap.parse_args(argv)
    if a.cmd == "resume":
        problems = check_resume(a.run, a.out)
        print("\n".join(problems) if problems else f"{a.run}: checkpoint may be resumed")
        return 1 if problems else 0
    records = [_load(d) for d in a.runs]
    base, strict = (_load(d) for d in a.timestep)
    problems = validate(records, a.runs)
    by_dir = dict(zip(a.runs, records))
    if base.get("run") != rp.BASE or os.path.realpath(a.timestep[0]) not in map(os.path.realpath, by_dir):
        problems.append(f"the time-step base must be {rp.BASE}'s directory among --runs")
    if strict.get("run") != rp.NAME:
        problems.append(f"the time-step strict run must be {rp.NAME}")
    problems += check_record(strict, a.timestep[1])
    fb_base = fb_strict = None
    if a.timestep_fallback:
        fb_base, fb_strict = (_load(d) for d in a.timestep_fallback)
        if fb_base.get("run") != fb.BASE or os.path.realpath(a.timestep_fallback[0]) not in map(os.path.realpath, by_dir):
            problems.append(f"the fallback time-step base must be {fb.BASE}'s directory among --runs")
        if fb_strict.get("run") != fb.NAME:
            problems.append(f"the fallback time-step strict run must be {fb.NAME}")
        problems += check_record(fb_strict, a.timestep_fallback[1])
    if problems:
        print("invalid evidence; nothing scored:\n"+"\n".join(problems), file=sys.stderr)
        return 2
    json.dump(score(records, base, strict, fb_base, fb_strict), sys.stdout, indent=1)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
