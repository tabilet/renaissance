"""Overlap step 2b-1: the gated analysis worker and the parent's use of it (Dots' review of
Dec 27 04:13 UTC).

The worker program (`python -m experiments.stg04_3d.driver.analysis_worker <spec>`) does its
scientific work only after `worker.gate()` has returned, the first thing it does. It then checks
the spec against its own record: the same key, save, nonce and binding (the try's start, its run,
the dump's path and seal, the predecessor digests), and the spec's own fields equal to that
binding. It builds the pair processor from the spec's factory and runs only `make`, for exactly
that save, try, seal and predecessors. It writes only the try's attempt-scoped files (step 1) and
never publishes. Exit codes: OK 0; FAILED 1 (make failed); BROKEN 2 (a spec, record or factory it
cannot use, before any make); SOURCE 3 (make found the dump changed); PREDECESSOR 4 (make found a
predecessor record changed). A typed code is the worker's claim only: the parent checks it again
itself before it acts on it.

`WorkerAnalysis` is the parent's side, used by the segment-2 runner in place of the in-process
`PairProcessor.run` when `analysis` is set. A run with a worker has a budget and a keyed durable
ledger; there is no budgetless worker mode.

- One absolute deadline per try, from the try's own start: the record's (min(24 h, budget left
  then)). The worker must finish by the work deadline, that deadline less a reserve kept for
  cleanup and the parent's checks (RESERVE_FRACTION of the allowance, at most RESERVE_MAX_S); it
  is reaped there. Its exit is observed without being consumed (waitid with WNOWAIT), and an exit
  first seen at or past the work deadline is late, whatever its code. The parent's publication is
  fenced: nothing is committed at or past the absolute deadline.
- The verdict (exit code, timed out, late, stray descendants, the outcome) is written by the
  parent, flushed, before the record is reconciled and before anything is published or counted,
  under worker-verdicts/<key>.json with the record's nonce and deadline. Only an "ok" verdict
  makes a try's result eligible: a restart adopts nothing without one, and a typed verdict is
  re-checked by the parent (a changed source is terminal, a changed predecessor is replayed, an
  unconfirmed claim is a miss).
- The leader is waited for only by its own Popen, after its group's other members are resolved
  (the owner's anchored rule, 2a). Live descendants left after the leader exits break the
  worker's contract: they are reaped and the verdict is not eligible.
- `clear(try_of)` before any launch, adoption, release or success: an open record must reconcile
  (nothing of it can run) and be bound to the journaled try of its own key (save, start, run and
  seal). Its debit is the runner's, under the try's key, made once for the whole try (worker,
  parent checks, publication or recovery), so `clear` debits nothing. A record whose try already
  has an outcome (it was charged) is settled and closed; one whose try is still open stays until
  the runner settles that try. Anything else pauses.
- `release(key)` after the runner has charged the try under `key`: settle and close the record.

In 2b-1 the parent waits for the worker; 2b-2 runs it beside the next Enzo chunk.

Written here, run only on yixin after Peter approves the sheet that uses it."""
import hashlib
import importlib
import json
import os
import sys
import time

from experiments.stg04_3d.driver import worker as w

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
BODY_FIELDS = {"key", "save", "path", "seal", "prev", "t0", "run", "factory", "factory_args", "ledger"}
SPEC_FIELDS = BODY_FIELDS | {"nonce", "bind"}
BIND_FIELDS = {"t0", "run", "path", "seal", "prev", "spec", "margin", "ledger"}
# "ledger": on the run's version-3 ledger, the try's interval as the journal holds it, exactly
# ({owner, deadline, anchor}: its owner, its fixed deadline, the ledger's clock anchor), bound into
# the spec and so into the verdict, receipt and seal chain; None for a runner off that ledger.
OK, FAILED, BROKEN, SOURCE, PREDECESSOR = 0, 1, 2, 3, 4
OUTCOMES = {OK: "ok", FAILED: "failed", BROKEN: "broken", SOURCE: "source", PREDECESSOR: "predecessor"}
class NotLaunched(Exception):
    """The try was journaled but its worker was never begun (no time was left at the start), or
    was refused before any process was asked for (the reserve, the spawn's own refusal, or the
    ledger's admission): not a miss of the check rule (W2b-2; Dots, Dec 30 23:36 UTC, item 1)."""


class WorkerPaused(Exception):
    """A typed controller pause after the worker was spawned (the ledger, the clock or the run's
    identity refused): its ownership was resolved from its record, and its outcome is unknown, so
    it is neither a launch that never happened nor a scientific miss (Dots, 00:28 UTC, item 2)."""


RESERVE_FRACTION = 0.25
RESERVE_MAX_S = 3600.0
VERDICT_FIELDS = {"key", "nonce", "deadline", "spec", "exit", "timed_out", "late", "stray", "outcome"}
RECEIPT_FIELDS = {"key", "nonce", "deadline", "spec", "reducer", "reference", "completed"}
SEAL_FIELDS = {"key", "nonce", "deadline", "margin", "receipt", "checked"}
EXIT_OF = {"ok": OK, "failed": FAILED, "broken": BROKEN, "source": SOURCE, "predecessor": PREDECESSOR}


def spec_digest(body):
    """The SHA-256 of a spec's body (every input of the try, and the factory and its arguments)."""
    import hashlib
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _finite(x):
    import math
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _hex64(x):
    return isinstance(x, str) and len(x) == 64 and set(x) <= set("0123456789abcdef")


def verdict_problems(v):
    """Whether a verdict is whole, of exact types, and its outcome agrees with its exit and
    flags. Never raises."""
    try:
        if not isinstance(v, dict) or set(v) != VERDICT_FIELDS:
            return ["fields"]
        p = []
        if not (isinstance(v["key"], str) and isinstance(v["nonce"], str) and _hex64(v["spec"])):
            p.append("identity")
        if not _finite(v["deadline"]):
            p.append("deadline")
        flags = (v["timed_out"], v["late"], v["stray"])
        if not all(isinstance(f, bool) for f in flags) or sum(flags) > 1:
            p.append("flags")
        o, code = v["outcome"], v["exit"]
        if not (code is None or _int(code)):
            p.append("exit")
        elif o in EXIT_OF:
            if code != EXIT_OF[o] or any(flags):
                p.append("outcome")
        elif o in ("timeout", "late", "stray"):
            if not v[{"timeout": "timed_out", "late": "late", "stray": "stray"}[o]]:
                p.append("outcome")
        elif o in ("unknown", "refused", "paused"):
            if any(flags) or code is not None and o == "refused" or code in EXIT_OF.values():
                p.append("outcome")
        else:
            p.append("outcome")
        return p
    except Exception:
        return ["malformed"]


def receipt_problems(r, rec, margin_s):
    """Whether an acceptance receipt is whole, of exact types, for its record, and stamped inside
    the try's interval before the acceptance boundary (the deadline less the margin). Never
    raises."""
    try:
        if not isinstance(r, dict) or set(r) != RECEIPT_FIELDS:
            return ["fields"]
        if not (r["key"] == rec["key"] and r["nonce"] == rec["nonce"] and r["deadline"] == rec["deadline"]
                and r["spec"] == rec["bind"].get("spec")):
            return ["not this record's"]
        if not (_hex64(r["reducer"]) and _hex64(r["reference"])):
            return ["digests"]
        c = r["completed"]
        if not (_finite(c) and rec["started"] <= c < rec["deadline"] - margin_s):
            return ["completion time"]
        return []
    except Exception:
        return ["malformed"]


def _no_clobber(path, obj):
    """Write once: an identical replay is accepted, a different one refuses."""
    body = json.dumps(obj, sort_keys=True, indent=1)
    if os.path.exists(path):
        with open(path) as f:
            if f.read() != body:
                raise RuntimeError(f"a different {os.path.basename(path)} already exists")
    else:
        tmp = path + ".new"
        with open(tmp, "w") as f:
            f.write(body)
            f.flush()
            os.fsync(f.fileno())
        try:
            os.link(tmp, path)
        finally:
            os.remove(tmp)
    w._fsync_dir(os.path.dirname(path))


def _spec_problems(spec):
    if not isinstance(spec, dict) or set(spec) != SPEC_FIELDS:
        return ["fields"]
    p = []
    m = w._KEY.match(spec["key"]) if isinstance(spec["key"], str) else None
    if m is None or not isinstance(spec["save"], int) or spec["save"] != int(m.group(1)):
        p.append("key or save")
    if not (isinstance(spec["path"], str) and isinstance(spec["seal"], str) and isinstance(spec["nonce"], str)):
        p.append("path, seal or nonce")
    body = {k: spec[k] for k in BODY_FIELDS}
    if not (isinstance(spec["bind"], dict) and set(spec["bind"]) == BIND_FIELDS
            and all(spec["bind"][k] == spec[k] for k in ("path", "seal", "prev", "t0", "run", "ledger"))
            and spec["bind"]["spec"] == spec_digest(body)):
        p.append("binding")
    if not (isinstance(spec["factory"], str) and spec["factory"].count(":") == 1
            and isinstance(spec["factory_args"], dict)):
        p.append("factory")
    return p


def main(argv):
    w.gate()                                   # no work at all before this returns
    try:
        with open(argv[1]) as f:
            spec = json.load(f)
        if _spec_problems(spec):
            return BROKEN
        with open(os.environ[w.RECORD_ENV]) as f:
            rec = json.load(f)
        if w.record_problems(rec) or any(rec.get(k) != spec[k] for k in ("key", "save", "nonce", "bind")):
            return BROKEN                      # the spec is not this record's try
        led = spec["ledger"]
        if led is not None and (led.get("deadline") != rec["deadline"] or led.get("anchor") != rec["anchor"]):
            return BROKEN                      # nor of its ledger interval
        mod, fn = spec["factory"].split(":")
        proc, authenticate = getattr(importlib.import_module(mod), fn)(**spec["factory_args"])
        from experiments.stg04_3d.driver import processing as pr
    except Exception:
        return BROKEN
    try:
        proc.make(spec["save"], spec["path"], spec["seal"], spec["prev"], attempt=spec["key"],
                  authenticate=authenticate)
    except pr.SourceChanged:
        return SOURCE
    except pr.PredecessorChanged:
        return PREDECESSOR
    except Exception:                          # the try's own failure; its files stay as evidence
        return FAILED
    return OK


def _atomic_json(path, obj):
    w._atomic_json(path, obj)


def _exited(pid):
    """(code, status) once the child has exited, without waiting for it; None while it runs."""
    try:
        r = os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
    except ChildProcessError:
        return ("gone", None)
    if r is None or r.si_pid == 0:
        return None
    return (r.si_code, r.si_status)


class WorkerAnalysis:
    def __init__(self, processor, owner, factory, factory_args, remaining_s, clock=time.time,
                 poll_s=0.2, sleep=time.sleep, python=sys.executable, cwd=REPO, hook=None,
                 monotonic=time.monotonic):
        if remaining_s is None:
            raise ValueError("a worker runs only on a run's budget")
        self.processor, self.owner = processor, owner
        self.factory, self.factory_args = factory, dict(factory_args)
        self.remaining_s, self.clock, self.poll_s, self.sleep = remaining_s, clock, poll_s, sleep
        self.python, self.cwd, self.monotonic = python, cwd, monotonic
        self.hook = hook or (lambda point: None)
        self.specs = os.path.join(owner.root, "worker-specs")
        self.verdicts = os.path.join(owner.root, "worker-verdicts")

    def _pause(self, why):
        from experiments.stg04_3d.driver import chain
        raise chain.StopRun(why)

    # -- the try's inputs ----------------------------------------------------------------------
    def body(self, key, i, path, seal, prev, t0, run, ledger=None):
        return {"key": key, "save": i, "path": path, "seal": seal, "prev": prev, "t0": t0, "run": run,
                "factory": self.factory, "factory_args": self.factory_args,
                "ledger": None if ledger is None else dict(ledger)}

    def reserve_s(self, allowance_s):
        """Kept inside the absolute deadline for cleanup and the parent's checks: at least three
        grace periods, else a quarter of the allowance, at most an hour."""
        return max(3 * self.owner.grace_s, min(RESERVE_MAX_S, RESERVE_FRACTION * max(0.0, allowance_s)))

    def margin_for(self, allowance_s):
        return min(self.owner.grace_s, self.reserve_s(allowance_s) / 3)

    def margin_s(self, rec):
        """The acceptance boundary is the deadline less this: a receipt must be stamped before it.
        Fixed in the record's binding when the try begins, so no later setting moves it."""
        return rec["bind"]["margin"]

    def can_start(self, left_s):
        allowance = min(w.DAY_S, left_s)
        return allowance > self.reserve_s(allowance)

    def binding_problems(self, rec, i, path, seal, prev, t0, run, ledger=None):
        """Whether a record (open or archived) is exactly this journaled try's: its save, start,
        run, path, seal, predecessors, its ledger interval (owner, fixed deadline and the ledger's
        clock anchor, each exactly the journal's and the record's own), and the digest of the
        spec the parent would write now."""
        try:
            b = rec["bind"]
            want = spec_digest(self.body(rec["key"], i, path, seal, prev, t0, run, ledger))
            ok = (rec["save"] == i and set(b) == BIND_FIELDS and rec["started"] == t0 and b["t0"] == t0
                  and b["run"] == run and b["seal"] == seal and b["path"] == path and b["prev"] == prev
                  and b["spec"] == want and _finite(b["margin"]) and b["ledger"] == ledger
                  and (ledger is None or (ledger.get("deadline") == rec["deadline"]
                                          and ledger.get("anchor") == rec["anchor"]))
                  and 0 < b["margin"] < rec["deadline"] - rec["started"])
            return [] if ok else [f"the worker record of {rec['key']} is not bound to its journaled try"]
        except Exception:
            return ["the worker record is malformed"]

    # -- the record, open or archived ----------------------------------------------------------
    def record_of(self, key):
        try:
            rec = self.owner.record()
        except (OSError, ValueError):
            return None
        if rec is not None and rec["key"] == key:
            return rec
        p = os.path.join(self.owner.root, "workers", str(key) + ".json")
        try:
            with open(p) as f:
                rec = json.load(f)
        except (OSError, ValueError):
            return None
        # an archived record is the try's only once settled (closed only after its outcome)
        return rec if (not w.record_problems(rec) and rec.get("key") == key
                       and rec.get("state") == "settled") else None

    def archived_of(self, key):
        """The try's archived record alone, settled and whole, or None; read-only (W2b-2 revise 2)."""
        p = os.path.join(self.owner.root, "workers", str(key) + ".json")
        try:
            with open(p) as f:
                rec = json.load(f)
        except (OSError, ValueError):
            return None
        return rec if (isinstance(rec, dict) and not w.record_problems(rec) and rec.get("key") == key
                       and rec.get("state") == "settled") else None

    def begun(self, key):
        """Whether anything of a worker was ever made for the try: its record, open or archived
        (whole or not), its spec, its verdict, receipt, seal or revocation. Only with none of them
        is a try "not launched"; anything else is decided from evidence, and fails closed."""
        if self.record_of(key) is not None:
            return True
        paths = [os.path.join(self.owner.root, "workers", str(key) + ".json"),
                 os.path.join(self.specs, str(key) + ".json")]
        paths += [os.path.join(self.verdicts, str(key) + ext)
                  for ext in (".json", ".accepted.json", ".sealed.json", ".late.json")]
        return any(os.path.lexists(p) for p in paths)

    # -- the verdict and the acceptance receipt ------------------------------------------------
    def verdict(self, key, rec=None):
        """The parent's verdict on the try's worker, authenticated against the try's own record:
        the same nonce, deadline and spec, and exact types that agree. None when there is none."""
        try:
            with open(os.path.join(self.verdicts, str(key) + ".json")) as f:
                v = json.load(f)
        except (OSError, ValueError):
            return None
        rec = rec or self.record_of(key)
        if rec is None or verdict_problems(v) or v["key"] != key or v["nonce"] != rec["nonce"] \
                or v["deadline"] != rec["deadline"] or v["spec"] != rec["bind"].get("spec"):
            return None
        return v

    def _write_verdict(self, key, rec, **kw):
        os.makedirs(self.verdicts, exist_ok=True)
        _no_clobber(os.path.join(self.verdicts, key + ".json"),
                    dict(kw, key=key, nonce=rec["nonce"], deadline=rec["deadline"], spec=rec["bind"]["spec"]))

    def receipt(self, key, entry=None, rec=None):
        """The acceptance receipt for the try, for its own record, with no revocation, and sealed:
        the seal names the receipt's exact bytes (their digest), the record's deadline and
        margin, and the check time, after the receipt was durable, before the deadline. Given an
        entry, it names that entry's two digests. None when any part is missing or wrong."""
        rec = rec or self.record_of(key)
        if rec is None or os.path.lexists(os.path.join(self.verdicts, str(key) + ".late.json")):
            return None
        try:
            with open(os.path.join(self.verdicts, str(key) + ".accepted.json"), "rb") as f:
                raw = f.read()
            r = json.loads(raw)
            if receipt_problems(r, rec, self.margin_s(rec)):
                return None
            with open(os.path.join(self.verdicts, str(key) + ".sealed.json")) as f:
                sealed = json.load(f)
            if not (isinstance(sealed, dict) and set(sealed) == SEAL_FIELDS and sealed["key"] == key
                    and sealed["nonce"] == rec["nonce"] and sealed["deadline"] == rec["deadline"]
                    and sealed["margin"] == self.margin_s(rec)
                    and sealed["receipt"] == hashlib.sha256(raw).hexdigest()
                    and _finite(sealed["checked"]) and r["completed"] <= sealed["checked"] < rec["deadline"]):
                return None
        except (OSError, ValueError, TypeError, KeyError):
            return None
        if entry is not None and (r["reducer"] != entry.get("reducer") or r["reference"] != entry.get("reference")):
            return None
        return r

    def _accept(self, key, rec, entry):
        """The try's acceptance, at one boundary (Dots, Dec 27 05:21 UTC, item 2). The try is
        complete when its receipt is durable and a clock read after that is before the deadline:
        the receipt is stamped before the deadline less the margin, written once, flushed and
        linked, then the clock is checked. Past the deadline a revocation is written and nothing
        is accepted. Otherwise the seal records that check (the receipt's digest, the deadline,
        the margin, the check time) and makes the acceptance final. The seal attests a completion
        already made; its own write is finalization, charged to the try with all its other time
        up to the durable outcome, and never decides acceptance, so a seal that is durable only
        after the deadline is accepted live and on replay alike, and a death before the seal
        leaves no acceptance."""
        from experiments.stg04_3d.driver import processing as pr
        stamp = self.clock()
        if not stamp < rec["deadline"] - self.margin_s(rec):
            raise pr.PairFailed("the try reached its acceptance boundary before its pair was accepted")
        rp = os.path.join(self.verdicts, key + ".accepted.json")
        _no_clobber(rp, {"key": key, "nonce": rec["nonce"], "deadline": rec["deadline"], "spec": rec["bind"]["spec"],
                         "reducer": entry["reducer"], "reference": entry["reference"], "completed": stamp})
        self.hook("receipt-written")
        checked = self.clock()
        if not checked < rec["deadline"]:
            _no_clobber(os.path.join(self.verdicts, key + ".late.json"), {"key": key, "nonce": rec["nonce"]})
            raise pr.PairFailed("the try's acceptance receipt was not durable before its absolute deadline")
        with open(rp, "rb") as f:
            digest = hashlib.sha256(f.read()).hexdigest()
        _no_clobber(os.path.join(self.verdicts, key + ".sealed.json"),
                    {"key": key, "nonce": rec["nonce"], "deadline": rec["deadline"], "margin": self.margin_s(rec),
                     "receipt": digest, "checked": checked})
        self.hook("accepted")
        return entry

    def proof_problems(self, key, entry, i, path, seal, prev, t0, run, ledger=None):
        """What is missing or wrong in a worker try's proof of its pass: a terminal record bound
        to the try, its own authenticated "ok" verdict, a whole sealed receipt naming the entry,
        and stores that hold the entry against its predecessor. Never raises."""
        try:
            rec = self.record_of(key)
            if rec is None or rec.get("state") not in ("ended", "settled"):
                return ["the try's worker record is missing or not terminal"]
            bad = self.binding_problems(rec, i, path, seal, prev, t0, run, ledger)
            if bad:
                return bad
            v = self.verdict(key, rec)
            if v is None or v["outcome"] != "ok":
                return ["the try has no authenticated ok verdict"]
            if self.receipt(key, entry, rec) is None:
                return ["the try has no whole, sealed receipt for its entry"]
            return list(self.processor.check(entry, path, prev))
        except Exception as e:
            return [f"the try's proof cannot be read: {type(e).__name__}"]

    def fence(self, deadline):
        from experiments.stg04_3d.driver import processing as pr

        def check():
            if not self.clock() < deadline:
                raise pr.PairFailed("the try reached its absolute deadline before its pair was committed")
        return check

    # -- before anything else ------------------------------------------------------------------
    def clear(self, try_of):
        """See the module notes. try_of(key) -> {"save", "t", "seal", "path", "prev"} or None."""
        got = self.owner.reconcile()           # raises StopRun while anything may run
        if got is None:
            return None
        rec = self.owner.record()
        found = try_of(rec["key"])
        if found is None:
            self._pause(f"the worker record of {rec['key']} names no journaled try")
        t = found["t"]
        bad = self.binding_problems(rec, found["save"], found["path"], found["seal"], found["prev"],
                                    t.get("t0"), t.get("run", 0), t.get("ledger_interval"))
        if bad:
            self._pause("; ".join(bad))
        if t.get("state") == "started":
            return got                         # the runner finishes the try, then closes it
        self.owner.settle(rec["key"])          # the try has its final outcome, so it was debited
        if not self.owner.close():
            self._pause(f"the worker record of {rec['key']} could not be closed")
        return got

    # -- one try -------------------------------------------------------------------------------
    def run(self, i, path, seal, prev, attempt, authenticate=None, started=None, run=0, ledger=None,
            admit=None, peek=None):
        """One try. On the run's version-3 ledger (`ledger`: the try's interval, {owner, deadline,
        anchor}, begun by the runner before this), the record's deadline and anchor are the
        interval's exactly, its reserve and margin come from that interval's own allowance, and
        `admit()` (the ledger's admission under the open key) is the last check before the spawn.
        A refusal before any process is asked for (the reserve, the spawn's own refusal, the
        admission) writes a "refused" verdict and is NotLaunched (a typed pause, never a miss); a
        refusal of the ledger or the run's identity passes on as itself (W2b-2)."""
        from experiments.stg04_3d.driver import chain
        if ledger is not None:
            if not (started is not None and _finite(ledger.get("deadline")) and ledger["deadline"] >= started):
                raise NotLaunched(f"try {attempt} has no journaled ledger interval")
            allowance = ledger["deadline"] - started
        else:
            allowance = min(w.DAY_S, self.remaining_s())
        if not self.can_start(allowance):
            raise NotLaunched("too little time left on the run's budget for the analysis worker")
        body = self.body(attempt, i, path, seal, prev, started, run, ledger)
        bind = {"t0": started, "run": run, "path": path, "seal": seal, "prev": prev, "spec": spec_digest(body),
                "margin": self.margin_for(allowance), "ledger": body["ledger"]}
        if ledger is not None:
            rec = self.owner.begin(attempt, i, started=started, bind=bind, deadline=ledger["deadline"],
                                   anchor=ledger["anchor"])
        else:
            rec = self.owner.begin(attempt, i, allowance, started=started, bind=bind)
        work_end = rec["deadline"] - self.reserve_s(rec["deadline"] - rec["started"])
        os.makedirs(self.specs, exist_ok=True)
        spec = os.path.join(self.specs, attempt + ".json")
        _atomic_json(spec, dict(body, nonce=rec["nonce"], bind=bind))

        def refused(why, err=None):
            self._write_verdict(attempt, rec, exit=None, timed_out=False, late=False, stray=False, outcome="refused")
            self.owner.reconcile()
            if err is not None and isinstance(err, chain.StopRun):
                raise err                      # the ledger's or the run's own refusal: a pause as itself
            raise NotLaunched(f"the analysis worker of {attempt} was not started: {why}") from err
        if self.clock() >= work_end:
            refused("its work deadline had passed before the spawn")

        def boundary():                        # the last check before the spawning record and Popen
            if not self.clock() < work_end:
                raise NotLaunched("its work deadline passed while the spawn was prepared")
            if admit is not None:
                admit()                        # the ledger's admission under the open key
                # the admission writes the ledger, so its own time is read again after it, against
                # the work cutoff and not only the deadline (Dots, Jan 2 09:58 UTC, item 1)
                if not self.clock() < work_end:
                    raise NotLaunched("its work deadline passed during the ledger's admission")
        try:
            # the owner's last reading, after the spawning record, against the earlier of the work
            # cutoff and the absolute deadline, read only where the run's ledger offers it (Dots,
            # Jan 2 11:34 UTC)
            p = self.owner.spawn([self.python, "-m", "experiments.stg04_3d.driver.analysis_worker", spec],
                                 cwd=self.cwd, boundary=boundary, work_end=work_end, final_clock=peek)
        except w.SpawnRefused as e:            # typed and proved: refused before any process effect
            refused(str(e), e.__cause__)
        except chain.StopRun:                  # after the spawn: the record stands for ownership,
            self._write_verdict(attempt, rec, exit=None, timed_out=False, late=False, stray=False,
                                outcome="paused")
            raise                              # and the try's outcome is a typed pause, never a miss
        timed_out, seen = False, None
        while True:
            seen = _exited(p.pid)              # observed, not consumed: its Popen waits for it last
            if seen is not None:
                break
            if self.clock() >= work_end:
                timed_out = True
                break
            self.sleep(min(self.poll_s, max(0.0, work_end - self.clock())))
        late = not timed_out and self.clock() >= work_end
        self.hook("observed")
        rec = self.owner.record()
        stray = False
        if timed_out or late:
            self.owner.reap(deadline=rec["deadline"])
        elif rec["state"] == "running":
            others = self.owner.owners(rec)
            if others is None or [q for q in others if q != rec["pid"]]:
                stray = True                   # descendants outlived the worker: its contract broke
                self.owner.reap(deadline=rec["deadline"])
        code = seen[1] if seen is not None and seen[0] == os.CLD_EXITED else None
        outcome = ("timeout" if timed_out else "late" if late else "stray" if stray
                   else OUTCOMES.get(code, "unknown"))
        self._write_verdict(attempt, rec, exit=code, timed_out=timed_out, late=late, stray=stray, outcome=outcome)
        self.hook("verdict")
        self._settled_owners(rec)
        return self._act(i, path, seal, prev, attempt, authenticate, self.verdict(attempt))

    def _settled_owners(self, rec):
        """Reconcile the record, giving members that are still exiting the owner's grace period
        in real elapsed time and never past the absolute deadline; then StopRun (the record kept)
        if anything may still run."""
        from experiments.stg04_3d.driver import chain
        t0 = self.monotonic()
        while True:
            try:
                return self.owner.reconcile()
            except chain.StopRun:
                left = min(self.owner.grace_s - (self.monotonic() - t0), rec["deadline"] - self.clock())
                if left <= 0:
                    raise
                self.sleep(min(0.1, left))

    def _act(self, i, path, seal, prev, attempt, authenticate, v):
        """What a verdict means, checked by the parent itself."""
        from experiments.stg04_3d.driver import processing as pr
        if v is None:
            raise pr.PairFailed(f"the analysis worker of {attempt} left no authenticated verdict")
        o = v["outcome"]
        if o == "refused":
            raise NotLaunched(f"the analysis worker of {attempt} was refused before it was started")
        if o == "paused":
            raise WorkerPaused(f"the analysis worker of {attempt} was left by a typed pause after its spawn")
        if o == "ok":
            rec = self.record_of(attempt)
            entry = self.processor.publish(i, path, seal, prev, attempt, authenticate=authenticate,
                                           fence=self.fence(v["deadline"] - self.margin_s(rec)))
            return self._accept(attempt, rec, entry)
        if o == "source":
            bad = authenticate() if authenticate is not None else ["no check of the dump"]
            if bad:
                raise pr.SourceChanged(f"save {i}'s dump no longer matches its seal: " + "; ".join(bad))
            raise pr.PairFailed(f"the analysis worker of {attempt} reported a changed dump the parent does not find")
        if o == "predecessor":
            bad = self.processor.predecessor_problems(i, prev)
            if bad:
                raise pr.PredecessorChanged("; ".join(bad))
            raise pr.PairFailed(f"the analysis worker of {attempt} reported a changed predecessor "
                                "the parent does not find")
        what = {"timeout": "ran past its work deadline", "late": "finished at or past its work deadline",
                "stray": "left processes running after it exited"}.get(o, f"exited with {v['exit']}")
        raise pr.PairFailed(f"the analysis worker of {attempt} {what}")

    def recover(self, i, path, seal, prev, key, authenticate, t0, run, ledger=None):
        """A try a death left started, decided from authenticated evidence only. Raises
        NotLaunched when no worker was ever begun for it. Its record (open or archived) must be
        bound to this journaled try, or the run pauses. Stored records are its result only with an
        authenticated "ok" verdict and an on-time receipt naming them; otherwise, with an "ok"
        verdict and no stores, the pair is published again under the fence and accepted; a typed
        verdict is re-checked; with no authenticated verdict nothing is adopted (None)."""
        from experiments.stg04_3d.driver import processing as pr
        if not self.begun(key):
            raise NotLaunched(f"no worker was begun for {key}")
        rec = self.record_of(key)
        if rec is None:                        # begun, with no whole record: whether it is gone is unknown
            self._pause(f"try {key}'s worker was begun and its record is missing or not whole: "
                        "nothing is closed, settled or launched over it")
        bad = self.binding_problems(rec, i, path, seal, prev, t0, run, ledger)
        if bad:
            self._pause("; ".join(bad))
        v = self.verdict(key, rec)
        stored = {k: self.processor._stored(k, i) for k in pr.PASSES}
        if any(x is not None for x in stored.values()):
            if v is None or v["outcome"] != "ok" or any(x is None for x in stored.values()):
                raise pr.PairFailed(f"try {key} left stored records with no accepted, on-time result")
            entry = self.processor.adopt(i, path, seal, prev, key, authenticate=authenticate)
            if entry is None or self.receipt(key, entry, rec) is None:
                raise pr.PairFailed(f"try {key}'s stored pair has no on-time acceptance receipt")
            return entry
        if v is None:
            return None
        return self._act(i, path, seal, prev, key, authenticate, v)

    def release(self, key):
        rec = self.owner.record()
        if rec is None:
            return
        if rec["key"] != key:
            self._pause(f"the open worker record is {rec['key']}, not {key}")
        if rec["state"] not in ("ended", "settled"):
            self.owner.reconcile()
        self.owner.settle(key)
        if not self.owner.close():
            self._pause(f"the worker record of {key} could not be closed")


if __name__ == "__main__":
    sys.exit(main(sys.argv))
