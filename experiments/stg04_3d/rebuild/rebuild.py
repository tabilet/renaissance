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
import itertools
import math

import numpy as np

from experiments.stg04_3d.reducer import constants as C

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
        if ep == "E2":
            rec.update({"loss_lower_t": None, "loss_upper_t": None, "loss_widened": False})
        if ep == "E2" and b["upper"] is not None:
            # E2's loss as a bracket: the last dump still showing E2 and the first seen without
            # it, widened by any gap between them (Dots, b31a858 item 1)
            after = list(range(b["upper"], len(seq)))
            first_off = next((i for i in after if seq[i] is False), None)
            if first_off is None:
                rec["loss_lower_t"] = rec["loss_upper_t"] = None
                rec["loss_widened"] = False
            else:
                last_on = max(i for i in after if i < first_off and seq[i])
                rec["loss_lower_t"], rec["loss_upper_t"] = times[last_on], times[first_off]
                rec["loss_widened"] = any(seq[i] is None for i in range(last_on + 1, first_off))
        out[ep] = rec
    return out


# ----------------------------------------------------------------------------- features

G_KPC = C.G
_hubble = C.hubble


def shell_flux(contents, v_frame, v_s, dr, z):
    """A surface's inflow and outflow rebuilt from the stored raw shell contents, in the given
    frame and at surface speed v_s (Dots, b31a858 item 5)."""
    if contents is None or v_s is None or not contents["m"]:
        return {"in": 0.0, "out": 0.0, "net": 0.0} if contents is not None and v_s is not None else None
    d, v, m = (np.asarray(contents[x], float) for x in ("d", "v", "m"))
    r = np.linalg.norm(d, axis=1)
    u = v - np.asarray(v_frame, float)
    vr = np.einsum("ij,ij->i", u, d) / np.where(r > 0, r, 1) + _hubble(z) * r
    rel = vr - v_s
    k = KMS_KPC_MYR / dr
    fin = float((m[rel < 0] * -rel[rel < 0]).sum()) * k
    fout = float((m[rel > 0] * rel[rel > 0]).sum()) * k
    return {"in": fin, "out": fout, "net": fin - fout}


def profile_phi(prof, x):
    m = np.asarray(prof["gas_m"] + prof["dm_m"], float)
    r = np.asarray(prof["gas_r"] + prof["dm_r"], float)
    m, r = m[m > 0], r[m > 0]
    return np.array([-G_KPC * (m[r <= xi].sum() / max(xi, 1e-30) + np.sum(m[r > xi] / r[r > xi]))
                     for xi in np.atleast_1d(np.asarray(x, float))])


def profile_work(now, before, R, dt):
    """The interior work within R rebuilt from two profiles: the gas bins inside R (the fixed
    radii are bin edges), each at its mass-weighted radius, in both potentials, over dt. The
    reducer's per-element sum evaluates each element at its own radius; the two agree to the
    bins' width (tested)."""
    edges = np.asarray(now["edges"], float)
    gm, gr = np.asarray(now["gas_m"], float), np.asarray(now["gas_r"], float)
    s = (edges[1:] <= R * (1 + 1e-12)) & (gm > 0)
    if not s.any():
        return 0.0
    return float(np.dot(gm[s], profile_phi(now, gr[s]) - profile_phi(before, gr[s]))) / dt


def _min_image(d, box):
    return d - box * np.floor(d / box + 0.5)


def backward_differences(run, tracks):
    """Per dump and host, everything a backward difference feeds, rebuilt between retained
    dumps after any subsampling: v_s from the main progenitor (holding more than half its
    particles), the R_200 gas and DM fluxes at that v_s from the raw shell contents, the work
    within each fixed radius from the two profiles, and the moving aperture's supply in the
    frame of its centre's backward velocity."""
    out = {}
    for j in tracks.present:
        if j not in tracks.prev_of:
            continue
        a = tracks.prev_of[j]
        dt = run[j]["t"] - run[a]["t"]
        for k, h in T.hosts(run[j]).items():
            p, share = T.main_progenitor(tracks.prog[j].get(k, {}))
            prev = T.hosts(run[a]).get(p) if p is not None and share > 0.5 else None
            if prev is None or not np.isfinite(prev.get("R200", np.nan)) or not np.isfinite(h.get("R200", np.nan)):
                out[(j, k)] = None
                continue
            v_s = (h["R200"] - prev["R200"]) / dt / KMS_KPC_MYR
            sh = h.get("R200_shell") or {}
            rec = {"v_s": v_s}
            for s in ("gas", "dm"):
                f = shell_flux(sh.get(s), sh.get("v_frame"), v_s, sh.get("dr", 0.02), run[j]["z"])
                rec.update({f"R200_{s}_{x}": (f[x] if f else None) for x in ("in", "out", "net")})
            for r in RADII:
                rec[r + "_work"] = (profile_work(h["profile"], prev["profile"], float(r[1:]), dt)
                                    if "profile" in h and "profile" in prev else None)
            ash = h.get("ap_shell")
            if ash is not None and prev.get("ap_converged") and h.get("ap_converged"):
                box = run[j].get("box", 1e30)
                cv = _min_image(np.asarray(h["ap_centre"], float) - np.asarray(prev["ap_centre"], float), box) \
                    / dt / KMS_KPC_MYR
                rec["ap_centre_v"] = cv.tolist()
                for s in ("gas", "dm"):
                    f = shell_flux(ash.get(s), cv, 0.0, ash["dr"], run[j]["z"])
                    rec.update({f"ap_{s}_{x}": f[x] for x in ("in", "out", "net")})
            else:
                rec["ap_centre_v"] = None          # S-F3: no backward centre velocity
            # the DM-centred sensitivity: its velocity from the retained DM centres, its supply
            # from its own stored shell, whatever the gas centre did (Dots, 22ffe5d item 5)
            dsh = h.get("apdm_shell")
            box = run[j].get("box", 1e30)
            cvd = _min_image(np.asarray(h["centre"], float) - np.asarray(prev["centre"], float), box) \
                / dt / KMS_KPC_MYR
            rec["apdm_centre_v"] = cvd.tolist()
            if dsh is not None:
                for s in ("gas", "dm"):
                    f = shell_flux(dsh.get(s), cvd, 0.0, dsh["dr"], run[j]["z"])
                    rec.update({f"apdm_{s}_{x}": f[x] for x in ("in", "out", "net")})
            out[(j, k)] = rec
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


def _finite(x):
    return x is not None and not isinstance(x, bool) and np.isfinite(x)


H_INPUTS = ("M200", "proxy", "W", "K", "rho_dm_local", "rho_gas_local", "shape_ba", "shape_ca", "tide")


def features(run, tracks, di, key, back):
    """P1's inputs for one unit, from the permitted prefix only (dumps at or before di)."""
    h = T.hosts(run[di])[key]
    t_dec = run[di]["t"]
    f = {x: _get(h, x) for x in H_INPUTS}
    # DM growth of the main progenitor from the reducer history over the 22 Myr before the
    # decision, or since first detection if shorter, with the span kept (plan 5.1 baseline H):
    # the DM mass in each record, and only sampled dumps inside the window, never an earlier
    # kept dump, so z = 22 and z = 18 use the same definition (Dots, b31a858 item 3)
    js = sorted(j for j in back if j <= di)
    inwin = [j for j in js if t_dec - run[j]["t"] <= GROWTH_MYR + 1e-9 and run[j].get("sampled", True)]
    j0 = inwin[0]
    m0 = _get(T.hosts(run[j0])[back[j0]], "M_dm_fof")
    m1 = _get(h, "M_dm_fof")
    span = t_dec - run[j0]["t"]
    f["growth_span"] = span
    f["growth"] = (m1 - m0) / span if span > 0 and _finite(m0) and _finite(m1) else None
    # pre-crossing flux window: samples before the first sampled crossing, or to the decision;
    # valid samples (finite net and gross inflow at every radius) are counted on their own and
    # the others reported with their reason
    crossing = next((j for j in js if _crossed(T.hosts(run[j])[back[j]])), None)
    win = [j for j in js if crossing is None or j < crossing]
    f["first_crossing_t"] = None if crossing is None else run[crossing]["t"]
    excluded, valid = [], {}
    for r in RADII:
        ok = []
        for j in win:
            hh = T.hosts(run[j])[back[j]]
            bad = [fl for fl in ("_gas_net", "_gas_in") if not _finite(_get(hh, r + fl))]
            if bad:
                excluded.append([run[j]["t"], r, "no finite " + " and ".join(b[1:] for b in bad)])
            else:
                ok.append(j)
        valid[r] = set(ok)
        ts = [run[j]["t"] for j in ok]
        f[r + "_n_samples"] = len(ok)
        f[r + "_longest_gap"] = float(max(np.diff(ts))) if len(ts) > 1 else None
        for name, fld in (("net", "_gas_net"), ("gross_in", "_gas_in")):
            vals = [T.hosts(run[j])[back[j]][r + fld] for j in ok]
            f[r + "_" + name] = _window_mean(ts, vals) if vals else None
    f["excluded_samples"] = excluded
    # section 5.1's sample count: dumps valid at every radius at once (Dots, acf95f1 item 3);
    # the per-radius counts stay as diagnostics
    f["n_samples_joint"] = len(set.intersection(*valid.values())) if valid else 0
    f["offset"] = _get(h, "offset")                 # P1b, at the decision date
    f["R5"] = _get(h, "R5")
    return f


def _ancestry_cooled(run, tracks, di, key):
    """S-O2 by cumulative ancestry: the cooled label in any progenitor's gas, main or not, at
    any sampled dump up to the decision date (Dots, b31a858 item 3)."""
    for j, k in tracks.ancestors(di, key):
        if j > di:
            continue
        s, _ = endpoint_state(run, j, k)
        if s is not None and s[0]["cooled"]:
            return True
    return False


def eligibility(run, tracks, di, key, back, feats, b):
    first = min(back)
    flux_ok = all(_finite(feats[f"{r}_{x}"]) for r in RADII for x in ("net", "gross_in"))
    return p1.Eligibility(
        already_cooled=_ancestry_cooled(run, tracks, di, key),
        left_censored=_crossed(T.hosts(run[first])[back[first]]),
        n_samples=feats["n_samples_joint"],
        valid_features=all(_finite(feats[k]) for k in H_INPUTS + ("growth",)) and flux_ok)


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


def outcomes(run, tracks, decision_z, horizon_z, mass_floor=None):
    """Section 5.1's outcome rule for every eligible FoF unit at the decision date, those
    with no assigned tracers included, over the dumps after the decision and up to the
    horizon only. A unit whose complete follow-up stops in the window (a missed dump, a lost
    link, a failed centre, the mass floor) is lost before its outcome."""
    di = _index(run, decision_z)
    rec = run[di]["records"]
    box = run[di].get("box", float("inf"))
    units = sorted(k[1] for k, v in T.hosts(run[di]).items()
                   if v["n_dm"] >= T.MIN_MEMBERS and np.isfinite(v.get("R200", np.nan)))
    unit_of = {k[1]: v["unit"] for k, v in rec.items() if k[0] == "unit"}
    window = [j for j in range(di + 1, len(run)) if run[j]["z"] >= horizon_z]
    fwd = {u: tracks.forward(di, ("host", u), mass_floor) for u in units}
    lost = set()
    for u, (chain, end) in fwd.items():
        last = window[-1] if window else di
        if end is not None and end[0] <= last:
            lost.add(u)
    window = [j for j in window if j in tracks.present]
    # the horizon itself must be covered: follow-up that stops at the last available dump
    # before it is incomplete, never a negative (Dots, acf95f1 item 3)
    covered = any(run[j]["z"] == horizon_z for j in window)
    incomplete = set() if covered else set(units)
    first_floor = _core_lineage_first(run, window)
    cores = []
    for j in window:
        r = run[j]["records"]
        w = (r.get(("weight", 0)) or {}).get("weight")
        for k, v in r.items():
            if k[0] != "labelled":
                continue
            tu = tuple(unit_of.get(t) if unit_of.get(t, -1) >= 0 else None for t in v["members"])
            recovery = mass_recovery(len(v["members"]), w, v["mass"])
            desc = tuple(u for u in units if j in fwd[u][0] and
                         T.inside(T.hosts(run[j])[fwd[u][0][j]], v["centre"], box))
            cores.append(p1.LabelledCore(tu, float("nan") if recovery is None else recovery,
                                         unresolved_crossing=first_floor[(j, k)], descendant_of=desc))
    res = p1.unit_outcomes(units, cores, lost_before_outcome=sorted(lost | incomplete))
    # section 5.1's lost-before-outcome fraction counts only units whose outcome the loss hid: a
    # unit already positive is not lost, and incomplete horizon coverage is reported apart
    # (Dots, 22ffe5d item 4)
    lost = {u for u in lost | incomplete if res[u] != p1.POSITIVE}
    return {u: int(o) for u, o in res.items()}, sorted(lost), len(cores)


def mass_recovery(n_members, weight, gas_mass):
    """Section 6.3's mass recovery of one labelled core: its member count times the run's
    represented gas mass per tracer (readers/floor.Run.weight: initial gas over tracers seeded),
    against the core's AMR gas mass. A tracer's native particle mass never enters. None where
    the weight or the core's gas mass is missing or not a finite positive number. No members gives 1.0 as a
    placeholder only: such a core has fewer than ten linked tracers, so p1.core_status classes
    it unassessable whatever the recovery, and the 1.0 is no evidence of recovery (Paper II
    collection specification, test 3; Dots' review of 5a58605, item 2)."""
    if n_members == 0:
        return 1.0
    for v in (weight, gas_mass):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not np.isfinite(v) or v <= 0:
            return None
    return n_members * weight / gas_mass


# ------------------------------------------------------------------------ cohort ledger

def statuses(run, tracks, endpoint, mass_floor, unseen=None):
    """Each host's status for one endpoint at each present dump: AT_RISK, USED_UP (an event
    seen in its lineage, its own or a parent's) or UNKNOWN (first detected already at or above
    the mass floor, a parent of unknown ancestry, or a missing or floor-affected state). A host
    first seen below the floor is at risk: its history counts, though it stays out of A until
    it reaches the floor (Dots, b31a858 item 4). unseen: filled with the (dump, host) pairs
    that are unknown only because their own state could not be seen at that dump."""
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
                if a != j - 1 and base == history.AT_RISK:
                    # across a missed dump the ancestry is unresolved: out of the next A
                    # (Dots, acf95f1 item 2)
                    base = history.UNKNOWN
            if now is None or floor:
                st[(j, k)] = history.USED_UP if base == history.USED_UP else history.UNKNOWN
                if unseen is not None and base == history.AT_RISK:
                    unseen.add((j, k))
            elif now:
                st[(j, k)] = history.USED_UP
            else:
                st[(j, k)] = base
    return st


def _at_or_above(h, floor):
    return (h.get("M200") or 0.0) >= floor


def ledger(run, endpoint, mass_floor, volume=1.0):
    """S-R1 to S-R8 and S-M1 to S-M6 over each interval between consecutive present dumps,
    from the records' links alone (Dots, 0054989 item 6; b31a858 item 4). A is fixed at the
    interval's start: hosts at risk and at or above the mass floor. An interval across a missed
    dump is not a longer complete link: every member of A is lost to it. A link needs a strict
    majority of the host's particles. A parent unknown only because its state was unseen at
    the start, merging into a descendant with an observed event, has an uncertain success time
    (S-M2): each feasible time is an assignment."""
    tr = T.Tracks(run)
    unseen = set()
    st = statuses(run, tr, endpoint, mass_floor, unseen)
    out = []
    for a, b in zip(tr.present[:-1], tr.present[1:]):
        ha, hb = T.hosts(run[a]), T.hosts(run[b])
        gap = b != a + 1
        A = [k for k in ha if st[(a, k)] == history.AT_RISK and _at_or_above(ha[k], mass_floor)]
        into = {}
        for k in ha:
            d, share = tr.desc[a].get(k, (None, 0.0))
            if d is not None and share > 0.5:
                into.setdefault(d, []).append(k)
        state_b = {d: endpoint_state(run, b, d)[0] for d in hb}
        # parents whose success time is uncertain in this interval: unknown only because their
        # own state was unseen at the start, and feeding some descendant that shows the
        # endpoint. The choice is then applied to every descendant they feed, event or not
        # (S-M1 to S-M3; Dots, d9cf915 item 2)
        shows = {d for d in hb if state_b[d] is not None and state_b[d][0][endpoint] and not state_b[d][1][endpoint]}
        uncertain = {p for d in shows for p in tr.prog[b].get(d, {}) if (a, p) in unseen} if not gap else set()
        roster = {}
        for k in A:
            d, share = tr.desc[a].get(k, (None, 0.0))
            if gap:
                roster[k] = history.Fate("loss", "missed dump")
                continue
            if d is None or share <= 0.5:
                roster[k] = history.Fate("loss", "lost link")
                continue
            hd = hb[d]
            if not np.isfinite(hd.get("R200", np.nan)):
                roster[k] = history.Fate("loss", "failed centre")
                continue
            if not _at_or_above(hd, mass_floor):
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
            # every progenitor of the descendant, any share, for prior success (S-M1, S-M2):
            # a used-up parent that sent it only a minority of its particles still uses it up
            parents = sorted(set(into.get(d, [])) | set(tr.prog[b].get(d, {})))
            if len(parents) > 1:
                main, _ = T.main_progenitor(tr.prog[b].get(d, {}))
                pst = {p: st[(a, p)] for p in parents}
                unc = sorted(p for p in parents if p in uncertain)
                if not unc:
                    roster[k] = history.merger_fates(pst, main, event)[k]
                    continue
                # each uncertain parent's success at the start (used up) or within the interval
                # (at risk at the start), from after_uncertain_success over the two times. The
                # choice belongs to the parent, so every descendant it feeds in this interval
                # reads the same one (S-M3; Dots, 22ffe5d item 1)
                options = sorted(history.after_uncertain_success([run[a]["t"], run[b]["t"]],
                                                                 run[a]["t"])["assignments"].items())
                alts = {}
                for combo in itertools.product(*[options for _ in unc]):
                    q = dict(pst)
                    q.update({p: c[1] for p, c in zip(unc, combo)})
                    key = tuple((f"parent {p[1]} at {run[a]['t']:g}", f"succeeded at {c[0]:g}")
                                for p, c in zip(unc, combo))
                    alts[key] = history.merger_fates(q, main, event)[k]
                if len({(f.kind, f.reason, f.unresolved_order) for f in alts.values()}) == 1:
                    roster[k] = next(iter(alts.values()))
                else:
                    roster[k] = history.Fate("merger", "uncertain success time", alternatives=alts)
            else:
                roster[k] = history.Fate("event" if event else "linked")
        entrants = [k for k in hb if not tr.prog[b].get(k)]
        # entrant events: observed, not floor-affected (Dots, b31a858 item 4)
        ent_events = sum(1 for k in entrants if state_b[k] is not None and state_b[k][0][endpoint]
                         and not state_b[k][1][endpoint])
        # observed first sites: descendants with a newly observed, unfloored event whose
        # parents were not used up, each counted once whatever its allocation
        sites = ent_events
        if not gap:
            for d in hb:
                parents = sorted(tr.prog[b].get(d, {}))
                if not parents:
                    continue
                sb = state_b[d]
                if sb is None or not sb[0][endpoint] or sb[1][endpoint]:
                    continue
                if any(st[(a, p)] == history.USED_UP for p in parents):
                    continue
                if all(st[(a, p)] == history.AT_RISK or (a, p) in unseen for p in parents):
                    sites += 1
        iv = history.Interval(roster, len(entrants), run[b]["t"] - run[a]["t"], volume, ent_events, sites)
        out.append({"t0": run[a]["t"], "t1": run[b]["t"], "gap": gap, "ledger": history.ledger(iv)})
    return out


# ----------------------------------------------------------------------------- rebuild

def _onset_and_loss(seq, times):
    """First-seen bracket and the loss bracket after it, for one boolean sequence with None at
    missed dumps: (lower_t, upper_t, widened) and (loss_lower_t, loss_upper_t, loss_widened)."""
    b = history.bracket(seq)
    out = {"lower_t": None if b["lower"] is None else times[b["lower"]],
           "upper_t": None if b["upper"] is None else times[b["upper"]],
           "left_censored": b["left_censored"], "widened": b["widened"], "right_censored": b["right_censored"],
           "loss_lower_t": None, "loss_upper_t": None, "loss_widened": False}
    if b["upper"] is not None:
        after = range(b["upper"], len(seq))
        off = next((i for i in after if seq[i] is False), None)
        if off is not None:
            on = max(i for i in after if i < off and seq[i])
            out.update(loss_lower_t=times[on], loss_upper_t=times[off],
                       loss_widened=any(seq[i] is None for i in range(on + 1, off)))
    return out


def core_tracks(run, tracks):
    """Core links by plan section 6.6 item 7, for E1 cores and labelled regions apart: a core
    takes the ID of the previous core holding the most of its member tracers; when a core
    splits, the child with the largest share of the parent's tracers keeps the ID and each other
    child gets a new ID recording its parent; a merged core records every parent. Links are
    between consecutive retained dumps only; across a missed dump every core starts a new ID.
    Each track carries its parents and, per endpoint, its first-seen and loss brackets over
    the dumps from its first sighting (absent: False; missed dump: None), so a continuous E2 is
    told from an intervening loss (Dots, acf95f1 item 1)."""
    out = {}
    times = [d["t"] for d in run]
    for kind in ("core", "labelled"):
        prev, ids = {}, {}                   # prev: key -> members at the last retained dump
        seen = {}                            # track id -> {dump index: record}
        parents_of, merged_from = {}, {}     # parents at birth; later mergers (time, parent id)
        for j in tracks.present:
            cur = {k: v for k, v in run[j]["records"].items() if k[0] == kind}
            linked = j - 1 in tracks.present and j - 1 == tracks.prev_of.get(j)
            best = {}
            if linked:
                for k, v in cur.items():
                    ms = set(v["members"])
                    ov = {pk: len(ms & pm) for pk, pm in prev.items() if ms & pm}
                    if ov:
                        best[k] = (max(sorted(ov), key=lambda pk: ov[pk]), sorted(ov))
            # each parent's ID goes to its child holding the largest share of its tracers
            heir = {}
            for k, (p, _) in best.items():
                share = len(set(cur[k]["members"]) & prev[p]) / max(len(prev[p]), 1)
                if p not in heir or share > heir[p][1] or (share == heir[p][1] and k < heir[p][0]):
                    heir[p] = (k, share)
            new_ids = {}
            for k in sorted(cur):
                if k in best and heir[best[k][0]][0] == k:
                    tid = ids[best[k][0]]
                else:
                    # a new ID: its parents at birth are kept apart from later merger links,
                    # so a later merger cannot erase a measured onset (Dots, d9cf915 item 1)
                    tid = (kind, times[j], k[1])
                    parents_of[tid] = [list(ids[p]) for p in best[k][1]] if k in best else []
                if k in best and len(best[k][1]) > 1:
                    merged = merged_from.setdefault(tid, [])
                    for p in best[k][1]:
                        if ids[p] != tid and not any(m[1:] == list(ids[p]) for m in merged) \
                                and list(ids[p]) not in parents_of[tid]:
                            merged.append([times[j]] + list(ids[p]))
                new_ids[k] = tid
                seen.setdefault(tid, {})[j] = cur[k]
            ids = new_ids
            prev = {k: set(v["members"]) for k, v in cur.items()}
        for tid, at in seen.items():
            j0, j1 = min(at), max(at)
            # an onset is bracketed from a verified dump just before with no such core, when the
            # track has no parent (its absence there is established); otherwise left-censored
            start = j0 - 1 if (j0 >= 1 and run[j0 - 1].get("records") is not None
                               and not parents_of.get(tid)) else j0
            idx = list(range(start, len(run)))
            # after the last sighting, an observed end (the next dump retained and linked) is
            # absence; identity broken by a missed dump is censored, never a loss (Dots,
            # 22ffe5d item 3)
            ended = j1 + 1 < len(run) and run[j1 + 1].get("records") is not None

            def seq(flag):
                out = []
                for i in idx:
                    if run[i].get("records") is None:
                        out.append(None)
                    elif i in at:
                        out.append(bool(flag(at[i])))
                    elif i < j0 or ended:
                        out.append(False)
                    else:
                        out.append(None)
                return out
            rec = {"first_t": times[j0], "last_t": times[j1], "n_seen": len(at),
                   "floor_at_first": bool(at[j0].get("floor")), "parents": parents_of.get(tid, []),
                   "merged_from": merged_from.get(tid, []),
                   "present": _onset_and_loss(seq(lambda v: True), [times[i] for i in idx]),
                   "E2": _onset_and_loss(seq(lambda v: v.get("e2")), [times[i] for i in idx])}
            if kind == "core":
                rec["cooled"] = _onset_and_loss(seq(lambda v: v.get("labelled")), [times[i] for i in idx])
            out[tid] = rec
    return out


def rebuild(run, decision_z, horizon_z, mass_floor):
    """Everything P1 and the histories need, rebuilt from one side's records alone: outcomes,
    features and eligibility for every unit, brackets with E2 loss for the decision lineages
    and every host track, core tracks, backward differences and the ledger for each endpoint
    (Dots, b31a858 item 1). mass_floor is required."""
    if mass_floor is None:
        raise ValueError("the ledger needs a mass floor")
    tr = T.Tracks(run)
    out = {}
    di = _index(run, decision_z)
    res, lost, n_cores = outcomes(run, tr, decision_z, horizon_z, mass_floor)
    for u, o in res.items():
        out[("outcome", decision_z, horizon_z, u)] = {"outcome": o, "lost": u in lost}
    for k in T.hosts(run[di]):
        if k[1] not in res:
            continue
        back = tr.backward(di, k)
        fwd, end = tr.forward(di, k, mass_floor)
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
    # every host track from its first detection (no progenitor), complete follow-up only
    for j in tr.present:
        for k in T.hosts(run[j]):
            if tr.prog.get(j, {}).get(k):
                continue
            fwd, end = tr.forward(j, k, mass_floor)
            for ep, v in brackets(run, fwd, end).items():
                out[("track_bracket", run[j]["t"], k[1], ep)] = dict(v, end=None if end is None else
                                                                    [run[min(end[0], len(run) - 1)]["t"], end[1]])
    for key, v in core_tracks(run, tr).items():
        out[("core_track",) + tuple(key)] = v
    for (j, k), v in backward_differences(run, tr).items():
        out[("backward", run[j]["t"], k[1])] = {"available": False} if v is None else {"available": True, **v}
    out[("coverage", decision_z)] = {"labelled_cores_in_window": n_cores, "gaps": [run[i]["t"] for i in tr.gaps],
                                     "horizon_covered": any(d["z"] == horizon_z and d.get("records") is not None
                                                            for d in run[di + 1:])}
    for ep in ENDPOINTS:
        for iv in ledger(run, ep, mass_floor):
            out[("ledger", ep, iv["t0"])] = iv
    return out


# ------------------------------------------------------------------ full-cadence gate

def full_cadence_check(run_reducer, run_reference, expected, tolerances=None, decisions=((18.0, 16.0),),
                       rtol=1e-6, atol=1e-9, mass_floor=None):
    """Plan section 4's full-cadence check (Dots, 0054989 item 2; b31a858 item 1): each side
    validated on its own against the native dumps' expectations (schedule, inventories, keys,
    required fields, justified availability), then the records compared both ways at every
    dump, then the two complete rebuilds, ledgers included, all with the same frozen
    tolerances. Returns a validate.Gate with separate P1, P1b, P2 and replay results."""
    if mass_floor is None:
        raise ValueError("the full-cadence check needs the mass floor: the ledger is part of it")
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
