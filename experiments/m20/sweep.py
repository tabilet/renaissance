"""M20 sweep driver (sweep-plan.json): one named run from its starting cloud to first confirmed
support (the seed phase), then, in the same run, M17's 10 AU sink and the inflow onto it until
the supply ends or a deadline (the inflow phase).

    python -m experiments.m20.sweep run base --out /mnt/project-files/m20/sweep/base
    python -m experiments.m20.sweep run NAME --out DIR --resume       # same attempt, continued
    python -m experiments.m20.sweep hostcheck --out DIR               # 2,000 baseline steps
    python -m experiments.m20.sweep hostcompare DIR_A DIR_B           # the two hosts agree?
    python -m experiments.m20.sweep list [--machine cloud|yixin|dots] # the plan's runs

Physics is M19's with the recheck's H- free-free treatment (experiments/m20/collapse.py);
M17, M19 and the recheck modules are imported, never edited. This driver adds no physics
term. It fixes, for the sweep only (FND-06):
- R1: the radiation temperature limit (Numerics.max_fractional_T_change, 0.1) is enforced on
  the accepted step: a step whose radiation changed some shell's temperature by more than the
  limit is undone and retried at half the time step, up to T_LIMIT_HALVINGS (40) times;
- R2, R3: the checkpoint is one file, written atomically, that binds the run's identity (name,
  spec, plan hash) and the code hashes, as the recheck's does;
- R4: binding uses the halo's true potential Phi(r) = psi(r) + Phi(0) (zero at infinity), not
  the shifted psi(r) the work ledger uses; the gas-only binding is recorded beside it.
Progress lines carry no scored quantity (no seed mass, radius, label, sink mass or rate).

Sweep amendment 4 (2026-12-05, sweep-amendments.json): the inflow record's rates are None at every
radius once the sink holds every shell but the outermost (no interior active edge is left), where
M17's inflow_rates fails on an empty edge set; and a run whose checkpoint carries the code identity
before this amendment (prior_code_hashes) resumes under it as the same attempt, the crossing
recorded. Nothing else changes.
"""
import argparse
import hashlib
import io
import json
import os
import pickle
import sys
from math import pi, sqrt
from time import monotonic

import numpy as np

from experiments.m17 import collapse as c17
from experiments.m19 import collapse as cl19, eos, halo as hl, run as rn
from experiments.m20 import collapse as cl20, opacity as o20, recheck as rc

HERE = os.path.dirname(os.path.abspath(__file__))
PLAN = os.path.join(HERE, "sweep-plan.json")
M20_CODE = ("opacity.py", "collapse.py", "sweep.py", "sweepscore.py")
ENVELOPES_SHA256 = "7b4c685ad6429390e5f1fec91b03451fa6fe142e1843cc7b5757fdf72fccbc4f"
G = c17.G
MSUN = c17.MSUN
PC = c17.PC
YEAR = c17.YEAR
Z_HALO = 23.794245570062          # the baseline's redshift, for r_200 only (plan cloud_baseline)

DEADLINE_FREE_FALL = 3.           # plan phases.seed and phases.inflow, in the cloud's own t_ff
MAX_STEPS = 10_000_000
SEED_WALL_HOURS = {1024: 48, 2048: 48, 3072: 72}
INFLOW_WALL_HOURS = 24
SINK_RADIUS = 10*c17.AU           # M17 phase 2
RADII = (10*c17.AU, 100*c17.AU, 1000*c17.AU, .1*PC, 1*PC)
HISTORY_EVERY = rn.HISTORY_EVERY
CHECKPOINT_SECONDS = rn.CHECKPOINT_SECONDS
LEDGER = rn.LEDGER
HOSTCHECK_STEPS = 2000
HOSTCHECK_TOLERANCE = 1e-9
AMENDMENT4_PRIOR = {             # sweep amendment 4: the driver and scorer hashes before it
    "m20/sweep.py": "82220939477e5d799d4b6b81476ad138d68706b07647b8f1f09e77722bcccc33",
    "m20/sweepscore.py": "7809a2741960dfe292210c9db1d3950dc966d64d4265d377e3f8bb9b7c31214a"}
T_LIMIT_HALVINGS = 40             # FND-06 R1: retries of a step that breaks the temperature limit

# --- the plan's points (sweep-plan.json points) ------------------------------------------
ONE_AT_A_TIME = {
    "base": {},
    "n1e3": dict(n_H=1e3),
    "n1e5": dict(n_H=1e5),
    "T200": dict(T=200.),
    "T600": dict(T=600.),
    "v0": dict(v_kms=0.),
    "v2p5": dict(v_kms=-2.5),
    "M4750": dict(mass_msun=4750.),
    "M76000": dict(mass_msun=76000.),
}
M13_STATES = ("low_initial_H2", "low_initial_and_incoming_H2", "turbulent_support", "warmer_incoming_gas",
              "no_incoming_coherent_speed")
HALOS = {
    "pilot": ("nfw", 1e6, 2.),
    "c10": ("nfw", 1e6, 10.),
    "m1e7": ("nfw", 1e7, 2.),
}
POINTS = {name: dict(cloud=name, setting="none", halo=None) for name in list(ONE_AT_A_TIME)+list(M13_STATES)}
POINTS.update({
    "base_acting": dict(cloud="base", setting="acting", halo="pilot"),
    "base_acting_c10": dict(cloud="base", setting="acting", halo="c10"),
    "base_acting_m1e7": dict(cloud="base", setting="acting", halo="m1e7"),
    "base_control": dict(cloud="base", setting="control", halo="pilot"),
    "n1e3_acting": dict(cloud="n1e3", setting="acting", halo="pilot"),
    "n1e5_acting": dict(cloud="n1e5", setting="acting", halo="pilot"),
})
CONVERGENCE_POINTS = ("base", "base_acting", "n1e3", "n1e5")
SENSITIVITY_POINTS = ("n1e5", "base_acting_c10")


def _spec(point, N=2048, scale=o20.CENTRAL, machine="cloud"):
    p = POINTS[point]
    return dict(point=point, cloud=p["cloud"], setting=p["setting"], halo=p["halo"], N=N, hm_ff_scale=scale,
                seed_wall_hours=SEED_WALL_HOURS.get(N, 48), inflow_wall_hours=INFLOW_WALL_HOURS, machine=machine)


# plan runs_and_limits.host (amendment 1): every run's machine, fixed before any run
YIXIN_POINTS = ("base_acting_c10", "base_acting_m1e7")
DOTS_POINTS = M13_STATES+("n1e3_acting", "n1e5_acting")
MACHINES = ("cloud", "yixin", "dots")
RUNS = {}
for _p in POINTS:
    RUNS[_p] = _spec(_p, machine="yixin" if _p in YIXIN_POINTS else "dots" if _p in DOTS_POINTS else "cloud")
for _p in CONVERGENCE_POINTS:
    for _N in (1024, 3072):
        RUNS[f"{_p}_{_N}"] = _spec(_p, N=_N, machine="yixin")
for _p in SENSITIVITY_POINTS:
    for _s, _tag in ((0., "x0"), (10., "x10")):
        RUNS[f"{_p}_{_tag}"] = _spec(_p, scale=_s, machine="dots")


def sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def code_hashes():
    """M19's code hashes (its frozen modules, its driver and the M17 modules) plus M20's."""
    out = rn.code_hashes()
    for name in M20_CODE:
        out["m20/"+name] = sha256(os.path.join(HERE, name))
    return out


def prior_code_hashes():
    """The code identity before sweep amendment 4: today's other hashes, the driver's and scorer's earlier ones."""
    return dict(code_hashes(), **AMENDMENT4_PRIOR)


def inflow_rates(model):
    """Sweep amendment 4: M17's rates, or None at every radius when no interior active edge is left."""
    if model.k >= model.dm.size-1:
        return {R: None for R in RADII}
    return model.inflow_rates(RADII)


def plan_hash():
    return sha256(PLAN)


# --- clouds (plan cloud_baseline, points) -------------------------------------------------
def _envelopes():
    if sha256(rn.ENVELOPES) != ENVELOPES_SHA256:
        raise ValueError("experiments/m14/envelopes.json does not match the plan")
    with open(rn.ENVELOPES) as fh:
        return json.load(fh)


def _state_values(s):
    return dict(mass_msun=s["mass_msun"], radius_pc=s["radius_pc"], T=s["T_K"], v_kms=s["radial_velocity_kms"],
                x2=s["x_H2"], xe=s["x_e"])


def cloud_values(name):
    """Mass (Msun), radius (pc), T (K), edge velocity (km/s), x_H2 and x_e of a named cloud."""
    env = _envelopes()
    base = _state_values(env["boundary_reported"])
    if name in M13_STATES:
        alt = {a["name"]: a for a in env["matched_envelope_alternatives"]}[name]
        return _state_values(alt["envelope_state"])
    change = ONE_AT_A_TIME[name]
    out = dict(base)
    n0 = env["boundary_reported"]["n_H_cm3"]
    if "n_H" in change:                       # fixed mass
        out["radius_pc"] = base["radius_pc"]*(n0/change["n_H"])**(1/3)
    if "mass_msun" in change:                 # fixed density
        out["mass_msun"] = change["mass_msun"]
        out["radius_pc"] = base["radius_pc"]*(change["mass_msun"]/base["mass_msun"])**(1/3)
    for key in ("T", "v_kms"):
        if key in change:
            out[key] = change[key]
    return out


def free_fall_time(name):
    """The cloud's own gas-only initial free-fall time (s), sqrt(3 pi / (32 G rho))."""
    c = cloud_values(name)
    rho = c["mass_msun"]*MSUN/(4*pi/3*(c["radius_pc"]*PC)**3)
    return sqrt(3*pi/(32*G*rho))


def start(name, N):
    c = cloud_values(name)
    return cl19.cloud(N, mass=c["mass_msun"]*MSUN, radius=c["radius_pc"]*PC, T=c["T"], x2=c["x2"], xe=c["xe"],
                      density="uniform", v_edge=c["v_kms"]*1e5)


def host(spec):
    if spec["setting"] == "none":
        return cl19.Host("none", None)
    profile, m200, c = HALOS[spec["halo"]]
    return cl19.Host(spec["setting"], hl.Halo.at_redshift(profile, m200, c, Z_HALO))


# --- the sweep's Collapse: accepted-step temperature limit and true-potential binding -------
class Collapse(cl20.Collapse):
    _SCALARS = cl20.Collapse._SCALARS+("T_retries",)

    def __init__(self, *args, **kw):
        self.T_retries = 0
        super().__init__(*args, **kw)

    def _snapshot(self):
        return dict(arrays={a: np.array(getattr(self, a), copy=True) for a in self._ARRAYS},
                    scalars={a: getattr(self, a) for a in self._SCALARS},
                    absorbed=list(self.absorbed), sink_radius=self.sink_radius,
                    rho_inner=getattr(self, "rho_inner", None))

    def _restore(self, snap):
        for a, x in snap["arrays"].items():
            setattr(self, a, x)
        for a, x in snap["scalars"].items():
            setattr(self, a, x)
        self.absorbed = snap["absorbed"]
        self.sink_radius = snap["sink_radius"]
        if snap["rho_inner"] is None:
            self.__dict__.pop("rho_inner", None)
        else:
            self.rho_inner = snap["rho_inner"]

    def step(self, dt=None):
        """M17's step, undone and retried at half the time step while its radiation changed
        some shell's temperature by more than the limit (FND-06 R1)."""
        dt = self.timestep() if dt is None else dt
        limit = self.nu.max_fractional_T_change
        for attempt in range(T_LIMIT_HALVINGS+1):
            snap = self._snapshot()
            taken = super().step(dt)
            if self.dT_frac <= limit:
                return taken
            if attempt == T_LIMIT_HALVINGS:
                raise ArithmeticError(f"radiation changed T by {self.dT_frac:.3g} after "
                                      f"{T_LIMIT_HALVINGS} halvings")
            T_retries = self.T_retries+1
            self._restore(snap)
            self.T_retries = T_retries
            dt = .5*dt
        raise AssertionError("unreachable")

    def halo_potential(self, r):
        """Phi(r), zero at infinity; zero when the halo does not act."""
        if not self.host.acting:
            return np.zeros_like(np.asarray(r, dtype=float))
        h = self.host.halo
        return h.psi(r)+h.phi0()

    def gas_specific_energy(self):
        """M19's per-shell specific energy without any halo term (gas self-binding)."""
        k = self.k
        vc = .5*(self.v[k:-1]+self.v[k+1:])
        rc = .5*(self.r[k:-1]+self.r[k+1:])
        e, _ = super().specific_energy()
        if self.host.acting:
            e = e-self.host.halo.psi(rc)
        return e, vc

    def specific_energy(self):
        """Escape energy per shell: the gas terms plus the halo's true potential Phi(r) at the
        shell centre when the halo acts (FND-06 R4). Bound means negative."""
        e, vc = self.gas_specific_energy()
        k = self.k
        rc = .5*(self.r[k:-1]+self.r[k+1:])
        return e+self.halo_potential(rc), vc

    def bound_infalling_mass(self):
        e, vc = self.specific_energy()
        return float(np.sum(self.dm[self.k:][(e < 0) & (vc < 0)]))

    @classmethod
    def load(cls, path):
        self = super().load(path)
        if not hasattr(self, "T_retries"):
            self.T_retries = 0
        return self


def build(spec):
    s = start(spec["cloud"], spec["N"])
    model = Collapse(s["r"], s["v"], s["dm"], T=s["T"], x2=s["x2"], xe=s["xe"], host=host(spec),
                     hm_ff_scale=spec["hm_ff_scale"])
    return model, s


def budget(model, M0):
    """Initial mass = sink + bound infalling + bound outflowing + unbound, bound by escape
    energy; the gas-only bound infalling mass beside it."""
    e, vc = model.specific_energy()
    eg, _ = model.gas_specific_energy()
    dm = model.dm[model.k:]
    bound = e < 0
    parts = dict(sink=model.sink_mass, bound_infalling=float(np.sum(dm[bound & (vc < 0)])),
                 bound_outflowing=float(np.sum(dm[bound & (vc >= 0)])), unbound=float(np.sum(dm[~bound])),
                 gas_bound_infalling=float(np.sum(dm[(eg < 0) & (vc < 0)])))
    total = parts["sink"]+parts["bound_infalling"]+parts["bound_outflowing"]+parts["unbound"]
    parts["closure"] = abs(total-M0)/M0
    return parts


def _state_bytes(model):
    buf = io.BytesIO()
    model.save(buf)
    return buf.getvalue()


def _seed(model, confirmed):
    seed = rn.seed_record(model, confirmed)
    k = seed["shells"]
    why = model.limitations(range(k), rule="m20")
    limited = np.array([bool(w) for w in why])
    dm = model.dm[:k]
    seed["m20_rule"] = dict(model_limited_mass_fraction=float(np.sum(dm[limited])/np.sum(dm)),
                            model_limited_reasons={str(j): w for j, w in enumerate(why) if w})
    return seed


def _finite(model):
    return bool(all(np.isfinite(getattr(model, a)[model.k:]).all() for a in ("r", "v", "T", "x2", "xe", "y1", "y2")))


def run(name, out, *, resume=False, spec=None, max_steps=MAX_STEPS, seed_wall=None, inflow_wall=None,
        inflow_max_steps=MAX_STEPS, log=sys.stdout):
    """One sweep run. spec defaults to RUNS[name]; the tests pass smaller limits."""
    spec = dict(RUNS[name] if spec is None else spec)
    seed_wall = spec["seed_wall_hours"]*3600 if seed_wall is None else seed_wall
    inflow_wall = spec["inflow_wall_hours"]*3600 if inflow_wall is None else inflow_wall
    full = (max_steps >= MAX_STEPS and seed_wall >= spec["seed_wall_hours"]*3600
            and inflow_wall >= spec["inflow_wall_hours"]*3600 and inflow_max_steps >= MAX_STEPS)
    identity = dict(run=name, spec=spec, plan_sha256=plan_hash())
    os.makedirs(out, exist_ok=True)
    ckpt = os.path.join(out, "checkpoint.pkl")
    model, s0 = build(spec)
    M0 = float(np.sum(model.dm))
    t_ff = free_fall_time(spec["cloud"])
    deadline = DEADLINE_FREE_FALL*t_ff
    if resume:
        with open(ckpt, "rb") as fh:
            saved = pickle.load(fh)
        crossed = saved["code"] != code_hashes()
        if crossed and saved["code"] != prior_code_hashes():
            raise SystemExit("code changed since the checkpoint; this is a new attempt, not a resume")
        if saved["identity"] != identity:
            raise SystemExit("the checkpoint belongs to another run, spec or plan")
        if saved.get("ended"):
            raise SystemExit(f"the run already ended ({saved['ended']}); a deadline end is never resumed")
        model = Collapse.load(io.BytesIO(saved["state"]))
        st = saved["run_state"]
        st["resumes"] += 1
        if crossed:
            st.setdefault("code_crossings", []).append(
                dict(amendment=4, resume=st["resumes"], phase=st["phase"], steps=int(model.steps)))
    else:
        if os.path.exists(ckpt):
            raise SystemExit(f"{out} already holds a checkpoint; resume it or use a new directory")
        np.savez(os.path.join(out, "initial.npz"), r=s0["r"], v=s0["v"], dm=s0["dm"], j=s0["j"])
        st = dict(phase="seed", tracker=c17.SupportTracker(), ledger=rn.Ledger(model), seed_history=[],
                  inflow_history=[], seed_wall=0., inflow_wall=0., resumes=0, seed_reason=None, seed=None,
                  seed_failure=None, seed_finite=None, seed_ledger=None, creation=None, inflow_reason=None,
                  inflow_failure=None, steps0=None)
    meta = dict(identity, host=model.host.to_dict(), code=code_hashes(), commit=rn.git_commit(),
                numpy=np.__version__, python=sys.version.split()[0], t_ff_s=t_ff, deadline_s=deadline,
                seed_wall_limit_s=seed_wall, inflow_wall_limit_s=inflow_wall,
                threads=os.environ.get("OPENBLAS_NUM_THREADS"), mass_g=M0)
    t0 = monotonic()
    last_ckpt = t0
    base_wall = st["seed_wall"] if st["phase"] == "seed" else st["inflow_wall"]
    tracker, ledger = st["tracker"], st["ledger"]

    def diagnostic(reason):
        """A stop at a test's own lower step or wall limit is not a plan deadline."""
        return reason in ("deadline_steps", "deadline_wall") and not full

    def wall():
        return base_wall+monotonic()-t0

    def seed_row():
        row = rn.central_state(model)
        d = tracker.old or {}
        row.update(dt=model.last_dt, retries=model.retries, T_retries=model.T_retries, ledger=ledger(model),
                   wall=wall(), radiated=model.radiated, qualifies=bool(d.get("qualifies", False)),
                   crossings=tracker.continuous)
        st["seed_history"].append(row)
        return row

    def inflow_row():
        row = dict(t=model.t, t_since_sink=model.t-st["creation"]["t"], steps=model.steps-st["steps0"],
                   k=int(model.k), sink_mass=model.sink_mass, dt=model.last_dt, retries=model.retries,
                   T_retries=model.T_retries, ledger=ledger(model), wall=wall(), budget=budget(model, M0),
                   mdot={f"{R:.6e}": v for R, v in inflow_rates(model).items()})
        st["inflow_history"].append(row)
        return row

    def checkpoint(ended=None):
        if st["phase"] == "seed":
            st["seed_wall"] = wall()
        elif st["phase"] == "inflow":
            st["inflow_wall"] = wall()
        blob = dict(code=code_hashes(), identity=identity, state=_state_bytes(model), run_state=st, ended=ended)
        with open(ckpt+".tmp", "wb") as fh:
            pickle.dump(blob, fh)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(ckpt+".tmp", ckpt)

    # --- seed phase -------------------------------------------------------------------
    if st["phase"] == "seed":
        if not st["seed_history"]:
            tracker.update(model, 0.)
            seed_row()
            checkpoint()
        last_logn = np.log10(st["seed_history"][-1]["n_c"])
        reason = failure = None
        while reason is None:
            if tracker.first_confirmed is not None:
                reason = "confirmed_support"
            elif model.t >= deadline:
                reason = "deadline_time"
            elif model.steps >= max_steps:
                reason = "deadline_steps"
            elif wall() >= seed_wall:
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
            if model.steps % HISTORY_EVERY == 0 or abs(logn-last_logn) >= rn.HISTORY_DLOGN:
                row = seed_row()
                last_logn = logn
                if model.steps % (10*HISTORY_EVERY) == 0:
                    print(f"{name} seed step {row['steps']} t/tff {row['t']/t_ff:.4f} log n_c {logn:.3f} "
                          f"T_c {row['T_c']:.1f} dt {row['dt']:.3e} retries {row['retries']}+{row['T_retries']} "
                          f"wall {row['wall']:.0f}", file=log, flush=True)
            if monotonic()-last_ckpt >= CHECKPOINT_SECONDS:
                checkpoint()
                last_ckpt = monotonic()
        seed_row()
        st.update(seed_reason=reason, seed_failure=failure, seed_finite=_finite(model), seed_ledger=ledger.worst,
                  seed_wall=wall())
        print(f"{name} seed phase ended: {reason} at step {model.steps}, t/tff {model.t/t_ff:.4f}",
              file=log, flush=True)
        if diagnostic(reason):
            pass                              # a test-sized stop: the phase may be resumed
        elif reason == "confirmed_support":
            st["seed"] = _seed(model, tracker.first_confirmed)
            model.save(os.path.join(out, "seed_state.npz"))
            st["phase"] = "inflow"
            st["steps0"] = model.steps
            k_before = model.k
            model.create_sink(SINK_RADIUS)
            st["creation"] = dict(t=model.t, sink_mass=model.sink_mass, shells=int(model.k), shells_before=k_before)
            base_wall, t0 = 0., monotonic()
            inflow_row()
            checkpoint()
            last_ckpt = monotonic()
        else:
            st["phase"] = "done"

    # --- inflow phase -----------------------------------------------------------------
    if st["phase"] == "inflow":
        t_sink = st["creation"]["t"]
        reason = failure = None
        while reason is None:
            if model.k >= model.dm.size-1 or model.bound_infalling_mass() <= 0.:
                reason = "supply_end"
            elif model.t-t_sink >= deadline:
                reason = "deadline_time"
            elif model.steps-st["steps0"] >= inflow_max_steps:
                reason = "deadline_steps"
            elif wall() >= inflow_wall:
                reason = "deadline_wall"
            if reason:
                break
            k = model.k
            try:
                model.step()
            except ArithmeticError as exc:
                reason, failure = "failed", repr(exc)
                break
            n2 = model.steps-st["steps0"]
            if model.k != k or n2 % HISTORY_EVERY == 0:
                row = inflow_row()
                if n2 % (10*HISTORY_EVERY) == 0:
                    print(f"{name} inflow step {row['steps']} t {row['t_since_sink']/YEAR:.4e} yr dt {row['dt']:.3e} "
                          f"retries {row['retries']}+{row['T_retries']} wall {row['wall']:.0f}", file=log, flush=True)
            if monotonic()-last_ckpt >= CHECKPOINT_SECONDS:
                checkpoint()
                last_ckpt = monotonic()
        inflow_row()
        st.update(inflow_reason=reason, inflow_failure=failure, inflow_wall=wall(),
                  phase="inflow" if diagnostic(reason) else "done")
        print(f"{name} inflow phase ended: {reason} at step {model.steps-st['steps0']}", file=log, flush=True)

    # --- record -----------------------------------------------------------------------
    checkpoint(ended=(st["inflow_reason"] or st["seed_reason"]) if st["phase"] == "done" else None)
    model.save(os.path.join(out, "final_state.npz"))
    seed_q = bool(st["seed_reason"] != "failed" and st["seed_finite"] and st["seed_ledger"] <= LEDGER)
    inflow = None
    if st["creation"] is not None:
        t_sink = st["creation"]["t"]
        hist = st["inflow_history"]
        supply_end = model.t-t_sink if st["inflow_reason"] == "supply_end" else None
        inflow = dict(reason=st["inflow_reason"], failure=st["inflow_failure"], creation=st["creation"],
                      steps=model.steps-st["steps0"], t_since_sink_s=model.t-t_sink, wall_s=st["inflow_wall"],
                      sink_mass_msun=model.sink_mass/MSUN, supply_end_s=supply_end,
                      supply_end_lower_bound_s=None if supply_end is not None else model.t-t_sink,
                      final_budget=hist[-1]["budget"],
                      qualifies=bool(st["inflow_reason"] != "failed" and _finite(model) and ledger.worst <= LEDGER),
                      ledger_worst=ledger.worst)
    result = dict(meta, seed_reason=st["seed_reason"], seed_failure=st["seed_failure"], seed_qualifies=seed_q,
                  seed_finite=st["seed_finite"], seed_ledger_worst=st["seed_ledger"], seed_wall_s=st["seed_wall"],
                  seed_steps=st["seed_history"][-1]["steps"], seed=st["seed"], inflow=inflow,
                  resumes=st["resumes"], code_crossings=st.get("code_crossings", []), retries=model.retries, T_retries=model.T_retries,
                  ledger_worst=ledger.worst, ledger_worst_with_halo=ledger.worst_with_halo, energy=model.energy())
    with open(os.path.join(out, "history.json"), "w") as fh:
        json.dump(dict(seed=st["seed_history"], inflow=st["inflow_history"]), fh)
    with open(os.path.join(out, "result.json"), "w") as fh:
        json.dump(result, fh, indent=1, default=float)
    with open(os.path.join(out, "tracker.pkl"), "wb") as fh:
        pickle.dump(tracker, fh)
    print(f"{name} ended", file=log, flush=True)
    return result


# --- host check (plan runs_and_limits.host.cross_host) -------------------------------------
HOSTCHECK_FIELDS = ("r", "v", "u", "T", "x2", "xe", "xm", "y1", "y2")


def hostcheck(out, steps=HOSTCHECK_STEPS, N=2048):
    """The baseline's first `steps` steps, saved for comparison across hosts, with the step time
    and peak memory that this machine took (plan runs_and_limits.host.cross_host)."""
    import platform
    import resource
    model, _ = build(_spec("base", N=N))
    t0 = monotonic()
    for _ in range(steps):
        model.step()
    seconds = monotonic()-t0
    os.makedirs(out, exist_ok=True)
    model.save(os.path.join(out, "hostcheck.npz"))
    info = dict(steps=model.steps, t=model.t, N=N, code=code_hashes(), plan_sha256=plan_hash(),
                numpy=np.__version__, python=sys.version.split()[0], T_retries=model.T_retries,
                retries=model.retries, wall_seconds=seconds, ms_per_step=1e3*seconds/max(steps, 1),
                peak_rss_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024.,
                machine=platform.machine(), processor=platform.processor(), cpus=os.cpu_count(),
                openblas_threads=os.environ.get("OPENBLAS_NUM_THREADS"))
    with open(os.path.join(out, "hostcheck.json"), "w") as fh:
        json.dump(info, fh, indent=1)
    return info


def hostcompare(a, b, tolerance=HOSTCHECK_TOLERANCE):
    ma = Collapse.load(os.path.join(a, "hostcheck.npz"))
    mb = Collapse.load(os.path.join(b, "hostcheck.npz"))
    worst = {}
    for f in HOSTCHECK_FIELDS:
        x, y = getattr(ma, f), getattr(mb, f)
        scale = np.maximum(np.abs(x), np.abs(y))
        with np.errstate(invalid="ignore", divide="ignore"):
            d = np.where(scale > 0, np.abs(x-y)/scale, 0.)
        worst[f] = float(np.max(d))
    same = ma.steps == mb.steps and abs(ma.t-mb.t) <= tolerance*abs(ma.t)
    return dict(worst=worst, steps=(ma.steps, mb.steps), agree=bool(same and max(worst.values()) <= tolerance),
                tolerance=tolerance)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("name", choices=sorted(RUNS))
    r.add_argument("--out", required=True)
    r.add_argument("--resume", action="store_true")
    h = sub.add_parser("hostcheck")
    h.add_argument("--out", required=True)
    c = sub.add_parser("hostcompare")
    c.add_argument("a")
    c.add_argument("b")
    li = sub.add_parser("list")
    li.add_argument("--machine", choices=MACHINES)
    a = ap.parse_args(argv)
    if a.cmd == "run":
        run(a.name, a.out, resume=a.resume)
    elif a.cmd == "hostcheck":
        print(json.dumps(hostcheck(a.out), indent=1))
    elif a.cmd == "hostcompare":
        out = hostcompare(a.a, a.b)
        print(json.dumps(out, indent=1))
        if not out["agree"]:
            raise SystemExit(1)
    else:
        for name, s in RUNS.items():
            if a.machine in (None, s["machine"]):
                print(name, s["machine"], s["N"], s["hm_ff_scale"])


if __name__ == "__main__":
    main()
