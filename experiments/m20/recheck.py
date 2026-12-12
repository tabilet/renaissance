"""M20 acting recheck (recheck-plan.json): run the bound and convergence runs, then score.

    python -m experiments.m20.recheck run acting_2048_x0 --out /mnt/project-files/m20/acting_2048_x0
    python -m experiments.m20.recheck run NAME --out DIR --resume     # same attempt, continued
    python -m experiments.m20.recheck score --runs DIR [--write experiments/m20/recheck-score.json]

The loop is M19's run.run with M20's Collapse; at hm_ff_scale 1 it is run.run's bit for bit
(test_recheck.py). Two driver changes carry no physics: the checkpoint is one file written
atomically, holding the model state with the tracker, ledger and history, and it binds the run's
identity (name, spec, plan hash) as well as the code hashes, so a resume under another name,
spec or plan is refused. Progress lines carry no seed quantity.
"""
import argparse
import hashlib
import io
import json
import os
import pickle
import sys
from time import monotonic

import numpy as np

from experiments.m17 import collapse as c17
from experiments.m19 import collapse as cl19, eos, run as rn
from experiments.m20 import collapse as cl

HERE = os.path.dirname(os.path.abspath(__file__))
PLAN = os.path.join(HERE, "recheck-plan.json")
M20_CODE = ("opacity.py", "collapse.py", "recheck.py")
M19_ACTING_2048 = os.path.join(rn.HERE, "runs", "acting_2048", "result.json")

RUNS = {
    "acting_2048_x0": dict(setting="acting", N=2048, hm_ff_scale=0., wall_hours=48),
    "acting_2048_x10": dict(setting="acting", N=2048, hm_ff_scale=10., wall_hours=48),
    "acting_3072": dict(setting="acting", N=3072, hm_ff_scale=1., wall_hours=72),
}
SENSITIVITY = .1        # plan scoring.sensitivity
CONVERGENCE = rn.CONVERGENCE
MODEL_LIMITED = rn.MODEL_LIMITED


def sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def code_hashes():
    """M19's code hashes (its frozen modules, its driver and the M17 modules) plus M20's."""
    out = rn.code_hashes()
    for name in M20_CODE:
        out["m20/"+name] = sha256(os.path.join(HERE, name))
    return out


def plan_hash():
    return sha256(PLAN)


def build(spec):
    start = cl19.pilot_cloud(spec["N"], density="uniform")
    return cl.build(start, host=rn.host(spec["setting"]), hm_ff_scale=spec["hm_ff_scale"]), start


def _state_bytes(model):
    buf = io.BytesIO()
    model.save(buf)
    return buf.getvalue()


def run(name, out, *, resume=False, spec=None, max_steps=rn.MAX_STEPS, wall_seconds=None, log=sys.stdout):
    """One recheck run. spec defaults to RUNS[name]; the tests pass M19 specs at scale 1."""
    spec = dict(RUNS[name] if spec is None else spec)
    if wall_seconds is None:
        wall_seconds = spec["wall_hours"]*3600
    identity = dict(run=name, spec=spec, plan_sha256=plan_hash())
    os.makedirs(out, exist_ok=True)
    ckpt = os.path.join(out, "checkpoint.pkl")
    model, start = build(spec)
    t_ff = rn.free_fall_time()
    deadline = rn.DEADLINE_FREE_FALL*t_ff
    wall_used = 0.
    if resume:
        with open(ckpt, "rb") as fh:
            saved = pickle.load(fh)
        if saved["code"] != code_hashes():
            raise SystemExit("code changed since the checkpoint; this is a new attempt, not a resume")
        if saved["identity"] != identity:
            raise SystemExit("the checkpoint belongs to another run, spec or plan")
        if saved.get("ended"):
            raise SystemExit(f"the run already ended ({saved['ended']}); a deadline end is never resumed")
        model = cl.Collapse.load(io.BytesIO(saved["state"]))
        tracker, ledger, history = saved["tracker"], saved["ledger"], saved["history"]
        wall_used, resumes = saved["wall_used"], saved["resumes"]+1
    else:
        if os.path.exists(ckpt):
            raise SystemExit(f"{out} already holds a checkpoint; resume it or use a new directory")
        tracker, ledger, history, resumes = c17.SupportTracker(), rn.Ledger(model), [], 0
        np.savez(os.path.join(out, "initial.npz"), r=start["r"], v=start["v"], dm=start["dm"], j=start["j"])
    meta = dict(identity, host=model.host.to_dict(), code=code_hashes(), commit=rn.git_commit(),
                numpy=np.__version__, python=sys.version.split()[0], deadline_s=deadline, t_ff_s=t_ff,
                wall_limit_s=wall_seconds, threads=os.environ.get("OPENBLAS_NUM_THREADS"))
    t0 = monotonic()
    last_ckpt = t0
    last_logn = np.log10(history[-1]["n_c"]) if history else np.log10(rn.central_state(model)["n_c"])
    failure = None

    def wall():
        return wall_used+monotonic()-t0

    def record():
        row = rn.central_state(model)
        d = tracker.old or {}
        row.update(dt=model.last_dt, retries=model.retries, ledger=ledger(model), wall=wall(),
                   radiated=model.radiated, qualifies=bool(d.get("qualifies", False)),
                   crossings=tracker.continuous)
        history.append(row)
        return row

    def checkpoint(ended=None):
        blob = dict(code=code_hashes(), identity=identity, state=_state_bytes(model), tracker=tracker,
                    ledger=ledger, history=history, wall_used=wall(), resumes=resumes, ended=ended)
        with open(ckpt+".tmp", "wb") as fh:
            pickle.dump(blob, fh)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(ckpt+".tmp", ckpt)

    if not history:
        tracker.update(model, 0.)
        record()
        checkpoint()
    reason = None
    while reason is None:
        if tracker.first_confirmed is not None:
            reason = "confirmed_support"
        elif model.t >= deadline:
            reason = "deadline_time"
        elif model.steps >= max_steps:
            reason = "deadline_steps"
        elif wall() >= wall_seconds:
            reason = "deadline_wall"
        if reason:
            break
        try:
            dt = model.step()
        except ArithmeticError as exc:
            reason, failure = "failed", repr(exc)
            break
        tracker.update(model, dt)
        logn = np.log10(model.density()[0]/eos.MASS_PER_H)
        if model.steps % rn.HISTORY_EVERY == 0 or abs(logn-last_logn) >= rn.HISTORY_DLOGN:
            row = record()
            last_logn = logn
            if model.steps % (10*rn.HISTORY_EVERY) == 0:
                print(f"{name} step {row['steps']} t/tff {row['t']/t_ff:.4f} log n_c {logn:.3f} "
                      f"T_c {row['T_c']:.1f} dt {row['dt']:.3e} retries {row['retries']} wall {row['wall']:.0f}",
                      file=log, flush=True)
        if monotonic()-last_ckpt >= rn.CHECKPOINT_SECONDS:
            checkpoint()
            last_ckpt = monotonic()
    finite = all(np.isfinite(getattr(model, a)).all() for a in ("r", "v", "T", "x2", "xe", "y1", "y2"))
    record()
    # A stop at a test's own lower step or wall limit is not a plan deadline and may be resumed.
    diagnostic = reason in ("deadline_steps", "deadline_wall") and (
        max_steps < rn.MAX_STEPS or wall_seconds < spec["wall_hours"]*3600)
    checkpoint(ended=None if diagnostic else reason)
    model.save(os.path.join(out, "final_state.npz"))
    qualifies = bool(reason != "failed" and finite and ledger.worst <= rn.LEDGER)
    seed = None
    if tracker.first_confirmed is not None:
        seed = rn.seed_record(model, tracker.first_confirmed)
        k = seed["shells"]
        why = model.limitations(range(k), rule="m20")
        limited = np.array([bool(w) for w in why])
        dm = model.dm[:k]
        seed["m20_rule"] = dict(model_limited_mass_fraction=float(np.sum(dm[limited])/np.sum(dm)),
                                model_limited_reasons={str(j): w for j, w in enumerate(why) if w})
    result = dict(meta, reason=reason, failure=failure, finite=bool(finite), qualifies=qualifies,
                  steps=model.steps, t_s=model.t, t_over_tff=model.t/t_ff, wall_s=wall(), resumes=resumes,
                  retries=model.retries, ledger_worst=ledger.worst, ledger_worst_with_halo=ledger.worst_with_halo,
                  energy=model.energy(), central=rn.central_state(model), seed=seed)
    with open(os.path.join(out, "history.json"), "w") as fh:
        json.dump(history, fh)
    with open(os.path.join(out, "result.json"), "w") as fh:
        json.dump(result, fh, indent=1, default=float)
    with open(os.path.join(out, "tracker.pkl"), "wb") as fh:
        pickle.dump(tracker, fh)
    print(f"{name} ended: {reason} at step {model.steps}, t/tff {model.t/t_ff:.4f}", file=log, flush=True)
    return result


# --- scoring (plan scoring) ----------------------------------------------------------
def m19_central():
    """M19's acting_2048 seed, with its fraction under the M20 rule recomputed from its saved
    final state by M20's code at scale 1."""
    with open(M19_ACTING_2048) as fh:
        r = json.load(fh)
    model = cl.Collapse.load(os.path.join(rn.HERE, "runs", "acting_2048", "final_state.npz"))
    k = r["seed"]["shells"]
    why19 = model.limitations(range(k), rule="m19")
    why20 = model.limitations(range(k), rule="m20")
    dm = model.dm[:k]
    frac = lambda why: float(np.sum(dm[np.array([bool(w) for w in why])])/np.sum(dm))
    reasons19 = {str(j): w for j, w in enumerate(why19) if w}
    return dict(run="m19/acting_2048", qualifies=bool(r["qualifies"] == 1.0), reason=r["reason"],
                mass_msun=r["seed"]["mass_msun"], radius_cm=r["seed"]["radius_cm"],
                m19_fraction=r["seed"]["model_limited_mass_fraction"], m19_fraction_recomputed=frac(why19),
                m19_reasons_reproduced=reasons19 == r["seed"]["model_limited_reasons"],
                m20_fraction=frac(why20))


def _summary(name, r):
    s = r.get("seed")
    return dict(run=name, reason=r["reason"], qualifies=bool(r["qualifies"]), resumes=r["resumes"],
                mass_msun=None if s is None else s["mass_msun"], radius_cm=None if s is None else s["radius_cm"],
                m19_fraction=None if s is None else s["model_limited_mass_fraction"],
                m20_fraction=None if s is None else s["m20_rule"]["model_limited_mass_fraction"])


def _rel(x, ref):
    return abs(x-ref)/abs(ref)


def score(runs_dir, central=None):
    """The plan's rule on the three runs' result.json files and M19's acting_2048 (central
    is for the tests; scoring computes it)."""
    with open(PLAN) as fh:
        plan = fh.read()
    results = {}
    for name in RUNS:
        with open(os.path.join(runs_dir, name, "result.json")) as fh:
            r = json.load(fh)
        if r.get("plan_sha256") != hashlib.sha256(plan.encode()).hexdigest() or r.get("run") != name \
                or r.get("spec") != RUNS[name]:
            raise SystemExit(f"{name}: result does not belong to this plan and spec")
        results[name] = _summary(name, r)
    central = m19_central() if central is None else central
    if not central["m19_reasons_reproduced"]:
        raise SystemExit("M20's code does not reproduce M19's acting_2048 seed labels; the central run cannot be reused")
    ok = lambda s: s["qualifies"] and s["reason"] == "confirmed_support" and s["mass_msun"] is not None
    sens = {}
    for name in ("acting_2048_x0", "acting_2048_x10"):
        s = results[name]
        d = dict(evaluable=ok(s))
        if d["evaluable"]:
            d.update(mass=_rel(s["mass_msun"], central["mass_msun"]), radius=_rel(s["radius_cm"], central["radius_cm"]))
            d["within"] = d["mass"] <= SENSITIVITY and d["radius"] <= SENSITIVITY
        else:
            d["within"] = False
        sens[name] = d
    sensitivity = all(d["within"] for d in sens.values())
    hi = results["acting_3072"]
    conv = dict(evaluable=ok(hi))
    if conv["evaluable"]:
        conv.update(mass=_rel(central["mass_msun"], hi["mass_msun"]), radius=_rel(central["radius_cm"], hi["radius_cm"]))
        conv["within"] = conv["mass"] <= CONVERGENCE and conv["radius"] <= CONVERGENCE
    else:
        conv["within"] = False
    limited = None
    if sensitivity and conv["evaluable"]:
        limited = dict(acting_2048=central["m20_fraction"], acting_3072=hi["m20_fraction"])
    requalified = bool(sensitivity and conv["within"] and limited is not None
                       and all(v <= MODEL_LIMITED for v in limited.values()))
    return dict(plan_sha256=hashlib.sha256(plan.encode()).hexdigest(), central=central, runs=results,
                sensitivity=dict(passes=sensitivity, tolerance=SENSITIVITY, by_run=sens),
                convergence=dict(conv, tolerance=CONVERGENCE),
                m20_rule_applies=sensitivity, m20_model_limited=limited, threshold=MODEL_LIMITED,
                requalified=requalified)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("name", choices=sorted(RUNS))
    r.add_argument("--out", required=True)
    r.add_argument("--resume", action="store_true")
    s = sub.add_parser("score")
    s.add_argument("--runs", required=True)
    s.add_argument("--write")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        run(a.name, a.out, resume=a.resume)
    else:
        out = score(a.runs)
        text = json.dumps(out, indent=1, default=float)+"\n"
        if a.write:
            with open(a.write, "w") as fh:
                fh.write(text)
        print(text)


if __name__ == "__main__":
    main()
