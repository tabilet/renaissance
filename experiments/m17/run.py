"""M17 phase 1 driver (plan.json phase_1): one named run from M13's envelope to the
first confirmed support of a central core, or to the plan's deadline.

    python -m experiments.m17.run base_512 --out /srv/kinet-data/renaissance/m17/base_512
    python -m experiments.m17.run base_512 --out DIR --resume        # after an interruption
    python -m experiments.m17.run score --runs DIR1 DIR2 ...          # B3 seed terms

Physics lives in collapse.py, frozen at row 3; this file only builds the starting
state, steps, records and scores. Progress lines print time, steps and the central
state only, never a scored quantity (seed mass or radius), so watching a run is not a
look at its result.
"""
import argparse
import hashlib
import json
import os
import pickle
import subprocess
import sys
from math import pi
from time import monotonic

import numpy as np

from experiments.m17 import collapse as cl, eos

HERE = os.path.dirname(os.path.abspath(__file__))
FROZEN = ("collapse.py", "vec.py", "eos.py", "opacity.py")
RUNS = {
    "base_256": dict(N=256, profile="uniform", cia=1.),
    "base_512": dict(N=512, profile="uniform", cia=1.),
    "base_1024": dict(N=1024, profile="uniform", cia=1.),
    "be_512": dict(N=512, profile="bonnor_ebert_like", cia=1.),
    "cia_lo_512": dict(N=512, profile="uniform", cia=.1),
    "cia_hi_512": dict(N=512, profile="uniform", cia=10.),
}
V_EDGE_KMS = (0., 1., 4.)          # plan rotation bracket
DEADLINE_FREE_FALL = 3.            # plan phase_1 deadline, in initial free-fall times
MAX_STEPS = 5_000_000
WALL_SECONDS = 24*3600
B3_TOLERANCE = .2
HISTORY_DLOGN = .05                # a history row at least every 0.05 dex of central density
HISTORY_EVERY = 1000               # and every this many steps
CHECKPOINT_SECONDS = 1800
MYR = 1e6*cl.YEAR                  # as M02 and M13 (Julian years)


def code_hashes():
    """sha256 of the frozen physics modules and of this driver."""
    out = {}
    for name in FROZEN+("run.py",):
        with open(os.path.join(HERE, name), "rb") as fh:
            out[name] = hashlib.sha256(fh.read()).hexdigest()
    return out


def git_commit():
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=HERE, capture_output=True, text=True,
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def build(name):
    """Starting model for a named run (plan initial_conditions and phase_1.runs)."""
    spec = RUNS[name]
    e = cl.envelope(spec["N"], spec["profile"])
    model = cl.Collapse(e["r"], e["v"], e["dm"], T=e["T"], x2=e["x2"], xe=e["xe"],
                        physics=cl.Physics(cia_rosseland_scale=spec["cia"]))
    return model, e


def angular_momentum(e):
    """Plan rotation: j per shell for each v_edge (diagnostic, conserved, no force)."""
    rho0 = e["dm"]/(cl.VOL*np.diff(e["r"]**3))
    return {v: cl.specific_angular_momentum(e["r"], rho0, v*1e5/e["radius"]) for v in V_EDGE_KMS}


def central_state(model):
    rho = model.density()
    return dict(t=model.t, steps=model.steps, n_c=float(rho[0]/eos.MASS_PER_H), T_c=float(model.T[0]),
                x2_c=float(model.x2[0]), xe_c=float(model.xe[0]))


class Ledger:
    """Plan energy_ledger: |E(t) - E(0)| over max_t |W(t) - W(0)|."""

    def __init__(self, model):
        self.W0 = model.energy()["gravitational"]
        self.dW = 0.
        self.worst = 0.

    def __call__(self, model):
        e = model.energy()
        self.dW = max(self.dW, abs(e["gravitational"]-self.W0))
        ratio = abs(e["total"]-model.E0)/max(self.dW, 1e-300)
        self.worst = max(self.worst, ratio)
        return ratio


def seed_record(model, confirmed):
    """Plan phase_1 seed: tracked inner mass and radius, central rho and T, s(m), at first
    confirmed support; with the model-limited mass inside the seed."""
    k = int(confirmed["tracked_inner_shells"])
    rho = model.density()
    m_edges = model.m_edge[:k+1]
    s = model.entropy_profile(k)
    limited = model.model_limited()[:k]
    dm = model.dm[:k]
    return dict(mass_msun=float(confirmed["tracked_inner_mass"]/cl.MSUN),
                radius_cm=float(confirmed["tracked_inner_radius"]),
                radius_rsun=float(confirmed["tracked_inner_radius"]/6.957e10),
                shells=k, rho_c=float(rho[0]), T_c=float(model.T[0]), n_c=float(rho[0]/eos.MASS_PER_H),
                shell_mass_msun=(.5*(m_edges[:-1]+m_edges[1:])/cl.MSUN).tolist(),
                entropy_per_gram_over_R=s.tolist(),
                model_limited_mass_fraction=float(np.sum(dm[limited])/np.sum(dm)),
                saha_forced_shells=int(np.sum(model.saha_forced[:k])),
                support=dict((key, confirmed[key]) for key in (
                    "time", "window_start", "accumulated_sound_crossings", "core_shells", "core_mass",
                    "core_radius", "sound_crossing_time", "inner_max_mach", "inner_force_residual_rms",
                    "inner_viscous_fraction_rms", "outer_infall_mach", "outer_inward_flux")))


def run(name, out, *, resume=False, max_steps=MAX_STEPS, wall_seconds=WALL_SECONDS, log=sys.stdout):
    os.makedirs(out, exist_ok=True)
    ckpt = os.path.join(out, "checkpoint.pkl")
    model, e = build(name)
    t_ff = e["boundary"]["t_ff_myr"]*MYR
    deadline = DEADLINE_FREE_FALL*t_ff
    wall_used = 0.
    if resume:
        with open(ckpt, "rb") as fh:
            saved = pickle.load(fh)
        if saved["code"] != code_hashes():
            raise SystemExit("frozen code changed since the checkpoint; this is a new attempt, not a resume")
        model = cl.Collapse.load(os.path.join(out, "checkpoint_state.npz"))
        tracker, ledger, history = saved["tracker"], saved["ledger"], saved["history"]
        wall_used, resumes = saved["wall_used"], saved["resumes"]+1
    else:
        tracker, ledger, history, resumes = cl.SupportTracker(), Ledger(model), [], 0
        np.savez(os.path.join(out, "initial.npz"), r=e["r"], v=e["v"], dm=e["dm"],
                 **{f"j_{v:g}kms": j for v, j in angular_momentum(e).items()})
    meta = dict(run=name, spec=RUNS[name], code=code_hashes(), commit=git_commit(),
                numpy=np.__version__, python=sys.version.split()[0], deadline_s=deadline, t_ff_s=t_ff)
    t0 = monotonic()
    last_ckpt = t0
    last_logn = np.log10(central_state(model)["n_c"]) if not history else np.log10(history[-1]["n_c"])

    def wall():
        return wall_used+monotonic()-t0

    def record():
        row = central_state(model)
        d = tracker.old or {}
        row.update(dt=model.last_dt, retries=model.retries, ledger=ledger(model), wall=wall(),
                   radiated=model.radiated, qualifies=bool(d.get("qualifies", False)),
                   crossings=tracker.continuous)
        history.append(row)
        return row

    def checkpoint():
        model.save(os.path.join(out, "checkpoint_state.npz"))
        with open(ckpt+".tmp", "wb") as fh:
            pickle.dump(dict(code=code_hashes(), tracker=tracker, ledger=ledger, history=history,
                             wall_used=wall(), resumes=resumes), fh)
        os.replace(ckpt+".tmp", ckpt)

    if not history:
        tracker.update(model, 0.)
        record()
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
        dt = model.step()
        tracker.update(model, dt)
        logn = np.log10(model.density()[0]/eos.MASS_PER_H)
        if model.steps % HISTORY_EVERY == 0 or abs(logn-last_logn) >= HISTORY_DLOGN:
            row = record()
            last_logn = logn
            if model.steps % (10*HISTORY_EVERY) == 0:
                print(f"{name} step {row['steps']} t/tff {row['t']/t_ff:.4f} log n_c {logn:.3f} "
                      f"T_c {row['T_c']:.1f} dt {row['dt']:.3e} retries {row['retries']} wall {row['wall']:.0f}",
                      file=log, flush=True)
        if monotonic()-last_ckpt >= CHECKPOINT_SECONDS:
            checkpoint()
            last_ckpt = monotonic()
    record()
    if reason != "confirmed_support":
        checkpoint()   # a run stopped by a limit can be inspected or resumed
    model.save(os.path.join(out, "final_state.npz"))
    result = dict(meta, reason=reason, steps=model.steps, t_s=model.t, t_over_tff=model.t/t_ff,
                  wall_s=wall(), resumes=resumes, retries=model.retries, ledger_worst=ledger.worst,
                  energy=model.energy(), central=central_state(model),
                  model_limited_mass_fraction_all=float(np.sum(model.dm[model.model_limited()])/np.sum(model.dm)),
                  seed=seed_record(model, tracker.first_confirmed) if tracker.first_confirmed else None)
    with open(os.path.join(out, "history.json"), "w") as fh:
        json.dump(history, fh)
    with open(os.path.join(out, "result.json"), "w") as fh:
        json.dump(result, fh, indent=1, default=float)
    with open(os.path.join(out, "tracker.pkl"), "wb") as fh:
        pickle.dump(tracker, fh)
    print(f"{name} ended: {reason} at step {model.steps}, t/tff {model.t/t_ff:.4f}", file=log, flush=True)
    return result


def score(results):
    """B3 seed terms (plan scoring.B3): seed mass and radius, base_1024 against base_512;
    the 256 to 512 difference is information. The sink-rate windows belong to phase 2."""
    by = {r["run"]: r for r in results}
    out = {}
    for q in ("mass_msun", "radius_cm"):
        vals = {k: (by[k]["seed"] or {}).get(q) if k in by else None for k in ("base_256", "base_512", "base_1024")}
        hi, mid, lo = vals["base_1024"], vals["base_512"], vals["base_256"]
        diff = abs(hi-mid)/abs(hi) if hi is not None and mid is not None else None
        out[q] = dict(values=vals, relative_difference_512_1024=diff,
                      within_tolerance=(diff is not None and diff <= B3_TOLERANCE),
                      relative_difference_256_512=(abs(mid-lo)/abs(mid) if mid is not None and lo is not None
                                                   else None))
    out["seed_resolution_limited"] = not all(out[q]["within_tolerance"] for q in ("mass_msun", "radius_cm"))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("run", choices=sorted(RUNS)+["score"])
    ap.add_argument("--out")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--max-steps", type=int, default=MAX_STEPS, help="diagnostic probes only; scored runs use the plan's 5e6")
    ap.add_argument("--runs", nargs="*", default=[])
    a = ap.parse_args(argv)
    if a.run == "score":
        results = []
        for d in a.runs:
            with open(os.path.join(d, "result.json")) as fh:
                results.append(json.load(fh))
        json.dump(score(results), sys.stdout, indent=1)
        print()
        return
    if not a.out:
        ap.error("--out is required")
    run(a.run, a.out, resume=a.resume, max_steps=a.max_steps)


if __name__ == "__main__":
    main()
