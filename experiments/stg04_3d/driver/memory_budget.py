"""Memory budget for the particle-order patch and the writers' temporary top grid (Dots' 10:01,
10:46 and 12:31 UTC reviews: the sort and write peaks go into the sealed plan).

The production build has 64-bit integers (ENZO_INTEGERS = 64, so Enzo's `int` is 8 bytes),
64-bit positions (FLOAT), 64-bit `float` (ENZO_PRECISION = 64) and 64-bit particle numbers:
a particle with no attributes holds 3 + 3 position and velocity words, mass, number and type,
9 words or 72 bytes. The canonical sort's extra memory is two index arrays during the merge and
then one index array and one buffer of the widest field: 16 bytes per particle of the grid
being sorted, at most (measured: 512 MiB for 33,554,432 particles, t1/tools/sort_bench_int64.cc).

On more than one rank with ParallelRootGridIO = 0, each write builds a temporary copy of the
top grid on one rank (CommunicationCombineGrids) holding every level-0 particle, and sorts it:
that rank's write peak is its running peak plus 72 + 16 bytes per level-0 particle, plus the
combined grid's baryon fields. The plan's watcher stops the run past 85% of RAM, so a launch is
refused when the projected write peak of the worst rank passes that limit."""

WORD = 8
PARTICLE_BYTES = 9 * WORD
SORT_EXTRA_BYTES = 2 * WORD
WATCH_FRACTION = 0.85


def particle_bytes(attributes=0):
    return PARTICLE_BYTES + attributes * WORD


def write_peak(running_peak_bytes, top_particles, top_cells_with_ghosts, baryon_fields, attributes=0, ranks=1):
    """Projected peak of the rank that holds the combined top grid during a write."""
    if ranks == 1:          # no combined copy: the live top grid is written and sorted in place
        return running_peak_bytes + SORT_EXTRA_BYTES * top_particles
    return (running_peak_bytes + (particle_bytes(attributes) + SORT_EXTRA_BYTES) * top_particles
            + baryon_fields * WORD * top_cells_with_ghosts)


def launch_problems(ram_bytes, running_peaks, top_particles, top_cells_with_ghosts, baryon_fields,
                    attributes=0, others_bytes=0):
    """Problems with launching under the 85% watcher limit. `running_peaks` are the per-rank
    resident peaks measured in T2 at the planned rank count; `others_bytes` is everything else
    the watcher sums (the reducer and other ranks at the same moment are included by summing
    all ranks' running peaks with the worst rank's write extra)."""
    ranks = len(running_peaks)
    if ranks == 0 or ram_bytes <= 0 or min(running_peaks) <= 0 or top_particles < 0:
        return ["the budget needs a positive RAM size and one measured peak per rank"]
    worst = max(running_peaks)
    extra = write_peak(worst, top_particles, top_cells_with_ghosts, baryon_fields, attributes, ranks) - worst
    total = sum(running_peaks) + extra + others_bytes
    limit = WATCH_FRACTION * ram_bytes
    if total > limit:
        return [f"projected write-time total {total / 2**30:.2f} GiB passes the watcher's "
                f"{limit / 2**30:.2f} GiB (85% of RAM)"]
    return []
