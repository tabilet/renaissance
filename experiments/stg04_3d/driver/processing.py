"""The analysis step after each segment-2 save, owned by the one segment-2 runner (Dots' design
answer of Dec 25, option A): the reducer and the reference pass each read the save's sealed dump
and write one record; the pair is committed durably, read back, checked for every product the
dump calls for, and compared both ways before the runner counts the save as processed.

This module is the pair's mechanics. The runner (driver/segment2.py) owns the order and the
rules: chunk j launches only when every save through j - 2 is processed; a failed pair is
retried once from the dump, the first pair kept as evidence; a second miss is a run failure;
after a restart every journaled pair is re-authenticated before it counts, and a missing or
damaged pair is replayed from its dump. chain.Driver, tested on the stand-ins, is the
behavioural oracle for these rules.

A record is an envelope {"identity": ..., "record": ...}. The identity binds the run identity's
digest, the save index, the dump's seal digest, the pass and its configuration digest, and the
digest of that same pass's record for the save before (None for save 0), so a record cannot be
reused for another run, dump, configuration or history. Only the "record" parts are compared.

Not here yet (the next steps of the same design): overlap of processing with the next chunk
(a supervised worker, combined memory and wall accounting), the release of a processed transient
under the retention gate, the 24-hour processing cap and attempt deadlines, and the E1 binding."""
import hashlib
import os
import shutil

from experiments.stg04_3d.common.compare import compare as compare_records
from experiments.stg04_3d.driver.store import Divergence, ReadBackMismatch, RecordStore, _canon

PASSES = ("reducer", "reference")


class PairFailed(RuntimeError):
    """The pair for a save could not be made, committed or agreed."""


def name(i):
    return f"save{i:04d}"


def _fsync_dir(d):
    fd = os.open(d, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def digest_of(env):
    return hashlib.sha256(_canon(env).encode()).hexdigest()


class PairProcessor:
    """passes: {"reducer": f, "reference": f}, each f(snapshot, prev_record) -> record dict.
    read(abs param path) -> the snapshot both passes use (each gets it; neither may change it).
    config_digest: {"reducer": sha256, "reference": sha256} of each pass's frozen configuration.
    products(abs param path) -> the record keys the dump calls for (None: none required).
    product_check(abs param path, record) -> problems (None: no extra check)."""

    def __init__(self, root, passes, read, run_digest, config_digest, products=None,
                 product_check=None, tolerances=None):
        if set(passes) != set(PASSES) or set(config_digest) != set(PASSES):
            raise ValueError("a pair needs exactly the reducer and the reference pass")
        self.root = root
        self.passes, self.read = passes, read
        self.run_digest, self.config_digest = run_digest, dict(config_digest)
        self.products, self.product_check, self.tolerances = products, product_check, tolerances
        self.stores = {k: RecordStore(os.path.join(root, k)) for k in PASSES}
        for d in [root] + [s.root for s in self.stores.values()]:
            _fsync_dir(d)

    def _identity(self, k, i, seal, prev):
        return {"run_sha256": self.run_digest, "save": i, "seal_sha256": seal, "pass": k,
                "config_sha256": self.config_digest[k], "prev_record_sha256": None if prev is None else prev[k]}

    def _problems(self, i, path, seal, prev, envs):
        p = []
        for k in PASSES:
            env = envs[k]
            if not isinstance(env, dict) or set(env) != {"identity", "record"}:
                p.append(f"the {k} record for save {i} is not an envelope")
                continue
            if env["identity"] != self._identity(k, i, seal, prev):
                p.append(f"the {k} record for save {i} is another run's, dump's, configuration's or history's")
            rec = env["record"]
            if not isinstance(rec, dict):
                p.append(f"the {k} record for save {i} is not a mapping")
                continue
            want = set(self.products(path)) if self.products is not None else set()
            missing = sorted(want - set(rec))
            if missing:
                p.append(f"the {k} record for save {i} lacks {missing[:3]}")
            if self.product_check is not None:
                p += [f"{k}, save {i}: {q}" for q in self.product_check(path, rec)]
        if p:
            return p
        a, b = envs["reducer"]["record"], envs["reference"]["record"]
        for x, y, how in ((a, b, "reducer against reference"), (b, a, "reference against reducer")):
            c = compare_records(x, y, tolerances=self.tolerances)
            if not c.agree:
                p.append(f"save {i}: {how} disagree")
        return p

    def run(self, i, path, seal, prev):
        """Make, commit and check save i's pair; returns the pair entry {i, seal, reducer,
        reference} (the two records' SHA-256). prev: the pair entry of save i - 1, or None for
        save 0. Raises PairFailed, leaving whatever was written for recover() or set_aside()."""
        if (i == 0) != (prev is None) or (prev is not None and prev.get("i") != i - 1):
            raise PairFailed(f"save {i} is processed after the pair of save {i - 1} only")
        snap = self.read(path)
        prev_recs = {k: None for k in PASSES}
        if prev is not None:
            for k in PASSES:
                env = self.stores[k].read(name(i - 1))
                if digest_of(env) != prev[k]:
                    raise PairFailed(f"the {k} record of save {i - 1} is not the journaled one")
                prev_recs[k] = env["record"]
        envs = {}
        for k in PASSES:
            rec = self.passes[k](snap, prev_recs[k])
            if not isinstance(rec, dict):
                raise PairFailed(f"the {k} pass returned no record for save {i}")
            envs[k] = {"identity": self._identity(k, i, seal, prev), "record": rec}
        bad = self._problems(i, path, seal, prev, envs)
        if bad:
            raise PairFailed("; ".join(bad))
        for k in PASSES:
            st = self.stores[k]
            try:
                st.commit(name(i), envs[k])
            except Divergence as e:
                raise PairFailed(f"the {k} record for save {i} differs from the stored one; both kept") from e
            except ReadBackMismatch as e:
                raise PairFailed(f"the {k} record for save {i} did not read back to its hash") from e
            _fsync_dir(st.root)
        entry = {"i": i, "seal": seal, **{k: digest_of(envs[k]) for k in PASSES}}
        bad = self.check(entry, path, prev)
        if bad:
            raise PairFailed("; ".join(bad))
        return entry

    def check(self, entry, path, prev):
        """Problems with a journaled pair now: both records present, each matching its hash
        file and the journaled digest, bound to this run, dump, configuration and history,
        covering the dump's products, and agreeing both ways. An agreed flag is never enough."""
        i = entry.get("i")
        envs, p = {}, []
        for k in PASSES:
            st = self.stores[k]
            if not st.verify(name(i)):
                p.append(f"the {k} record for save {i} is missing or does not match its hash")
                continue
            env = st.read(name(i))
            if digest_of(env) != entry.get(k):
                p.append(f"the {k} record for save {i} is not the journaled one")
                continue
            envs[k] = env
        if p:
            return p
        return self._problems(i, path, entry.get("seal"), prev, envs)

    def set_aside(self, i, tag):
        """Move whatever records save i has to evidence (the first pair before the retry, or a
        damaged one before a replay); nothing is deleted."""
        moved = []
        for k in PASSES:
            st = self.stores[k]
            for ext in (".json", ".sha256", ".tmp"):
                src = os.path.join(st.root, name(i) + ext)
                if os.path.exists(src):
                    dst = os.path.join(st.root, "evidence", f"{name(i)}.{tag}{ext}")
                    n = 1
                    while os.path.exists(dst):
                        n += 1
                        dst = os.path.join(st.root, "evidence", f"{name(i)}.{tag}-{n}{ext}")
                    shutil.move(src, dst)
                    moved.append(os.path.relpath(dst, self.root))
            _fsync_dir(st.root)
            _fsync_dir(os.path.join(st.root, "evidence"))
        return moved

    def recover(self):
        """Interrupted commits from an earlier process: moved to evidence by the stores; the
        names whose pairs must be made again."""
        redo = set()
        for st in self.stores.values():
            redo |= st.recover()
            _fsync_dir(st.root)
            _fsync_dir(os.path.join(st.root, "evidence"))
        return redo
