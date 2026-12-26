"""Memory budget for writes and the particle-order patch, checked before every launch (Dots'
10:01, 10:46, 12:31 and 12:40 UTC reviews: the construction, sort and write peaks go into the
sealed plan, and the launch is refused past the watcher's limit).

Pinned build: ENZO_INTEGERS = ENZO_PRECISION = ENZO_PARTICLES = 64, so Enzo's `int`, `float`,
`FLOAT` and `PINT` are 8 bytes, and MAX_NUMBER_OF_PARTICLE_ATTRIBUTES = 4 (no WINDS). A particle
is 3 + 3 position and velocity words, mass, number, type and its attributes: 72 + 8A bytes.
A `particle_data` transfer record (typedefs.h) is 3 FLOAT + 3 float + mass + 4 attributes + PINT
+ type, grid, proc ints: 120 bytes whatever A is.

**The production plan sets ParallelRootGridIO = 1** (params/generator.py and the golden
segment-1 files), and then CommunicationCombineGrids returns at once: no combined copy exists.
Every rank writes its own grids in place, and a write's extra on rank r is the writer's
canonical sort of its largest grid (16 bytes per particle, nothing when already ordered) plus
Grid_WriteGrid's scratch: one field buffer of the grid's cells (`temp`, io_type, 8 bytes) per
field written at once, one more per derived output field (temperature, cooling time and the
like), and the particle buffers (`temp`, `tempPINT`, `tempint`: 24 bytes per particle). All
ranks write together, so the write extra is the sum over ranks. The combined-copy model below
is kept, and used, for the qualification fixtures and any plan with ParallelRootGridIO = 0;
the launch binds the plan's setting to the parameter file actually launched.

What happens on the rank that holds the combined top grid during a write with more than one
rank and ParallelRootGridIO = 0 (pinned CommunicationCombineGrids.C, Grid_Communication-
ReceiveRegion.C, Grid_CommunicationSendParticles.C, all in COMMUNICATION_SEND_RECEIVE mode):
- **Construction.** The combined grid's baryon fields are allocated on the first region
  receive: every field over the full combined grid with ghosts, twice when the dump is a data or
  restart dump (NEW_AND_OLD: WriteTime >= 0). Each tile's region arrives in its own buffer
  (fields x tile cells, twice for NEW_AND_OLD), freed after unpacking. Then each tile's
  particles arrive in a `particle_data` buffer, and the combined arrays are reallocated at the
  old count plus the new while the old arrays are still alive. So at tile k (K particles before
  it, n_k in it) the particle step holds 120 n_k + P K + P (K + n_k) bytes beyond the fields.
- **Sort.** The finished combined arrays (P N) and the canonical sort's two 8-byte index
  arrays (16 N).
- **Write.** The finished arrays and fields, plus the writer's own scratch (given, one field
  of the combined grid and one particle field by default).
Senders keep each tile's region and particle buffers until CommunicationBufferedSend frees
them on a later call, so every sender's buffers are counted as live during the whole write.
The three root phases do not overlap, so their maximum is taken. Rank-local sorts happen in
RebuildHierarchy, never during a write, so their sum (16 bytes per particle of each rank's
largest grid) is compared with the write as a separate maximum.

Running peaks come from one of two sources. An *allowance* is the sealed plan's conservative
per-rank figure, accepted only for a first launch. Every later launch needs *measured* peaks
from the same build and rank count, and the measured write high-water must not exceed what this
model projected for that write (otherwise the model is wrong and nothing launches)."""
import math
import re

BUILD = {"int": 8, "float": 8, "FLOAT": 8, "PINT": 8, "max_attributes": 4}
WATCH_FRACTION = 0.85
SORT_EXTRA_PER_PARTICLE = 16
SOURCES = ("allowance", "measured")


def particle_bytes(attributes, build=BUILD):
    return 3 * build["FLOAT"] + 4 * build["float"] + build["PINT"] + build["int"] + attributes * build["float"]


def transfer_bytes(build=BUILD):
    raw = 3 * build["FLOAT"] + (3 + 1 + build["max_attributes"]) * build["float"] + build["PINT"] + 3 * build["int"]
    return -(-raw // 8) * 8


def _count(v):
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


def _size(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v >= 0


def plan_problems(plan, build=BUILD):
    """Problems with the plan's inputs themselves; any problem refuses the launch."""
    p = []
    if build != BUILD:
        p.append(f"the build's word sizes {build} are not the pinned {BUILD}")
    ranks = plan.get("ranks")
    if not _count(ranks) or ranks < 1:
        return p + ["ranks must be a positive whole number"]
    for k in ("ram_bytes", "others_bytes", "write_scratch_bytes"):
        if not _size(plan.get(k)):
            p.append(f"{k} must be a finite non-negative number")
    if _size(plan.get("ram_bytes")) and plan["ram_bytes"] <= 0:
        p.append("ram_bytes must be positive")
    for k in ("combined_cells", "baryon_fields", "attributes", "root_rank"):
        if not _count(plan.get(k)):
            p.append(f"{k} must be a non-negative whole number")
    if _count(plan.get("attributes")) and plan["attributes"] > build["max_attributes"]:
        p.append("more attributes than the build holds")
    if _count(plan.get("root_rank")) and plan["root_rank"] >= ranks:
        p.append("the root rank is not one of the ranks")
    if not isinstance(plan.get("new_and_old"), bool):
        p.append("new_and_old must be true or false")
    if not isinstance(plan.get("parallel_root_grid_io"), bool):
        p.append("parallel_root_grid_io must be true or false")
    if not _count(plan.get("derived_output_fields")):
        p.append("derived_output_fields must be a non-negative whole number")
    for k in ("running", "largest_grid_particles", "largest_grid_cells"):
        v = plan.get(k)
        if not isinstance(v, list) or len(v) != ranks:
            p.append(f"{k} needs one entry per rank ({ranks})")
        elif not all((_size if k == "running" else _count)(x) for x in v):
            p.append(f"{k} has an entry that is not a finite non-negative number")
        elif k != "largest_grid_particles" and not all(x > 0 for x in v):
            p.append(f"{k} has an entry of zero; every rank holds memory and a grid")
        elif k == "largest_grid_particles" and sum(v) == 0:
            p.append("no rank holds a particle")
    tiles = plan.get("tiles")
    if plan.get("parallel_root_grid_io") is True and tiles is None:
        pass                                           # no combined copy, no tiles needed
    elif not isinstance(tiles, list) or not tiles:
        p.append("tiles must list every top-grid tile as [rank, particles, active cells]")
    else:
        for t in tiles:
            if (not isinstance(t, list) or len(t) != 3 or not all(_count(x) for x in t)
                    or t[0] >= ranks):
                p.append(f"tile {t!r} is not [rank, particles, active cells] on a known rank")
                break
        else:
            if _count(plan.get("combined_cells")) and sum(t[2] for t in tiles) > plan["combined_cells"]:
                p.append("the tiles hold more cells than the combined grid")
    if not (isinstance(plan.get("binary_sha256"), str) and re.fullmatch(r"[0-9a-f]{64}", plan["binary_sha256"])):
        p.append("binary_sha256 must name the build")
    if plan.get("running_source") not in SOURCES:
        p.append(f"running_source must be one of {SOURCES}")
    return p


def phases(plan, build=BUILD):
    """Extra bytes beyond the running peaks: each root phase, the senders' buffers, the write's
    maximum and the rank-local sorts."""
    P, S, w = particle_bytes(plan["attributes"], build), transfer_bytes(build), build["float"]
    own = [SORT_EXTRA_PER_PARTICLE * g + 24 * g + w * c * (1 + plan["derived_output_fields"])
           for g, c in zip(plan["largest_grid_particles"], plan["largest_grid_cells"])]
    local = SORT_EXTRA_PER_PARTICLE * sum(plan["largest_grid_particles"])
    if plan["parallel_root_grid_io"] or plan["ranks"] == 1:      # no combined copy is built
        return {"construction": 0, "sort": 0, "write": 0, "senders": 0, "own_writes": sum(own),
                "write_extra": sum(own), "local_sorts": local, "extra": max(sum(own), local)}
    m = 2 if plan["new_and_old"] else 1
    F, C, root = plan["baryon_fields"], plan["combined_cells"], plan["root_rank"]
    fields = F * C * w * m
    n_total = sum(t[1] for t in plan["tiles"])
    construction, K = 0, 0
    for rank, n, cells in plan["tiles"]:                    # in hierarchy order
        region = F * cells * w * m
        step = max(region, S * n + P * K + P * (K + n))
        construction = max(construction, fields + step)
        K += n
    sort = fields + (P + SORT_EXTRA_PER_PARTICLE) * n_total
    write = fields + P * n_total + plan["write_scratch_bytes"]
    senders = sum(F * cells * w * m + S * n for rank, n, cells in plan["tiles"] if rank != root)
    others = sum(x for r, x in enumerate(own) if r != root)    # their own subgrids' writes
    write_extra = senders + others + max(construction, sort, write)
    return {"construction": construction, "sort": sort, "write": write, "senders": senders,
            "own_writes": others, "write_extra": write_extra, "local_sorts": local,
            "extra": max(write_extra, local)}


def launch_problems(plan, build=BUILD, first_launch=False, binary_sha256=None):
    """Problems with launching. `plan` carries the measured RAM (host_ram), the other resident
    memory, the topology, the tiles and the running peaks with their source; for a measured
    source it also carries `measured`: {binary_sha256, ranks, write_high_water_bytes,
    projected_write_extra}."""
    p = plan_problems(plan, build)
    if p:
        return p
    if plan["running_source"] == "allowance" and not first_launch:
        return ["only a first launch may use the plan's allowance; this one needs measured peaks"]
    if binary_sha256 is None or plan["binary_sha256"] != binary_sha256:
        return ["the plan is not for this build"]
    if plan["running_source"] == "measured":
        m = plan.get("measured") or {}
        mp = m.get("plan")
        if not isinstance(mp, dict) or plan_problems(mp, build):
            return ["the measurement must carry the full plan it was taken under, itself valid"]
        if mp["binary_sha256"] != binary_sha256 or m.get("binary_sha256") != binary_sha256:
            return ["the measured peaks are not from this build"]
        if mp["ranks"] != plan["ranks"] or m.get("ranks") != plan["ranks"]:
            return ["the measured peaks are not from this rank count"]
        if not (isinstance(m.get("record_sha256"), str) and re.fullmatch(r"[0-9a-f]{64}", m["record_sha256"])):
            return ["the measurement names no record (its SHA-256)"]
        if mp["running"] != plan["running"]:
            return ["the running peaks are not the measured ones"]
        hw = m.get("write_high_water_bytes")
        proj = phases(mp, build)["write_extra"]           # computed here, never taken as given
        if not (_size(hw) and hw > 0):
            return ["the measured write high-water must be a positive finite number"]
        if hw > proj:
            return [f"the measured write high-water {hw / 2**30:.2f} GiB passed the model's "
                    f"{proj / 2**30:.2f} GiB; the model is wrong"]
    ph = phases(plan, build)
    total = sum(plan["running"]) + ph["extra"] + plan["others_bytes"]
    limit = WATCH_FRACTION * plan["ram_bytes"]
    if total > limit:
        return [f"projected peak {total / 2**30:.2f} GiB passes the watcher's {limit / 2**30:.2f} "
                f"GiB (85% of RAM): running {sum(plan['running']) / 2**30:.2f}, write extra "
                f"{ph['write_extra'] / 2**30:.2f}, local sorts {ph['local_sorts'] / 2**30:.2f}, "
                f"others {plan['others_bytes'] / 2**30:.2f}"]
    return []


def host_ram(meminfo_text, cgroup_max_text=None):
    """The smaller of MemTotal and the cgroup's memory.max ("max" means no limit), in bytes."""
    m = re.search(r"^MemTotal:\s+(\d+) kB$", meminfo_text, re.M)
    if not m:
        raise ValueError("no MemTotal line")
    ram = int(m.group(1)) * 1024
    if cgroup_max_text is not None:
        t = cgroup_max_text.strip()
        if t != "max":
            if not re.fullmatch(r"[0-9]+", t):
                raise ValueError(f"unreadable cgroup limit {t!r}")
            ram = min(ram, int(t))
    return ram


def gate(plan_fn, first_launch_fn, binary_sha256, stop):
    """A gate for the runner: before every invocation the plan is read again (with fresh RAM and
    other-memory readings) and a problem stops the run before anything launches."""
    def check():
        bad = launch_problems(plan_fn(), first_launch=first_launch_fn(), binary_sha256=binary_sha256)
        if bad:
            stop("memory budget: " + "; ".join(bad))
    return check


def parameter_problems(plan, enzo_text):
    """The plan's ParallelRootGridIO and attribute count against the file Enzo is given."""
    seen = {}
    for line in enzo_text.splitlines():
        for k in ("ParallelRootGridIO", "NumberOfParticleAttributes"):
            if line.startswith(k + " ") or line.startswith(k + "="):
                seen[k] = line.split("=", 1)[1].strip()
    from experiments.stg04_3d.driver import enzo_chunk as ec     # the native grammar first
    p = ec.grammar_problems(enzo_text)
    if seen.get("ParallelRootGridIO") != ("1" if plan.get("parallel_root_grid_io") is True else "0"):
        p.append(f"the plan's parallel_root_grid_io does not match the launched file's "
                 f"ParallelRootGridIO {seen.get('ParallelRootGridIO')!r}")
    if seen.get("NumberOfParticleAttributes") != str(plan.get("attributes")):
        p.append(f"the plan's attribute count does not match the launched file's "
                 f"{seen.get('NumberOfParticleAttributes')!r}")
    return p


def in_use(meminfo_text):
    """Memory already in use on the host (MemTotal - MemAvailable), in bytes."""
    got = {k: int(v) * 1024 for k, v in re.findall(r"^(MemTotal|MemAvailable):\s+(\d+) kB$", meminfo_text, re.M)}
    if set(got) != {"MemTotal", "MemAvailable"}:
        raise ValueError("MemTotal or MemAvailable missing")
    return got["MemTotal"] - got["MemAvailable"]


def live_plan(static, meminfo="/proc/meminfo", cgroup="/sys/fs/cgroup/memory.max", read=None):
    """The sealed plan with fresh host readings: RAM (MemTotal or the cgroup limit, the smaller)
    and everything already resident on the host as others_bytes."""
    read = read or (lambda p: open(p).read())
    text = read(meminfo)
    try:
        cg = read(cgroup)
    except FileNotFoundError:
        cg = None
    return dict(static, ram_bytes=host_ram(text, cg), others_bytes=in_use(text))
