"""Host links, lineages and descendants rebuilt from per-dump DM memberships (plan section
6.1 item 1 and section 5.1 "Units"; Dots, 0054989 items 4 and 6). A host's identity across
dumps follows DM shares, never its record key: the smallest particle ID can change under a
majority link. Links are rebuilt between consecutive retained dumps, so a subsampled run gets
its own links. A dump with no records (missed or failed) is skipped by the links and recorded
as a coverage gap."""
import numpy as np

MIN_MEMBERS = 32


def hosts(dump):
    rec = dump.get("records")
    if rec is None:
        return {}
    return {k: v for k, v in rec.items() if isinstance(k, tuple) and k[0] == "host"}


def link(prev, now):
    """prog[now_key] = {prev_key: share of now's particles from prev}; desc[prev_key] =
    (now_key receiving the largest share of prev's particles, that share), or (None, 0)."""
    owner = {}
    for k, v in prev.items():
        for i in v["dm_ids"]:
            owner[i] = k
    prog, recv = {}, {}
    for k, v in now.items():
        cnt = {}
        for i in v["dm_ids"]:
            o = owner.get(i)
            if o is not None:
                cnt[o] = cnt.get(o, 0) + 1
        prog[k] = {o: c / len(v["dm_ids"]) for o, c in cnt.items()}
        for o, c in cnt.items():
            recv.setdefault(o, {})[k] = c
    desc = {}
    for k, v in prev.items():
        got = recv.get(k, {})
        if not got:
            desc[k] = (None, 0.0)
        else:
            best = max(sorted(got), key=lambda h: got[h])
            desc[k] = (best, got[best] / len(v["dm_ids"]))
    return prog, desc


def main_progenitor(prog_of):
    if not prog_of:
        return None, 0.0
    best = max(sorted(prog_of), key=lambda k: prog_of[k])
    return best, prog_of[best]


class Tracks:
    """Links between consecutive dumps that have records, over one (possibly subsampled) run."""

    def __init__(self, run):
        self.run = run
        self.present = [i for i, d in enumerate(run) if d.get("records") is not None]
        self.gaps = [i for i, d in enumerate(run) if d.get("records") is None]
        self.prog, self.desc = {}, {}
        for a, b in zip(self.present[:-1], self.present[1:]):
            p, d = link(hosts(run[a]), hosts(run[b]))
            self.prog[b], self.desc[a] = p, d
        self.prev_of = {b: a for a, b in zip(self.present[:-1], self.present[1:])}
        self.next_of = {a: b for a, b in zip(self.present[:-1], self.present[1:])}

    def backward(self, j, key):
        """{dump index: host key} along the main progenitor, from j back to first detection."""
        out = {j: key}
        while j in self.prev_of:
            p, _ = main_progenitor(self.prog[j].get(key, {}))
            if p is None:
                break
            j = self.prev_of[j]
            key = p
            out[j] = key
        return out

    def forward(self, j, key):
        """({dump index: descendant key}, end): end is None if followed to the last dump, or
        (index, reason) where the record ends ("lost link")."""
        out = {j: key}
        while j in self.next_of:
            d, _ = self.desc[j].get(key, (None, 0.0))
            if d is None:
                return out, (self.next_of[j], "lost link")
            j = self.next_of[j]
            key = d
            out[j] = key
        return out, None

    def mergers(self, j):
        """At dump j: {now_key: [prev keys whose descendant it is]} with two or more."""
        if j not in self.prev_of:
            return {}
        a = self.prev_of[j]
        into = {}
        for pk, (d, _) in self.desc[a].items():
            if d is not None:
                into.setdefault(d, []).append(pk)
        return {k: sorted(v) for k, v in into.items() if len(v) > 1}


def minimum_image(d, box):
    d = np.asarray(d, float)
    return d - box * np.floor(d / box + 0.5)


def inside(host, point, box):
    R = host.get("R200")
    if R is None or not np.isfinite(R):
        return False
    return float(np.linalg.norm(minimum_image(np.asarray(point) - np.asarray(host["centre"]), box))) <= R
