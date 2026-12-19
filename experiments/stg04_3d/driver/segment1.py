"""Segment 1 as a series of StopCPUTime chunks (Dots' seventh and eighth reviews).

Segment 1 runs from z = 200 to the z = 30 transition dump in chunks that each stop on
StopCPUTime (driver/enzo_output.stop_budget) and are restarted from their newest verified dump.
The driver sees segment 1 as one writer call for save 0; this runner is that writer. Before every
chunk invocation, the first, each scheduled restart and each retry after a failure, it calls the
driver's segment-1 write gate, which compares measured free space with the next write at its
frozen size, every later reserve, the stops' reserve and 20 GB. Files still on the volume count
as used: a deletion that is not confirmed keeps its file held, and nothing is credited as freed.

After each chunk it verifies the chunk's dumps, resumes from the latest verified one (a redshift
dump first at one cycle, enzo_output.resume_from), checks that the verified checkpoint came within
the 24-hour limit of the chunk's launch (enzo_output.checkpoint_in_time), and deletes the older
generation and this chunk's other CPU-time dumps. The final dump at z = 30 is the transition dump,
which is retained. A chunk that crashes, or leaves no verified dump, is a failure for the driver's
failure rule; the driver's retry calls this writer again, which gates and resumes from the same
verified dump.
"""
from dataclasses import dataclass, field

from experiments.stg04_3d.driver import chain
from experiments.stg04_3d.driver import enzo_output as eo


@dataclass
class ChunkOutput:
    """What one invocation of Enzo wrote: (cycle, kind, name) per dump, kinds "cpu", "redshift"
    or "final", and whether segment 1 reached z = 30 (its final dump written)."""
    dumps: list
    reached_end: bool


@dataclass
class Segment1Runner:
    invoke: object             # (resume name or None) -> ChunkOutput; runs one Enzo chunk
    verify: object             # name -> bool, the driver's full verification
    delete: object             # name -> bool, True only when the deletion is confirmed
    gate: object               # () -> None, raises chain.StopRun when space is short
    pause: object              # (why) -> raises chain.StopRun after recording why
    clock: object              # () -> wall seconds
    limit_s: float = eo.DAY_S
    resume: str = None         # the newest verified dump, where the next chunk starts
    held: list = field(default_factory=list)        # dumps of this segment still on the volume
    invocations: int = 0
    final: str = None

    def write(self, save=None):
        """Run segment 1 to its transition dump; the driver calls it as save 0's writer."""
        while self.final is None:
            self.gate()                                   # before every invocation and retry
            t0 = self.clock()
            self.invocations += 1
            try:
                out = self.invoke(self.resume)
            except Exception as e:                        # a crash or a watcher stop
                raise chain.Failure(f"segment-1 chunk failed: {e}") from e
            self.held.extend(n for _, _, n in out.dumps)
            verified = {n for _, _, n in out.dumps if self.verify(n)}
            wall = self.clock() - t0
            if not verified:
                raise chain.Failure("segment-1 chunk left no verified dump")
            if not eo.checkpoint_in_time(wall, self.limit_s):
                self.pause(f"segment-1 checkpoint {wall / 3600:.2f} h after launch, over the "
                           f"{self.limit_s / 3600:.0f} h limit")
            newest = eo.resume_from(out.dumps, verified)
            if out.reached_end:
                if newest[1] != "final":
                    raise chain.Failure("segment 1 ended without a verified final dump")
                self.final = newest[2]
            self.resume = newest[2]
            self._release(keep=self.resume)
        return self.final

    def _release(self, keep):
        """Delete every held dump but the resume point; one not confirmed stays held."""
        still = []
        for n in self.held:
            if n == keep or not self.delete(n):
                still.append(n)
        self.held = still
