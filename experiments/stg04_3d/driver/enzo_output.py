"""Which dumps Enzo writes around a StopCPUTime stop, from the pinned source (Enzo 7409c9a;
Dots 0e0ce31 item 2), so the driver can reserve space for them and resume from the right one.

Per root cycle, EvolveHierarchy adds the cycle's wall time to CPUTime, sets Stop when
CPUTime >= StopCPUTime (EvolveHierarchy.C:562-584), rebuilds level 0 and calls CheckForOutput,
which resets WroteData and then:
- writes a CPU-time dump when CPUTime + last > (1 - last / StopCPUTime) * StopCPUTime, that is
  CPUTime + 2 * last > StopCPUTime (CheckForOutput.C:122-151), whether or not the run stops;
- writes a redshift dump for every target redshift reached this cycle (214-250), on the same
  cycle too.
After the loop, a final dump is written only if that last call wrote nothing and periodic dumps
are enabled (764-773). On a StopCPUTime stop the stopping cycle always meets the CPU-time rule,
so the final writer never runs; it matters for a StopTime stop (segment 1's end at z = 30),
which is why the generator enables periodic dumps.
Every dump is written with CPUTime set to 0, so each records InitialCPUTime = 0.

So a stop can bring several dumps: CPU-time dumps on each cycle in the last 2 * last before the
limit, the stopping cycle's own, and any redshift dump on those cycles. This module models that
rule for a trace of root cycles, bounds the count for space reservation, picks the dump the
driver resumes from, and sets segment 1's stop so that it lands before 24 wall hours. T1 checks
the model against the real build: a near-limit cycle, the stopping cycle and a coincident
target redshift."""
import math
from dataclasses import dataclass

DAY_S = 86400.0


@dataclass(frozen=True)
class Cycle:
    cpu_after: float          # Enzo's CPUTime after this root cycle, in seconds
    last: float               # this cycle's wall time (LastCycleCPUTime)
    redshift_targets: int = 0  # target redshifts reached on this cycle


def dumps_written(cycles, stop_cpu):
    """[(cycle number, kind)] that Enzo writes over this trace, and the cycle it stops on (None
    if it does not stop within the trace). Kinds: "cpu", "redshift", "final"."""
    if not (stop_cpu > 0):
        raise ValueError("StopCPUTime must be positive")
    out, wrote = [], False
    for k, c in enumerate(cycles):
        if not (c.last > 0 and c.cpu_after >= 0):
            raise ValueError("cycle times must be positive")
        stop = c.cpu_after >= stop_cpu
        wrote = False
        if c.cpu_after + 2 * c.last > stop_cpu:
            out.append((k, "cpu"))
            wrote = True
        for _ in range(c.redshift_targets):
            out.append((k, "redshift"))
            wrote = True
        if stop:
            if not wrote:
                out.append((k, "final"))
            return out, k
    return out, None


def max_cpu_dumps(last_min, last_max):
    """An upper bound on the CPU-time dumps one stop writes when every root cycle takes between
    last_min and last_max: they start once CPUTime > StopCPUTime - 2 * last_max and each cycle
    adds at least last_min, through the stopping cycle."""
    if not (0 < last_min <= last_max):
        raise ValueError("need 0 < last_min <= last_max")
    return math.floor(2 * last_max / last_min) + 1


def resume_from(dumps, verified):
    """The dump the driver restarts from: the verified dump of the highest cycle; at one cycle
    a redshift dump (a retained file) is preferred to a CPU-time or final dump of the same
    state. `dumps` are (cycle, kind, name); `verified` names the verified ones."""
    ok = [d for d in dumps if d[2] in verified]
    if not ok:
        raise ValueError("no verified dump to resume from")
    rank = {"redshift": 0, "cpu": 1, "final": 1}
    return max(ok, key=lambda d: (d[0], -rank[d[1]]))


def segment1_stop(longest_cycle_s, write_s, limit_s=DAY_S):
    """StopCPUTime for a segment-1 chunk: Enzo checks the limit once per root cycle and then
    writes, so the stop can overrun by one cycle and a write; leave twice that as margin so a
    restart point exists before the 24-hour interval ends."""
    if not (longest_cycle_s > 0 and write_s >= 0):
        raise ValueError("cycle and write times must be positive")
    stop = limit_s - 2 * (longest_cycle_s + write_s)
    if stop <= 0:
        raise ValueError("a root cycle and a write do not fit in the interval")
    return int(stop)


STOP_PLACEHOLDER = "@SEGMENT1_STOP_S@"


def fill_segment1_stop(enzo_text, longest_cycle_s, write_s, limit_s=DAY_S):
    """Fill the generator's segment-1 stop placeholder from measured times (the longest root
    cycle and the longest write seen so far, or T0's for the first chunk). Refuses a file with
    no placeholder or more than one, so a fixed cap is never overwritten."""
    if enzo_text.count(STOP_PLACEHOLDER) != 1:
        raise ValueError("expected exactly one segment-1 stop placeholder")
    return enzo_text.replace(STOP_PLACEHOLDER, str(segment1_stop(longest_cycle_s, write_s, limit_s)))
