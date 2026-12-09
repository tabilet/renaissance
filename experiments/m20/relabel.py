"""M20 row 5: every sweep label recomputed independently of the frozen scorer.

    python -m experiments.m20.relabel --runs experiments/m20/sweep-runs \
        --score experiments/m20/sweep-score.json --write experiments/m20/relabel.json

The plan (scoring) asks row 5 to recompute every label from the saved records. This file does
not import sweepscore.py. It reads the point lists, tolerances and label order from the frozen
plan's text values, and recomputes from each run's saved files:

- the seed phase's end: a deadline from the stored wall, step and model-time limits against the
  last seed history row; qualification from the history rows' ledger maximum and the saved
  state's finiteness;
- the seed: mass, radius and shells from the saved tracker's first confirmed support, central
  density and temperature from seed_state.npz, and both model-limited fractions from
  seed_state.npz through the model's own limitations() (M19's rule and the M20 rule);
- the inflow: the supply end from final_state.npz (no bound infalling shell or no shell left),
  its time from the inflow history, and the sink mass at 10, 100 and 1,000 yr by its own
  linear interpolation of the inflow history;
- convergence, sensitivity and the label with its qualifiers, from the plan's rules.

It then compares every label, qualifier and number with the frozen score and lists each
difference. It changes no file but the one it writes. It is outside sweep.code_hashes().
"""
import argparse
import json
import math
import os
import pickle
import sys

import numpy as np

from experiments.m20 import sweep as sw

HERE = os.path.dirname(os.path.abspath(__file__))
DEADLINES = ("deadline_time", "deadline_steps", "deadline_wall")
SINK_TIMES_YR = (10, 100, 1000)
RTOL = 1e-12      # numbers recomputed by a different path agree to rounding only


def plan_rules(plan):
    """Point lists, tolerances and the label threshold, read from the plan's own values."""
    pts = plan["points"]
    points = [k for g in ("one_at_a_time", "m13_states", "host") for k in pts[g] if k not in ("note", "not_run")]
    conv = plan["convergence_subset"]
    sens = plan["sensitivity_subset"]
    assert "<= 0.2" in conv["rule"] and "within 0.1" in sens["rule"]
    assert "exceeds 0.1" in plan["labels"]["model_limited"]
    return dict(points=points, convergence_points=list(conv["points"]), sensitivity_points=list(sens["points"]),
                convergence=0.2, sensitivity=0.1, model_limited=0.1, ledger=sw.LEDGER,
                max_steps=int(1e7))


def _load(d):
    with open(os.path.join(d, "result.json")) as fh:
        r = json.load(fh)
    with open(os.path.join(d, "history.json")) as fh:
        h = json.load(fh)
    with open(os.path.join(d, "tracker.pkl"), "rb") as fh:
        tracker = pickle.load(fh)
    return r, h, tracker


def _finite(model):
    return bool(all(np.isfinite(getattr(model, a)[model.k:]).all() for a in ("r", "v", "T", "x2", "xe", "y1", "y2")))


def recompute_run(d, rules):
    """One run's end, qualification, seed and inflow, from its saved files."""
    r, h, tracker = _load(d)
    seed_rows = h["seed"]
    last = seed_rows[-1]
    first = tracker.first_confirmed
    out = dict(run=r["run"])
    # seed phase end, from the limits and the last saved seed row
    if first is not None:
        reason = "confirmed_support"
    elif last["steps"] >= rules["max_steps"]:
        reason = "deadline_steps"
    elif last["t"] >= r["deadline_s"]:
        reason = "deadline_time"
    elif r["seed_wall_s"] >= r["seed_wall_limit_s"]:
        reason = "deadline_wall"
    else:
        reason = None
    out["seed_reason"] = reason
    ledger = max(row["ledger"] for row in seed_rows)
    state = os.path.join(d, "seed_state.npz" if first is not None else "final_state.npz")
    model = sw.Collapse.load(state)
    out["seed_qualifies"] = bool(reason is not None and _finite(model) and ledger <= rules["ledger"])
    out["seed_ledger_max_rows"] = ledger
    out["seed_ledger_stored"] = r["seed_ledger_worst"]
    if first is not None:
        k = int(first["tracked_inner_shells"])
        dm = model.dm[:k]
        rho = model.density()
        fr = {}
        for rule in ("m19", "m20"):
            why = model.limitations(range(k), rule=rule)
            lim = np.array([bool(w) for w in why])
            fr[rule] = float(np.sum(dm[lim])/np.sum(dm))
        out.update(mass_msun=float(first["tracked_inner_mass"]/sw.MSUN), radius_cm=float(first["tracked_inner_radius"]),
                   shells=k, rho_c=float(rho[0]), T_c=float(model.T[0]), support_time_s=float(first["time"]),
                   m19_fraction=fr["m19"], m20_fraction=fr["m20"])
    rows = h.get("inflow") or []
    if first is not None and rows:
        fin = sw.Collapse.load(os.path.join(d, "final_state.npz"))
        ended = bool(fin.k >= fin.dm.size-1 or fin.bound_infalling_mass() <= 0.)
        t = np.array([row["t_since_sink"] for row in rows])
        m = np.array([row["sink_mass"] for row in rows])
        at = {}
        for ty in SINK_TIMES_YR:
            x = ty*sw.YEAR
            at[f"{ty:g}"] = None if x > t[-1] else float(np.interp(x, t, m)/sw.MSUN)
        iledger = max(row["ledger"] for row in rows)
        out["inflow"] = dict(supply_ended=ended, supply_end_s=float(t[-1]) if ended else None,
                             supply_end_lower_bound_s=None if ended else float(t[-1]),
                             sink_mass_msun=float(fin.sink_mass/sw.MSUN), sink_mass_at_yr=at,
                             qualifies=bool(_finite(fin) and max(ledger, iledger) <= rules["ledger"]))
    return out


def _seeded(s):
    return s is not None and s["seed_qualifies"] and s["seed_reason"] == "confirmed_support"


def _rd(a, b):
    return abs(a-b)/abs(b)


def relabel(runs_dir):
    with open(sw.PLAN) as fh:
        rules = plan_rules(json.load(fh))
    names = sorted(n for n in os.listdir(runs_dir) if os.path.exists(os.path.join(runs_dir, n, "result.json")))
    S = {n: recompute_run(os.path.join(runs_dir, n), rules) for n in names}
    tol = rules["convergence"]
    conv = {}
    for p in rules["convergence_points"]:
        mid, hi, lo = S.get(p), S.get(f"{p}_3072"), S.get(f"{p}_1024")
        c = dict(evaluable=_seeded(mid) and _seeded(hi))
        if c["evaluable"]:
            c.update(mass=_rd(hi["mass_msun"], mid["mass_msun"]), radius=_rd(hi["radius_cm"], mid["radius_cm"]))
            c["within"] = c["mass"] <= tol and c["radius"] <= tol
        if _seeded(mid) and _seeded(lo):
            c["n1024"] = dict(mass=_rd(lo["mass_msun"], mid["mass_msun"]), radius=_rd(lo["radius_cm"], mid["radius_cm"]))
        a, b = (mid or {}).get("inflow"), (hi or {}).get("inflow")
        if a and b and a["qualifies"] and b["qualifies"]:
            vals = {}
            for ty in SINK_TIMES_YR:
                x, y = a["sink_mass_at_yr"][f"{ty:g}"], b["sink_mass_at_yr"][f"{ty:g}"]
                vals[f"sink_mass_{ty:g}yr"] = None if x in (None, 0) or y is None else _rd(y, x)
            x, y = a["supply_end_s"], b["supply_end_s"]
            vals["supply_end"] = None if x is None or y is None else _rd(y, x)
            got = [v for v in vals.values() if v is not None]
            vals["within"] = bool(got) and all(v <= tol for v in got)
            c["inflow"] = vals
        conv[p] = c
    sens = {}
    for p in rules["sensitivity_points"]:
        ok = []
        for tag in ("x0", "x10"):
            ref, s = S.get(p), S.get(f"{p}_{tag}")
            ok.append(_seeded(ref) and _seeded(s) and _rd(s["mass_msun"], ref["mass_msun"]) <= rules["sensitivity"]
                      and _rd(s["radius_cm"], ref["radius_cm"]) <= rules["sensitivity"])
        sens[p] = dict(passes=all(ok))
    labels = {}
    ml = rules["model_limited"]
    for p in rules["points"]:
        s, q = S.get(p), []
        if s is None or not s["seed_qualifies"]:
            labels[p] = dict(label=None, qualifiers=["unqualified: scored quantities not reported"])
            continue
        if s["seed_reason"] in DEADLINES:
            labels[p] = dict(label="no seed by deadline", qualifiers=["censored at "+s["seed_reason"]])
            continue
        if s["m19_fraction"] > ml and s["m20_fraction"] <= ml:
            q.append("waiver-dependent")
        if s["m20_fraction"] > ml:
            labels[p] = dict(label="model-limited", qualifiers=q)
            continue
        c = conv.get(p)
        if p in rules["convergence_points"]:
            if not c["evaluable"]:
                q.append("convergence not evaluable")
            elif not c["within"]:
                labels[p] = dict(label="resolution-limited", qualifiers=q)
                continue
        else:
            q.append("resolution checked on the subset only")
        inf = s.get("inflow")
        if inf is None or not inf["qualifies"]:
            q.append("inflow unqualified")
        elif inf["supply_end_s"] is None:
            q.append("supply end censored (lower bound)")
        if c is not None and c.get("inflow") is not None and not c["inflow"]["within"]:
            q.append("inflow not converged")
        labels[p] = dict(label="seed", qualifiers=q)
    return dict(points=labels, runs=S, convergence=conv, sensitivity=sens)


def _close(a, b):
    if a is None or b is None:
        return a is b
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b
    return math.isclose(a, b, rel_tol=RTOL, abs_tol=0.)


def compare(mine, frozen):
    """Every difference between the recomputation and the frozen score."""
    diff = []
    fp = frozen["points"]
    for p, v in mine["points"].items():
        if p not in fp:
            diff.append(f"{p}: not in the frozen score")
            continue
        if v["label"] != fp[p]["label"] or v["qualifiers"] != fp[p]["qualifiers"]:
            diff.append(f"{p}: label {v['label']!r} {v['qualifiers']} vs frozen {fp[p]['label']!r} {fp[p]['qualifiers']}")
    for p in fp:
        if p not in mine["points"]:
            diff.append(f"{p}: in the frozen score only")
    fr = frozen["runs"]
    keys = ("seed_reason", "seed_qualifies", "mass_msun", "radius_cm", "rho_c", "T_c", "support_time_s",
            "m19_fraction", "m20_fraction")
    for n, s in mine["runs"].items():
        f = fr.get(n)
        if f is None:
            diff.append(f"{n}: run not in the frozen score")
            continue
        for k in keys:
            a, b = s.get(k), f.get(k)
            if not (a == b if k == "seed_reason" else _close(a, b)):
                diff.append(f"{n}: {k} {a!r} vs frozen {b!r}")
        if s["seed_ledger_max_rows"] > s["seed_ledger_stored"]*(1+RTOL):
            diff.append(f"{n}: a saved seed row's ledger exceeds the stored worst")
        a, b = s.get("inflow"), f.get("inflow")
        if (a is None) != (b is None):
            diff.append(f"{n}: inflow present here {a is not None}, frozen {b is not None}")
        elif a is not None:
            for k in ("supply_end_s", "supply_end_lower_bound_s", "sink_mass_msun", "qualifies"):
                if not _close(a[k], b[k]):
                    diff.append(f"{n}: inflow {k} {a[k]!r} vs frozen {b[k]!r}")
            if (a["supply_end_s"] is not None) != (b["reason"] == "supply_end"):
                diff.append(f"{n}: supply end here {a['supply_end_s'] is not None}, frozen reason {b['reason']}")
            for t, x in a["sink_mass_at_yr"].items():
                if not _close(x, b["sink_mass_at_yr"][t]):
                    diff.append(f"{n}: sink mass at {t} yr {x!r} vs frozen {b['sink_mass_at_yr'][t]!r}")
    for p, c in mine["convergence"].items():
        f = frozen["convergence"][p]
        for k in ("evaluable", "mass", "radius", "within"):
            if not _close(c.get(k), f.get(k)):
                diff.append(f"convergence {p}: {k} {c.get(k)!r} vs frozen {f.get(k)!r}")
        if ("n1024" in c) != ("n1024" in f):
            diff.append(f"convergence {p}: N = 1,024 reported here {'n1024' in c}, frozen {'n1024' in f}")
        ci, fi = c.get("inflow"), f.get("inflow")
        if (ci is None) != (fi is None):
            diff.append(f"convergence {p}: inflow compared here {ci is not None}, frozen {fi is not None}")
        elif ci is not None:
            for k, v in ci.items():
                if not _close(v, fi.get(k)):
                    diff.append(f"convergence {p}: inflow {k} {v!r} vs frozen {fi.get(k)!r}")
    for p, s in mine["sensitivity"].items():
        if s["passes"] != frozen["sensitivity"][p]["passes"]:
            diff.append(f"sensitivity {p}: passes {s['passes']} vs frozen {frozen['sensitivity'][p]['passes']}")
    return diff


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--runs", required=True)
    ap.add_argument("--score", required=True)
    ap.add_argument("--write")
    a = ap.parse_args(argv)
    with open(a.score) as fh:
        frozen = json.load(fh)
    if not frozen.get("valid"):
        sys.exit("the frozen score is not valid")
    mine = relabel(a.runs)
    diff = compare(mine, frozen["score"])
    out = dict(agrees=not diff, differences=diff, relative_tolerance=RTOL,
               labels={p: v for p, v in mine["points"].items()}, recomputed=mine)
    text = json.dumps(out, indent=1, default=float)+"\n"
    if a.write:
        with open(a.write, "w") as fh:
            fh.write(text)
    print(json.dumps(dict(agrees=out["agrees"], differences=diff), indent=1))
    sys.exit(0 if out["agrees"] else 1)


if __name__ == "__main__":
    main()
