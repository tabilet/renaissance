"""Rebuilding from records (plan sections 2, 4 and 5.1; Dots, 0054989 items 2, 4 and 6): one
rebuild code, run on the reducer's records and, separately, on the reference records, at full
cadence or subsampled to a combination's grid. Everything that depends on sampling is rebuilt
from the retained records alone: links and lineages from DM shares, backward differences
(v_s, the R_200 flux from the stored shell contents, DM growth), flux windows, labels, event
brackets, outcomes and the cohort ledger. No rate is copied from a decision-dump record.

A run is a list of dumps {"t", "z", "cycle", "box", "records"}; "records" None marks a missed
or failed dump (a coverage gap with its reason under "reason").

Decisions and horizons are explicit: P1's primary is z = 18 to z = 16, its secondary z = 22
to z = 16, A's secondary horizon z = 15. Features use only the permitted prefix (dumps at or
before the decision date).
"""
import math

import numpy as np

from experiments.stg04_3d.analysis import p1
from experiments.stg04_3d.common.compare import compare
from experiments.stg04_3d.rebuild import history, tracks as T

ENDPOINTS = ("E1", "cooled", "E2")
RADII = ("r0.05", "r0.1", "r0.2")
GROWTH_MYR = 22.0                  # DM growth over 22 Myr before the decision (provisional)
PROXY_THRESHOLD = 1.0              # the binding proxy's frozen threshold (provisional, from T2)
KMS_KPC_MYR = 1.022712165e-3
UNAVAIL = "unavailable"


def subsample(run, keep):
    """The dumps at the given indices (a combination's grid plus the kept dumps)."""
    return [run[i] for i in sorted(keep)]


def _index(run, z):
    i = next((i for i, d in enumerate(run) if d["z"] == z and d.get("records") is not None), None)
    if i is None:
        raise ValueError(f"no sampled dump at z = {z}")
    return i


def _get(v, f):
    """A field's value, or None if it is absent or declared unavailable."""
    if f in v.get(UNAVAIL, {}):
        return None
    return v.get(f)


# ----------------------------------------------------------------------------- states

def endpoint_state(run, j, key):
    """(E1, cooled, E2) present in the host's R_200 at dump j, or None for a gap or a failed
    centre; with the floor flag of the cores that make it present."""
    d = run[j]
    rec = d.get("records")
    if rec is None:
        return None, "missed dump"
    h = rec.get(key)
    if h is None:
        return None, "lost link"
    if not np.isfinite(h.get("R200", np.nan)):
        return None, "failed centre"
    box = d.get("box", float("inf"))
    st, floor = {}, {}
    for ep, kind, test in (("E1", "core", None), ("cooled", "labelled", None), ("E2", "core", "e2")):
        hit = [v for k, v in rec.items() if k[0] == kind and T.inside(h, v["centre"], box)
               and (test is None or v.get(test))]
        st[ep] = bool(hit)
        floor[ep] = any(v.get("floor") for v in hit)
    return (st, floor), None


def brackets(run, lineage, end=None):
    """Per endpoint, the first-seen bracket over the unit's lineage, with E2's loss after its
    onset, floor censoring and the coverage gaps with their reasons."""
    idx = sorted(lineage)
    states, reasons, floors = [], {}, []
    for j in range(idx[0], len(run)):
        if j in lineage:
            s, why = endpoint_state(run, j, lineage[j])
        elif j > idx[-1]:
            s, why = None, end[1] if end else "after the record"
        else:
            s, why = None, "missed dump"
        states.append(s)
        if why:
            reasons[run[j]["t"]] = why
    times = [run[j]["t"] for j in range(idx[0], len(run))]
    out = {}
    for ep in ENDPOINTS:
        seq = [None if s is None else s[0][ep] for s in states]
        b = history.bracket(seq)
        rec = {"lower_t": None if b["lower"] is None else times[b["lower"]],
               "upper_t": None if b["upper"] is None else times[b["upper"]],
               "left_censored": b["left_censored"], "widened": b["widened"],
               "right_censored": b["right_censored"],
               "floor_censored": bool(b["upper"] is not None and states[b["upper"]][1][ep]),
               "gaps": sorted((t, r) for t, r in reasons.items())}
        if ep == "E2" and b["upper"] is not None:
            after = seq[b["upper"]:]
            lost = next((k for k, x in enumerate(after) if x is False), None)
            rec["loss_t"] = None if lost is None else times[b["upper"] + lost]
        out[ep] = rec
    return out


# ----------------------------------------------------------------------------- features

def _r200_flux(shell, v_s, dr=0.02):
    """The R_200 inflow and outflow at surface speed v_s from the stored shell contents."""
    if shell is None or v_s is None:
        return None
    vr, m = (np.asarray(x, float) for x in shell)
    rel = vr - v_s
    k = KMS_KPC_MYR / dr
    fin = float((m[rel < 0] * -rel[rel < 0]).sum()) * k
    fout = float((m[rel > 0] * rel[rel > 0]).sum()) * k
    return {"in": fin, "out": fout, "net": fin - fout}


def backward_differences(run, tracks):
    """Per dump and host: v_s from the retained previous dump of its main progenitor (holding
    more than half its particles), and the R_200 gas and DM fluxes recomputed at that v_s."""
    out = {}
    for j in tracks.present:
        if j not in tracks.prev_of:
            continue
        a = tracks.prev_of[j]
        for k, h in T.hosts(run[j]).items():
            p, share = T.main_progenitor(tracks.prog[j].get(k, {}))
            prev = T.hosts(run[a]).get(p) if p is not None and share > 0.5 else None
            if prev is None or not np.isfinite(prev.get("R200", np.nan)) or not np.isfinite(h.get("R200", np.nan)):
                out[(j, k)] = None
                continue
            v_s = (h["R200"] - prev["R200"]) / (run[j]["t"] - run[a]["t"]) / KMS_KPC_MYR
            out[(j, k)] = {"v_s": v_s, "gas": _r200_flux(h.get("R200_shell_gas"), v_s),
                           "dm": _r200_flux(h.get("R200_shell_dm"), v_s)}
    return out


def _crossed(h):
    p = _get(h, "proxy")
    return p is not None and np.isfinite(p) and p <= PROXY_THRESHOLD


def _window_mean(ts, vals):
    """Time-weighted mean over the samples present (trapezoid over their own times); one
    sample is its own value."""
    if len(vals) == 1:
        return float(vals[0])
    ts, vals = np.asarray(ts, float), np.asarray(vals, float)
    return float(np.sum(0.5 * (vals[1:] + vals[:-1]) * np.diff(ts)) / (ts[-1] - ts[0]))


def features(run, tracks, di, key, back):
    """P1's inputs for one unit, from the permitted prefix only (dumps at or before di)."""
    h = T.hosts(run[di])[key]
    t_dec = run[di]["t"]
    f = {"M200": _get(h, "M200"), "proxy": _get(h, "proxy"), "W": _get(h, "W"), "K": _get(h, "K")}
    for r4 in ("rho_dm_local", "rho_gas_local", "shape_ba", "shape_ca", "tide"):
        f[r4] = _get(h, r4)
    # DM growth of the main progenitor over the 22 Myr before the decision, or since first
    # detection if shorter, with the span kept
    js = sorted(j for j in back if j <= di)
    j0 = next(j for j in js if t_dec - run[j]["t"] <= GROWTH_MYR + 1e-9)
    m0 = _get(T.hosts(run[j0])[back[j0]], "M200")
    span = t_dec - run[j0]["t"]
    f["growth_span"] = span
    f["growth"] = (f["M200"] - m0) / span if span > 0 and m0 is not None and f["M200"] is not None else None
    # pre-crossing flux window: samples before the first sampled crossing, or to the decision
    crossing = next((j for j in js if _crossed(T.hosts(run[j])[back[j]])), None)
    win = [j for j in js if crossing is None or j < crossing]
    f["first_crossing_t"] = None if crossing is None else run[crossing]["t"]
    for r in RADII:
        ok = [j for j in win if _get(T.hosts(run[j])[back[j]], r + "_gas_net") is not None]
        ts = [run[j]["t"] for j in ok]
        f[r + "_n_samples"] = len(ok)
        f[r + "_longest_gap"] = float(max(np.diff(ts))) if len(ts) > 1 else None
        for name, fld in (("net", "_gas_net"), ("gross_in", "_gas_in")):
            vals = [T.hosts(run[j])[back[j]][r + fld] for j in ok]
            f[r + "_" + name] = _window_mean(ts, vals) if vals else None
    f["offset"] = _get(h, "offset")                 # P1b, at the decision date
    f["R5"] = _get(h, "R5")
    return f


def eligibility(run, tracks, di, key, back, feats, b):
    first = min(back)
    return p1.Eligibility(
        already_cooled=bool(b["cooled"]["upper_t"] is not None and b["cooled"]["upper_t"] <= run[di]["t"]),
        left_censored=_crossed(T.hosts(run[first])[back[first]]),
        n_samples=min(feats[r + "_n_samples"] for r in RADII),
        valid_features=all(feats[k] is not None for k in ("M200", "proxy", "W", "K")))


# ----------------------------------------------------------------------------- outcomes

def _core_lineage_first(run, window, kind="labelled"):
    """For each labelled core in the window, whether its lineage (followed backwards by shared
    member tracers through consecutive dumps) was floor-affected when first seen."""
    first_floor, prev = {}, {}
    for j in window:
        cur = {}
        for k, v in run[j]["records"].items():
            if k[0] != kind:
                continue
            ms = set(v["members"])
            parents = [pk for pk, (pm, _) in prev.items() if ms & pm]
            ff = any(prev[pk][1] for pk in parents) if parents else bool(v.get("floor"))
            cur[k] = (ms, ff)
            first_floor[(j, k)] = ff or bool(v.get("floor"))
        prev = cur
    return first_floor


def outcomes(run, tracks, decision_z, horizon_z):
    """Section 5.1's outcome rule for every eligible FoF unit at the decision date, those
    with no assigned tracers included, over the dumps after the decision and up to the
    horizon only."""
    di = _index(run, decision_z)
    rec = run[di]["records"]
    box = run[di].get("box", float("inf"))
    units = sorted(k[1] for k, v in T.hosts(run[di]).items()
                   if v["n_dm"] >= T.MIN_MEMBERS and np.isfinite(v.get("R200", np.nan)))
    unit_of = {k[1]: v["unit"] for k, v in rec.items() if k[0] == "unit"}
    window = [j for j in tracks.present if j > di and run[j]["z"] >= horizon_z]
    fwd = {u: tracks.forward(di, ("host", u)) for u in units}
    lost = set()
    for u, (chain, end) in fwd.items():
        last = window[-1] if window else di
        if end is not None and end[0] <= last:
            lost.add(u)
        elif any(not np.isfinite(T.hosts(run[j]).get(chain.get(j), {}).get("R200", np.nan))
                 for j in window if j in chain):
            lost.add(u)
    first_floor = _core_lineage_first(run, window)
    cores = []
    for j in window:
        r = run[j]["records"]
        mass_of = {k[1]: _get(v, "mass") for k, v in r.items() if k[0] == "tracer"}
        for k, v in r.items():
            if k[0] != "labelled":
                continue
            tu = tuple(unit_of.get(t) if unit_of.get(t, -1) >= 0 else None for t in v["members"])
            tm = [mass_of.get(t) for t in v["members"]]
            recovery = (sum(tm) / v["mass"]) if v["members"] and None not in tm else (None if v["members"] else 1.0)
            desc = tuple(u for u in units if j in fwd[u][0] and
                         T.inside(T.hosts(run[j])[fwd[u][0][j]], v["centre"], box))
            cores.append(p1.LabelledCore(tu, float("nan") if recovery is None else recovery,
                                         unresolved_crossing=first_floor[(j, k)], descendant_of=desc))
    res = p1.unit_outcomes(units, cores, lost_before_outcome=sorted(lost))
    return {u: int(o) for u, o in res.items()}, sorted(lost), len(cores)


# ------------------------------------------------------------------------ cohort ledger

def statuses(run, tracks, endpoint, mass_floor):
    """Each host's status for one endpoint at each present dump: AT_RISK, USED_UP (an event
    seen in its lineage, its own or a parent's) or UNKNOWN (first detected already above the
    mass floor, a parent of unknown ancestry, or a missing or floor-affected state)."""
    st = {}
    for j in tracks.present:
        for k, h in T.hosts(run[j]).items():
            s, _ = endpoint_state(run, j, k)
            now = None if s is None else s[0][endpoint]
            floor = s is not None and s[1][endpoint]
            prog = tracks.prog.get(j, {}).get(k, {})
            if j not in tracks.prev_of or not prog:
                base = history.UNKNOWN if (h.get("M200") or 0) >= mass_floor else history.AT_RISK
            else:
                a = tracks.prev_of[j]
                base = history.descendant_status([st[(a, p)] for p in prog])
            if now is None or floor:
                st[(j, k)] = history.USED_UP if base == history.USED_UP else history.UNKNOWN
            elif now:
                st[(j, k)] = history.USED_UP
            else:
                st[(j, k)] = base
    return st


def ledger(run, endpoint, mass_floor, volume=1.0):
    """S-R1 to S-R8 and S-M1 to S-M6 over each interval between consecutive present dumps,
    from the records' links alone (Dots, 0054989 item 6). A is fixed at the interval's start."""
    tr = T.Tracks(run)
    st = statuses(run, tr, endpoint, mass_floor)
    out = []
    for a, b in zip(tr.present[:-1], tr.present[1:]):
        ha, hb = T.hosts(run[a]), T.hosts(run[b])
        A = [k for k in ha if st[(a, k)] == history.AT_RISK]
        into = {}
        for k in ha:
            d, _ = tr.desc[a].get(k, (None, 0.0))
            if d is not None:
                into.setdefault(d, []).append(k)
        roster = {}
        for k in A:
            d, _ = tr.desc[a].get(k, (None, 0.0))
            if d is None:
                roster[k] = history.Fate("loss", "lost link")
                continue
            hd = hb[d]
            if not np.isfinite(hd.get("R200", np.nan)):
                roster[k] = history.Fate("loss", "failed centre")
                continue
            if (hd.get("M200") or 0) < mass_floor:
                roster[k] = history.Fate("loss", "below mass floor")
                continue
            s, why = endpoint_state(run, b, d)
            if s is None:
                roster[k] = history.Fate("loss", why)
                continue
            event, floor = s[0][endpoint], s[1][endpoint]
            if floor:
                roster[k] = history.Fate("loss", "floor censored")
                continue
            parents = into[d]
            if len(parents) > 1:
                main, _ = T.main_progenitor(tr.prog[b].get(d, {}))
                fates = history.merger_fates({p: st[(a, p)] for p in parents}, main, event)
                roster[k] = fates[k]
            else:
                roster[k] = history.Fate("event" if event else "linked")
        entrants = [k for k in hb if not tr.prog[b].get(k)]
        ent_events = sum(1 for k in entrants if (endpoint_state(run, b, k)[0] or ({endpoint: False}, {}))[0][endpoint])
        iv = history.Interval(roster, len(entrants), run[b]["t"] - run[a]["t"], volume, ent_events)
        out.append({"t0": run[a]["t"], "t1": run[b]["t"], "gap": any(a < g < b for g in tr.gaps),
                    "ledger": history.ledger(iv)})
    return out


# ----------------------------------------------------------------------------- rebuild

def rebuild(run, decision_z, horizon_z, mass_floor=None):
    """Everything P1 and the histories need, rebuilt from one side's records alone."""
    tr = T.Tracks(run)
    out = {}
    di = _index(run, decision_z)
    res, lost, n_cores = outcomes(run, tr, decision_z, horizon_z)
    for u, o in res.items():
        out[("outcome", decision_z, horizon_z, u)] = {"outcome": o, "lost": u in lost}
    for k in T.hosts(run[di]):
        if k[1] not in res:
            continue
        back = tr.backward(di, k)
        fwd, end = tr.forward(di, k)
        lineage = dict(back)
        lineage.update(fwd)
        b = brackets(run, lineage, end)
        f = features(run, tr, di, k, back)
        e = eligibility(run, tr, di, k, back, f, b)
        out[("feature", decision_z, k[1])] = f
        out[("eligibility", decision_z, k[1])] = {"eligible": p1.eligible(e),
                                                  "reasons": p1.exclusion_reasons(e)}
        for ep, v in b.items():
            out[("bracket", decision_z, k[1], ep)] = v
    for (j, k), v in backward_differences(run, tr).items():
        if v is None:
            out[("R200_flux", run[j]["t"], k[1])] = {"available": False}
        else:
            out[("R200_flux", run[j]["t"], k[1])] = {"available": True, "v_s": v["v_s"],
                                                      **{f"{s}_{x}": v[s][x] for s in ("gas", "dm") for x in ("in", "out", "net")}}
    out[("coverage", decision_z)] = {"labelled_cores_in_window": n_cores, "gaps": [run[i]["t"] for i in tr.gaps]}
    if mass_floor is not None:
        for ep in ENDPOINTS:
            for iv in ledger(run, ep, mass_floor):
                out[("ledger", ep, iv["t0"])] = iv
    return out


# ------------------------------------------------------------------ full-cadence gate

def full_cadence_check(run_reducer, run_reference, expected, tolerances=None, decisions=((18.0, 16.0),),
                       rtol=1e-6, atol=1e-9, mass_floor=None):
    """Plan section 4's full-cadence check (Dots, 0054989 item 2): each side validated on its
    own (schedule, keys, required fields, explicit availability), then the records compared
    both ways at every dump, then the two rebuilds compared, all with the same frozen
    tolerances. Returns a validate.Gate with separate P1, P1b, P2 and replay results."""
    from experiments.stg04_3d.rebuild import validate as V
    gate = V.Gate()
    for side, run in (("reducer", run_reducer), ("reference", run_reference)):
        V.validate(run, expected, gate, side)
    if not gate.schedule_ok:
        return gate
    for i, (a, b) in enumerate(zip(run_reducer, run_reference)):
        if a.get("records") is None or b.get("records") is None:
            continue
        c = compare(a["records"], b["records"], rtol=rtol, atol=atol, tolerances=tolerances)
        V.charge(gate, c, f"dump {i}")
    for dz, hz in decisions:
        try:
            ra, rb = rebuild(run_reducer, dz, hz, mass_floor), rebuild(run_reference, dz, hz, mass_floor)
        except ValueError as e:
            gate.fail("P1", f"rebuild at z = {dz}: {e}")
            continue
        V.charge(gate, compare(ra, rb, rtol=rtol, atol=atol, tolerances=tolerances), f"rebuild z = {dz}")
    return gate
