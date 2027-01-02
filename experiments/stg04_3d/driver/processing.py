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
import json

from experiments.stg04_3d.driver.store import Divergence, ReadBackMismatch, RecordStore, _canon, decode, encode, unique

PASSES = ("reducer", "reference")
_write, _link = os.write, os.link           # indirections for tests (a short write, a failed link)


_HEX = set("0123456789abcdef")


def _sha_ok(x):
    return isinstance(x, str) and len(x) == 64 and set(x) <= _HEX


_MANIFEST_FIELDS = frozenset({"save", "try", "seal", "prev", "products", "candidates", "complete"})


def manifest_problems(m):
    """Why a decoded manifest is not of the exact shape publish reads. Total: any input, however
    malformed (mixed-type keys, unhashable or odd values), gives a list of problems and never
    raises (Dots, Dec 26 17:13 UTC)."""
    try:
        return _manifest_problems(m)
    except Exception as e:                     # a schema failure is a refusal, not an escape
        return [f"malformed manifest ({type(e).__name__})"]


def _manifest_problems(m):
    if not isinstance(m, dict) or not all(isinstance(k, str) for k in m):
        return ["fields not a mapping of names"]
    if set(m) != _MANIFEST_FIELDS:
        return [f"fields {sorted(m)}"]
    p = []
    if not (isinstance(m["save"], int) and not isinstance(m["save"], bool) and m["save"] >= 0):
        p.append("save")
    # the seal is compared with the journaled one by publish; here only its form
    if not isinstance(m["try"], str) or not (isinstance(m["seal"], str) and len(m["seal"]) == 64) \
            or m["complete"] is not True:
        p.append("try, seal or completion")
    pv = m["prev"]
    if pv is not None and not (isinstance(pv, dict) and set(pv) == set(PASSES) and all(_sha_ok(pv[k]) for k in PASSES)):
        p.append("predecessors")
    c = m["candidates"]
    if not (isinstance(c, dict) and set(c) == set(PASSES)
            and all(isinstance(c[k], dict) and set(c[k]) == {"path", "sha256"} and isinstance(c[k]["path"], str)
                    and _sha_ok(c[k]["sha256"]) for k in PASSES)):
        p.append("candidates")
    try:
        inv = decode(m["products"])               # journaled in store.encode's lossless form
    except (TypeError, ValueError, AttributeError, KeyError):
        inv = None
    if not (isinstance(inv, dict) and set(inv) == {"keys", "contract"} and isinstance(inv["keys"], list)
            and (inv["contract"] is None or isinstance(inv["contract"], dict))):
        p.append("inventory")
    return p


class PairFailed(RuntimeError):
    """The pair for a save could not be made, committed or agreed."""


class SourceChanged(PairFailed):
    """The save's dump no longer matches its seal: nothing is read, and the run stops."""


class EvidenceIncomplete(PairFailed):
    """A candidate's retained copy is not its complete bytes: the try cannot count."""


class PredecessorChanged(PairFailed):
    """The record of the save before no longer authenticates: the runner re-checks its prefix."""


def name(i):
    return f"save{i:04d}"


def _fsync_dir(d):
    fd = os.open(d, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _sha_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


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
        self._last_inventory = None
        self.attempts = os.path.join(root, "attempts")
        os.makedirs(self.attempts, exist_ok=True)
        for d in [root, self.attempts] + [s.root for s in self.stores.values()]:
            _fsync_dir(d)

    def _keep(self, i, attempt, what, obj):
        """A durable copy of one candidate record or of the comparison for this save's try,
        before it is judged (Dots, Dec 26 09:57 and 10:19 UTC): one directory per journaled try
        key, which is never reused, and every file created exclusively, so nothing an earlier
        try or a cut left (a temporary included) is ever overwritten."""
        d = os.path.join(self.attempts, attempt)
        if not os.path.isdir(d):
            os.makedirs(d)
            _fsync_dir(self.attempts)
        dst = os.path.join(d, what + ".json")
        tmp = dst + ".tmp"
        if os.path.lexists(dst) or os.path.lexists(tmp):
            raise PairFailed(f"the try {attempt} already holds {what}: a try key is never reused")
        data = _canon(obj).encode()
        want = hashlib.sha256(data).hexdigest()
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o444)
        try:
            left = memoryview(data)
            while left:                                # a short write is continued, never ignored
                n = _write(fd, left)
                if n <= 0:
                    raise OSError(f"no progress writing {what}")
                left = left[n:]
            os.fsync(fd)
        finally:
            os.close(fd)
        if _sha_file(tmp) != want:
            raise EvidenceIncomplete(f"{what}'s temporary is not the complete candidate")
        self._cut(what)
        _link(tmp, dst)                            # no-clobber publication, then the temporary goes
        os.unlink(tmp)
        _fsync_dir(d)
        if _sha_file(dst) != want:
            raise EvidenceIncomplete(f"{what}'s published copy is not the complete candidate")
        return {"path": os.path.relpath(dst, self.root), "sha256": want}

    def _cut(self, what):
        """A test hook: a death after a candidate's temporary is written."""

    def _identity(self, k, i, seal, prev, products_enc):
        return {"run_sha256": self.run_digest, "save": i, "seal_sha256": seal, "pass": k,
                "config_sha256": self.config_digest[k], "prev_record_sha256": None if prev is None else prev[k],
                "products_sha256": hashlib.sha256(json.dumps(products_enc, sort_keys=True).encode()).hexdigest()}

    def _inventory(self, path, snap):
        """The products the dump calls for, from its snapshot (Dots, Dec 26 12:12 UTC, item 3), in
        a lossless journal form: tuple keys stay tuples through JSON (store.encode)."""
        want = self.products(path, snap) if self.products is not None else set()
        contract = self.products.contract(path, snap) if hasattr(self.products, "contract") else None
        return encode({"keys": sorted(want, key=repr), "contract": contract})

    def _problems(self, i, path, seal, prev, envs, products_enc):
        p = []
        inv = decode(products_enc)
        want = {tuple(x) if isinstance(x, list) else x for x in inv["keys"]}
        contract = inv.get("contract")
        for k in PASSES:
            env = envs[k]
            if not isinstance(env, dict) or set(env) != {"identity", "record"}:
                p.append(f"the {k} record for save {i} is not an envelope")
                continue
            if env["identity"] != self._identity(k, i, seal, prev, products_enc):
                p.append(f"the {k} record for save {i} is another run's, dump's, configuration's or history's")
            rec = env["record"]
            if not isinstance(rec, dict):
                p.append(f"the {k} record for save {i} is not a mapping")
                continue
            missing = sorted(want - set(rec), key=repr)
            if missing:
                p.append(f"the {k} record for save {i} lacks {missing[:3]}")
            # a census kind is exact: no key of that kind beyond the native census either
            # (Dots, Dec 26 12:33 UTC, item 3), so an absence matches the native fields, zero included
            exact = getattr(self.products, "exact_kinds", ())
            extra = sorted((x for x in rec if isinstance(x, tuple) and x and x[0] in exact and x not in want), key=repr)
            if extra:
                p.append(f"the {k} record for save {i} has {extra[:3]}, which the native census does not")
            rp = getattr(self.products, "record_problems", None)
            if rp is not None:
                p += [f"the {k} record for save {i}: {q}" for q in rp(rec, want, contract)]
            if self.product_check is not None and os.path.exists(path):
                p += [f"{k}, save {i}: {q}" for q in self.product_check(path, rec)]
        if p:
            return p
        a, b = envs["reducer"]["record"], envs["reference"]["record"]
        for x, y, how in ((a, b, "reducer against reference"), (b, a, "reference against reducer")):
            c = compare_records(x, y, tolerances=self.tolerances)
            if not c.agree:
                p.append(f"save {i}: {how} disagree")
        return p

    def run(self, i, path, seal, prev, attempt="first", authenticate=None, fence=None):
        """Make, commit and check save i's pair; returns the pair entry {i, seal, reducer,
        reference} (the SHA-256 of each committed record's bytes). prev: the pair entry of save
        i - 1, or None for save 0. authenticate() -> problems: the dump's live files against its
        seal, checked before either pass reads it. Each candidate record and the verdict are kept
        under attempts/ first. Raises PairFailed. fence() -> None or raises: the caller's bound,
        checked before any work and at each of publish's acceptance points."""
        if fence is not None:
            fence()
        manifest = self.make(i, path, seal, prev, attempt=attempt, authenticate=authenticate)
        return self.publish(i, path, seal, prev, attempt, authenticate=authenticate, manifest=manifest,
                            fence=fence)

    # -- the worker's part: candidates only (Dots, Dec 26 16:12 UTC, item (d)) ----------------
    def make(self, i, path, seal, prev, attempt, authenticate=None):
        """Make save i's two candidates and write ONLY attempt-scoped files: each candidate, the
        diagnostic comparison, and last a completion manifest binding the save, the try, the seal,
        the predecessor digests, the product inventory and each candidate's path and SHA-256. It
        never writes either canonical store. Returns the manifest; raises PairFailed (and kin)
        after keeping what it made."""
        if (i == 0) != (prev is None) or (prev is not None and prev.get("i") != i - 1):
            raise PairFailed(f"save {i} is processed after the pair of save {i - 1} only")
        if authenticate is None:
            raise PairFailed("a dump is read only after its live files are checked against its seal")
        bad = authenticate()
        if bad:
            raise SourceChanged(f"save {i}'s dump no longer matches its seal: " + "; ".join(bad))
        snap = self.read(path)
        products_enc = self._inventory(path, snap)
        self._last_inventory = products_enc
        prev_recs = {k: None for k in PASSES}
        if prev is not None:
            for k in PASSES:
                env = self._stored(k, i - 1)          # its exact bytes, as on reload
                if env is None or digest_of(env) != prev[k]:
                    raise PredecessorChanged(f"the {k} record of save {i - 1} does not authenticate")
                prev_recs[k] = env["record"]
        envs, kept = {}, {}
        try:
            for k in PASSES:
                rec = self.passes[k](snap, prev_recs[k])
                if not isinstance(rec, dict):
                    raise PairFailed(f"the {k} pass returned no record for save {i}")
                envs[k] = {"identity": self._identity(k, i, seal, prev, products_enc), "record": rec}
                kept[k] = {"path": None, "sha256": digest_of(envs[k]), "retained": "not published"}
                kept[k] = dict(self._keep(i, attempt, k, envs[k]), retained="complete")   # a partial result too
            bad = self._problems(i, path, seal, prev, envs, products_enc)
        except Exception as e:
            self._keep(i, attempt, "comparison", self._comparison(i, attempt, kept, [str(e) or type(e).__name__]))
            raise
        self._keep(i, attempt, "comparison", self._comparison(i, attempt, kept, bad))
        if bad:
            raise PairFailed("; ".join(bad))
        manifest = {"save": i, "try": attempt, "seal": seal,
                    "prev": None if prev is None else {k: prev[k] for k in PASSES},
                    "products": products_enc, "candidates": {k: {"path": kept[k]["path"], "sha256": kept[k]["sha256"]}
                                                             for k in PASSES}, "complete": True}
        self._keep(i, attempt, "manifest", manifest)
        return manifest

    # -- the parent's part: authenticate, compare, commit, check, publish ----------------------
    def _manifest(self, i, attempt):
        if not isinstance(attempt, str) or os.sep in attempt or attempt in ("", ".", ".."):
            return None
        # every parse and schema failure stays inside this boundary and reads as "no manifest"
        # (Dots, Dec 26 16:49 UTC item 2; 17:13 UTC: mixed-type keys once escaped as TypeError)
        try:
            with open(os.path.join(self.attempts, attempt, "manifest.json"), "rb") as f:
                raw = f.read()
            m = decode(json.loads(raw))
            if manifest_problems(m) or _canon(m).encode() != raw:
                return None
        except Exception:
            return None
        return m

    def predecessor_problems(self, i, prev):
        """Whether save i - 1's stored pair still authenticates against the journaled entry."""
        if prev is None:
            return []
        out = []
        for k in PASSES:
            env = self._stored(k, i - 1)
            if env is None or digest_of(env) != prev[k]:
                out.append(f"the {k} record of save {i - 1} does not authenticate")
        return out

    def publish(self, i, path, seal, prev, attempt, authenticate=None, manifest=None, fence=None):
        """Commit save i's pair from a try's completion manifest, in the parent only: the manifest
        is the try's own, canonical, for this save, seal and predecessors, and complete; each
        candidate's bytes hash to it; the live dump is authenticated against its seal again; the
        predecessors' stored records still authenticate; the inventory and both-way comparison
        are made again here (the worker's verdict is diagnostic only); then both stores are
        committed and the entry is checked. Raises PairFailed (and kin)."""
        m = self._manifest(i, attempt)
        if m is None or (manifest is not None and m != manifest):
            raise PairFailed(f"try {attempt} of save {i} has no complete, canonical manifest of its own")
        if m.get("save") != i or m.get("try") != attempt or m.get("seal") != seal or m.get("complete") is not True:
            raise PairFailed(f"try {attempt}'s manifest is not for save {i}, this try and its seal")
        want_prev = None if prev is None else {k: prev[k] for k in PASSES}
        if m.get("prev") != want_prev:
            raise PredecessorChanged(f"try {attempt}'s manifest was made on other predecessor records")
        if authenticate is None:
            raise PairFailed("a pair is published only after its dump is checked against its seal")
        bad = authenticate()
        if bad:
            raise SourceChanged(f"save {i}'s dump no longer matches its seal: " + "; ".join(bad))
        if prev is not None:
            for k in PASSES:
                env = self._stored(k, i - 1)
                if env is None or digest_of(env) != prev[k]:
                    raise PredecessorChanged(f"the {k} record of save {i - 1} does not authenticate")
        envs = {}
        cands = m.get("candidates") or {}
        for k in PASSES:
            c = cands.get(k) or {}
            want = os.path.relpath(os.path.join(self.attempts, attempt, k + ".json"), self.root)
            if c.get("path") != want:
                raise PairFailed(f"try {attempt}'s {k} candidate is not its own")
            try:
                with open(os.path.join(self.root, want), "rb") as f:
                    raw = f.read()
                env = decode(json.loads(raw))
            except (OSError, ValueError, TypeError) as e:
                raise PairFailed(f"try {attempt}'s {k} candidate does not read") from e
            if hashlib.sha256(raw).hexdigest() != c.get("sha256") or digest_of(env) != c.get("sha256"):
                raise PairFailed(f"try {attempt}'s {k} candidate is not the one its manifest names")
            envs[k] = env
        # the inventory and contract the dump calls for, made here from the authenticated dump
        # itself, never taken from the worker (Dots, Dec 26 16:49 UTC, item 1)
        products_enc = self._inventory(path, self.read(path))
        if m.get("products") != products_enc:
            raise PairFailed(f"try {attempt}'s manifest lists another inventory or contract than save {i}'s dump")
        bad = self._problems(i, path, seal, prev, envs, products_enc)
        if bad:
            raise PairFailed("; ".join(bad))
        if fence is not None:
            fence()                            # no acceptance past the try's absolute deadline
        for k in PASSES:
            st = self.stores[k]
            try:
                st.commit(name(i), envs[k])
            except Divergence as e:
                raise PairFailed(f"the {k} record for save {i} differs from the stored one; both kept") from e
            except ReadBackMismatch as e:
                raise PairFailed(f"the {k} record for save {i} did not read back to its hash") from e
            _fsync_dir(st.root)
            if fence is not None:
                fence()                        # each commit is inside the deadline, or the try fails
        entry = {"i": i, "seal": seal, **{k: digest_of(envs[k]) for k in PASSES}, "products": products_enc}
        bad = self.check(entry, path, prev)
        if bad:
            raise PairFailed("; ".join(bad))
        if fence is not None:
            fence()
        return entry

    def check(self, entry, path, prev):
        """Problems with a journaled pair now: both records present, each matching its hash
        file and the journaled digest, bound to this run, dump, configuration and history,
        covering the dump's products, and agreeing both ways. An agreed flag is never enough."""
        i = entry.get("i")
        envs, p = {}, []
        for k in PASSES:
            env = self._stored(k, i)
            if env is None:
                p.append(f"the {k} record for save {i} is missing, not canonical or does not match its hash")
                continue
            if digest_of(env) != entry.get(k):
                p.append(f"the {k} record for save {i} is not the journaled one")
                continue
            envs[k] = env
        if p:
            return p
        enc = entry.get("products")
        try:
            inv = decode(enc)
            ok = isinstance(inv, dict) and isinstance(inv.get("keys"), list) and set(inv) == {"keys", "contract"}
        except (TypeError, ValueError, AttributeError):
            ok = False
        if not ok:
            return [f"the pair entry for save {i} does not list its products and contract losslessly"]
        # the inventory is bound into both records' identity, so it cannot change apart from them
        return self._problems(i, path, entry.get("seal"), prev, envs, enc)

    def _comparison(self, i, attempt, kept, bad):
        """The pre-commit judgement of one try: each candidate it made, with the path and the
        SHA-256 of the copy actually retained, or "not published" where no complete copy exists
        (its digest is then the candidate's, for reference only); and whether they agreed. Whether
        the pair was committed and counted is the runner's journal's to say."""
        return {"save": i, "try": attempt, "agree_before_commit": not bad, "why": "; ".join(bad),
                "candidates": {k: dict(v) for k, v in kept.items()}, "products": self._last_inventory}

    def _stored(self, k, i):
        """The stored record when its file's bytes are the canonical form of what they hold and
        hash to the sidecar, so the journaled digest is the hash of those very bytes; else None."""
        st = self.stores[k]
        fin, sha = os.path.join(st.root, name(i) + ".json"), os.path.join(st.root, name(i) + ".sha256")
        try:
            with open(fin, "rb") as f:
                raw = f.read()
            with open(sha) as f:
                side = f.read().strip()
            env = decode(json.loads(raw))
        except (OSError, ValueError, TypeError):
            return None
        if hashlib.sha256(raw).hexdigest() != side or _canon(env).encode() != raw:
            return None
        return env

    def adopt(self, i, path, seal, prev, key, authenticate=None, fence=None):
        """After a death between a pair's commit and its journal entry: the stored pair is that
        try's result (nothing is recomputed) only when it is exactly what the journaled try made
        (Dots, Dec 26 12:33 UTC, item 4): that try's own comparison is present, canonical, names
        this save and this try, agreed before the commit, and lists for each pass a complete
        retained candidate whose bytes hash to its digest and to the stored record's; and the
        stored pair then holds as check() requires. Any other try's evidence is never consulted."""
        envs = {k: self._stored(k, i) for k in PASSES}
        if all(v is None for v in envs.values()) and authenticate is not None and self._manifest(i, key):
            # the worker finished and the parent died before it published: only the parent's
            # path publishes it, with every check made again (Dots, Dec 26 16:12 UTC, item (d))
            # a changed source or predecessor keeps its own meaning (raised); any other refusal,
            # a malformed candidate included, leaves the try interrupted
            try:
                return self.publish(i, path, seal, prev, key, authenticate=authenticate, fence=fence)
            except (SourceChanged, PredecessorChanged):
                raise
            except (PairFailed, OSError, ValueError, TypeError, AttributeError, KeyError):
                return None
        if any(v is None for v in envs.values()):
            return None
        cmp = self._try_evidence(i, key, {k: digest_of(v) for k, v in envs.items()})
        if cmp is None:
            return None
        entry = {"i": i, "seal": seal, **{k: digest_of(v) for k, v in envs.items()}, "products": cmp["products"]}
        return None if self.check(entry, path, prev) else entry

    def _try_evidence(self, i, key, stored):
        if not isinstance(key, str) or os.sep in key or key in ("", ".", ".."):
            return None
        d = os.path.join(self.attempts, key)
        try:
            with open(os.path.join(d, "comparison.json"), "rb") as f:
                raw = f.read()
            cmp = decode(json.loads(raw))
        except (OSError, ValueError, TypeError):
            return None
        if not isinstance(cmp, dict) or _canon(cmp).encode() != raw:
            return None
        if cmp.get("save") != i or cmp.get("try") != key or cmp.get("agree_before_commit") is not True:
            return None
        if not isinstance(cmp.get("products"), dict):
            return None
        cands = cmp.get("candidates")
        if not isinstance(cands, dict) or set(cands) != set(PASSES):
            return None
        for k in PASSES:
            c = cands[k]
            if not isinstance(c, dict) or c.get("retained") != "complete" or c.get("sha256") != stored[k]:
                return None
            want = os.path.relpath(os.path.join(d, k + ".json"), self.root)
            if c.get("path") != want:
                return None
            try:
                if _sha_file(os.path.join(self.root, want)) != stored[k]:
                    return None
            except OSError:
                return None
        return cmp

    def set_aside(self, i, tag):
        """Move whatever records save i has to evidence (the first pair before the retry, or a
        damaged one before a replay); nothing is deleted."""
        moved = []
        for k in PASSES:
            st = self.stores[k]
            for ext in (".json", ".sha256", ".tmp"):
                src = os.path.join(st.root, name(i) + ext)
                if os.path.exists(src):
                    dst = unique(os.path.join(st.root, "evidence", f"{name(i)}.{tag}{ext}"))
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
