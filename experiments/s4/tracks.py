"""S4-01: order-invariant track assignment and per-epoch parent links.

Archived defects: `_tracks` claims links greedily in input order, so it can
miss a valid assignment and depends on order; `_attach_parent` tests overlap
and orientation on first-epoch masks only.

Track rules (plan §3 S4-01):
- displacement (as archived): same axis count; centre shift at most
  max(3 dx, 0.40 |half-widths of the earlier object|); orientation >= 0.72;
  link cost = distance/allowable + 1 - orientation;
- assignment, lexicographic: (1) most complete disjoint tracks; (2) most
  partial tracks (two or more members) starting at the first epoch, then (3)
  their total length; (4) least total cost over every link of every counted
  track. Only assignments equal on (1) to (3) are compared on cost; those
  within 1e-9 of the optimal cost are tied, and every first-epoch object whose
  track differs among tied assignments is ambiguous (no parent link, never
  selectable). Exact enumeration per connected component.

Parent rules, checked at every epoch where both tracks have a member:
centre within parent half-widths x factor + 0.12; enclosed fraction >= 0.18;
orientation share >= 0.65; plus an optional caller check (the flow detector's
three-state parent flux). Decisions at boundary factors 0.85, 1.0 and 1.15 that
disagree make the link indeterminate. Parent score = min over epochs of
enclosed x share at factor 1.0; parents within 1e-9 of the best are tied, which
is ambiguous. The result is a "pattern link", not a transport claim.
"""
from dataclasses import dataclass, field

import numpy as np

PASS, FAIL, INDETERMINATE = "pass", "fail", "indeterminate"
TIE = 1e-9


@dataclass(frozen=True)
class TrackRules:
    time_center_fraction: float = .40
    time_orientation: float = .72
    min_shift_cells: float = 3.
    parent_overlap: float = .18
    parent_orientation: float = .65
    parent_extent_slack: float = .12
    boundary_factors: tuple = (.85, 1., 1.15)
    enumeration_limit: int = 2_000_000


def orientation(b1, b2, count):
    """Cosine of the largest principal angle between the first `count` axes."""
    return float(np.linalg.svd(np.asarray(b1)[:, :count].T@np.asarray(b2)[:, :count],
                               compute_uv=False)[-1])


def object_key(epoch, obj):
    """Canonical, input-order-free identity of one detection."""
    return (int(epoch), int(obj["axis_count"]),
            *map(float, np.round(np.asarray(obj["center"], dtype=float), 12)),
            *map(float, np.round(np.asarray(obj["halfwidths"], dtype=float), 12)),
            float(obj.get("scale", 0.)))


def link_cost(prev, obj, dx, rules=TrackRules()):
    """Archived displacement rule; None if the link is not allowed."""
    if obj["axis_count"] != prev["axis_count"]:
        return None
    distance = float(np.linalg.norm(np.asarray(obj["center"]) - np.asarray(prev["center"])))
    allowable = max(rules.min_shift_cells*dx,
                    rules.time_center_fraction*float(np.linalg.norm(prev["halfwidths"])))
    orient = orientation(obj["axes"], prev["axes"], obj["axis_count"])
    if distance <= allowable and orient >= rules.time_orientation:
        return distance/allowable + 1 - orient
    return None


@dataclass
class TrackResult:
    tracks: list            # list of dicts: members (list of keys), state, cost
    by_first: dict          # first-epoch key -> track dict
    ambiguous_groups: list = field(default_factory=list)
    enumeration_capped: int = 0


def assign(by_epoch, dx, rules=TrackRules()):
    """Exact lexicographic track assignment; input order does not matter."""
    T = len(by_epoch)
    keys = [[object_key(t, o) for o in objs] for t, objs in enumerate(by_epoch)]
    obj = {k: o for t in range(T) for k, o in zip(keys[t], by_epoch[t])}
    if len(obj) != sum(map(len, keys)):
        raise ValueError("two detections share a canonical key")
    succ = {}
    for t in range(T - 1):
        for ka in sorted(keys[t]):
            succ[ka] = []
            for kb in sorted(keys[t + 1]):
                c = link_cost(obj[ka], obj[kb], dx, rules)
                if c is not None:
                    succ[ka].append((kb, c))
    # Connected components over allowed links (undirected).
    parent = {k: k for k in obj}

    def find(k):
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k
    for ka, nbrs in succ.items():
        for kb, _ in nbrs:
            parent[find(ka)] = find(kb)
    comps = {}
    for k in obj:
        comps.setdefault(find(k), []).append(k)

    tracks, by_first, groups, capped = [], {}, [], 0
    for members in sorted(comps.values(), key=lambda ks: min(ks)):
        firsts = sorted(k for k in members if k[0] == 0)
        if not firsts:
            continue
        best, tied, n = _enumerate(firsts, succ, T, rules)
        if best is None:
            capped += 1
            for k in firsts:
                tr = dict(members=[k], state="ambiguous", cost=None, persistence=1,
                          reason="enumeration limit")
                tracks.append(tr)
                by_first[k] = tr
            continue
        chains = [dict(a) for a in tied]  # first key -> chain tuple
        group = []
        for k in firsts:
            options = {c[k] for c in chains}
            if len(options) == 1:
                chain = options.pop()
                tr = dict(members=list(chain), state="resolved", persistence=len(chain),
                          cost=_chain_cost(chain, succ))
            else:
                tr = dict(members=[k], state="ambiguous", persistence=None, cost=None,
                          alternatives=sorted(options))
                group.append(k)
            tracks.append(tr)
            by_first[k] = tr
        if group:
            groups.append(group)
    return TrackResult(tracks=tracks, by_first=by_first, ambiguous_groups=groups,
                       enumeration_capped=capped)


def _chain_cost(chain, succ):
    total = 0.
    for a, b in zip(chain, chain[1:]):
        total += dict(succ[a])[b]
    return total


def _enumerate(firsts, succ, T, rules):
    """All assignments of chains to first-epoch objects; returns optimum and ties."""
    options = {}
    for k in firsts:
        chains = []

        def extend(chain):
            chains.append(tuple(chain))
            for nb, _ in succ.get(chain[-1], ()):
                extend(chain + [nb])
        extend([k])
        options[k] = chains
    results = []
    count = 0

    def rec(i, used, picked):
        nonlocal count
        count += 1
        if count > rules.enumeration_limit:
            raise OverflowError
        if i == len(firsts):
            results.append(dict(picked))
            return
        k = firsts[i]
        for chain in options[k]:
            later = chain[1:]
            if any(x in used for x in later):
                continue
            picked[k] = chain
            rec(i + 1, used | set(later), picked)
            del picked[k]
    try:
        rec(0, frozenset(), {})
    except OverflowError:
        return None, None, count
    scored = []
    for a in results:
        complete = sum(len(c) == T for c in a.values())
        partial = [c for c in a.values() if 2 <= len(c) < T]
        cost = sum(_chain_cost(c, succ) for c in a.values())
        scored.append(((-complete, -len(partial), -sum(map(len, partial))), cost, a))
    disc = min(s[0] for s in scored)
    pool = [s for s in scored if s[0] == disc]
    best = min(s[1] for s in pool)
    tied = [s[2] for s in pool if s[1] <= best + TIE]
    return best, [sorted(t.items()) for t in tied], count


def parent_links(tracks, rules=TrackRules(), extra=None):
    """Per-epoch parent links between resolved tracks.

    `tracks`: dict id -> dict(axis_count, members=[{center, axes, halfwidths,
    points}] per epoch, or None where absent). `points` are the child's mask
    coordinates at that epoch. `extra(child_id, parent_id, factor)` may return
    a three-state verdict that must also pass (for example, parent flux).

    Returns dict child_id -> dict(state, parent, score, candidates), where state
    is one of "linked", "none", "indeterminate", "ambiguous".
    """
    out = {}
    for cid, child in tracks.items():
        scored, indeterminate = [], []
        for pid, par in tracks.items():
            if par["axis_count"] + 1 != child["axis_count"]:
                continue
            verdicts, scores = [], []
            for f in rules.boundary_factors:
                v, s = _parent_test(child, par, f, rules)
                if v == PASS and extra is not None:
                    v = extra(cid, pid, f)
                verdicts.append(v)
                if f == 1.:
                    scores.append(s)
            if INDETERMINATE in verdicts or len(set(verdicts)) > 1:
                indeterminate.append(pid)
            elif verdicts[0] == PASS:
                scored.append((scores[0], pid))
        if not scored and not indeterminate:
            out[cid] = dict(state="none", parent=None, score=None, candidates=[])
            continue
        if indeterminate:
            # An undecided candidate parent could outrank or replace any link.
            out[cid] = dict(state="indeterminate", parent=None, score=None,
                            candidates=sorted(indeterminate + [p for _, p in scored]))
            continue
        top = max(s for s, _ in scored)
        best = sorted(p for s, p in scored if s >= top - TIE)
        if len(best) > 1:
            out[cid] = dict(state="ambiguous", parent=None, score=top, candidates=best)
        else:
            out[cid] = dict(state="linked", parent=best[0], score=top, candidates=best)
    return out


def _parent_test(child, par, factor, rules):
    """(verdict, min over epochs of enclosed x share) at one boundary factor.

    An all-epoch parent claim needs both tracks present at every epoch; where
    either is missing the claim cannot be checked there, so the verdict is
    indeterminate unless an epoch that is present already fails.
    """
    scores = []
    incomplete = len(child["members"]) != len(par["members"])
    for c, p in zip(child["members"], par["members"]):
        if c is None or p is None:
            incomplete = True
            continue
        count = par["axis_count"]
        # Archived share: smallest singular value of parent axes vs child's first count+1.
        share = float(np.linalg.svd(np.asarray(p["axes"])[:, :count].T
                                    @ np.asarray(c["axes"])[:, :count + 1], compute_uv=False)[-1])
        if share < rules.parent_orientation:
            return FAIL, None
        reach = np.asarray(p["halfwidths"])*factor + rules.parent_extent_slack
        coords = (np.asarray(c["points"]) - p["center"])@np.asarray(p["axes"])
        enclosed = float(np.mean(np.all(np.abs(coords) <= reach, axis=1))) if len(coords) else 0.
        centre = np.abs((np.asarray(c["center"]) - p["center"])@np.asarray(p["axes"]))
        if enclosed < rules.parent_overlap or np.any(centre > reach):
            return FAIL, None
        scores.append(enclosed*share)
    if incomplete:
        return INDETERMINATE, None
    return PASS, min(scores)
