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
import importlib
import json
import os
import sys
import time

from experiments.stg04_3d.driver import worker as w

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SPEC_FIELDS = {"key", "save", "nonce", "bind", "path", "seal", "prev", "factory", "factory_args"}
BIND_FIELDS = {"t0", "run", "path", "seal", "prev"}
OK, FAILED, BROKEN, SOURCE, PREDECESSOR = 0, 1, 2, 3, 4
OUTCOMES = {OK: "ok", FAILED: "failed", BROKEN: "broken", SOURCE: "source", PREDECESSOR: "predecessor"}
RESERVE_FRACTION = 0.25
RESERVE_MAX_S = 3600.0
VERDICT_FIELDS = {"key", "nonce", "deadline", "exit", "timed_out", "late", "stray", "outcome"}


def _spec_problems(spec):
    if not isinstance(spec, dict) or set(spec) != SPEC_FIELDS:
        return ["fields"]
    p = []
    m = w._KEY.match(spec["key"]) if isinstance(spec["key"], str) else None
    if m is None or not isinstance(spec["save"], int) or spec["save"] != int(m.group(1)):
        p.append("key or save")
    if not (isinstance(spec["path"], str) and isinstance(spec["seal"], str) and isinstance(spec["nonce"], str)):
        p.append("path, seal or nonce")
    if not (isinstance(spec["bind"], dict) and set(spec["bind"]) == BIND_FIELDS
            and all(spec["bind"][k] == spec[k] for k in ("path", "seal", "prev"))):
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


def reserve_s(allowance_s):
    return min(RESERVE_MAX_S, RESERVE_FRACTION * max(0.0, allowance_s))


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
                 poll_s=0.2, sleep=time.sleep, python=sys.executable, cwd=REPO, hook=None):
        if remaining_s is None:
            raise ValueError("a worker runs only on a run's budget")
        self.processor, self.owner = processor, owner
        self.factory, self.factory_args = factory, dict(factory_args)
        self.remaining_s, self.clock, self.poll_s, self.sleep = remaining_s, clock, poll_s, sleep
        self.python, self.cwd = python, cwd
        self.hook = hook or (lambda point: None)
        self.specs = os.path.join(owner.root, "worker-specs")
        self.verdicts = os.path.join(owner.root, "worker-verdicts")

    def _pause(self, why):
        from experiments.stg04_3d.driver import chain
        raise chain.StopRun(why)

    # -- the verdict ---------------------------------------------------------------------------
    def verdict(self, key):
        """The parent's durable verdict on the try's worker, or None when there is none whole."""
        p = os.path.join(self.verdicts, str(key) + ".json")
        try:
            with open(p) as f:
                v = json.load(f)
        except (OSError, ValueError):
            return None
        known = set(OUTCOMES.values()) | {"timeout", "late", "stray", "unknown"}
        if not isinstance(v, dict) or set(v) != VERDICT_FIELDS or v["key"] != key or v["outcome"] not in known \
                or not isinstance(v["deadline"], (int, float)):
            return None
        return v

    def _write_verdict(self, key, rec, **kw):
        os.makedirs(self.verdicts, exist_ok=True)
        _atomic_json(os.path.join(self.verdicts, key + ".json"),
                     dict(kw, key=key, nonce=rec["nonce"], deadline=rec["deadline"]))

    def fence(self, deadline):
        from experiments.stg04_3d.driver import processing as pr

        def check():
            if self.clock() >= deadline:
                raise pr.PairFailed("the try reached its absolute deadline before its pair was committed")
        return check

    # -- before anything else ------------------------------------------------------------------
    def clear(self, try_of):
        """See the module notes. try_of(key) -> (save, try dict, save's seal) or None."""
        got = self.owner.reconcile()           # raises StopRun while anything may run
        if got is None:
            return None
        rec = self.owner.record()
        found = try_of(rec["key"])
        b = rec["bind"]
        if found is None:
            self._pause(f"the worker record of {rec['key']} names no journaled try")
        save, t, seal = found
        if save != rec["save"] or set(b) != BIND_FIELDS or b["t0"] != t.get("t0") \
                or b["run"] != t.get("run", 0) or b["seal"] != seal:
            self._pause(f"the worker record of {rec['key']} is not bound to its journaled try")
        if t.get("state") == "started":
            return got                         # the runner settles it once the try is charged
        self.owner.settle(rec["key"])          # the try has its outcome, so it was charged
        if not self.owner.close():
            self._pause(f"the worker record of {rec['key']} could not be closed")
        return got

    # -- one try -------------------------------------------------------------------------------
    def run(self, i, path, seal, prev, attempt, authenticate=None, started=None, run=0):
        from experiments.stg04_3d.driver import processing as pr
        left = self.remaining_s()
        if left <= 0:
            self._pause("no time left on the run's budget for the analysis worker")
        bind = {"t0": started, "run": run, "path": path, "seal": seal, "prev": prev}
        rec = self.owner.begin(attempt, i, left, started=started, bind=bind)
        work_end = rec["deadline"] - reserve_s(rec["deadline"] - rec["started"])
        os.makedirs(self.specs, exist_ok=True)
        spec = os.path.join(self.specs, attempt + ".json")
        _atomic_json(spec, {"key": attempt, "save": i, "nonce": rec["nonce"], "bind": bind, "path": path,
                            "seal": seal, "prev": prev, "factory": self.factory,
                            "factory_args": self.factory_args})
        if self.clock() >= work_end:
            self._write_verdict(attempt, rec, exit=None, timed_out=True, late=False, stray=False, outcome="timeout")
            self.owner.reconcile()
            return self._act(i, path, seal, prev, attempt, authenticate, self.verdict(attempt))
        try:
            p = self.owner.spawn([self.python, "-m", "experiments.stg04_3d.driver.analysis_worker", spec],
                                 cwd=self.cwd)
        except RuntimeError as e:              # refused before anything was asked for
            self._write_verdict(attempt, rec, exit=None, timed_out=False, late=False, stray=False,
                                outcome="unknown")
            self.owner.reconcile()
            raise pr.PairFailed(f"the analysis worker of {attempt} was not started: {e}") from e
        timed_out, seen = False, None
        while True:
            seen = _exited(p.pid)              # observed, not consumed: its Popen waits for it last
            if seen is not None:
                break
            if self.clock() >= work_end:
                timed_out = True
                break
            self.sleep(self.poll_s)
        late = not timed_out and self.clock() >= work_end
        self.hook("observed")
        rec = self.owner.record()
        stray = False
        if timed_out or late:
            self.owner.reap()
        elif rec["state"] == "running":
            others = self.owner.owners(rec)
            if others is None or [q for q in others if q != rec["pid"]]:
                stray = True                   # descendants outlived the worker: its contract broke
                self.owner.reap()
        code = seen[1] if seen is not None and seen[0] == os.CLD_EXITED else None
        outcome = ("timeout" if timed_out else "late" if late else "stray" if stray
                   else OUTCOMES.get(code, "unknown"))
        self._write_verdict(attempt, rec, exit=code, timed_out=timed_out, late=late, stray=stray, outcome=outcome)
        self.hook("verdict")
        self._settled_owners()
        return self._act(i, path, seal, prev, attempt, authenticate, self.verdict(attempt))

    def _settled_owners(self):
        """Reconcile the record, giving members that are still exiting the owner's grace period
        (bounded, inside the reserve); then StopRun if anything may still run."""
        from experiments.stg04_3d.driver import chain
        waited = 0.0
        while True:
            try:
                return self.owner.reconcile()
            except chain.StopRun:
                if waited >= self.owner.grace_s:
                    raise
                self.sleep(0.1)
                waited += 0.1

    def _act(self, i, path, seal, prev, attempt, authenticate, v):
        """What a verdict means, checked by the parent itself."""
        from experiments.stg04_3d.driver import processing as pr
        if v is None:
            raise pr.PairFailed(f"the analysis worker of {attempt} left no whole verdict")
        o = v["outcome"]
        if o == "ok":
            return self.processor.publish(i, path, seal, prev, attempt, authenticate=authenticate,
                                          fence=self.fence(v["deadline"]))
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

    def recover(self, i, path, seal, prev, key, authenticate):
        """A try a death left started: its result is eligible only with an "ok" verdict, and is
        then adopted under the same fence; a typed verdict is re-checked; with no verdict, or any
        other, nothing is adopted. Returns the entry or None (interrupted); raises as `_act` does,
        with PairFailed for a verdict that names the try's own failure."""
        v = self.verdict(key)
        if v is None:
            return None
        if v["outcome"] == "ok":
            return self.processor.adopt(i, path, seal, prev, key, authenticate=authenticate,
                                        fence=self.fence(v["deadline"]))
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
