"""Segment 1 as a series of StopCPUTime chunks (Dots' seventh and eighth reviews, and the
run-sheet review).

Segment 1 runs from z = 200 to the z = 30 transition dump in chunks that each stop on
StopCPUTime (driver/enzo_output.stop_budget) and are restarted from their newest verified dump.
The driver sees segment 1 as one writer call for save 0; this runner is that writer.

Before every chunk invocation, the first, each scheduled restart and each retry after a failure:
- the run's outer budget is checked: the time left on the driver's elapsed-time ledger (T2's
  36 hours, the main run's 7 days) caps the chunk's own interval, and none left stops the run;
- the driver's segment-1 write gate compares measured free space with the next write at its
  frozen size, every later reserve, the stops' reserve and 20 GB. Files still on the volume count
  as used: a deletion that is not confirmed keeps its file held, and nothing is credited as freed.
Every invocation is one try of the run's version-3 ledger (driver/tries.py): reserved and begun
before its preflight, its fixed deadline the attempt's only bound, admitted before the launch and
settled once in every path, a failed one's included.

After each chunk every dump is verified, with one retry (the plan's check rule, §3). A dump that
fails twice is evidence: it is kept, never released, and the chunk counts as a failure. A chunk
that throws leaves whatever partial files it wrote, found by scanning the run directory; they are
evidence too. The runner resumes from the latest verified dump (a redshift dump first at one
cycle, enzo_output.resume_from), checks that it came within the chunk's interval of launch
(enzo_output.checkpoint_in_time), and releases the older generation and the chunk's other
verified CPU-time dumps. Segment 1's end is the dump the adapter reports at the physical
endpoint (its own redshift equal to the segment's final redshift), whatever Enzo calls it: a
CPU-time dump written on the StopTime cycle, where the final writer then skips, is the transition
dump. An earlier verified checkpoint is never taken as the end. A crash, a dump that fails twice,
or an endpoint that does not verify is a chain.Failure for the driver's failure rule; the driver's
retry calls this writer again, which checks the budget, gates and resumes from the same dump.

Bookkeeping comes before any hook that can stop the run (second run-sheet review): a chunk's
outputs are recorded as pending, through the optional journal, as soon as the chunk returns, and
a crashed chunk's partial files as soon as the scan finds them; a verifier that raises counts as a
failed check; a scan that raises leaves a rescan for the next call, which must list the files
before any new chunk is launched (another failure pauses with the marker kept), and anything still
pending at the next call becomes evidence. One accounting covers the whole attempt, from the budget check
and the gate through verification and cleanup, charged once in every path, a stop or an error
included. With one_chunk (T3's timing-only run) the runner stops after the first chunk that
leaves a verified checkpoint, with no z = 30 requirement, and releases nothing.
"""
from dataclasses import dataclass, field

from experiments.stg04_3d.driver import chain
from experiments.stg04_3d.driver import enzo_output as eo
from experiments.stg04_3d.driver.tries import LedgerStop


def json_state(x):
    import json
    return json.loads(json.dumps(x))


class OpenAttempt(chain.StopRun):
    """The adapter's refusal to launch while an earlier attempt's in-flight record is open:
    raised before anything is allocated, so nothing was started, charged or closed (Dots,
    Dec 26 15:07 UTC). Any other refusal from a launch is not known to be pre-launch."""


@dataclass
class ChunkOutput:
    """What one invocation of Enzo wrote: (cycle, kind, name) per dump, kinds "cpu", "redshift"
    or "final"; whether segment 1 reached its final redshift; and endpoint, the name of the dump
    whose own recorded redshift is that final redshift (read from the dump by the adapter)."""
    dumps: list
    reached_end: bool
    endpoint: str = None
    endpoints: list = None     # every dump at the final redshift; the runner picks among them
    checkpoints: list = None   # names whose sealed phase makes them restartable (is_checkpoint);
                               # none given means none is (fail closed)

    def __post_init__(self):
        if self.endpoints is None:
            self.endpoints = [self.endpoint] if self.endpoint else []
        if self.checkpoints is None:
            self.checkpoints = []


@dataclass
class Segment1Runner:
    invoke: object             # (resume name or None, interval s) -> ChunkOutput; one Enzo chunk
    verify: object             # name -> bool, the driver's full verification
    delete: object             # name -> bool, True only when the deletion is confirmed
    gate: object               # () -> None, raises chain.StopRun when space is short
    pause: object              # (why) -> raises chain.StopRun after recording why
    clock: object              # () -> the ledger's coordinate (its controller's now)
    tries: object              # tries.Tries over the run's ledger: one keyed interval per try
    scan: object = None        # () -> names of segment-1 files on the volume (after a crash)
    journal: object = None     # (state dict) -> None, persists the bookkeeping on disk
    reconcile: object = None   # () -> None or {"attempt", "try", ...}: an attempt left open by a crash
    close_attempt: object = None   # () -> None, once an attempt is recorded and charged
    current_attempt: object = None  # () -> the open attempt's id, the key of its charge
    bind_try: object = None    # (key) -> None: the adapter names the try in its in-flight record
    prove_gone: object = None  # (try key) -> True only when the open attempt's record is this run's,
                               # names that try, and its processes are proved gone
    select_endpoint: object = None  # (verified names at the final z) -> the canonical one
    seal: object = None        # (name) -> the dump's immutable seal digest (driver/dump_seal)
    check_seal: object = None  # (name, digest) -> problems restarting from it now; [] is fine
    limit_s: float = eo.DAY_S
    one_chunk: bool = False    # T3: stop after the first verified checkpoint, release nothing
    resume: str = None         # the newest verified dump, where the next chunk starts
    lineage: list = field(default_factory=list)     # every resume point, in order
    held: list = field(default_factory=list)        # verified dumps still on the volume
    evidence: list = field(default_factory=list)    # failed or partial files, always kept
    pending: list = field(default_factory=list)     # written, not yet classified
    rescan: bool = False       # a scan failed: look again before the next invocation
    interrupted: list = field(default_factory=list)  # attempts a crash left open, as reconciled
    invocations: int = 0
    charged_s: float = 0.0
    deadline: float = None     # the attempt's one absolute deadline (clock seconds)
    final: str = None
    seals: dict = field(default_factory=dict)       # resume points' seal digests, journaled

    def write(self, save=None):
        """Run segment 1 to its transition dump; the driver calls it as save 0's writer."""
        self._reconcile()             # also when a crash left a journaled final result uncharged
        while self.final is None:
            self._reconcile()
            # no new attempt's preflight while an earlier record is open: whatever reconciles it
            # (or nothing, when no reconcile is wired), its time and its close are its own
            # (Dots, Dec 26 15:45 UTC)
            if not self._close_confirmed():
                self.pause("an earlier segment-1 attempt's in-flight record is still open; it must be "
                           "reconciled and closed before another attempt starts")
            # one try: reserved and begun before its preflight; its fixed deadline bounds setup,
            # Enzo and every reload, and is never recomputed after work starts (W2)
            key = self.tries.reserve()
            iv = self.tries.begin(self.limit_s)
            self.deadline = iv["deadline"]
            if self.bind_try is not None:
                self.bind_try(key)
            err = None
            try:
                if iv["cap_s"] <= 0:
                    self.pause("no time left on the run's budget for another segment-1 chunk")
                self._attempt(iv)
            except BaseException as e:                    # a failure, a stop or a crash: settled below
                err = e
            # this attempt's own record, if it got as far as making one (none was open before it)
            pause = isinstance(err, chain.CleanupIncomplete)
            try:
                owned = self.current_attempt() if self.current_attempt is not None else None
            except Exception as w:
                if pause:                                 # the pause stands: nothing settled or closed
                    raise chain.CleanupIncomplete(f"{err} (its attempt could not be read: {w})") from err
                raise
            if pause or isinstance(err, LedgerStop):
                # containment, or a ledger or clock that cannot be trusted: the try stays open in
                # the ledger with its own start; reconcile, once it proves the launch gone, settles
                # it once (Dots, Dec 27 08:12 UTC, item 2; Dec 30 20:10 UTC, item 2). With no
                # attempt found, the typed pause alone still settles nothing (09:17 UTC)
                try:
                    self._save()
                except Exception as w:
                    raise chain.CleanupIncomplete(f"{err} (its notes could not be recorded: {w})") from err
                raise err
            # the proof before the settle, the settle before the close (Dots, 20:10 UTC, item 3):
            # an attempt whose processes are not proved gone keeps its try open and its record
            why = (f"the segment-1 attempt {owned} could not be closed: its processes may still "
                   "run or cannot all be listed; its record stays open")
            o = self.tries.state["open"]
            if o is not None and o["state"] == "owned" and self.current_attempt is not None:
                # an owned try settles only on its own record proved gone, or on positive proof
                # that nothing launched (the adapter's typed refusal before it allocates); a record
                # that is missing or names another run or try pauses, the interval left open
                # (Dots, Dec 30 20:35 UTC, item 1)
                if owned is None and not isinstance(err, OpenAttempt):
                    self._unproved(err, f"the owned try {o['key']} has no in-flight record: whether "
                                        "its launch is gone is unknown; the try stays open")
                if owned is not None and (self.prove_gone is None or not self.prove_gone(o["key"])):
                    self._unproved(err, why)
            self._settle()                                # once, in every path, preflight included
            closed = self._close() if (owned is not None or self.current_attempt is None) else True
            if not closed:
                self._unproved(err, why)
            if err is not None:
                raise err
        self._reconcile()             # no transition is handed on while an attempt is open
        if not self._close_confirmed():
            self.pause("a segment-1 attempt's in-flight record is still open")
        return self.final

    def _unproved(self, err, why):
        if isinstance(err, chain.Failure):
            raise chain.Failure(f"{err}; {why}") from err   # the failure, and the unsettled close
        if err is not None and not isinstance(err, Exception):
            raise err
        self.pause(f"{err}; {why}" if err is not None else why)

    def _close(self):
        """Close the attempt; True only when the close confirms and no record is left open."""
        if self.close_attempt is not None and self.close_attempt() is False:
            return False
        return self._close_confirmed()

    def _close_confirmed(self):
        return self.current_attempt is None or self.current_attempt() is None

    def _reconcile(self):
        """A try a cut left open. The actual in-flight record is reconciled first (if its process
        still runs, reconcile raises StopRun); then the journal's open try is brought to a known
        state against that record and the ledger (tries.Tries.recover): a try the record names is
        settled now that its launch is proved gone, a begun try with no record was never launched
        and is settled, a settled one keeps its stored end. Every file is rescanned before a new
        chunk."""
        found = self.reconcile() if self.reconcile is not None else None
        r = self.tries.recover(found.get("try") if found else None, record=bool(found))
        if found:
            if found["attempt"] not in [i.get("attempt") for i in self.interrupted]:
                self.interrupted.append(found)            # recorded once per attempt id
            self.rescan = True
            self._save()
        if r == "owned":                                  # reconcile has proved it gone
            self._settle()
        # a try settled before the cut (r an interval) keeps its stored end and adds nothing
        if found and not self._close():                   # only after it is saved and settled
            self.pause(f"the attempt {found['attempt']} could not be closed: its processes may "
                       "still run or cannot all be listed; its record stays open")

    def _attempt(self, iv):
        self._recover()
        self.gate()                                       # before every invocation and retry
        interval = min(self.limit_s, self.tries.left())   # what is left of the try's fixed bound
        if interval <= 0:
            self.pause("no time left on the try's bound after the segment-1 checks")
        if self.resume is not None and self.check_seal is not None:
            # the dump restarted is the one sealed when it was promoted, byte for byte, with
            # nothing added or removed (the manifest/SEAL item); otherwise nothing launches
            bad = self.check_seal(self.resume, self.seals.get(self.resume))
            if bad:
                self.pause(f"the resume dump {self.resume} no longer matches its seal: "
                           f"{'; '.join(bad)}")
        known = set(self.held) | set(self.evidence)
        interval = min(interval, self.tries.admit())      # the ledger's launch gate (W2)
        self.tries.own()                                  # the launch intent, before any process effect
        launch = self.clock()
        self.invocations += 1
        try:
            out = self.invoke(self.resume, interval)
        except OpenAttempt:
            self.invocations -= 1                         # refused before launch: none was made
            raise
        except chain.CleanupIncomplete as e:              # containment (an unproved cleanup): a
            try:                                          # pause, never a chunk failure; the
                self._keep_partials(known)                # attempt stays open for reconcile
            except Exception as w:                        # the pause stands if its notes fail
                raise chain.CleanupIncomplete(f"{e} (its partial dumps could not be recorded: {w})") from e
            raise
        except chain.StopRun:                             # the run stopped (its identity, its inputs or
            try:                                          # its executables): never a chunk failure; what
                self._keep_partials(known)                # the attempt left is kept where it can be
            except Exception:
                pass
            raise
        except Exception as e:                            # a crash or a watcher stop
            self._keep_partials(known)
            raise chain.Failure(f"segment-1 chunk failed: {e}") from e
        self.pending = [n for _, _, n in out.dumps]
        self._save()
        failed, verified = [], []
        for n in list(self.pending):
            (verified if self._check(n) else failed).append(n)
            self.pending.remove(n)
            (self.held if n in verified else self.evidence).append(n)
            self._save()
        chosen = None
        newest = None
        if verified:
            try:
                newest = eo.resume_from(out.dumps, set(verified), set(out.checkpoints))
            except ValueError as e:
                # no restartable checkpoint among this chunk's verified dumps: they stay as
                # held files, and the earlier resume point is kept (Dots' 20:55 UTC review)
                raise chain.Failure(f"segment-1 chunk left no restartable checkpoint ({e}); "
                                    "the earlier resume point is kept") from e
        if newest is not None:
            peers = sorted(n for c, _, n in out.dumps if c == newest[0])
            if all(n in verified for n in peers):
                # coincident dumps (a CPU-time dump and a redshift dump on one cycle) are
                # compared before either becomes the resume point; on disagreement both are
                # evidence and the earlier resume point stays (Dots ebd2125 item 4)
                chosen = (set(peers), self._choose(peers))
        # nothing below moves the resume point until every check has passed (Dots' reviews of
        # c24b518 item 2 and cf9a3a0 item 3): every comparison first, then the time limit and
        # the deadline, then one journal write holding resume, lineage and final together;
        # on any failure the last committed resume point stays and nothing is released
        if failed:
            raise chain.Failure(f"segment-1 dumps failed verification twice: {failed}")
        if not verified:
            raise chain.Failure("segment-1 chunk left no dump")
        if chosen is None:
            raise chain.Failure("a dump coincident with the newest checkpoint did not verify; "
                                "the earlier resume point is kept")
        end = None
        if out.reached_end and not self.one_chunk:
            ends = [n for n in out.endpoints if n in verified]
            if any(n not in out.checkpoints for n in ends):
                raise chain.Failure("segment 1's end is not a restartable checkpoint; segment 2 "
                                    "could not restart from it exactly")
            if not ends or len(ends) != len(out.endpoints):
                raise chain.Failure("segment 1 reported its end without every dump at the final "
                                    "redshift verified")
            end = chosen[1] if set(ends) == chosen[0] else self._choose(ends)
        resume = end if end is not None else chosen[1]
        seals = dict(self.seals)
        if self.seal is not None:
            try:
                seals[resume] = self.seal(resume)         # once, before it can be promoted
            except chain.StopRun:
                raise                                     # a run stop, not a sealing failure
            except Exception as e:
                if resume in self.held:
                    self.held.remove(resume)
                if resume not in self.evidence:
                    self.evidence.append(resume)
                self._save()
                raise chain.Failure(f"segment-1 dump {resume} could not be sealed ({e}); the "
                                    "earlier resume point is kept") from e
        # after every verification, comparison and the seal's own hashing (Dots' 13:02 UTC
        # review): a late seal stops here, with the earlier resume point and every file kept
        wall = self.clock() - launch
        if not eo.checkpoint_in_time(wall, interval):
            self.pause(f"segment-1 checkpoint {wall / 3600:.2f} h after launch, over the "
                       f"{interval / 3600:.2f} h interval")
        if self.deadline is not None and self.clock() > self.deadline:
            self.pause("the attempt's deadline passed while its dumps were verified, compared "
                       "and sealed")
        lineage = self.lineage + [chosen[1]]
        if end is not None and lineage[-1] != end:
            lineage.append(end)
        final = end if end is not None else (resume if self.one_chunk else None)
        self.resume, self.lineage, self.final = resume, lineage, final
        self.seals = {n: d for n, d in seals.items() if n in (resume, final)}
        self._save()                                      # the single promotion point
        if self.one_chunk:
            return                                        # timing only: kept, nothing released
        self._release(keep=self.resume)

    def _choose(self, names):
        """The canonical dump among verified dumps of one state (select_endpoint compares them
        and prefers the redshift dump); disagreeing dumps become evidence and nothing moves."""
        if len(names) == 1 and self.select_endpoint is None:
            return names[0]
        if self.select_endpoint is None:
            raise chain.Failure(f"coincident dumps and no comparison: {names}")
        try:
            return self.select_endpoint(names)
        except chain.Failure:
            for n in names:
                if n in self.held:
                    self.held.remove(n)
                if n not in self.evidence:
                    self.evidence.append(n)
            self._save()
            raise

    def _check(self, n):
        """The plan's check rule: one retry; a verifier that raises has failed that check."""
        for _ in range(2):
            try:
                if self.verify(n):
                    return True
            except chain.StopRun:
                raise                                     # a stop is not a failed check
            except Exception:
                pass
        return False

    def _settle(self):
        """The open try settled now, once; its length counted in charged_s."""
        iv = self.tries.settle()
        self.charged_s += iv["end"] - iv["start"]
        return iv

    def _recover(self):
        """Bookkeeping an earlier attempt could not finish: anything still pending, and the
        files a failed scan could not list, become evidence before anything else runs."""
        if self.pending:
            self.evidence.extend(self.pending)
            self.pending = []
            self._save()
        if self.rescan:
            self._keep_partials(set(self.held) | set(self.evidence))
            if self.rescan:
                # the earlier attempt's output is still unknown: nothing new is launched until
                # an inventory succeeds; the marker stays, journaled (third run-sheet review)
                self.pause("segment-1 files from the last attempt could not be listed; no new "
                           "chunk until they are")

    def _keep_partials(self, known):
        if self.scan is None:
            return
        try:
            found = set(self.scan())
        except Exception:
            self.rescan = True
            self._save()
            return
        self.rescan = False
        self.evidence.extend(sorted(found - known))
        self._save()

    def _save(self):
        if self.journal is not None:
            self.journal({"resume": self.resume, "lineage": list(self.lineage),
                          "held": list(self.held), "evidence": list(self.evidence),
                          "pending": list(self.pending), "rescan": self.rescan,
                          "final": self.final, "interrupted": list(self.interrupted),
                          "seals": dict(self.seals), "tries": json_state(self.tries.state)})

    def _release(self, keep):
        """Delete every verified held dump but the resume point; one not confirmed stays held.
        Evidence is never in this list."""
        still = []
        for n in self.held:
            if n == keep or not self.delete(n):
                still.append(n)
        self.held = still
        self._save()
