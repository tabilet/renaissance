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
driver resumes from, and budgets segment 1's stop phase by phase (startup, cycles, the rebuild
and leaf decision after the stopping sample, the coincident writes, verification) so that a
verified checkpoint exists within 24 wall hours of launch. T1 checks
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


CHECKPOINT_REASONS = {1: "StopTime", 2: "StopCycle", 3: "StopCPUTime", 4: "scheduled restart"}


def checkpoint_phase(params):
    """(phase, reason) a dump's parameter file records (the restart-regrid patch writes
    Stg04CheckpointPhase and Stg04CheckpointReason); (None, None) when absent."""
    try:
        return int(params["Stg04CheckpointPhase"]), int(params["Stg04CheckpointReason"])
    except (KeyError, ValueError):
        return None, None


def is_checkpoint(params):
    """True only for a dump written before the loop rebuild on a qualifying stop (phase 1 with
    a known reason): the only dumps a restart repeats exactly, and the only ones Enzo restarts
    from without a probe override."""
    phase, reason = checkpoint_phase(params)
    return phase == 1 and reason in CHECKPOINT_REASONS


SEAL_KEYS = ("Stg04CheckpointPhase", "Stg04CheckpointReason")
PROBE_KEY = "Stg04RestartProbe"


def launch_check(text):
    """Problems that stop a real restart from this parameter file text: exactly one phase line
    and one reason line, phase 1 with a known reason, and no probe override (a probe flag is
    for scratch reload checks only and must never reach a real launch)."""
    problems, seen = [], {}
    for line in text.splitlines():
        if "=" not in line or line.lstrip().startswith("#"):
            continue
        k, v = (x.strip() for x in line.split("=", 1))
        if k in SEAL_KEYS or k == PROBE_KEY:
            seen.setdefault(k, []).append(v)
    for k in SEAL_KEYS:
        if len(seen.get(k, [])) != 1:
            problems.append(f"{k} appears {len(seen.get(k, []))} times")
    if PROBE_KEY in seen:
        problems.append(f"{PROBE_KEY} is set; a probe override never reaches a real launch")
    if not problems and not is_checkpoint({k: seen[k][0] for k in SEAL_KEYS}):
        problems.append(f"not a restartable checkpoint (phase {seen['Stg04CheckpointPhase'][0]}, "
                        f"reason {seen['Stg04CheckpointReason'][0]})")
    return problems


def resume_from(dumps, verified, checkpoints):
    """The dump the driver restarts from: among dumps that are both verified and restartable
    checkpoints (is_checkpoint), the one of the highest cycle; at one cycle a redshift dump (a
    retained file) is preferred to a CPU-time or final dump of the same state. A newer dump
    that is not a checkpoint (an ordinary redshift sample, a near-limit CPU-time dump written
    after the rebuild) is never chosen, so the previous checkpoint stays. At the chosen cycle
    every verified dump must be a checkpoint: a same-cycle dump of another phase is an error.
    `dumps` are (cycle, kind, name); `verified` and `checkpoints` are sets of names."""
    ok = [d for d in dumps if d[2] in verified and d[2] in checkpoints]
    if not ok:
        raise ValueError("no verified restartable checkpoint to resume from")
    rank = {"redshift": 0, "cpu": 1, "final": 1}
    best = max(ok, key=lambda d: (d[0], -rank[d[1]]))
    mixed = [d[2] for d in dumps if d[0] == best[0] and d[2] in verified and d[2] not in checkpoints]
    if mixed:
        raise ValueError(f"dumps of cycle {best[0]} have different phases: {sorted(mixed)}")
    return best


@dataclass(frozen=True)
class Phases:
    """Wall-time phases of one segment-1 chunk, from launch to a verified checkpoint (Dots'
    fifth review, item 2). Enzo's clock starts inside EvolveHierarchy (EvolveHierarchy.C:178),
    and each root cycle's sample (562-564) is the wall time since the previous sample, so
    CPUTime is exactly the wall time since that start; the stop is sampled before the root
    rebuild, the leaf decision and output.
    - startup_s: launch to that clock start (MPI start, reading the restart, initialization);
    - compute_s: a root cycle's own work, up to its sample;
    - post_sample_s: after the sample, the root rebuild and the floor-history leaf decision;
    - write_s: writing one dump;
    - verify_s: the driver's verification of the checkpoint it resumes from, including the
      required restart read-back.
    T0 and T1 time the whole interval between consecutive root samples and the whole stopping
    tail, so that no loop overhead falls outside these inputs (Dots' sixth review, item 2).
    basis is "bound" when each value is a true upper bound, "measured" when it is the
    largest value seen so far (T0's, then the run's), and "estimated" when it is neither, an
    estimate made before anything was timed (T1's chunk_64 legs, source notes §38)."""
    startup_s: float
    compute_s: float
    post_sample_s: float
    write_s: float
    verify_s: float
    basis: str = "measured"


@dataclass(frozen=True)
class Budget:
    stop_s: int
    basis: str               # "hard bound", "measured allowance" or "estimated allowance"
    worst_wall_s: float      # launch to verified checkpoint at this stop, on the inputs used


def stop_budget(ph, redshift_per_cycle_max=1, limit_s=DAY_S, headroom=1.5):
    """StopCPUTime so that a verified checkpoint exists within limit_s of launch. Worst case: the
    cycle before the stop already wrote a CPU-time dump and redshift_per_cycle_max redshift dumps,
    all counted in the stopping cycle's sample, so that sample is at most
    compute + post + (1 + r) writes; the stop sample lands before StopCPUTime + that sample; then
    come the stopping cycle's rebuild and leaf decision, its CPU-time dump and coincident redshift
    dumps (the full write path), and verification. With basis "measured" or "estimated" each
    phase is scaled by headroom and the result is an allowance, not a guarantee: the driver still records each
    chunk's launch-to-verified time against the limit (checkpoint_in_time)."""
    vals = (ph.startup_s, ph.compute_s, ph.post_sample_s, ph.write_s, ph.verify_s)
    if not all(v >= 0 for v in vals) or ph.compute_s <= 0:
        raise ValueError("phase times must be non-negative and a cycle positive")
    if not (isinstance(redshift_per_cycle_max, int) and redshift_per_cycle_max >= 0):
        raise ValueError("redshift dumps per cycle must be a non-negative integer")
    if ph.basis == "bound":
        k, label = 1.0, "hard bound"
    elif ph.basis in ("measured", "estimated"):
        if headroom < 1.0:
            raise ValueError("headroom must be at least 1")
        k, label = headroom, f"{ph.basis} allowance"
    else:
        raise ValueError("basis is 'bound', 'measured' or 'estimated'")
    st, c, post, w, v = (k * x for x in vals)
    writes = 1 + redshift_per_cycle_max
    sample_max = c + post + writes * w
    tail = sample_max + post + writes * w + v
    stop = limit_s - st - tail
    if stop <= 0:
        raise ValueError("the phases do not fit in the interval")
    stop = int(stop)
    return Budget(stop, label, st + stop + tail)


def simulate_chunk(ph, stop_cpu, compute_times, redshift_cycles=()):
    """Wall time from launch to the verified checkpoint, stepping Enzo's loop as in the pinned
    source: per cycle the work, the sample, the stop test, the rebuild and leaf decision, then
    every dump CheckForOutput writes on that cycle (CPU-time and redshift), and after the stop
    the verification. Returns (wall seconds, stopping cycle, dumps written on it)."""
    t = ph.startup_s
    mark, cpu = t, 0.0
    for k, c in enumerate(compute_times):
        t += c
        last = t - mark
        cpu += last
        mark = t
        stop = cpu >= stop_cpu
        t += ph.post_sample_s
        n = (1 if cpu + 2 * last > stop_cpu else 0) + (redshift_cycles.count(k))
        t += n * ph.write_s
        if stop:
            return t + ph.verify_s, k, n
    raise ValueError("the trace does not reach the stop")


def checkpoint_in_time(launch_to_verified_s, limit_s=DAY_S):
    """The gate on each chunk: a verified checkpoint existed within the limit of launch."""
    return launch_to_verified_s <= limit_s


STOP_PLACEHOLDER = "@SEGMENT1_STOP_S@"


def wall_cap_s(enzo_text):
    """The wall cap the generator wrote as a comment (24 h, or T3's two hours)."""
    caps = [line.split("=", 1)[1].strip() for line in enzo_text.splitlines()
            if line.startswith("# WallCapS =")]
    if len(caps) != 1:
        raise ValueError("expected exactly one wall cap")
    return float(caps[0])


def fill_segment1_stop(enzo_text, phases, redshift_per_cycle_max=1, limit_s=None):
    """Fill the generator's segment-1 stop placeholder from stop_budget (T0's phase times for the
    first chunk, then the run's largest), with the file's wall cap as the limit, or the chunk's
    interval when the run's outer budget leaves less. Refuses a file with no placeholder or more
    than one. Returns (text, Budget) so the run record keeps the basis."""
    if enzo_text.count(STOP_PLACEHOLDER) != 1:
        raise ValueError("expected exactly one segment-1 stop placeholder")
    cap = wall_cap_s(enzo_text)
    limit = cap if limit_s is None else min(cap, limit_s)     # the outer budget can only shorten
    b = stop_budget(phases, redshift_per_cycle_max, limit)
    return enzo_text.replace(STOP_PLACEHOLDER, str(b.stop_s)), b


def max_targets_in_window(target_times, window):
    """The most output redshifts (as code times) that fall in any window of the given length:
    the redshift dumps that can land on one stop's near-limit cycles when the window is their
    count times the largest root step. From the chunk's actual targets, not a default."""
    ts = sorted(target_times)
    best, j = 0, 0
    for i in range(len(ts)):
        while ts[i] - ts[j] > window:
            j += 1
        best = max(best, i - j + 1)
    return best
