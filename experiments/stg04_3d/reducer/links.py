"""Links through mergers and splits (plan section 6.6 item 7) and unit assignment
(section 6.3)."""
from collections import Counter

import numpy as np


def host_links(prev_group, now_group, prev_ids, now_ids):
    """From per-particle group IDs at two dumps (-1 for none): for each current group, its
    progenitors with DM shares; for each previous group, its descendant (the current group
    holding a strict majority of its particles) or None (lost link)."""
    prev = dict(zip(np.asarray(prev_ids).tolist(), np.asarray(prev_group).tolist()))
    now = dict(zip(np.asarray(now_ids).tolist(), np.asarray(now_group).tolist()))
    progen = {}
    for pid, g in now.items():
        if g < 0:
            continue
        pg = prev.get(pid, -1)
        if pg >= 0:
            progen.setdefault(g, Counter())[pg] += 1
    sizes_now = Counter(g for g in now.values() if g >= 0)
    out_prog = {}
    for g, cnt in progen.items():
        out_prog[g] = {pg: n / sizes_now[g] for pg, n in cnt.items()}
    desc = {}
    sizes_prev = Counter(g for g in prev.values() if g >= 0)
    went = {}
    for pid, pg in prev.items():
        if pg >= 0:
            went.setdefault(pg, Counter())[now.get(pid, -1)] += 1
    for pg, cnt in went.items():
        g, n = cnt.most_common(1)[0]
        desc[pg] = g if (g >= 0 and n > sizes_prev[pg] / 2) else None
    return out_prog, desc


def main_progenitor(shares):
    """The progenitor with the largest DM share, and whether it holds more than half (which a
    valid R_200 backward difference needs)."""
    if not shares:
        return None, False
    pg = max(sorted(shares), key=lambda k: shares[k])
    return pg, shares[pg] > 0.5


def core_links(prev_members, now_members, next_id):
    """Core IDs follow tracers: a current core inherits the ID of the previous core holding
    most of its tracers; when one previous core feeds several, the largest share keeps the ID
    and the others get new IDs that record their parent; a merged core records every parent.
    prev_members, now_members: {core: [tracer IDs]} (now keyed by provisional labels).
    Returns ({label: id}, {id: parents}, next_id)."""
    owner = {t: cid for cid, ts in prev_members.items() for t in ts}
    best = {}
    parents = {}
    for lab, ts in now_members.items():
        cnt = Counter(owner[t] for t in ts if t in owner)
        if cnt:
            top = max(sorted(cnt), key=lambda k: cnt[k])
            best[lab] = (top, cnt[top])
            parents[lab] = sorted(cnt)
    claimed = {}
    for lab, (pid, n) in sorted(best.items(), key=lambda kv: (-kv[1][1], kv[0])):
        claimed.setdefault(pid, lab)
    ids, record = {}, {}
    for lab in sorted(now_members):
        if lab in best and claimed[best[lab][0]] == lab:
            ids[lab] = best[lab][0]
        else:
            ids[lab] = next_id
            next_id += 1
        record[ids[lab]] = parents.get(lab, [])
    return ids, record, next_id


def assign_units(tracer_pos, unit_centres, unit_r200):
    """Each tracer's unit: the unit whose R_200 sphere contains it, the smallest r / R_200 on
    overlap; -1 for none."""
    tp = np.asarray(tracer_pos, float)
    if len(unit_centres) == 0:
        return np.full(len(tp), -1)
    d = np.sqrt(((tp[:, None, :] - np.asarray(unit_centres, float)[None]) ** 2).sum(-1))
    x = d / np.asarray(unit_r200, float)[None]
    best = np.argmin(x, axis=1)
    return np.where(x[np.arange(len(tp)), best] <= 1.0, best, -1)
