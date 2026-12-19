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
import os
import shutil


class Interrupted(RuntimeError):
    """Simulated crash at a named point of the commit."""


class Divergence(RuntimeError):
    """A record for an existing key differs from the stored one."""


CRASH_POINTS = ("after_tmp", "after_rename", "after_hash")


def _canon(rec):
    return json.dumps(rec, sort_keys=True, separators=(",", ":"))


class RecordStore:
    def __init__(self, root):
        self.root = root
        for d in ("", "evidence", "aside"):
            os.makedirs(os.path.join(root, d), exist_ok=True)
        self.crash_at = None          # set by tests to one of CRASH_POINTS, cleared after use

    def _paths(self, name):
        base = os.path.join(self.root, name)
        return base + ".tmp", base + ".json", base + ".sha256"

    def exists(self, name):
        tmp, fin, sha = self._paths(name)
        return os.path.exists(fin) and os.path.exists(sha)

    def read(self, name):
        _, fin, _ = self._paths(name)
        with open(fin) as f:
            return json.load(f)

    def commit(self, name, rec):
        """Write rec under name. Identical to a stored record: no change. Different: the new
        one is kept aside and Divergence is raised; the stored one is untouched."""
        text = _canon(rec)
        if self.exists(name):
            if _canon(self.read(name)) == text:
                return "unchanged"
            with open(os.path.join(self.root, "aside", name + ".json"), "w") as f:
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
        if hashlib.sha256(back.encode()).hexdigest() != digest:
            raise IOError(f"read-back of {name} does not match its hash")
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
                shutil.move(p, os.path.join(self.root, "evidence", fn))
                redo.add(name)
            elif ext == ".json":
                sha = os.path.join(self.root, name + ".sha256")
                ok = False
                if os.path.exists(sha):
                    with open(p) as f, open(sha) as g:
                        ok = hashlib.sha256(f.read().encode()).hexdigest() == g.read().strip()
                if not ok:
                    shutil.move(p, os.path.join(self.root, "evidence", fn))
                    if os.path.exists(sha):
                        shutil.move(sha, os.path.join(self.root, "evidence", name + ".sha256"))
                    redo.add(name)
        return redo
