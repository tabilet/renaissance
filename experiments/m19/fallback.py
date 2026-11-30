"""M19 time-step fallback (plan amendment 6): none_1024 again with the radiation temperature
limit at 0.01 instead of 0.1, everything else as none_1024. It is scored only when amendment
5's N = 512 time-step check is not evaluable.

    python -m experiments.m19.fallback --out /mnt/project-files/m19/none_1024_dt
    python -m experiments.m19.fallback --out DIR --resume     # same attempt, continued

The loop is replay.replay's with the base run as a parameter: replay.py is not edited, since
none_512_dt's result.json records its hash. test_fallback.py checks that with none_512 as the
base this loop reproduces replay.replay bit for bit, and with the default limit run.run. This
file is outside run.code_hashes(), so the running pilots still resume. Progress lines carry
no scored quantity.
"""
import argparse
import json
import os
import pickle
import sys
from time import monotonic

import numpy as np

from experiments.m17 import collapse as c17
from experiments.m19 import collapse as cl, eos, replay as rp, run as rn

NAME = "none_1024_dt"
BASE = "none_1024"
STRICT_T_CHANGE = rp.STRICT_T_CHANGE


def spec(base=BASE, limit=STRICT_T_CHANGE):
    return dict(rn.RUNS[base], base=base, max_fractional_T_change=limit)


def build(base=BASE, limit=STRICT_T_CHANGE):
    s = rn.RUNS[base]
    start = cl.pilot_cloud(s["N"], density="uniform")
    return cl.build(start, host=rn.host(s["setting"]), numerics=rp.numerics(limit)), start


def fallback(out, *, resume=False, base=BASE, limit=STRICT_T_CHANGE, name=NAME, max_steps=rn.MAX_STEPS,
             wall_seconds=rn.WALL_SECONDS, log=sys.stdout):
    os.makedirs(out, exist_ok=True)
    ckpt = os.path.join(out, "checkpoint.pkl")
    model, start = build(base, limit)
    t_ff = rn.free_fall_time()
    deadline = rn.DEADLINE_FREE_FALL*t_ff
    wall_used = 0.
    if resume:
        with open(ckpt, "rb") as fh:
            saved = pickle.load(fh)
        if saved["code"] != rn.code_hashes():
            raise SystemExit("frozen code changed since the checkpoint; this is a new attempt, not a resume")
        model = cl.Collapse.load(os.path.join(out, "checkpoint_state.npz"))
        tracker, ledger, history = saved["tracker"], saved["ledger"], saved["history"]
        wall_used, resumes, steps_T = saved["wall_used"], saved["resumes"]+1, saved["step_temperature"]
    else:
        tracker, ledger, history, resumes = c17.SupportTracker(), rn.Ledger(model), [], 0
        steps_T = rp.StepTemperature()
        np.savez(os.path.join(out, "initial.npz"), r=start["r"], v=start["v"], dm=start["dm"], j=start["j"])
    meta = dict(run=name, spec=spec(base, limit), host=model.host.to_dict(), numerics=dict(model.nu.__dict__),
                code=rn.code_hashes(), fallback_sha256=_self_hash(), commit=rn.git_commit(),
                numpy=np.__version__, python=sys.version.split()[0], deadline_s=deadline, t_ff_s=t_ff,
                threads=os.environ.get("OPENBLAS_NUM_THREADS"))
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

    def checkpoint():
        model.save(os.path.join(out, "checkpoint_state.npz"))
        with open(ckpt+".tmp", "wb") as fh:
            pickle.dump(dict(code=rn.code_hashes(), tracker=tracker, ledger=ledger, history=history,
                             wall_used=wall(), resumes=resumes, step_temperature=steps_T), fh)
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
        steps_T(model)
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
    if reason not in ("confirmed_support", "failed"):
        checkpoint()
    model.save(os.path.join(out, "final_state.npz"))
    qualifies = reason != "failed" and finite and ledger.worst <= rn.LEDGER
    seed = None
    if tracker.first_confirmed is not None:
        seed = rn.seed_record(model, tracker.first_confirmed)
    result = dict(meta, reason=reason, failure=failure, finite=finite, qualifies=qualifies,
                  steps=model.steps, t_s=model.t, t_over_tff=model.t/t_ff, wall_s=wall(), resumes=resumes,
                  retries=model.retries, ledger_worst=ledger.worst, ledger_worst_with_halo=ledger.worst_with_halo,
                  energy=model.energy(), central=rn.central_state(model), seed=seed,
                  step_temperature=steps_T.to_dict())
    with open(os.path.join(out, "history.json"), "w") as fh:
        json.dump(history, fh)
    with open(os.path.join(out, "result.json"), "w") as fh:
        json.dump(result, fh, indent=1, default=float)
    with open(os.path.join(out, "tracker.pkl"), "wb") as fh:
        pickle.dump(tracker, fh)
    print(f"{name} ended: {reason} at step {model.steps}, t/tff {model.t/t_ff:.4f}", file=log, flush=True)
    return result


def _self_hash():
    import hashlib
    with open(os.path.abspath(__file__), "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--max-steps", type=int, default=rn.MAX_STEPS,
                    help="diagnostic probes only; the fallback uses the plan's 1e7")
    a = ap.parse_args(argv)
    fallback(a.out, resume=a.resume, max_steps=a.max_steps)


if __name__ == "__main__":
    main()
