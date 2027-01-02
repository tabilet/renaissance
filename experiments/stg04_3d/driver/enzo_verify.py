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
import sys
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
EXTRA_EVERY, EXTRA_WITH_PARTICLES = "every grid", "grids with particles"


def fnv1a64(data, h=FNV_OFFSET):
    """FNV-1a over bytes, continued from `h`, so slices in order give the whole digest."""
    for b in data:
        h ^= b
        h = (h * FNV_PRIME) & 0xFFFFFFFFFFFFFFFF
    return h


sha256 = ec.sha256


def hashes(param_path, guard=None, block=1 << 20, check_every=64):
    """{file name: SHA-256} of every file of the dump, the guard's deadline checked before each
    file and every `check_every` blocks within it (Dots' 00:08 UTC review, item 3)."""
    out = {}
    for p in ec.dump_files(param_path):
        if guard is not None:
            guard.time()
        h = hashlib.sha256()
        with open(p, "rb") as f:
            k = 0
            while chunk := f.read(block):
                h.update(chunk)
                k += 1
                if guard is not None and k % check_every == 0:
                    guard.time()
        out[os.path.basename(p)] = h.hexdigest()
    return out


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
    dtypes: tuple = ()            # ((dataset name, exact dtype str), ...) frozen from the witness
    extras_required: bool = False  # sealed: each extra is held where its placement says
    extra_placement: tuple = ()   # ((extra, EXTRA_EVERY or EXTRA_WITH_PARTICLES), ...)

    def extras_for(self, n_particles):
        """The extras a grid with this many particles must hold (sealed), else ()."""
        if not self.extras_required:
            return ()
        where = dict(self.extra_placement)
        return tuple(x for x in self.extra
                     if where.get(x, EXTRA_EVERY) == EXTRA_EVERY or n_particles > 0)
    sealed_fields: tuple = ()     # sealed: the DataLabel list every dump must have, exactly
    sealed_attributes: int = -1   # sealed: the NumberOfParticleAttributes every dump must have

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
    sealed = tuple(kw.get("sealed_fields", ()))
    if sealed and fields != sealed:          # the raw header list, before any addition
        raise ValueError(f"{os.path.basename(param_path)} lists fields {list(fields)}, the sealed "
                         f"schema {list(sealed)}")
    required = tuple(kw.get("required_fields", ()))
    fields += tuple(f for f in required if f not in fields)       # a missing flag field fails
    n_attr = max(int(prm.get("NumberOfParticleAttributes", "0")), int(kw.get("min_attributes", 0)))
    s_attr = int(kw.get("sealed_attributes", -1))
    if s_attr >= 0:
        own = int(prm.get("NumberOfParticleAttributes", "0"))
        if own != s_attr:
            raise ValueError(f"{os.path.basename(param_path)} has {own} particle attributes, the "
                             f"sealed schema {s_attr}")
        n_attr = s_attr
    if n_attr > len(ATTRIBUTES):
        raise ValueError(f"{n_attr} particle attributes is more than the {len(ATTRIBUTES)} this "
                         "verifier knows")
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
    for name, kinds in o["kinds"].items():
        if len(kinds) != 1:
            raise ValueError(f"{name} has more than one dtype in the witness: {kinds}")
    sch = schema_from_params(param_path, required_fields=tuple(required_fields),
                             min_attributes=int(min_attributes))
    raw_labels = schema_from_params(param_path).fields
    # where each extra is written, as the witness shows it: every grid, or exactly the grids
    # with particles (Enzo writes Dark_Matter_Density only there); anything else is refused
    held = {x: [] for x in o["extra"]}
    for g in parse_hierarchy(param_path):
        grp = f"Grid{g['id']:08d}"
        with h5py.File(g["baryon_file"], "r") as f:
            for x in o["extra"]:
                there = f"{grp}/{x}" in f
                if there and tuple(f[f"{grp}/{x}"].shape) != tuple(g["shape"]):
                    raise ValueError(f"the extra {x} does not have the grid's shape; only "
                                     "grid-shaped extras are supported")
                held[x].append((there, g["n_particles"] > 0))
    occ = {p for g in parse_hierarchy(param_path) for p in [g["n_particles"] > 0]}
    if held and occ != {True, False}:
        raise ValueError("the witness has extras but no grids both with and without particles, so "
                         "it cannot tell where each extra belongs; seal from a mixed witness")
    placement = {}
    for x, rows in held.items():
        if all(t for t, _ in rows):
            placement[x] = EXTRA_EVERY
        elif all(t == p for t, p in rows) and any(p for _, p in rows):
            placement[x] = EXTRA_WITH_PARTICLES
        else:
            raise ValueError(f"the extra {x} is held by some grids in no pattern this verifier "
                             "can seal")
    out.update(extra=list(o["extra"]), required_fields=list(required_fields),
               min_attributes=int(min_attributes), memory_dtypes=[list(x) for x in memory_dtypes],
               kinds=o["kinds"], fields=list(raw_labels), n_attributes=sch.n_attributes,
               extra_placement=placement)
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
    # exact dtypes (byte order included) from the clean witness (Dots' 22:58 review); an
    # ambiguous one is refused, not dropped (23:33 review, item 4)
    kinds = frozen["kinds"]
    for n, v in kinds.items():
        if len(v) != 1:
            raise ValueError(f"the frozen schema holds {len(v)} dtypes for {n}")
    kw["dtypes"] = tuple(sorted((n, v[0]) for n, v in kinds.items()))
    kw["extras_required"] = True
    kw["sealed_fields"] = tuple(frozen["fields"])
    kw["sealed_attributes"] = int(frozen["n_attributes"])
    if any(v not in (EXTRA_EVERY, EXTRA_WITH_PARTICLES) for v in frozen["extra_placement"].values()) \
            or set(frozen["extra_placement"]) != set(kw["extra"]):
        raise ValueError("the frozen schema's extras have an unsupported placement")
    kw["extra_placement"] = tuple(sorted(frozen["extra_placement"].items()))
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
        for name in schema.fields + schema.extras_for(g["n_particles"]):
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


def check_file(h5py, path, want, schema, mode, digests=None, seen=None, guard=None,
               read_bytes=64 << 20):
    """Problems with one file against its expected datasets. A dataset whose shape, kind or
    item size is wrong is not read; every other is read in full, in slices of at most
    `read_bytes` (Fletcher32 is checked chunk by chunk as they are read; the digest runs over
    the slices in order, so it is the same as over the whole array), with `guard`'s deadline
    checked before each slice (Dots' 23:33 UTC review, item 3)."""
    from experiments.stg04_3d.driver import reload_compare as rc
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
                if spec is None and schema.extras_required:
                    problems.append(f"{base}:{name}: an extra where the sealed schema has none")
                    return
                bad = False
                if spec is not None:
                    shape, kind, size = spec
                    if tuple(obj.shape) != tuple(shape):
                        problems.append(f"{base}:{name}: shape {tuple(obj.shape)}, expected {shape}")
                        bad = True
                    if np.dtype(obj.dtype).kind != kind:
                        problems.append(f"{base}:{name}: kind {np.dtype(obj.dtype).kind}, expected {kind}")
                        bad = True
                    if _itemsize(obj) != size:
                        problems.append(f"{base}:{name}: item size {_itemsize(obj)}, expected {size}")
                        bad = True
                if mode == "fletcher32" and not getattr(obj, "fletcher32", False):
                    problems.append(f"{base}:{name}: written without Fletcher32")
                if bad:
                    return                              # malformed: refused before any read
                mem_dtype = schema.memory_dtype(name.rsplit("/", 1)[-1], obj.dtype)
                h, count = FNV_OFFSET, 0
                try:
                    for idx in rc.slabs(obj.shape, _itemsize(obj), read_bytes):
                        if guard is not None:
                            guard.time()
                        data = obj[idx] if idx else obj[()]   # a Fletcher32 mismatch raises here
                        count += int(np.asarray(data).size)
                        if mode == "digest":
                            mem = np.ascontiguousarray(data, dtype=mem_dtype)
                            h = fnv1a64(memoryview(mem).cast("B"), h)
                except rc.Refused:
                    raise
                except Exception as e:
                    problems.append(f"{base}:{name}: {e}")
                    return
                if mode == "digest":
                    key = f"{base}:{name}"
                    rec = (digests or {}).get(key)
                    got = (np.dtype(mem_dtype).itemsize, count, h)
                    if rec is None:
                        problems.append(f"{key}: no digest line")
                    elif rec != got:
                        problems.append(f"{key}: digest line {rec} against {got}")
            f.visititems(visit)
    except rc.Refused:
        raise
    except Exception as e:
        problems.append(f"{base}: {e}")
        return problems
    for name in sorted(set(want) - found):
        problems.append(f"{base}:{name}: missing")
    return problems


def compare_states(h5py, a, b, *, schema_kw, scratch=None, limits=None, deadline=None,
                   clock=None, free_bytes=None, record=None):
    """What differs between two dumps that must hold the same state (driver/reload_compare.py):
    cycle, time, strictly validated grids and tree, every field's bytes by grid geometry, and
    every particle's exact values by (type, ID), both dumps checked against one frozen schema
    (`schema_kw`, required) and compared in bounded memory under `limits`."""
    import tempfile
    from experiments.stg04_3d.driver import reload_compare as rc
    try:
        schemas = (schema_from_params(a, **schema_kw), schema_from_params(b, **schema_kw))
    except ValueError as e:
        return [f"schema: {e}"]
    return rc.compare(h5py, a, b, schemas, sys.modules[__name__], scratch or tempfile.gettempdir(),
                      limits=limits, deadline=deadline, clock=clock, free_bytes=free_bytes,
                      record=record)


def content_digests(h5py, param_path, read_bytes=64 << 20, guard=None):
    """{group/dataset: SHA-256 of its bytes} over every file of the dump's hierarchy, each
    dataset read in slices, the deadline checked before each."""
    from experiments.stg04_3d.driver import reload_compare as rc
    out = {}
    for path in grid_files(param_path):
        with h5py.File(path, "r") as f:
            names = []
            f.visititems(lambda n, o: names.append(n) if hasattr(o, "shape") and hasattr(o, "dtype") else None)
            for name in names:
                out[name.lstrip("/")] = rc._sliced_sha(f[name], read_bytes, guard)
    return out


def compare_dumps(h5py, a, b, *, schema_kw, scratch=None, **kw):
    """Two dumps written from one state (a CPU-time dump and a redshift dump on the same cycle,
    Dots 739e160 item 2): their states and every dataset's bytes must agree. A refusal ends
    it: nothing more is read."""
    from experiments.stg04_3d.driver import reload_compare as rc
    diffs = compare_states(h5py, a, b, schema_kw=schema_kw, scratch=scratch, **kw)
    if any(d.startswith("refused:") for d in diffs):
        return diffs
    guard = rc.Guard(kw.get("limits") or rc.Limits(), kw.get("deadline"), kw.get("clock"),
                     free_bytes=kw.get("free_bytes"), scratch=scratch)
    try:
        guard.time()
        rb_ = (kw.get("limits") or rc.Limits()).read_bytes
        ca = content_digests(h5py, a, read_bytes=rb_, guard=guard)
        cb = content_digests(h5py, b, read_bytes=rb_, guard=guard)
        guard.time()
    except rc.Refused as e:
        return diffs + [f"refused: {e}"]
    differ = sorted(k for k in set(ca) | set(cb) if ca.get(k) != cb.get(k))
    if differ:
        diffs.append(f"dataset contents differ: {differ[:5]}")
    return diffs


def restart_check(binary, ranks, param_path, scratch_root, execute, h5py, free_bytes=None,
                  timeout_s=3600.0, deadline=None, clock=None, sample=None, *, schema_kw,
                  limits=None):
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
    from experiments.stg04_3d.driver import reload_compare as rcmp
    n_part = sum(g["n_particles"] for g in parse_hierarchy(param_path))
    # the reloaded dump and the comparison's particle scratch coexist (Dots' 22:58 review)
    compare_bytes = rcmp.scratch_needed(n_part, schema_from_params(param_path, **schema_kw),
                                      sys.modules[__name__], limits or rcmp.Limits())
    rec = {"dump_bytes": size, "compare_bytes": compare_bytes,
           "needed_bytes": int(size * SPACE_FACTOR) + compare_bytes}
    if free_bytes(scratch_root) < rec["needed_bytes"]:
        rec["problems"] = [f"restart check needs {rec['needed_bytes']} bytes free in scratch"]
        return False, rec
    n = len([d for d in os.listdir(scratch_root) if d.startswith("restart-check-")])
    d = os.path.join(scratch_root, f"restart-check-{n + 1:04d}")
    os.makedirs(d)
    rec["dir"] = d
    lim = limits or rcmp.Limits()
    guard = rcmp.Guard(lim, deadline() if deadline is not None else None, clock)
    problems, links = [], []
    try:
        before = hashes(param_path, guard)
    except rcmp.Refused as e:
        shutil.rmtree(d, ignore_errors=True)
        rec.pop("dir")
        rec["problems"] = [f"refused: {e}"]
        return False, rec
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
        rc = execute([ec._mpirun_path(), "-np", str(ranks), binary, "-r", p], d, timeout=limit)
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
                seal = ec.read_params(out)
                if eo.is_checkpoint(seal):
                    problems.append("the probe's reload wrote a restartable checkpoint")
                if seal.get("Stg04CheckpointPhase", "").strip() != "0":
                    problems.append("the probe's reload is not marked phase 0")
                dl = deadline() if deadline is not None else None
                cmp_rec = {}
                problems += compare_states(h5py, param_path, out, schema_kw=schema_kw,
                                           scratch=os.path.join(d, "compare"), limits=limits,
                                           deadline=dl, clock=clock, free_bytes=free_bytes,
                                           record=cmp_rec)
                rec["compare"] = cmp_rec
    except ec.CleanupIncomplete:
        # containment, not a failed check: the reload is not proved gone, so its staged inputs
        # stay and the pause goes up unchanged (no rehash, no verdict, no retry)
        links = []
        raise
    except ec.StopRun:
        # the run itself stopped (its lock or manifest no longer holds): not a failed check, and
        # nothing more is touched (Dots, Dec 27 11:29 UTC, item 3)
        links = []
        raise
    except Exception as e:
        problems.append(f"restart check: {e}")
    finally:
        for q in links:
            if os.path.exists(q):
                os.remove(q)
    # the integrity rehash is evidence either way; it runs to the end even past the deadline,
    # and a deadline passed at any point makes the check fail, never a late success
    if hashes(param_path) != before:
        problems.append("the original dump's files changed during the restart check")
    try:
        guard.time()
    except rcmp.Refused as e:
        problems.append(f"refused: {e} (at the end of the restart check)")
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
                  restart_timeout_s=3600.0, deadline=None, clock=None, sample=None, limits=None):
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
        from experiments.stg04_3d.driver import reload_compare as rc
        lim = limits or rc.Limits()
        guard = rc.Guard(lim, deadline() if deadline is not None else None, clock)
        try:
            v.hashes = hashes(param_path, guard)
        except rc.Refused as e:
            v.problems.append(f"refused: {e}")
            return _done(v, record)
        except OSError as e:
            v.problems.append(f"hash: {e}")
        # the source's hierarchy is validated before Enzo is given it (Dots' 00:08 review, item 1)
        try:
            _, tree_problems = rc.hierarchy(param_path, parse_hierarchy(param_path))
        except Exception as e:
            tree_problems = [str(e)]
        v.problems += [f"hierarchy: {q}" for q in tree_problems]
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
            try:
                v.problems += check_file(h5py, path, datasets, schema, mode, digests, seen, guard,
                                         read_bytes=lim.read_bytes)
            except rc.Refused as e:
                v.problems.append(f"refused: {e}")
                return _done(v, record)
        if mode == "digest":
            for key in sorted(set(digests) - seen):
                v.problems.append(f"{key}: digest line for a dataset not in the dump")
        if v.problems:
            return _done(v, record)
        ok, v.restart = restart_check(binary, ranks, param_path, scratch_root, execute, h5py,
                                      free_bytes, restart_timeout_s, deadline=deadline,
                                      clock=clock, sample=sample, schema_kw=schema_kw or {},
                                      limits=limits)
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
