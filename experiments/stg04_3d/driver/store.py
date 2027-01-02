"""Durable record store with the commit protocol the driver relies on (plan section 2:
"every output written, flushed, hashed and read back"; Dots a0f8f7a item 4, interrupted
writes around durable commit and restart).

Commit: write name.tmp, flush and fsync, hash, rename to name.json, write name.sha256, read
back and compare. A crash at any point leaves a state that recover() recognises: leftover
temporary files and finals without a matching hash are moved to evidence/, never deleted,
and their keys are reported incomplete so the dump is processed again.
"""
import hashlib
import json
import math
import os
import shutil

import numpy as np


class Interrupted(RuntimeError):
    """Simulated crash at a named point of the commit."""


class Divergence(RuntimeError):
    """A record for an existing key differs from the stored one."""


class ReadBackMismatch(IOError):
    """The committed record does not read back to its hash."""


CRASH_POINTS = ("after_tmp", "after_rename", "after_hash")


def encode(x):
    """A lossless JSON form for the records the passes emit (Dots, 0054989 item 5): dicts with
    tuple or other non-string keys, tuples, NumPy scalars and arrays, and non-finite floats.
    Floats keep every bit (Python's repr), ints and bools keep their type."""
    if isinstance(x, dict):
        if all(isinstance(k, str) for k in x):
            return {"__dict__": {k: encode(v) for k, v in x.items()}}
        items = [[encode(k), encode(v)] for k, v in x.items()]
        items.sort(key=lambda kv: json.dumps(kv[0], sort_keys=True))
        return {"__map__": items}
    if isinstance(x, tuple):
        return {"__tuple__": [encode(v) for v in x]}
    if isinstance(x, list):
        return [encode(v) for v in x]
    if isinstance(x, set):
        return {"__set__": sorted((encode(v) for v in x), key=lambda v: json.dumps(v, sort_keys=True))}
    if isinstance(x, np.ndarray):
        return {"__array__": {"dtype": x.dtype.str, "shape": list(x.shape), "data": encode(x.tolist())}}
    if isinstance(x, (np.bool_, bool)):
        return bool(x)
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, (float, np.floating)):
        f = float(x)
        if math.isnan(f):
            return {"__float__": "nan"}
        if math.isinf(f):
            return {"__float__": "inf" if f > 0 else "-inf"}
        return f
    if x is None or isinstance(x, (int, str)):
        return x
    raise TypeError(f"cannot store {type(x).__name__} losslessly")


def decode(x):
    if isinstance(x, list):
        return [decode(v) for v in x]
    if not isinstance(x, dict):
        return x
    (tag, v), = x.items()
    if tag == "__dict__":
        return {k: decode(u) for k, u in v.items()}
    if tag == "__map__":
        return {_hashable(decode(k)): decode(u) for k, u in v}
    if tag == "__tuple__":
        return tuple(decode(u) for u in v)
    if tag == "__set__":
        return {_hashable(decode(u)) for u in v}
    if tag == "__array__":
        return np.array(decode(v["data"]), dtype=np.dtype(v["dtype"])).reshape(v["shape"])
    if tag == "__float__":
        return float(v)
    raise ValueError(f"unknown tag {tag}")


def _hashable(k):
    return tuple(_hashable(u) for u in k) if isinstance(k, list) else k


def _canon(rec):
    return json.dumps(encode(rec), sort_keys=True, separators=(",", ":"), allow_nan=False)


def unique(path):
    """path itself when free, otherwise path with .2, .3, ... before its extension: evidence is
    never overwritten by a later cut or rejection for the same name (Dots, Dec 26 09:57 UTC)."""
    if not os.path.lexists(path):
        return path
    base, ext = os.path.splitext(path)
    n = 2
    while os.path.lexists(f"{base}.{n}{ext}"):
        n += 1
    return f"{base}.{n}{ext}"


class RecordStore:
    def __init__(self, root):
        self.root = root
        for d in ("", "evidence", "aside"):
            os.makedirs(os.path.join(root, d), exist_ok=True)
        self.crash_at = None          # set by tests to one of CRASH_POINTS, cleared after use
        self.corrupt_readback = False

    def _paths(self, name):
        base = os.path.join(self.root, name)
        return base + ".tmp", base + ".json", base + ".sha256"

    def exists(self, name):
        tmp, fin, sha = self._paths(name)
        return os.path.exists(fin) and os.path.exists(sha)

    def verify(self, name):
        """The record and its hash are both present and agree."""
        _, fin, sha = self._paths(name)
        if not (os.path.exists(fin) and os.path.exists(sha)):
            return False
        with open(fin) as f, open(sha) as g:
            return hashlib.sha256(f.read().encode()).hexdigest() == g.read().strip()

    def read(self, name):
        _, fin, _ = self._paths(name)
        with open(fin) as f:
            return decode(json.load(f))

    def commit(self, name, rec):
        """Write rec under name. Identical to a stored record: no change. Different: the new
        one is kept aside and Divergence is raised; the stored one is untouched."""
        text = _canon(rec)
        if self.exists(name):
            if _canon(self.read(name)) == text:     # exact: lossless canonical form
                return "unchanged"
            with open(unique(os.path.join(self.root, "aside", name + ".json")), "w") as f:
                f.write(text)
            raise Divergence(name)
        tmp, fin, sha = self._paths(name)
        with open(tmp, "w") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        self._maybe_crash("after_tmp")
        digest = hashlib.sha256(text.encode()).hexdigest()
        os.replace(tmp, fin)
        self._maybe_crash("after_rename")
        with open(sha, "w") as f:
            f.write(digest)
            f.flush()
            os.fsync(f.fileno())
        self._maybe_crash("after_hash")
        with open(fin) as f:
            back = f.read()
        if self.corrupt_readback:                      # test hook: the read-back sees other bytes
            self.corrupt_readback = False
            back = back[:-1] + " "
        if hashlib.sha256(back.encode()).hexdigest() != digest:
            raise ReadBackMismatch(name)
        return "written"

    def _maybe_crash(self, point):
        if self.crash_at == point:
            self.crash_at = None
            raise Interrupted(point)

    def recover(self):
        """After a restart: move leftover temporaries and finals whose hash is missing or
        wrong to evidence/; return the names that must be processed again."""
        redo = set()
        for fn in sorted(os.listdir(self.root)):
            p = os.path.join(self.root, fn)
            if os.path.isdir(p):
                continue
            name, ext = os.path.splitext(fn)
            if ext == ".tmp":
                shutil.move(p, unique(os.path.join(self.root, "evidence", fn)))
                redo.add(name)
            elif ext == ".json":
                sha = os.path.join(self.root, name + ".sha256")
                ok = False
                if os.path.exists(sha):
                    with open(p) as f, open(sha) as g:
                        ok = hashlib.sha256(f.read().encode()).hexdigest() == g.read().strip()
                if not ok:
                    dst = unique(os.path.join(self.root, "evidence", fn))
                    shutil.move(p, dst)
                    if os.path.exists(sha):
                        shutil.move(sha, os.path.splitext(dst)[0] + ".sha256")
                    redo.add(name)
        return redo
