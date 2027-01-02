"""Segment 2: one chunk per sealed save, from z = 30 to the endpoint (plan section 2; Dots'
reviews of the schedule, the seals, the two-sample witness and the 14:15 UTC runner review).

The runner's journal is one record, written atomically after every change and bound to the run's
identity (the sealed schedule's digest, the build, the run's name):
  done      the saves made so far, in order: [{i, path, digest, cycle, time}], save 0 being the
            transition dump segment 1 sealed (checked at start: phase 1, reason 1, z = 30);
  resume    where the next launch starts: the last save, or a sealed phase-1 checkpoint written
            inside the current chunk, with its digest, cycle and time;
  pending   dumps a launch wrote that are not yet verified; verified: {path: hashes} verified
            but not yet promoted; held: dumps kept and never resumed from; evidence: dumps that
            failed or were left unclassified by a crash; released: deletion receipts;
  interrupted  attempts a crash left open, reconciled and charged once.
Before each launch the runner reconciles an attempt a crash left open (charged once under its
id), lists every dump on the volume and keeps any it did not know as evidence (pending ones too;
verified-but-unpromoted ones as held), then runs the gate (space and memory), sets one absolute
deadline from the time left, checks the resume's seal and its metadata live, and launches chunk
next_index through chunk_adapter (permitted edits only; chunk_problems and staging_problems on the
very copy Enzo reads, before it starts). The launch's inventory is journaled before the attempt
is closed. Every dump is verified (one retry). Selection is strict: a redshift output other than
slot i's sample is refused; a sample must pass dump_problems, and every dump at its cycle must be
phase 1 and equal to it under the comparator, with nothing after it; without a sample, exactly
one DD checkpoint (phase 1, reason 2 or 3) at the last cycle, with only slot i pending at save
i's redshift, its stop at save i, its time and redshift strictly between the resume's and the
save's, and every same-cycle peer phase 1 and equal. The chosen dump is sealed from the
verifier's hashes; the wall and deadline checks follow; one journal write promotes; only then is
the obsolete checkpoint of the same chunk deleted, after its seal is authenticated again, with
a receipt (a failed deletion keeps it held). Saves are never released here. All wall time,
verification and sealing included, is charged once per attempt, before the attempt is closed."""
from dataclasses import dataclass, field
import json
import math
import os
import re
import sys

from experiments.stg04_3d.driver import chain, enzo_chunk as ec, enzo_output as eo
from experiments.stg04_3d.driver import sample_schedule as ss
from experiments.stg04_3d.driver.segment1 import OpenAttempt
from experiments.stg04_3d.driver.tries import LedgerStop, Tries

STATE = ("identity", "done", "resume", "pending", "verified", "held", "evidence", "released",
         "interrupted", "releasing", "processed", "checks", "failures", "tries")
Z30_TOL = 1e-9


class SimulatedCrash(BaseException):
    """Raised only by a test's hook: the process dies there, with no cleanup."""


class AnalysisBudget(chain.StopRun):
    """An in-process analysis try had no time on the run's budget, or reached its interval's fixed
    deadline before its result was accepted: a typed pause, never a scientific miss (W2b-1; Dots,
    Dec 30 21:43 UTC, item 1). The in-process processor is synchronous and cannot be preempted, so
    this is detection at its effect points, not a hard timeout (the worker's is W2b-2's)."""


NAMED_DONE = ("passed", "failed", "interrupted", "predecessor changed", "source changed", "paused",
              "not launched")


class Terminal(chain.Failure):
    """A failure the run's one retry cannot mend: the second failure, a processed record lost
    after its dump was released, or a sealed dump that changed (chain.Driver's TERMINAL)."""


@dataclass
class Segment2Runner:
    sched: dict
    root: str                  # the run root every path is relative to
    adapter_for: object        # (i) -> chunk_adapter for chunk i
    verify: object             # abs path -> {file: sha256} when it verifies, else None
    delete: object             # abs path -> True when the deletion is confirmed
    pause: object              # (why) -> raises chain.StopRun
    clock: object
    journal: object            # (state) -> None, atomic and durable
    identity: dict             # {"schedule_digest", "binary_sha256", "run"}
    cfg: object = None         # the generator's run config; None only for a fixture schedule
    source: object = None      # T2b only: (T2's sealed schedule, T2's run config)
    gate: object = None        # () -> None or raises chain.StopRun (space and memory)
    charge: object = None      # (seconds, key) -> False when that key was already charged
    remaining_s: object = None  # () -> seconds left on the run's ledger
    charged: object = None     # (key) -> seconds the ledger took under the key, or None
    charged_under: object = None  # (try key) -> the ledger's keys for that try and its parts
    tries: object = None       # tries.Tries ("s2"): each chunk one interval of the run's v3 ledger
    named: object = None       # tries.Named ("a2"): each in-process analysis try one interval too;
                               # with these, charge/remaining_s/charged are None (W2b-1)
    compare: object = None     # (abs a, abs b) -> [differences]; full state
    interval_s: float = eo.DAY_S
    hook: object = None        # (point) -> None; tests only
    processor: object = None   # driver/processing.PairProcessor: the analysis step after each save
    analysis: object = None    # driver/analysis_worker.WorkerAnalysis: the gated worker in place of
                               # the in-process run (overlap step 2b-1); None: in-process
    processed: list = field(default_factory=list)   # pair entries for saves 0, 1, 2, ... in order
    checks: dict = field(default_factory=dict)      # str(i) -> {"tries": [...], "terminal": why}
    failures: list = field(default_factory=list)    # the run's failures: one retry, then the end
    retention: object = None   # (i, kind) -> (allowed, why): gates.deletion_allowed for this run; None holds all
    free_bytes: object = None  # () -> bytes free on the run's volume, measured afresh
    done: list = field(default_factory=list)
    resume: dict = None
    pending: list = field(default_factory=list)
    verified: dict = field(default_factory=dict)
    held: list = field(default_factory=list)
    evidence: list = field(default_factory=list)
    released: list = field(default_factory=list)
    interrupted: list = field(default_factory=list)
    releasing: dict = None     # a deletion begun: {path, digest, files}, until its receipt
    deadline_now: float = None  # the current attempt's one absolute deadline, for the verifier

    # -- native metadata, the same predicates at start, load and every step (Dots 14:29 UTC) ---
    def _transition_problems(self, e):
        prm = ec.read_params(self._abs(e["path"]))
        z, t, st = (ss._float(prm.get(k)) for k in ("CosmologyCurrentRedshift", "InitialTime", "StopTime"))
        p = []
        if not (prm.get("Stg04CheckpointPhase", "").strip() == "1" and prm.get("Stg04CheckpointReason", "").strip() == "1"):
            p.append("the transition is not a phase-1 redshift stop")
        z0 = float(self.sched["saves"][0]["z"])       # 30, or a T2b start's own save
        if z is None or not abs(z - z0) <= Z30_TOL:
            p.append(f"the transition is not at z = {self.sched['saves'][0]['z']}")
        if t is None or st is None or t != st:
            p.append("the transition's time is not its own stop")
        if prm.get("InitialCycleNumber") != str(e.get("cycle")) or prm.get("InitialTime") != e.get("time"):
            p.append("the transition's cycle or time is not the journal's")
        return p

    def _save_problems(self, e, prev):
        if e.get("i") == 0:
            return self._transition_problems(e)
        prm = ec.read_params(self._abs(e["path"]))
        p = ss.dump_problems(self.sched, e.get("i"), prm, e["path"], prev["cycle"], prev["time"])
        if prm.get("InitialCycleNumber") != str(e.get("cycle")) or prm.get("InitialTime") != e.get("time"):
            p.append(f"save {e.get('i')}'s cycle or time is not the journal's")
        return p

    def _checkpoint_problems(self, i, path, prev, prm=None):
        """A DD written inside chunk i after save i - 1 (prev): its eligibility to resume chunk i."""
        prm = prm if prm is not None else ec.read_params(self._abs(path))
        z = float(self.sched["saves"][i]["z"])
        p = []
        if not path.split("/")[-2].startswith("DD"):
            p.append("not a DD dump")
        if prm.get("Stg04CheckpointPhase", "").strip() != "1" or prm.get("Stg04CheckpointReason", "").strip() not in ("2", "3"):
            p.append("not a phase-1 cycle or CPU-time stop")
        if ss._float(prm.get("CosmologyFinalRedshift")) != z:
            p.append("its stop is not save i's")
        slots = {k: v for k, v in prm.items() if ss._SLOT.match(k)}
        key = f"CosmologyOutputRedshift[{ss.slot(self.sched, i)}]"
        if set(slots) != {key} or ss._float(slots.get(key)) != z:
            p.append(f"its pending slots {slots} are not slot {ss.slot(self.sched, i)} at save {i}")
        t, stop = ss._float(prm.get("InitialTime")), ss._float(prm.get("StopTime"))
        tp = ss._float(prev["time"])
        if t is None or stop is None or tp is None or not tp < t < stop:
            p.append("its time is not strictly between the last save's and its own stop")
        zc = ss._float(prm.get("CosmologyCurrentRedshift"))
        zp = ss._float(ec.read_params(self._abs(prev["path"])).get("CosmologyCurrentRedshift"))
        if zc is None or zp is None or not (z < zc < zp):
            p.append("its redshift is not between the last save's and save i's")
        cyc = prm.get("InitialCycleNumber", "")
        if not cyc.isdigit() or int(cyc) <= prev["cycle"]:
            p.append("its cycle does not follow the last save's")
        return p

    def _follows_resume(self, x, p, r, sample=False):
        """Against the immediate resume (Dots' 14:44 UTC review): a later cycle and time, a lower
        redshift, and, from a checkpoint of the same chunk, the same stop time."""
        rp = ec.read_params(self._abs(r["path"]))
        bad = []
        c = p.get("InitialCycleNumber", "")
        if not c.isdigit() or int(c) <= r["cycle"]:
            bad.append("its cycle does not follow the resume's")
        t, tr = ss._float(p.get("InitialTime")), ss._float(rp.get("InitialTime"))
        if t is None or tr is None or not t > tr:
            bad.append("its time does not follow the resume's")
        z, zr = ss._float(p.get("CosmologyCurrentRedshift")), ss._float(rp.get("CosmologyCurrentRedshift"))
        if z is None or zr is None or not z < zr:
            bad.append("its redshift is not below the resume's")
        if r.get("kind") == "checkpoint":
            st, sr = ss._float(p.get("StopTime")), ss._float(rp.get("StopTime"))
            if st is None or sr is None or st != sr:
                bad.append("its stop time is not the chunk's")
        return bad

    def _resume_problems(self, r, a=None):
        """The resume's live seal, its native metadata against the journal, and its eligibility;
        with the launching adapter, its authenticated snapshot is the one the launch uses."""
        a = a or self.adapter_for(min(max(r.get("i", 0), 1), len(self.sched["saves"]) - 1))
        bad = a.check_seal(self._abs(r["path"]), r.get("digest"))
        if bad:
            return bad
        prm = ec.read_params(self._abs(r["path"]))
        if prm.get("InitialCycleNumber") != str(r.get("cycle")) or prm.get("InitialTime") != r.get("time"):
            return ["its cycle or time is not the journal's"]
        if r.get("kind") == "checkpoint":
            return self._checkpoint_problems(r["i"], r["path"], self.done[-1], prm)
        return []

    # -- bookkeeping ----------------------------------------------------------------------
    def _schedule_problems(self):
        body = {k: v for k, v in self.sched.items() if k != "digest"}
        p = [] if ss._digest(body) == self.sched.get("digest") else ["the schedule's digest does not match"]
        if "source" in self.sched:
            if self.source is None:
                p.append("a T2b schedule needs T2's schedule and run config to be checked")
            else:
                p += ss.check_sealed_t2b(self.sched, *self.source)
        elif self.cfg is not None:
            p += ss.check_sealed(self.sched, self.cfg)
        if self.identity.get("schedule_digest") != self.sched.get("digest"):
            p.append("the run identity names another schedule")
        return p

    def _state(self):
        return {"identity": dict(self.identity), "done": [dict(x) for x in self.done],
                "resume": dict(self.resume) if self.resume else None, "pending": list(self.pending),
                "verified": {k: dict(v) for k, v in self.verified.items()}, "held": list(self.held),
                "evidence": list(self.evidence), "released": [dict(x) for x in self.released],
                "interrupted": [dict(x) for x in self.interrupted],
                "releasing": dict(self.releasing) if self.releasing else None,
                "processed": [dict(x) for x in self.processed],
                "checks": json_copy(self.checks), "failures": json_copy(self.failures),
                "tries": json_copy(self.tries.state) if self.tries is not None else None}

    def _save(self):
        self.journal(self._state())

    def _hook(self, point):
        if self.hook is not None:
            self.hook(point)

    def _abs(self, rel):
        return os.path.join(self.root, rel)

    def _rel(self, p):
        return os.path.relpath(p, self.root)

    def _known(self):
        """Everything the journal accounts for on the volume. A path released as deleted is not
        here: if it appears again it is evidence, never freed capacity (Dots' 14:57 UTC)."""
        return ({x["path"] for x in self.done if (x.get("released") or {}).get("state") != "deleted"}
                | set(self.pending) | set(self.verified) | set(self.held)
                | set(self.evidence) | ({self.resume["path"]} if self.resume else set()))

    # -- start and reload -----------------------------------------------------------------
    def start(self, transition):
        """Save 0: the transition dump segment 1 sealed ({path, digest, cycle, time})."""
        if self.done:
            raise ValueError("segment 2 has already started")
        bad = self._schedule_problems()
        a = self.adapter_for(1)
        if a.binary_sha256() != self.identity.get("binary_sha256"):
            bad.append("the adapter's build is not the run's")
        bad += a.check_seal(self._abs(transition["path"]), transition.get("digest"))
        if not bad:
            bad += self._transition_problems(dict(transition, i=0))
        if bad:
            raise ValueError("segment 2 cannot start: " + "; ".join(bad))
        if self.tries is not None:                    # no journal: the ledger must hold none of this
            self.tries.audit()                        # run's tries either (Dots, 21:43 UTC, item 2)
        self._audit_named_checks({})
        t = {k: transition[k] for k in ("path", "digest", "cycle", "time")}
        self.done = [dict(t, i=0)]
        self.resume = dict(t, i=0, kind="save")
        self._save()

    def load(self, state):
        """Restore a journaled state, refusing one that is not this run's or not coherent."""
        missing = [k for k in STATE if k not in state]
        if missing:
            raise ValueError(f"segment-2 journal lacks {missing}")
        if state["identity"] != self.identity:
            raise ValueError("the journal is another run's (identity)")
        if (state["tries"] is None) != (self.tries is None):
            raise ValueError("the journal's try sequence and this runner's ledger do not match")
        if self.tries is not None:                    # under the runner's own prefix (W2)
            self.tries.state = Tries._checked(state["tries"], self.tries.prefix)
        if self.named is not None:
            # the whole journal, ledger and debit log audited before any recovery effect: no worker
            # record is reconciled, archived or settled over history they do not explain (23:36 UTC)
            self.tries.audit()
            self._audit_named_checks(state.get("checks"))
            self._audit_debit_log(state.get("checks"))
            self._audit_worker_closes(state)
        self._load_guard(state)                       # before any shared record is touched or debited
        bad = self._schedule_problems()
        done, resume = state["done"], state["resume"]
        tr = self.identity.get("transition")
        if tr is not None and (not done or {k: done[0].get(k) for k in ("path", "digest")} != tr):
            bad.append("the first save is not the run's transition dump (path and seal digest)")
        n = len(self.sched["saves"])
        if not done or len(done) > n or [x.get("i") for x in done] != list(range(len(done))):
            bad.append("the saves done are not 0, 1, 2, ... in order within the schedule")
        paths = [x.get("path") for x in done] + ([resume.get("path")] if resume and resume.get("kind") == "checkpoint" else [])
        if len(set(paths)) != len(paths):
            bad.append("a path appears twice")
        cycles = [x.get("cycle") for x in done]
        if any(not isinstance(c, int) for c in cycles) or any(b <= a for a, b in zip(cycles, cycles[1:])):
            bad.append("the saves' cycles do not increase")
        if not resume:
            bad.append("no resume point")
        elif resume.get("kind") == "save":
            if done and {k: resume.get(k) for k in ("i", "path", "digest", "cycle", "time")} != done[-1]:
                bad.append("the resume is not the last save")
        elif resume.get("kind") == "checkpoint":
            if resume.get("i") != len(done) or len(done) >= n:
                bad.append("the resume checkpoint is not inside the next chunk")
        else:
            bad.append("the resume has no kind")
        if not bad:
            a = self.adapter_for(min(len(done), n - 1))
            if a.binary_sha256() != self.identity.get("binary_sha256"):
                bad.append("the adapter's build is not the run's")
            prev = None
            pending = (state.get("releasing") or {}).get("save")
            for x in done:
                if (x.get("released") or {}).get("state") in ("deleted", "partial") or x["i"] == pending:
                    bad += [f"save {x['i']}: {q}" for q in self._released_problems(x)]
                    prev = x
                    continue
                seal = a.check_seal(self._abs(x["path"]), x.get("digest"))
                bad += [f"save {x['i']}: {q}" for q in seal]
                if not seal:
                    bad += [f"save {x['i']}: {q}" for q in self._save_problems(x, prev)]
                prev = x
        if not bad:
            self.done = [dict(x) for x in done]           # the predicates read the last save
            bad += [f"resume: {q}" for q in self._resume_problems(resume)]
        if bad:
            self._charge_open_tries(state)
            raise ValueError("the segment-2 journal cannot be resumed: " + "; ".join(bad))
        self.done = [dict(x) for x in done]
        self.resume = dict(resume)
        self.pending = list(state["pending"])
        self.verified = {k: dict(v) for k, v in state["verified"].items()}
        for k in ("held", "evidence"):
            setattr(self, k, list(state[k]))
        self.released = [dict(x) for x in state["released"]]
        self.interrupted = [dict(x) for x in state["interrupted"]]
        self.releasing = dict(state["releasing"]) if state["releasing"] else None
        self.checks = json_copy(state["checks"])
        if self.tries is not None:
            self.tries.audit()
        self._audit_named_checks(self.checks)
        for c in self.checks.values():                # a death after a try's final save: its close
            for t in (c or {}).get("tries", []):
                if t.get("worker") and t.get("state") != "started":
                    self._close_worker_try(t)
        f = state["failures"]
        if not isinstance(f, list) or not all(isinstance(x, dict) and isinstance(x.get("why"), str) for x in f):
            raise ValueError("the journal's failures are not a list of recorded failures")
        self.failures = json_copy(f)
        self.processed = self._reauthenticated(state["processed"])
        return self

    # -- the analysis step after each save (Dots' design answer of Dec 25: one runner) -----
    def _released_problems(self, x):
        """A save released under the deletion gate: its seal manifest still authenticates (with
        this build), names it a phase-1 redshift stop at the entry's cycle and time, and it was
        a transient whose pair was processed; its files are gone or partly gone."""
        from experiments.stg04_3d.driver import dump_seal as ds
        q, m = ds.sealed_manifest(self.root, self._abs(x["path"]), x.get("digest"), self.identity.get("binary_sha256"))
        if q:
            return q
        prm, p = m["params"], []
        if prm.get("InitialCycleNumber") != str(x.get("cycle")) or prm.get("InitialTime") != x.get("time"):
            p.append("its seal is not at its journaled cycle and time")
        if prm.get("Stg04CheckpointPhase", "").strip() != "1" or prm.get("Stg04CheckpointReason", "").strip() != "1":
            p.append("its seal is not a phase-1 redshift stop")
        if self._retained(x["i"]):
            p.append("a retained save is marked released")
        return p

    def _charge_open_tries(self, state):
        """A refused reload of this run's journal still charges, once under its key, each try a
        death left started (Dots, Dec 26 10:37 UTC, item 2): nothing is read or recomputed, and
        the refusal stands."""
        if self.named is not None:
            self._audit_named_checks(state.get("checks"))   # both ways, before any debit
            for c in state["checks"].values():
                for t in (c or {}).get("tries", []):
                    # a worker's started try stays open (its record may need reconcile first): the
                    # refusal stands, and its open interval keeps counting against the budget
                    if t.get("state") == "started" and not t.get("worker") and isinstance(t.get("key"), str):
                        self._settle_named(t)
            return
        if self.charge is None or not isinstance(state.get("checks"), dict):
            return
        for c in state["checks"].values():
            for t in (c or {}).get("tries", []):
                if t.get("state") == "started" and isinstance(t.get("key"), str) and isinstance(t.get("t0"), (int, float)):
                    if t.get("worker"):           # through the debit log, which outlives the refusal
                        self._charge_worker_try(t)
                    else:
                        self.charge(max(0.0, self.clock() - t["t0"]), t["key"])
                elif t.get("worker"):
                    self._close_worker_try(t)

    def _reauthenticated(self, entries):
        """The journaled pairs that still hold, re-checked from their records (never from a
        flag): a contiguous prefix of the saves done. The first that does not hold, and every
        later one, is set aside as evidence and replayed from its dump."""
        if self.processor is None:
            if entries:
                raise ValueError("the journal has processed saves but this runner has no processor")
            return []
        self.processor.recover()
        ok = []
        released = [x["i"] for x in self.done if (x.get("released") or {}).get("state") in ("deleted", "partial")]
        if self.releasing and isinstance(self.releasing.get("save"), int):
            released = sorted(set(released) | {self.releasing["save"]})   # possibly gone already
        for n, e in enumerate(entries):
            if not isinstance(e, dict) or e.get("i") != n or n >= len(self.done) \
                    or e.get("seal") != self.done[n]["digest"] \
                    or self._pair_problems(n, e, ok[-1] if ok else None):
                lost = [m for m in released if m >= n]
                if lost:                           # nothing to replay from: terminal
                    raise ValueError(f"a processed record was lost after its dump was deleted (save {lost[0]})")
                for m in range(n, len(entries)):
                    self.processor.set_aside(m, "unverified")
                    (self.checks.get(str(m)) or {}).pop("pair_of", None)
                break
            ok.append(dict(e))
        if any(m >= len(ok) for m in released):
            raise ValueError("a released save has no processed record")
        return ok

    def _analysis_checks(self):
        """A run with an analysis worker: its record lives in the run's root, and the run has its
        budget and its keyed ledger. Checked before anything else the worker touches."""
        if os.path.realpath(self.analysis.owner.root) != os.path.realpath(self.root):
            raise ValueError("the analysis worker's record must live in the run's root")
        if self.named is not None:                    # the version-3 ledger (W2b-2)
            if self.tries is None:
                raise ValueError("a worker on the version-3 ledger needs the chunks' try sequence too")
            return
        if self.charge is None or self.remaining_s is None or self.charged is None or self.charged_under is None:
            raise ValueError("a run with an analysis worker needs its budget and its keyed ledger")

    # -- the in-process analysis tries on the v3 ledger (W2b-1) ---------------------------------
    def _audit_named_checks(self, checks):
        """The in-process tries of a journal (`checks`) against the ledger's "a2" intervals, both
        ways, before anything is adopted, debited or begun (Dots, 21:43 UTC, item 2): each try's key
        canonical for its save and unique; a reserved try started, with no start, and its interval
        either absent (never begun) or present (a cut before its start was journaled); a begun try
        with its interval, this owner's, at its journaled start and fixed deadline, settled unless
        the try is still started; and (Named.audit) no interval the journal does not explain."""
        if self.named is None:
            return
        if not isinstance(checks, dict):
            raise chain.StopRun("the journal's analysis checks are not well formed")
        seen, open_ = set(), set()
        for ck, c in checks.items():
            for t in (c or {}).get("tries", []) if isinstance(c, dict) else [None]:
                if not isinstance(t, dict):
                    raise chain.StopRun(f"save {ck}'s analysis tries are not well formed")
                key = t.get("key")
                if not (isinstance(key, str) and re.fullmatch(rf"process-{re.escape(str(ck))}-[1-9]\d*-(first|retry)", key)):
                    raise chain.StopRun(f"save {ck} journals an analysis try {key!r} that is not one of its own")
                if key in seen:
                    raise chain.StopRun(f"the journal holds analysis try {key} twice")
                seen.add(key)
                iv = self.named.interval(key)          # this owner's, or StopRun
                phase, st = t.get("ledger"), t.get("state")
                if st not in ("started",) + NAMED_DONE:
                    raise chain.StopRun(f"analysis try {key} has no known state")
                q = t.get("pending")
                if t.get("worker"):
                    self._check_worker_try(key, t, q, st, phase)
                elif q is not None:
                    self._check_pending(key, t, q, st, phase, iv)
                if phase == "reserved":
                    if st != "started" or t.get("t0") is not None or "deadline" in t:
                        raise chain.StopRun(f"analysis try {key} is journaled as reserved with a start or an outcome")
                    if iv is not None and iv["end"] is None:
                        open_.add(key)
                    continue
                if phase != "begun":
                    raise chain.StopRun(f"analysis try {key} has no journaled ledger phase")
                if iv is None:
                    raise chain.StopRun(f"analysis try {key} is journaled as begun and has no interval in the ledger")
                if (iv["start"], iv["deadline"]) != (t.get("t0"), t.get("deadline")):
                    raise chain.StopRun(f"analysis try {key}'s journaled start or deadline is not the ledger's")
                if iv["end"] is None:
                    if st != "started":
                        raise chain.StopRun(f"analysis try {key} has a journaled outcome and its interval is open")
                    open_.add(key)
        self.named.audit(seen, open_)

    def _audit_debit_log(self, checks):
        """The worker debit log as a whole against the journal's worker tries and the ledger: every
        try and close marker in it a journaled worker try's with its interval, and each journaled
        worker try's parts checked against that interval (W2b-2; Dots, Dec 31 00:28 UTC, item 4)."""
        if not os.path.exists(os.path.join(self.root, "try-debits.json")):
            return
        _, log = self._debit_log()
        ts = {t["key"]: t for c in (checks or {}).values() for t in (c or {}).get("tries", [])
              if isinstance(t, dict) and t.get("worker") and isinstance(t.get("key"), str)}
        for k in set(log["tries"]) | set(log["closed"]):
            if k not in ts or self.named.interval(k) is None:
                self.pause(f"the debit log holds {k}, which no journaled worker try with an interval explains")
        for k in log["closed"]:
            if k not in log["tries"]:
                self.pause(f"the debit log closes {k} with no parts")
        for k, t in ts.items():
            if k in log["tries"]:
                self._try_debits(t, log)

    def _audit_worker_closes(self, state):
        """Read-only, before the load guard and any recovery effect (Dots, Jan 2 09:28 UTC, item
        1): each journaled worker try's close against its interval and its ownership as found.
        A settled interval needs its log's parts closed exactly at its end, with the whole log or
        the key absent refused too; a closed log over an open interval (the one transient) needs
        its decision journaled before and, where a worker was begun, its archived record settled
        and bound, with no open record."""
        checks = state.get("checks") if isinstance(state.get("checks"), dict) else {}
        ts = {t["key"]: t for c in checks.values() for t in (c or {}).get("tries", [])
              if isinstance(t, dict) and t.get("worker") and isinstance(t.get("key"), str)}
        if not ts:
            return
        _, log = self._debit_log()
        for k, t in ts.items():
            iv = self.named.interval(k)
            if iv is None:
                continue
            ds = log["tries"].get(k) or []
            if iv["end"] is not None:
                if not (ds and log["closed"].get(k) == ds[-1]["key"] and ds[-1]["until"] == iv["end"]):
                    self.pause(f"worker try {k}'s interval is settled and the debit log does not hold "
                               "its close at that endpoint")
            elif k in log["closed"]:
                bad = self._closed_open_problems(t, state)
                if bad:
                    self.pause(f"worker try {k}'s log is closed over its open interval: " + "; ".join(bad))

    def _closed_open_problems(self, t, state):
        """Why a worker try's closed log over its still-open interval is not the legitimate
        transient (the endpoint written after the worker was proved gone and archived, before the
        settle), read-only: [] when it is."""
        key, bad = t["key"], []
        if not (t.get("state") == "started" and isinstance(t.get("pending"), dict)):
            bad.append("no decision was journaled before its close")
        if self.analysis is None:
            return bad + ["this runner has no analysis worker to prove its worker gone"]
        if self.analysis.begun(key):                   # a no-worker pause needs no archive
            from experiments.stg04_3d.driver import worker as wk
            if os.path.exists(os.path.join(self.root, wk.RECORD)):
                bad.append("a worker record is still open")
            rec = self.analysis.archived_of(key)
            if rec is None:
                bad.append("its worker has no settled archived record")
            else:
                done = state.get("done") if isinstance(state.get("done"), list) else []
                processed = state.get("processed") if isinstance(state.get("processed"), list) else []
                checks = state.get("checks") if isinstance(state.get("checks"), dict) else {}
                found = self._try_of(checks, done, processed)(key)
                if found is None or self.analysis.binding_problems(
                        rec, found["save"], found["path"], found["seal"], found["prev"], t.get("t0"),
                        t.get("run", 0), t.get("ledger_interval")):
                    bad.append("its archived record is not bound to its journaled try")
        return bad

    def _check_worker_try(self, key, t, q, st, phase):
        """A worker try's own journal fields on the version-3 ledger (W2b-2): its interval's owner
        and clock anchor journaled at its reservation, its fixed deadline from its begin, each
        exactly the try's; a decision only on a started, begun try, of the worker's own shape."""
        from experiments.stg04_3d.driver import worker as wk

        def bad(why):
            raise chain.StopRun(f"worker try {key} is not well formed: {why}")
        li = t.get("ledger_interval")
        want = {"owner", "anchor"} | ({"deadline"} if phase == "begun" else set())
        if not (isinstance(li, dict) and set(li) == want and li["owner"] == self.named.owner
                and not wk.anchor_problems(li["anchor"])):
            bad("its ledger interval's owner or clock anchor")
        if phase == "begun" and li["deadline"] != t.get("deadline"):
            bad("its ledger interval's deadline is not the try's")
        if q is not None and not (st == "started" and phase == "begun" and isinstance(q, dict)
                                  and set(q) == {"state", "why", "entry"}
                                  and q["state"] in NAMED_DONE
                                  and (q["entry"] is None or (q["state"] == "passed" and isinstance(q["entry"], dict)))):
            bad("its journaled decision")

    def _check_pending(self, key, t, q, st, phase, iv):
        """A journaled decision, field by field, against the try's actual interval (Dots, 22:40
        UTC, item 2): only on a started, begun try; a pass with its pair and a finite acceptance
        time inside the interval (its start, before its deadline, and not after its recorded end);
        every other outcome with its reason; a pause with its reason and evidence."""
        def bad(why):
            raise chain.StopRun(f"analysis try {key}'s journaled decision is not well formed: {why}")

        def num(v):
            return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
        if st != "started" or phase != "begun" or iv is None or not isinstance(q, dict):
            bad("it is not on a started, begun try")
        s_ = q.get("state")
        if s_ == "paused":
            if set(q) != {"state", "why", "evidence"} or not (isinstance(q["why"], str) and q["why"]) \
                    or not isinstance(q["evidence"], dict):
                bad("a pause without its reason and evidence")
            return
        if s_ not in ("passed", "failed", "interrupted", "source changed", "predecessor changed") \
                or set(q) != {"state", "why", "at", "entry"}:
            bad("its fields")
        if not num(q["at"]) or not (iv["start"] <= q["at"]) or (iv["end"] is not None and q["at"] > iv["end"]):
            bad("its time is not inside the try's interval")
        if s_ == "passed":
            if not isinstance(q["entry"], dict) or q["why"] is not None or not q["at"] < iv["deadline"]:
                bad("a pass without its pair or an acceptance inside the bound")
        elif q["entry"] is not None or (s_ != "interrupted" and not (isinstance(q["why"], str) and q["why"])):
            bad("an outcome other than a pass with a pair, or without its reason")

    def _named_save(self):
        """A journal write of an in-process try's reservation, start or outcome, typed as for the
        chunk tries: a failed write is a LedgerStop (nothing more is settled or accepted)."""
        try:
            self._save()
        except LedgerStop:
            raise
        except Exception as e:
            raise LedgerStop(f"the analysis try's journal: {e}") from e

    def _named_fence(self, t):
        """The try's bound at each of the processor's effect points: refused at or past its fixed
        deadline (the run's one clock)."""
        def fence():
            now = self.clock()
            if not now < t["deadline"]:
                raise AnalysisBudget(f"analysis try {t['key']} reached its fixed deadline ({t['deadline']!r}; "
                                     f"seen at {now!r}) before its result was accepted")
            return now
        return fence

    def _adopt_worker_interval(self, t):
        """A worker try's interval before its recovery: a reservation the ledger began (a cut
        before its start was journaled) takes the ledger's start and deadline; a begun try must
        hold the ledger's exactly, and a decision only over an open interval (Dots, 23:36 UTC)."""
        iv = self.named.interval(t["key"])
        if iv is None:
            self.pause(f"worker try {t['key']} has no interval in the ledger")
        if t.get("ledger") == "reserved":
            t["t0"], t["deadline"], t["ledger"] = iv["start"], iv["deadline"], "begun"
            t["ledger_interval"]["deadline"] = iv["deadline"]
            self._named_save()
        elif (t.get("t0"), t.get("deadline"), t["ledger_interval"].get("deadline")) != (iv["start"], iv["deadline"], iv["deadline"]):
            self.pause(f"worker try {t['key']}'s journaled start or deadline is not the ledger's")
        if iv["end"] is not None and "pending" not in t:
            self.pause(f"worker try {t['key']}'s interval is settled with no decision: nothing is published under it")

    def _settle_open(self, t):
        iv = self.named.interval(t["key"])
        if iv is not None and iv["end"] is None:
            self.named.settle(t["key"])

    def _decide_named(self, t, state, why, entry, at):
        """A try's outcome decided durably before its interval is settled ("pending"): a pass
        carries its pair and the time its acceptance was seen inside the bound, so a cut after the
        settle is finished as decided, never inferred (Dots, 22:11 UTC, item 1)."""
        if state == "passed" and not (at is not None and at < t["deadline"]):
            raise AnalysisBudget(f"analysis try {t['key']} has no in-bound acceptance time")
        t["pending"] = {"state": state, "why": why, "at": at if at is not None else self.clock(),
                        "entry": json_copy(entry)}
        self._named_save()
        self._settle_open(t)

    def _recover_named(self, i, t, x, path, prev):
        """A started in-process try that a cut left (Dots, 22:11 UTC, item 1). Returns (entry, why)
        with the try's state set, or None when it was finished as a budget pause (no miss).
          - decided before the cut ("pending"): finished as decided, with no new work; a pass only
            when its committed pair is still exactly the one accepted in bound;
          - still open and inside its fixed deadline: the try goes on under its own interval (a
            pair not yet published may be published, under the fence), decided, then settled;
          - settled, or past its deadline, undecided: nothing it made has proof of an in-bound
            acceptance, so nothing is published or accepted under it; a budget pause, its
            records set aside, and a fresh try."""
        iv = self.named.interval(t["key"])
        if iv is None:
            self.pause(f"try {t['key']} is journaled as begun but the ledger has no interval for it")
        if t.get("ledger") == "reserved":
            t["t0"], t["deadline"], t["ledger"] = iv["start"], iv["deadline"], "begun"
            self._named_save()
        elif (t.get("t0"), t.get("deadline")) != (iv["start"], iv["deadline"]):
            self.pause(f"try {t['key']}'s journaled start or deadline is not the ledger's")
        q = t.get("pending")
        if q is not None:
            if q["state"] == "paused":
                self._pause_named(i, t, q["why"], q["evidence"])
                return None
            entry, state, why = None, q["state"], q.get("why")
            if state == "passed":                 # the committed records only: authenticate=None
                got = self.processor.adopt(i, path, x["digest"], prev, t["key"])   # never publishes
                if got is not None and json_copy(got) == q["entry"]:
                    entry = got
                else:
                    state, why = "interrupted", "its accepted pair no longer holds"
                    self.processor.set_aside(i, t["key"])
            elif state in ("failed", "interrupted"):
                self.processor.set_aside(i, t["key"])
            self._settle_open(t)                  # source / predecessor changed: as decided
            t["state"] = state
            t.pop("pending")
            return entry, why
        now = self.clock()
        if iv["end"] is not None or not now < t["deadline"]:
            self._pause_named(i, t, "a cut left it with no proof that its result was accepted within its interval",
                              {"deadline": t["deadline"], "end": iv["end"], "seen": now})
            return None
        fence = self._named_fence(t)
        entry, why, at = None, None, None
        try:
            entry = self.processor.adopt(i, path, x["digest"], prev, t["key"],
                                         authenticate=lambda: self._live_seal(x), fence=fence)
            if entry is not None:
                at = fence()
            state = "passed" if entry is not None else "interrupted"
        except AnalysisBudget as e:
            self._pause_named(i, t, str(e), {"deadline": t["deadline"], "seen": self.clock()})
            return None
        except _processing().SourceChanged as e:
            state, why = "source changed", str(e)
        except _processing().PredecessorChanged as e:
            state, why = "predecessor changed", str(e)
        if state == "interrupted":
            self.processor.set_aside(i, t["key"])
        self._decide_named(t, state, why, entry, at)   # every outcome decided before the settle
        t.pop("pending")
        t["state"] = state
        return entry, why

    def _begin_named(self, t):
        """The try's interval: its intent journaled first (ledger reserved), then begun (never over
        an interval the ledger already holds for its key), then its start and fixed deadline
        journaled (no backdating)."""
        if self.named.interval(t["key"]) is not None:
            raise chain.StopRun(f"the ledger already holds an interval for the new analysis try {t['key']}")
        iv = self.named.begin(t["key"], self.interval_s)
        if iv["end"] is not None:
            raise chain.StopRun(f"the ledger's interval for the new analysis try {t['key']} is settled")
        t["t0"], t["deadline"], t["ledger"] = iv["start"], iv["deadline"], "begun"
        if "ledger_interval" in t:
            t["ledger_interval"]["deadline"] = iv["deadline"]
        self._named_save()
        return iv

    def _pause_named(self, i, t, why, evidence):
        """A budget refusal of a begun try: the disposition journaled first (so a cut keeps it),
        then its committed records (if any) set aside so nothing is accepted, its interval settled
        once, and the typed pause journaled with its evidence; no miss is counted."""
        if (t.get("pending") or {}).get("state") != "paused":
            t["pending"] = {"state": "paused", "why": why, "evidence": evidence}
            self._named_save()
        self.processor.set_aside(i, t["key"])
        self._settle_open(t)
        t["state"], t["why"], t["evidence"] = "paused", why, evidence
        t.pop("pending")
        self._named_save()

    def _settle_named(self, t):
        """An in-process try's interval settled once (its stored end reused), or, journaled as
        reserved with no interval, recognised as never begun: returns False then."""
        iv = self.named.interval(t["key"])
        if iv is None:
            if t.get("ledger") != "reserved":
                self.pause(f"try {t['key']} is journaled as begun but the ledger has no interval for it")
            return False
        if t.get("ledger") == "reserved":
            t["t0"], t["deadline"], t["ledger"] = iv["start"], iv["deadline"], "begun"
        elif (t.get("t0"), t.get("deadline")) != (iv["start"], iv["deadline"]):
            self.pause(f"try {t['key']}'s journaled start or deadline is not the ledger's")
        if iv["end"] is None:
            self.named.settle(t["key"])
        return True

    def _load_guard(self, state):
        """On reload, before any mutation or debit: an open worker record, or a worker's started
        try, needs this runner's analysis worker, in this run's root with its budget and ledger; the
        open record must reconcile and be bound to its journaled try, and every worker's started
        try with an archived record must be bound to it too (Dots, Dec 27 04:35 and 04:56 UTC)."""
        from experiments.stg04_3d.driver import worker as wk
        checks = state.get("checks") if isinstance(state.get("checks"), dict) else {}
        worker_tries = [t for c in checks.values() for t in (c or {}).get("tries", [])
                        if isinstance(t, dict) and t.get("worker") and t.get("state") == "started"]
        opened = os.path.exists(os.path.join(self.root, wk.RECORD))
        if not (opened or worker_tries):
            return
        if self.analysis is None:
            self.pause("a worker record or a worker's try is open, and this runner has no analysis worker")
        self._analysis_checks()
        done = state.get("done") if isinstance(state.get("done"), list) else []
        processed = state.get("processed") if isinstance(state.get("processed"), list) else []
        try_of = self._try_of(checks, done, processed)
        if opened:
            self.analysis.clear(try_of)
        for t in worker_tries:
            rec = self.analysis.record_of(t.get("key"))
            found = try_of(t.get("key"))
            if rec is not None and (found is None or self.analysis.binding_problems(
                    rec, found["save"], found["path"], found["seal"], found["prev"], t.get("t0"), t.get("run", 0),
                    t.get("ledger_interval"))):
                self.pause(f"the worker record of {t.get('key')} is not bound to its journaled try")

    # -- a worker try's debits: intents kept beside the journal ----------------------------------
    DEBIT_FIELDS = frozenset({"key", "start", "until", "s"})

    def _debit_log(self):
        p = os.path.join(self.root, "try-debits.json")
        if not os.path.exists(p):
            return p, {"identity": self.identity, "tries": {}, "closed": {}}
        try:
            with open(p) as f:
                log = json.load(f)
        except (OSError, ValueError):
            self.pause("the try debit log cannot be read")
        if not (isinstance(log, dict) and set(log) == {"identity", "tries", "closed"}
                and log["identity"] == self.identity and isinstance(log["tries"], dict)
                and isinstance(log["closed"], dict)):
            self.pause("the try debit log is not this run's")
        return p, log

    def _try_debits(self, t, log):
        """Try t's logged debits, checked whole before any debit or outcome: keyed in order (the
        try's key, then its parts 1, 2, ...), finite, each from where the last ended and the first
        from the journaled start, its seconds exactly its interval; and the ledger's own takings for
        the try exactly these, under no other key and with these amounts. A log lost or damaged
        while the ledger holds a charge for the try pauses the run (Dots, Dec 27 05:21 UTC)."""
        def num(x):
            return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
        if self.named is None and (self.charged is None or self.charged_under is None):
            self.pause("a worker try's debits need the run's keyed ledger")
        key, t0 = t.get("key"), t.get("t0")
        if not (isinstance(key, str) and num(t0)):
            self.pause("a worker try in the journal has no key or start")
        ds = log["tries"].get(key, [])
        bad = [] if isinstance(ds, list) else ["not a list"]
        start = t0
        for n, d in enumerate(ds if not bad else []):
            want = key if n == 0 else f"{key}/part-{n}"
            fields = self.DEBIT_FIELDS | ({"final"} if isinstance(d, dict) and "final" in d else set())
            if not (isinstance(d, dict) and set(d) == fields and d.get("final", True) is True
                    and (self.named is not None or "final" not in d) and d["key"] == want
                    and all(num(d[k]) for k in ("start", "until", "s")) and d["start"] == start
                    and d["until"] >= d["start"] and d["s"] == d["until"] - d["start"]):
                bad.append(f"entry {n}")
                break
            start = d["until"]
        if not bad and key in log["closed"] and not (ds and log["closed"][key] == ds[-1]["key"]):
            bad.append("its close marker does not name its last interval")
        if not bad and self.named is not None:
            # the closing part is marked as such, distinct from every pre-release part, and is never
            # the first: a normal finish writes a part before the release and the closing one after
            # it (Dots, Jan 2 09:58 UTC, item 2)
            finals = [n for n, d in enumerate(ds) if "final" in d]
            if key in log["closed"]:
                if finals != [len(ds) - 1] or len(ds) < 2:
                    bad.append("its close does not name a closing part written after a pre-release part")
            elif finals:
                bad.append("a closing part with no close marker")
        if not bad and self.named is not None:          # evidence inside the try's one interval
            iv = self.named.interval(key)
            last = self.named.last_accepted()
            if iv is None:
                if ds:
                    bad.append("a logged part with no interval behind it")
            elif iv["start"] != t0:
                bad.append("the try's start is not its interval's")
            elif ds and not (ds[-1]["until"] <= last and (iv["end"] is None or ds[-1]["until"] <= iv["end"])):
                bad.append("a part ends after the ledger's last accepted time or the interval's end")
            elif iv["end"] is not None and key not in log["closed"]:
                bad.append("the interval is settled and the log is open")
            elif iv["end"] is not None and ds[-1]["until"] != iv["end"]:
                bad.append("the interval is settled at another endpoint than the log's close")
        if not bad and self.named is None:
            logged = {d["key"]: d["s"] for d in ds}
            extra = [k for k in self.charged_under(key) if k not in logged]
            if extra:
                bad.append(f"the ledger took {extra[0]} with no logged intent")
            for k, s in logged.items():
                got = self.charged(k)
                if got is not None and got != s:
                    bad.append(f"the ledger took {k} at another amount")
        if bad:
            self.pause(f"the debit log of try {key} does not hold: " + "; ".join(bad))
        return list(ds)

    def _debit(self, t, end, log=None, close=False):
        """One more interval of a worker try, from where the last ended to `end`: its intent (key,
        start, end, seconds) written to the run's debit log first, then the keyed ledger charged.
        The log stands apart from the journal, so a refused reload keeps its intents too, and a
        replay after any cut charges each interval once with its own fixed seconds."""
        p, log = log or self._debit_log()
        ds = self._try_debits(t, log)
        if t["key"] in log["closed"]:
            self.pause(f"try {t['key']} is closed: no interval is added after its close")
        key = t["key"] if not ds else f"{t['key']}/part-{len(ds)}"
        start = ds[-1]["until"] if ds else t["t0"]
        until = max(float(end), start)
        d = {"key": key, "start": start, "until": until, "s": until - start}
        if close and self.named is not None:
            d["final"] = True                     # the closing part, explicitly
        log["tries"][t["key"]] = ds + [d]
        if close:                                 # the close marker and its interval, in one write
            log["closed"][t["key"]] = key
        from experiments.stg04_3d.driver import worker as wk
        wk._atomic_json(p, log)
        self._hook("intent-written")
        if self.named is None:
            self.charge(d["s"], d["key"])              # on the version-3 ledger the log is evidence only

    def worker_debits(self, key):
        return list(self._debit_log()[1]["tries"].get(key, []))

    def _charge_worker_try(self, t):
        """Everything a worker try has cost up to now: its logged debits replayed where the
        ledger has not taken them, then the time since the last one, under its next key."""
        p, log = self._debit_log()
        for d in self._try_debits(t, log):
            if self.named is None and self.charged(d["key"]) is None:
                self.charge(d["s"], d["key"])
        if self.named is not None and t["key"] in log["closed"]:
            return                                     # closed: nothing is added after its close
        self._debit(t, self.clock(), (p, log))

    def _close_worker_try(self, t):
        """The end of a worker try's accounting, marked explicitly (Dots, Dec 27 05:46 UTC, item
        2): after its final journal save returns, the clock is read and the interval to then is
        written with the try's close marker in one write of the debit log, then charged. Nothing
        is inferred from timestamps: a try with no close marker is not closed, whatever its last
        interval says, and is closed once, on reload to the reload's clock (more, never less); a
        marker whose interval the ledger has not taken is charged on replay."""
        p, log = self._debit_log()
        ds = self._try_debits(t, log)
        if self.named is not None:
            iv = self.named.interval(t["key"])
            if t["key"] not in log["closed"]:
                if iv is None or iv["end"] is not None:
                    self.pause(f"try {t['key']}'s interval is missing or settled with its log open")
                self._debit(t, self.clock(), (p, log), close=True)   # the endpoint, written first
                p, log = self._debit_log()
                ds = self._try_debits(t, log)
                iv = self.named.interval(t["key"])
            until = ds[-1]["until"]
            if iv["end"] is None:
                # the one transient allowed: the endpoint written, the settle not yet; only with
                # the try's decision, at the logged endpoint the ledger had already accepted
                if t.get("state") == "started" and "pending" not in t:
                    self.pause(f"try {t['key']}'s log is closed with no decision")
                if self.analysis is not None and self.analysis.begun(t["key"]):
                    rec = self.analysis.record_of(t["key"])
                    if rec is None or rec.get("state") != "settled" or os.path.exists(os.path.join(self.root, "worker.json")):
                        self.pause(f"try {t['key']}'s log is closed and its worker is not proved gone and archived")
                if not (iv["start"] <= until <= self.named.last_accepted()):
                    self.pause(f"try {t['key']}'s logged endpoint is outside its interval")
                self.named.settle(t["key"], until)
            elif iv["end"] != until:
                self.pause(f"try {t['key']}'s interval is settled at another endpoint than its log's close")
            return
        for d in ds:
            if self.charged(d["key"]) is None:
                self.charge(d["s"], d["key"])
        if t["key"] not in log["closed"]:
            self._debit(t, self.clock(), (p, log), close=True)

    def worker_closed(self, key):
        return key in self._debit_log()[1]["closed"]

    def _check_worker_closed(self, t):
        """A worker try's accounting, authenticated as closed (Dots, Dec 27 06:11 UTC, item 2):
        the whole debit log checked against the ledger as it is on disk now (every ledger query
        re-reads and checks the ledger file), a close marker naming the try's last interval, and
        every logged interval taken by the ledger at exactly its amount. Read-only; anything else
        pauses the run, so nothing is released and no success is returned over it."""
        try:
            _, log = self._debit_log()
            ds = self._try_debits(t, log)
            if t["key"] not in log["closed"]:
                self.pause(f"try {t['key']}'s accounting is not closed")
            if self.named is not None:
                iv = self.named.interval(t["key"])
                short = [] if iv is not None and iv["end"] == ds[-1]["until"] else [t["key"]]
            else:
                short = [d["key"] for d in ds if self.charged(d["key"]) != d["s"]]
        except ValueError as e:                    # the ledger on disk does not hold
            self.pause(f"the run's ledger does not hold: {e}")
        if short:
            self.pause(f"try {t['key']}'s interval {short[0]} is logged but not taken by the ledger")

    def _worker_outcome(self, call):
        """(state, why, entry) of a worker try's run or recovery; a death or a pause passes on."""
        from experiments.stg04_3d.driver import analysis_worker as aw
        pr = _processing()
        try:
            entry = call()
            return ("passed" if entry else "interrupted"), None, entry
        except (SimulatedCrash, chain.StopRun):
            raise
        except aw.NotLaunched as e:
            return "not launched", str(e), None
        except aw.WorkerPaused as e:           # a typed pause after the spawn: no miss
            return "paused", str(e), None
        except pr.SourceChanged as e:
            return "source changed", str(e), None
        except pr.PredecessorChanged as e:
            return "predecessor changed", str(e), None
        except Exception as e:                 # the try's own failure: one miss
            return "failed", str(e) or type(e).__name__, None

    def _finish_worker_try(self, i, c, t, state, why, entry):
        """A worker try's end, in an order every cut can resume: the decision is journaled (the try
        still started), its records are set aside on a miss, the time so far is debited, the
        worker's record is settled and closed, the cleanup is debited, and only then the outcome,
        its pair entry and any terminal verdict are saved together."""
        if "pending" not in t:
            t["pending"] = {"state": state, "why": why, "entry": entry}
            self._save()
        self._hook("decided")
        p = t["pending"]
        if p["state"] in ("failed", "interrupted", "predecessor changed"):
            self.processor.set_aside(i, t["key"])      # records with no on-time receipt, or no predecessor
        if self.named is not None and t["key"] in self._debit_log()[1]["closed"] \
                and (self.named.interval(t["key"]) or {}).get("end", 0) is None:
            bad = self._closed_open_problems(t, {"checks": self.checks, "done": self.done,
                                                 "processed": self.processed})
            if bad:                                    # before anything is released or archived
                self.pause(f"try {t['key']}'s log is closed over its open interval: " + "; ".join(bad))
        self._charge_worker_try(t)
        self._hook("debited")
        self.analysis.release(t["key"])                # owners proved gone, settled and archived
        self._hook("released")
        if self.named is not None and p["state"] != "paused" and self.analysis.begun(t["key"]) \
                and self.analysis.record_of(t["key"]) is None:
            # a worker was begun for it and no authenticated terminal record (open and reconciled,
            # or archived settled) proves it gone: nothing is closed, settled or launched over it
            self.pause(f"try {t['key']}'s worker record is missing although a worker was begun: "
                       "whether it is gone is unknown")
        if self.named is not None:
            # the closing transaction (Dots, 23:36 UTC, item 2): an accepted clock reading, the
            # final log part with its closing marker, the interval settled exactly there, then the
            # journaled outcome (with any replay it owes)
            self._close_worker_try(t)
            self._hook("worker-closed")
        else:
            self._charge_worker_try(t)                 # the release and archive, charged too
        t.pop("pending")
        t["state"] = p["state"]
        t["why"] = p["why"] or t.get("why")
        if p["entry"]:
            self.processed.append(p["entry"])
        if p["entry"]:
            c["pair_of"] = {"try": t["key"], "kind": "worker"}
        if p["state"] == "source changed":
            c["terminal"], c["final"] = p["why"], True
        if p["state"] == "predecessor changed" and self.named is not None:
            c["replay"] = True                         # owed until the prefix drop is journaled
        self._save()                                   # outcome, entry and verdict together
        self._hook("processed")
        if self.named is None:
            self._close_worker_try(t)                  # the final save's own time, charged too

    def _analysis_clear(self):
        """Before any launch, adoption, release or success: no worker record of the analysis is
        left unresolved (overlap step 2b-1; Dots' Crosswalk answers, Dec 26 16:12 and 16:25 UTC)."""
        from experiments.stg04_3d.driver import worker as wk
        if self.analysis is None:
            # whatever callbacks this process was given, an open worker record of this run, or a
            # try a worker made, is never passed over (Dots, Dec 27 04:13 UTC, item 3)
            if os.path.exists(os.path.join(self.root, wk.RECORD)):
                self.pause("a worker record is open, and this runner has no analysis worker to resolve it")
            return
        self._analysis_checks()
        self.analysis.clear(self._try_of(self.checks, self.done, self.processed))

    def _try_of(self, checks, done, processed):
        def try_of(key):
            for save, c in checks.items():
                for t in c.get("tries", []):
                    if t.get("key") == key:
                        i = int(save)
                        if i >= len(done):
                            return None
                        prev = processed[i - 1] if 0 < i <= len(processed) else None
                        if t.get("worker") and "prev" in t:   # the predecessor it was begun on
                            prev = t["prev"]
                        return {"save": i, "t": t, "seal": done[i].get("digest"),
                                "path": self._abs(done[i]["path"]), "prev": prev}
            return None
        return try_of

    def _process_through(self, k):
        """Process saves len(processed) .. k in order, each under the check rule, made durable
        (Dots, Dec 26 09:57 UTC, item 1): every try is journaled as started, with its own charge
        key, before it runs, and its outcome after; a save has at most two tries, "first" and
        "retry", across any number of restarts. A try a death left started is reconciled first:
        a pair it committed that holds is adopted, otherwise the try counts as interrupted (a miss,
        as a killed pass is in chain.Driver). Its time is charged once, under its key. Two misses
        are a terminal failure, kept in the journal. A dump that no longer matches its seal stops
        the run at once, with no records and no next chunk."""
        if self.processor is None:
            return
        self._analysis_clear()                    # no adoption or new try over an unresolved worker
        for key in sorted(self.checks, key=int):
            if self.checks[key].get("terminal"):
                kind = Terminal if self.checks[key].get("final") else chain.Failure
                raise kind(f"the analysis of save {key} failed: {self.checks[key]['terminal']}")
        # the whole held prefix first, before any recovery or next analysis, also when no new try
        # is due (Dots, Dec 27 06:11 UTC, item 1): its earliest pair that does not hold, with
        # everything after it, is dropped and remade from the dumps, or the run stops before any
        # change when a released save is in that suffix; then tries orphaned by that drop end,
        # with their own predecessors kept, charged and archived, before anything is remade
        m = self._prefix_problems(len(self.processed) - 1)
        if m is not None:
            self._drop_from(m)
        # a replay a decided predecessor change owes, journaled with its outcome and cleared only
        # in the same write as the prefix drop: a cut between them still replays (Dots, 23:05 UTC)
        for key in sorted(self.checks, key=int):
            if self.checks[key].get("replay"):
                if len(self.processed) > int(key) - 1:
                    self._drop_from(int(key) - 1)
                else:
                    self.checks[key].pop("replay")
                    self._save()
        self._finish_orphaned_worker_tries()
        while len(self.processed) <= k:
            self._finish_orphaned_worker_tries()
            i = len(self.processed)
            x = self.done[i]
            prev = self.processed[-1] if self.processed else None
            path = self._abs(x["path"])
            c = self.checks.setdefault(str(i), {"tries": [], "terminal": None})
            replay = False
            if self.named is not None:                # journaled but never begun: no try, no miss
                gone = [t for t in c["tries"] if t["state"] == "started"
                        and t.get("ledger") == "reserved" and self.named.interval(t["key"]) is None
                        and not (t.get("worker") and self.analysis is not None and self.analysis.begun(t["key"]))]
                if gone:
                    c["tries"] = [t for t in c["tries"] if t not in gone]
                    self._save()
            for t in c["tries"]:
                if t["state"] == "started" and t.get("worker"):   # a worker's try a death left open
                    if self.analysis is None:
                        self.pause(f"try {t['key']} was a worker's, and this runner has no analysis worker")
                    if "pending" in t:                # decided before the death: finish it as decided,
                        q = t["pending"]              # a pass only with its whole proof still in place
                        if q["state"] == "passed":
                            bad = self._worker_proof_problems(i, x, prev, t, q["entry"])
                            if bad:
                                t["pending"] = q = {"state": "failed", "entry": None,
                                                    "why": "the try's pass has no whole proof: " + "; ".join(bad)}
                                self._save()
                        state, why, entry = q["state"], q["why"], q["entry"]
                    else:                             # eligible only with authenticated evidence
                        v3 = {}
                        if self.named is not None:
                            self._adopt_worker_interval(t)
                            v3 = {"ledger": t["ledger_interval"]}
                        state, why, entry = self._worker_outcome(lambda t=t, x=x: self.analysis.recover(
                            i, path, x["digest"], prev, t["key"], authenticate=lambda: self._live_seal(x),
                            t0=t["t0"], run=t.get("run", 0), **v3))
                    self._finish_worker_try(i, c, t, state, why, entry)
                    if state == "source changed":
                        raise Terminal(f"the analysis of save {i} stopped: {why}")
                    replay = replay or state == "predecessor changed"
                    continue
                if t["state"] == "started":           # a death left this try open
                    if self.named is not None:
                        got = self._recover_named(i, t, x, path, prev)
                        if got is None:               # finished as a budget pause: no miss
                            continue
                        entry, why = got
                    else:
                        entry, why = None, None
                        try:
                            entry = self.processor.adopt(i, path, x["digest"], prev, t["key"],
                                                         authenticate=lambda x=x: self._live_seal(x))
                            t["state"] = "passed" if entry else "interrupted"
                        except _processing().SourceChanged as e:
                            t["state"], why = "source changed", str(e)
                        except _processing().PredecessorChanged as e:
                            t["state"], why = "predecessor changed", str(e)
                    t["why"] = why or t.get("why")
                    if self.charge is not None and self.named is None:   # charged once, under its key
                        self.charge(max(0.0, self.clock() - t["t0"]), t["key"])
                    if entry:
                        self.processed.append(entry)
                        c["pair_of"] = {"try": t["key"], "kind": "in-process"}
                    if t["state"] == "source changed":
                        c["terminal"], c["final"] = why, True
                        self._save()
                        raise Terminal(f"the analysis of save {i} stopped: {why}")
                    if t["state"] == "predecessor changed":
                        c["replay"] = True            # owed until the prefix drop is journaled
                    self._save()
                    replay = replay or t["state"] == "predecessor changed"
            if replay:
                self._hook("replay-owed")
                self._drop_from(i - 1)               # the save before no longer holds: replay it
                continue
            if len(self.processed) > i:
                continue
            tries = c["tries"]
            run = len(self.failures)                  # tries count afresh after the run's retry
            # a budget pause is neither a miss nor an attempt: the next try is still "first"
            this_run = [t for t in tries if t.get("run", 0) == run and t["state"] not in ("paused", "not launched")]
            if len([t for t in this_run if t["state"] in ("failed", "interrupted")]) >= 2:
                c["terminal"] = "; ".join(t.get("why") or t["state"] for t in tries)
                self._save()
                raise chain.Failure(f"the analysis of save {i} failed twice: {c['terminal']}")
            attempt = "first" if not this_run else "retry"
            n = len(tries) + 1                        # a replay after a damaged record is a new try
            if prev is not None and self._pair_problems(i - 1, prev,
                                                        self.processed[-2] if len(self.processed) > 1 else None):
                self._drop_from(i - 1)                # the save before no longer holds: replay it
                continue
            if self.analysis is not None and self.named is None and not self.analysis.can_start(self.remaining_s()):
                # checked just before the durable start: nothing is journaled, no miss is counted
                self.pause("too little time left on the run's budget for the analysis worker")
            if self.analysis is not None and self.named is not None \
                    and not self.analysis.can_start(min(eo.DAY_S, self.named.left())):
                raise AnalysisBudget(f"too little time left on the run's budget for the analysis worker "
                                     f"of save {i}")
            if self.named is not None and self.analysis is None and not self.named.left() > 0:
                # the run's budget, before anything is journaled: no try, no processor work, no miss
                raise AnalysisBudget(f"no time left on the run's budget for the analysis of save {i}")
            t = {"attempt": attempt, "key": f"process-{i}-{n}-{attempt}", "state": "started", "t0": self.clock(),
                 "run": run}
            if self.analysis is not None:
                t["worker"], t["prev"] = True, prev
            if self.named is not None:
                t["t0"], t["ledger"] = None, "reserved"
                if self.analysis is not None:         # the interval's owner and clock anchor, bound
                    t["ledger_interval"] = {"owner": self.named.owner, "anchor": self.named.anchor()}
            tries.append(t)
            if self.named is not None:
                self._named_save()                    # the intent, before any work
                self._hook("process-reserved")
                iv = self._begin_named(t)             # then its interval, before any work
                why = "its interval began with too little time on the run's budget"
                if self.analysis is not None and not self.analysis.can_start(iv["deadline"] - iv["start"]):
                    # a worker's: decided, its log closed and its interval settled at that endpoint,
                    # with no record, no launch and no miss (Dots, 00:28 UTC, item 1)
                    self._finish_worker_try(i, c, t, "paused", why, None)
                    raise AnalysisBudget(f"too little time left on the run's budget for the analysis of save {i}")
                if not iv["deadline"] > iv["start"]:
                    self._pause_named(i, t, why, {"start": iv["start"], "deadline": iv["deadline"]})
                    raise AnalysisBudget(f"too little time left on the run's budget for the analysis of save {i}")
            else:
                self._save()                          # the intent, before any work
            self._hook("process-started")
            if self.analysis is not None:
                v3 = {}
                if self.named is not None:
                    a_now = self.named.anchor()
                    if a_now != t["ledger_interval"]["anchor"]:
                        # another boot (or anchor) than the try's: no worker is started under it
                        self._finish_worker_try(i, c, t, "paused", "the ledger's clock anchor is not the try's", None)
                        self.pause(f"try {t['key']}'s clock anchor is not the ledger's now: no worker is started")
                    v3 = {"ledger": t["ledger_interval"], "admit": lambda: self.named.admit(t["key"]),
                          "peek": self.named.peek}
                state, why, entry = self._worker_outcome(lambda: self.analysis.run(
                    i, path, x["digest"], prev, t["key"], authenticate=lambda: self._live_seal(x),
                    started=t["t0"], run=run, **v3))
                self._finish_worker_try(i, c, t, state, why, entry)
                if state == "source changed":
                    raise Terminal(f"the analysis of save {i} stopped: {why}")
                if state == "predecessor changed":
                    self._drop_from(i - 1)
                elif state == "not launched":     # journaled, never begun: no miss, and nothing runs
                    self.pause(why)
                continue
            changed, pred = None, False
            kw = {"fence": self._named_fence(t)} if self.named is not None else {}
            at = None
            try:
                entry = self.processor.run(i, path, x["digest"], prev, attempt=t["key"],
                                           authenticate=lambda: self._live_seal(x), **kw)
                if self.named is not None:
                    at = kw["fence"]()                # before the result is accepted: its witness
                why = None
            except AnalysisBudget as e:
                self._pause_named(i, t, str(e), {"deadline": t["deadline"], "seen": self.clock()})
                raise
            except (SimulatedCrash, chain.StopRun):
                raise
            except Exception as e:
                entry, why = None, str(e) or type(e).__name__
                if isinstance(e, _processing().SourceChanged):
                    changed = e
                elif isinstance(e, _processing().PredecessorChanged):
                    if self.named is not None:
                        pred = True
                    else:
                        t["state"], t["why"] = "predecessor changed", why
            if self.named is not None:                # every outcome: its interval settled once
                # every outcome decided durably before the interval is settled (a pass with its
                # in-bound acceptance time), so no cut erases which it was (22:11, 22:40 UTC)
                state = ("source changed" if changed is not None else "predecessor changed" if pred
                         else "passed" if entry is not None else "failed")
                self._decide_named(t, state, why, entry, at)
                t.pop("pending")
                if pred:
                    t["state"], t["why"] = "predecessor changed", why
            elif self.charge is not None:             # every outcome is charged under its key
                self.charge(max(0.0, self.clock() - t["t0"]), t["key"])
            self._hook("process-charged")
            if changed is not None:
                t["state"], t["why"] = "source changed", why
                c["terminal"], c["final"] = why, True
                self._save()
                raise Terminal(f"the analysis of save {i} stopped: {why}") from changed
            if t["state"] == "predecessor changed":
                c["replay"] = True                    # the replay owed, journaled with the outcome
                self._save()
                self._hook("replay-owed")
                self._drop_from(i - 1)                # its prefix drop clears it in the same write
                continue
            if entry is None:
                t["state"], t["why"] = "failed", why
                self.processor.set_aside(i, t["key"])  # its committed records, if any
            else:
                t["state"] = "passed"
                self.processed.append(entry)
                c["pair_of"] = {"try": t["key"], "kind": "in-process"}
            if self.named is not None:
                t.pop("pending", None)
                self._named_save()                    # outcome and pair entry together
            else:
                self._save()
            self._hook("processed")

    def _drop_from(self, m):
        """Pairs from save m on no longer hold: set aside and dropped from the prefix, to be made
        again from their dumps. Where a save in that suffix has been released there is nothing to
        make it again from: the run fails, and nothing is set aside (Dots, Dec 26 11:16 UTC)."""
        lost = [x["i"] for x in self.done[m:len(self.processed)] if (x.get("released") or {}).get("state") in ("deleted", "partial")]
        if lost:
            raise Terminal(f"a processed record was lost after its dump was deleted (save {lost[0]})")
        for k in range(m, len(self.processed)):
            self.processor.set_aside(k, "unverified")
            (self.checks.get(str(k)) or {}).pop("pair_of", None)
        del self.processed[m:]
        (self.checks.get(str(m + 1)) or {}).pop("replay", None)   # the owed replay, done in this write
        self._save()

    def _live_seal(self, x):
        """The save's live files against its journaled seal, just before either pass reads it."""
        from experiments.stg04_3d.driver import dump_seal as ds
        p, _ = ds.authenticate(self.root, self._abs(x["path"]), x["digest"], self.identity.get("binary_sha256"))
        return p

    # -- the run's failure rule (plan section 3; chain.Driver as the oracle) ------------------
    def _ended(self):
        if len(self.failures) >= 2:
            raise Terminal("second failure: " + self.failures[-1]["why"])

    def _settle(self):
        """Entering a run that has ended: the launch a death may have left open is reconciled,
        charged once and closed, and the volume inventoried, with no new launch or analysis
        (Dots, 14:25 UTC, item 1). The second-failure verdict stands even when that cleanup
        cannot finish; the open marker is then kept and the reason is given beside the verdict."""
        if len(self.failures) < 2:
            return
        n = len(self.sched["saves"])
        i = ss.next_index(self.sched, [x["i"] for x in self.done]) if len(self.done) < n else n - 1
        try:
            self._recover(self.adapter_for(i))
        except chain.StopRun as e:
            raise Terminal("second failure: " + self.failures[-1]["why"]
                           + f"; the last launch is not yet settled: {e}") from e
        self._ended()

    def _record_failure(self, e, attempt, save=True):
        if attempt is not None and attempt in [x.get("attempt") for x in self.failures]:
            e.recorded = True
            return
        self.failures.append({"why": str(e) or type(e).__name__, "t": self.clock(), "saves": len(self.done),
                              "processed": len(self.processed), "attempt": attempt})
        self._clear_check_verdicts()
        if save:
            self._save()
        e.recorded = True

    def _clear_check_verdicts(self):
        for c in self.checks.values():
            if c.get("terminal") and not c.get("final"):
                c.setdefault("retried", []).append(c["terminal"])
                c["terminal"] = None

    def _fail(self, e):
        """Journal a failure. The first is the run's one retry: the next step resumes from the last
        verified save (a launch's dumps are already evidence), and an analysis that missed twice
        gets two fresh tries from its dump; its earlier tries and verdict stay in the journal. The
        second failure ends the run."""
        if not getattr(e, "recorded", False):
            self._record_failure(e, None)
        self._ended()

    def advance(self):
        """One step under the failure rule: a failure is journaled and the next call is the
        retry; a second failure, or a terminal one, raises Terminal. Returns what step() returns,
        or None after a journaled first failure."""
        self._settle()
        try:
            return self.step()
        except Terminal:
            raise
        except chain.Failure as e:
            self._fail(e)
            return None

    def finish(self):
        """The final drain under the same failure rule (chain.Driver's drain: one failure retried,
        a second one ends the run)."""
        while True:
            self._settle()
            try:
                return self.drain()
            except Terminal:
                raise
            except chain.Failure as e:
                self._fail(e)

    def drain(self):
        """The final drain: every save processed, in order."""
        if self.processor is not None:
            self._analysis_clear()
            self._recover(self.adapter_for(len(self.sched["saves"]) - 1))
            self._ended()
            bad3 = self._condition3_problems()
            if bad3:
                self.pause("condition 3 unresolved: " + "; ".join(bad3))
            self._process_through(len(self.done) - 1)
            for k in range(1, len(self.done) - 1):    # the processed transients the steps left
                self._release_save(k)
            if len(self.processed) < len(self.done) or self._prefix_problems(len(self.done) - 1) is not None:
                self.pause("the drain left saves unprocessed")
            owed = self._eligible_unreleased(len(self.done) - 1)
            if owed:
                self.pause(f"condition 3: saves {owed} are allowed to be released and are not")

    # -- one launch ------------------------------------------------------------------------
    def _promoted(self, attempt):
        """Whether a save or the resume came from this attempt's directory (a durable promotion)."""
        d = self._rel(attempt).rstrip("/") + "/"
        paths = [x["path"] for x in self.done] + ([self.resume["path"]] if self.resume else [])
        return any(p.startswith(d) for p in paths)

    def _recover(self, a):
        self._finish_release(a)
        found = a.reconcile()
        owned = None
        if self.tries is not None:
            # the actual record (reconcile has proved its launch gone, or raised) authenticated
            # against the journal's open try and the ledger before anything is recorded from it
            # (tries.Tries.recover; Dots, 21:43 UTC, item 3)
            owned = self.tries.recover(found.get("try") if found else None, record=bool(found))
        if found:
            paused = self._paused_in_journal(found)
            x = next((x for x in self.interrupted if x.get("attempt") == found["attempt"]), None)
            if x is None:
                self.interrupted.append(found)
            else:
                x.update({k: v for k, v in found.items() if k not in x})
            if found.get("prelaunch") or found.get("paused") or paused:
                # refused at the launch boundary (no process ever started), or a typed pause the
                # controller recorded after the launch: neither is a scientific miss (22:11 UTC)
                pass
            elif not self._promoted(found["attempt"]):
                # a launch the process died in before promoting is the run's failure, counted
                # once under its attempt id however many times recovery runs (chain.Driver's
                # killed driver; Dots, 14:03 UTC, item 1). A cut after promotion is not.
                self._record_failure(chain.Failure(f"an interrupted launch ({self._rel(found['attempt'])}) "
                                                   "was not promoted"), found["attempt"], save=False)
            self._save()
            if self.charge is not None and self.tries is None:
                self.charge(found["charge_s"], found["attempt"])
        if owned == "owned":
            self.tries.settle()
        # an earlier process's unfinished classification, and anything on the volume it never
        # recorded: kept, never promoted
        self.evidence += [x for x in self.pending if x not in self.evidence]
        self.pending = []
        self.held += [x for x in self.verified if x not in self.held]
        self.verified = {}
        known = self._known()
        self.evidence += sorted(self._rel(p) for p in a.scan() if self._rel(p) not in known)
        self._save()
        if found and not a.close_attempt():
            # a close that does not confirm keeps the marker; nothing launches until it is closed
            # (Dots, 14:46 UTC)
            self.pause(f"the attempt {self._rel(found['attempt'])} could not be closed: its processes "
                       "may still run or cannot all be listed")
        if a.current_attempt() is not None:
            self.pause("an attempt's in-flight record is still open")

    def complete(self):
        """True once every save is done and nothing is left open: an attempt a crash left after
        the last promotion is reconciled, charged once and closed, and the volume inventoried."""
        a = self.adapter_for(len(self.sched["saves"]) - 1)
        self._analysis_clear()                    # no success over an unresolved worker
        self._recover(a)
        from experiments.stg04_3d.driver import worker as wk
        if os.path.exists(os.path.join(self.root, wk.RECORD)):
            return False                          # a worker record not yet settled and closed
        return len(self.failures) < 2 and len(self.done) == len(self.sched["saves"]) and a.current_attempt() is None \
            and self.releasing is None and not self._condition3_problems() \
            and not self._eligible_unreleased(len(self.done) - 1) \
            and (self.processor is None or (len(self.processed) == len(self.done)
                                            and self._prefix_problems(len(self.done) - 1) is None))

    def step(self):
        """One launch. Returns the save index completed, or None when only a checkpoint moved."""
        if len(self.done) >= len(self.sched["saves"]):
            raise ValueError("every save is done; call complete()")
        i = ss.next_index(self.sched, [x["i"] for x in self.done])
        a = self.adapter_for(i)
        self._analysis_clear()                    # the worker's ownership first, before any release
        self._recover(a)
        self._ended()                             # a third launch is never made
        bad3 = self._condition3_problems()
        if bad3:
            self.pause("condition 3 unresolved: " + "; ".join(bad3))
        if self.processor is not None and i >= 2:
            self._process_through(i - 2)          # condition 2: every save through i - 2
            for k in range(1, i - 1):             # condition 3: processed transients, under the gate
                self._release_save(k)
            if self._prefix_problems(i - 2) is not None or len(self.processed) < i - 1:
                self.pause("condition 2 does not hold after the releases")
            owed = self._eligible_unreleased(i - 2)
            if owed:
                self.pause(f"condition 3: saves {owed} are allowed to be released and are not")
        bad = self._schedule_problems()
        if bad:
            self.pause("segment 2: " + "; ".join(bad))
        if self.tries is not None:
            # one try, reserved and begun before its preflight; its fixed deadline is the chunk's
            # only bound (W2)
            self.tries.reserve()
            iv = self.tries.begin(self.interval_s)
            a.try_key = self.tries.key
            t0, deadline = iv["start"], iv["deadline"]
        else:
            t0 = self.clock()
            left = self.remaining_s() if self.remaining_s is not None else self.interval_s
            if left <= 0:
                self.pause("no time left on the run's budget for another segment-2 chunk")
            deadline = t0 + min(left, self.interval_s)
        self.deadline_now = deadline
        r = self.resume
        src = self._abs(r["path"])
        try:                                          # the preflight: a refusal settles a v3 try
            if self.tries is not None and iv["cap_s"] <= 0:
                self.pause("no time left on the run's budget for another segment-2 chunk")
            if self.gate is not None:
                self.gate()
            bad = self._resume_problems(r, a)
            if bad:
                self.pause(f"segment-2 resume {r['path']} cannot be resumed from: {'; '.join(bad)}")
            if self.clock() >= deadline:
                self.pause("the gate and the resume's checks used up the time left")
            if a.current_attempt() is not None:       # never launch over an open attempt
                self.pause("an attempt's in-flight record is still open")
            from experiments.stg04_3d.driver import worker as wk
            if os.path.exists(os.path.join(self.root, wk.RECORD)):
                self.pause("an analysis worker's record is not yet settled and closed")
            interval = max(0.0, deadline - self.clock())
            if self.tries is not None:
                interval = min(interval, self.tries.admit())   # the ledger's launch gate
                self.tries.own()                      # the launch intent, before any process effect
        except LedgerStop:
            raise                                     # nothing can be settled
        except BaseException:
            if self.tries is not None and self.tries.state["open"] is not None \
                    and self.tries.state["open"]["state"] == "begun":
                self.tries.settle()                   # no launch: the preflight's own time, once
            raise
        key = None
        crashed = False
        try:
            try:
                out = a.invoke(src, interval)
            except OpenAttempt:
                crashed = True                        # refused before launch: no close
                if self.tries is not None:
                    self.tries.settle()               # the adapter's typed proof that nothing launched
                raise
            except chain.CleanupIncomplete as e:      # containment: a pause, the attempt left open,
                crashed = True                        # nothing charged, closed or promoted here
                try:
                    if self.tries is not None:
                        self._note_pause(a, e)        # the containment pause, on its own record
                    if hasattr(a, "defer_charge") and self.tries is None:
                        a.defer_charge(t0)
                    known = self._known()
                    self.evidence += sorted(self._rel(p) for p in a.scan() if self._rel(p) not in known)
                    self._save()
                except Exception as w:                # the pause stands if its notes fail (08:57 UTC)
                    raise chain.CleanupIncomplete(f"{e} (its notes could not be recorded: {w})") from e
                raise
            except chain.StopRun:                     # the run stopped: never a chunk failure
                try:
                    key = a.current_attempt()
                    known = self._known()
                    self.evidence += sorted(self._rel(p) for p in a.scan() if self._rel(p) not in known)
                    self._save()
                except Exception:
                    pass
                raise
            except Exception as e:
                key = a.current_attempt()
                known = self._known()
                self.evidence += sorted(self._rel(p) for p in a.scan() if self._rel(p) not in known)
                self._save()
                raise chain.Failure(f"segment-2 chunk {i} failed: {e}") from e
            key = a.current_attempt()
            self.pending = [self._rel(p) for _, _, p in out.dumps]
            # anything else the launch left in the volume (a partial or unrecognised dump): kept
            # as evidence, and the launch cannot be promoted (Dots' 14:29 UTC review, item 5)
            known = self._known()
            extra = sorted(self._rel(p) for p in a.scan() if self._rel(p) not in known)
            self.evidence += extra
            self._save()                                  # the inventory, before anything else
            self._hook("inventory")
            if extra:
                raise chain.Failure(f"segment-2 chunk {i} left unrecognised output {extra}")
            failed = []
            for rel in list(self.pending):
                h = None
                for _ in range(2):
                    try:
                        h = self.verify(self._abs(rel))
                    except chain.StopRun:
                        raise
                    except Exception:
                        h = None
                    if h:
                        break
                self.pending.remove(rel)
                if h:
                    self.verified[rel] = dict(h)
                else:
                    self.evidence.append(rel)
                    failed.append(rel)
                self._save()
                self._hook("verify")
            if failed:          # a failed peer: nothing this launch wrote is promoted
                raise chain.Failure(f"segment-2 chunk {i}: {failed} failed verification")
            new = self._select(i, r)
            x = new["path"]
            try:
                new["digest"] = a.seal(self._abs(x), self.verified[x])
            except chain.StopRun:
                raise                                 # a run stop, not a sealing failure
            except Exception as e:
                self.verified.pop(x, None)
                self.evidence.append(x)
                self._hold_verified()
                raise chain.Failure(f"segment-2 dump {x} could not be sealed ({e})") from e
            self._hook("seal")
            if self.clock() > deadline or not eo.checkpoint_in_time(self.clock() - t0, self.interval_s):
                self._hold_verified()
                self.pause(f"segment-2 chunk {i}: the time ran out while its dumps were checked and sealed")
            old = self.resume
            self.resume = dict(new)
            if new["kind"] == "save":
                self.done.append({k: new[k] for k in ("i", "path", "digest", "cycle", "time")})
            self.held += [y for y in self.verified if y != x and y not in self.held]
            if new["kind"] == "checkpoint":
                self.held.append(x)
            self.verified = {}
            self._save()                                  # the single promotion point
            self._hook("promotion")
            if old.get("kind") == "checkpoint" and old["path"] in self.held:
                self._release(a, old)
            return i if new["kind"] == "save" else None
        except SimulatedCrash:
            crashed = True
            raise
        except chain.CleanupIncomplete as e:
            # containment from anywhere in the attempt (its launch, or a reload under the
            # verifier): nothing charged or closed now; the record keeps the attempt's start, and
            # reconcile, once it proves the launch gone, charges the whole interval once
            # (Dots, Dec 27 08:12 UTC, item 2)
            # no charge or close from here on, whatever the writes below do (Dots, 08:36 UTC, item 2)
            first, crashed = not crashed, True
            try:
                if first and hasattr(a, "defer_charge") and self.tries is None:
                    a.defer_charge(t0)
                self._save()
            except Exception as w:                    # the pause stands if its notes fail (08:57 UTC)
                raise chain.CleanupIncomplete(f"{e} (its deferral could not be recorded: {w})") from e
            raise
        except chain.Failure as e:
            self._hold_verified()
            # the failure is journaled before the attempt is charged and closed, under its attempt
            # id, so no cut can leave a closed failed launch uncounted (Dots, 14:03 UTC, item 1)
            self._record_failure(e, key)
            try:
                self._hook("failure-journaled")
            except SimulatedCrash:                # a true cut: no charge, no close
                crashed = True
                raise
            raise
        finally:
            if not crashed and self.tries is not None:
                self._settle_chunk(a, sys.exc_info()[1])
            elif not crashed:
                if self.charge is not None and key is not None:
                    self.charge(self.clock() - t0, key)
                self._hook("charged")
                a.close_attempt()

    def _settle_chunk(self, a, err):
        """A chunk's try at the end of its turn, v3 (W2; Dots, Dec 30 20:10 and 20:35 UTC): a
        ledger or clock that cannot be trusted settles and closes nothing; an owned try settles
        only on its own record proved gone (this run's, naming the try, no owner left), and only
        then is the record closed; a missing or changed record pauses with the interval open."""
        if isinstance(err, LedgerStop):
            self._note_pause(a, err)
            return
        o = self.tries.state["open"]
        if o is not None and o["state"] == "owned":
            rec = a.current_attempt()
            why = None
            if rec is None:
                why = f"the owned try {o['key']} has no in-flight record: whether its launch is gone is unknown"
            elif not a.proved_gone(o["key"]):
                why = (f"the attempt {self._rel(rec)} of try {o['key']} is not proved gone: its record "
                       "and the try stay open")
            if why is not None:
                if isinstance(err, chain.Failure):
                    raise chain.Failure(f"{err}; {why}") from err
                if err is not None and not isinstance(err, Exception):
                    return
                self._note_pause(a, why)
                raise chain.StopRun(f"{err}; {why}" if err is not None else why)
        if o is not None:
            if isinstance(err, chain.StopRun) and o["state"] == "owned":
                self._note_pause(a, err)          # every typed pause after a launch, before its settle
            try:
                self.tries.settle()
            except LedgerStop as e:
                self._note_pause(a, e)
                raise
        self._hook("charged")
        if not a.close_attempt():                 # no completed step while its record is open
            why = "the attempt's record could not be closed: its processes may still run or cannot all be listed"
            if not isinstance(err, chain.Failure):
                self._note_pause(a, f"{err}; {why}" if err is not None else why)
            if isinstance(err, chain.Failure):
                raise chain.Failure(f"{err}; {why}") from err
            if err is not None and not isinstance(err, Exception):
                return
            raise chain.StopRun(f"{err}; {why}" if err is not None else why)

    def _note_pause(self, a, why):
        """A typed pause after this runner's own launch, recorded so a reopen counts no scientific
        miss for it (Dots, 22:11, 22:40 and 23:05 UTC): on the attempt's own in-flight record (which,
        with the try's interval, stays until reconcile proves the launch gone), and independently
        in the journal's interrupted list under that attempt and try. A record that is not this
        adapter's attempt of the try is refused and left as it is. Where neither can be written, the
        pause stands and says so; nothing durable then distinguishes it from a cut, which a reopen
        counts as a cut (no knowledge is claimed where all evidence was lost)."""
        try:
            if a.current_attempt() is None:
                return
        except Exception as w:
            raise LedgerStop(f"{why} (the attempt's record cannot be read to record its disposition: {w})") from w
        text, key = str(why) or type(why).__name__, getattr(a, "try_key", None)
        attempt = getattr(a, "opened_attempt", None)
        try:
            a.note_pause(text, key)
            on_record = None
        except ec.RecordMismatch as w:
            raise LedgerStop(f"{why} ({w})") from w
        except Exception as w:
            on_record = w
        on_journal = None
        try:
            x = next((x for x in self.interrupted if x.get("attempt") == attempt), None)
            if x is None:
                self.interrupted.append({"attempt": attempt, "try": key, "paused": text})
            elif not x.get("paused"):
                x.update(paused=text, **({"try": key} if "try" not in x else {}))
            self._save()
        except Exception as w:
            on_journal = w
        if on_record is not None and on_journal is not None:
            raise LedgerStop(f"{why} (no disposition could be recorded: the record, {on_record}; the "
                             f"journal, {on_journal})") from on_record

    def _paused_in_journal(self, found):
        """The journal's own disposition for exactly this attempt of exactly this try: a nonempty
        reason under both, or nothing (Dots, 23:28 UTC)."""
        return any(isinstance(x.get("paused"), str) and x["paused"].strip()
                   and isinstance(found.get("attempt"), str) and x.get("attempt") == found["attempt"]
                   and isinstance(found.get("try"), str) and x.get("try") == found["try"]
                   for x in self.interrupted if isinstance(x, dict))

    def _hold_verified(self):
        self.held += [y for y in self.verified if y not in self.held]
        self.verified = {}
        self._save()

    def _release(self, a, old):
        """Delete the chunk's obsolete checkpoint after promotion: its seal must authenticate and
        give a nonempty file list; the intent (path, digest, those names) is journaled first, the
        deletion callback gets exactly those names, then the receipt. A crash in between is
        finished by _finish_release. A failed deletion keeps it held. Never evidence, never a
        save, never the resume."""
        p = old["path"]
        if p in {x["path"] for x in self.done} or p in self.evidence or p == self.resume["path"]:
            return
        if not hasattr(a, "authenticate_files"):
            bad, files = ["the adapter cannot give the sealed file list"], None
        else:
            bad, files = a.authenticate_files(self._abs(p), old["digest"])
        if not bad and not files:
            bad = ["the seal lists no files"]
        if bad:
            self.released.append({"path": p, "digest": old["digest"], "deleted": False, "state": "refused",
                                  "problems": bad, "at": self.clock()})
            self._save()
            return
        self.releasing = {"path": p, "digest": old["digest"], "files": list(files)}
        self._save()
        self._hook("release")
        try:
            ok = bool(self.delete(self._abs(p), list(files)))
        except SimulatedCrash:
            raise
        except Exception:
            ok = False
        self._finish_release(a, attempted=ok)

    def _finish_release(self, a, attempted=None):
        """Close a release intent from what is on the volume now, after syncing the directory and
        its parent: all the authenticated names gone is deleted; all present is kept; some gone is
        partial, kept held, never resumed. An intent that names a save, the resume, evidence, or
        lists no names is refused and changes nothing."""
        from experiments.stg04_3d.driver import dump_seal
        rel = self.releasing
        if not rel:
            return
        path = rel.get("path")
        if "save" in rel:
            return self._finish_save_release(rel, attempted)
        protected = {x["path"] for x in self.done} | set(self.evidence) | {self.resume["path"]}
        # the intent is authenticated against its seal manifest alone (the files may be gone):
        # the digest, the path and exactly the names (Dots' 14:57 UTC review)
        auth, names = dump_seal.manifest_files(self.root, self._abs(path), rel.get("digest")) \
            if path else (["no path"], None)
        if auth or names != sorted(rel.get("files") or []) or path in protected or path not in self.held:
            state, left = "refused", None
        else:
            d = os.path.dirname(self._abs(path))
            for x in (d, os.path.dirname(d)):
                if os.path.isdir(x):
                    dump_seal._fsync_dir(x)
            left = [f for f in rel["files"] if os.path.lexists(os.path.join(d, f))]
            state = "deleted" if not left else ("kept" if len(left) == len(rel["files"]) else "partial")
        self.released.append({"path": path, "digest": rel.get("digest"), "deleted": state == "deleted",
                              "state": state, "left": left, "reconciled": attempted is None,
                              "at": self.clock()})
        if state == "deleted":
            self.held.remove(path)
        self.releasing = None
        self._save()

    # -- condition 3: a processed transient save released under the deletion gate --------------
    RETAINED = ("transition", "kept", "check", "start")

    def _retained(self, k):
        """The local invariant (Dots, Dec 26 11:16 UTC, item 4): save 0 and every retained kind
        are never released, whatever the gate says."""
        return k == 0 or self.sched["saves"][k]["kind"] in self.RETAINED

    def _condition3_problems(self):
        """An unresolved or unproven condition 3 stops every later launch, drain and completion
        until Peter decides (Dots, Dec 26 11:16 and 11:35 UTC): any release record that is not a
        confirmed full deletion (a partial deletion, one not confirmed by the fresh free-space
        measurement, an attempted deletion that left every file, a refused or unmatched intent,
        a second intent for one save), save a reconciliation marked retryable; and any save marked
        released whose receipt is not proved: the same receipt in the release record, its seal
        manifest authenticating with a nonempty inventory, a positive whole-byte allocation, no
        names left, and free space risen from the intent's baseline by at least that allocation."""
        from experiments.stg04_3d.driver import dump_seal as ds
        p = []
        for r in self.released:
            if "save" not in r or r.get("retry"):
                continue
            if not (r.get("state") == "deleted" and r.get("confirmed")):
                p.append(f"release of save {r.get('save')!r}: {r.get('state')}"
                         f"{'' if r.get('confirmed') else ', not confirmed'}")
        for x in self.done:
            r = x.get("released")
            if not r:
                continue
            if not (r.get("state") == "deleted" and r.get("confirmed")):
                p.append(f"save {x['i']}: release {r.get('state')}, not resolved")
                continue
            match = [y for y in self.released if y.get("save") == x["i"] and y.get("path") == x["path"]
                     and y.get("digest") == x["digest"] and y.get("state") == "deleted" and y.get("confirmed")]
            keys = ("state", "left", "confirmed", "alloc_bytes", "before_bytes", "after_bytes")
            ints = [r.get(k) for k in ("alloc_bytes", "before_bytes", "after_bytes")]
            q, m = ds.sealed_manifest(self.root, self._abs(x["path"]), x["digest"], self.identity.get("binary_sha256"))
            if (len(match) != 1 or {k: match[0].get(k) for k in keys} != {k: r.get(k) for k in keys}
                    or any(not isinstance(v, int) or isinstance(v, bool) for v in ints) or r.get("left") != []
                    or ints[0] <= 0 or ints[2] - ints[1] < ints[0] or q or not m["files"] or self._retained(x["i"])):
                p.append(f"save {x['i']}: its release receipt is not proved")
        return p

    def _eligible_unreleased(self, upto):
        """Saves through upto that the gate allows to be released and that have no confirmed
        receipt yet: condition 3 owes them before the next chunk, the drain or completion."""
        if self.retention is None or self.free_bytes is None:
            return []
        out = []
        for k in range(1, min(upto, len(self.done) - 1) + 1):
            x = self.done[k]
            if self._retained(k) or x["path"] == self.resume["path"] or x["path"] in self.evidence:
                continue
            if self.retention(k, self.sched["saves"][k]["kind"])[0] and not x.get("released"):
                out.append(k)
        return out

    def _finish_orphaned_worker_tries(self):
        """A worker try a death left started for a save past the processed prefix (its predecessor
        was dropped on reload, or by a prefix check, before the try was finished): its pair can no
        longer stand on that predecessor, so it ends as "predecessor changed", its records set aside,
        with its worker record resolved and its time charged, before any other try is made. A
        decided miss or terminal outcome stands as decided (Dots, Dec 27 05:21 UTC, item 1)."""
        for key in sorted(self.checks, key=int):
            j, c = int(key), self.checks[key]
            if j < len(self.processed):
                continue
            now = self.processed[j - 1] if 0 < j <= len(self.processed) else None
            for t in c.get("tries", []):
                if not (t.get("worker") and t.get("state") == "started"):
                    continue
                if j == len(self.processed) and t.get("prev", now) == now:
                    continue                          # its predecessor stands: reconciled in order
                if self.analysis is None:
                    self.pause(f"try {t['key']} was a worker's, and this runner has no analysis worker")
                q = t.get("pending")
                if q is None or q["state"] in ("passed", "interrupted", "not launched"):
                    t["pending"] = {"state": "predecessor changed", "entry": None,
                                    "why": f"save {j - 1}'s pair was dropped before try {t['key']} was finished"}
                    self._save()
                q = t["pending"]
                self._finish_worker_try(j, c, t, q["state"], q["why"], q["entry"])
                if q["state"] == "source changed":
                    raise Terminal(f"the analysis of save {j} stopped: {q['why']}")

    def _worker_proof_problems(self, i, x, prev, t, entry):
        """A worker try's pass, proved: the entry is this save's, the try's record is terminal and
        bound to it, its verdict is its own "ok", its receipt is whole and sealed for that entry,
        and its stores hold the entry against the predecessor (Dots, Dec 27 05:21 UTC, item 1)."""
        if self.analysis is None:
            return ["this runner has no analysis worker to check the proof"]
        if not isinstance(entry, dict) or entry.get("i") != i:
            return ["the entry is not this save's"]
        return self.analysis.proof_problems(t["key"], entry, i, self._abs(x["path"]), x["digest"], prev,
                                            t.get("t0"), t.get("run", 0), t.get("ledger_interval"))

    def _prefix_problems(self, k):
        """The first save at or before k whose pair no longer holds against its predecessor, or
        whose worker's proof is no longer whole, or None."""
        for m in range(min(k, len(self.processed) - 1) + 1):
            prev = self.processed[m - 1] if m else None
            if self._pair_problems(m, self.processed[m], prev):
                return m
        return None

    def _pair_problems(self, m, entry, prev):
        """One check of a processed pair, used on load, before the next try, for the prefix and
        before any release (Dots, Dec 27 05:46 UTC, item 1): its records hold against the
        predecessor, and it is the pair of the exact try that made it. The save's `pair_of`
        names that try: a passed try of this save. A worker's pass also needs its whole proof
        (terminal bound record, own "ok" verdict, sealed receipt for the entry, closed debits).
        A save with no `pair_of` is an older in-process pair only when the save had no worker
        try and exactly one passed try. Anything else is a broken pair: remade from its dump, or
        terminal when the dump was released."""
        p = list(self.processor.check(entry, self._abs(self.done[m]["path"]), prev))
        if p:
            return p
        c = self.checks.get(str(m)) or {}
        tries = [t for t in c.get("tries", []) if isinstance(t, dict)]
        passed = [t for t in tries if t.get("state") == "passed"]
        link = c.get("pair_of")
        if link is None:
            if any(t.get("worker") for t in tries) or len(passed) != 1:
                return ["the pair names no try that made it"]
            return []
        if not (isinstance(link, dict) and set(link) == {"try", "kind"} and link["kind"] in ("worker", "in-process")):
            return ["the pair's link to its try is malformed"]
        t = [x for x in passed if x.get("key") == link["try"]]
        if len(t) != 1 or bool(t[0].get("worker")) != (link["kind"] == "worker"):
            return ["the pair's try is not a passed try of this save, of its kind"]
        if link["kind"] == "worker":
            if self.analysis is None:
                self.pause(f"save {m}'s pair is a worker's, and this runner has no analysis worker")
            bad = self._worker_proof_problems(m, self.done[m], prev, t[0], entry)
            if bad:
                return bad
            self._check_worker_closed(t[0])       # pauses: accounting is not a property of the pair
        return []

    def _release_save(self, k):
        """Delete save k's sealed files once its pair, and every pair before it, holds; the run's
        deletion gate allows it; it is not a retained kind, the resume or evidence; and its files
        still authenticate against its seal. The intent (path, digest, names, the files' actual
        allocation on the volume, bytes free before) is journaled first, then the deletion, then
        the receipt with a fresh free-space observation against that same baseline. Anything but a
        confirmed deletion is an unresolved condition 3, which stops the run."""
        self._analysis_clear()                    # no release over an unresolved worker
        from experiments.stg04_3d.driver import dump_seal as ds
        x = self.done[k]
        if (x.get("released") or self._retained(k) or self.retention is None or self.free_bytes is None
                or k >= len(self.processed)):
            return
        ok, why = self.retention(k, self.sched["saves"][k]["kind"])
        if not ok or x["path"] == self.resume["path"] or x["path"] in self.evidence:
            return
        m = self._prefix_problems(k)
        if m is not None:                          # the prefix no longer holds: nothing is deleted
            self._drop_from(m)                     # terminal if a released pair is in the way
            self._process_through(k)               # remade now, from the dumps
            if self._prefix_problems(k) is not None:
                self.pause(f"condition 3: the pairs through save {k} do not hold after being remade")
        if x.get("release_intents", 0) >= 2:
            x["released"] = {"state": "kept", "attempted": True, "confirmed": False, "at": self.clock(),
                             "why": "two release intents left the files in place"}
            self._save()
            self.pause(f"condition 3: save {k} could not be deleted twice")
        bad, files = ds.authenticate(self.root, self._abs(x["path"]), x["digest"], self.identity.get("binary_sha256"))
        if bad or not files:
            x["released"] = {"state": "refused", "problems": bad or ["no files"], "confirmed": False, "at": self.clock()}
            self._save()
            self.pause(f"condition 3: save {k} no longer matches its seal: {bad}")
        d = os.path.dirname(self._abs(x["path"]))
        alloc = sum(os.lstat(os.path.join(d, f)).st_blocks * 512 for f in files)   # allocated, not logical
        x["release_intents"] = x.get("release_intents", 0) + 1
        self.releasing = {"save": k, "path": x["path"], "digest": x["digest"], "files": sorted(files),
                          "kind": self.sched["saves"][k]["kind"], "alloc_bytes": alloc,
                          "logical_bytes": sum(v["size"] for v in files.values()), "before_bytes": self.free_bytes()}
        self._save()
        self._hook("release-save")
        try:
            ok = bool(self.delete(self._abs(x["path"]), sorted(files)))
        except SimulatedCrash:
            raise
        except Exception:
            ok = False
        self._hook("release-deleted")
        self._finish_release(None, attempted=ok)

    def _finish_save_release(self, rel, attempted):
        """Close a save's release intent from the volume, with the intent's own baseline: the
        intent is checked against the journal and the seal manifest (identity, digest, build,
        exact names, not a retained kind, processed), never by its live dump; the files left are
        classified; free space is measured afresh. Only a confirmed full deletion resolves it.
        A reconciliation that finds every file still there and no attempt known is kept as
        retryable once (a second intent stops the run)."""
        from experiments.stg04_3d.driver import dump_seal
        k, path = rel.get("save"), rel.get("path")
        x = self.done[k] if isinstance(k, int) and 0 < k < len(self.done) else None
        auth, names = (["no path"], None)
        if path:
            auth, m = dump_seal.sealed_manifest(self.root, self._abs(path), rel.get("digest"),
                                                self.identity.get("binary_sha256"))
            names = sorted(m["files"]) if not auth else None
        if (x is None or x["path"] != path or x["digest"] != rel.get("digest") or auth or self._retained(k)
                or names != sorted(rel.get("files") or []) or path == self.resume["path"] or path in self.evidence
                or k >= len(self.processed) or not isinstance(rel.get("alloc_bytes"), int)
                or not isinstance(rel.get("before_bytes"), int)):
            receipt = {"state": "refused", "confirmed": False, "at": self.clock()}
        else:
            d = os.path.dirname(self._abs(path))
            for y in (d, os.path.dirname(d)):
                if os.path.isdir(y):
                    dump_seal._fsync_dir(y)
            left = [f for f in rel["files"] if os.path.lexists(os.path.join(d, f))]
            after = self.free_bytes()
            self._hook("release-measured")
            state = "deleted" if not left else ("kept" if len(left) == len(rel["files"]) else "partial")
            confirmed = state == "deleted" and rel["alloc_bytes"] > 0 and after - rel["before_bytes"] >= rel["alloc_bytes"]
            receipt = {"state": state, "left": left, "confirmed": confirmed, "alloc_bytes": rel["alloc_bytes"],
                       "before_bytes": rel["before_bytes"], "after_bytes": after, "attempted": attempted,
                       "at": self.clock()}
        retry = x is not None and receipt["state"] == "kept" and attempted is None   # died before deleting
        if x is not None and not retry:
            x["released"] = receipt
        self.released.append({"save": k, "path": path, "digest": rel.get("digest"), **receipt, "retry": retry})
        self.releasing = None
        self._save()
        if not retry and not (receipt["state"] == "deleted" and receipt["confirmed"]):
            self.pause(f"condition 3: the release of save {k} is {receipt['state']}"
                       f"{'' if receipt['confirmed'] else ', not confirmed by a fresh free-space measurement'}")

    # -- selection ---------------------------------------------------------------------------
    def _select(self, i, r):
        z = float(self.sched["saves"][i]["z"])
        prms = {x: ec.read_params(self._abs(x)) for x in self.verified}
        cyc = {x: int(p.get("InitialCycleNumber", "-1")) if p.get("InitialCycleNumber", "").isdigit() else -1
               for x, p in prms.items()}
        if self.pending or not self.verified:
            raise chain.Failure(f"segment-2 chunk {i}: a dump failed verification or none was written")
        d, n = ss.sample_name(i, self.sched)
        rds = [x for x in self.verified if x.split("/")[-2].startswith("RD")]
        stray = [x for x in rds if x.split("/")[-2:] != [d, n]]
        if stray:
            raise chain.Failure(f"segment-2 chunk {i} wrote redshift outputs off the schedule: {stray}")
        last = max(cyc.values())

        def peers_ok(x):
            for y in self.verified:
                if y != x and cyc[y] == cyc[x]:
                    if prms[y].get("Stg04CheckpointPhase", "").strip() != "1":
                        return f"{y} at the same cycle is not phase 1"
                    if self.compare is None:
                        return f"{y} at the same cycle and no comparator"
                    diffs = self.compare(self._abs(x), self._abs(y))
                    if diffs:
                        return f"{y} at the same cycle differs: {diffs[:2]}"
            return None
        if rds:
            x = rds[0]
            bad = ss.dump_problems(self.sched, i, prms[x], x, r["cycle"], r["time"])
            if r.get("kind") == "checkpoint":
                bad += self._follows_resume(x, prms[x], r, sample=True)
            if cyc[x] != last:
                bad.append("a dump was written after the sample")
            p = peers_ok(x)
            if p:
                bad.append(p)
            if bad:
                raise chain.Failure(f"segment-2 sample {x}: {'; '.join(bad)}")
            return {"i": i, "kind": "save", "path": x, "cycle": cyc[x], "time": prms[x]["InitialTime"]}
        at_last = [x for x in self.verified if cyc[x] == last and x.split("/")[-2].startswith("DD")
                   and prms[x].get("Stg04CheckpointPhase", "").strip() == "1"]
        if not at_last:
            raise chain.Failure(f"segment-2 chunk {i} left no phase-1 checkpoint at its last cycle")
        x = sorted(at_last)[0]
        p = prms[x]
        bad = self._checkpoint_problems(i, x, self.done[-1], p)
        bad += self._follows_resume(x, p, r)
        q = peers_ok(x)
        if q:
            bad.append(q)
        if bad:
            raise chain.Failure(f"segment-2 checkpoint {x}: {'; '.join(bad)}")
        return {"i": i, "kind": "checkpoint", "path": x, "cycle": cyc[x], "time": p["InitialTime"]}


def chunk_adapter(root, binary, ranks, enzo_text, sched, i, binary_sha256, execute=None,
                  stop_s_for=None, clock=None, deadline=None, phases=None, wall_cap_s=None):
    """The real adapter for chunk i: sealed restarts only, the chunk's permitted edits only (its
    stop, its slot, periodic dumps off), and chunk_problems plus staging_problems on the copy Enzo
    will read, before it starts."""
    z = sched["saves"][i]["z"]
    edits = {"CosmologyFinalRedshift": z, f"CosmologyOutputRedshift[{ss.slot(sched, i)}]": z,
             "CycleSkipDataDump": "1000000000", "dtDataDump": "0"}

    def check(text, resume):
        return (ss.chunk_problems(sched, i, text)
                + ss.staging_problems(sched, i, os.path.basename(os.path.dirname(resume)),
                                      os.path.basename(resume), text))
    kw = {k: v for k, v in (("execute", execute), ("stop_s_for", stop_s_for), ("clock", clock),
                            ("deadline", deadline)) if v is not None}
    # segment 2 only restarts: the first-chunk text is never launched, it only carries the stop
    # placeholder and the wall cap the stop budget is computed against (with the chunk's measured
    # phases; a pinned stop_s_for bypasses both and is for tests and witnesses only)
    cap = eo.DAY_S if wall_cap_s is None else float(wall_cap_s)
    enzo_text = enzo_text or f"# WallCapS = {cap:g}\nStopCPUTime = {eo.STOP_PLACEHOLDER}\n"
    if stop_s_for is None and phases is None:
        raise ValueError("an unpinned segment-2 chunk needs its measured phases for the stop budget")
    return ec.Segment1Enzo(root, binary, ranks, enzo_text, phases, final_z=float(z), require_seal=True,
                           binary_sha256=binary_sha256, restart_edits=lambda r: dict(edits),
                           launch_check=check, **kw)


def journal_file(path):
    """An atomic, durable journal writer and its reader for Segment2Runner."""
    import json
    from experiments.stg04_3d.driver import dump_seal

    def write(state):
        tmp = path + ".new"
        with open(tmp, "w") as f:
            json.dump(state, f, indent=1)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
        dump_seal._fsync_dir(os.path.dirname(path) or ".")

    def read():
        with open(path) as f:
            return json.load(f)
    return write, read


def delete_sealed(path, files):
    """Delete exactly the authenticated file names of a sealed dump, syncing its directory, then
    remove the directory if empty and sync the parent: the runner's release callback for
    disposable checkpoints. Refuses an empty list."""
    from experiments.stg04_3d.driver import dump_seal
    if not files:
        raise ValueError("no authenticated file list to delete")
    d = os.path.dirname(path)
    bad = [f for f in files if not isinstance(f, str) or "/" in f or f in ("", ".", "..")]
    if bad:                                   # every name checked before anything is unlinked
        raise ValueError(f"{bad} are not file names")
    for f in files:
        p = os.path.join(d, f)
        if os.path.lexists(p):
            os.remove(p)
    dump_seal._fsync_dir(d)
    if not os.listdir(d):
        os.rmdir(d)
    dump_seal._fsync_dir(os.path.dirname(d))
    return True


def plain_dirs(root, parts, other_root=None):
    """Refuse unless root and each existing directory under it along parts is a plain directory
    (no link anywhere, the real path where the names say), and root is neither other_root nor
    inside it nor around it."""
    r = os.path.abspath(root)
    if os.path.islink(r) or not os.path.isdir(r) or os.path.realpath(r) != r:
        raise ValueError(f"{root} is not a plain directory at its own path")
    if other_root is not None:
        o = os.path.realpath(other_root)
        if r == o or r.startswith(o + os.sep) or o.startswith(r + os.sep):
            raise ValueError("T2b's run root and T2's overlap")
    cur = r
    for part in parts:
        cur = os.path.join(cur, part)
        if os.path.lexists(cur):
            if os.path.islink(cur) or not os.path.isdir(cur):
                raise ValueError(f"{cur} is not a plain directory")
        else:
            break


def json_copy(x):
    import json
    return json.loads(json.dumps(x))


def _processing():
    from experiments.stg04_3d.driver import processing
    return processing


def stage_start(src_root, src_entry, binary_sha256, dst_root):
    """T2b's save 0 from T2's journaled save src_entry {path, digest, cycle, time}: T2's seal is
    authenticated, the dump's files are hard-linked (never copied: the same bytes, inode checked)
    into dst_root/start/<its RD directory>, and the copy is sealed in T2b's root with the
    authenticated hashes, which the seal recomputes. Idempotent for an identical staged copy.
    Returns T2b's transition entry {path, digest, cycle, time}."""
    import errno
    from experiments.stg04_3d.driver import dump_seal as ds
    src = os.path.join(src_root, src_entry["path"])
    plain_dirs(dst_root, ("start",), src_root)     # before anything is read, made or linked
    p, files = ds.authenticate(src_root, src, src_entry.get("digest"), binary_sha256)
    if p:
        raise ValueError("T2's start dump does not authenticate: " + "; ".join(p))
    prm = ec.read_params(src)
    if prm.get("InitialCycleNumber") != str(src_entry.get("cycle")) or prm.get("InitialTime") != src_entry.get("time"):
        raise ValueError("T2's start dump is not its journal entry (cycle or time)")
    import stat as st_
    d = os.path.basename(os.path.dirname(src))
    dst_dir = os.path.join(dst_root, "start", d)
    dst = os.path.join(dst_dir, os.path.basename(src))
    for name in files:
        if os.sep in name or name in ("", ".", ".."):
            raise ValueError(f"T2's seal names a file {name!r} that is not plain")
    # crash-safe and idempotent (Dots' 16:13 UTC review, item 3): whatever an earlier stage left
    # must be exactly links to T2's very files (device and inode), under the sealed names only;
    # what is missing is linked now; anything else is refused and nothing is copied or deleted
    plain_dirs(dst_root, ("start", d), src_root)
    try:                                           # the reseal's own path, before any link
        ds.plain_ancestors(dst_root, os.path.join(dst_root, ds.SEAL_DIR, "start", d, os.path.basename(src) + ".json"))
    except ds.SealError as e:
        raise ValueError(str(e)) from e
    have = sorted(os.listdir(dst_dir)) if os.path.isdir(dst_dir) else []
    extra = sorted(set(have) - set(files))
    if extra:
        raise ValueError(f"T2b's staged start holds files T2's seal does not name: {extra}")

    def same(name):
        sa, sb = os.lstat(os.path.join(os.path.dirname(src), name)), os.lstat(os.path.join(dst_dir, name))
        if not st_.S_ISREG(sb.st_mode) or (sa.st_dev, sa.st_ino) != (sb.st_dev, sb.st_ino):
            raise ValueError(f"the staged {name} is not a hard link to T2's file")
    for name in have:                              # every existing entry first, then the links
        same(name)
    for x in (os.path.join(dst_root, "start"), dst_dir):
        if not os.path.isdir(x):
            os.mkdir(x)
    plain_dirs(dst_root, ("start", d), src_root)
    for name in sorted(set(files) - set(have)):
        try:
            os.link(os.path.join(os.path.dirname(src), name), os.path.join(dst_dir, name))
        except OSError as e:
            if e.errno == errno.EXDEV:
                raise ValueError("T2b's run root is not on T2's filesystem: its start cannot be linked") from e
            raise
        same(name)
    for x in (dst_dir, os.path.dirname(dst_dir), dst_root):
        ds._fsync_dir(x)
    digest = ds.seal(dst_root, dst, binary_sha256, {n: v["sha256"] for n, v in files.items()})
    return {"path": os.path.relpath(dst, dst_root), "digest": digest, "cycle": src_entry["cycle"],
            "time": src_entry["time"]}
