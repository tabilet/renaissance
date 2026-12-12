"""M17 phase 2 driver (plan.json phase_2, scoring B1-B3): restart a phase 1 end state,
replace the core with a sink at r_sink = 10 AU, and record the inflow until a stop.

    python -m experiments.m17.phase2 base_512                       # out: /mnt/project-files/m17/base_512_phase2
    python -m experiments.m17.phase2 base_512 --resume              # after a host interruption
    python -m experiments.m17.phase2 score --runs DIR1 DIR2 ...     # B1, B2 rotation and B3 sink terms

Physics lives in collapse.py (amended hash 7f5470f1..., plan amendment 3) and is imported,
never edited. This file builds the start, steps, records and scores. Progress lines show
time, steps and the time step only: the sink mass and the inflow rates are scored
quantities, so watching a run is not a look at its result.

Executor choices the plan leaves open, stated in the README:
- "5e6 steps" counts the steps taken in phase 2, not the phase 1 counter carried in the state;
- the sink's own rate is the sink mass history differenced between saved rows, so its
  time integral equals the sink mass gain by construction; collapse.inflow_rates,
  unchanged, gives None at 10 AU itself, since every active edge lies outside the sink;
- B3's window average is the mass gained between the first absorptions that reach each
  window edge, over the time between them.
"""
import argparse
import gzip
import hashlib
import json
import os
import pickle
import sys
from time import monotonic

import numpy as np

from experiments.m17 import collapse as cl, run

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = ("base_256", "base_512", "base_1024", "be_512")      # plan phase_2.runs
AMENDED_COLLAPSE = "7f5470f1"                               # plan amendment 3
SINK_RADIUS = 10*cl.AU
RADII = (10*cl.AU, 100*cl.AU, 1000*cl.AU, .1*cl.PC, 1*cl.PC)  # plan scoring.B1.measure
STOP_SINK_MSUN = 100.
STOP_AFTER = 1e6*cl.YEAR
MAX_STEPS = 5_000_000
WALL_SECONDS = 24*3600
BUDGET_LIMIT = 1e-10
SINK_INTEGRAL_LIMIT = 1e-3
LEDGER_LIMIT = 1e-2
ONSET_MSUN = 42.5                                           # S02's onset, the B2 rotation horizon
WINDOWS_MSUN = ((.1, 1.), (1., 10.), (10., 42.5))
HISTORY_EVERY = 1000
CHECKPOINT_SECONDS = 1800
OUT_ROOT = "/mnt/project-files/m17"
# Runs whose phase 1 ended without confirmed support (base_256, be_512): plan amendment 5
# (Peter, 2026-11-29, "Run all four") restarts them from their deadline end state with
# the same sink, as information only; B1 and B3 score base_512 and base_1024.
SEEDLESS_START = "information_only"
SCORED = ("base_512", "base_1024")


def sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def start_files(name, base=HERE):
    d = os.path.join(base, "runs", name)
    return dict(state=os.path.join(d, "final_state.npz"), initial=os.path.join(d, "initial.npz"),
                result=os.path.join(d, "result.json"))


def verify_start(name, base=HERE):
    """The phase 1 end state and initial grid must match the hashes taken on yixin."""
    want = {}
    with open(os.path.join(base, "runs", "SHA256SUMS")) as fh:
        for line in fh:
            digest, path = line.rstrip("\n").split("  ", 1)
            want[path] = digest
    out = {}
    for key, path in start_files(name, base).items():
        if key == "result":
            continue
        rel = os.path.relpath(path, base)
        got = sha256(path)
        if want.get(rel) != got:
            raise ValueError(f"{rel}: hash differs from runs/SHA256SUMS")
        out[rel] = got
    return out


def initial_gravity(initial):
    """W of the phase 1 starting grid, the ledger's reference (plan energy_ledger)."""
    r, v, dm = initial["r"], initial["v"], initial["dm"]
    ref = cl.Collapse(r, v, dm, physics=cl.Physics(eos="isothermal", sound_speed=1., chemistry=False,
                                                   radiation=False, lines=False))
    return ref.energy()["gravitational"]


class Ledger(run.Ledger):
    """run.Ledger with W(0) of the phase 1 start, and the largest |W - W(0)| reached so far."""

    def __init__(self, model, W0):
        self.W0 = W0
        self.dW = abs(model.energy()["gravitational"]-W0)
        self.worst = 0.


def budget(model, M0):
    """B1: initial mass = sink + bound infalling + bound outflowing + unbound."""
    e, vc = model.specific_energy()
    dm = model.dm[model.k:]
    bound = e < 0
    parts = dict(sink=model.sink_mass, bound_infalling=float(np.sum(dm[bound & (vc < 0)])),
                 bound_outflowing=float(np.sum(dm[bound & (vc >= 0)])), unbound=float(np.sum(dm[~bound])))
    total = parts["sink"]+parts["bound_infalling"]+parts["bound_outflowing"]+parts["unbound"]
    parts["closure"] = abs(total-M0)/M0
    return parts


def stop_reason(model, t_sink, phase2_steps, wall, *, max_steps=MAX_STEPS, wall_seconds=WALL_SECONDS):
    """Plan phase_2.stop, in its order."""
    if model.sink_mass >= STOP_SINK_MSUN*cl.MSUN:
        return "sink_mass_100"
    if model.t-t_sink >= STOP_AFTER:
        return "time_1myr"
    if model.k >= model.dm.size-1 or model.bound_infalling_mass() <= 0.:
        return "no_bound_infall"
    if phase2_steps >= max_steps:
        return "steps"
    if wall >= wall_seconds:
        return "wall"
    return None


def evolve(model, out, *, M0, W0, meta, resume=False, sink_radius=SINK_RADIUS, max_steps=MAX_STEPS,
           wall_seconds=WALL_SECONDS, history_every=HISTORY_EVERY, log=sys.stdout):
    """Create the sink (unless resuming), step to a stop, write the run record in out."""
    os.makedirs(out, exist_ok=True)
    ckpt = os.path.join(out, "checkpoint.pkl")
    wall_used, resumes = 0., 0
    if resume:
        with open(ckpt, "rb") as fh:
            saved = pickle.load(fh)
        if saved["code"] != meta["code"]:
            raise SystemExit("code changed since the checkpoint; this is a new attempt, not a resume")
        model = cl.Collapse.load(os.path.join(out, "checkpoint_state.npz"))
        ledger, history, wall_used = saved["ledger"], saved["history"], saved["wall_used"]
        t_sink, steps0, creation = saved["t_sink"], saved["steps0"], saved["creation"]
        resumes = saved["resumes"]+1
    else:
        t_sink, steps0 = model.t, model.steps
        model.create_sink(sink_radius)
        creation = dict(t=model.t, sink_mass=model.sink_mass, shells=model.k)
        ledger, history = Ledger(model, W0), []
    t0 = monotonic()
    last_ckpt = t0

    def wall():
        return wall_used+monotonic()-t0

    def record():
        b = budget(model, M0)
        row = dict(t=model.t, t_since_sink=model.t-t_sink, steps=model.steps-steps0, k=int(model.k),
                   sink_mass=model.sink_mass, dt=model.last_dt, retries=model.retries, ledger=ledger(model),
                   wall=wall(), budget=b, mdot={f"{R:.6e}": v for R, v in model.inflow_rates(RADII).items()})
        history.append(row)
        return row

    def checkpoint():
        model.save(os.path.join(out, "checkpoint_state.npz"))
        with open(ckpt+".tmp", "wb") as fh:
            pickle.dump(dict(code=meta["code"], ledger=ledger, history=history, wall_used=wall(),
                             resumes=resumes, t_sink=t_sink, steps0=steps0, creation=creation), fh)
        os.replace(ckpt+".tmp", ckpt)

    if not history:
        record()
    while True:
        reason = stop_reason(model, t_sink, model.steps-steps0, wall(), max_steps=max_steps,
                             wall_seconds=wall_seconds)
        if reason:
            break
        k = model.k
        model.step()
        if model.k != k or (model.steps-steps0) % history_every == 0:
            row = record()
            if (model.steps-steps0) % (10*history_every) == 0:
                print(f"{meta['run']} phase 2 step {row['steps']} t {row['t_since_sink']/cl.YEAR:.4e} yr "
                      f"dt {row['dt']:.3e} retries {row['retries']} wall {row['wall']:.0f}", file=log, flush=True)
        if monotonic()-last_ckpt >= CHECKPOINT_SECONDS:
            checkpoint()
            last_ckpt = monotonic()
    record()
    checkpoint()
    model.save(os.path.join(out, "final_state.npz"))
    result = dict(meta, phase=2, reason=reason, creation=creation, t_sink=t_sink, steps=model.steps-steps0,
                  t_since_sink=model.t-t_sink, wall_s=wall(), resumes=resumes, retries=model.retries,
                  ledger_worst=ledger.worst, energy=model.energy(), sink_mass=model.sink_mass,
                  absorbed=[list(a) for a in model.absorbed], b1=b1_closures(history, model, creation))
    result["qualification"] = qualify(result, model)
    with gzip.open(os.path.join(out, "history.json.gz"), "wt") as fh:
        json.dump(history, fh)
    with open(os.path.join(out, "result.json"), "w") as fh:
        json.dump(result, fh, indent=1, default=float)
    print(f"{meta['run']} phase 2 ended: {reason} after {result['steps']} steps", file=log, flush=True)
    return result


def b1_closures(history, model, creation):
    """B1 budget: the worst mass-budget closure over saved rows, and the sink's own rate
    from its mass history integrated over time against its mass gain (equal by
    construction; README)."""
    t = np.array([h["t"] for h in history])
    m = np.array([h["sink_mass"] for h in history])
    gain = m[-1]-creation["sink_mass"]
    rate = np.diff(m)/np.where(np.diff(t) > 0, np.diff(t), np.inf)
    integral = float(np.sum(rate*np.diff(t)))
    rel = (lambda x: abs(x-gain)/abs(gain) if gain else (0. if x == 0 else None))
    return dict(budget_worst=max(h["budget"]["closure"] for h in history),
                budget_within_limit=bool(max(h["budget"]["closure"] for h in history) <= BUDGET_LIMIT),
                sink_gain_msun=gain/cl.MSUN, sink_rate_integral_msun=integral/cl.MSUN,
                sink_integral_relative=rel(integral),
                sink_integral_within_limit=bool((rel(integral) or 0.) <= SINK_INTEGRAL_LIMIT),
                rate_recorded_to_stop=bool(len(history) > 1))


def qualify(result, state):
    """Plan qualification for phase 2: the energy ledger, the B1 closures, no shell
    crossing among active edges and no non-finite active state (phase1.WARM_START
    may be NaN on shells never in equilibrium, as in phase 1)."""
    k = int(state.k)
    bad = []
    for a in cl.Collapse._ARRAYS:
        x = np.asarray(getattr(state, a), dtype=float)
        x = x[k:] if a not in ("y",) else x[k:][np.asarray(state.equilibrium, bool)[k:]]
        if not np.all(np.isfinite(x)):
            bad.append(a)
    b1 = result["b1"]
    out = dict(ledger_worst=float(result["ledger_worst"]),
               ledger_within_limit=bool(result["ledger_worst"] <= LEDGER_LIMIT),
               non_finite=bad, radii_increasing=bool(np.all(np.diff(state.r[k+1:]) > 0)),
               budget_within_limit=b1["budget_within_limit"],
               sink_integral_within_limit=b1["sink_integral_within_limit"])
    out["qualifies"] = (out["ledger_within_limit"] and not bad and out["radii_increasing"]
                        and out["budget_within_limit"] and out["sink_integral_within_limit"])
    return out


def window_rates(absorbed, windows=WINDOWS_MSUN):
    """B3: mean sink rate (Msun/yr) between the first absorptions reaching each window edge."""
    times = np.array([a[1] for a in absorbed])
    mass = np.array([a[2] for a in absorbed])/cl.MSUN
    out = {}
    for lo, hi in windows:
        i, j = np.flatnonzero(mass >= lo), np.flatnonzero(mass >= hi)
        key = f"{lo:g}-{hi:g}"
        if not i.size or not j.size or times[j[0]] <= times[i[0]]:
            out[key] = None
            continue
        out[key] = float((mass[j[0]]-mass[i[0]])/((times[j[0]]-times[i[0]])/cl.YEAR))
    return out


def rotation_verdicts(absorbed, initial, seed_radius_cm, horizon_msun=ONSET_MSUN):
    """B2 angular momentum: for each v_edge, the largest centrifugal radius j^2 / (G m) of
    the shells absorbed until the sink reaches the horizon (or the stop), with m the
    enclosed mass at the shell centre as phase1.rotation uses, against the seed radius."""
    m_edge = np.r_[0., np.cumsum(initial["dm"])]
    shells = np.array([int(a[0]) for a in absorbed if a[2] <= horizon_msun*cl.MSUN] or [int(absorbed[0][0])])
    mc = .5*(m_edge[shells]+m_edge[shells+1])
    out = {}
    for v in run.V_EDGE_KMS:
        j = initial[f"j_{v:g}kms"][shells]
        rc = float(np.max(j*j/(cl.G*mc)))
        out[f"{v:g}"] = dict(max_centrifugal_radius_cm=rc, over_seed_radius=rc/seed_radius_cm,
                             verdict=("spherical applies" if rc < seed_radius_cm
                                      else "a disk forms; spherical tracks do not apply"))
    v = max(run.V_EDGE_KMS)
    out["largest_v_edge_kms_spherical"] = float(v/np.sqrt(out[f"{v:g}"]["over_seed_radius"]))
    out["shells"] = int(shells.size)
    return out


def score(results):
    """B1 pass/fail, B3 sink-rate windows (1024 against 512; 256 to 512 as information).
    Only qualified runs are scored (plan qualification)."""
    by = {r["run"]: r for r in results}
    by = {k: r for k, r in by.items() if r.get("qualification", {}).get("qualifies", True)}
    b1 = {k: by[k]["b1"] if k in by else None for k in ("base_512", "base_1024")}
    b1_pass = all(v is not None and v["budget_within_limit"] and v["sink_integral_within_limit"]
                  and v["rate_recorded_to_stop"] for v in b1.values())
    w = {k: window_rates(by[k]["absorbed"]) if k in by else {} for k in ("base_256", "base_512", "base_1024")}
    b3 = {}
    for lo, hi in WINDOWS_MSUN:
        key = f"{lo:g}-{hi:g}"
        hi_, mid, lo_ = (w[k].get(key) for k in ("base_1024", "base_512", "base_256"))
        diff = abs(hi_-mid)/abs(hi_) if hi_ is not None and mid is not None else None
        b3[key] = dict(values=dict(base_256=lo_, base_512=mid, base_1024=hi_), relative_difference_512_1024=diff,
                       within_tolerance=(diff is not None and diff <= run.B3_TOLERANCE),
                       relative_difference_256_512=(abs(mid-lo_)/abs(mid) if mid is not None and lo_ is not None
                                                    else None))
    return dict(b1=dict(runs=b1, passes=b1_pass), b3_sink_windows=b3,
                sink_rate_resolution_limited=not all(v["within_tolerance"] for v in b3.values()))


def code_hashes():
    out = run.code_hashes()
    out["phase2.py"] = sha256(os.path.join(HERE, "phase2.py"))
    return out


def start(name, out, *, resume=False, base=HERE, **kw):
    if name not in RUNS:
        raise SystemExit(f"{name} is not in plan phase_2.runs")
    files = verify_start(name, base)
    paths = start_files(name, base)
    with open(paths["result"]) as fh:
        p1 = json.load(fh)
    if p1["seed"] is None and SEEDLESS_START != "information_only":
        raise SystemExit(f"{name} reached no confirmed support in phase 1; what phase 2 does with it "
                         "awaits Peter's decision (M17 row 5)")
    code = code_hashes()
    if not code["collapse.py"].startswith(AMENDED_COLLAPSE):
        raise SystemExit("collapse.py is not the amended module (plan amendment 3)")
    initial = np.load(paths["initial"])
    model = cl.Collapse.load(paths["state"])
    import scipy
    meta = dict(run=name, code=code, commit=run.git_commit(), start_files=files, phase1_reason=p1["reason"],
                python=sys.version.split()[0], numpy=np.__version__, scipy=scipy.__version__,
                sink_radius_cm=SINK_RADIUS, seed=p1["seed"] and {k: p1["seed"][k] for k in ("mass_msun", "radius_cm")},
                role="scored" if name in SCORED else "information only (plan amendment 5)",
                start=("first confirmed support" if p1["seed"] else "phase 1 deadline end state, no seed"))
    return evolve(model, out, M0=float(np.sum(initial["dm"])), W0=initial_gravity(initial), meta=meta,
                  resume=resume, **kw)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("run", choices=list(RUNS)+["score"])
    ap.add_argument("--out")
    ap.add_argument("--resume", action="store_true")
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
    start(a.run, a.out or os.path.join(OUT_ROOT, f"{a.run}_phase2"), resume=a.resume)


if __name__ == "__main__":
    main()
