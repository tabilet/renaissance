"""A stand-in dump format, its verification and the corruption injector (plan section 2,
"Verification of a dump"; section 4, T2's injected corruption).

The real dumps are Enzo HDF5 files read through the HDF5 reader in T1. This stand-in keeps
the same structure so the driver's logic can be tested without Enzo: a dump directory with
a hierarchy listing grid files, an OutputLog line marking the output finished, one .npy
payload per dataset per grid, and a sidecar of write-time digests taken from the in-memory
buffer before the bytes reach the file system. Only the reading of files differs from the
real thing; every check is the plan's.
"""
import hashlib
import json
import os
from dataclasses import dataclass, field

import numpy as np

from experiments.stg04_3d.common.keys import sha256_file

GAS = ("density", "energy", "vx", "vy", "vz", "HI", "HII", "HeI", "HeII", "HeIII", "H2I", "H2II",
       "HM", "e", "phi", "potential")
DM = ("dm_pos", "dm_vel", "dm_mass", "dm_type", "dm_id")
TRACER = ("tr_pos", "tr_vel", "tr_mass", "tr_type", "tr_id", "tr_flag")
DATASETS = GAS + DM + TRACER
HIERARCHY = "hierarchy.json"
LOG = "OutputLog"
DIGESTS = "digests.json"
FINISHED = "output finished"

MODE_WRITE_TIME = "write-time digest"
MODE_READ_BACK = "read-back"          # the weaker mode: only on Peter's recorded decision
MODES = (MODE_WRITE_TIME, MODE_READ_BACK)
DM_TYPE, TRACER_TYPE = 1, 3           # particle types as the stand-in writes them; Enzo's in phase B
# per-particle datasets: (trailing shape, dtype kind)
PARTICLE_LAYOUT = {"pos": ((3,), "f"), "vel": ((3,), "f"), "mass": ((), "f"), "type": ((), "i"),
                   "id": ((), "i"), "flag": ((), "i")}


def buffer_digest(arr):
    a = np.ascontiguousarray(arr)
    h = hashlib.sha256()
    h.update(str(a.dtype).encode() + str(a.shape).encode())
    h.update(a.tobytes())
    return h.hexdigest()


def make_grid(rng, n_cells=4, n_dm=20, n_tr=10, id0=0, flagged=()):
    """Synthetic payloads for one grid."""
    shape = (n_cells,) * 3
    g = {name: rng.random(shape) for name in GAS}
    g["dm_pos"] = rng.random((n_dm, 3))
    g["dm_vel"] = rng.normal(size=(n_dm, 3))
    g["dm_mass"] = np.full(n_dm, 1.0)
    g["dm_type"] = np.ones(n_dm, np.int32)
    g["dm_id"] = np.arange(id0, id0 + n_dm, dtype=np.int64)
    g["tr_pos"] = rng.random((n_tr, 3))
    g["tr_vel"] = rng.normal(size=(n_tr, 3))
    g["tr_mass"] = np.full(n_tr, 0.1)
    g["tr_type"] = np.full(n_tr, 3, np.int32)
    g["tr_id"] = np.arange(10**6 + id0, 10**6 + id0 + n_tr, dtype=np.int64)
    flag = np.zeros(n_tr, np.int8)
    flag[list(flagged)] = 1
    g["tr_flag"] = flag
    return g


def write_dump(path, grids, key, finish=True):
    """Write a dump directory. Digests are taken from each in-memory array before it is
    written, as the write-time mechanism does."""
    os.makedirs(path, exist_ok=True)
    digests, files = {}, {}
    for gid, g in grids.items():
        files[gid] = {}
        for name, arr in g.items():
            fn = f"g{gid:04d}.{name}.npy"
            digests[fn] = buffer_digest(arr)
            np.save(os.path.join(path, fn), arr, allow_pickle=False)
            files[gid][name] = fn
    with open(os.path.join(path, DIGESTS), "w") as f:
        json.dump(digests, f)
    hier = {"time": key.time, "cycle": key.cycle, "grids": {str(g): fs for g, fs in files.items()},
            "n_dm": int(sum(len(g["dm_id"]) for g in grids.values())),
            "n_tr": int(sum(len(g["tr_id"]) for g in grids.values()))}
    with open(os.path.join(path, HIERARCHY), "w") as f:
        json.dump(hier, f)
    with open(os.path.join(path, LOG), "w") as f:
        f.write(FINISHED + "\n" if finish else "output started\n")
    return path


def dump_bytes(path):
    return sum(os.path.getsize(os.path.join(path, f)) for f in os.listdir(path))


@dataclass
class Verification:
    ok: bool
    step: int = 0                 # first failed step, 1 to 4
    reason: str = ""
    sha256: dict = field(default_factory=dict)
    mode: str = MODE_WRITE_TIME


def _load_all(path, hier):
    out = {}
    for gid, fs in hier["grids"].items():
        out[gid] = {name: np.load(os.path.join(path, fn), allow_pickle=False) for name, fn in fs.items()}
    return out


def restart_load(path):
    """Stand-in for 'Enzo reads it in full and stops before its first step': returns what
    the loader sees. The real check runs the patched Enzo in T1 and T2."""
    with open(os.path.join(path, HIERARCHY)) as f:
        hier = json.load(f)
    data = _load_all(path, hier)
    dm = np.concatenate([g["dm_id"] for g in data.values()])
    tr = np.concatenate([g["tr_id"] for g in data.values()])
    fl = np.concatenate([g["tr_id"][g["tr_flag"] == 1] for g in data.values()])
    return {"n": len(dm) + len(tr), "dm_ids": set(dm.tolist()), "tr_ids": set(tr.tolist()),
            "flagged": set(fl.tolist())}


def verify(path, mode=MODE_WRITE_TIME, loader=restart_load):
    """The plan's four steps, in order. The mode is fixed by the caller; a digest failure
    never switches it, and an unknown mode is refused rather than read as read-back."""
    if mode not in MODES:
        raise ValueError(f"unknown digest mode {mode!r}")
    hp = os.path.join(path, HIERARCHY)
    try:
        with open(hp) as f:
            hier = json.load(f)
        with open(os.path.join(path, LOG)) as f:
            log = f.read()
    except (OSError, ValueError) as e:
        return Verification(False, 1, f"hierarchy or log unreadable: {e}", mode=mode)
    # 1. every listed file exists, and the log records the output as finished
    for fs in hier["grids"].values():
        for fn in fs.values():
            if not os.path.exists(os.path.join(path, fn)):
                return Verification(False, 1, f"missing file {fn}", mode=mode)
    if FINISHED not in log:
        return Verification(False, 1, "output not recorded as finished", mode=mode)
    # 2. every expected dataset in every grid, with shape and type
    for gid, fs in hier["grids"].items():
        missing = [d for d in DATASETS if d not in fs]
        if missing:
            return Verification(False, 2, f"grid {gid} missing {missing}", mode=mode)
    try:
        data = _load_all(path, hier)
    except Exception as e:  # truncated or unreadable payload
        return Verification(False, 2, f"payload unreadable: {e}", mode=mode)
    for gid, g in data.items():
        shp = g["density"].shape
        for name in GAS:
            if g[name].shape != shp or g[name].dtype.kind != "f":
                return Verification(False, 2, f"grid {gid} {name} shape or type", mode=mode)
        n_dm, n_tr = len(g["dm_id"]), len(g["tr_id"])
        # full shapes and types, not only lengths (Dots, 0054989 item 5): an N x 2 velocity
        # array fails here even when its write-time digest matches what was written
        for prefix, names, n in (("dm_", DM, n_dm), ("tr_", TRACER, n_tr)):
            for name in names:
                trail, kind = PARTICLE_LAYOUT[name[len(prefix):]]
                a = g[name]
                if a.shape != (n,) + trail or a.dtype.kind not in (kind, "u" if kind == "i" else kind):
                    return Verification(False, 2, f"grid {gid} {name} shape {a.shape} or type {a.dtype}",
                                        mode=mode)
        if np.any(g["dm_type"] != DM_TYPE) or np.any(g["tr_type"] != TRACER_TYPE):
            return Verification(False, 2, f"grid {gid} particle types", mode=mode)
        if not np.all(np.isin(g["tr_flag"], (0, 1))):
            return Verification(False, 2, f"grid {gid} tracer flag values", mode=mode)
    ids = [np.concatenate([g[k] for g in data.values()]) for k in ("dm_id", "tr_id")]
    if any(len(np.unique(i)) != len(i) for i in ids) or np.intersect1d(*ids).size:
        return Verification(False, 2, "particle IDs not unique", mode=mode)
    # 3. every payload read in full and checked against its write-time digest, then SHA-256
    try:
        with open(os.path.join(path, DIGESTS)) as f:
            dig = json.load(f)
    except (OSError, ValueError):
        dig = None
    if mode == MODE_WRITE_TIME:
        if dig is None:
            return Verification(False, 3, "no write-time digests", mode=mode)
        for gid, fs in hier["grids"].items():
            for name, fn in fs.items():
                if dig.get(fn) != buffer_digest(data[gid][name]):
                    return Verification(False, 3, f"digest mismatch {fn}", mode=mode)
    shas = {fn: sha256_file(os.path.join(path, fn)) for fs in hier["grids"].values() for fn in fs.values()}
    # 4. loads as a restart; counts, ID sets and the flagged set match the dump's own
    own = {"n": hier["n_dm"] + hier["n_tr"],
           "dm_ids": set(np.concatenate([g["dm_id"] for g in data.values()]).tolist()),
           "tr_ids": set(np.concatenate([g["tr_id"] for g in data.values()]).tolist()),
           "flagged": set(np.concatenate([g["tr_id"][g["tr_flag"] == 1] for g in data.values()]).tolist())}
    try:
        seen = loader(path)
    except Exception as e:
        return Verification(False, 4, f"restart load failed: {e}", shas, mode)
    for k in ("n", "dm_ids", "tr_ids", "flagged"):
        if seen[k] != own[k]:
            return Verification(False, 4, f"restart {k} differs", shas, mode)
    return Verification(True, 0, "", shas, mode)


# --------------------------------------------------------------- corruption injector

def _first(path, name):
    with open(os.path.join(path, HIERARCHY)) as f:
        hier = json.load(f)
    gid = sorted(hier["grids"])[0]
    return hier, gid, hier["grids"][gid][name]


def inject_missing_dataset(path, name="H2I"):
    hier, gid, fn = _first(path, name)
    del hier["grids"][gid][name]
    os.remove(os.path.join(path, fn))
    with open(os.path.join(path, HIERARCHY), "w") as f:
        json.dump(hier, f)


def inject_truncated_file(path, name="density"):
    _, _, fn = _first(path, name)
    p = os.path.join(path, fn)
    size = os.path.getsize(p)
    with open(p, "r+b") as f:
        f.truncate(size // 2)


def inject_overwritten_bytes(path, name="energy", n=16):
    _, _, fn = _first(path, name)
    p = os.path.join(path, fn)
    with open(p, "r+b") as f:
        f.seek(os.path.getsize(p) - 2 * n)
        f.write(b"\xff" * n)


def inject_bit_flip(path, name="vx"):
    """One bit flipped in a float payload, so the file still reads and restarts."""
    _, _, fn = _first(path, name)
    p = os.path.join(path, fn)
    arr = np.load(p, allow_pickle=False)
    flat = arr.reshape(-1).view(np.uint64)
    flat[0] ^= np.uint64(1 << 20)
    # rewrite in place, header unchanged, so only the payload differs
    with open(p, "r+b") as f:
        f.seek(os.path.getsize(p) - arr.nbytes)
        f.write(arr.tobytes())


def inject_swapped_flags(path):
    """Swap the sticky flags of one flagged and one unflagged tracer: count unchanged."""
    _, _, fn = _first(path, "tr_flag")
    p = os.path.join(path, fn)
    arr = np.load(p, allow_pickle=False)
    on, off = np.flatnonzero(arr == 1), np.flatnonzero(arr == 0)
    if len(on) == 0 or len(off) == 0:
        raise ValueError("need a flagged and an unflagged tracer")
    arr[on[0]], arr[off[0]] = 0, 1
    with open(p, "r+b") as f:
        f.seek(os.path.getsize(p) - arr.nbytes)
        f.write(arr.tobytes())
