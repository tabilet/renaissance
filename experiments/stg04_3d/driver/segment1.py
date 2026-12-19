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
Every invocation's wall time, a failed one's included, is charged once to that ledger.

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


@dataclass
class ChunkOutput:
    """What one invocation of Enzo wrote: (cycle, kind, name) per dump, kinds "cpu", "redshift"
    or "final"; whether segment 1 reached its final redshift; and endpoint, the name of the dump
    whose own recorded redshift is that final redshift (read from the dump by the adapter)."""
    dumps: list
    reached_end: bool
    endpoint: str = None
    endpoints: list = None     # every dump at the final redshift; the runner picks among them

    def __post_init__(self):
        if self.endpoints is None:
            self.endpoints = [self.endpoint] if self.endpoint else []


@dataclass
class Segment1Runner:
    invoke: object             # (resume name or None, interval s) -> ChunkOutput; one Enzo chunk
    verify: object             # name -> bool, the driver's full verification
    delete: object             # name -> bool, True only when the deletion is confirmed
    gate: object               # () -> None, raises chain.StopRun when space is short
    pause: object              # (why) -> raises chain.StopRun after recording why
    clock: object              # () -> wall seconds
    charge: object             # (seconds) -> None, the driver's elapsed-time ledger; may stop
    remaining_s: object        # () -> seconds left on that ledger
    scan: object = None        # () -> names of segment-1 files on the volume (after a crash)
    journal: object = None     # (state dict) -> None, persists the bookkeeping on disk
    reconcile: object = None   # () -> None or {"charge_s", ...}: an attempt left open by a crash
    close_attempt: object = None   # () -> None, once an attempt is recorded and charged
    select_endpoint: object = None  # (verified names at the final z) -> the canonical one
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
    final: str = None

    def write(self, save=None):
        """Run segment 1 to its transition dump; the driver calls it as save 0's writer."""
        while self.final is None:
            self._reconcile()
            t0 = self.clock()                             # the attempt starts at preflight
            try:
                self._attempt(t0)
            finally:
                self._charge(t0)                          # once, in every path
                if self.close_attempt is not None:
                    self.close_attempt()
        return self.final

    def _reconcile(self):
        """An attempt a crash left open (the driver's own process died with Enzo running or
        just after): if its process still runs, reconcile raises StopRun; otherwise its run time
        and the downtime since are charged now, and every file is rescanned before a new chunk."""
        if self.reconcile is None:
            return
        found = self.reconcile()
        if found:
            self.charged_s += found["charge_s"]
            self.interrupted.append(found)
            self.rescan = True
            self._save()
            self.charge(found["charge_s"])

    def _attempt(self, t0):
        self._recover()
        if self.remaining_s() <= 0:
            self.pause("no time left on the run's budget for another segment-1 chunk")
        self.gate()                                       # before every invocation and retry
        left = self.remaining_s() - (self.clock() - t0)   # preflight counts too
        if left <= 0:
            self.pause("no time left on the run's budget after the segment-1 checks")
        interval = min(self.limit_s, left)
        known = set(self.held) | set(self.evidence)
        launch = self.clock()
        self.invocations += 1
        try:
            out = self.invoke(self.resume, interval)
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
        wall = self.clock() - launch
        if verified:
            newest = eo.resume_from(out.dumps, set(verified))
            self.resume = newest[2]
            self.lineage.append(self.resume)
            self._save()
        if failed:
            raise chain.Failure(f"segment-1 dumps failed verification twice: {failed}")
        if not verified:
            raise chain.Failure("segment-1 chunk left no dump")
        if not eo.checkpoint_in_time(wall, interval):
            self.pause(f"segment-1 checkpoint {wall / 3600:.2f} h after launch, over the "
                       f"{interval / 3600:.2f} h interval")
        if self.one_chunk:
            self.final = self.resume                      # timing only: kept, nothing released
            self._save()
            return
        if out.reached_end:
            ends = [n for n in out.endpoints if n in verified]
            if not ends or len(ends) != len(out.endpoints):
                raise chain.Failure("segment 1 reported its end without every dump at the final "
                                    "redshift verified")
            if self.select_endpoint is not None:
                try:
                    end = self.select_endpoint(ends)
                except chain.Failure:
                    for n in ends:                        # disagreeing ends are evidence
                        if n in self.held:
                            self.held.remove(n)
                        self.evidence.append(n)
                    self._save()
                    raise
            elif len(ends) == 1:
                end = ends[0]
            else:
                raise chain.Failure(f"several dumps at the final redshift and no selection: {ends}")
            self.final = self.resume = end
            if self.lineage[-1] != end:
                self.lineage.append(end)
            self._save()
        self._release(keep=self.resume)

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

    def _charge(self, t0):
        wall = self.clock() - t0
        self.charged_s += wall
        self.charge(wall)
        return wall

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
                          "final": self.final, "interrupted": list(self.interrupted)})

    def _release(self, keep):
        """Delete every verified held dump but the resume point; one not confirmed stays held.
        Evidence is never in this list."""
        still = []
        for n in self.held:
            if n == keep or not self.delete(n):
                still.append(n)
        self.held = still
        self._save()
