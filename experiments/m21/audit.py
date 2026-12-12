"""M21 Tier A: an independent audit of M20's saved artifacts (experiments/m21/plan.json).

Imports nothing from experiments/ (plan.json independence.audit_module). Reads .npz with
NumPy (allow_pickle False), .json with the standard library, and the tracker pickles through
a data-only decoder that knows two class names and builds inert records. A4, the opacity
bookkeeping, lives in audit_opacity.py and runs separately (it needs M20's pinned opacity
modules and SciPy); its output is merged here when present.

Run from the repository root:  python -m experiments.m21.audit [--a4 PATH] [--out PATH]
"""
import argparse
import hashlib
import io
import json
import math
import os
import pickle
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
M20 = os.path.join(ROOT, "experiments", "m20")
RUNS = os.path.join(M20, "sweep-runs")

# --- constants (cgs). Values as M20's modules define them; m_p is CODATA 2022 (SciPy's
# scipy.constants.m_p); every quantity here depends on it only through MASS_PER_H, at 1e-9. ---
G = 6.67430e-8
KB = 1.380649e-16
EV = 1.602176634e-12
M_P = 1.67262192595e-24
HE = .083
MASS_PER_H = M_P*(1+4*HE)
E_DISS = 4.48*EV
CHI_H = 13.598434*EV
CHI_HM = .754195*EV
CHI_HE1 = 24.587389*EV
CHI_HE2 = 54.417763*EV
MSUN = 1.98847e33
AU = 1.495978707e13
YEAR = 365.25*86400
VOL = 4*math.pi/3
U = 2.**-53

# --- plan.json tolerances ---------------------------------------------------------------
FLOORS = dict(mass=1e15, radius=1., time=1e-3, velocity=1e-6, density=1e-30, temperature=1e-6,
              energy=1., rate=1e10, dimensionless=1e-12)
REL = 1e-9


def close(a, b, kind):
    """plan tolerances.direct: |a - b| <= floor + 1e-9 |b|."""
    return abs(a-b) <= FLOORS[kind]+REL*abs(b)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path):
    with open(path) as f:
        return json.load(f)


def load_state(path):
    z = np.load(path, allow_pickle=False)
    meta = json.loads(str(z["meta"]))
    return {k: z[k] for k in z.files if k != "meta"}, meta


# --- data-only tracker decoder (plan independence.tracker_decoder) ----------------------
ALLOWED = {("experiments.m17.collapse", "SupportTracker"): "SupportTracker",
           ("experiments.m14.spatial", "Config"): "Config"}
SAFE_BUILTINS = {"dict", "list", "tuple", "set", "frozenset", "float", "int", "bool", "str", "complex"}
TRACKER_KEYS = ("c", "tracked", "edges", "window", "continuous", "start", "old", "first_confirmed")
FIRST_KEYS = ("time", "window_start", "accumulated_sound_crossings", "core_shells", "core_radius", "core_mass",
              "sound_crossing_time", "inner_max_mach", "inner_force_residual_rms", "inner_viscous_fraction_rms",
              "outer_infall_mach", "outer_inward_flux", "qualifies", "tracked_inner_shells",
              "tracked_inner_radius", "tracked_inner_mass", "test_edges")


class Record:
    """An inert stand-in: holds the pickled state dict and runs no code."""
    kind = None

    def __init__(self, *args, **kw):
        if args or kw:
            raise pickle.UnpicklingError("constructor arguments are not accepted")
        self.state = None

    def __setstate__(self, state):
        self.state = state

    def __reduce__(self):
        raise TypeError("inert record")


class Refused(Exception):
    pass


class _Decoder(pickle.Unpickler):
    def find_class(self, module, name):
        if (module, name) in ALLOWED:
            return type(ALLOWED[(module, name)], (Record,), {"kind": ALLOWED[(module, name)]})
        if module == "builtins" and name in SAFE_BUILTINS:
            return {"dict": dict, "list": list, "tuple": tuple, "set": set, "frozenset": frozenset,
                    "float": float, "int": int, "bool": bool, "str": str, "complex": complex}[name]
        raise Refused(f"class {module}.{name} is not allowed")


def decode_tracker(data):
    """Bytes of a tracker pickle -> dict(config=..., **attributes), schema checked."""
    obj = _Decoder(io.BytesIO(data)).load()
    if not isinstance(obj, Record) or obj.kind != "SupportTracker" or not isinstance(obj.state, dict):
        raise Refused("top-level object is not a SupportTracker record")
    s = obj.state
    if tuple(sorted(s)) != tuple(sorted(TRACKER_KEYS)):
        raise Refused(f"tracker attributes {sorted(s)} differ from the schema")
    c = s["c"]
    if not isinstance(c, Record) or c.kind != "Config" or not isinstance(c.state, dict):
        raise Refused("tracker config is not a Config record")
    fc = s["first_confirmed"]
    if fc is not None and (not isinstance(fc, dict) or tuple(sorted(fc)) != tuple(sorted(FIRST_KEYS))):
        raise Refused("first_confirmed keys differ from the schema")
    out = {k: s[k] for k in TRACKER_KEYS if k != "c"}
    out["config"] = dict(c.state)
    return out


# --- shared physics helpers (own formulas) ----------------------------------------------
def density(r, dm):
    dr = np.diff(r)
    if np.any(dr <= 0):
        raise ArithmeticError("shell crossing")
    return dm/(VOL*dr*(r[1:]**2+r[1:]*r[:-1]+r[:-1]**2))


def particles(s, sl=slice(None)):
    return s["xa"][sl]+s["x2"][sl]+s["xp"][sl]+s["xm"][sl]+s["xe"][sl]+HE


def chemical_per_gram(s, sl=slice(None)):
    return (-s["x2"][sl]*E_DISS+s["xp"][sl]*CHI_H-s["xm"][sl]*CHI_HM+s["y1"][sl]*CHI_HE1
            +s["y2"][sl]*(CHI_HE1+CHI_HE2))/MASS_PER_H


def thermal_per_gram(s, sl=slice(None)):
    """M20's thermal energy per gram, read from the saved specific energy u (thermal plus
    chemical at frozen composition) less the chemical part."""
    return s["u"][sl]-chemical_per_gram(s, sl)


def translational_per_gram(s, sl=slice(None)):
    return 1.5*KB*s["T"][sl]*particles(s, sl)/MASS_PER_H


def nfw_mu(x):
    x = np.asarray(x, dtype=float)
    return np.log1p(x)-x/(1+x)


class Halo:
    def __init__(self, d):
        self.m200, self.r200, self.c = d["m200"], d["r200"], d["concentration"]
        if d.get("profile") != "nfw":
            raise ValueError("only NFW halos ran")
        self.rs = self.r200/self.c
        self.norm = self.m200/float(nfw_mu(self.c))

    def mass(self, r):
        return self.norm*nfw_mu(np.asarray(r, dtype=float)/self.rs)

    def gravity(self, r):
        r = np.asarray(r, dtype=float)
        return G*self.mass(r)/(r*r)

    def potential(self, r):
        """Phi(r) with zero at infinity: -G M200/mu(c) ln(1+x)/r."""
        r = np.asarray(r, dtype=float)
        return -G*self.norm*np.log1p(r/self.rs)/r


def host_halo(meta):
    h = meta.get("host") or {}
    return Halo(h["halo"]) if h.get("setting") == "acting" else None


# --- run inventory -----------------------------------------------------------------------
def expected_runs(plan20):
    p = plan20["points"]
    grid = [k for k in p["one_at_a_time"] if k != "note"]+[k for k in p["m13_states"] if k not in ("note", "not_run")]
    grid += [k for k in p["host"] if k not in ("note", "not_run")]
    conv = [f"{q}_{n}" for q in plan20["convergence_subset"]["points"] for n in (1024, 3072)]
    sens = [f"{q}_x{s}" for q in plan20["sensitivity_subset"]["points"] for s in (0, 10)]
    return grid, conv, sens


def spec_of(name, grid):
    """(point, N, scale) implied by a run name."""
    for suffix, N, s in (("_1024", 1024, 1.), ("_3072", 3072, 1.), ("_x0", 2048, 0.), ("_x10", 2048, 10.)):
        if name.endswith(suffix) and name[:-len(suffix)] in grid:
            return name[:-len(suffix)], N, s
    return name, 2048, 1.


# --- A1 integrity -------------------------------------------------------------------------
def a1_integrity(plan21):
    out = dict(problems=[])
    man = os.path.join(RUNS, "SHA256SUMS")
    listed = {}
    for line in open(man):
        if line.strip():
            h, path = line.split(None, 1)
            listed[path.strip().lstrip("*")] = h
    present, outside = set(), []
    for d, _, files in os.walk(RUNS):
        for f in files:
            rel = os.path.relpath(os.path.join(d, f), RUNS)
            if rel.startswith("SHA256SUMS"):
                continue
            # the manifest covers the 32 run directories; a directory without result.json
            # (hostcheck-yixin) is not a run and is checked against the host manifests instead
            if os.path.exists(os.path.join(RUNS, rel.split(os.sep)[0], "result.json")):
                present.add(rel)
            else:
                outside.append(rel)
    host = {}
    for extra in ("SHA256SUMS-yixin", "SHA256SUMS-ubuntu"):
        for line in open(os.path.join(RUNS, extra)):
            if line.strip():
                h, path = line.split(None, 1)
                path = path.strip().lstrip("*")
                host[path] = host.get(path, set()) | {h}
    host_bad = [p for p, hs in host.items() if os.path.exists(os.path.join(RUNS, p))
                and (len(hs) != 1 or (p in listed and listed[p] not in hs))]
    out["host_manifest_uncommitted"] = sorted(p for p in host if not os.path.exists(os.path.join(RUNS, p)))
    out["outside_runs"] = {p: dict(in_host_manifest=p in host,
                                   hash_matches=p in host and sha256(os.path.join(RUNS, p)) in host[p])
                           for p in outside}
    out["host_manifest_paths"] = len(host)
    out["host_manifest_disagreements"] = host_bad
    if host_bad:
        out["problems"].append(f"host manifests disagree: {host_bad[:5]}")
    for p, e in out["outside_runs"].items():
        if not e["hash_matches"]:
            out["problems"].append(f"file outside the runs without a matching host hash: {p}")
    out["manifest_paths"] = len(listed)
    out["missing"] = sorted(set(listed)-present)
    out["extra"] = sorted(present-set(listed))
    bad = [p for p, h in listed.items() if p in present and sha256(os.path.join(RUNS, p)) != h]
    out["hash_mismatch"] = bad
    if len(listed) != plan21["manifest"]["paths"]:
        out["problems"].append(f"manifest lists {len(listed)} paths, plan says {plan21['manifest']['paths']}")
    for key in ("missing", "extra", "hash_mismatch"):
        if out[key]:
            out["problems"].append(f"{key}: {out[key][:5]}")
    pins = {}
    for rel, h in plan21["inputs"].items():
        pins[rel] = sha256(os.path.join(ROOT, rel)) == h
        if not pins[rel]:
            out["problems"].append(f"input hash changed: {rel}")
    out["pinned_inputs_match"] = pins
    out["ok"] = not out["problems"]
    return out, set(bad)


PINNED = "4a12f2b5"


def code_path(key):
    """result.json code keys: bare names are experiments/m19 files, prefixed ones name their milestone."""
    return "experiments/"+(key if "/" in key else "m19/"+key)


def code_identities(keys):
    """Amendment 4's two allowed identities: the files at the pinned commit (current), and
    the same with amendment 4's code_before for sweep.py and sweepscore.py (prior)."""
    import subprocess
    current = {}
    for k in keys:
        blob = subprocess.run(["git", "-C", ROOT, "show", f"{PINNED}:{code_path(k)}"], capture_output=True,
                              check=True).stdout
        current[k] = hashlib.sha256(blob).hexdigest()
    am = load_json(os.path.join(M20, "sweep-amendments.json"))
    a4 = next(a for a in am["amendments"] if a["number"] == 4)
    if any(current[k] != v for k, v in a4["code_after"].items()):
        raise RuntimeError("pinned commit disagrees with amendment 4's code_after")
    return current, dict(current, **a4["code_before"])


def a1_runs(results, plan20, plan_sha):
    grid, conv, sens = expected_runs(plan20)
    names = set(results)
    out = dict(expected=len(grid)+len(conv)+len(sens), present=len(names), problems=[], run_problems={})
    exp = set(grid+conv+sens)
    if names != exp:
        out["problems"].append(f"run set differs: missing {sorted(exp-names)}, extra {sorted(names-exp)}")
    keys = sorted({k for r in results.values() for k in r["code"]})
    after, before = code_identities(keys)
    ids = {}
    for name, r in results.items():
        point, N, s = spec_of(name, grid)
        sp = r["spec"]
        if r.get("run") != name or sp.get("N") != N or float(sp.get("hm_ff_scale")) != s:
            out["problems"].append(f"{name}: identity or spec differs from its name")
        if sp.get("point") not in (point, name):
            out["problems"].append(f"{name}: spec point {sp.get('point')}")
        if r.get("plan_sha256") != plan_sha:
            out["problems"].append(f"{name}: plan hash differs")
        code = r["code"]
        tag = None
        if code == {k: after[k] for k in code} and set(code) == set(after):
            tag = "current"
        elif code == {k: before[k] for k in code} and set(code) == set(before):
            tag = "prior"
        ids[name] = tag
        if tag is None:
            out["problems"].append(f"{name}: code identity is neither of amendment 4's")
        crossings = r.get("code_crossings") or []
        for c in crossings:
            if c.get("amendment") != 4 or not 1 <= c.get("resume", 0) <= r.get("resumes", 0) or tag != "current":
                out["problems"].append(f"{name}: code crossing {c} inconsistent with resumes {r.get('resumes')}")
    for p in out["problems"]:
        run = p.split(":", 1)[0]
        if run in names:
            out["run_problems"].setdefault(run, []).append(p)
    out["code_identity"] = ids
    out["crossed"] = sorted(n for n, r in results.items() if r.get("code_crossings"))
    out["ok"] = not out["problems"]
    return out


# --- A2 recorded classification --------------------------------------------------------
def a2_run(name, r, tracker, seed_state, seed_meta):
    v = dict(run=name, problems=[], checks={})
    chk = v["checks"]
    fc = tracker["first_confirmed"]
    confirmed = r["seed_reason"] == "confirmed_support"
    v["confirmed"] = confirmed
    if not confirmed:
        v["censored"] = dict(reason=r["seed_reason"], wall_s=r["seed_wall_s"], limit_s=r["seed_wall_limit_s"],
                             at_or_past_limit=r["seed_wall_s"] >= r["seed_wall_limit_s"],
                             first_confirmed_absent=fc is None)
        if not (v["censored"]["at_or_past_limit"] and fc is None):
            v["problems"].append("censored run without a deadline end or with a confirmation")
        v["ok"] = not v["problems"]
        return v
    if fc is None:
        v["problems"].append("confirmed run without first_confirmed")
        v["ok"] = False
        return v
    k = int(fc["tracked_inner_shells"])
    N = seed_state["dm"].size
    rho = density(seed_state["r"], seed_state["dm"])
    w = tracker["window"]
    chk["state_time_equals_confirmation"] = seed_meta["t"] == fc["time"]
    chk["window_start_before"] = fc["window_start"] < fc["time"] and fc["window_start"] == tracker["start"]
    chk["crossings_at_least_1"] = fc["accumulated_sound_crossings"] >= 1.
    chk["spread_within_0.2"] = w["R_max"]/w["R_min"]-1 <= tracker["config"]["max_retained_radius_spread"]
    chk["window_contains_radius"] = w["R_min"] <= fc["tracked_inner_radius"] <= w["R_max"]
    chk["shell_counts"] = 8 <= k <= fc["core_shells"] < N-3
    chk["test_edges"] = 4 <= fc["test_edges"] < k
    chk["tracker_frozen_choice"] = tracker["tracked"] == k and tracker["edges"] == fc["test_edges"]
    chk["qualifies_flag"] = fc["qualifies"] is True
    mass = math.fsum(seed_state["dm"][:k].tolist())
    radius = float(seed_state["r"][k])
    chk["mass_from_state"] = close(mass, fc["tracked_inner_mass"], "mass")
    chk["radius_from_state"] = close(radius, fc["tracked_inner_radius"], "radius")
    chk["mass_matches_result"] = close(mass, r["seed"]["mass_msun"]*MSUN, "mass")
    chk["radius_matches_result"] = close(radius, r["seed"]["radius_cm"], "radius")
    chk["rho_c"] = close(float(rho[0]), r["seed"]["rho_c"], "density")
    chk["T_c"] = close(float(seed_state["T"][0]), r["seed"]["T_c"], "temperature")
    chk["support_time"] = r["seed"]["support_time_s"] == fc["time"]
    chk["seed_shells"] = r["seed"]["shells"] == k
    for key, ok in chk.items():
        if not ok:
            v["problems"].append(key)
    v.update(mass_msun=mass/MSUN, radius_cm=radius, rho_c=float(rho[0]), T_c=float(seed_state["T"][0]),
             n_c=float(rho[0]/MASS_PER_H), support_time_s=fc["time"], tracked=k, test_edges=int(fc["test_edges"]),
             spread=w["R_max"]/w["R_min"]-1)
    v["ok"] = not v["problems"]
    return v


# --- A3 instantaneous support ------------------------------------------------------------
REPRO_FIELDS = dict(inner_force_residual_rms="dimensionless", inner_viscous_fraction_rms="dimensionless",
                    inner_max_mach="dimensionless", outer_infall_mach="dimensionless", outer_inward_flux="flux",
                    sound_crossing_time="time", core_radius="radius", core_mass="mass",
                    tracked_inner_radius="radius", tracked_inner_mass="mass")
REPRO_FLOORS = dict(dimensionless=1e-12, flux=1., time=1e-3, radius=1., mass=1e15)
EXACT_FIELDS = ("core_shells", "tracked_inner_shells", "test_edges")


def sound_speed(s, rho, h2_cv=0.):
    """Frozen-composition adiabatic sound speed of the gas. The baseline omits the internal
    heat capacity of H2 (h2_cv = 0); the diagnostic h2_cv = 1 adds a fully excited rigid
    rotor, k per molecule, to show how much of any disagreement that omission explains."""
    n = particles(s)
    p = n*rho/MASS_PER_H*KB*s["T"]
    gamma = 1+n/(1.5*n+h2_cv*s["x2"])
    return np.sqrt(gamma*p/rho), p


def support_inputs(s, meta, halo, h2_cv=0.):
    """Accelerations on edges 1..N with own formulas: thermal (gas plus radiation pressure),
    gravity (enclosed gas, plus the halo when it acts) and artificial viscosity."""
    r, v, dm = s["r"], s["v"], s["dm"]
    rho = density(r, dm)
    cs, pg = sound_speed(s, rho, h2_cv)
    p = pg+rho*s["eps"]/3
    nu = meta["numerics"]
    jump = np.maximum(0., v[:-1]-v[1:])
    q = rho*(nu["viscosity_quadratic"]*jump**2+nu["viscosity_linear"]*cs*jump)
    f = 4*math.pi*r[1:]**2/s["dual"][1:]
    thermal = f*(p-np.r_[p[1:], meta["p_out"]])
    viscous = f*(q-np.r_[q[1:], 0.])
    grav = -G*s["m_edge"][1:]/r[1:]**2 if meta.get("self_gravity", True) else np.zeros(r.size-1)
    if halo is not None:
        grav = grav-halo.gravity(r[1:])
    return rho, cs, thermal, grav, viscous


def core_boundary(v, rho, cs):
    fast = np.flatnonzero(-v[:-1] > cs)
    stiff = float(rho[fast[0]]) if fast.size else math.inf
    below = np.flatnonzero(rho < stiff)
    return int(below[0]) if below.size else rho.size


def support_metrics(r, v, dm, rho, cs, thermal, grav, viscous, tracked, edges):
    """The support quantities with the tracker's shells and test edges held fixed."""
    n = core_boundary(v, rho, cs)
    R, rim_r = r[tracked], r[n]
    ids = np.arange(edges)
    vs = .5*(cs[:-1]+cs[1:])
    norm = np.maximum(np.abs(thermal[ids])+np.abs(grav[ids]), 1e-50)
    rim = np.flatnonzero((r[1:-1] >= 1.2*rim_r) & (r[1:-1] <= 2.*rim_r))
    out = dict(core_shells=n, core_radius=float(rim_r), core_mass=math.fsum(dm[:n].tolist()),
               tracked_inner_shells=tracked, tracked_inner_radius=float(R),
               tracked_inner_mass=math.fsum(dm[:tracked].tolist()), test_edges=int(ids.size),
               rim_edges=int(rim.size),
               inner_force_residual_rms=float(np.sqrt(np.mean(((thermal[ids]+grav[ids])/norm)**2))),
               inner_viscous_fraction_rms=float(np.sqrt(np.mean((viscous[ids]/norm)**2))),
               inner_max_mach=float(np.max(np.abs(v[ids+1]/vs[ids]))),
               sound_crossing_time=float(np.sum(np.diff(r[:tracked+1])/cs[:tracked])))
    if rim.size:
        out["outer_infall_mach"] = float(np.median(-v[rim+1]/vs[rim]))
        out["outer_inward_flux"] = float(np.median(4*math.pi*r[rim+1]**2*.5*(rho[rim]+rho[rim+1])*(-v[rim+1])))
    else:
        out["outer_infall_mach"] = out["outer_inward_flux"] = None
    return out


THRESHOLDS = dict(max_force_residual=.28, max_viscous_fraction_rms=.10, max_inner_mach=.25,
                  min_outer_infall_mach=.05)


def support_decision(m, N):
    req = dict(min_tracked_shells=m["tracked_inner_shells"] >= 8,
               core_order=m["tracked_inner_shells"] <= m["core_shells"] < N-3,
               min_test_edges=m["test_edges"] >= 4,
               min_rim_edges=m["rim_edges"] >= 2,
               force_residual=m["inner_force_residual_rms"] <= THRESHOLDS["max_force_residual"],
               viscous=m["inner_viscous_fraction_rms"] <= THRESHOLDS["max_viscous_fraction_rms"],
               inner_mach=m["inner_max_mach"] <= THRESHOLDS["max_inner_mach"],
               outer_mach=m["outer_infall_mach"] is not None and m["outer_infall_mach"] >= THRESHOLDS["min_outer_infall_mach"],
               inward_flux=m["outer_inward_flux"] is not None and m["outer_inward_flux"] > 0.)
    return all(req.values()), req


def a3_run(name, s, meta, tracker):
    fc = tracker["first_confirmed"]
    halo = host_halo(meta)
    rho, cs, th, gr, vi = support_inputs(s, meta, halo)
    m = support_metrics(s["r"], s["v"], s["dm"], rho, cs, th, gr, vi, int(fc["tracked_inner_shells"]),
                        int(fc["test_edges"]))
    decision, req = support_decision(m, s["dm"].size)
    repro = {}
    for key, kind in REPRO_FIELDS.items():
        a, b = m[key], fc[key]
        tol = max(.01*abs(b), REPRO_FLOORS[kind])
        repro[key] = dict(recomputed=a, recorded=b, within=a is not None and abs(a-b) <= tol)
    for key in EXACT_FIELDS:
        repro[key] = dict(recomputed=m[key], recorded=fc[key], within=m[key] == fc[key])
    nrim = core_boundary(s["v"], rho, cs)
    reach = min(s["dm"].size, int(np.searchsorted(s["r"], 2*s["r"][nrim]))+2)
    x2max = float(np.max(s["x2"][:reach]))
    d = support_inputs(s, meta, halo, h2_cv=1.)
    m1 = support_metrics(s["r"], s["v"], s["dm"], *d, int(fc["tracked_inner_shells"]), int(fc["test_edges"]))
    rotor = {key: dict(recomputed=m1[key], within=m1[key] is not None and abs(m1[key]-fc[key]) <=
                       max(.01*abs(fc[key]), REPRO_FLOORS[kind]))
             for key, kind in REPRO_FIELDS.items()}
    recorded_decision = bool(fc["qualifies"])
    reproduced = all(x["within"] for x in repro.values())
    if decision != recorded_decision:
        verdict = "contradicted"
    elif reproduced:
        verdict = "audited"
    else:
        verdict = "audited with a qualifier"
    outside = sorted(k for k, x in repro.items() if not x["within"])
    rotor_outside = sorted(k for k, x in rotor.items() if not x["within"])
    note = None
    if verdict == "audited with a qualifier":
        note = (f"same support decision, reproduction outside tolerance for {outside}; with the h2_cv = 1 diagnostic "
                f"(a fully excited rigid rotor, k per H2 molecule, not the temperature-dependent H2 heat capacity) "
                f"outside for {rotor_outside}")
    return dict(run=name, decision=decision, requirements=req, recorded_decision=recorded_decision,
                reproduction_passed=reproduced, reproduction=repro, outside_tolerance=outside,
                max_x2_to_twice_rim=x2max, h2_rotor_diagnostic=rotor, h2_rotor_outside_tolerance=rotor_outside,
                h2_rotor_is="a fully excited rigid rotor (k per H2 molecule), a limiting case, not the "
                            "temperature-dependent H2 heat capacity",
                halo=halo is not None, verdict=verdict, qualifier=note)


# --- A5 stop inventory and binding --------------------------------------------------------
def shell_energy(s, meta, halo, thermal):
    """Specific energy at shell centres of the active shells (M20's definition with the
    given thermal term) and centre velocities."""
    k = int(meta["k"])
    r, v, me = s["r"], s["v"], s["m_edge"]
    vc = .5*(v[k:-1]+v[k+1:])
    rc = .5*(r[k:-1]+r[k+1:])
    mc = .5*(me[k:-1]+me[k+1:])
    e = .5*vc*vc+thermal+s["eps"][k:]
    if meta.get("self_gravity", True):
        e = e-G*mc/rc
    if halo is not None:
        e = e+halo.potential(rc)
    return e, vc, rc


def thermal_variants(s, k):
    sl = slice(k, None)
    base = thermal_per_gram(s, sl)
    trans = translational_per_gram(s, sl)
    rot = trans+KB*s["T"][sl]*s["x2"][sl]/MASS_PER_H
    return dict(baseline=base, translation=trans, translation_rotation=rot, double=2*base)


def velocity_class(x):
    return "inward" if x < 0 else "outward" if x > 0 else "stationary"


def a5_phase(name, s, meta, r, hist):
    N = s["dm"].size
    k = int(meta["k"])
    halo = host_halo(meta)
    v = dict(run=name, N=N, k=k, active_shells=N-k, empty_grid=k == N)
    if k == N:
        v.update(P1=True, P2=True, both=True)
        return v
    th = thermal_variants(s, k)
    energies = {}
    for key, t in th.items():
        e, vc, rc = shell_energy(s, meta, halo, t)
        energies[key] = e
    e0 = energies["baseline"]
    vc = .5*(s["v"][k:-1]+s["v"][k+1:])
    bim = float(np.sum(s["dm"][k:][(e0 < 0) & (vc < 0)]))
    v["P1"] = k >= N-1
    v["P2"] = bim == 0.
    v["both"] = v["P1"] and v["P2"]
    total = r["mass_g"]
    v["residual_gas_g"] = float(np.sum(s["dm"][k:]))
    v["residual_fraction"] = v["residual_gas_g"]/total
    j = N-1
    vo = float(vc[-1])
    v["outer"] = dict(index=j, dm_g=float(s["dm"][j]), fraction=float(s["dm"][j])/total, velocity=vo,
                      velocity_class=velocity_class(vo),
                      energy={key: float(e[-1]) for key, e in energies.items()})
    vals = [float(e[-1]) for e in energies.values()]
    lo, hi = min(vals), max(vals)
    one_sign = (lo < 0 and hi < 0) or (lo > 0 and hi > 0)
    v["outer"]["interval"] = [lo, hi]
    v["outer"]["margin"] = min(abs(lo), abs(hi)) if one_sign else 0.
    base_bound = vals[0] < 0
    fb = r["inflow"]["final_budget"]
    if k == N-1:
        rec = "bound_infalling" if fb["bound_infalling"] > 0 else "bound_outflowing" if fb["bound_outflowing"] > 0 else "unbound" if fb["unbound"] > 0 else None
        mine = ("bound_infalling" if vo < 0 else "bound_outflowing") if base_bound else "unbound"
        v["outer"]["recorded_class"] = rec
        v["outer"]["baseline_class"] = mine
        if rec != mine:
            v["outer"]["binding_verdict"] = "contradicted"
        elif one_sign:
            v["outer"]["binding_verdict"] = "audited"
        else:
            v["outer"]["binding_verdict"] = "audited with a qualifier"
    # u read back: translational vs thermal where H2 is absent (self-check of the u route)
    hot = s["x2"][k:] < 1e-12
    if np.any(hot):
        v["u_route_check"] = float(np.max(np.abs(th["baseline"][hot]/th["translation"][hot]-1)))
    rows = dedupe(hist["inflow"])[0]
    first_one = next((x["t_since_sink"] for x in rows if x["k"] >= N-1), None)
    first_zero = next((x["t_since_sink"] for x in rows if x["budget"]["bound_infalling"] == 0.), None)
    v["times"] = dict(first_one_shell_s=first_one, first_observed_zero_bound_infalling_s=first_zero,
                      final_s=rows[-1]["t_since_sink"], recorded_reason=r["inflow"]["reason"])
    return v


# --- A6 arrival estimate ------------------------------------------------------------------
def kepler_time(r0, v0, GM, r1):
    """Radial Kepler orbit: time from (r0, v0) to radius r1 < r0 (closed form). None if the
    orbit never returns (outward with E >= 0)."""
    E = .5*v0*v0-GM/r0
    if E >= 0:
        if v0 >= 0:
            return None
        return _parabolic_or_hyperbolic_inward(r0, v0, GM, r1, E)
    a = GM/(2*-E)                       # r = a (1 - cos eta), t = sqrt(a^3/GM) (eta - sin eta)
    if r0 > 2*a*(1+1e-15):
        raise ValueError("start outside apocentre")

    def t_of(r):
        eta = math.acos(max(-1., min(1., 1-r/a)))
        return math.sqrt(a**3/GM)*(eta-math.sin(eta))
    t0, t1, tap = t_of(r0), t_of(r1), math.sqrt(a**3/GM)*math.pi
    return (t0-t1) if v0 < 0 else (tap-t0)+(tap-t1)


def _parabolic_or_hyperbolic_inward(r0, v0, GM, r1, E):
    # inward with E >= 0: integrate dt = dr / sqrt(2(E + GM/r)) by Simpson on u = sqrt(r)
    f = lambda x: 2*x/math.sqrt(2*(E+GM/(x*x)))
    a, b, n = math.sqrt(r1), math.sqrt(r0), 20000
    h = (b-a)/n
    s = f(a)+f(b)+sum((4 if i % 2 else 2)*f(a+i*h) for i in range(1, n))
    return s*h/3


def rk4_arrival(r0, v0, accel, potential, gm, r1, steps_per_unit, max_tau=200.):
    """Radial orbit by fixed-step RK4 in the regularized time tau, dt = sqrt(r^3 / GM) dtau,
    so every step covers the same fraction of the local dynamical time. Stops at r <= r1 and
    interpolates the crossing linearly in tau. Returns (time, relative energy error) or
    (None, error) if it has not arrived by tau = max_tau."""
    def f(y):
        r, v, t = y
        g = math.sqrt(r**3/gm)
        return (g*v, g*accel(r), g)
    h = 1./steps_per_unit
    y = (r0, v0, 0.)
    E0 = .5*v0*v0+potential(r0)
    scale = max(abs(E0), gm/r0)
    tau = 0.
    while tau < max_tau:
        k1 = f(y)
        k2 = f(tuple(a+.5*h*b for a, b in zip(y, k1)))
        k3 = f(tuple(a+.5*h*b for a, b in zip(y, k2)))
        k4 = f(tuple(a+h*b for a, b in zip(y, k3)))
        yn = tuple(a+h/6*(b+2*c+2*d+e) for a, b, c, d, e in zip(y, k1, k2, k3, k4))
        if yn[0] <= r1:
            w = (y[0]-r1)/(y[0]-yn[0])
            t = y[2]+w*(yn[2]-y[2])
            v = y[1]+w*(yn[1]-y[1])
            return t, abs(.5*yn[1]**2+potential(yn[0])-E0)/scale
        if yn[0] <= 0 or not math.isfinite(yn[0]):
            break
        y, tau = yn, tau+h
    return None, abs(.5*y[1]**2+potential(y[0])-E0)/scale


def a6_phase(name, s, meta, max_halvings=10):
    k = int(meta["k"])
    N = s["dm"].size
    if k >= N:
        return dict(run=name, outcome="empty grid")
    j = N-1
    r0 = float(.5*(s["r"][j]+s["r"][j+1]))
    v0 = float(.5*(s["v"][j]+s["v"][j+1]))
    M = float(s["m_edge"][j])
    GM = G*M
    halo = host_halo(meta)
    r1 = 10*AU
    out = dict(run=name, r0_cm=r0, v0_cm_s=v0, enclosed_g=M, halo=halo is not None)
    if halo is None:
        t = kepler_time(r0, v0, GM, r1)
        out["method"] = "closed-form radial Kepler"
        out["orbital_energy"] = .5*v0*v0-GM/r0
        if t is None:
            out["outcome"] = "no finite return in this model"
        else:
            out.update(outcome="arrives", travel_s=t)
        return out
    return dict(out, **halo_arrival(r0, v0, GM, halo, r1, max_halvings))


def halo_arrival(r0, v0, GM, halo, r1, max_halvings=10, start=64):
    pot = lambda r: -GM/r+float(halo.potential(r))
    acc = lambda r: -GM/(r*r)-float(halo.gravity(r))
    E = .5*v0*v0+pot(r0)
    out = dict(orbital_energy=E, method="RK4 in regularized time with step halving")
    if E >= 0 and v0 >= 0:
        out["outcome"] = "no finite return in this model"
        return out
    steps, prev, trail = start, None, []
    for _ in range(max_halvings):
        t, err = rk4_arrival(r0, v0, acc, pot, GM, r1, steps)
        trail.append([steps, t, err])
        if t is not None and prev is not None and abs(t-prev) <= 1e-6*t and err <= 1e-8:
            out.update(outcome="arrives", travel_s=t, steps_per_unit_tau=steps, energy_error=err,
                       last_change=abs(t-prev)/t)
            return out
        prev = t
        steps *= 2
    out.update(outcome="numerically unresolved", trail=trail)
    return out


# --- A7 sink series ---------------------------------------------------------------------
TIMING = ("wall",)


def row_key(x, phase):
    return (phase, x["steps"], x["t"])


def physical(x):
    return {k: v for k, v in x.items() if k not in TIMING}


def dedupe(rows, phase="inflow"):
    """Collapse rows with equal step and time when they agree on every field except wall.
    Returns (rows, differing duplicate keys)."""
    out, bad = [], []
    for x in rows:
        if out and row_key(out[-1], phase) == row_key(x, phase):
            if physical(out[-1]) != physical(x):
                bad.append(row_key(x, phase))
            continue
        out.append(x)
    return out, bad


def allowance(n, S):
    if n == 0:
        return 0.
    gamma = n*U/(1-n*U)
    return (gamma+4*U)*S


def sink_checks(rows, dm, creation):
    """Plan A7. The creation record against the first inflow row, and separately the creation mass
    against the fsum of the creation shells. Per interval: the saved ending mass against
    fsum([starting mass] + newly absorbed shells), n = shells absorbed. Cumulative: each saved mass
    against fsum([creation mass] + every shell absorbed since creation), n = k - k0, which must be
    exact when n = 0. The allowance is (gamma_n + 4u) S."""
    probs = []
    k0 = creation["shells"]
    m0 = creation["sink_mass"]
    cre = math.fsum(dm[:k0].tolist())
    creation_check = dict(saved=m0, fsum_of_creation_shells=cre, n=k0, difference=abs(m0-cre),
                          allowance=allowance(k0, cre), within=abs(m0-cre) <= allowance(k0, cre))
    if not creation_check["within"]:
        probs.append(("creation", m0, cre))
    if rows[0]["k"] != k0 or rows[0]["sink_mass"] != m0 or rows[0]["t_since_sink"] != 0. or rows[0]["t"] != creation["t"]:
        probs.append(("first row", rows[0]["k"], k0))
    worst_interval = worst_cum = 0.
    for a, b in zip(rows[:-1], rows[1:]):
        if b["k"] < a["k"] or b["sink_mass"] < a["sink_mass"]:
            probs.append(("monotonic", a["steps"], b["steps"]))
            continue
        n = b["k"]-a["k"]
        S = math.fsum([a["sink_mass"]]+dm[a["k"]:b["k"]].tolist())
        d = abs(b["sink_mass"]-S)
        tol = allowance(n, S)
        if d > tol:
            probs.append(("interval", b["steps"], d, tol))
        worst_interval = max(worst_interval, d/tol if tol else (0. if d == 0 else math.inf))
    for b in rows:
        n = b["k"]-k0
        S = math.fsum([m0]+dm[k0:b["k"]].tolist())
        d = abs(b["sink_mass"]-S)
        tol = allowance(n, S)
        if d > tol:
            probs.append(("cumulative", b["steps"], d, tol))
        worst_cum = max(worst_cum, d/tol if tol else (0. if d == 0 else math.inf))
    return probs, worst_interval, worst_cum, creation_check


def interval_rates(rows):
    """Interval mean sink-gain rates (g/s) between saved rows, kept apart from the saved radial mdot."""
    rates = [(b["sink_mass"]-a["sink_mass"])/(b["t_since_sink"]-a["t_since_sink"])
             for a, b in zip(rows[:-1], rows[1:]) if b["t_since_sink"] > a["t_since_sink"]]
    return dict(intervals=len(rates), max_g_s=max(rates) if rates else None, min_g_s=min(rates) if rates else None)


def radial_flux(r, v, dm, k, radii):
    """M17's B1 radial rate, -4 pi r^2 rho v on interior active edges, linear in log r; null outside."""
    e = np.arange(k+1, dm.size)
    out = {}
    if e.size == 0:
        return {R: None for R in radii}
    rho = np.zeros(dm.size)
    rho[k:] = density(r[k:], dm[k:])
    rho_e = .5*(rho[e-1]+rho[e])
    mdot = -4*math.pi*r[e]**2*rho_e*v[e]
    lr = np.log(r[e])
    for R in radii:
        x = math.log(R)
        out[R] = float(np.interp(x, lr, mdot)) if lr[0] <= x <= lr[-1] else None
    return out


def flux_check(row, state, k):
    """Compare a row's saved mdot with the radial rate recomputed from a full state at the same time."""
    radii = {key: float(key) for key in row["mdot"]}
    got = radial_flux(state["r"], state["v"], state["dm"], k, list(radii.values()))
    res = {}
    for key, R in radii.items():
        a, b = got[R], row["mdot"][key]
        res[key] = dict(recomputed=a, saved=b,
                        agrees=(a is None and b is None) or (a is not None and b is not None and close(a, b, "rate")))
    return dict(radii=res, agrees=all(x["agrees"] for x in res.values()))


def interpolate(rows, t):
    ts = [x["t_since_sink"] for x in rows]
    if t > ts[-1]:
        return None, None
    i = next(i for i, x in enumerate(ts) if x >= t)
    if ts[i] == t:
        return rows[i]["sink_mass"], (ts[i], ts[i])
    a, b = rows[i-1], rows[i]
    w = (t-a["t_since_sink"])/(b["t_since_sink"]-a["t_since_sink"])
    return a["sink_mass"]+w*(b["sink_mass"]-a["sink_mass"]), (a["t_since_sink"], b["t_since_sink"])


def a7_phase(name, r, hist, s_final, score_run, s_seed=None):
    rows, bad = dedupe(hist["inflow"])
    dm = s_final["dm"]
    cr = r["inflow"]["creation"]
    probs, wi, wc, cc = sink_checks(rows, dm, cr)
    v = dict(run=name, rows=len(hist["inflow"]), collapsed=len(hist["inflow"])-len(rows),
             differing_duplicates=[list(map(str, b)) for b in bad], problems=[list(map(str, p)) for p in probs],
             worst_interval_ratio=wi, worst_cumulative_ratio=wc, creation_mass_check=cc,
             creation_time=dict(saved=cr["t"], first_row=rows[0]["t"], support_time=r["seed"]["support_time_s"],
                                equal=cr["t"] == rows[0]["t"] == r["seed"]["support_time_s"]),
             interval_rates=interval_rates(rows), at_yr={})
    if not v["creation_time"]["equal"]:
        probs.append(("creation time",))
    # radial rates only where a full state matches a saved row: the final state at the last row. The seed
    # state is not the creation row's state (its recomputed rates differ by about 1e-7 relative), so the
    # creation row's rates are not compared
    v["radial_flux"] = dict(final=flux_check(rows[-1], s_final, int(rows[-1]["k"])),
                            other_rows="no matching full state saved")
    rec = (score_run or {}).get("inflow", {}).get("sink_mass_at_yr", {})
    for yr in (10, 100, 1000):
        m, br = interpolate(rows, yr*YEAR)
        recorded = rec.get(str(yr))
        entry = dict(msun=None if m is None else m/MSUN, bracket_s=br)
        if br is not None:
            ms = {x["t_since_sink"]: x["sink_mass"]/MSUN for x in rows if x["t_since_sink"] in br}
            entry["bracket_msun"] = [ms[br[0]], ms[br[1]]]
        if recorded is not None and m is not None:
            entry["recorded_msun"] = recorded
            entry["matches_record"] = close(m, recorded*MSUN, "mass")
        v["at_yr"][str(yr)] = entry
    v["supply_end_s"] = rows[-1]["t_since_sink"]
    v["supply_end_matches"] = r["inflow"]["supply_end_s"] == rows[-1]["t_since_sink"]
    v["final_sink_msun"] = rows[-1]["sink_mass"]/MSUN
    v["final_sink_matches"] = close(rows[-1]["sink_mass"], r["inflow"]["sink_mass_msun"]*MSUN, "mass") and \
        close(rows[-1]["sink_mass"], float(s_final["meta_sink"]), "mass")
    v["problems"] = [list(map(str, p)) for p in probs]
    v["ok"] = not probs and not bad and v["supply_end_matches"] and v["final_sink_matches"] and \
        all(e.get("matches_record", True) for e in v["at_yr"].values())
    return v, rows


# --- A8 ledger ------------------------------------------------------------------------------
def a8_run(name, r, hist):
    seed = [x["ledger"] for x in hist["seed"] if x.get("ledger") is not None]
    inflow = [x["ledger"] for x in hist.get("inflow", []) if x.get("ledger") is not None]
    sw, uw = max(seed), max(seed+inflow)
    v = dict(run=name, seed_max=sw, union_max=uw, seed_matches=r["seed_ledger_worst"] == sw,
             union_matches=r["ledger_worst"] == uw, within=uw <= 1e-2)
    if r.get("inflow"):
        # inflow.ledger_worst is M20's running worst over the whole run, not the inflow rows alone
        v["inflow_matches"] = r["inflow"].get("ledger_worst") == uw
    v["ok"] = v["seed_matches"] and v["union_matches"] and v["within"] and v.get("inflow_matches", True)
    return v


# --- A9 control ---------------------------------------------------------------------------
A9_INFLOW_COMPARED = ("reason", "creation", "steps", "t_since_sink_s", "sink_mass_msun", "supply_end_s",
                      "final_budget", "ledger_worst")


def compare_rows(a, b):
    ka = [row_key(x, p) for p, rows in a.items() for x in rows]
    kb = [row_key(x, p) for p, rows in b.items() for x in rows]
    same_keys = ka == kb
    da = {}
    for p, rows in a.items():
        for x in rows:
            da.setdefault(row_key(x, p), []).append(physical(x))
    db = {}
    for p, rows in b.items():
        for x in rows:
            db.setdefault(row_key(x, p), []).append(physical(x))
    shared = [key for key in da if key in db]
    agree = sum(1 for key in shared if da[key] == db[key])
    return dict(full_equality=same_keys and agree == len(shared) and len(da) == len(db),
                identical_ordered_keys=same_keys, shared_rows=len(shared), agreeing_rows=agree,
                rows_a=len(ka), rows_b=len(kb))


def a9_control(ra, rb, ha, hb):
    """The compared set of plan A9: every history field but wall on every row, the seed record,
    and the inflow result's physical fields. Other result fields are listed, not compared."""
    rows = compare_rows(ha, hb)
    rows["seed_shared"] = sum(1 for x, y in zip(ha["seed"], hb["seed"]) if physical(x) == physical(y))
    compared = dict(seed=ra.get("seed") == rb.get("seed"))
    ia, ib = ra.get("inflow") or {}, rb.get("inflow") or {}
    for key in A9_INFLOW_COMPARED:
        compared["inflow."+key] = ia.get(key) == ib.get(key)
    differing = sorted(k for k, ok in compared.items() if not ok)
    outside = sorted(k for k in set(ra) | set(rb) if k not in ("seed", "inflow") and ra.get(k) != rb.get(k))
    equal = rows["full_equality"] and not differing
    return dict(history=rows, compared=compared, differing=differing, not_compared_but_different=outside,
                equal=equal, verdict="audited" if equal else "contradicted")


# --- Figure 4 -------------------------------------------------------------------------------
def gain_time(rows, gain=100*MSUN):
    m0 = rows[0]["sink_mass"]
    target = m0+gain
    for i, x in enumerate(rows):
        if x["sink_mass"] >= target:
            if x["sink_mass"] == target or i == 0:
                return x["t_since_sink"], (x["t_since_sink"], x["t_since_sink"])
            a = rows[i-1]
            w = (target-a["sink_mass"])/(x["sink_mass"]-a["sink_mass"])
            return a["t_since_sink"]+w*(x["t_since_sink"]-a["t_since_sink"]), (a["t_since_sink"], x["t_since_sink"])
    return None, None


def figure4(entries):
    """entries: {name: rows}. Slowest first; rate brackets from reversed time bounds."""
    ranked, non = {}, []
    for name, rows in entries.items():
        t, (lo, hi) = gain_time(rows) if gain_time(rows)[0] is not None else (None, (None, None))
        if t is None:
            non.append(name)
            continue
        rate = 100/(t/YEAR)
        L = 100/(hi/YEAR)
        Uu = math.inf if lo == 0 else 100/(lo/YEAR)
        ranked[name] = dict(time_s=t, rate_msun_per_yr=rate, bracket=[L, Uu], time_bracket_s=[lo, hi])
    names = list(ranked)
    Nn = len(names)
    for i in names:
        Li, Ui = ranked[i]["bracket"]
        best = 1+sum(1 for j in names if j != i and ranked[j]["bracket"][1] < Li)
        worst = Nn-sum(1 for j in names if j != i and ranked[j]["bracket"][0] > Ui)
        ranked[i]["rank_interval"] = [best, worst]
        ranked[i]["unresolved"] = worst > best
    order = sorted(names, key=lambda n: ranked[n]["rate_msun_per_yr"])
    for pos, n in enumerate(order, 1):
        ranked[n]["point_rank"] = pos
    ties = [[a, b] for a in names for b in names if a < b and ranked[a]["rate_msun_per_yr"] == ranked[b]["rate_msun_per_yr"]]
    # an exact tie shares one position for display; point_rank alone would separate the pair by sort order
    for a, b in ties:
        shared = min(ranked[a]["point_rank"], ranked[b]["point_rank"])
        ranked[a]["display_rank"] = ranked[b]["display_rank"] = f"{shared}= (tie)"
        ranked[a]["tied_with"], ranked[b]["tied_with"] = b, a
    for n in names:
        ranked[n].setdefault("display_rank", str(ranked[n]["point_rank"]))
    return dict(ranked=ranked, non_crossers=non, exact_ties=ties, control_marked="base_control",
                display_note="Figure 4 shows each exact tie at one shared position (base and base_control)")


# --- driver -----------------------------------------------------------------------------
def load_all():
    results, hists, trackers, seeds, finals = {}, {}, {}, {}, {}
    for name in sorted(os.listdir(RUNS)):
        d = os.path.join(RUNS, name)
        if not os.path.isfile(os.path.join(d, "result.json")):
            continue
        results[name] = load_json(os.path.join(d, "result.json"))
        hists[name] = load_json(os.path.join(d, "history.json"))
        with open(os.path.join(d, "tracker.pkl"), "rb") as f:
            trackers[name] = decode_tracker(f.read())
        if os.path.exists(os.path.join(d, "seed_state.npz")):
            seeds[name] = load_state(os.path.join(d, "seed_state.npz"))
        if os.path.exists(os.path.join(d, "final_state.npz")):
            finals[name] = load_state(os.path.join(d, "final_state.npz"))
    return results, hists, trackers, seeds, finals


def audit(a4_path=None):
    plan21 = load_json(os.path.join(HERE, "plan.json"))
    plan20 = load_json(os.path.join(M20, "sweep-plan.json"))
    score = load_json(os.path.join(M20, "sweep-score.json"))["score"]
    plan_sha = sha256(os.path.join(M20, "sweep-plan.json"))
    out = dict(plan_sha256=sha256(os.path.join(HERE, "plan.json")), python=sys.version.split()[0],
               numpy=np.__version__, constants=dict(m_p=M_P, G=G, k_B=KB))
    a1, bad_files = a1_integrity(plan21)
    results, hists, trackers, seeds, finals = load_all()
    out["A1"] = dict(files=a1, runs=a1_runs(results, plan20, plan_sha))
    # A1 blocks every physical verdict that depends on a failed file or run: a bad file hash, a run whose
    # identity, spec, plan hash or code identity fails, and every run if the manifest set or a pinned
    # input fails
    blocked = {p.split(os.sep)[0] for p in bad_files} | set(out["A1"]["runs"]["run_problems"])
    global_block = bool(a1["missing"] or a1["extra"] or not all(a1["pinned_inputs_match"].values())
                        or a1["host_manifest_disagreements"])
    if global_block:
        blocked |= set(results)
    out["blocked_runs"] = sorted(blocked)
    out["A1"]["blocks_all"] = global_block
    out["A2"], out["A3"], out["A5"], out["A6"], out["A7"], out["A8"] = {}, {}, {}, {}, {}, {}
    inflow_rows = {}
    for name, r in results.items():
        if name in blocked:
            continue
        s, sm = seeds.get(name, (None, None))
        out["A2"][name] = a2_run(name, r, trackers[name], s, sm)
        out["A8"][name] = a8_run(name, r, hists[name])
        if out["A2"][name]["confirmed"] and trackers[name]["first_confirmed"] is not None:
            out["A3"][name] = a3_run(name, s, sm, trackers[name])
        if name in finals and r.get("inflow"):
            fs, fm = finals[name]
            fs = dict(fs, meta_sink=fm["sink_mass"])
            out["A5"][name] = a5_phase(name, fs, fm, r, hists[name])
            out["A6"][name] = a6_phase(name, fs, fm)
            out["A7"][name], inflow_rows[name] = a7_phase(name, r, hists[name], fs, score["runs"].get(name), s)
            if out["A6"][name].get("travel_s") is not None:
                # estimate only: the time since sink creation the arrival would imply
                out["A6"][name]["since_creation_s"] = out["A7"][name]["supply_end_s"]+out["A6"][name]["travel_s"]
    out["A9"] = a9_control(results["base"], results["base_control"], hists["base"], hists["base_control"])
    grid, conv, sens = expected_runs(plan20)
    seeded = [g for g in grid if g in inflow_rows]
    out["figure4"] = figure4({g: inflow_rows[g] for g in seeded})
    out["A4"] = load_json(a4_path) if a4_path and os.path.exists(a4_path) else "pending: run experiments/m21/audit_opacity.py on a host with SciPy 1.18.1"
    deps = plan21["independence"]["a4_helper"]["dependencies"]
    deps_now = {d: sha256(os.path.join(ROOT, d)) if os.path.exists(os.path.join(ROOT, d)) else None for d in deps}
    out["A4_check"] = a4_validate(out["A4"], plan21, out["plan_sha256"], results, deps_now)
    if out["A4_check"]["usable"]:
        out["A4_check"]["largest_shares"] = a4_share_summary(out["A4"])
    out["qualification"] = qualification(out, results, hists, trackers, seeds, finals, score, plan20, grid, blocked)
    out["convergence"] = convergence(out, score)
    out["A10"] = evaluate(out, results, plan21, os.path.join(HERE, "claims.json"))
    return out


def qualification(out, results, hists, trackers, seeds, finals, score, plan20, grid, blocked):
    """Rebuild every run's qualification and every grid point's label from raw values, then diff them
    against the frozen score. Runs blocked by A1 are not rebuilt."""
    Q, runs = {}, {}
    for name, r in results.items():
        if name in blocked:
            continue
        z = np.load(os.path.join(RUNS, name, "initial.npz"), allow_pickle=False)
        Q[name] = qualify_run(r, hists[name], trackers[name]["first_confirmed"], seeds.get(name), finals.get(name),
                              free_fall_time(z["r"], z["dm"]))
        f = score["runs"].get(name, {})
        d = dict(seed_reason=Q[name]["seed_reason"] == r["seed_reason"] == f.get("seed_reason"),
                 seed_qualifies=Q[name]["seed_qualifies"] == r["seed_qualifies"] == f.get("seed_qualifies"))
        if "inflow" in Q[name]:
            d["inflow_qualifies"] = Q[name]["inflow"]["qualifies"] == r["inflow"]["qualifies"] == (f.get("inflow") or {}).get("qualifies")
        runs[name] = dict(Q[name], agrees_with_saved_and_score=d)
    seeds_mr = {n: (out["A2"][n]["mass_msun"], out["A2"][n]["radius_cm"]) for n in Q if out["A2"].get(n, {}).get("mass_msun")}
    ended = {n: bool(out["A5"][n]["P1"] or out["A5"][n]["P2"]) for n in out["A5"]}
    inflow = {n: dict({t: out["A7"][n]["at_yr"][t]["msun"] for t in SINK_YEARS},
                      supply_end_s=out["A7"][n]["supply_end_s"] if ended.get(n) else None) for n in out["A7"]}
    conv_points = plan20["convergence_subset"]["points"]
    conv = {p: convergence_rebuild(p, Q, seeds_mr, inflow) for p in conv_points
            if p in Q and p+"_3072" in Q}
    a4ok = out["A4_check"]["usable"]
    labels = {}
    for p in grid:
        need = [p] + ([p+"_3072"] if p in conv_points else [])
        if any(n in blocked for n in need):
            labels[p] = dict(verdict="not auditable", note="blocked by A1")
            continue
        frac = None
        if a4ok and Q[p]["seed_reason"] == "confirmed_support":
            v = out["A4"]["runs"][p]
            frac = (v["m19_fraction"], v["m20_fraction"])
        mine = rebuild_label(p, Q, frac, conv, conv_points, ended.get(p, False))
        frozen = score["points"][p]
        labels[p] = dict(mine, frozen=dict(label=frozen["label"], qualifiers=frozen["qualifiers"]),
                         verdict=label_diff(mine, frozen),
                         condition=TRACKER_CONDITION if mine["label"] in ("seed", "model-limited", "resolution-limited") else None)
    from collections import Counter
    return dict(runs=runs, convergence=conv, labels=labels,
                summary=dict(runs_rebuilt=len(Q),
                             run_disagreements=sorted(n for n, v in runs.items() if not all(v["agrees_with_saved_and_score"].values())),
                             label_verdicts=dict(Counter(v["verdict"] for v in labels.values()))))


def convergence(out, score):
    res = {}
    for p in ("base", "base_acting", "n1e3", "n1e5"):
        a2, b2 = out["A2"].get(p), out["A2"].get(p+"_3072")
        c2 = out["A2"].get(p+"_1024")
        e = dict()
        if a2 and b2 and a2.get("mass_msun") and b2.get("mass_msun"):
            e["mass_3072_vs_2048"] = abs(b2["mass_msun"]-a2["mass_msun"])/a2["mass_msun"]
            e["radius_3072_vs_2048"] = abs(b2["radius_cm"]-a2["radius_cm"])/a2["radius_cm"]
            e["within_0.2"] = e["mass_3072_vs_2048"] <= .2 and e["radius_3072_vs_2048"] <= .2
            sc = score["convergence"][p]
            e["score_mass"], e["score_radius"] = sc["mass"], sc["radius"]
            e["matches_score"] = close(e["mass_3072_vs_2048"], sc["mass"], "dimensionless") and \
                close(e["radius_3072_vs_2048"], sc["radius"], "dimensionless")
        if c2 and c2.get("mass_msun"):
            e["mass_1024_vs_2048"] = abs(c2["mass_msun"]-a2["mass_msun"])/a2["mass_msun"]
            e["radius_1024_vs_2048"] = abs(c2["radius_cm"]-a2["radius_cm"])/a2["radius_cm"]
            n = score["convergence"][p].get("n1024") or {}
            if n.get("mass") is not None:
                e["n1024_matches_score"] = close(e["mass_1024_vs_2048"], n["mass"], "dimensionless") and \
                    close(e["radius_1024_vs_2048"], n["radius"], "dimensionless")
        elif c2:
            e["n1024"] = "censored (expected null)"
        A7 = out["A7"]
        if p in A7 and p+"_3072" in A7:
            for yr in ("10", "100", "1000"):
                x, y = A7[p]["at_yr"][yr]["msun"], A7[p+"_3072"]["at_yr"][yr]["msun"]
                e[f"sink_{yr}yr"] = [x, y, abs(y-x)/x]
            x, y = A7[p]["supply_end_s"], A7[p+"_3072"]["supply_end_s"]
            e["supply_end"] = [x, y, abs(y-x)/x]
        res[p] = e
    return res


# --- independent qualification and label rebuild ---------------------------------------------
# M20's frozen rules, written out from sweep-plan.json's text (phases.seed, phases.inflow,
# labels.qualification, labels.model_limited, labels.order, convergence_subset) rather than taken from
# the scorer or relabel.py: A10 rebuilds qualification, the ordered labels, the waiver flag and the
# inflow qualifiers from raw values and only then compares them with the frozen score.
SEED_DEADLINE_TFF = 3.             # model time, in the cloud's own gas-only initial free-fall time
MAX_STEPS = 10_000_000             # seed and inflow phases
SEED_WALL_S = 48*3600              # 72 h at N = 3,072
SEED_WALL_S_3072 = 72*3600
INFLOW_DEADLINE_TFF = 3.           # after sink creation
INFLOW_WALL_S = 24*3600
LEDGER_LIMIT = 1e-2
MODEL_LIMITED = .1
CONVERGENCE_TOL = .2
DEADLINES = ("deadline_time", "deadline_steps", "deadline_wall")
STATE_FIELDS = ("r", "v", "T", "x2", "xe", "y1", "y2")
SINK_YEARS = ("10", "100", "1000")
TRACKER_CONDITION = "conditional on the tracker's chosen shells, edges and time (C1a); C1b is not auditable"


def free_fall_time(r0, dm0):
    """Gas-only initial free-fall time of the cloud, from the initial grid."""
    M = math.fsum(np.asarray(dm0).tolist())
    rho = M/(4*math.pi/3*float(r0[-1])**3)
    return math.sqrt(3*math.pi/(32*G*rho))


def state_checks(s, k):
    """Finite state from the first active shell on, and no shell crossing (radii strictly increasing)."""
    finite = bool(all(np.isfinite(np.asarray(s[f])[k:]).all() for f in STATE_FIELDS))
    ordered = bool(np.all(np.diff(np.asarray(s["r"])[k:]) > 0))
    return finite, ordered


def qualify_run(r, hist, first_confirmed, seed, final, t_ff):
    """One run's seed end and qualification, and its inflow qualification, from raw values.
    seed and final are (state, meta) or None; t_ff comes from the initial grid."""
    rows = hist["seed"]
    last = rows[-1]
    N = int(r["spec"]["N"])
    lim = dict(t_ff_s=t_ff, deadline_s=SEED_DEADLINE_TFF*t_ff, max_steps=MAX_STEPS,
               wall_s=SEED_WALL_S_3072 if N == 3072 else SEED_WALL_S)
    if first_confirmed is not None:
        reason = "confirmed_support"
    elif last["steps"] >= MAX_STEPS:
        reason = "deadline_steps"
    elif last["t"] >= lim["deadline_s"]:
        reason = "deadline_time"
    elif r["seed_wall_s"] >= lim["wall_s"]:
        reason = "deadline_wall"
    else:
        reason = None
    st = seed if first_confirmed is not None else final
    finite, ordered = state_checks(st[0], int(st[1]["k"])) if st is not None else (None, None)
    ledger = max(x["ledger"] for x in rows)
    q = None if finite is None else bool(reason is not None and finite and ordered and ledger <= LEDGER_LIMIT)
    out = dict(seed_reason=reason, finite=finite, ordered=ordered, seed_ledger_max=ledger, seed_qualifies=q,
               limits=lim,
               stored_limits_match=dict(t_ff=close(r["t_ff_s"], t_ff, "time"),
                                        deadline=close(r["deadline_s"], lim["deadline_s"], "time"),
                                        seed_wall=r["seed_wall_limit_s"] == lim["wall_s"]),
               evidence=dict(last_seed_t_over_deadline=last["t"]/lim["deadline_s"], last_seed_steps=last["steps"],
                             seed_wall_over_limit=r["seed_wall_s"]/lim["wall_s"]))
    irows = hist.get("inflow") or []
    if first_confirmed is not None and irows and final is not None:
        fin, ford = state_checks(final[0], int(final[1]["k"]))
        il = max(max(x["ledger"] for x in irows), ledger)
        lastrow = irows[-1]
        out["inflow"] = dict(finite=fin, ordered=ford, ledger_max=il, qualifies=bool(fin and ford and il <= LEDGER_LIMIT),
                             stored_wall_matches=r["inflow_wall_limit_s"] == INFLOW_WALL_S,
                             evidence=dict(t_since_sink_over_deadline=lastrow["t_since_sink"]/(INFLOW_DEADLINE_TFF*t_ff),
                                           steps=r["inflow"]["steps"], wall_over_limit=r["inflow"]["wall_s"]/INFLOW_WALL_S,
                                           recorded_reason=r["inflow"]["reason"]))
    return out


def seeded_q(q):
    return q is not None and q["seed_qualifies"] and q["seed_reason"] == "confirmed_support"


def convergence_rebuild(p, Q, seeds, inflow):
    """The frozen convergence rule for one subset point: 3,072 vs 2,048 seed mass and radius within 0.2,
    and the inflow comparison (sink mass at 10, 100, 1,000 yr and supply end) when both inflows qualify."""
    hi = p+"_3072"
    c = dict(evaluable=seeded_q(Q.get(p)) and seeded_q(Q.get(hi)))
    if c["evaluable"]:
        (m0, r0), (m1, r1) = seeds[p], seeds[hi]
        c.update(mass=abs(m1-m0)/m0, radius=abs(r1-r0)/r0)
        c["within"] = c["mass"] <= CONVERGENCE_TOL and c["radius"] <= CONVERGENCE_TOL
    a, b = (Q.get(p) or {}).get("inflow"), (Q.get(hi) or {}).get("inflow")
    if a and b and a["qualifies"] and b["qualifies"] and p in inflow and hi in inflow:
        x, y = inflow[p], inflow[hi]
        vals = {f"sink_mass_{t}yr": None if x[t] in (None, 0) or y[t] is None else abs(y[t]-x[t])/x[t] for t in SINK_YEARS}
        se0, se1 = x["supply_end_s"], y["supply_end_s"]
        vals["supply_end"] = None if se0 is None or se1 is None else abs(se1-se0)/se0
        got = [v for v in vals.values() if v is not None]
        vals["within"] = bool(got) and all(v <= CONVERGENCE_TOL for v in got)
        c["inflow"] = vals
    return c


def rebuild_label(p, Q, frac, conv, conv_points, supply_ended):
    """The frozen label order for one point: unqualified, deadline, model-limited (with the waiver flag
    first), resolution-limited on the subset, then seed with its qualifiers. frac is (m19, m20) or None
    while A4 is pending; then the model and waiver steps are left open ("pending A4") and the rest is
    rebuilt on the assumption that the M20 fraction is <= 0.1."""
    q, quals = Q.get(p), []
    comp = {}
    if q is None or not q["seed_qualifies"]:
        return dict(label=None, qualifiers=["unqualified: scored quantities not reported"], components=comp)
    if q["seed_reason"] in DEADLINES:
        return dict(label="no seed by deadline", qualifiers=["censored at "+q["seed_reason"]], components=comp)
    if frac is None:
        comp["model"] = comp["waiver"] = "pending A4"
    else:
        m19, m20 = frac
        if m19 > MODEL_LIMITED and m20 <= MODEL_LIMITED:
            quals.append("waiver-dependent")
        if m20 > MODEL_LIMITED:
            return dict(label="model-limited", qualifiers=quals, components=comp)
    c = conv.get(p)
    if p in conv_points:
        if not c["evaluable"]:
            quals.append("convergence not evaluable")
        elif not c["within"]:
            return dict(label="resolution-limited", qualifiers=quals, components=comp)
    else:
        quals.append("resolution checked on the subset only")
    inf = q.get("inflow")
    if inf is None or not inf["qualifies"]:
        quals.append("inflow unqualified")
    elif not supply_ended:
        quals.append("supply end censored (lower bound)")
    if c is not None and c.get("inflow") is not None and not c["inflow"]["within"]:
        quals.append("inflow not converged")
    return dict(label="seed", qualifiers=quals, components=comp)


def label_diff(mine, frozen):
    """Compare a rebuilt label with the frozen score's. With A4 pending, the waiver flag is set aside and
    a frozen 'model-limited' cannot be judged."""
    pending = mine["components"].get("model") == "pending A4"
    fq = list(frozen["qualifiers"])
    if pending:
        if frozen["label"] == "model-limited":
            return "pending A4"
        fq = [x for x in fq if x != "waiver-dependent"]
    same = mine["label"] == frozen["label"] and mine["qualifiers"] == fq
    if not same:
        return "contradicted"
    return "pending A4" if pending else "audited"


def printed_label(mine):
    if mine["label"] == "seed" and "waiver-dependent" in mine["qualifiers"]:
        return "seed, waiver-dependent"
    return mine["label"]


# --- A4 output check at merge ----------------------------------------------------------------
A4_FIELDS = ("m19_fraction", "m20_fraction", "m19_largest_share", "m20_largest_share", "rules_abc")


def a4_validate(a4, plan21, plan_sha, results, deps_now):
    """Check the helper's output before any of it is used: plan hash, pinned dependencies, SciPy version,
    every confirmed run present, the required fields, and each recorded fraction recompared here against
    result.json (the helper's own match flags are not trusted). A missing recorded value is a failure."""
    if not isinstance(a4, dict):
        return dict(status="pending", usable=False, problems=["no A4 output"])
    probs = []
    helper = plan21["independence"]["a4_helper"]
    want_scipy = helper["requires"].split()[1].rstrip(";")
    if a4.get("plan_sha256") != plan_sha:
        probs.append("plan hash")
    if a4.get("dependencies") != helper["dependencies"]:
        probs.append("dependency list or hashes")
    if any(deps_now.get(p) != h for p, h in helper["dependencies"].items()):
        probs.append("a pinned dependency differs in this checkout")
    if a4.get("scipy") != want_scipy:
        probs.append(f"SciPy {a4.get('scipy')}, plan names {want_scipy}")
    confirmed = sorted(n for n, r in results.items() if r["seed_reason"] == "confirmed_support")
    runs = a4.get("runs") or {}
    if sorted(runs) != confirmed:
        probs.append(f"run coverage: missing {sorted(set(confirmed)-set(runs))}, extra {sorted(set(runs)-set(confirmed))}")
    fraction_problems, missing_fields = [], {}
    for n in confirmed:
        v = runs.get(n) or {}
        seed = results[n]["seed"]
        rec = dict(m19_fraction=seed.get("model_limited_mass_fraction"),
                   m20_fraction=(seed.get("m20_rule") or {}).get("model_limited_mass_fraction"))
        for key, x in rec.items():
            got = v.get(key)
            if x is None or got is None or not close(got, x, "dimensionless"):
                fraction_problems.append(f"{n}: {key} {got} vs recorded {x}")
        miss = [f for f in A4_FIELDS if f not in v]
        if miss:
            missing_fields[n] = miss
    probs += fraction_problems
    independent = not missing_fields and str(a4.get("helper", "")).startswith("m21 a4 v2")
    usable = not probs and independent
    status = "valid" if usable else "invalid" if probs else "superseded"
    note = None
    if not probs and not independent:
        note = ("this output comes from the first helper, which counted out-of-range terms with M20's own "
                "counted_out_of_range and saved no share margins; it is kept as a record and not used")
    return dict(status=status, usable=usable, problems=probs, missing_fields=missing_fields, note=note)


def a4_share_summary(a4):
    """Each term's largest share against its 0.01 trigger, per rule, across the seeds."""
    out = {}
    for rule in ("m19", "m20"):
        terms = {}
        for n, v in a4["runs"].items():
            for t, x in v[f"{rule}_largest_share"].items():
                if t not in terms or x["share"] > terms[t]["share"]:
                    terms[t] = dict(x, run=n)
        out[rule] = terms
    return out


# --- A10 claim comparison ---------------------------------------------------------------
# Verdict words follow the frozen plan: audited, audited with a qualifier, contradicted,
# pending A4 (needs audit_opacity.py's output), expected null, not auditable, outside scope,
# unavailable (the saved files cannot support the check).
A = sys.modules[__name__]
KYR = 1e3*A.YEAR
HALF = .5*(1+1e-12)          # half a unit, with room for the decimal representation of the unit


def within(x, printed, unit):
    return x is not None and abs(x-printed) <= HALF*unit


def num(s):
    return float(str(s).replace(",", "").replace("+", ""))


def unit_of(s):
    """Last printed digit of a number written without an explicit unit (trailing zeros of an
    integer count as not significant)."""
    s = str(s).replace(",", "").replace("+", "").replace("-", "")
    exp = 0
    if "e" in s:
        s, e = s.split("e")
        exp = int(e)
    if "." in s:
        return 10.**(exp-len(s.split(".")[1]))
    stripped = s.rstrip("0")
    return 10.**(exp+len(s)-len(stripped)) if stripped else 1.


def verdict(ok, qualifier=None):
    if ok is None:
        return "unavailable"
    if not ok:
        return "contradicted"
    return "audited with a qualifier" if qualifier else "audited"


def vq(ok, qualifier=None):
    """A verdict that keeps its qualifier's text: an entry audited with a qualifier always says why."""
    v = verdict(ok, qualifier)
    return dict(verdict=v, qualifier=qualifier if v == "audited with a qualifier" else None)


RANK = {"contradicted": 0, "not auditable": 1, "unavailable": 1, "pending A4": 2, "audited with a qualifier": 3,
        "audited": 4, "expected null": 4}


def summary_of(components, **extra):
    """The frozen precedence over a claim's components (contradicted, then not auditable, then audited with
    a qualifier, then audited; unavailable ranks with not auditable and pending A4 just after it). The
    components are always listed."""
    worst = min((c["verdict"] for c in components.values()), key=lambda v: RANK[v])
    quals = [f"{k}: {c['note']}" for k, c in components.items() if c["verdict"] == "audited with a qualifier"]
    return dict(verdict=worst, components=components, qualifier="; ".join(quals) if worst == "audited with a qualifier" else None,
                **extra)


def part(v, note=None):
    if isinstance(v, bool) or v is None:
        v = verdict(v)
    return dict(verdict=v, note=note)


def ctx_build(out, results, plan21):
    """Gather the raw values A10 compares, all from Tier A's own recomputation."""
    plan20 = A.load_json(os.path.join(A.M20, "sweep-plan.json"))
    grid, conv, sens = A.expected_runs(plan20)
    a2, a7, a5 = out["A2"], out["A7"], out["A5"]
    seeded = [g for g in grid if a2.get(g, {}).get("confirmed")]
    hists = {n: A.load_json(os.path.join(A.RUNS, n, "history.json")) for n in results}
    host = {}
    for name, label in (("SHA256SUMS-yixin", "yixin"), ("SHA256SUMS-ubuntu", "ubuntu")):
        for line in open(os.path.join(A.RUNS, name)):
            if line.strip():
                run = line.split(None, 1)[1].strip().lstrip("*").split("/")[0]
                if run in results:
                    host[run] = label
    for n in results:
        host.setdefault(n, "cloud")
    return dict(plan20=plan20, grid=grid, conv=conv, sens=sens, seeded=seeded, hists=hists, host=host,
                a2=a2, a3=out["A3"], a5=a5, a7=a7, results=results, labels=out["qualification"]["labels"],
                qual=out["qualification"], blocked=set(out["blocked_runs"]), a4_check=out["A4_check"])


def seed(ctx, p, key="mass_msun"):
    return ctx["a2"][p].get(key)


def rel(a, b):
    return abs(a-b)/abs(b)


def sink_at(ctx, p, yr):
    return ctx["a7"][p]["at_yr"][str(yr)]["msun"]


def supply_end(ctx, p):
    return ctx["a7"][p]["supply_end_s"]


def a4_value(a4, p, key):
    if not isinstance(a4, dict):
        return None
    return a4.get("runs", {}).get(p, {}).get(key)


def table_entry(e, ctx, a4):
    p, f, kind = e["point"], e["field"], e["kind"]
    if p in ctx["blocked"]:
        return dict(verdict="not auditable", value=None, note="blocked by A1")
    if kind == "expected_null":
        ok = not ctx["a2"][p].get("confirmed")
        return dict(verdict="expected null" if ok else "contradicted", value=None)
    a2 = ctx["a2"][p]
    r = ctx["results"][p]
    if f == "label":
        return label_entry(e, ctx, a4)
    if f == "m19_fraction":
        v = a4_value(a4, p, "m19_fraction")
        if v is None:
            return dict(verdict="pending A4", value=None)
        ok = v == 0. if kind == "exact_zero" else within(v, e["value"], e["last_digit_unit"])
        return dict(**vq(ok), value=v)
    if f == "seed_mass":
        v = a2["mass_msun"]
    elif f == "seed_radius":
        v = a2["radius_cm"]/1e11
    elif f == "central_T":
        v = a2["T_c"]
    elif f == "support_tff":
        v = a2["support_time_s"]/r["t_ff_s"]
    elif f.startswith("sink_10_100_1000_"):
        v = sink_at(ctx, p, int(f.rsplit("_", 1)[1][:-2]))
    elif f == "supply_end":
        v = supply_end(ctx, p)/KYR
    else:
        return dict(verdict="unavailable", value=None, note=f"no computation for field {f}")
    lo, hi = e["interval"]
    u = e.get("last_digit_unit")
    direct = None
    if u:
        direct = f"{round(v/u)*u:.{max(0, -int(math.floor(math.log10(u))))}f}"
    return dict(**vq(lo <= v <= hi), value=v, rounds_directly_to=direct)


def resolution_ok(ctx, p):
    """Convergence-subset points: 3,072 vs 2,048 seed mass and radius within 0.2."""
    q = p+"_3072"
    if q not in ctx["a2"] or not ctx["a2"][q].get("confirmed"):
        return None
    return rel(seed(ctx, q), seed(ctx, p)) <= .2 and rel(seed(ctx, q, "radius_cm"), seed(ctx, p, "radius_cm")) <= .2


def label_entry(e, ctx, a4):
    """The printed label against the label rebuilt from raw values (qualification, deadline, model and
    waiver from A4, resolution and inflow from Tier A), and separately the rebuilt label and ordered
    qualifiers against the frozen score."""
    p = e["point"]
    L = ctx["labels"].get(p) or {}
    if "label" not in L:
        return dict(verdict="not auditable", value=None, note=L.get("note", "not rebuilt"))
    mine = printed_label(L)
    if L["components"].get("model") == "pending A4":
        base = e["printed"].split(",")[0]
        printed = part("pending A4") if base in (L["label"], "model-limited") else part(False)
        note = f"rebuilt '{L['label']}' if the M20 fraction is <= 0.1; the model and waiver steps wait for A4"
    else:
        printed = part(mine == e["printed"])
        note = None
    comps = dict(printed_text=dict(printed, note=note),
                 rebuilt_vs_frozen_score=part(L["verdict"], f"rebuilt {L['label']!r} {L['qualifiers']}, "
                                                            f"frozen {L['frozen']['label']!r} {L['frozen']['qualifiers']}"))
    return summary_of(comps, value=mine, condition=L.get("condition"))


# --- prose entries ---------------------------------------------------------------------
def prose_entry(e, ctx, a4, out):
    fn = PROSE.get(e["id"])
    if e["kind"] == "not_auditable":
        return dict(verdict="not auditable", value=None, note=e["computation"])
    if e["kind"] == "outside_scope":
        return dict(verdict="outside scope", value=None, note=e["computation"])
    if fn is None:
        return dict(verdict="unavailable", value=None, note="no computation written")
    return fn(e, ctx, a4, out)


def rng(values, e, scale=1.):
    vals = [v*scale for v in values]
    lo, hi = min(vals), max(vals)
    units = e["last_digit_unit"]
    units = units if isinstance(units, list) else [units, units]
    plo, phi = num(e["printed"][0]), num(e["printed"][1])
    return dict(**vq(within(lo, plo, units[0]) and within(hi, phi, units[1])), value=[lo, hi])


def seeded_values(ctx, fn):
    return [fn(p) for p in ctx["seeded"]]


def p_counts_seeded(e, ctx, a4, out):
    n = len(ctx["seeded"])
    return dict(**vq(n == e["value"] and len(ctx["grid"]) == 20), value=n)


def p_counts_censored(e, ctx, a4, out):
    c = ctx["a2"]["turbulent_support"].get("censored", {})
    r = ctx["results"]["turbulent_support"]
    ok = c.get("reason") == "deadline_wall" and c.get("at_or_past_limit") and r["seed_wall_limit_s"] == 172800
    return dict(**vq(ok), value=[c.get("wall_s"), r["seed_wall_limit_s"]])


def p_seed_mass_range(e, ctx, a4, out):
    return rng(seeded_values(ctx, lambda p: seed(ctx, p)), e)


def p_seed_radius_range(e, ctx, a4, out):
    return rng(seeded_values(ctx, lambda p: seed(ctx, p, "radius_cm")/1e11), e)


def p_central_density(e, ctx, a4, out):
    return rng(seeded_values(ctx, lambda p: seed(ctx, p, "rho_c")/1e-3), e)


def p_none_resolution(e, ctx, a4, out):
    res = {p: resolution_ok(ctx, p) for p in ctx["plan20"]["convergence_subset"]["points"]}
    return dict(**vq(all(res.values())), value=res)


def final_sink(ctx, p):
    return ctx["a7"][p]["final_sink_msun"]*A.MSUN


def p_gas_fraction(e, ctx, a4, out):
    return rng(seeded_values(ctx, lambda p: 100*final_sink(ctx, p)/ctx["results"][p]["mass_g"]), e)


def p_supply_end_range(e, ctx, a4, out):
    return rng(seeded_values(ctx, lambda p: supply_end(ctx, p)/KYR), e)


def p_seed_fold(e, ctx, a4, out):
    v = seeded_values(ctx, lambda p: seed(ctx, p))
    x = max(v)/min(v)
    lo, hi = e["interval"]
    return dict(**vq(lo <= x < hi), value=x)


def p_sink_fold(e, ctx, a4, out):
    v = seeded_values(ctx, lambda p: sink_at(ctx, p, 1000))
    x = max(v)/min(v)
    lo, hi = e["interval"]
    return dict(**vq(lo <= x < hi), value=x)


def p_dots_folds(e, ctx, a4, out):
    s = seeded_values(ctx, lambda p: sink_at(ctx, p, 1000))
    m = seeded_values(ctx, lambda p: seed(ctx, p))
    a, b = max(s)/min(s), max(m)/min(m)
    return dict(**vq(within(a, 381, 1) and within(b, 7.39, .01)), value=[a, b])


def pending(e, ctx, a4, out):
    if not isinstance(a4, dict):
        return dict(verdict="pending A4", value=None)
    return a4_prose(e, ctx, a4)


def a4_prose(e, ctx, a4):
    pop = e.get("population", ctx["seeded"])
    m19 = {p: a4_value(a4, p, "m19_fraction") for p in ctx["seeded"]}
    m20 = {p: a4_value(a4, p, "m20_fraction") for p in ctx["seeded"]}
    if None in m19.values() or None in m20.values():
        return dict(verdict="pending A4", value=None, note=ctx["a4_check"].get("note") or "A4 output lacks a seeded run")
    waiver = sorted(p for p in ctx["seeded"] if m19[p] > .1 and m20[p] <= .1)
    i = e["id"]
    if i == "P.none_model_limited":
        return dict(**vq(all(m20[p] == 0. for p in pop)), value=m20)
    if i == "P.waiver_count":
        return dict(**vq(len(waiver) == e["value"]), value=waiver)
    if i == "P.waiver_members":
        ok = all(p in waiver for p in e["includes"]) and not any(p in waiver for p in e["excludes"])
        return dict(**vq(ok), value=waiver)
    if i == "P.waiver_set_named":
        named = set(e["runs"])-set(e["excludes"])
        extra = sorted(set(waiver)-named)
        prose = named <= set(waiver) and not set(e["excludes"]) & set(waiver)
        return dict(verdict="contradicted" if set(waiver) != named else "audited", value=waiver,
                    narrower_prose_statement="supported" if prose else "contradicted",
                    note=f"claims.json freezes this as set equality, which fails: {extra} are also waiver-dependent. "
                         f"The narrower prose reading (every named seed but n1e5_acting is waiver-dependent) "
                         f"{'holds' if prose else 'fails'}" if extra else None)
    if i == "P.sens_c10_m19":
        v = 100*m19["base_acting_c10"]
        return dict(**vq(v >= 99.5), value=v)
    return dict(verdict="pending A4", value=None)


def p_conv_seed(e, ctx, a4, out):
    vals = []
    for a, b in e["runs"]:
        vals += [100*rel(seed(ctx, b), seed(ctx, a)), 100*rel(seed(ctx, b, "radius_cm"), seed(ctx, a, "radius_cm"))]
    x = max(vals)
    q = x > e["value"]
    ok = x <= e["value"]+.5*e["last_digit_unit"]
    return dict(**vq(ok, "holds to the printed precision but exceeds the literal 5.1%" if q else None), value=x)


def conv_sink(ctx, p, yr):
    return 100*rel(sink_at(ctx, p+"_3072", yr), sink_at(ctx, p, yr))


def conv_supply(ctx, p):
    return 100*rel(supply_end(ctx, p+"_3072"), supply_end(ctx, p))


def p_conv_10yr_range(e, ctx, a4, out):
    return rng([conv_sink(ctx, p, 10) for p in ("base", "n1e3", "n1e5")], e)


def p_deadlines(e, ctx, a4, out):
    runs = ctx["qual"]["runs"]
    text = ctx["plan20"]["phases"]["seed"]
    documented = "3 x the cloud's own gas-only initial free-fall time, 1e7 steps, or wall 48 h (72 h at N = 3,072)" in text
    stored = [n for n, q in runs.items() if not all(q["stored_limits_match"].values())]
    ev = {n: q["evidence"] for n, q in runs.items()}
    wall_hit = sorted(n for n, x in ev.items() if x["seed_wall_over_limit"] >= 1)
    comps = dict(
        documented_in_plan=part(documented, "sweep-plan.json phases.seed"),
        stored_limits=part(not stored, "deadline_s = 3 t_ff (t_ff rebuilt from initial.npz) and seed_wall_limit_s "
                                       "against 48 h or 72 h, in every result"),
        wall_enforced=part(bool(wall_hit) and all(runs[n]["seed_reason"] == "deadline_wall" for n in wall_hit),
                           f"{wall_hit} ended at or past the wall limit with the deadline_wall reason"),
        time_and_steps_enforced=part("not auditable", "no run reached 3 t_ff (largest last seed time "
                                     f"{max(x['last_seed_t_over_deadline'] for x in ev.values()):.3f} of it) or 1e7 steps "
                                     f"(largest {max(x['last_seed_steps'] for x in ev.values())}), so enforcement is not shown; "
                                     "the step limit is not stored in the results"))
    return summary_of(comps, value=dict(stored_mismatch=stored, wall_hit=wall_hit))


def p_inflow_stops(e, ctx, a4, out):
    runs = {n: q["inflow"] for n, q in ctx["qual"]["runs"].items() if "inflow" in q}
    text = ctx["plan20"]["phases"]["inflow"]
    documented = "model time 3 cloud free-fall times after sink creation, 1e7 steps, or 24 h wall" in text
    stored = sorted(n for n, r in ctx["results"].items() if r["inflow_wall_limit_s"] != INFLOW_WALL_S)
    reasons = sorted({x["evidence"]["recorded_reason"] for x in runs.values()})
    worst = dict(time=max(x["evidence"]["t_since_sink_over_deadline"] for x in runs.values()),
                 steps=max(x["evidence"]["steps"] for x in runs.values()),
                 wall=max(x["evidence"]["wall_over_limit"] for x in runs.values()))
    comps = dict(
        documented_in_plan=part(documented, "sweep-plan.json phases.inflow"),
        stored_wall=part(not stored, "inflow_wall_limit_s = 86400 in every result"),
        enforced=part("not auditable", f"every inflow phase ended by {reasons}; none reached 3 t_ff "
                      f"({worst['time']:.3f} of it), 1e7 steps ({worst['steps']}) or 24 h ({worst['wall']:.3f} of it), "
                      "so enforcement is not shown; the time and step limits are not stored in the results"))
    return summary_of(comps, value=worst)


def p_save_every(e, ctx, a4, out):
    gaps = {}
    for p in ctx["a7"]:
        rows = A.dedupe(ctx["hists"][p]["inflow"])[0]
        worst = 0
        for x, y in zip(rows[:-1], rows[1:]):
            if y is rows[-1] or y["k"] != x["k"]:
                continue
            worst = max(worst, y["steps"]-x["steps"])
        gaps[p] = worst
    return dict(**vq(max(gaps.values()) <= 1000), value=max(gaps.values()))


def p_plan_frozen(e, ctx, a4, out):
    hashes = not any("plan" in x for v in out["A1"]["runs"].get("run_problems", {}).values() for x in v)
    comps = dict(plan_hash=part(hashes and out["A1"]["runs"]["ok"], "plan hash in every result equals sweep-plan.json"),
                 freeze_date_and_order=part("not auditable", "the 2026-12-04 freeze and its order before any model "
                                            "ran are git-history facts outside the saved data"))
    return summary_of(comps, value=None)


def p_amendments(e, ctx, a4, out):
    am = A.load_json(os.path.join(A.M20, "sweep-amendments.json"))["amendments"]
    nums = sorted([a["number"] for a in ctx["plan20"]["amendments"]]+[a["number"] for a in am])
    host_only = [a["number"] for a in ctx["plan20"]["amendments"]+am if a["touches"].startswith("runs_and_limits.host only")]
    return dict(**vq(nums == [1, 2, 3, 4, 5] and len(host_only) == 4), value=dict(numbers=nums, host_only=host_only),
                note="'changes only machines' read from each amendment's touches field")


def p_points(e, ctx, a4, out):
    pts = ctx["plan20"]["points"]
    c = [len(ctx["grid"])]+[len([k for k in pts[g] if k not in ("note", "not_run")]) for g in ("one_at_a_time", "m13_states", "host")]
    return dict(**vq(c == e["value"] and out["A1"]["runs"]["ok"],
                                "the plan's nine one-at-a-time points include base, which varies nothing"), value=c)


def initial(p):
    z = np.load(os.path.join(A.RUNS, p, "initial.npz"), allow_pickle=False)
    return z["r"], z["v"], z["dm"]


def p_baseline_cloud(e, ctx, a4, out):
    r, v, dm = initial("base")
    row = ctx["hists"]["base"]["seed"][0]
    vals = dict(mass_msun=float(dm.sum())/A.MSUN, n_H=row["n_c"], T=row["T_c"], edge_kms=float(v[-1])/1e5)
    ok = within(vals["mass_msun"], 19000, 1000) and within(vals["n_H"], 1e4, 1e3) and within(vals["T"], 345, 1) \
        and within(vals["edge_kms"], -5.1, .1)
    return dict(**vq(ok), value=vals, note="initial n_H and T from the seed history's first row")


def p_halos(e, ctx, a4, out):
    want = dict(base_acting=("acting", 1e6, 2.), n1e3_acting=("acting", 1e6, 2.), n1e5_acting=("acting", 1e6, 2.),
                base_acting_c10=("acting", 1e6, 10.), base_acting_m1e7=("acting", 1e7, 2.),
                base_control=("control", 1e6, 2.))
    got = {}
    for p, (s, m, c) in want.items():
        h = ctx["results"][p]["host"]
        got[p] = (h["setting"], h["halo"]["m200"]/A.MSUN, h["halo"]["concentration"])
    ok = all(got[p][0] == w[0] and abs(got[p][1]/w[1]-1) < 1e-9 and got[p][2] == w[2] for p, w in want.items())
    return dict(**vq(ok), value=got)


def p_label_threshold(e, ctx, a4, out):
    score = A.load_json(os.path.join(A.M20, "sweep-score.json"))["score"]
    ok = score["thresholds"]["model_limited"] == .1 and "exceeds 0.1" in ctx["plan20"]["labels"]["model_limited"]
    return dict(**vq(ok), value=score["thresholds"]["model_limited"])


def p_runs_hosts(e, ctx, a4, out):
    from collections import Counter
    c = Counter(ctx["host"].values())
    v = [len(ctx["results"]), c["cloud"], c["yixin"], c["ubuntu"]]
    return dict(**vq(v == e["value"], "hosts read from the per-host manifests, not spec.machine (the planned host)"),
                value=v)


def p_runs_ended(e, ctx, a4, out):
    done = [n for n, r in ctx["results"].items() if r["seed_reason"] == "confirmed_support" and (r["inflow"] or {}).get("reason")]
    cens = sorted(n for n, r in ctx["results"].items() if r["seed_reason"] != "confirmed_support")
    return dict(**vq(len(done) == 30 and cens == sorted(e["runs"])), value=[len(done), cens])


def p_ledger(e, ctx, a4, out):
    x = max(v["union_max"] for v in out["A8"].values())
    return dict(**vq(x < e["value"] and all(v["ok"] for v in out["A8"].values())), value=x)


def p_restarts(e, ctx, a4, out):
    cross = [n for n, r in ctx["results"].items() if r.get("code_crossings")]
    yix = all(ctx["host"][n] == "yixin" for n in cross)
    resumes = {n: r["resumes"] for n, r in ctx["results"].items() if r["resumes"] and ctx["host"][n] == "cloud"}
    comps = dict(crossings=part(len(cross) == 7 and yix, "seven code_crossings, all yixin runs"),
                 four_host_restarts=part("not auditable", "a host record; the cloud runs' resumes are listed, and "
                                         "a resume count is not a restart count"))
    return summary_of(comps, value=dict(crossings=sorted(cross), cloud_resumes=resumes))


def p_relabel(e, ctx, a4, out):
    rl = A.load_json(os.path.join(A.M20, "relabel.json"))
    score = A.load_json(os.path.join(A.M20, "sweep-score.json"))["score"]
    record = rl["agrees"] and not rl["differences"] and all(
        rl["labels"][p]["label"] == score["points"][p]["label"] and rl["labels"][p]["qualifiers"] == score["points"][p]["qualifiers"]
        for p in score["points"])
    lv = [v["verdict"] for v in ctx["labels"].values()]
    labels = min(lv, key=lambda v: RANK[v])
    worst, missing = 0., []
    for n, f in score["runs"].items():
        a2, a7 = ctx["a2"].get(n, {}), ctx["a7"].get(n)
        pairs = [(a2.get("mass_msun"), f.get("mass_msun")), (a2.get("radius_cm"), f.get("radius_cm")),
                 (a2.get("rho_c"), f.get("rho_c")), (a2.get("T_c"), f.get("T_c")), (a2.get("support_time_s"), f.get("support_time_s"))]
        if f.get("inflow") and a7:
            pairs += [(a7["at_yr"][t]["msun"], f["inflow"]["sink_mass_at_yr"].get(t)) for t in SINK_YEARS]
            pairs += [(a7["final_sink_msun"], f["inflow"]["sink_mass_msun"])]
        for x, y in pairs:
            if y is None:
                continue
            if x is None:
                missing.append(n)
                continue
            worst = max(worst, abs(x-y)/abs(y) if y else abs(x))
    comps = dict(relabel_record=part(record, "relabel.json records agreement; it shares inputs with the scorer (FND-09)"),
                 labels_rebuilt_here=part(labels, "labels and ordered qualifiers rebuilt from raw values against the score"),
                 numbers_rebuilt_here=part(not missing and worst <= 1e-12,
                                           f"seed and inflow numbers rebuilt here, largest relative difference {worst:.2e} "
                                           "against 1e-12; the model-limited fractions are in the A4 entries"))
    return summary_of(comps, value=dict(largest_relative_difference=worst, missing=sorted(set(missing))))


def p_seed_oaat(e, ctx, a4, out):
    d = {b: 100*rel(seed(ctx, b), seed(ctx, a)) for a, b in e["runs"]}
    ok = max(d.values()) <= 1. and within(seed(ctx, "base"), .062, .001)
    return dict(**vq(ok), value=d)


def p_seed_density(e, ctx, a4, out):
    v = [100*(seed(ctx, b)-seed(ctx, a))/seed(ctx, a) for a, b in e["runs"]]
    return rng(v, e)


def p_seed_m4750(e, ctx, a4, out):
    v = 100*(seed(ctx, "base")-seed(ctx, "M4750"))/seed(ctx, "base")
    return dict(**vq(within(v, e["value"], 1)), value=v)


def p_halo_seed_range(e, ctx, a4, out):
    return rng([seed(ctx, p) for p in e["runs"]], e)


def p_halo_monotone(e, ctx, a4, out):
    m = [seed(ctx, p) for p in e["order"]]
    return dict(**vq(all(x > y for x, y in zip(m[:-1], m[1:]))), value=dict(zip(e["order"], m)),
                note="the halo-inside-cloud fractions are the plan's drafting values, checked as quoted")


def p_halo_tc(e, ctx, a4, out):
    acting = ["base_acting", "base_acting_c10", "base_acting_m1e7", "n1e3_acting", "n1e5_acting"]
    t = [seed(ctx, p, "T_c") for p in acting]
    hi, lo, b = max(t), min(t), seed(ctx, "base", "T_c")
    ok = within(hi, 131000, 1000) and within(lo, 60000, 1000) and within(b, 144000, 1000)
    return dict(**vq(ok), value=[hi, lo, b])


def p_m13_sparse(e, ctx, a4, out):
    runs = e["runs"]
    n0 = [ctx["hists"][p]["seed"][0]["n_c"] for p in runs]
    m = [seed(ctx, p) for p in runs]
    t = sum(seed(ctx, p, "T_c") for p in runs)/len(runs)
    lightest = sorted(ctx["seeded"], key=lambda p: seed(ctx, p))[:3]
    ok = within(min(n0), 137, 1) and within(max(n0), 403, 1) and within(min(m), .009, .001) and \
        within(max(m), .010, .001) and 54500 <= t < 55500 and set(lightest) == set(runs)
    return dict(**vq(ok), value=dict(n_H=n0, seed_msun=m, mean_T=t, lightest=lightest))


def p_sink_1000(e, ctx, a4, out):
    v = {p: sink_at(ctx, p, 1000) for p in ctx["seeded"]}
    lo, hi = min(v.values()), max(v.values())
    am = max(v, key=v.get)
    ok = within(lo, 95, 1) and within(hi, 36000, 1000) and am == e["argmax"]
    return dict(**vq(ok), value=dict(min=lo, max=hi, argmax=am, argmin=min(v, key=v.get)))


def p_supply_tff(e, ctx, a4, out):
    return rng(seeded_values(ctx, lambda p: supply_end(ctx, p)/ctx["results"][p]["t_ff_s"]), e)


def p_halo_slows(e, ctx, a4, out):
    v = [sink_at(ctx, "base_acting", 100), sink_at(ctx, "base", 100), supply_end(ctx, "base_acting")/KYR,
         supply_end(ctx, "base")/KYR]
    ok = all(within(x, num(p), 1) for x, p in zip(v, e["printed"]))
    return dict(**vq(ok), value=v)


def p_stop_inventory(e, ctx, a4, out):
    a5 = ctx["a5"]
    p1_only = [p for p in ctx["seeded"] if a5[p]["P1"] and not a5[p]["P2"]]
    both = [p for p in ctx["seeded"] if a5[p]["both"]]
    w = a5["warmer_incoming_gas"]
    ok = len(p1_only) == 18 and both == ["warmer_incoming_gas"] and w["outer"]["velocity_class"] == "outward"
    return dict(**vq(ok, "warmer_incoming_gas meets both stop conditions; no exclusive cause is assigned (FND-08)"),
                value=dict(P1_only=len(p1_only), both=both))


def p_outer_frac(e, ctx, a4, out):
    pop = [p for p in ctx["seeded"] if p != "warmer_incoming_gas"]
    fr = [100*ctx["a5"][p]["outer"]["fraction"] for p in pop]
    bound = all(ctx["a5"][p]["outer"]["interval"][1] < 0 and ctx["a5"][p]["outer"]["velocity_class"] == "inward" for p in pop)
    r = rng(fr, e)
    r["verdict"] = verdict(r["verdict"] == "audited" and bound and len(pop) == 18)
    r["bound_and_infalling_under_all_four"] = bound
    return r


def p_last_shell(e, ctx, a4, out):
    v = [ctx["a5"][p]["outer"]["dm_g"]/A.MSUN for p in e["runs"]]
    lo, hi = e["interval"]
    return dict(**vq(all(lo <= x < hi for x in v)), value=v)


def p_conv_pairs(e, ctx, a4, out):
    got, ok = {}, True
    for p, (pm, pr) in e["printed"].items():
        m = 100*rel(seed(ctx, p+"_3072"), seed(ctx, p))
        r = 100*rel(seed(ctx, p+"_3072", "radius_cm"), seed(ctx, p, "radius_cm"))
        got[p] = [m, r]
        ok &= within(m, num(pm), .1) and within(r, num(pr), .1)
    return dict(**vq(ok), value=got)


def p_conv_1024(e, ctx, a4, out):
    v = []
    for p in ("base", "n1e3", "n1e5"):
        v += [100*rel(seed(ctx, p+"_1024"), seed(ctx, p)), 100*rel(seed(ctx, p+"_1024", "radius_cm"), seed(ctx, p, "radius_cm"))]
    r = rng(v, e)
    null = not ctx["a2"]["base_acting_1024"]["confirmed"]
    r["verdict"] = verdict(r["verdict"] == "audited" and null)
    return r


def p_conv_ba_inflow(e, ctx, a4, out):
    s = [conv_sink(ctx, "base_acting", y) for y in (10, 100, 1000)]
    se = conv_supply(ctx, "base_acting")
    ok = within(min(s), 1, 1) and within(max(s), 2, 1) and within(se, 17, 1)
    # literal and physical verdicts kept apart (plan: threshold_vs_literal)
    return dict(**vq(ok), value=dict(sink=s, supply_end=se),
                physical=dict(within_20pct=max(s+[se]) <= 100*CONVERGENCE_TOL,
                              sink_1000yr_within_10pct=s[2] <= 10.),
                note=f"literal: the printed 17% {'holds' if within(se, 17, 1) else 'fails'} ({se:.1f}%); physical: "
                     f"the 20% inflow test {'passes' if max(s+[se]) <= 100*CONVERGENCE_TOL else 'fails'} and the separate "
                     f"10% test on the 1,000-yr mass {'passes' if s[2] <= 10. else 'fails'}")


def p_conv_10yr_masses(e, ctx, a4, out):
    got, ok = {}, True
    for p, (a, b, d) in e["printed"].items():
        x, y, z = sink_at(ctx, p, 10), sink_at(ctx, p+"_3072", 10), conv_sink(ctx, p, 10)
        got[p] = [x, y, z]
        ok &= within(x, num(a), .1) and within(y, num(b), .1) and within(z, num(d), 1)
    return dict(**vq(ok), value=got)


def p_conv_100_1000(e, ctx, a4, out):
    pts = ("base", "n1e3", "n1e5")
    d100 = [conv_sink(ctx, p, 100) for p in pts]
    d1000 = [conv_sink(ctx, p, 1000) for p in pts]
    se = [conv_supply(ctx, p) for p in pts]
    pr = e["printed"]
    ok = all(within(x, num(y), 1) for x, y in zip(d100, pr["100yr"])) and \
        all(within(x, num(y), 1) for x, y in zip(d1000, pr["1000yr"])) and \
        within(min(se), num(pr["supply_end"][0]), 1) and within(max(se), num(pr["supply_end"][1]), 1)
    return dict(**vq(ok), value=dict(d100=d100, d1000=d1000, supply_end=se))


def p_conv_1000_within(e, ctx, a4, out):
    v = {p: conv_sink(ctx, p, 1000) for p in ctx["plan20"]["convergence_subset"]["points"]}
    return dict(**vq(max(v.values()) <= e["value"]), value=v)


def p_sens_mass(e, ctx, a4, out):
    pairs = {}
    for a, b in e["runs"]:
        ga, gb = initial(a)[2], initial(b)[2]
        same_grid = ga.size == gb.size and bool(np.array_equal(ga, gb))
        pairs[f"{a}/{b}"] = dict(same_index=ctx["a2"][a]["tracked"] == ctx["a2"][b]["tracked"],
                                 same_initial_dm=same_grid,
                                 initial_dm_max_rel=None if ga.size != gb.size else float(np.max(np.abs(ga-gb)/np.abs(gb))),
                                 equal_mass=seed(ctx, a) == seed(ctx, b),
                                 hosts=[ctx["host"][a], ctx["host"][b]],
                                 numpy=[ctx["results"][a]["numpy"], ctx["results"][b]["numpy"]])
    ok = all(x["same_index"] and x["equal_mass"] for x in pairs.values())
    diff = [k for k, x in pairs.items() if not x["same_initial_dm"]]
    note = "needs no opacity value; computed from the seed states"
    if diff:
        note += (f". The premise 'same initial grid' fails for {diff}: their initial.npz dm arrays differ (see "
                 "initial_dm_max_rel), and the runs ran on different hosts with different NumPy versions; no cause "
                 "is assigned beyond those facts")
    return dict(**vq(ok), value=pairs, note=note)


def sens_pairs():
    return [("n1e5", "n1e5_x0"), ("n1e5", "n1e5_x10"), ("base_acting_c10", "base_acting_c10_x0"),
            ("base_acting_c10", "base_acting_c10_x10")]


def p_sens_radius(e, ctx, a4, out):
    v = max(rel(seed(ctx, b, "radius_cm"), seed(ctx, a, "radius_cm")) for a, b in sens_pairs())
    return dict(**vq(v < e["value"]), value=v, note="needs no opacity value; computed from the seed states")


def p_sens_10pct(e, ctx, a4, out):
    v = {f"{a}/{b}": [rel(seed(ctx, b), seed(ctx, a)), rel(seed(ctx, b, "radius_cm"), seed(ctx, a, "radius_cm"))]
         for a, b in sens_pairs()}
    conf = all(ctx["a2"][b]["confirmed"] for _, b in sens_pairs())
    return dict(**vq(conf and max(max(x) for x in v.values()) <= .1), value=v,
                note="needs no opacity value; computed from the seed states")


def p_control(e, ctx, a4, out):
    a9 = out["A9"]
    shared = a9["history"]["seed_shared"] if "seed_shared" in a9["history"] else None
    ok = a9["equal"] and shared == e["value"]
    return dict(**vq(ok), value=shared)


def p_turbulent(e, ctx, a4, out):
    p = "turbulent_support"
    r = ctx["results"][p]
    row = ctx["hists"][p]["seed"][0]
    _, v, _ = initial(p)
    z = np.load(os.path.join(A.RUNS, p, "final_state.npz"), allow_pickle=False)
    meta = json.loads(str(z["meta"]))
    rho = A.density(z["r"], z["dm"])
    vals = [row["n_c"], row["T_c"], meta["t"]/r["t_ff_s"], r["seed_steps"], float(rho[0]/A.MASS_PER_H), float(z["T"][0])]
    ok = all(within(x, num(s), unit_of(s)) for x, s in zip(vals, e["printed"])) and float(v[-1]) > 0
    q = f"'no failed step': seed_failure is {r['seed_failure']} and T_retries {r['T_retries']}, with {r['retries']} step retries recorded"
    return dict(**vq(ok, q), value=vals, note=q)


def p_ba1024(e, ctx, a4, out):
    z = np.load(os.path.join(A.RUNS, "base_acting_1024", "final_state.npz"), allow_pickle=False)
    rho = A.density(z["r"], z["dm"])
    vals = [float(rho[0]/A.MASS_PER_H), float(z["T"][0])]
    ok = all(within(x, num(s), unit_of(s)) for x, s in zip(vals, e["printed"]))
    return dict(**vq(ok), value=vals)


def p_hostcheck(e, ctx, a4, out):
    cloud = os.path.exists(os.path.join(A.M20, "hostcheck", "cloud", "hostcheck.npz"))
    yix = os.path.exists(os.path.join(A.RUNS, "hostcheck-yixin", "hostcheck.npz"))
    return dict(verdict="not auditable" if not (cloud and yix) else "unavailable", value=None,
                note=f"the cloud reference {'is' if cloud else 'is not'} saved (experiments/m20/hostcheck/cloud/hostcheck.npz), "
                     f"but sweep-runs/hostcheck-yixin {'has' if yix else 'lacks'} the state NPZ the nine-field comparison needs; "
                     "its hostcheck.json gives only the summary")


PROSE = {
    "P.counts.seeded": p_counts_seeded, "P.counts.censored": p_counts_censored,
    "P.seed_mass_range": p_seed_mass_range, "P.seed_radius_range": p_seed_radius_range,
    "P.none_model_limited": pending, "P.none_resolution_limited": p_none_resolution,
    "P.gas_fraction": p_gas_fraction, "P.supply_end_range": p_supply_end_range, "P.seed_fold": p_seed_fold,
    "P.sink_fold": p_sink_fold, "P.dots_folds": p_dots_folds, "P.waiver_count": pending,
    "P.waiver_members": pending, "P.waiver_set_named": pending, "P.conv_seed_5p1": p_conv_seed,
    "P.conv_10yr_range": p_conv_10yr_range, "P.deadlines": p_deadlines, "P.inflow_stops": p_inflow_stops,
    "P.save_every": p_save_every, "P.plan_frozen": p_plan_frozen, "P.amendments": p_amendments,
    "P.points": p_points, "P.baseline_cloud": p_baseline_cloud, "P.halos": p_halos,
    "P.label_threshold": p_label_threshold, "P.runs_hosts": p_runs_hosts, "P.runs_ended": p_runs_ended,
    "P.ledger": p_ledger, "P.restarts": p_restarts, "P.relabel_agree": p_relabel,
    "P.central_density": p_central_density, "P.seed_oaat_1pct": p_seed_oaat,
    "P.seed_density_range": p_seed_density, "P.seed_M4750": p_seed_m4750, "P.halo_seed_range": p_halo_seed_range,
    "P.halo_monotone": p_halo_monotone, "P.halo_Tc": p_halo_tc, "P.m13_sparse": p_m13_sparse,
    "P.sink_1000_range": p_sink_1000, "P.supply_end_tff": p_supply_tff, "P.halo_slows": p_halo_slows,
    "P.stop_inventory": p_stop_inventory, "P.outer_shell_frac": p_outer_frac, "P.last_shell_210": p_last_shell,
    "P.conv_pairs": p_conv_pairs, "P.conv_1024": p_conv_1024, "P.conv_base_acting_inflow": p_conv_ba_inflow,
    "P.conv_10yr_masses": p_conv_10yr_masses, "P.conv_100_1000": p_conv_100_1000,
    "P.conv_1000_within10": p_conv_1000_within, "P.sens_mass": p_sens_mass, "P.sens_radius": p_sens_radius,
    "P.sens_10pct": p_sens_10pct, "P.sens_c10_m19": pending, "P.control": p_control,
    "P.turbulent": p_turbulent, "P.base_acting_1024": p_ba1024, "P.hostcheck": p_hostcheck,
}


def named(c, ctx):
    out = {}
    for key, n in c["named_comparisons"].items():
        if key == "base_control_duplicate":
            continue
        res = {}
        for a, b in n["pairs"]:
            if "comparison_time_yr" in n:
                vals = {y: (sink_at(ctx, a, y), sink_at(ctx, b, y)) for y in n["comparison_time_yr"]}
                res[f"{a}/{b}"] = dict(values=vals, holds=all(y < x for x, y in vals.values()))
            else:
                m = (seed(ctx, a), seed(ctx, b))
                t = (seed(ctx, a, "T_c"), seed(ctx, b, "T_c"))
                res[f"{a}/{b}"] = dict(mass=m, T_c=t, holds=m[1] < m[0] and t[1] < t[0])
        runs = sorted({x for pr in n["pairs"] for x in pr})
        a3 = {r: ctx["a3"].get(r, {}).get("verdict") for r in runs}
        out[key] = dict(pairs=res, verdict=verdict(all(x["holds"] for x in res.values())),
                        condition=TRACKER_CONDITION, a3_support_states=a3)
    return out


def entry_runs(e, ctx):
    """The runs a claim depends on, for A1 blocking: its point, its listed runs, else every result."""
    if "point" in e:
        return {e["point"]}
    runs = set()
    for x in e.get("runs", []):
        runs |= set(x) if isinstance(x, (list, tuple)) else {x}
    return runs or set(ctx["results"])


def evaluate(out, results, plan21, claims_path):
    c = A.load_json(claims_path)
    ctx = ctx_build(out, results, plan21)
    a4 = out["A4"] if out["A4_check"]["usable"] else None
    entries = {}
    for e in c["table"]:
        entries[e["id"]] = dict(printed=e.get("printed"), **table_entry(e, ctx, a4))
        a3 = ctx["a3"].get(e["point"], {})
        if e.get("component") in ("C2",) and a3.get("verdict") == "audited with a qualifier":
            entries[e["id"]]["a3_support_state"] = a3["qualifier"]
    for e in c["prose"]:
        if entry_runs(e, ctx) & ctx["blocked"] and e["kind"] not in ("not_auditable", "outside_scope"):
            entries[e["id"]] = dict(printed=e.get("printed", e.get("value")), verdict="not auditable", value=None,
                                    note=f"blocked by A1: {sorted(entry_runs(e, ctx) & ctx['blocked'])}")
            continue
        try:
            entries[e["id"]] = dict(printed=e.get("printed", e.get("value")), **prose_entry(e, ctx, a4, out))
        except Exception as exc:          # an entry that cannot be computed is unavailable, never passed
            entries[e["id"]] = dict(verdict="unavailable", value=None, note=f"{type(exc).__name__}: {exc}")
    # every qualified entry carries its reason
    silent = sorted(k for k, v in entries.items() if v["verdict"] == "audited with a qualifier"
                    and not (v.get("qualifier") or v.get("note")))
    nc = named(c, ctx)
    nc["base_control_duplicate"] = dict(verdict=out["A9"]["verdict"])
    from collections import Counter
    with_components = {k: dict(summary=v["verdict"], components={n: x["verdict"] for n, x in v["components"].items()})
                       for k, v in entries.items() if "components" in v}
    summary = dict(entries=len(entries), verdicts=dict(Counter(v["verdict"] for v in entries.values())),
                   named_comparisons={k: v["verdict"] for k, v in nc.items()},
                   contradicted=sorted(k for k, v in entries.items() if v["verdict"] == "contradicted"),
                   qualified={k: v.get("qualifier") or v.get("note") for k, v in entries.items()
                              if v["verdict"] == "audited with a qualifier"},
                   not_auditable=sorted(k for k, v in entries.items() if v["verdict"] == "not auditable"),
                   pending_A4=sorted(k for k, v in entries.items() if v["verdict"] == "pending A4"),
                   unavailable=sorted(k for k, v in entries.items() if v["verdict"] == "unavailable"),
                   qualified_without_reason=silent,
                   claims_with_components=with_components,
                   label_rebuild=out["qualification"]["summary"],
                   A4_status=out["A4_check"]["status"])
    return dict(entries=entries, named_comparisons=nc, summary=summary)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--a4", default=os.path.join(HERE, "audit-a4.json"))
    ap.add_argument("--out", default=os.path.join(HERE, "audit.json"))
    a = ap.parse_args(argv)
    out = audit(a.a4)
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    foreign = sorted(m for m in sys.modules if m.startswith("experiments.") and m != __name__
                     and m not in ("experiments.m21",))
    if foreign:
        raise SystemExit(f"independence check failed: {foreign}")
    print(json.dumps(out["A10"]["summary"], indent=1))


if __name__ == "__main__":
    main()
