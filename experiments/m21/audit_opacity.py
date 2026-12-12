"""M21 A4: limitation bookkeeping at first confirmation, with M20's pinned opacity code.

This is the one Tier A check that cannot be independent: rule (d) asks whether out-of-range
opacity terms carry >= 0.01 of a mean, and only M20's opacity modules (SciPy-dependent)
define those shares. So this helper imports exactly the eight files plan.json pins
(independence.a4_helper), checks their SHA-256 against the frozen values before any
computation, rebuilds the per-shell inputs (density, composition, steady H- for kinetic
shells, Planck optical depth) itself from seed_state.npz, and refuses to write a result if any
other experiments module was loaded.

Run on a host with SciPy 1.18.1, from the repository root:
    python -m experiments.m21.audit_opacity --out experiments/m21/audit-a4.json
Then rerun experiments/m21/audit.py on any host to merge the result into audit.json.
"""
import argparse
import hashlib
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
RUNS = os.path.join(ROOT, "experiments", "m20", "sweep-runs")
PLAN = os.path.join(HERE, "plan.json")
THIS = "experiments.m21.audit_opacity"
DECODER = "experiments.m21.audit"          # data-only tracker decoder; imports no M20 code


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def pinned():
    plan = json.load(open(PLAN))
    dep = plan["independence"]["a4_helper"]["dependencies"]
    bad = {p: sha256(os.path.join(ROOT, p)) for p, h in dep.items() if sha256(os.path.join(ROOT, p)) != h}
    if bad:
        raise SystemExit(f"pinned dependency hashes differ, refusing to run: {bad}")
    return plan, dep


def allowed_modules(dep):
    mods = {p[:-3].replace("/", ".") for p in dep}
    pk = set()
    for m in mods:
        parts = m.split(".")
        pk |= {".".join(parts[:i]) for i in range(1, len(parts))}
    return mods | pk | {THIS, DECODER, "experiments.m21"}


def shell_inputs(s, meta, o20, v17):
    """Density, composition and Planck optical depth for the active shells, built here from
    the saved state with M20's Planck mean (the run's own H- free-free scale)."""
    k = int(meta["k"])
    sl = slice(k, None)
    r, dm = s["r"], s["dm"]
    dr = np.diff(r[k:])
    rho = np.zeros(dm.size)
    rho[k:] = dm[k:]/(4*np.pi/3*dr*(r[k+1:]**2+r[k+1:]*r[k:-1]+r[k:-1]**2))
    from experiments.m19 import eos
    n = rho/eos.MASS_PER_H
    comp = {key: s[key][sl] for key in ("xa", "x2", "xp", "xm", "xe", "y1", "y2")}
    T = s["T"][sl]
    Tc = np.clip(T, 10., 1e4)
    att, ass, neu, _ = v17.m12_coefficients(Tc)
    sink = ass*comp["xa"]+neu*comp["xe"]
    steady = np.where(sink > 0, att*comp["xa"]*comp["xe"]/np.where(sink > 0, sink, 1.), 0.)
    xm = np.where(s["equilibrium"][sl], comp["xm"], steady)
    if meta["physics"].get("kappa_planck") is not None:
        raise SystemExit("a fixed Planck opacity is outside this helper's scope")
    kP = o20.planck_mean(n[sl], T, comp, xm=xm, scale=meta["hm_ff_scale"])
    dtau = kP*rho[sl]*dr
    tau = np.cumsum(dtau[::-1])[::-1]-dtau+.5*dtau
    return k, n, tau


def limitations(s, meta, shells, o20, v17):
    """Reasons per shell under both rules from one opacity evaluation per shell:
    {"m19": [...], "m20": [...]}."""
    from experiments.m19 import eos
    k, n, tau = shell_inputs(s, meta, o20, v17)
    out = {"m19": [], "m20": []}
    for j in shells:
        c = {key: float(s[key][j]) for key in ("xa", "x2", "xp", "xm", "xe", "y1", "y2")}
        nj, Tj = float(n[j]), float(s["T"][j])
        base = []
        if Tj > eos.T_MAX:
            base.append("a")
        if eos.electron_degeneracy(nj, Tj, c) >= 1:
            base.append("b")
        if eos.electron_coupling(nj, Tj, c) >= 1:
            base.append("c")
        res = None
        if tau[j-k] >= .01 and Tj <= eos.T_MAX:
            res = o20.means(nj, Tj, c, cia_rosseland_scale=meta["physics"]["cia_rosseland_scale"],
                            scale=meta["hm_ff_scale"])
        for rule in ("m19", "m20"):
            why = list(base)
            if res is not None:
                for t in o20.counted_out_of_range(Tj, rule):
                    share = max(res["share_P"].get(t, 0.), res["share_R"].get(t, 0.))
                    if share >= .01:
                        why.append(f"d:{t}")
            out[rule].append(why)
    return out


def run_one(name, o20, v17, decode):
    d = os.path.join(RUNS, name)
    r = json.load(open(os.path.join(d, "result.json")))
    if r["seed_reason"] != "confirmed_support":
        return None
    tracker = decode(open(os.path.join(d, "tracker.pkl"), "rb").read())
    k = int(tracker["first_confirmed"]["tracked_inner_shells"])
    z = np.load(os.path.join(d, "seed_state.npz"), allow_pickle=False)
    meta = json.loads(str(z["meta"]))
    s = {key: z[key] for key in z.files if key != "meta"}
    dm = s["dm"][:k]
    res = dict(tracked=k, hm_ff_scale=meta["hm_ff_scale"])
    both = limitations(s, meta, range(k), o20, v17)
    for rule in ("m19", "m20"):
        why = both[rule]
        lim = np.array([bool(w) for w in why])
        res[f"{rule}_fraction"] = float(np.sum(dm[lim])/np.sum(dm))
        reasons = {}
        for w in why:
            for x in w:
                reasons[x] = reasons.get(x, 0)+1
        res[f"{rule}_limited_shells"] = int(lim.sum())
        res[f"{rule}_reasons"] = reasons
    rec19 = r["seed"]["model_limited_mass_fraction"]
    rec20 = (r["seed"].get("m20_rule") or {}).get("model_limited_mass_fraction")
    res.update(recorded_m19=rec19, recorded_m20=rec20,
               m19_matches=abs(res["m19_fraction"]-rec19) <= 1e-12,
               m20_matches=rec20 is None or abs(res["m20_fraction"]-rec20) <= 1e-12)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "audit-a4.json"))
    a = ap.parse_args(argv)
    plan, dep = pinned()
    import scipy
    want = plan["independence"]["a4_helper"]["requires"].split()[1].rstrip(";")
    if scipy.__version__ != want:
        print(f"note: SciPy {scipy.__version__}, plan names {want}; recorded in the output", flush=True)
    from experiments.m17 import vec as v17
    from experiments.m20 import opacity as o20
    from experiments.m21.audit import decode_tracker
    runs = {}
    for name in sorted(os.listdir(RUNS)):
        if os.path.isfile(os.path.join(RUNS, name, "result.json")):
            x = run_one(name, o20, v17, decode_tracker)
            if x is not None:
                runs[name] = x
                print(name, x["m19_fraction"], x["m20_fraction"], x["m19_matches"], x["m20_matches"], flush=True)
    loaded = sorted(m for m in sys.modules if m == "experiments" or m.startswith("experiments."))
    extra = sorted(set(loaded)-allowed_modules(dep))
    if extra:
        raise SystemExit(f"unlisted experiments modules were loaded, refusing to write: {extra}")
    out = dict(plan_sha256=sha256(PLAN), dependencies=dep, scipy=scipy.__version__, numpy=np.__version__,
               python=sys.version.split()[0], modules_loaded=loaded, runs=runs,
               all_match=all(v["m19_matches"] and v["m20_matches"] for v in runs.values()))
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)
    print("wrote", a.out, "runs", len(runs), "all recorded fractions reproduced:", out["all_match"])


if __name__ == "__main__":
    main()
