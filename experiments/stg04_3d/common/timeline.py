"""One timeline policy for segment 2, used by the driver as it runs and by the forecast before
launch (Dots, 0054989 item 9), so the two cannot price different schedules.

The reducer and the reference pass run concurrently on the same dump, so a dump's processing
takes the slower of the two. Dump j-1 is processed while the chunk that writes dump j runs, so
that step takes the longer of the two. Each written dump is then verified. After the endpoint
chunk the final drain processes the endpoint dump alone, once. Segment 1, failed work and
pauses are added by the caller as they happen (driver) or as separate terms (forecast).

Worked case (Dots): three dumps, two 3 s chunks, both passes 5 s each, no verification time:
max(3, 5) + max(3, 5) + 5 = 15 s, of which 2 x (5 - 3) + 5 = 9 s is beyond the chunks."""
import math


def processing_hours(reducer_h, reference_h):
    """Concurrent passes: the slower one."""
    return max(float(reducer_h), float(reference_h))


def step_hours(chunk_h, processing_h):
    """A chunk and the processing of the dump before it, side by side."""
    return max(float(chunk_h), float(processing_h))


def stall_hours(chunk_h, processing_h):
    return max(0.0, float(processing_h) - float(chunk_h))


def segment2_hours(chunk_h, processing_h, verify_h=0.0):
    """chunk_h[i] writes dump i+1; processing_h[i] is dump i's processing (dump 0 is the
    transition dump, the last entry the endpoint). Returns (total, stall, drain)."""
    chunk_h, processing_h = list(chunk_h), list(processing_h)
    if len(processing_h) != len(chunk_h) + 1:
        raise ValueError("one processing time per dump, one chunk per dump after the first")
    for x in chunk_h + processing_h + [verify_h]:
        if not math.isfinite(float(x)) or float(x) < 0:
            raise ValueError("times must be finite and non-negative")
    steps = sum(step_hours(c, p) for c, p in zip(chunk_h, processing_h[:-1]))
    stall = sum(stall_hours(c, p) for c, p in zip(chunk_h, processing_h[:-1]))
    drain = processing_h[-1]
    verify = verify_h * len(processing_h)
    return steps + verify + drain, stall, drain
