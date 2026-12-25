"""The reload comparison: whether two dumps hold the same state, in bounded memory (Dots' reviews
of 2026-12-24 at 22:18, 22:36 and 22:58 UTC). One path for every size.

The two dumps are validated independently against one particle contract and one field contract,
both from the frozen schema of the build and role (enzo_verify.Schema: the parameter file's
DataLabel fields, the particle datasets with the first NumberOfParticleAttributes attributes,
kinds, item sizes, exact dtypes where frozen, and the frozen extras), before anything is
converted or compared. A dataset neither contract nor the extras name, a missing one, a wrong
shape, kind, item size or dtype, or a missing grid group is a problem, and the comparison of
that part is not done.

Hierarchy: every Pointer line must parse, name grids of the hierarchy and appear once; exactly one
grid has no incoming pointer (the head of the top level); no chain may loop; no grid may be given
two parents; every grid must be reached once; every grid needs finite bounds with left < right and
a positive shape, and no two grids may share bounds and shape. Only fully validated trees are
compared, as the set of (child geometry, parent geometry or "top"), so grid numbers and order do
not matter.

Fields: per grid, matched by geometry, the SHA-256 of each field dataset's bytes with its dtype
and shape, read in slices of at most `Limits.read_bytes`.

Particles: per dump, one at a time, every particle becomes one fixed-width row (type, ID, owning
grid's geometry index, then every other contract column in the dump's own dtype), streamed in
slices of at most `Limits.slice_rows` into `Limits.buckets` scratch files chosen by a 64-bit mix
of (type, ID) (splitmix64, so IDs with a common stride do not share a bucket). A bucket larger
than `Limits.bucket_bytes` is split again with another seed, up to `Limits.split_depth` times,
and refused if still too large (only many rows with one identity stay together, and those are
repeats). Each bucket is then read alone, sorted by (type, ID), counted for repeats (exact and
global, since one identity always lands in one bucket) and hashed. Two dumps hold the same
particles when their counts by type, flagged tracer counts, column dtypes, grid geometries and
bucket digests are all equal.

Before any read or allocation, the hierarchy's particle counts and the contract's row width are
checked against `Limits.rows`, and the scratch the larger dump needs (rows x width x
`Limits.scratch_factor`, plus `Limits.reserve_bytes`) against the free space; the absolute
deadline is checked before every slice and every bucket. At most one HDF5 file is open at a time.
A limit that refuses raises Refused, which the caller reports as a failed comparison."""
import hashlib
import os
import re
import resource
import shutil
import tempfile
from dataclasses import dataclass

import numpy as np

from experiments.stg04_3d.readers import hdf5


class Refused(Exception):
    """A limit refused the comparison before or while it ran; nothing is concluded."""


@dataclass(frozen=True)
class Limits:
    slice_rows: int = 1 << 19            # particle rows read and written per slice
    read_bytes: int = 64 << 20           # bytes per field read
    buckets: int = 64
    bucket_bytes: int = 128 << 20        # a bucket larger than this is split again
    split_depth: int = 3
    rows: int = 1 << 26                  # particles per dump (2 x 256^3 = 33,554,432 fits)
    scratch_factor: float = 2.0          # bucket files plus one level of splits
    reserve_bytes: int = 1 << 30         # left free on the scratch volume


POINTER = re.compile(r"Pointer: Grid\[(\d+)\]->(NextGridThisLevel|NextGridNextLevel) = (\d+)$")
KEY_DTYPE = [("t", "<i8"), ("i", "<i8"), ("g", "<i8")]


def particle_contract(schema, ev):
    """((name, kind, item size), ...): the particle datasets every grid with particles holds."""
    names = (("particle_index", "particle_type") + ev.POSITION + ev.VELOCITY + ("particle_mass",)
             + ev.ATTRIBUTES[:schema.n_attributes])
    return tuple((n,) + schema.kind_and_size(n) for n in names)


def _frozen_dtype(schema, name):
    return dict(getattr(schema, "dtypes", ()) or ()).get(name)


# -- hierarchy ------------------------------------------------------------------------------
def _geometry(g):
    return (g.get("GridLeftEdge"), g.get("GridRightEdge"), g["shape"])


def hierarchy(param_path, grids):
    """(tree, problems): the canonical tree, or None with every problem found."""
    problems = []
    ids = {g["id"] for g in grids}
    geo = {}
    for g in grids:
        le, re_ = g.get("GridLeftEdge"), g.get("GridRightEdge")
        if (le is None or re_ is None or len(le) != 3 or len(re_) != 3
                or not all(np.isfinite(le)) or not all(np.isfinite(re_))
                or not all(a < b for a, b in zip(le, re_))):
            problems.append(f"grid {g['id']} has missing or invalid bounds")
        if len(g["shape"]) != 3 or not all(n > 0 for n in g["shape"]):
            problems.append(f"grid {g['id']} has an invalid shape {g['shape']}")
        k = _geometry(g)
        if k in geo.values():
            problems.append(f"grid {g['id']} has the same bounds and shape as another grid")
        geo[g["id"]] = k
    if any((not isinstance(g["id"], int)) or g["id"] <= 0 for g in grids):
        problems.append("a grid ID is not a positive integer")
    if any(g["n_particles"] < 0 for g in grids):
        problems.append("a grid has a negative particle count")
    problems += _strict_records(param_path)
    this, nxt = {}, {}
    with open(param_path + ".hierarchy") as f:
        for line in f:
            line = line.strip()
            if not line.startswith("Pointer"):
                continue
            m = POINTER.match(line)
            if not m:
                problems.append(f"malformed pointer line {line.strip()!r}")
                continue
            i, kind, j = int(m.group(1)), m.group(2), int(m.group(3))
            table = this if kind == "NextGridThisLevel" else nxt
            if i in table:
                problems.append(f"grid {i}'s {kind} is given twice")
                continue
            if i not in ids or (j and j not in ids):
                problems.append(f"a pointer names a grid not in the hierarchy ({i} -> {j})")
                continue
            table[i] = j
    incoming = {}
    for table in (this, nxt):
        for i, j in table.items():
            if j:
                incoming[j] = incoming.get(j, 0) + 1
    for j, n in sorted(incoming.items()):
        if n > 1:
            problems.append(f"grid {j} is pointed to {n} times")
    heads = sorted(i for i in ids if i not in incoming)
    if len(heads) != 1:
        problems.append(f"the hierarchy has {len(heads)} grids with no incoming pointer, not one")
    # one traversal from the sole head through both pointer kinds: a sibling keeps its
    # parent, a child's parent is the grid that points to it (Dots' 23:33 UTC review, item 1)
    placed = {}
    if len(heads) == 1:
        stack = [(heads[0], "top")]
        while stack:
            k, par = stack.pop()
            if k in placed:
                problems.append(f"grid {k} is reached twice")
                continue
            placed[k] = par
            if nxt.get(k):
                stack.append((nxt[k], k))
            if this.get(k):
                stack.append((this[k], par))
    missed = sorted(ids - set(placed))
    for i in missed:
        problems.append(f"grid {i} is not reached from the top level")
    # name any loop among the grids not reached, over both pointer kinds
    succ = {i: [j for j in (this.get(i, 0), nxt.get(i, 0)) if j] for i in ids}
    state, loops = {}, set()
    for start in missed:
        if state.get(start):
            continue
        path, on = [(start, iter(succ[start]))], {start}
        state[start] = 1
        while path:
            k, it = path[-1]
            j = next(it, None)
            if j is None:
                path.pop(); on.discard(k); state[k] = 2
                continue
            if j in on:
                cyc = frozenset([q for q, _ in path][[q for q, _ in path].index(j):])
                if cyc not in loops:
                    loops.add(cyc)
                    problems.append(f"the pointers through grids {sorted(cyc)} loop")
            elif not state.get(j):
                state[j] = 1
                on.add(j)
                path.append((j, iter(succ[j])))
    if problems:
        return None, problems
    tree = sorted(((geo[i], "top" if p == "top" else geo[p]) for i, p in placed.items()), key=repr)
    return tree, []


RECORD_KEYS = ("GridStartIndex", "GridEndIndex", "GridLeftEdge", "GridRightEdge",
               "BaryonFileName", "NumberOfParticles")


def _strict_records(param_path):
    """Every grid block of the hierarchy states each record once, with a parsable value."""
    problems, cur, seen = [], None, {}
    with open(param_path + ".hierarchy") as f:
        lines = [l.strip() for l in f]
    blocks = []
    for line in lines:
        m = re.match(r"(\w+)\s*=\s*(.*)$", line)
        if not m:
            continue
        k, v = m.groups()
        if k == "Grid":
            if not re.fullmatch(r"\d+", v.strip()):
                problems.append(f"grid record {v!r} is not a positive integer")
            cur = {}
            blocks.append((v.strip(), cur))
        elif cur is not None and k in RECORD_KEYS:
            if k in cur:
                problems.append(f"grid {blocks[-1][0]} states {k} twice")
            cur[k] = v.strip()
    for gid, rec in blocks:
        for k in RECORD_KEYS:
            if k not in rec:
                problems.append(f"grid {gid} lacks {k}")
        n = rec.get("NumberOfParticles")
        if n is not None and not re.fullmatch(r"\d+", n):
            problems.append(f"grid {gid} has particle count {n!r}")
    return problems


# -- one file open at a time ----------------------------------------------------------------
class _Files:
    def __init__(self, h5py):
        self.h5py, self.path, self.f = h5py, None, None

    def get(self, path):
        if path != self.path:
            self.close()
            self.f, self.path = self.h5py.File(path, "r"), path
        return self.f

    def close(self):
        if self.f is not None:
            try:
                self.f.close()
            except Exception:
                pass
        self.f, self.path = None, None


def _keys(f, grp):
    return sorted(f[grp].keys()) if grp in f else None


def _check(obj, name, shape, kind, size, want_dtype):
    out = []
    dt = np.dtype(obj.dtype)
    if tuple(obj.shape) != tuple(shape):
        out.append(f"{name}: shape {tuple(obj.shape)}, expected {tuple(shape)}")
    if dt.kind != kind:
        out.append(f"{name}: kind {dt.kind}, expected {kind}")
    if dt.itemsize != size:
        out.append(f"{name}: item size {dt.itemsize}, expected {size}")
    if want_dtype is not None and dt.str != want_dtype:
        out.append(f"{name}: dtype {dt.str}, expected {want_dtype}")
    return out


def slabs(shape, itemsize, read_bytes):
    """Index tuples that cover an array in C order, each at most `read_bytes` (one element at
    least): axis k is the outermost whose single index fits; the axes before it are walked one
    index at a time and axis k is cut into runs."""
    shape = tuple(int(x) for x in shape)
    if not shape:
        yield ()
        return
    k = 0
    while k < len(shape) - 1 and int(np.prod(shape[k + 1:], dtype=np.int64)) * itemsize > read_bytes:
        k += 1
    inner = int(np.prod(shape[k + 1:], dtype=np.int64)) * itemsize
    step = max(1, read_bytes // max(1, inner))
    for outer in (np.ndindex(*shape[:k]) if k else [()]):
        for s in range(0, shape[k], step):
            yield tuple(outer) + (slice(s, min(shape[k], s + step)),)


def _sliced_sha(obj, read_bytes, guard=None):
    h = hashlib.sha256()
    for idx in slabs(obj.shape, np.dtype(obj.dtype).itemsize, read_bytes):
        if guard is not None:
            guard.time()
        h.update(np.ascontiguousarray(np.asarray(obj[idx] if idx else obj[()])).tobytes())
    return h.hexdigest()


# -- fields ---------------------------------------------------------------------------------
def fields(h5py, grids, schema, ev, limits, guard=None):
    """({geometry: {dataset: (dtype, shape, sha256)}}, problems). A sealed schema's extras are
    required in every grid, with the grid's shape, and compared like fields."""
    guard = guard or Guard(limits)
    contract = {n for n, _, _ in particle_contract(schema, ev)}
    sealed = getattr(schema, "extras_required", False)
    out, problems, files = {}, [], _Files(h5py)
    try:
        for g in sorted(grids, key=lambda g: (g["baryon_file"], g["id"])):
            guard.time()
            grp = f"Grid{g['id']:08d}"
            f = files.get(g["baryon_file"])
            keys = _keys(f, grp)
            if keys is None:
                problems.append(f"grid {g['id']}: no group {grp}")
                continue
            d = {}
            required_extra = schema.extras_for(g["n_particles"]) if sealed else ()
            for k in keys:
                if sealed and k in schema.extra and k not in required_extra:
                    problems.append(f"grid {g['id']}: extra {k} where the sealed schema has none")
            for k in tuple(schema.fields) + required_extra:
                if k not in keys:
                    problems.append(f"grid {g['id']}: {'field' if k in schema.fields else 'extra'} {k} missing")
            for k in keys:
                obj = f[f"{grp}/{k}"]
                if k in contract:
                    continue                    # the particle pass checks and compares these
                if k not in schema.fields and k not in schema.extra:
                    problems.append(f"grid {g['id']}: {k} is not in the schema")
                    continue
                if k in schema.fields or k in required_extra:
                    kind, size = schema.kind_and_size(k)
                    bad = _check(obj, f"grid {g['id']}: {k}", g["shape"], kind, size,
                                 _frozen_dtype(schema, k))
                    if bad:
                        problems += bad
                        continue
                d[k] = (np.dtype(obj.dtype).str, tuple(obj.shape),
                        _sliced_sha(obj, limits.read_bytes, guard))
            out[repr(_geometry(g))] = d
    finally:
        files.close()
    return out, problems


# -- particles ------------------------------------------------------------------------------
_M1, _M2, _G = np.uint64(0xBF58476D1CE4E5B9), np.uint64(0x94D049BB133111EB), np.uint64(0x9E3779B97F4A7C15)


def _mix(x):
    with np.errstate(over="ignore"):
        x = x + _G
        x = (x ^ (x >> np.uint64(30))) * _M1
        x = (x ^ (x >> np.uint64(27))) * _M2
        return x ^ (x >> np.uint64(31))


def bucket_of(t, i, seed, buckets):
    with np.errstate(over="ignore"):
        h = _mix(np.asarray(i).astype(np.uint64) ^ _mix(np.asarray(t).astype(np.uint64)
                                                         + np.uint64(seed * 0x10001 + 1)))
    return (h % np.uint64(buckets)).astype(np.int64)


def row_width(schema, ev):
    return 24 + sum(size for n, _, size in particle_contract(schema, ev)
                    if n not in ("particle_index", "particle_type"))


def scratch_needed(n_rows, schema, ev, limits):
    return int(n_rows * row_width(schema, ev) * limits.scratch_factor) + limits.reserve_bytes


def _validate_particles(files, grids, schema, ev):
    """(column dtypes {name: dtype str}, problems) before any value is read."""
    contract = particle_contract(schema, ev)
    names = {n for n, _, _ in contract}
    allowed = set(schema.fields) | set(schema.extra) | names
    dtypes, problems = {}, []
    for g in sorted(grids, key=lambda g: (g.get("particle_file") or g["baryon_file"], g["id"])):
        n = g["n_particles"]
        grp = f"Grid{g['id']:08d}"
        f = files.get(g["particle_file"] or g["baryon_file"])
        keys = _keys(f, grp)
        if keys is None:
            if n:
                problems.append(f"grid {g['id']}: no group {grp} for its {n} particles")
            continue
        for k in keys:
            if k not in allowed:
                problems.append(f"grid {g['id']}: {k} is not in the schema")
        if not n:
            for k in keys:
                if k in names:
                    problems.append(f"grid {g['id']} has no particles but holds {k}")
            continue
        for name, kind, size in contract:
            if name not in keys:
                problems.append(f"grid {g['id']}: particle dataset {name} missing")
                continue
            obj = f[f"{grp}/{name}"]
            bad = _check(obj, f"grid {g['id']}: {name}", (n,), kind, size, _frozen_dtype(schema, name))
            if bad:
                problems += bad
                continue
            s = np.dtype(obj.dtype).str
            if dtypes.setdefault(name, s) != s:
                problems.append(f"grid {g['id']}: {name} is {s}, other grids hold {dtypes[name]}")
    return dtypes, problems


class Guard:
    """The attempt's deadline and the scratch volume's reserve, checked before every slice read,
    every write and every split, with the scratch bytes alive at once (peak included)."""

    def __init__(self, limits, deadline=None, clock=None, free_bytes=None, scratch=None):
        import time as _t
        self.limits, self.deadline = limits, deadline
        self.clock = clock or _t.time
        self.free_bytes, self.scratch = free_bytes, scratch
        self.live = self.peak = 0

    def time(self):
        if self.deadline is not None and self.clock() > self.deadline:
            raise Refused("the attempt's deadline passed during the check")

    def room(self, nbytes):
        if self.free_bytes is not None and self.scratch is not None:
            if self.free_bytes(self.scratch) - nbytes < self.limits.reserve_bytes:
                raise Refused(f"writing {nbytes} more bytes of comparison scratch would leave less "
                              f"than the {self.limits.reserve_bytes}-byte reserve")

    def wrote(self, nbytes):
        self.live += nbytes
        self.peak = max(self.peak, self.live)

    def removed(self, nbytes):
        self.live -= nbytes


def particles(h5py, param_path, grids, schema, ev, scratch, limits, guard=None):
    """{n, by_type, flagged, dtypes, geometries, buckets, repeated, problems, peak}."""
    guard = guard or Guard(limits)
    contract = particle_contract(schema, ev)
    cols = [n for n, _, _ in contract if n not in ("particle_index", "particle_type")]
    n_total = sum(g["n_particles"] for g in grids)
    geos = sorted(repr(_geometry(g)) for g in grids)
    gidx = {k: j for j, k in enumerate(geos)}
    out = {"n": n_total, "by_type": {}, "flagged": 0, "dtypes": {}, "geometries": geos,
           "buckets": [], "repeated": 0, "problems": [], "peak": {}}
    files = _Files(h5py)
    tmp = None
    try:
        guard.time()
        dtypes, problems = _validate_particles(files, grids, schema, ev)
        out["dtypes"], out["problems"] = dtypes, problems
        guard.time()
        if problems or not n_total:
            return out
        row_dtype = np.dtype(KEY_DTYPE + [(c, dtypes[c]) for c in cols])
        os.makedirs(scratch, exist_ok=True)
        tmp = tempfile.mkdtemp(prefix="particles-", dir=scratch)
        B = limits.buckets
        paths = [os.path.join(tmp, f"b{k:03d}") for k in range(B)]
        handles = [open(p, "wb") for p in paths]
        sizes = [0] * B
        try:
            for g in sorted((g for g in grids if g["n_particles"]),
                            key=lambda g: (g["particle_file"], g["id"])):
                grp, m = f"Grid{g['id']:08d}", g["n_particles"]
                f = files.get(g["particle_file"])
                gi = gidx[repr(_geometry(g))]
                for s in range(0, m, limits.slice_rows):
                    guard.time()
                    e = min(m, s + limits.slice_rows)
                    guard.room((e - s) * row_dtype.itemsize)
                    rows = np.empty(e - s, row_dtype)
                    t = np.asarray(f[f"{grp}/particle_type"][s:e])
                    i = np.asarray(f[f"{grp}/particle_index"][s:e])
                    rows["t"], rows["i"], rows["g"] = t, i, gi
                    for c in cols:
                        rows[c] = np.asarray(f[f"{grp}/{c}"][s:e])
                    u, cnt = np.unique(rows["t"], return_counts=True)
                    for a, b in zip(u.tolist(), cnt.tolist()):
                        out["by_type"][a] = out["by_type"].get(a, 0) + b
                    if hdf5.ENZO_FLAG_DATASET in cols:
                        _, fl = hdf5.enzo_tracer_flags(rows["t"], rows["i"], rows[hdf5.ENZO_FLAG_DATASET])
                        out["flagged"] += int(fl.sum())
                    b = bucket_of(rows["t"], rows["i"], 0, B)
                    order = np.argsort(b, kind="stable")
                    b, rows = b[order], rows[order]
                    cuts = np.searchsorted(b, np.arange(B + 1))
                    for k in range(B):
                        if cuts[k + 1] > cuts[k]:
                            chunk = rows[cuts[k]:cuts[k + 1]].tobytes()
                            handles[k].write(chunk)
                            sizes[k] += len(chunk)
                            guard.wrote(len(chunk))
                    del rows, t, i, b, order
            files.close()
        finally:
            for h in handles:
                h.close()
        out["peak"]["largest_bucket_bytes"] = max(sizes)
        for k in range(B):
            guard.time()
            d, rep = _digest(paths[k], sizes[k], row_dtype, 1, limits, guard, out["peak"])
            out["buckets"].append(d)
            out["repeated"] += rep
        guard.time()
        if out["repeated"]:
            out["problems"].append(f"repeats particle identities (type, ID): {out['repeated']}")
        return out
    finally:
        files.close()
        if tmp is not None:
            shutil.rmtree(tmp, ignore_errors=True)
        out["peak"]["scratch_peak_bytes"] = guard.peak
        out["peak"]["rss_mb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024


def _digest(path, size, row_dtype, depth, limits, guard, peak):
    """(digest, repeats) for one bucket file, split again while it is over the cap. Each call
    removes its own input file, and only its own, once it has read it."""
    guard.time()                             # every bucket, at every depth
    if size <= limits.bucket_bytes:
        rows = np.fromfile(path, dtype=row_dtype)
        os.remove(path)
        guard.removed(size)
        rows = rows[np.lexsort((rows["i"], rows["t"]))]
        rep = 0
        if len(rows) > 1:
            rep = int(((rows["t"][1:] == rows["t"][:-1]) & (rows["i"][1:] == rows["i"][:-1])).sum())
        return hashlib.sha256(rows.tobytes()).hexdigest(), rep
    if depth > limits.split_depth:
        raise Refused(f"a particle bucket of {size} bytes is over the {limits.bucket_bytes}-byte cap "
                      f"after {limits.split_depth} splits")
    guard.room(size)                         # the split's files coexist with this one
    B = limits.buckets
    sub = [f"{path}.{k:03d}" for k in range(B)]
    subsizes = [0] * B
    handles = [open(p, "wb") for p in sub]
    try:
        with open(path, "rb") as src:
            while True:
                guard.time()
                rows = np.fromfile(src, dtype=row_dtype, count=limits.slice_rows)
                if not len(rows):
                    break
                guard.room(rows.nbytes)          # before each split slice is written
                b = bucket_of(rows["t"], rows["i"], depth, B)
                for k in np.unique(b).tolist():
                    chunk = rows[b == k].tobytes()
                    handles[k].write(chunk)
                    subsizes[k] += len(chunk)
                    guard.wrote(len(chunk))
    finally:
        for h in handles:
            h.close()
    os.remove(path)
    guard.removed(size)
    peak["splits"] = peak.get("splits", 0) + 1
    peak["deepest_split"] = max(peak.get("deepest_split", 0), depth)
    h, rep = hashlib.sha256(b"split"), 0
    for k in range(B):
        d, r = _digest(sub[k], subsizes[k], row_dtype, depth + 1, limits, guard, peak)
        h.update(d.encode())
        rep += r
    return h.hexdigest(), rep


# -- the comparison -------------------------------------------------------------------------
def compare(h5py, a, b, schemas, ev, scratch, limits=None, deadline=None, clock=None,
            free_bytes=None, record=None):
    """Differences between two dumps that must hold the same state; `schemas` is (schema of a,
    schema of b), both built from the same frozen schema. Raises nothing: a refusal is a
    difference. `record`, when given, receives the measured resources."""
    limits = limits or Limits()
    free_bytes = free_bytes or (lambda p: shutil.disk_usage(p).free)
    diffs = []
    sa, sb = schemas
    if particle_contract(sa, ev) != particle_contract(sb, ev) or sa.fields != sb.fields:
        return ["the two dumps' schemas differ (fields or particle attributes)"]
    prm = [ev.ec.read_params(p) for p in (a, b)]
    grids = [ev.parse_hierarchy(p) for p in (a, b)]
    for k, what, conv in (("InitialCycleNumber", "cycle", int), ("InitialTime", "time", float)):
        va, vb = (conv(q[k]) if k in q else None for q in prm)
        if va is None or va != vb:
            diffs.append(f"{what} {va!r} against {vb!r}")
    gs = [sorted(((repr(_geometry(g)), g["n_particles"]) for g in gg)) for gg in grids]
    if gs[0] != gs[1]:
        diffs.append("grids, their bounds or particle counts differ")
    trees = []
    for what, p, gg in (("first", a, grids[0]), ("second", b, grids[1])):
        t, probs = hierarchy(p, gg)
        diffs += [f"the {what} dump's hierarchy: {q}" for q in probs]
        trees.append(t)
    if None not in trees and trees[0] != trees[1]:
        diffs.append("the refinement tree differs")
    n = [sum(g["n_particles"] for g in gg) for gg in grids]
    need = scratch_needed(max(n), sa, ev, limits)
    if max(n) > limits.rows:
        return diffs + [f"refused: {max(n)} particles is over the {limits.rows}-row limit"]
    os.makedirs(scratch, exist_ok=True)
    if free_bytes(scratch) < need:
        return diffs + [f"refused: the particle comparison needs {need} bytes free in scratch"]
    if record is not None:
        record["scratch_needed_bytes"] = need
    guard = Guard(limits, deadline, clock, free_bytes, scratch)
    try:
        guard.time()
        fa, pa_ = fields(h5py, grids[0], sa, ev, limits, guard)
        fb, pb_ = fields(h5py, grids[1], sb, ev, limits, guard)
        diffs += [f"the first dump: {q}" for q in pa_] + [f"the second dump: {q}" for q in pb_]
        if not pa_ and not pb_ and fa != fb:
            bad = sum(1 for k in set(fa) | set(fb) if fa.get(k) != fb.get(k))
            diffs.append(f"field values differ on {bad} grids")
        res = []
        for p, gg, sc in ((a, grids[0], sa), (b, grids[1], sb)):
            res.append(particles(h5py, p, gg, sc, ev, scratch, limits, guard))
            guard.room(0)
        guard.room(0)                             # and the reserve, after the scratch is gone
        guard.time()                              # the verdict itself is inside the deadline
    except Refused as e:
        return diffs + [f"refused: {e}"]
    ra, rb = res
    if record is not None:
        record["particles"] = [r["peak"] for r in res]
    diffs += [f"the first dump {q}" if q.startswith("repeats") else f"the first dump: {q}"
              for q in ra["problems"]]
    diffs += [f"the second dump {q}" if q.startswith("repeats") else f"the second dump: {q}"
              for q in rb["problems"]]
    if ra["problems"] or rb["problems"]:
        return diffs
    if ra["n"] != rb["n"]:
        diffs.append("particle count differ")
    if ra["by_type"] != rb["by_type"]:
        diffs.append("particle IDs by type differ")
    if ra["flagged"] != rb["flagged"]:
        diffs.append("flagged tracer counts differ")
    if ra["dtypes"] != rb["dtypes"]:
        diffs.append("particle dataset dtypes differ")
    if ra["buckets"] != rb["buckets"]:
        k = sum(1 for x, y in zip(ra["buckets"], rb["buckets"]) if x != y)
        diffs.append(f"particle values differ by ID (type, ID) in {k} of {len(ra['buckets'])} buckets")
    return diffs
