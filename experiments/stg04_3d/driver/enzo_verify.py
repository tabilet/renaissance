"""Verification of a real Enzo dump (plan section 2, "Verification of a dump"), for the
segment-1 runner and the driver on yixin (Dots' T1 prerequisites review 739e160, item 1).

A dump passes when all of these hold, and `verify` returns a Verdict that is true only then,
with every problem found and the SHA-256 of every file of the dump:

1. Enzo recorded it as written: the run's OutputLog names this exact dump path (its
   "DATASET WRITTEN <path>" line, resolved from the run directory), which Enzo appends after the
   whole dump is on disk (Group_WriteAllData.C). A file of the same name elsewhere does not count.
2. Its schema is complete and nothing else is there: for every grid of the hierarchy, its group
   Grid%08d holds every field of the parameter file's DataLabel list with the grid's active
   shape (GridEndIndex - GridStartIndex + 1, stored z, y, x) and the schema's item size; a grid
   with particles holds the particle datasets (positions, velocities, mass, index, type, and the
   first NumberOfParticleAttributes attributes), each of the grid's NumberOfParticles. A dataset
   that is neither expected nor named in the schema's frozen extras, a missing dataset, a wrong
   shape or item size, or a missing file is a failure.
3. Every dataset reads in full, and the write check the run was configured with holds for each:
   - "fletcher32": every dataset carries the Fletcher32 filter (h5py raises on a mismatch when
     reading); a dataset without the filter fails;
   - "digest": the dump's .digests sidecars list exactly the datasets present, each once, with
     the dataset's item size and element count, and the FNV-1a digest of its bytes matches;
   - "readback": no write-time check, only the full read. Allowed only with a recorded approval
     (a separate approval by Peter, Dots 739e160 item 1), for the unpatched fallback.
   The mode is always passed explicitly; there is no default.
4. Enzo itself loads it and takes no step (`restart_check`): the build runs with -r on a copy
   of the dump's parameter file with StopCycle at the dump's own cycle and CycleSkipDataDump = 1,
   so EvolveHierarchy stops before its first step and writes its final dump
   (EvolveHierarchy.C:176-177, 760-773) into a scratch directory under the name rcheck. That
   dump must show zero steps (same cycle and time), the same grids and particle counts, the same
   particle IDs by type, and the same flagged tracer IDs (the sticky flags) as the original. The
   original's files are hashed before and after and must not change (they are hard-linked in).
   The check needs room for one more dump of the same size: it refuses to start with less than
   1.05 times the dump's size free, and the run's reservations count it (gates.py). On success
   the scratch directory is removed; on failure its text files (the edited parameter file, the
   OutputLog, the log, the reloaded dump's parameter and hierarchy files) and a report are kept
   as evidence, and only the reloaded dump's bulky data files are removed.

h5py and the process runner are passed in, so the tests here use stand-ins; the h5py path is
exercised on real dumps in T1 (the write check test)."""
import hashlib
import json
import os
import re
import shutil
from dataclasses import dataclass, field

import numpy as np

from experiments.stg04_3d.driver import enzo_chunk as ec
from experiments.stg04_3d.driver import enzo_output as eo
from experiments.stg04_3d.readers import hdf5

FNV_OFFSET, FNV_PRIME = 0xcbf29ce484222325, 0x100000001b3
MODES = ("fletcher32", "digest", "readback")
POSITION = tuple(f"particle_position_{a}" for a in "xyz")
VELOCITY = tuple(f"particle_velocity_{a}" for a in "xyz")
# Enzo's attribute labels in write order (New_Grid_WriteGrid.C:101-103)
ATTRIBUTES = ("creation_time", "dynamical_time", "metallicity_fraction", "particle_jet_x",
              "particle_jet_y", "particle_jet_z", "typeia_fraction")
SPACE_FACTOR = 1.05


def fnv1a64(data):
    h = FNV_OFFSET
    for b in data:
        h ^= b
        h = (h * FNV_PRIME) & 0xFFFFFFFFFFFFFFFF
    return h


sha256, hashes = ec.sha256, ec.hashes


@dataclass
class Verdict:
    ok: bool
    problems: list = field(default_factory=list)
    hashes: dict = field(default_factory=dict)
    restart: dict = field(default_factory=dict)

    def __bool__(self):
        return self.ok


@dataclass(frozen=True)
class Schema:
    """What every grid must hold. Item sizes, kinds, required fields and extras are frozen per
    build and role from T1's write check test on the real build (`freeze_schema`), and loaded
    for each run (`load_schema`); `fields` and the attribute count come from the dump's
    parameter file, with the required fields and attributes added even where the file omits
    them. The pinned build has 64-bit integers (ENZO_INTEGERS=64, LARGE_INTS), so particle_type
    is an eight-byte integer, stored big-endian (New_Grid_WriteGrid.C:795-811; Dots 739e160
    second review, item 1)."""
    fields: tuple
    n_attributes: int = 0
    field_itemsize: int = 8
    particle_float_itemsize: int = 8
    index_itemsize: int = 8
    type_itemsize: int = 8
    extra: tuple = ()             # dataset names allowed beyond these, e.g. ("Temperature",)
    required_fields: tuple = ()   # e.g. ("Floor_Colour",) on the patched build
    min_attributes: int = 0       # e.g. 1: attribute 0 carries the floor flag
    memory_dtypes: tuple = ()     # ((dataset name, numpy dtype), ...): the writer's memory types

    def kind_and_size(self, name):
        if name in POSITION + VELOCITY + ("particle_mass",) + ATTRIBUTES:
            return "f", self.particle_float_itemsize
        if name == "particle_index":
            return "i", self.index_itemsize
        if name == "particle_type":
            return "i", self.type_itemsize
        return "f", self.field_itemsize

    def memory_dtype(self, name, file_dtype):
        """What the writer hashed (the digest patch hashes the buffer in memory, native byte
        order): the frozen memory type if one is given, else the file type in native order."""
        own = dict(self.memory_dtypes).get(name)
        return np.dtype(own) if own else np.dtype(file_dtype).newbyteorder("=")


def schema_from_params(param_path, **kw):
    prm = ec.read_params(param_path)
    labels = sorted(((int(m.group(1)), v) for k, v in prm.items()
                     if (m := re.fullmatch(r"DataLabel\[(\d+)\]", k))))
    if not labels:
        raise ValueError(f"{os.path.basename(param_path)} lists no DataLabel")
    fields = tuple(v for _, v in labels)
    required = tuple(kw.get("required_fields", ()))
    fields += tuple(f for f in required if f not in fields)       # a missing flag field fails
    n_attr = max(int(prm.get("NumberOfParticleAttributes", "0")), int(kw.get("min_attributes", 0)))
    return Schema(fields=fields, n_attributes=n_attr, **kw)


SCHEMA_KEYS = ("field_itemsize", "particle_float_itemsize", "index_itemsize", "type_itemsize",
               "extra", "required_fields", "min_attributes", "memory_dtypes")


# What the pinned build's configuration implies (ENZO_INTEGERS=64, ENZO_PRECISION=64,
# ENZO_PARTICLES=64; Dots 739e160 second review, item 1): every item size is eight bytes.
BUILD_SIZES = {"field_itemsize": 8, "particle_float_itemsize": 8, "index_itemsize": 8,
               "type_itemsize": 8}


def freeze_schema(h5py, param_path, build, role, declared=None, required_fields=(),
                  min_attributes=0, memory_dtypes=()):
    """The frozen schema for one build and role, written to JSON by T1 and loaded by the run.
    Each item size starts from what the build's configuration declares and must agree with
    every dataset of that category in a clean real dump from that build; a category the dump
    does not hold (a hydro test has no particles) keeps the declared size and is marked so.
    Extras are what the dump holds beyond the expected datasets."""
    declared = dict(BUILD_SIZES if declared is None else declared)
    o = observed_schema(h5py, param_path)
    fields = schema_from_params(param_path).fields
    groups = {"field_itemsize": fields,
              "particle_float_itemsize": POSITION + VELOCITY + ("particle_mass",) + ATTRIBUTES,
              "index_itemsize": ("particle_index",), "type_itemsize": ("particle_type",)}
    out = {"build": build, "role": role, "observed_in": os.path.basename(param_path),
           "source": {}}
    for key, names in groups.items():
        seen = {s for n in names if n in o["itemsizes"] for s in o["itemsizes"][n]}
        if seen and seen != {declared[key]}:
            raise ValueError(f"{key}: the build declares {declared[key]}, the dump holds {sorted(seen)}")
        out[key] = declared[key]
        out["source"][key] = "observed and declared" if seen else "declared only (not in this dump)"
    out.update(extra=list(o["extra"]), required_fields=list(required_fields),
               min_attributes=int(min_attributes), memory_dtypes=[list(x) for x in memory_dtypes],
               kinds=o["kinds"])
    return out


def load_schema(frozen, build, role):
    """Schema keywords from a frozen schema, refused for another build or role."""
    if (frozen.get("build"), frozen.get("role")) != (build, role):
        raise ValueError(f"the frozen schema is for {frozen.get('build')}/{frozen.get('role')}, "
                         f"not {build}/{role}")
    kw = {k: frozen[k] for k in SCHEMA_KEYS}
    kw["extra"] = tuple(kw["extra"])
    kw["required_fields"] = tuple(kw["required_fields"])
    kw["memory_dtypes"] = tuple(tuple(x) for x in kw["memory_dtypes"])
    return kw


def parse_hierarchy(param_path):
    """[{id, shape (z, y, x), baryon_file, n_particles, particle_file}] for every grid."""
    d = os.path.dirname(param_path)
    grids, g = [], None
    with open(param_path + ".hierarchy") as f:
        for line in f:
            m = re.match(r"\s*(\w+)\s*=\s*(.*?)\s*$", line)
            if not m:
                continue
            k, v = m.groups()
            if k == "Grid":
                g = {"id": int(v), "n_particles": 0, "baryon_file": None, "particle_file": None}
                grids.append(g)
            elif g is None:
                continue
            elif k in ("GridStartIndex", "GridEndIndex"):
                g[k] = [int(x) for x in v.split()]
            elif k == "BaryonFileName":
                g["baryon_file"] = os.path.join(d, os.path.basename(v))
            elif k == "ParticleFileName":
                g["particle_file"] = os.path.join(d, os.path.basename(v))
            elif k == "NumberOfParticles":
                g["n_particles"] = int(v)
            elif k in ("GridLeftEdge", "GridRightEdge"):
                g[k] = tuple(float(x) for x in v.split())
    ids = [g["id"] for g in grids]
    for i in sorted({i for i in ids if ids.count(i) > 1}):
        raise ValueError(f"grid {i} is listed twice in the hierarchy")
    for g in grids:
        if "GridStartIndex" not in g or "GridEndIndex" not in g or g["baryon_file"] is None:
            raise ValueError(f"grid {g['id']} lacks its indices or file in the hierarchy")
        act = [e - s + 1 for s, e in zip(g["GridStartIndex"], g["GridEndIndex"])]
        g["shape"] = tuple(reversed(act))
        if g["n_particles"] and g["particle_file"] is None:
            raise ValueError(f"grid {g['id']} has particles and no ParticleFileName")
    if not grids:
        raise ValueError("the hierarchy lists no grid")
    return grids


def expected(grids, schema):
    """{file: {dataset path: (shape, kind, item size)}} the hierarchy and schema require."""
    out = {}
    for g in grids:
        grp = f"Grid{g['id']:08d}"
        files = out.setdefault(g["baryon_file"], {})
        for name in schema.fields:
            files[f"{grp}/{name}"] = (g["shape"],) + schema.kind_and_size(name)
        n = g["n_particles"]
        if n:
            pf = out.setdefault(g["particle_file"], {})
            for name in (POSITION + VELOCITY + ("particle_mass",) + ATTRIBUTES[:schema.n_attributes]
                         + ("particle_index", "particle_type")):
                pf[f"{grp}/{name}"] = ((n,),) + schema.kind_and_size(name)
    return out


def observed_schema(h5py, param_path):
    """What a real dump holds, for freezing the schema in T1: the dataset names beyond the
    parameter file's fields and the particle datasets, and every dataset name's item sizes."""
    schema = schema_from_params(param_path)
    want = expected(parse_hierarchy(param_path), schema)
    extra, sizes, kinds = set(), {}, {}
    for path in grid_files(param_path):
        with h5py.File(path, "r") as f:
            def visit(name, obj):
                if hasattr(obj, "shape") and hasattr(obj, "dtype"):
                    name = name.lstrip("/")
                    base = name.rsplit("/", 1)[-1]
                    sizes.setdefault(base, set()).add(_itemsize(obj))
                    kinds.setdefault(base, set()).add(np.dtype(obj.dtype).str)
                    if name not in want.get(path, {}):
                        extra.add(base)
            f.visititems(visit)
    return {"extra": sorted(extra), "itemsizes": {k: sorted(v) for k, v in sorted(sizes.items())},
            "kinds": {k: sorted(v) for k, v in sorted(kinds.items())}}


def in_output_log(run_dir, param_path):
    """Whether the run's OutputLog has a DATASET WRITTEN line for this exact dump path."""
    log = os.path.join(run_dir, "OutputLog")
    if not os.path.exists(log):
        return False
    want = os.path.realpath(param_path)
    with open(log) as f:
        for line in f:
            parts = line.split()
            if len(parts) >= 3 and parts[0] == "DATASET" and parts[1] == "WRITTEN":
                if os.path.realpath(os.path.join(run_dir, parts[2])) == want:
                    return True
    return False


def grid_files(param_path):
    return sorted({p for g in parse_hierarchy(param_path)
                   for p in (g["baryon_file"], g["particle_file"]) if p})


def read_digests(param_path):
    """The dump's digest sidecars, as patch part (c) writes them (New_Grid_WriteGrid.C):
    "<file> <dataset> <type size> <count> <64-bit hex digest>" per write. {file name:dataset:
    (type size, count, digest)}; a dataset digested twice is refused."""
    out = {}
    d = os.path.dirname(param_path)
    for p in sorted(os.listdir(d)):
        if p.endswith(".digests") and p.startswith(os.path.basename(param_path) + "."):
            with open(os.path.join(d, p)) as f:
                for line in f:
                    parts = line.split()
                    if len(parts) != 5:
                        raise ValueError(f"{p}: malformed digest line")
                    key = f"{os.path.basename(parts[0])}:{parts[1].lstrip('/')}"
                    if key in out:
                        raise ValueError(f"dataset {key} digested twice")
                    out[key] = (int(parts[2]), int(parts[3]), int(parts[4], 16))
    return out


def _itemsize(obj):
    return int(np.dtype(obj.dtype).itemsize)


def check_file(h5py, path, want, schema, mode, digests=None, seen=None):
    """Problems with one file against its expected datasets; every dataset read in full."""
    problems, found = [], set()
    base = os.path.basename(path)
    try:
        with h5py.File(path, "r") as f:
            def visit(name, obj):
                if not (hasattr(obj, "shape") and hasattr(obj, "dtype")):
                    return
                name = name.lstrip("/")
                found.add(name)
                if seen is not None:
                    seen.add(f"{base}:{name}")
                spec = want.get(name)
                if spec is None and name.rsplit("/", 1)[-1] not in schema.extra:
                    problems.append(f"{base}:{name}: not in the schema")
                    return
                if spec is not None:
                    shape, kind, size = spec
                    if tuple(obj.shape) != tuple(shape):
                        problems.append(f"{base}:{name}: shape {tuple(obj.shape)}, expected {shape}")
                    if np.dtype(obj.dtype).kind != kind:
                        problems.append(f"{base}:{name}: kind {np.dtype(obj.dtype).kind}, expected {kind}")
                    if _itemsize(obj) != size:
                        problems.append(f"{base}:{name}: item size {_itemsize(obj)}, expected {size}")
                if mode == "fletcher32" and not getattr(obj, "fletcher32", False):
                    problems.append(f"{base}:{name}: written without Fletcher32")
                try:
                    data = obj[()]
                except Exception as e:                  # a Fletcher32 mismatch raises here
                    problems.append(f"{base}:{name}: {e}")
                    return
                if mode == "digest":
                    key = f"{base}:{name}"
                    rec = (digests or {}).get(key)
                    mem = np.ascontiguousarray(data, dtype=schema.memory_dtype(name.rsplit("/", 1)[-1],
                                                                               obj.dtype))
                    got = (mem.dtype.itemsize, int(data.size), fnv1a64(memoryview(mem).cast("B")))
                    if rec is None:
                        problems.append(f"{key}: no digest line")
                    elif rec != got:
                        problems.append(f"{key}: digest line {rec} against {got}")
            f.visititems(visit)
    except Exception as e:
        problems.append(f"{base}: {e}")
        return problems
    for name in sorted(set(want) - found):
        problems.append(f"{base}:{name}: missing")
    return problems


def particle_inventory(h5py, param_path):
    """{"n": count, "ids": {type: sorted IDs}, "flagged": sorted flagged tracer IDs}, the flag read
    as readers/hdf5.enzo_tracer_flags reads it (attribute 0, creation_time, at least 0.5)."""
    ids, flagged, n = {}, [], 0
    for g in parse_hierarchy(param_path):
        if not g["n_particles"]:
            continue
        grp = f"Grid{g['id']:08d}"
        with h5py.File(g["particle_file"], "r") as f:
            idx = np.asarray(f[f"{grp}/particle_index"][()], np.int64)
            typ = np.asarray(f[f"{grp}/particle_type"][()], int)
            key = f"{grp}/{hdf5.ENZO_FLAG_DATASET}"
            ct = np.asarray(f[key][()], float) if key in f else np.full(len(idx), -99999.0)
        n += len(idx)
        for t in sorted(set(typ.tolist())):
            ids.setdefault(t, []).extend(idx[typ == t].tolist())
        tid, tflag = hdf5.enzo_tracer_flags(typ, idx, ct)
        flagged.extend(tid[tflag].tolist())
    return {"n": n, "ids": {t: sorted(v) for t, v in sorted(ids.items())},
            "flagged": sorted(flagged)}


def _pointers(param_path):
    """The hierarchy's tree (its Pointer lines), which fixes each grid's level and parent."""
    with open(param_path + ".hierarchy") as f:
        return tuple(line.strip() for line in f if line.startswith("Pointer:"))


def _geometry(g):
    return (g.get("GridLeftEdge"), g.get("GridRightEdge"), g["shape"])


def _tree(param_path, grids):
    """The refinement tree as a set of (child geometry, parent geometry or None), read from
    the Pointer lines, so it does not depend on the order or numbers Enzo gives grids when it
    writes (a reload that has not rebuilt writes the same grids in another order)."""
    geo = {g["id"]: _geometry(g) for g in grids}
    this, nxt = {}, {}
    for line in _pointers(param_path):
        m = re.match(r"Pointer: Grid\[(\d+)\]->(NextGridThisLevel|NextGridNextLevel) = (\d+)", line)
        if m:
            i, kind, j = int(m.group(1)), m.group(2), int(m.group(3))
            (this if kind == "NextGridThisLevel" else nxt)[i] = j
    parent = {}
    for p, k in nxt.items():
        seen = set()
        while k and k not in seen:
            seen.add(k)
            parent[k] = p
            k = this.get(k, 0)
    out, k, seen = [], min(geo) if geo else 0, set()
    while k and k not in seen:                      # the top-level chain from the first grid
        seen.add(k)
        out.append((geo.get(k), "top"))
        k = this.get(k, 0)
    for i in sorted(parent):
        out.append((geo.get(i), geo.get(parent[i])))
    for i in geo:
        if i not in seen and i not in parent:
            out.append((geo[i], "unattached"))
    return sorted(out, key=repr)


def _state(param_path):
    prm = ec.read_params(param_path)
    grids = parse_hierarchy(param_path)
    return {"cycle": int(prm["InitialCycleNumber"]), "time": float(prm["InitialTime"]),
            "grids": sorted(((_geometry(g), g["n_particles"]) for g in grids), key=repr),
            "tree": _tree(param_path, grids)}


def field_digests(h5py, param_path):
    """{grid geometry: {dataset: SHA-256 of its bytes}} for every grid's non-particle datasets,
    so a reload is compared field by field, matched by position, not by grid number."""
    out = {}
    for g in parse_hierarchy(param_path):
        grp = f"Grid{g['id']:08d}"
        d = {}
        with h5py.File(g["baryon_file"], "r") as f:
            if grp in f:
                for k in sorted(f[grp].keys()):
                    if k.startswith("particle_") or k == hdf5.ENZO_FLAG_DATASET:
                        continue
                    a = np.ascontiguousarray(np.asarray(f[f"{grp}/{k}"][()]))
                    d[k] = (a.dtype.str, a.shape, hashlib.sha256(a.tobytes()).hexdigest())
        out[_geometry(g)] = d
    return out


PARTICLE_ROWS_MAX = 1_000_000      # above this, particles are compared in bounded memory


def compare_states(h5py, a, b, scratch=None):
    """What differs between two dumps that must hold the same state: cycle, time, grids,
    particle count, particle IDs by type and flagged tracer IDs."""
    diffs = []
    sa, sb = _state(a), _state(b)
    if sa["cycle"] != sb["cycle"]:
        diffs.append(f"cycle {sa['cycle']} against {sb['cycle']}")
    if sa["time"] != sb["time"]:
        diffs.append(f"time {sa['time']!r} against {sb['time']!r}")
    if sa["grids"] != sb["grids"]:
        diffs.append("grids, their bounds or particle counts differ")
    if sa["tree"] != sb["tree"]:
        diffs.append("the refinement tree differs")
    for what, st in (("first", sa), ("second", sb)):
        placed = [g for g, _ in st["tree"]]
        if any(p == "unattached" for _, p in st["tree"]):
            diffs.append(f"the {what} dump has a grid outside the refinement tree")
        if len(placed) != len(set(placed)):
            diffs.append(f"the {what} dump places a grid twice in the refinement tree")
    fa, fb = field_digests(h5py, a), field_digests(h5py, b)
    if fa != fb:
        bad = sorted((repr(k) for k in set(fa) | set(fb) if fa.get(k) != fb.get(k)))
        diffs.append(f"field values differ on {len(bad)} grids")
    pa, pb = particle_inventory(h5py, a), particle_inventory(h5py, b)
    for k, what in (("n", "particle count"), ("ids", "particle IDs by type"),
                    ("flagged", "flagged tracer IDs")):
        if pa[k] != pb[k]:
            diffs.append(f"{what} differ")
    # every particle's own values, matched by ID, not by count or order (Dots' review of
    # cf9a3a0, item 2)
    total = sum(g["n_particles"] for g in parse_hierarchy(a))
    if total > PARTICLE_ROWS_MAX:
        # bounded memory for production-sized dumps (Dots' 22:36 UTC review)
        import tempfile
        diffs += compare_particles_bounded(h5py, a, b, scratch or tempfile.gettempdir())
        return diffs
    ra, rb = particle_rows(h5py, a), particle_rows(h5py, b)
    for what, r in (("first", ra), ("second", rb)):
        if r["repeated"]:
            diffs.append(f"the {what} dump repeats particle identities (type, ID) {r['repeated'][:5]}")
        for q in r["problems"]:
            diffs.append(f"the {what} dump: {q}")
    if ra["rows"] != rb["rows"]:
        bad = sorted(i for i in set(ra["rows"]) | set(rb["rows"]) if ra["rows"].get(i) != rb["rows"].get(i))
        diffs.append(f"particle values differ by ID: {bad[:5]}")
    return diffs


PARTICLE_REQUIRED = ("particle_index", "particle_type", "particle_position_x",
                     "particle_position_y", "particle_position_z")


def particle_rows(h5py, param_path):
    """{"rows": {(type, ID): (owning grid geometry, ((dataset, dtype, bytes), ...))},
    "repeated": identities seen twice, "problems": [...]}: every particle dataset's exact value
    for each particle, keyed by (type, ID) because dark matter and tracer IDs overlap, with the
    geometry of the grid that holds it. A grid geometry listed twice, a missing required
    dataset, or a dataset whose length is not the grid's particle count is a problem, not a
    dataset to skip (Dots' 22:18 UTC review)."""
    rows, repeated, problems, geos = {}, [], [], {}
    grids = parse_hierarchy(param_path)
    for g in grids:
        geo = _geometry(g)
        if geo in geos:
            problems.append(f"grids {geos[geo]} and {g['id']} have the same bounds and shape")
        geos[geo] = g["id"]
    for g in grids:
        if not g["n_particles"]:
            continue
        grp = f"Grid{g['id']:08d}"
        with h5py.File(g["particle_file"], "r") as f:
            keys = sorted(f[grp].keys()) if grp in f else []
            cols = {k: np.asarray(f[f"{grp}/{k}"][()]) for k in keys
                    if k.startswith("particle_") or k == hdf5.ENZO_FLAG_DATASET}
        missing = [k for k in PARTICLE_REQUIRED if k not in cols]
        if missing:
            problems.append(f"grid {g['id']} lacks {missing}")
            continue
        n = g["n_particles"]
        short = sorted(k for k, v in cols.items() if v.reshape(-1).shape[0] != n)
        if short:
            problems.append(f"grid {g['id']}: datasets {short} do not hold {n} values")
            continue
        idx = cols["particle_index"].reshape(-1).astype(np.int64).tolist()
        typ = cols["particle_type"].reshape(-1).astype(np.int64).tolist()
        flat = {k: v.reshape(-1) for k, v in cols.items()}
        for k, (t, i) in enumerate(zip(typ, idx)):
            key = (t, i)
            if key in rows:
                repeated.append(key)
            rows[key] = (_geometry(g), tuple((name, col.dtype.str, col[k].tobytes())
                                             for name, col in sorted(flat.items())))
    return {"rows": rows, "repeated": sorted(set(repeated)), "problems": problems}


PARTICLE_BUCKETS = 64


def particle_digest(h5py, param_path, scratch, buckets=PARTICLE_BUCKETS):
    """Every particle's exact values in bounded memory, for dumps too large for particle_rows:
    one grid at a time, each particle's row (type, ID, owning-grid position index, then every
    particle dataset's value in a frozen schema, little-endian) is appended to one of `buckets`
    files in `scratch` chosen by (type, ID); each bucket is then sorted by (type, ID), checked
    for a repeated identity, and hashed. Returns {"n", "schema", "geometries", "buckets"
    (SHA-256 per bucket), "repeated" (count), "problems"}. The schema is the set of the
    grid group's one-dimensional datasets of the grid's particle length, with dtype; every grid
    with particles must have the same schema and the required datasets."""
    import tempfile
    problems, n, schema = [], 0, None
    grids = parse_hierarchy(param_path)
    geos = sorted({repr(_geometry(g)) for g in grids})
    if len(geos) != len(grids):
        problems.append("two grids have the same bounds and shape")
    gidx = {repr(_geometry(g)): k for k, g in enumerate(sorted(grids, key=lambda g: repr(_geometry(g))))}
    os.makedirs(scratch, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="pdigest-", dir=scratch)
    files = [open(os.path.join(tmp, f"b{k:03d}"), "wb") for k in range(buckets)]
    row_dtype, handles = None, {}
    try:
        for g in grids:
            if not g["n_particles"]:
                continue
            grp, m = f"Grid{g['id']:08d}", g["n_particles"]
            f = handles.get(g["particle_file"])
            if f is None:
                f = handles.setdefault(g["particle_file"], h5py.File(g["particle_file"], "r"))
            cols = {}
            if grp in f:
                for k in sorted(f[grp].keys()):
                    obj = f[f"{grp}/{k}"]
                    if not hasattr(obj, "shape") or len(obj.shape) != 1 or obj.shape[0] != m:
                        continue
                    a = np.asarray(obj[()])
                    cols[k] = a.astype(a.dtype.newbyteorder("<"))
            here = tuple((k, v.dtype.str) for k, v in sorted(cols.items()))
            if schema is None:
                schema = here
                missing = [k for k in PARTICLE_REQUIRED if k not in cols]
                if missing:
                    problems.append(f"grid {g['id']} lacks {missing}")
                    break
                row_dtype = np.dtype([("t", "<i8"), ("i", "<i8"), ("g", "<i8")] +
                                     [(f"c{j}", dt) for j, (_, dt) in enumerate(schema)])
            elif here != schema:
                problems.append(f"grid {g['id']}'s particle datasets differ from the first grid's")
                break
            rows = np.empty(m, row_dtype)
            rows["t"] = cols["particle_type"].astype(np.int64)
            rows["i"] = cols["particle_index"].astype(np.int64)
            rows["g"] = gidx[repr(_geometry(g))]
            for j, (k, _) in enumerate(schema):
                rows[f"c{j}"] = cols[k]
            b = ((rows["i"].astype(np.uint64) * np.uint64(1000003) + rows["t"].astype(np.uint64))
                 % np.uint64(buckets)).astype(np.int64)
            for k in np.unique(b):
                files[k].write(rows[b == k].tobytes())
            n += m
        for fh in files:
            fh.close()
        digests, repeated = [], 0
        if row_dtype is not None and not problems:
            for k in range(buckets):
                rows = np.fromfile(os.path.join(tmp, f"b{k:03d}"), dtype=row_dtype)
                rows = rows[np.lexsort((rows["i"], rows["t"]))]
                if len(rows) > 1:
                    same = (rows["t"][1:] == rows["t"][:-1]) & (rows["i"][1:] == rows["i"][:-1])
                    repeated += int(same.sum())
                digests.append(hashlib.sha256(rows.tobytes()).hexdigest())
        if repeated:
            problems.append(f"{repeated} repeated particle identities (type, ID)")
        return {"n": n, "schema": schema, "geometries": geos, "buckets": digests,
                "repeated": repeated, "problems": problems}
    finally:
        for fh in files:
            if not fh.closed:
                fh.close()
        for fh in handles.values():
            try:
                fh.close()
            except Exception:
                pass
        shutil.rmtree(tmp, ignore_errors=True)


def compare_particles_bounded(h5py, a, b, scratch, schema=None):
    """What differs between two dumps' particles, compared in bounded memory; `schema`, when
    given, is the frozen ((dataset, dtype), ...) both dumps must have exactly."""
    da, db = particle_digest(h5py, a, scratch), particle_digest(h5py, b, scratch)
    diffs = [f"the first dump: {q}" for q in da["problems"]] + [f"the second dump: {q}" for q in db["problems"]]
    if schema is not None:
        for what, dd in (("first", da), ("second", db)):
            if dd["schema"] != tuple(schema):
                diffs.append(f"the {what} dump's particle datasets are not the frozen schema")
    for k, what in (("n", "particle count"), ("schema", "particle datasets"),
                    ("geometries", "grid positions"), ("buckets", "particle values by (type, ID)")):
        if da[k] != db[k]:
            diffs.append(f"{what} differ")
    return diffs


def content_digests(h5py, param_path):
    """{group/dataset: SHA-256 of its bytes} over every file of the dump's hierarchy."""
    out = {}
    for path in grid_files(param_path):
        with h5py.File(path, "r") as f:
            def visit(name, obj):
                if hasattr(obj, "shape") and hasattr(obj, "dtype"):
                    data = obj[()]
                    out[name.lstrip("/")] = hashlib.sha256(memoryview(np.ascontiguousarray(data)).cast("B")).hexdigest()
            f.visititems(visit)
    return out


def compare_dumps(h5py, a, b):
    """Two dumps written from one state (a CPU-time dump and a redshift dump on the same cycle,
    Dots 739e160 item 2): their states and every dataset's bytes must agree."""
    diffs = compare_states(h5py, a, b)
    ca, cb = content_digests(h5py, a), content_digests(h5py, b)
    differ = sorted(k for k in set(ca) | set(cb) if ca.get(k) != cb.get(k))
    if differ:
        diffs.append(f"dataset contents differ: {differ[:5]}")
    return diffs


def restart_check(binary, ranks, param_path, scratch_root, execute, h5py, free_bytes=None,
                  timeout_s=3600.0, deadline=None, clock=None, sample=None):
    """Enzo loads the dump and takes no step, within `timeout_s` and the attempt's deadline;
    what is left of the deadline is taken again just before Enzo starts, after the hashing and
    linking (Dots ebd2125 third review, item 4). Returns (ok, record)."""
    import time as _time
    clock = clock or _time.time

    def left():
        d = deadline() if deadline is not None else None
        return timeout_s if d is None else min(timeout_s, d - clock())
    if left() <= 0:
        return False, {"problems": ["no time left before the attempt's deadline for the reload"]}
    free_bytes = free_bytes or (lambda p: shutil.disk_usage(p).free)
    prm = ec.read_params(param_path)
    cycle = int(prm["InitialCycleNumber"])
    size = sum(os.path.getsize(p) for p in ec.dump_files(param_path))
    os.makedirs(scratch_root, exist_ok=True)
    rec = {"dump_bytes": size, "needed_bytes": int(size * SPACE_FACTOR)}
    if free_bytes(scratch_root) < rec["needed_bytes"]:
        rec["problems"] = [f"restart check needs {rec['needed_bytes']} bytes free in scratch"]
        return False, rec
    n = len([d for d in os.listdir(scratch_root) if d.startswith("restart-check-")])
    d = os.path.join(scratch_root, f"restart-check-{n + 1:04d}")
    os.makedirs(d)
    rec["dir"] = d
    before = hashes(param_path)
    problems, links = [], []
    try:
        here = os.path.join(d, os.path.basename(os.path.dirname(param_path)))
        os.makedirs(here)
        name = os.path.basename(param_path)
        for f in ec.dump_files(param_path):
            os.chmod(f, 0o444)                          # shared inode: the links are read-only
            if os.path.basename(f) != name:
                dst = os.path.join(here, os.path.basename(f))
                os.link(f, dst)
                links.append(dst)
        with open(param_path) as f:
            text = f.read()
        p = os.path.join(here, name)
        with open(p, "w") as f:
            # a scratch probe (Dots' 21:49 UTC review, item 2): the patched build reloads
            # any dump with the override, writes the loaded state before any rebuild, never
            # writes a restartable checkpoint, and logs no floor events
            f.write(ec.set_params(text, {"StopCycle": str(cycle), "StopCPUTime": "1e9",
                                         "CycleSkipDataDump": "1", "DataDumpDir": "RC",
                                         "DataDumpName": "rcheck", eo.PROBE_KEY: "1",
                                         "FloorLog": "0"}))
        limit = left()
        if limit <= 0:
            raise RuntimeError("no time left before the attempt's deadline after setting up the reload")
        rec["timeout_s"] = limit
        t_reload = clock()
        rc = execute(["mpirun", "-np", str(ranks), binary, "-r", p], d, timeout=limit)
        rec["reload_s"] = clock() - t_reload
        if sample is not None:            # while Enzo's reloaded output still exists (HS-23)
            rec["sample"] = sample(d)
        rec["exit"] = rc
        if rc != 0:
            problems.append(f"Enzo exited with {rc} loading the dump")
        else:
            out = _written(d)
            if out is None:
                problems.append("Enzo wrote no dump after loading")
            else:
                rec["reloaded"] = out
                if eo.is_checkpoint(ec.read_params(out)):
                    problems.append("the probe's reload wrote a restartable checkpoint")
                problems += compare_states(h5py, param_path, out, scratch=scratch_root)
    except Exception as e:
        problems.append(f"restart check: {e}")
    finally:
        for q in links:
            if os.path.exists(q):
                os.remove(q)
    if hashes(param_path) != before:
        problems.append("the original dump's files changed during the restart check")
    rec["problems"] = problems
    if not problems:
        shutil.rmtree(d, ignore_errors=True)
        rec.pop("dir")
        return True, rec
    _keep_text(d)
    with open(os.path.join(d, "report.json"), "w") as f:
        json.dump(rec, f, indent=1, default=str)
    return False, rec


def _written(d):
    log = os.path.join(d, "OutputLog")
    if not os.path.exists(log):
        return None
    last = None
    with open(log) as f:
        for line in f:
            parts = line.split()
            if len(parts) >= 3 and parts[:2] == ["DATASET", "WRITTEN"]:
                last = os.path.normpath(os.path.join(d, parts[2]))
    return last if last and os.path.exists(last) else None


def _keep_text(d):
    """Evidence after a failed check: text files stay, bulky data files go."""
    for root, _, files in os.walk(d):
        for f in files:
            if re.search(r"\.cpu\d+$", f):
                os.remove(os.path.join(root, f))


def make_verifier(h5py, run_dir_of, binary, ranks, scratch_root, execute, *, mode,
                  readback_approval=None, schema_kw=None, free_bytes=None, record=None,
                  restart_timeout_s=3600.0, deadline=None, clock=None, sample=None):
    """verify(param path) -> Verdict for Segment1Runner and the driver. `mode` has no default;
    "readback" needs `readback_approval`, the text of Peter's separate approval. `deadline`,
    when given, returns the attempt's one absolute deadline (clock seconds), which bounds every
    reload and its retry; past it the reload is not started."""
    import time as _time
    clock = clock or _time.time
    if mode not in MODES:
        raise ValueError(f"write check must be one of {MODES}")
    if mode == "readback" and not readback_approval:
        raise ValueError("read-back verification needs Peter's separate approval, recorded")

    def verify(param_path):
        v = Verdict(False)
        if not in_output_log(run_dir_of(param_path), param_path):
            v.problems.append("not in the run's OutputLog")
        try:
            schema = schema_from_params(param_path, **(schema_kw or {}))
            want = expected(parse_hierarchy(param_path), schema)
        except Exception as e:
            v.problems.append(f"schema: {e}")
            return _done(v, record)
        try:
            v.hashes = hashes(param_path)
        except OSError as e:
            v.problems.append(f"hash: {e}")
        digests = None
        if mode == "digest":
            try:
                digests = read_digests(param_path)
            except Exception as e:
                v.problems.append(f"digests: {e}")
                digests = {}
        seen = set()
        stem = os.path.basename(param_path) + ".cpu"
        for path in sorted(want):
            # every file the hierarchy names is this dump's own (HS-23's other-stem case)
            if not os.path.basename(path).startswith(stem):
                v.problems.append(f"{os.path.basename(path)}: not a file of this dump ({stem}*)")
        for path, datasets in sorted(want.items()):
            if not os.path.exists(path):
                v.problems.append(f"{os.path.basename(path)}: missing file")
                continue
            v.problems += check_file(h5py, path, datasets, schema, mode, digests, seen)
        if mode == "digest":
            for key in sorted(set(digests) - seen):
                v.problems.append(f"{key}: digest line for a dataset not in the dump")
        if v.problems:
            return _done(v, record)
        ok, v.restart = restart_check(binary, ranks, param_path, scratch_root, execute, h5py,
                                      free_bytes, restart_timeout_s, deadline=deadline,
                                      clock=clock, sample=sample)
        if not ok:
            v.problems += v.restart.get("problems") or ["restart check failed"]
        v.ok = not v.problems
        return _done(v, record)
    return verify


def _done(v, record):
    if record is not None:
        record(v)
    return v


def flip_one_bit(h5py, path, dataset, bit=3):
    """In a copy made for the write-time check test: flips one bit inside the stored payload of
    one dataset (its first chunk with Fletcher32, else its contiguous data), at the byte the
    HDF5 file reports, so the file still opens and the dataset still has its shape."""
    with h5py.File(path, "r") as f:
        ds = f[dataset]
        try:
            info = ds.id.get_chunk_info(0)
            offset, size = info.byte_offset, info.size
        except Exception:
            offset, size = ds.id.get_offset(), ds.id.get_storage_size()
    if offset is None or size < 1:
        raise ValueError(f"{dataset} has no stored payload to flip")
    with open(path, "r+b") as f:
        f.seek(offset + size // 2)
        b = f.read(1)
        f.seek(offset + size // 2)
        f.write(bytes([b[0] ^ (1 << bit)]))
    return offset + size // 2
