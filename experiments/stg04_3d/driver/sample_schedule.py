"""The exact segment-2 sample schedule, sealed and checked at every launch and every dump (Dots'
reviews: "exact schedule binding"; plan section 2, common/grid.py).

`sealed(cfg)` turns the run's option and combination into the list of saves, each with its kind,
grid index, age and the exact redshift string the generator writes as that chunk's stop
(CosmologyFinalRedshift and CosmologyOutputRedshift[0]); the list's canonical SHA-256 is the
schedule digest the sealed plan carries. `check_sealed` recomputes it from the generator, so a
schedule edited by hand, or a generator change, is caught before anything launches.

Segment 2 runs one chunk per save after the transition dump, in order. Chunk i starts from the
verified dump of save i - 1 and must stop exactly at save i: its launched parameter text passes
the native grammar, states CosmologyFinalRedshift and CosmologyOutputRedshift[0] equal to save
i's string, byte for byte, holds no other output-redshift slot or name, and keeps every other
output mode off. `next_index` refuses a skipped, repeated or out-of-order save, and
`dump_problems` checks that the dump the chunk wrote is save i: its own redshift equal to the
string within Enzo's printed precision, and a sealed phase-1 redshift stop (reason 1).

After Dots' 13:20 UTC review: save i is written by output slot i (1..499), so its sample is
RD{i:04d}/RedshiftOutput{i:04d} and the next chunk, staged from it, asks only for slot i + 1: the
native staging guard's refusal of a pending slot equal to the staged RD number never fires on the
schedule, and is checked for every chunk (`staging_problems`). Values are compared as the doubles
Enzo parses (a resume dump reprints them with %.17g). A sample is bound to its own stop: its time
equal to its StopTime, its CosmologyFinalRedshift equal to the save's, its redshift within 10^-9,
the slot's directory and name, and a cycle past its source's."""
import functools
import hashlib
import json
import math
import re

from experiments.stg04_3d.common import clock, grid
from experiments.stg04_3d.driver import enzo_chunk as ec

FORMAT = 1
SEGMENT1_Z = "30"


SAMPLE_Z_TOL = 1e-9
MAX_SLOT = 499


def slot(sched, i):
    """The output slot that writes save i: i itself, or i + the start's T2 index for a T2b
    schedule, so that the first chunk, staged from T2's RD of that index, never asks for the
    staged RD's own number (the native staging guard)."""
    return i + sched.get("slot_offset", 0)


def _index(sched, i):
    return (isinstance(i, int) and not isinstance(i, bool) and 1 <= i < len(sched["saves"])
            and slot(sched, i) <= MAX_SLOT)


def _float(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if x == x and x not in (float("inf"), float("-inf")) else None


def sample_name(i, sched=None):
    k = i if sched is None else slot(sched, i)
    return f"RD{k:04d}", f"RedshiftOutput{k:04d}"


def _z_string(save):
    if save.kind == "transition":
        return SEGMENT1_Z
    return f"{clock.redshift_at_age(save.t_myr):.6f}"   # as generator.chunk writes it


@functools.lru_cache(maxsize=16)
def _grid(option, combination):
    return tuple(grid.schedule(option, combination))


@functools.lru_cache(maxsize=16)
def _sealed(cfg):
    saves = _grid(cfg.option, cfg.combination)
    body = {"format": FORMAT, "run": cfg.name, "option": cfg.option, "combination": cfg.combination,
            "saves": [{"i": i, "kind": s.kind, "k": s.k, "t_myr": f"{s.t_myr:.6f}", "z": _z_string(s)}
                      for i, s in enumerate(saves)]}
    return json.dumps(dict(body, digest=_digest(body)))


def sealed(cfg):
    """The run's sealed schedule (computed once per process for a configuration: the generator
    and the clock are fixed within a process, and each call returns a fresh copy)."""
    return json.loads(_sealed(cfg))


def sealed_t2b(t2_sched, start_i, first_e1_myr, times, t0_myr):
    """T2b's schedule (generator.t2b_plan): save 0 is T2's save start_i (its transition or a
    kept dump before T2's first sampled E1 event, restarted from a hard-linked, resealed copy),
    then a dense save at each time of the plan, on the 0.275 Myr grid from the transition age
    t0_myr. It names its source (T2's schedule digest and the save) and the E1 time it was
    planned from, and its slots start after the source's index."""
    from experiments.stg04_3d.params import generator as g
    if not (isinstance(start_i, int) and 0 <= start_i < len(t2_sched["saves"])):
        raise ValueError("the start is not one of T2's saves")
    src = t2_sched["saves"][start_i]
    if t2_sched.get("run") != "T2" or src["kind"] not in ("transition", "kept"):
        raise ValueError("T2b starts from a T2 transition or kept save")
    saves = [{"i": 0, "kind": "start", "k": src["k"], "t_myr": src["t_myr"], "z": src["z"]}]
    for n, t in enumerate(times, 1):
        k = round((t - t0_myr) / g.T2B_DT_MYR)
        if abs(t0_myr + k * g.T2B_DT_MYR - t) > 1e-6:
            raise ValueError(f"{t} Myr is not on T2b's 0.275 Myr grid")
        saves.append({"i": n, "kind": "dense", "k": k, "t_myr": f"{t:.6f}",
                      "z": f"{clock.redshift_at_age(t):.6f}"})
    zs = [float(x["z"]) for x in saves]
    if any(b >= a for a, b in zip(zs, zs[1:])):
        raise ValueError("T2b's redshifts do not decrease strictly")
    if len(saves) - 1 + start_i > MAX_SLOT:
        raise ValueError(f"T2b would need output slots past {MAX_SLOT}")
    body = {"format": FORMAT, "run": "T2b", "slot_offset": start_i,
            "source": {"run": "T2", "schedule_digest": t2_sched["digest"], "save": start_i},
            "first_e1_myr": f"{first_e1_myr:.6f}", "saves": saves}
    return dict(body, digest=_digest(body))


def t2b_from_t2(t2_sched, t2_cfg, first_e1_myr):
    """T2b's sealed schedule from T2's sealed schedule and the first sampled E1 time, through
    the generator's own plan (None when there is nothing to run is the caller's case); computed
    once per process for the exact inputs, a fresh copy each call. The event time must be a
    finite number of Myr after T2's transition and no later than z = 16 (T2b's premise), refused
    before any grid is built (Dots' 16:13 UTC review, item 2)."""
    e1 = first_e1_myr
    if isinstance(e1, bool) or not isinstance(e1, (int, float)) or not math.isfinite(e1):
        raise ValueError(f"the first E1 time {first_e1_myr!r} is not a finite number of Myr")
    t0 = float(t2_sched["saves"][0]["t_myr"])
    t16 = clock.age_myr(16.0)
    if not t0 < e1 <= t16:
        raise ValueError(f"the first E1 time {e1} Myr is not after T2's transition ({t0:.6f}) "
                         f"and by z = 16 ({t16:.6f} Myr)")
    return json.loads(_t2b(json.dumps(t2_sched, sort_keys=True), t2_cfg, float(e1)))


@functools.lru_cache(maxsize=16)
def _t2b(t2_json, t2_cfg, first_e1_myr):
    from experiments.stg04_3d.params import generator as g
    t2_sched = json.loads(t2_json)
    saves = list(_grid(t2_cfg.option, t2_cfg.combination))
    plan = g.t2b_plan(saves, first_e1_myr, True)
    start_i = saves.index(plan["restart_from"])
    t0 = next(s.t_myr for s in saves if s.kind == "transition")
    return json.dumps(sealed_t2b(t2_sched, start_i, first_e1_myr, plan["times"], t0))


def check_sealed_t2b(sched, t2_sched, t2_cfg):
    """Problems with a stored T2b schedule: its digest, T2's schedule being the generator's,
    the source named being that schedule, and equality with what the plan gives now."""
    body = {k: v for k, v in sched.items() if k != "digest"}
    p = [] if _digest(body) == sched.get("digest") else ["the T2b schedule's digest does not match its saves"]
    p += check_sealed(t2_sched, t2_cfg)
    if sched.get("source", {}).get("schedule_digest") != t2_sched.get("digest"):
        p.append("the T2b schedule names another T2 schedule")
    try:
        if t2b_from_t2(t2_sched, t2_cfg, float(sched["first_e1_myr"])) != sched:
            p.append("the T2b schedule is not the plan's for this T2 schedule and E1 time")
    except (KeyError, TypeError, ValueError) as e:
        p.append(f"the T2b schedule cannot be rebuilt from its plan ({e})")
    return p


def _digest(body):
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def check_sealed(sched, cfg):
    """Problems with a stored schedule: its digest, and its equality with the generator's now."""
    body = {k: v for k, v in sched.items() if k != "digest"}
    p = []
    if _digest(body) != sched.get("digest"):
        p.append("the schedule's digest does not match its saves")
    if sealed(cfg) != sched:
        p.append("the schedule is not the generator's for this run")
    return p


_SLOT = re.compile(r"^CosmologyOutputRedshift(Name)?\[([0-9]+)\]$")


def chunk_problems(sched, i, text):
    """Problems with launching chunk i (1-based over the saves after the transition) from text."""
    saves = sched["saves"]
    if not _index(sched, i):
        return [f"chunk {i!r} is not one of the schedule's {len(saves) - 1} chunks"]
    p = ec.grammar_problems(text)
    if p:
        return p
    prm = ec.read_params_text(text)
    z = float(saves[i]["z"])
    if _float(prm.get("CosmologyFinalRedshift")) != z:
        p.append(f"CosmologyFinalRedshift {prm.get('CosmologyFinalRedshift')!r} is not save {i}'s {z!r}")
    slots = {k: v for k, v in prm.items() if _SLOT.match(k)}
    key = f"CosmologyOutputRedshift[{slot(sched, i)}]"
    if set(slots) != {key} or _float(slots[key]) != z:
        p.append(f"the output-redshift slots {slots} are not exactly slot {slot(sched, i)} at {z!r}")
    for k in ec.OUTPUT_MODES_OFF:
        if k in prm and not ec.mode_is_off(k, prm[k]):
            p.append(f"{k} = {prm[k]} would write an output off the schedule")
    # periodic data dumps are off in segment 2 (the generator's 10^9 cycles, or 0); a CPU-time
    # stop still writes its restart dump, which is a restart point and never a sample
    if prm.get("CycleSkipDataDump", "0") not in ("0", "1000000000"):
        p.append(f"CycleSkipDataDump = {prm['CycleSkipDataDump']} would write periodic dumps")
    if "dtDataDump" in prm and not ec.mode_is_off("dtRestartDump", prm["dtDataDump"]):
        p.append(f"dtDataDump = {prm['dtDataDump']} would write periodic dumps")
    return p


def staging_problems(sched, i, resume_dir, name, launched_text):
    """The native staging guard on chunk i's launched copy, staged from resume_dir/name: the
    transition dump or a CPU-time stop for chunk 1, save i - 1's sample or a CPU-time stop of
    chunk i otherwise. The guard must raise nothing and refuse nothing."""
    raised, bad = ec.staging_guard(resume_dir, name, ec.read_params_text(launched_text))
    return bad + ([f"the staging guard would still raise {raised}"] if raised else [])


def segment1_problems(text):
    prm = ec.read_params_text(text)
    p = ec.grammar_problems(text)
    if prm.get("CosmologyFinalRedshift") != SEGMENT1_Z:
        p.append("segment 1 does not stop at the transition redshift 30")
    if any(_SLOT.match(k) for k in prm):
        p.append("segment 1 carries an output-redshift slot")
    return p


def next_index(sched, done):
    """The next chunk, given the saves verified so far in order (0 is the transition dump)."""
    n = len(sched["saves"])
    if done != list(range(len(done))) or not done:
        raise ValueError(f"the verified saves {done} are not 0, 1, 2, ... in order")
    if len(done) >= n:
        raise ValueError("every save is done")
    return len(done)


def dump_problems(sched, i, prm, rel_path, source_cycle, source_time=None):
    """Problems with taking a dump as save i: prm is its parameter file as read, rel_path its
    path under the run root, source_cycle (and source_time, when given) the cycle and time of the
    dump the chunk started from: the sample's must be strictly later."""
    if not _index(sched, i):
        return [f"{i!r} is not one of the schedule's saves after the transition"]
    z = float(sched["saves"][i]["z"])
    p = []
    d, n = sample_name(i, sched)
    parts = rel_path.split("/") if isinstance(rel_path, str) else []
    if len(parts) < 2 or parts[-2:] != [d, n]:
        p.append(f"the sample {rel_path!r} is not slot {slot(sched, i)}'s {d}/{n}")
    got = _float(prm.get("CosmologyCurrentRedshift"))
    if got is None or not abs(got - z) <= SAMPLE_Z_TOL:
        p.append(f"the dump's redshift {prm.get('CosmologyCurrentRedshift')} is not save {i}'s {z!r}")
    if _float(prm.get("CosmologyFinalRedshift")) != z:
        p.append("the dump's own stop redshift is not the save's")
    t, stop = _float(prm.get("InitialTime")), _float(prm.get("StopTime"))
    if t is None or stop is None or t != stop:
        p.append(f"the dump's time {prm.get('InitialTime')} is not its stop time {prm.get('StopTime')}")
    if prm.get("Stg04CheckpointPhase", "").strip() != "1" or prm.get("Stg04CheckpointReason", "").strip() != "1":
        p.append("the dump is not a sealed redshift stop (phase 1, reason 1)")
    cyc = prm.get("InitialCycleNumber", "")
    if not (isinstance(source_cycle, int) and re.fullmatch(r"[0-9]+", cyc) and int(cyc) > source_cycle):
        p.append(f"the dump's cycle {cyc!r} is not past its source's {source_cycle!r}")
    if source_time is not None:
        st = _float(source_time)
        if t is None or st is None or not t > st:
            p.append(f"the dump's time {prm.get('InitialTime')} does not follow its source's {source_time}")
    return p
