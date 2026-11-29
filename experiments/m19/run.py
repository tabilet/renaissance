"""M19 pilot driver (plan.json pilot): one named pilot run from the pilot cloud to the
first confirmed support of a central core, or to the plan's deadline.

    python -m experiments.m19.run none_2048 --out /mnt/project-files/m19/none_2048
    python -m experiments.m19.run none_2048 --out DIR --resume       # same attempt, continued
    python -m experiments.m19.run score --runs DIR1 DIR2 ...          # the frozen scoring

Physics lives in collapse.py, halo.py, eos.py, vec.py and opacity.py, frozen by the
commit that implements plan amendment 2; this file only builds the starting state,
steps, records and scores. Progress lines print time, steps and the central state only,
never a scored quantity (seed mass, radius or model-limited fraction), so watching a run
is not a look at its result.
"""
import argparse
import hashlib
import json
import os
import pickle
import subprocess
import sys
from time import monotonic

import numpy as np

from experiments.m17 import collapse as c17
from experiments.m19 import collapse as cl, eos, halo as hl

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FROZEN = ("collapse.py", "halo.py", "eos.py", "vec.py", "opacity.py")
SETTINGS = ("none", "acting", "control")
RESOLUTIONS = (512, 1024, 2048)
RUNS = {f"{s}_{n}": dict(setting=s, N=n) for s in SETTINGS for n in RESOLUTIONS}
DEADLINE_FREE_FALL = 3.            # plan pilot.deadline, in the gas-only initial free-fall time
MAX_STEPS = 10_000_000
WALL_SECONDS = 48*3600
CONVERGENCE = .2                   # plan scoring.convergence (M17's B3 tolerance)
MODEL_LIMITED = .1                 # plan physics.model_limited.threshold
LEDGER = 1e-2                      # plan known_answer_tests.ledger_all
HISTORY_DLOGN = .05
HISTORY_EVERY = 1000
CHECKPOINT_SECONDS = 1800          # plan: at least every hour
MYR = 1e6*c17.YEAR
ENVELOPES = os.path.join(ROOT, "experiments", "m14", "envelopes.json")


def code_hashes():
    """sha256 of M19's frozen physics modules, this driver and the reused M17 modules."""
    out = {}
    for name in FROZEN+("run.py",):
        with open(os.path.join(HERE, name), "rb") as fh:
            out[name] = hashlib.sha256(fh.read()).hexdigest()
    for name in ("collapse.py", "eos.py", "vec.py", "opacity.py"):
        with open(os.path.join(ROOT, "experiments", "m17", name), "rb") as fh:
            out["m17/"+name] = hashlib.sha256(fh.read()).hexdigest()
    return out


def git_commit():
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=HERE, capture_output=True, text=True,
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def host(setting):
    return cl.Host(setting, None if setting == "none" else hl.pilot("nfw"))


def free_fall_time():
    """The pilot cloud's gas-only initial free-fall time (s), from M14's envelope file."""
    with open(ENVELOPES) as fh:
        return json.load(fh)["boundary_reported"]["t_ff_myr"]*MYR


def build(name):
    """Starting model for a named pilot run (plan physics.starting_profiles.pilot_profile)."""
    spec = RUNS[name]
    start = cl.pilot_cloud(spec["N"], density="uniform")
    return cl.build(start, host=host(spec["setting"])), start


def central_state(model):
    rho = model.density()
    return dict(t=model.t, steps=model.steps, n_c=float(rho[0]/eos.MASS_PER_H), T_c=float(model.T[0]),
                x2_c=float(model.x2[0]), xe_c=float(model.xe[0]), y1_c=float(model.y1[0]),
                y2_c=float(model.y2[0]))


class Ledger:
    """Plan ledger_all: |E(t) - E(0)| (halo term in the total when it acts) over
    max_t |E_grav(t) - E_grav(0)|. The ratio over the gas and halo potential together
    (the known-answer test's scale) is recorded beside it; qualification uses the first."""

    def __init__(self, model):
        e = model.energy()
        self.W0 = e["gravitational"]
        self.H0 = e["halo"] if model.host.acting else 0.
        self.dW = self.dWH = 0.
        self.worst = self.worst_with_halo = 0.

    def __call__(self, model):
        e = model.energy()
        h = e["halo"] if model.host.acting else 0.
        self.dW = max(self.dW, abs(e["gravitational"]-self.W0))
        self.dWH = max(self.dWH, abs(e["gravitational"]+h-self.W0-self.H0))
        dE = abs(e["total"]-model.E0)
        ratio = dE/max(self.dW, 1e-300)
        self.worst = max(self.worst, ratio)
        self.worst_with_halo = max(self.worst_with_halo, dE/max(self.dWH, 1e-300))
        return ratio


def seed_record(model, confirmed):
    """Plan pilot.seed at first confirmed support: tracked inner mass and radius, central
    rho and T, s(m) with M19's EOS, and the model-limited mass fraction with each shell's
    reasons."""
    if model.k != 0:
        raise ValueError("the pilot has no inactive inner shells")
    k = int(confirmed["tracked_inner_shells"])
    rho = model.density()
    m_edges = model.m_edge[:k+1]
    why = model.limitations(range(k))
    limited = np.array([bool(w) for w in why])
    dm = model.dm[:k]
    return dict(mass_msun=float(confirmed["tracked_inner_mass"]/cl.MSUN),
                radius_cm=float(confirmed["tracked_inner_radius"]),
                radius_rsun=float(confirmed["tracked_inner_radius"]/6.957e10),
                shells=k, rho_c=float(rho[0]), T_c=float(model.T[0]), n_c=float(rho[0]/eos.MASS_PER_H),
                support_time_s=float(confirmed["time"]),
                shell_mass_msun=(.5*(m_edges[:-1]+m_edges[1:])/cl.MSUN).tolist(),
                entropy_per_gram_over_R=model.entropy_profile(k).tolist(),
                model_limited_mass_fraction=float(np.sum(dm[limited])/np.sum(dm)),
                model_limited_reasons={str(j): w for j, w in enumerate(why) if w},
                saha_forced_shells=int(np.sum(model.saha_forced[:k])),
                support=dict((key, confirmed[key]) for key in (
                    "time", "window_start", "accumulated_sound_crossings", "core_shells", "core_mass",
                    "core_radius", "sound_crossing_time", "inner_max_mach", "inner_force_residual_rms",
                    "inner_viscous_fraction_rms", "outer_infall_mach", "outer_inward_flux")))


def run(name, out, *, resume=False, max_steps=MAX_STEPS, wall_seconds=WALL_SECONDS, log=sys.stdout):
    os.makedirs(out, exist_ok=True)
    ckpt = os.path.join(out, "checkpoint.pkl")
    model, start = build(name)
    t_ff = free_fall_time()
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
        tracker, ledger, history, resumes = c17.SupportTracker(), Ledger(model), [], 0
        np.savez(os.path.join(out, "initial.npz"), r=start["r"], v=start["v"], dm=start["dm"], j=start["j"])
    meta = dict(run=name, spec=RUNS[name], host=model.host.to_dict(), code=code_hashes(), commit=git_commit(),
                numpy=np.__version__, python=sys.version.split()[0], deadline_s=deadline, t_ff_s=t_ff,
                threads=os.environ.get("OPENBLAS_NUM_THREADS"))
    t0 = monotonic()
    last_ckpt = t0
    last_logn = np.log10(history[-1]["n_c"]) if history else np.log10(central_state(model)["n_c"])
    failure = None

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
        except ArithmeticError as exc:    # shell crossing or a step that cannot converge
            reason, failure = "failed", repr(exc)
            break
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
    finite = all(np.isfinite(getattr(model, a)).all() for a in ("r", "v", "T", "x2", "xe", "y1", "y2"))
    record()
    if reason not in ("confirmed_support", "failed"):
        checkpoint()
    model.save(os.path.join(out, "final_state.npz"))
    qualifies = reason != "failed" and finite and ledger.worst <= LEDGER
    seed = None
    if tracker.first_confirmed is not None:
        seed = seed_record(model, tracker.first_confirmed)
    result = dict(meta, reason=reason, failure=failure, finite=finite, qualifies=qualifies,
                  steps=model.steps, t_s=model.t, t_over_tff=model.t/t_ff, wall_s=wall(), resumes=resumes,
                  retries=model.retries, ledger_worst=ledger.worst, ledger_worst_with_halo=ledger.worst_with_halo,
                  energy=model.energy(), central=central_state(model), seed=seed)
    with open(os.path.join(out, "history.json"), "w") as fh:
        json.dump(history, fh)
    with open(os.path.join(out, "result.json"), "w") as fh:
        json.dump(result, fh, indent=1, default=float)
    with open(os.path.join(out, "tracker.pkl"), "wb") as fh:
        pickle.dump(tracker, fh)
    print(f"{name} ended: {reason} at step {model.steps}, t/tff {model.t/t_ff:.4f}", file=log, flush=True)
    return result


def _rel(a, b):
    return abs(a-b)/abs(a) if a is not None and b is not None else None


def score(results):
    """Plan scoring: convergence, model-limited labels, halo effect and fitness for M20,
    from qualifying runs only."""
    by = {r["run"]: r for r in results}

    def seed(name):
        r = by.get(name)
        return r["seed"] if r is not None and r["qualifies"] else None

    out = {}
    for s in SETTINGS:
        conv = {}
        for q in ("mass_msun", "radius_cm"):
            vals = {n: (seed(f"{s}_{n}") or {}).get(q) for n in RESOLUTIONS}
            diff = _rel(vals[2048], vals[1024])
            conv[q] = dict(values=vals, relative_difference_1024_2048=diff,
                           within_tolerance=diff is not None and diff <= CONVERGENCE)
        converged = all(conv[q]["within_tolerance"] for q in conv)
        limited = {}
        for n in (1024, 2048):
            sd = seed(f"{s}_{n}")
            f = None if sd is None else sd["model_limited_mass_fraction"]
            limited[n] = dict(fraction=f, model_limited=f is not None and f > MODEL_LIMITED)
        failed = []
        for n in (1024, 2048):
            r = by.get(f"{s}_{n}")
            if r is None or not r["qualifies"]:
                failed.append(f"{s}_{n} does not qualify")
            elif r["seed"] is None:
                failed.append(f"{s}_{n} reached no confirmed support")
        if not converged:
            failed.append("seed not converged")
        failed += [f"{s}_{n} seed model-limited" for n in (1024, 2048) if limited[n]["model_limited"]]
        out[s] = dict(convergence=conv, resolution_limited=not converged, model_limited=limited,
                      fit_for_m20=not failed, failed_conditions=failed)
    effect = {}
    for n in RESOLUTIONS:
        a, z = seed(f"acting_{n}"), seed(f"none_{n}")
        if a is None or z is None:
            effect[n] = None
            continue
        effect[n] = {q: dict(acting=a[q], none=z[q], ratio=a[q]/z[q])
                     for q in ("mass_msun", "radius_cm", "T_c", "support_time_s")}
    out["halo_effect"] = effect
    out["control_identity"] = {n: _control_identical(by.get(f"control_{n}"), by.get(f"none_{n}"))
                               for n in RESOLUTIONS}
    return out


def _control_identical(c, z):
    """Control against none: same end, step count and seed, bit for bit."""
    if c is None or z is None:
        return None
    keys = ("reason", "steps", "t_s", "central", "seed")
    return all(json.dumps(c[k], sort_keys=True) == json.dumps(z[k], sort_keys=True) for k in keys)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("run", choices=sorted(RUNS)+["score"])
    ap.add_argument("--out")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--max-steps", type=int, default=MAX_STEPS,
                    help="diagnostic probes only; pilot runs use the plan's 1e7")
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
