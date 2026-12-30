"""HS-23, the real-dump checks of the verifier, chunk adapter and cap (source notes §34, design
accepted by Dots on 2026-12-22 at 01:13 UTC). This module holds sub-verdict 1, the verifier on
real dumps with its nine intended-check corruptions, and the space and time gate every
operation passes before it writes (sub-verdict 4's records for it). The chunk adapter and the
cap (sub-verdicts 2 and 3) come next. Nothing here runs Enzo itself: the verifier it is given
does, through its no-step reload.

A fault copy is a writable copy of one clean dump in its own scratch run directory, with an
OutputLog line naming the copy, so the common "not in OutputLog" check never rejects it. Each
copy must first pass the same verifier unmutated; then exactly one corruption is applied and the
copy must fail, with at least one problem from that corruption's intended check. The source
dumps' file hashes are taken before and after, and must not change."""
import json
import os
import shutil
import time

# Each corruption: its name, what it does, and the check that must reject it, as a test on one
# problem string of the verifier (driver/enzo_verify.py's wording).
CORRUPTIONS = (
    ("flip_float", "one bit flipped in a float field's stored payload", "payload"),
    ("flip_particle", "one bit flipped in the 8-byte particle_index payload", "payload"),
    ("truncate", "a grid file cut to half its size", "open"),
    ("remove_file", "a grid file removed", "missing file"),
    ("empty_group", "every dataset of one grid group deleted", "missing dataset"),
    ("extra_dataset", "a dataset added that the schema does not hold", "not in the schema"),
    ("other_stem", "a grid file renamed to another dump's stem, the hierarchy following it", "other stem"),
    ("hierarchy_missing", "the hierarchy naming a file that does not exist", "missing file"),
    ("duplicate_grid", "one grid's hierarchy block listed twice", "grid listed twice"),
)


def intended(check, problem, target=None):
    """Whether one verifier problem comes from the named check and names the mutated file or
    dataset. `target` is (file name, dataset or grid group, grid ID) as `apply` returns it."""
    f, ds, gid = (tuple(target) + (None, None, None))[:3] if target else (None, None, None)
    if check == "payload":
        common = ("not in the schema", ": missing", "shape ", "kind ", "item size", "without Fletcher32")
        return problem.startswith(f"{f}:{ds}: ") and not any(c in problem for c in common)
    if check == "open":
        return (problem.startswith(f"{f}: ") and "missing file" not in problem
                and "not a file of this dump" not in problem)
    if check == "missing file":
        return problem == f"{f}: missing file"
    if check == "missing dataset":
        return problem.startswith(f"{f}:{ds}/") and problem.endswith(": missing")
    if check == "not in the schema":
        return problem == f"{f}:{ds}: not in the schema"
    if check == "other stem":
        return problem.startswith(f"{f}: not a file of this dump")
    if check == "grid listed twice":
        return f"grid {gid} is listed twice in the hierarchy" in problem
    raise ValueError(check)


def _writable(path):
    """A file the step may change: owner-writable by mode, as a non-root user needs it."""
    import stat
    if not os.stat(path).st_mode & stat.S_IWUSR:
        raise PermissionError(f"{path} is not writable")


def _hierarchy(param_path):
    with open(param_path + ".hierarchy") as f:
        return f.read()


def _write_hierarchy(param_path, text):
    with open(param_path + ".hierarchy", "w") as f:
        f.write(text)


def _first_grid_block(text):
    lines = text.splitlines(keepends=True)
    start = next(i for i, ln in enumerate(lines) if ln.strip().startswith("Grid ="))
    end = next((i for i in range(start + 1, len(lines))
                if lines[i].strip().startswith(("Grid =", "Pointer:"))), len(lines))
    return lines, start, end


def apply(name, param_path, backend, ev):
    """Apply one corruption to the copy at param_path; returns the target its check needs."""
    grids = ev.parse_hierarchy(param_path)
    g0 = grids[0]
    grp = f"Grid{g0['id']:08d}"
    base0 = os.path.basename(g0["baryon_file"])
    if name == "flip_float":
        field = sorted(backend.float_fields(g0["baryon_file"], grp))[0]
        _writable(g0["baryon_file"])
        backend.flip(g0["baryon_file"], f"{grp}/{field}")
        return (base0, f"{grp}/{field}", g0["id"])
    if name == "flip_particle":
        g = next(x for x in grids if x["n_particles"])
        pgrp = f"Grid{g['id']:08d}"
        _writable(g["particle_file"])
        backend.flip(g["particle_file"], f"{pgrp}/particle_index", itemsize=8)
        return (os.path.basename(g["particle_file"]), f"{pgrp}/particle_index", g["id"])
    if name == "truncate":
        _writable(g0["baryon_file"])
        size = os.path.getsize(g0["baryon_file"])
        with open(g0["baryon_file"], "r+b") as f:
            f.truncate(size // 2)
        return (base0, None, g0["id"])
    if name == "remove_file":
        os.remove(g0["baryon_file"])
        return (base0, None, g0["id"])
    if name == "empty_group":
        _writable(g0["baryon_file"])
        backend.empty_group(g0["baryon_file"], grp)
        return (base0, grp, g0["id"])
    if name == "extra_dataset":
        _writable(g0["baryon_file"])
        backend.add_dataset(g0["baryon_file"], f"{grp}/HS23_Extra")
        return (base0, f"{grp}/HS23_Extra", g0["id"])
    if name == "other_stem":
        d = os.path.dirname(param_path)
        other = "HS23" + base0
        os.rename(g0["baryon_file"], os.path.join(d, other))
        _writable(param_path + ".hierarchy")
        _write_hierarchy(param_path, _hierarchy(param_path).replace(base0, other))
        return (other, None, g0["id"])
    if name == "hierarchy_missing":
        text = _hierarchy(param_path)
        lines, start, end = _first_grid_block(text)
        for i in range(start, end):
            if lines[i].strip().startswith("BaryonFileName"):
                lines[i] = lines[i].replace(base0, base0 + "9")
                break
        _writable(param_path + ".hierarchy")
        _write_hierarchy(param_path, "".join(lines))
        return (base0 + "9", None, g0["id"])
    if name == "duplicate_grid":
        lines, start, end = _first_grid_block(_hierarchy(param_path))
        _writable(param_path + ".hierarchy")
        _write_hierarchy(param_path, "".join(lines[:end] + lines[start:end] + lines[end:]))
        return (None, None, g0["id"])
    raise ValueError(name)


class Budget:
    """The space and time gate for every operation of the step (source notes §34, item 4; Dots'
    review of e38c714, item 2). Each reserved root is an existing directory on one filesystem;
    a path belongs to it only if the path lies under it (by path components, not a string
    prefix) and its nearest existing ancestor is on the same device. Before each operation:
    the step's own allocation on that root must hold the operation's bytes beside what the step
    already holds there, measured free space less those bytes must stay at or above the rest of
    T1's need, and the time before T1's one absolute deadline must cover the operation's time.
    After each operation, `after` checks the clock against the deadline. Refusals come before
    the operation writes."""

    def __init__(self, reserve, rest_of_t1, deadline, clock=time.time,
                 free=lambda p: shutil.disk_usage(p).free, device=lambda p: os.stat(p).st_dev):
        self.reserve, self.rest = dict(reserve), dict(rest_of_t1)
        self.deadline, self.clock, self.free, self.device = deadline, clock, free, device
        self.records, self.held, self.peak = [], {p: 0 for p in self.reserve}, {p: 0 for p in self.reserve}
        if self.clock() >= self.deadline:
            raise Refused("T1's deadline has passed: the step starts nothing")
        for p in self.reserve:
            if not os.path.isdir(p):
                raise Refused(f"{p}: the reserved root must already exist")
            f = self.free(p)
            self.records.append({"what": "start", "path": p, "free": f})
            if f < self.reserve[p] + self.rest.get(p, 0):
                raise Refused(f"{p}: {f} bytes free, the step reserves {self.reserve[p]} and the rest "
                              f"of T1 needs {self.rest.get(p, 0)}")

    def _root(self, path):
        real = os.path.realpath(path)
        q = real
        while not os.path.exists(q):
            q = os.path.dirname(q)
        for p in self.reserve:
            rp = os.path.realpath(p)
            if os.path.commonpath([rp, real]) == rp and self.device(q) == self.device(rp):
                return p
        return None

    def need(self, what, path, nbytes, seconds):
        key = self._root(path)
        if key is None:
            raise Refused(f"{what}: {path} is on no reserved filesystem")
        f = self.free(key)
        left = self.deadline - self.clock()
        self.records.append({"what": what, "path": key, "free": f, "need": nbytes, "held": self.held[key],
                             "time_left_s": left, "need_s": seconds})
        if left <= 0:
            raise Refused(f"{what}: no time left before T1's deadline")
        if self.held[key] + nbytes > self.reserve[key]:
            raise Refused(f"{what}: {self.held[key]} + {nbytes} bytes over HS-23's allocation of {self.reserve[key]}")
        if f - nbytes < self.rest.get(key, 0):
            raise Refused(f"{what}: {f} bytes free, {nbytes} needed beyond the rest of T1's {self.rest.get(key, 0)}")
        if left < seconds:
            raise Refused(f"{what}: {left:.0f} s left before T1's deadline, {seconds:.0f} s needed")
        return key

    def hold(self, key, nbytes):
        self.held[key] += nbytes
        self.peak[key] = max(self.peak[key], self.held[key])

    def drop(self, key, nbytes):
        self.held[key] = max(0, self.held[key] - nbytes)

    def after(self, what):
        """The clock after an operation: past T1's deadline, the operation is late."""
        late = self.clock() > self.deadline
        self.records.append({"what": f"after {what}", "late": late, "t": self.clock()})
        if late:
            raise Late(f"{what} ended after T1's deadline")

    def end(self):
        for p in self.reserve:
            f = self.free(p)
            self.records.append({"what": "end", "path": p, "free": f, "peak_held_estimate": self.peak[p],
                                 "held_at_end": self.held[p], "rest_of_t1_kept": f >= self.rest.get(p, 0)})


class Refused(RuntimeError):
    """An operation the remaining space or time cannot fund, refused before it writes."""


class Late(RuntimeError):
    """An operation that ended after T1's deadline; its evidence stays."""


def dump_bytes(ec, param_path):
    return sum(os.path.getsize(p) for p in ec.dump_files(param_path))


def dir_bytes(d):
    return sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(d) for f in fs)


def allocated_bytes(d):
    """Bytes the filesystem has allocated to the files under d (st_blocks), not their lengths,
    each inode counted once, so the reload's hard links to an input are not counted twice
    (Dots' review of bca03a1, item 3)."""
    total, seen = 0, set()
    for r, _, fs in os.walk(d):
        for f in fs:
            try:
                st = os.lstat(os.path.join(r, f))
            except FileNotFoundError:
                continue
            if (st.st_dev, st.st_ino) in seen:
                continue
            seen.add((st.st_dev, st.st_ino))
            total += st.st_blocks * 512
    return total


def fault_copy(src_param, scratch, tag, ev):
    """A writable copy of the dump directory in its own run directory, logged in that
    directory's OutputLog so the copy's provenance matches. Each copied file must be its own
    inode, not the source's."""
    from experiments.stg04_3d.t1.stages import writable_copy
    run = os.path.join(scratch, tag)
    os.makedirs(run)
    src_dir = os.path.dirname(src_param)
    d = writable_copy(src_dir, os.path.join(run, os.path.basename(src_dir)))
    for f in os.listdir(d):
        a, b = os.stat(os.path.join(d, f)), os.stat(os.path.join(src_dir, f))
        if (a.st_dev, a.st_ino) == (b.st_dev, b.st_ino):
            raise RuntimeError(f"{f}: the copy shares the source's inode")
    p = os.path.join(d, os.path.basename(src_param))
    rel = os.path.relpath(p, run)
    with open(os.path.join(run, "OutputLog"), "w") as f:
        f.write(f"DATASET WRITTEN ./{rel} 0 0 0 1\n")
    return run, p


def _delete(d):
    shutil.rmtree(d)


def _rewritable(d):
    """After the unmutated reload made the copy's own files read-only (restart_check links them
    read-only), give owner write back to the copy's files only."""
    for root, _, files in os.walk(d):
        for f in files:
            os.chmod(os.path.join(root, f), 0o644)


def _inventory(ec, sources):
    import stat
    return {p: {os.path.basename(f): (ec.sha256(f), stat.S_IMODE(os.stat(f).st_mode)) for f in ec.dump_files(p)}
            for p in sources}


def schema_covers(ev, h5py, frozen, param_path):
    """Whether the frozen schema covers this dump's role: every item size it holds equals the
    frozen one, and every extra dataset it holds is a frozen extra. Returns (ok, record)."""
    o = ev.observed_schema(h5py, param_path)
    groups = {"field_itemsize": None, "particle_float_itemsize": ev.POSITION + ev.VELOCITY + ("particle_mass",)
              + ev.ATTRIBUTES, "index_itemsize": ("particle_index",), "type_itemsize": ("particle_type",)}
    particle = set(n for k, v in groups.items() if v for n in v)
    problems = []
    for name, sizes in o["itemsizes"].items():
        key = next((k for k, v in groups.items() if v and name in v), "field_itemsize")
        if set(sizes) != {frozen.get(key)}:
            problems.append(f"{name}: item sizes {sizes}, frozen {key} {frozen.get(key)}")
        if name in particle and frozen.get("source", {}).get(key, "").startswith("declared only"):
            pass                                  # observed here, equal to the declaration: recorded below
    for x in o["extra"]:
        if x not in frozen.get("extra", ()):
            problems.append(f"{x}: an extra dataset the frozen schema does not hold")
    return not problems, {"observed": o, "problems": problems,
                          "declared_only_observed_here": sorted(k for k, v in frozen.get("source", {}).items()
                                                                if v.startswith("declared only")
                                                                and any(n in o["itemsizes"] for n in (groups[k] or ())))}


def growth_bytes(copy_bytes):
    """Room for a mutation to grow a copy's file and its metadata: a tenth of the copy, at least
    64 KiB."""
    return max(1 << 16, copy_bytes // 10)
STEP_S = 60.0                  # the time allowed for one file operation (a mode change, a mutation, a deletion)


def verifier_checks(sources, make_verify, backend, scratch, budget, ev, ec, clock=time.time,
                    reload_s=600.0, frozen=None, h5py=None):
    """Sub-verdict 1. `sources` are the clean dumps' parameter paths; `make_verify(run_dir_of)`
    returns the verifier T1 uses (HS-01's frozen schema for this build and role, in HS-01's
    authorized mode, with the no-step reload); `frozen`, that schema, whose coverage of each
    source's role is checked before the source gets credit.

    Every operation that writes (a copy, a mode change, a mutation, a reload's scratch, a
    deletion) is gated for space and time before it starts and checked against the deadline
    after it ends (Dots' reviews of e38c714 and 002d5cf). Each outcome and its time are recorded
    before the late check can stop the step, and each copy's path is recorded before the copy is
    made. Every fault copy stays as evidence until all checks have passed; only then are they
    deleted, each deletion confirmed before its bytes are released. The scratch directory's
    bytes on disk are measured after every operation and the peak kept. The sources' hashes and
    modes are taken before and again in a finally block, and their modes restored. The verdict
    is True only if all of it passed."""
    rec = {"clean": [], "faults": [], "problems": [], "coverage": {}, "observed_allocated_bytes": 0,
           "observed_is": "a lower bound: allocated bytes sampled after each operation and once inside each "
                          "reload, while its output and the copy coexist; transient writes between samples "
                          "are not seen, so no true peak is claimed", "samples": []}
    before = _inventory(ec, sources)
    run_of = {}
    current = {}
    key0 = budget._root(scratch)

    def sample(where):
        """One allocated-byte sample of the step's scratch, with free space, checked against
        HS-23's allocation and the rest of T1's floor."""
        a, f = allocated_bytes(scratch), budget.free(key0)
        s = {"where": where, "allocated": a, "free": f, "within_allocation": a <= budget.reserve[key0],
             "rest_of_t1_kept": f >= budget.rest.get(key0, 0)}
        rec["samples"].append(s)
        rec["observed_allocated_bytes"] = max(rec["observed_allocated_bytes"], a)
        return s

    def in_reload(d):
        s = sample(f"inside the reload of {current.get('what')}")
        current["sample"] = s
        return s
    verify = make_verify(lambda p: run_of.get(p, os.path.dirname(os.path.dirname(p))), in_reload)

    def measure():
        sample("after an operation")

    def timed(p, what, entry, field, key, reload_bytes):
        """One verification with its reload scratch held, its outcome and time recorded first."""
        budget.need(what, scratch, reload_bytes, reload_s)
        budget.hold(key, reload_bytes)
        t = clock()
        current.clear()
        current["what"] = what
        try:
            v = verify(p)
            entry[field] = {"ok": bool(v.ok), "problems": list(v.problems)[:10],
                            "reload_s": (v.restart or {}).get("reload_s"),
                            "reload_sample": current.get("sample")}
            return v
        finally:
            entry.setdefault("seconds", {})[field] = clock() - t
            measure()
            budget.drop(key, reload_bytes)
            budget.after(what)

    def op(what, key, nbytes, fn):
        budget.need(what, scratch, nbytes, STEP_S)
        budget.hold(key, nbytes)
        try:
            return fn()
        finally:
            measure()
            budget.after(what)

    def reload_sampled(e, field):
        x = e.get(field) or {}
        s = x.get("reload_sample")
        return bool(s and s["within_allocation"] and s["rest_of_t1_kept"])
    copies = []
    try:
        for p in sources:
            if frozen is not None:
                ok, cov = schema_covers(ev, h5py, frozen, p)
                rec["coverage"][p] = cov
                if not ok:
                    rec["problems"].append(f"{os.path.basename(p)}: the frozen schema does not cover its role")
            entry = {"dump": p, "bytes": dump_bytes(ec, p)}
            rec["clean"].append(entry)
            key = budget._root(scratch)
            timed(p, f"verify {os.path.basename(p)}", entry, "clean", key, int(entry["bytes"] * ev.SPACE_FACTOR))
        src = sources[0]
        key = budget._root(scratch)
        for name, what, check in CORRUPTIONS:
            entry = {"name": name, "what": what, "check": check, "copy": os.path.join(scratch, f"fault-{name}")}
            rec["faults"].append(entry)
            copy_bytes = dir_bytes(os.path.dirname(src)) + 4096          # the directory and its OutputLog
            run, p = op(f"fault copy {name}", key, copy_bytes, lambda: fault_copy(src, scratch, f"fault-{name}", ev))
            copies.append((run, copy_bytes))
            run_of[p] = run
            reload_bytes = int(dump_bytes(ec, p) * ev.SPACE_FACTOR)
            base = timed(p, f"unmutated verify {name}", entry, "unmutated", key, reload_bytes)
            if not base.ok:
                continue                          # never mutate a copy that did not verify; kept
            op(f"make the copy {name} writable", key, 0, lambda: _rewritable(os.path.dirname(p)))
            grow = growth_bytes(copy_bytes)
            target = op(f"mutate {name}", key, grow, lambda: apply(name, p, backend, ev))
            copies[-1] = (run, copy_bytes + grow)
            entry["target"] = list(target)
            v = timed(p, f"mutated verify {name}", entry, "mutated", key, reload_bytes)
            hit = [x for x in v.problems if intended(check, x, target)]
            entry.update(rejected=not v.ok, by_intended=hit[:3])
    except (Refused, Late) as e:
        rec["problems"].append(f"{type(e).__name__.lower()}: {e}")
    except Exception as e:
        rec["problems"].append(f"error: {type(e).__name__}: {e}")
    finally:
        after = _inventory(ec, sources)
        rec["sources_unchanged"] = {p: {f: h for f, (h, _) in v.items()} for p, v in after.items()} == \
            {p: {f: h for f, (h, _) in v.items()} for p, v in before.items()}
        for p, files in before.items():           # the reload left the sources read-only
            for f, (_, mode) in files.items():
                q = os.path.join(os.path.dirname(p), f)
                if os.path.exists(q):
                    os.chmod(q, mode)
        rec["source_modes_restored"] = _inventory(ec, sources) == before
    clean_ok = all((c.get("clean") or {}).get("ok") for c in rec["clean"])
    ok = (not rec["problems"] and len(rec["clean"]) == len(sources) and clean_ok
          and len(rec["faults"]) == len(CORRUPTIONS)
          and all((f.get("unmutated") or {}).get("ok") and f.get("rejected") and f.get("by_intended")
                  for f in rec["faults"])
          and rec["sources_unchanged"] and rec["source_modes_restored"]
          and all(isinstance((c.get("clean") or {}).get("reload_s"), (int, float)) for c in rec["clean"])
          and all(isinstance((f.get("unmutated") or {}).get("reload_s"), (int, float)) for f in rec["faults"])
          # an allocated-byte sample inside every expected reload, within the allocation and
          # above the rest of T1's floor (Dots' review of 4419f36); a missing one fails
          and all(reload_sampled(c, "clean") for c in rec["clean"])
          and all(reload_sampled(f, "unmutated") for f in rec["faults"])
          and all(s["within_allocation"] and s["rest_of_t1_kept"] for s in rec["samples"]))
    if not all(reload_sampled(c, "clean") for c in rec["clean"]) or \
            not all(reload_sampled(f, "unmutated") for f in rec["faults"] if f.get("unmutated")):
        rec["problems"].append("an expected reload has no allocated-byte sample inside it, or its sample "
                               "is over the allocation or under the rest of T1's floor")
    if ok:                                        # every check passed: only now may evidence go
        key = budget._root(scratch)
        for run, nbytes in copies:
            try:
                op(f"delete {os.path.basename(run)}", key, 0, lambda: _delete(run))
            except (Refused, Late) as e:
                rec["problems"].append(f"{type(e).__name__.lower()}: {e} ({run} kept)")
                ok = False
                break
            except OSError as e:
                rec["problems"].append(f"deleting {run} failed: {e}; it stays, its bytes held")
                ok = False
                continue
            if os.path.exists(run):
                rec["problems"].append(f"{run}: deletion not confirmed; its bytes stay held")
                ok = False
                continue
            budget.drop(key, nbytes)              # released only once the deletion is confirmed
            for f in rec["faults"]:
                if f.get("copy") == run:
                    f["copy"] = None
    rec["verdict"] = bool(ok)
    return rec


class H5Backend:
    """The corruptions' HDF5 operations on a real copy (h5py)."""

    def __init__(self, h5py, ev):
        self.h5py, self.ev = h5py, ev

    def float_fields(self, path, grp):
        import numpy as np
        out = []
        with self.h5py.File(path, "r") as f:
            for k in f[grp]:
                if np.dtype(f[f"{grp}/{k}"].dtype).kind == "f" and len(f[f"{grp}/{k}"].shape) == 3:
                    out.append(k)
        return out

    def flip(self, path, dataset, itemsize=None):
        import numpy as np
        if itemsize is not None:
            with self.h5py.File(path, "r") as f:
                if np.dtype(f[dataset].dtype).itemsize != itemsize:
                    raise ValueError(f"{dataset} is not {itemsize}-byte")
        self.ev.flip_one_bit(self.h5py, path, dataset)
        with self.h5py.File(path, "r") as f:       # the container still opens and holds it
            if dataset not in f:
                raise ValueError(f"{dataset} no longer opens after the flip")

    def empty_group(self, path, grp):
        with self.h5py.File(path, "r+") as f:
            for k in list(f[grp]):
                del f[f"{grp}/{k}"]

    def add_dataset(self, path, name):
        with self.h5py.File(path, "r+") as f:
            f.create_dataset(name, data=[0.0], fletcher32=True)



SUB_VERDICTS = ("verifier", "chunk_adapter", "cap", "space_time")


def estimated_dump_bytes(cells, fields, particles, float_bytes=8, particle_bytes=76):
    """One dump's payload: every cell's fields as floats of float_bytes, and every particle's
    record (3 positions and 3 velocities of 8 bytes, its mass, ID and sticky attribute of 8 and
    its type of 4: 76 bytes at the T1 builds' 64-bit precision, ENZO_PRECISION/PARTICLES=64).
    Headers, the hierarchy and checksums are small beside these and covered by the margin."""
    return int(cells * fields * float_bytes + particles * particle_bytes)


# chunk_64 (ic_64's run file at 64^3, z = 200 to 150, source notes §34): 18 fields (density,
# total and gas energy, 3 velocities, the nine species of primordial_chemistry 2, Floor_Colour,
# Grav_Potential with WritePotential = 1, and Dark_Matter_Density, which Grid_WriteGrid.C:792-839
# writes for a self-gravitating grid with particles; the chunk file sets no OutputTemperature,
# OutputCoolingTime or OutputDustTemperature), 64^3 dark-matter particles and 64^3 tracers
# (TracerParticleCreationSpacing 1/64), with no refinement counted (none is expected above
# z = 150; a refined dump is covered by the factor 2 margin below).
CHUNK64_FIELDS = 18
CHUNK64_DUMP_BYTES = estimated_dump_bytes(64 ** 3, CHUNK64_FIELDS, 2 * 64 ** 3)   # 77.6 MB
CHUNK64_DUMPS_PER_LEG = 5        # the cycle-0 dump, a CPU-time stop dump, the z = 150 output, the
                                 # final dump, and one fault copy: the most any leg keeps at once
# The frozen T1 request's values (source notes §38), each with a factor 2 margin; the gates
# measure free space and allocated bytes themselves and stop on a breach, so a value too small
# fails closed rather than overfilling the volume.
LEG_BYTES = 2 * CHUNK64_DUMPS_PER_LEG * CHUNK64_DUMP_BYTES          # 0.78 GB a leg
# HS-23's whole allocation: the four chunk legs at once (the step keeps every leg's evidence) and
# the verifier's fault copies (at most 10 ic_64-sized dumps at once).
RESERVE_BYTES = 4 * LEG_BYTES + 2 * 10 * CHUNK64_DUMP_BYTES        # 4.66 GB
# The rest of T1 after HS-23 on the same volume: stage B's two pulse runs (16^3, up to level 8)
# and the records, bounded at 1.5 GB each with a factor 2.
REST_OF_T1_BYTES = 2 * 2 * 1_500_000_000                            # 6 GB


def space_time(budget, *records, chunks=None):
    """Sub-verdict 4: the budget's free-space records at start and end on every reserved
    filesystem, and every timing the step's records hold, each finite and nonnegative; a
    missing timing fails, never zero."""
    import math
    problems = []
    whats = [r["what"] for r in budget.records]
    for p in budget.reserve:
        for w in ("start", "end"):
            if not any(r["what"] == w and r["path"] == p for r in budget.records):
                problems.append(f"no free-space record at {w} for {p}")
    for r in budget.records:
        if "free" in r and not (isinstance(r["free"], (int, float)) and r["free"] >= 0):
            problems.append(f"free space not measured: {r}")
        if r.get("late"):
            problems.append(f"{r['what']}: late")
    for r in budget.records:
        if r["what"] == "end" and r.get("rest_of_t1_kept") is not True:
            problems.append(f"{r['path']}: free space at the end is below the rest of T1's need")
    times = []
    for rec in records:
        rec = rec or {}
        if not (isinstance(rec.get("observed_allocated_bytes"), int) and rec["observed_allocated_bytes"] > 0):
            problems.append("no observed allocated bytes of the step on disk")
        for smp in rec.get("samples", []):
            if not (smp["within_allocation"] and smp["rest_of_t1_kept"]):
                problems.append(f"sample {smp['where']}: over the allocation or under the rest of T1's floor")
        for c in rec.get("clean", []):
            times += [("clean verify_s", (c.get("seconds") or {}).get("clean")),
                      ("clean reload_s", (c.get("clean") or {}).get("reload_s"))]
        for f in rec.get("faults", []):
            # a mutated copy is rejected before its reload, so no reload time is expected there
            times += [(f"{f['name']} unmutated verify_s", (f.get("seconds") or {}).get("unmutated")),
                      (f"{f['name']} unmutated reload_s", (f.get("unmutated") or {}).get("reload_s")),
                      (f"{f['name']} mutated verify_s", (f.get("seconds") or {}).get("mutated"))]
    if chunks is None:
        problems.append("no chunk_64 records: the chunk legs' timings and samples are missing")
    else:
        for v in chunks.get("verifications", []):
            nm = f"chunk {v.get('leg')} verify {os.path.basename(v['dump'])}"
            times.append((f"{nm} seconds", v.get("seconds")))
            if v.get("ok"):
                times.append((f"{nm} reload_s", v.get("reload_s")))
                smp = v.get("reload_sample")
                if not (smp and smp["within_allocation"] and smp["rest_of_t1_kept"]):
                    problems.append(f"{nm}: no in-bounds sample inside its reload")
        for t in chunks.get("timings", []):
            for f in ("enzo_s", "launch_to_verified_s", "verification_tail_s"):
                times.append((f"{t['leg']} launch {t['launch']} {f}", t.get(f)))
            if not str(t.get("first_cycle_s", "")).startswith("unavailable"):
                problems.append("the first-cycle time must be marked unavailable, not given")
        if not chunks.get("timings"):
            problems.append("no chunk_64 launch timings")
        for smp in chunks.get("samples", []):
            if not (smp["within_allocation"] and smp["rest_of_t1_kept"]):
                problems.append(f"chunk sample {smp['where']}: out of bounds")
    for name, x in times:
        if not (isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and x >= 0):
            problems.append(f"{name} missing or not a finite nonnegative number: {x!r}")
    if not times:
        problems.append("no timing recorded")
    return {"verdict": not problems and "start" in whats, "problems": problems[:20]}


def combine(parts):
    """HS-23's record: each sub-verdict as given; the verdict is True only if all four are
    exactly True. A sub-verdict not yet written is recorded as such and fails."""
    out = {k: parts.get(k) or {"verdict": None, "why": "not written yet"} for k in SUB_VERDICTS}
    out["verdict"] = all(isinstance(out[k], dict) and out[k].get("verdict") is True for k in SUB_VERDICTS)
    return out


def step(sources, frozen_schema, build_sha, binary, scratch, deadline, reserve_bytes, rest_of_t1_bytes,
         execute, role="T3", mode="fletcher32", h5py=None, chunk_text=None, ic_dir=None, phases=None,
         leg_bytes=None, backend=None, clock=time.time):
    """HS-23 in T1's stage A: sub-verdict 1 on the real clean dumps, sub-verdicts 2 and 3 on the
    chunk_64 legs (`chunk_text`, the segment-1 file from problems.chunk64_text; `ic_dir`,
    ic_64's MUSIC ICs), and sub-verdict 4's records over both. Without the chunk_64 inputs the
    step fails."""
    from experiments.stg04_3d.driver import enzo_chunk as ec, enzo_verify as ev
    if h5py is None:
        import h5py
    if rest_of_t1_bytes is None or reserve_bytes is None:
        return combine({"verifier": {"verdict": False, "why": "the step's reserve or the rest of T1's space "
                                                          "estimate is not set"}})
    kw = ev.load_schema(frozen_schema, build_sha, role)
    parent = os.path.dirname(os.path.abspath(scratch))
    try:                                          # preflight on the existing parent, then create
        budget = Budget({parent: reserve_bytes}, {parent: rest_of_t1_bytes}, deadline, clock=clock)
    except Refused as e:
        return combine({"verifier": {"verdict": False, "why": f"refused: {e}"}})
    if os.path.exists(scratch):
        return combine({"verifier": {"verdict": False, "why": f"{scratch} exists: each T1 run gets a fresh directory"}})
    try:
        budget.need("create the step's directory", scratch, 4096, STEP_S)
    except Refused as e:
        return combine({"verifier": {"verdict": False, "why": f"refused: {e}"}})
    os.makedirs(scratch)

    def make(run_dir_of, sample):
        return ev.make_verifier(h5py, run_dir_of, binary, 8, os.path.join(scratch, "ev"), execute, mode=mode,
                                schema_kw=kw, deadline=lambda: deadline, sample=sample, clock=clock)
    backend = backend or H5Backend(h5py, ev)
    ver = verifier_checks(sources, make, backend, scratch, budget, ev, ec, frozen=frozen_schema, h5py=h5py,
                          clock=clock)
    parts = {"verifier": ver}
    ready = None not in (chunk_text, ic_dir, phases, leg_bytes)
    chunk_record = None
    if ready and ver.get("verdict"):
        from experiments.stg04_3d.t1 import problems
        def make_chunk_verify(sample):
            return make(lambda p: os.path.dirname(os.path.dirname(p)), sample)

        def new_adapter(tag, stop_s_for):
            secs = []

            def timed_execute(argv, cwd, timeout=None, on_start=None):
                t0 = clock()
                try:
                    return execute(argv, cwd, timeout=timeout, on_start=on_start)
                finally:
                    secs.append(clock() - t0)
            a = ec.Segment1Enzo(os.path.join(scratch, f"chunk-{tag}"), binary, 8, chunk_text, phases,
                                final_z=problems.Z_CHUNK_END, execute=timed_execute, ic_dir=ic_dir,
                                deadline=lambda: deadline, stop_s_for=stop_s_for, clock=clock)
            return a, secs

        def state(n):
            prm = ec.read_params(n)
            return {"cycle": int(prm["InitialCycleNumber"]), "time": float(prm["InitialTime"]),
                    "z": float(prm["CosmologyCurrentRedshift"])}

        def corrupt(n):
            g = ev.parse_hierarchy(n)[0]
            grp = f"Grid{g['id']:08d}"
            ds = f"{grp}/{sorted(backend.float_fields(g['baryon_file'], grp))[0]}"
            backend.flip(g["baryon_file"], ds)
            return (os.path.basename(g["baryon_file"]), ds)
        ch = chunk_checks(new_adapter, make_chunk_verify, lambda a, b: ev.compare_dumps(h5py, a, b, schema_kw=kw,
                                                                            scratch=os.path.join(scratch, "compare")),
                          state, problems.Z_CHUNK_END, scratch, budget, clock=clock, corrupt=corrupt,
                          leg_bytes=leg_bytes)
        parts.update(chunk_adapter=ch["chunk_adapter"], cap=ch["cap"])
        chunk_record = ch
    else:
        why = {"verdict": False, "why": "not run: " + ("the verifier's checks did not pass" if ready else
                                                       "the chunk_64 inputs (gas state, ICs, phase times or "
                                                       "leg bytes) are not set")}
        parts.update(chunk_adapter=why, cap=why)
    budget.end()
    parts["space_time"] = dict(space_time(budget, ver, chunks=chunk_record), records=budget.records)
    return combine(parts)


# -- sub-verdicts 2 and 3: the chunk_64 legs ---------------------------------------------------

CHUNK_LEG_S = 1800.0           # the time allowed for one chunk_64 leg before its own is measured


def _chunk_phases():
    from experiments.stg04_3d.driver.enzo_output import Phases
    # Estimates, not measurements (none exists before T1) and not true bounds, for one 64^3 chunk
    # on 8 ranks (source notes §38): startup 60 s (MPI start and reading 64^3 ICs), a root cycle
    # 30 s, the rebuild and leaf decision 10 s, one 75 MB dump 30 s, the driver's verification
    # with its restart read-back 120 s. They carry the basis "estimated", so stop_budget scales
    # each by its headroom 1.5 and labels the result an estimated allowance, never a hard bound or
    # a measured one; the leg's
    # launch-to-verified time is still recorded against CHUNK_LEG_S. They only set the unbroken
    # leg's single stop (1275 s of Enzo CPU time within CHUNK_LEG_S); the split leg's stop is
    # pinned to half the unbroken leg's measured seconds. T1 records every measured phase, and T2
    # uses those, not these.
    return Phases(60.0, 30.0, 10.0, 30.0, 120.0, "estimated")


CHUNK_PHASES = _chunk_phases()


class Breach(RuntimeError):
    """An observed sample over HS-23's allocation or under the rest of T1's floor: nothing more
    is scheduled, and the evidence stays."""


class Died(RuntimeError):
    """The driver's own process dying (planted): nothing after it in that process runs."""


def chunk_checks(new_adapter, make_verify, compare, state, z_end, scratch, budget, clock=time.time,
                 corrupt=None, leg_bytes=0, journal_of=None, load_state=None, ledger_of=None):
    """Sub-verdicts 2 and 3 (source notes §34; Dots' reviews of c24b518, cf9a3a0, b7438a1 and
    68a8e82). `new_adapter(tag, stop_s_for)` returns (adapter, enzo_seconds): a driver/
    enzo_chunk.Segment1Enzo for one leg under scratch, and the list its execute appends each
    Enzo run's seconds to. `make_verify(sample)` returns T1's verifier with the reload sample
    hook; `compare(a, b)` lists differences between two dumps; `state(name)` gives a dump's
    {"cycle", "time", "z"}; `corrupt(name)` damages one payload of a dump in place and returns
    (file name, dataset) of what it damaged; `ledger_of(root, budget_s)` is the durable
    version-3 ledger (driver/ledger.Ledger, one try sequence over it: driver/tries.py).

    Four legs, each runner wired as the driver wires it (a durable keyed ledger, the adapter's
    reconcile, close and current-attempt hooks, the journal) and gated before every invocation
    (space for one more chunk, the deadline, an observed breach), each verification holding its
    reload scratch and sampled inside the reload: unbroken; split, the first chunk's StopCPUTime
    pinned to half the unbroken leg's Enzo seconds and refused before launch if it cannot fit
    before the deadline; fault, the split with its terminal dump damaged after Enzo writes it
    and before it is verified; and interrupted, the split with the driver dying right after the
    final promotion is persisted and before its try is settled, then reopened from the journal,
    the ledger and the adapter's open attempt. Returns {"chunk_adapter", "cap", "timings", "legs"}."""
    from experiments.stg04_3d.driver import chain, enzo_chunk as ec
    from experiments.stg04_3d.driver import ledger as lgm
    from experiments.stg04_3d.driver.segment1 import Segment1Runner
    from experiments.stg04_3d.driver.tries import Tries
    journal_of = journal_of or ec.journal_writer
    load_state = load_state or ec.load_state
    owner = "T1:chunk_64"
    clocks = {} if clock is time.time else {"wall": clock, "boottime": clock, "boot_id": lambda: "t1-clock"}
    ledger_of = ledger_of or (lambda root, budget_s: lgm.Ledger(
        os.path.join(root, "ledger.json"), budget_s, run={"nonce": "c" * 32, "role": "T1"}, **clocks))

    def keys(led):
        return sorted(led.st["intervals"])

    def intervals(led):
        return {k: dict(v) for k, v in led.st["intervals"].items()}
    legs, problems, samples, verifications = {}, [], [], []
    key = budget._root(scratch)

    def observe(where):
        a, f = allocated_bytes(scratch), budget.free(key)
        smp = {"where": where, "allocated": a, "free": f, "within_allocation": a <= budget.reserve[key],
               "rest_of_t1_kept": f >= budget.rest.get(key, 0)}
        samples.append(smp)
        return smp

    halt = {}      # a breach, refusal or lateness inside a verification: the runner counts that as a
    #                failed check, so it is kept here and raised again before anything else runs

    def check(where):
        if halt:
            raise halt["error"]
        smp = observe(where)
        if not (smp["within_allocation"] and smp["rest_of_t1_kept"]):
            halt["error"] = Breach(f"{where}: {smp['allocated']} bytes allocated, {smp['free']} free")
            raise halt["error"]
    current = {}

    def in_reload(d):
        """Inside the reload, while its temporary output exists: an out-of-bounds sample is
        latched at once and fails the reload (its directory and report kept), so the next
        check carries it out of the runner even after the temporary output is gone."""
        smp = observe(f"inside the reload of {current.get('dump')}")
        current["sample"] = smp
        if not (smp["within_allocation"] and smp["rest_of_t1_kept"]):
            halt.setdefault("error", Breach(f"{smp['where']}: {smp['allocated']} bytes allocated, "
                                            f"{smp['free']} free"))
            raise halt["error"]
        return smp
    verify_raw = make_verify(in_reload)

    def verify(n, leg):
        """T1's verifier on one chunk dump, its reload scratch held and sampled, its outcome and
        times recorded before the deadline check."""
        nbytes = int(dump_bytes(ec, n) * 1.05)
        try:
            check(f"before verifying {os.path.basename(n)}")
            budget.need(f"verify {os.path.basename(n)}", scratch, nbytes, CHUNK_LEG_S)
        except (Refused, Breach) as e:
            halt.setdefault("error", e)
            raise
        budget.hold(key, nbytes)
        current.clear()
        current["dump"] = n
        rec = {"leg": leg, "dump": n, "start": clock()}
        verifications.append(rec)
        try:
            v = verify_raw(n)
            rec.update(ok=bool(v.ok), problems=list(v.problems)[:10], reload_s=(v.restart or {}).get("reload_s"),
                       reload_sample=current.get("sample"))
            return v
        finally:
            rec["end"] = clock()
            rec["seconds"] = rec["end"] - rec["start"]
            budget.drop(key, nbytes)
            try:
                check(f"after verifying {os.path.basename(n)}")
                budget.after(f"verify {os.path.basename(n)}")
            except (Breach, Late) as e:
                halt.setdefault("error", e)
                raise

    def run_leg(tag, stop_s_for, verifier=None, die_after_final=False):
        budget.need(f"chunk_64 {tag} leg", scratch, leg_bytes, CHUNK_LEG_S)

        def pinned(k):
            s_ = stop_s_for(k) if stop_s_for is not None else None
            if s_ is not None and s_ >= budget.deadline - clock():
                raise Refused(f"{tag}: a pinned stop of {s_:.0f} s cannot fit before T1's deadline")
            return s_
        adapter, enzo_s = new_adapter(tag, pinned)
        ledger = ledger_of(adapter.root, max(0.0, budget.deadline - clock()))
        launches = []
        live = {"adapter": adapter}

        def timed_invoke(resume, interval):
            launches.append({"start": clock(), "resume": resume})
            out = live["adapter"].invoke(resume, interval)
            launches[-1]["exit"] = clock()
            launches[-1]["dumps"] = [n for _, _, n in out.dumps]
            return out

        def gate():
            check(f"before an invocation of the {tag} leg")
            budget.need(f"{tag} invocation", scratch, leg_bytes, CHUNK_LEG_S)
        died = {"armed": die_after_final, "fired": False}
        write_journal = journal_of(adapter.root)

        def journal(st):
            write_journal(st)
            if died["armed"] and st.get("final") is not None:
                died.update(armed=False, fired=True)
                raise Died("the driver dies after the final is persisted, before its try is settled")

        def runner(ad, lg, j):
            tries = Tries(lg, owner, "s1")
            real_settle = tries.settle

            def settle(end=None):
                if died["fired"] and not died.get("settled_after"):
                    died["settled_after"] = True
                    raise Died("still dying: the try is never settled in this process")
                return real_settle(end)
            tries.settle = settle
            r = Segment1Runner(invoke=timed_invoke, verify=verifier or (lambda n: verify(n, tag).ok),
                               delete=lambda n: False, gate=gate,
                               pause=lambda why: (_ for _ in ()).throw(chain.StopRun(why)), clock=clock,
                               tries=tries, bind_try=lambda k: setattr(live["adapter"], "try_key", k),
                               scan=ad.scan, journal=j, reconcile=ad.reconcile,
                               close_attempt=ad.close_attempt, current_attempt=ad.current_attempt,
                               prove_gone=ad.proved_gone, select_endpoint=ad.select_endpoint)
            tries.save = r._save
            return load_state(ad.root, r)
        leg = {"tag": tag, "root": adapter.root, "enzo_s": enzo_s, "launches": launches}
        legs[tag] = leg
        r = runner(adapter, ledger, journal)
        t = clock()
        try:
            leg["final"] = r.write()
        except (chain.Failure, chain.StopRun, Died) as e:
            leg["stopped"] = f"{type(e).__name__}: {e}"
            if halt:
                raise halt["error"]
        finally:
            leg.update(seconds=clock() - t, invocations=r.invocations, resume=r.resume, lineage=list(r.lineage),
                       evidence=list(r.evidence), held=list(r.held), budgets=list(adapter.budgets),
                       ledger_keys=keys(ledger), ledger_used_s=ledger.used_s(),
                       bytes=allocated_bytes(adapter.root))
            budget_s = ledger.budget_s
            ledger.close()                           # this driver's process ends here
        if died["fired"]:
            leg["first_process_keys"] = leg["ledger_keys"]

            def reopen():
                """A restarted driver: a fresh adapter, ledger and runner over the same directory,
                from the journal on disk, the ledger and any attempt record left open. Records the
                persisted intervals before and after, the open try and the open attempt with the
                try its record names, before the write."""
                ad, enzo2 = new_adapter(tag, pinned)
                live["adapter"] = ad
                lg = ledger_of(ad.root, budget_s)
                rec = {"keys_before": keys(lg), "intervals_before": intervals(lg), "used_s_before": lg.used_s(),
                       "open_attempt": ad.current_attempt(), "open_try": None, "t_reopen": clock()}
                if rec["open_attempt"] is not None:
                    with open(ad._inflight_path()) as f:
                        rec["open_try"] = json.load(f).get("try")
                n_before = len(launches)
                r2 = runner(ad, lg, journal_of(ad.root))
                rec["final_from_journal"] = r2.final
                rec["journal_open_try"] = r2.tries.key
                try:
                    rec["final"] = r2.write()
                except (chain.Failure, chain.StopRun) as e:
                    rec["stopped"] = f"{type(e).__name__}: {e}"
                    if halt:
                        lg.close()
                        raise halt["error"]
                rec["t_done"] = clock()
                lg.close()
                persisted = ledger_of(ad.root, budget_s)    # read back from disk
                try:
                    rec.update(new_invocations=len(launches) - n_before, keys_after=keys(persisted),
                               intervals_after=intervals(persisted), used_s_after=persisted.used_s(),
                               interrupted=list(r2.interrupted), inflight_left=ad.current_attempt(),
                               enzo_s=list(enzo2))
                finally:
                    persisted.close()
                return rec
            leg["reopen"] = reopen()
            leg["reopen_again"] = reopen()           # over the completed state: nothing changes
        if halt:
            raise halt["error"]
        check(f"after the {tag} leg")
        budget.after(f"chunk_64 {tag} leg")
        return leg

    def interior(leg, terminal):
        """The first chunk stopped at a genuine interior state: two launches; the first committed
        resume point is the first chunk's CPU-time dump, away from the final redshift; the start,
        that stop and the terminal dump strictly advance in cycle and time."""
        if len(leg["launches"]) != 2 or not leg["lineage"] or terminal is None:
            return False, f"{leg['tag']}: {len(leg['launches'])} launches, not two, or no terminal dump"
        first = leg["lineage"][0]
        st0, st1 = state(first), state(terminal)
        leg["states"] = {"split": st0, "terminal": st1}
        if first not in leg["launches"][0].get("dumps", []) or abs(st0["z"] - z_end) <= 1e-9 * z_end:
            return False, f"{leg['tag']}: the first committed dump is not the first chunk's CPU-time stop"
        if not (0 < st0["cycle"] < st1["cycle"] and st0["time"] < st1["time"]):
            return False, f"{leg['tag']}: cycles or times do not strictly advance ({st0} then {st1})"
        return True, None

    def reopened_once(d):
        """The interrupted leg's evidence by identity, on the version-3 ledger: before the reopen
        the open attempt's record names the journal's open try, which the persisted ledger holds
        open (its start fixed) among exactly the first process's keys; after it, the same keys
        and no new one, every other interval unchanged, that try settled once with its own start
        and an end inside the reopen (proved gone, then settled); its one reconciliation names
        the attempt and the try; no Enzo run and no attempt left open; the journaled final kept.
        A second reopen changes nothing: no open attempt or try, no launch, the same intervals."""
        reo, again = d.get("reopen"), d.get("reopen_again")
        if not reo or not again:
            return False
        oid, key = reo["open_attempt"], reo["open_try"]
        before, after = reo["keys_before"], reo["keys_after"]
        ib, ia = reo["intervals_before"], reo["intervals_after"]
        recs = reo["interrupted"]
        if not (oid is not None and key is not None and key == reo["journal_open_try"] and key in before
                and before == d.get("first_process_keys") and after == before
                and len(after) == len(d["launches"])):
            return False
        if not (ib[key]["end"] is None and ia[key]["end"] is not None and ia[key]["start"] == ib[key]["start"]
                and reo["t_reopen"] <= ia[key]["end"] <= reo["t_done"]
                and all(ia[k] == ib[k] for k in before if k != key)):
            return False
        if not (len(recs) == 1 and recs[0]["attempt"] == oid and recs[0].get("try") == key):
            return False
        if not (reo.get("final") == reo["final_from_journal"] is not None and reo["new_invocations"] == 0
                and reo["inflight_left"] is None):
            return False
        return bool(again.get("final") == reo["final"] and again["open_attempt"] is None
                    and again["journal_open_try"] is None and again["new_invocations"] == 0
                    and again["intervals_after"] == ia and again["interrupted"] == reo["interrupted"])

    def at_end(n):
        return abs(state(n)["z"] - z_end) <= 1e-9 * z_end
    out = {"chunk_adapter": {"verdict": False}, "cap": {"verdict": False}}
    try:
        a = run_leg("unbroken", None)
        if "final" not in a:
            raise chain.Failure(f"the unbroken leg did not finish: {a.get('stopped')}")
        if len(a["launches"]) != 1:
            problems.append(f"the unbroken leg ran Enzo {len(a['launches'])} times")
        half = sum(a["enzo_s"]) / 2.0
        split_stop = (lambda k: half if k == 0 else None)
        b = run_leg("split", split_stop)
        ok_b, why_b = interior(b, b.get("final")) if "final" in b else (False, f"split: {b.get('stopped')}")
        if not ok_b:
            problems.append(why_b)
        diffs = compare(a["final"], b["final"]) if "final" in b else ["no split final"]
        same_end = "final" in b and at_end(a["final"]) and at_end(b["final"]) and \
            state(a["final"]) == state(b["final"])
        out["chunk_adapter"] = {
            "unbroken": a, "split": b, "differences": diffs[:10], "same_end": same_end,
            "restart_overhead_s_estimate": sum(b["enzo_s"]) - sum(a["enzo_s"]),
            "verdict": bool(ok_b and not diffs and same_end and not problems)}
        # the fault leg: one payload of the terminal dump damaged once, after Enzo writes it and
        # before it is verified; the rejection must be the payload check on that dataset
        damaged = {}

        def corrupting(n):
            if corrupt is not None and n not in damaged and at_end(n):
                try:
                    check(f"before the planted damage to {os.path.basename(n)}")
                    budget.need(f"planted damage to {os.path.basename(n)}", scratch, 0, STEP_S)
                except (Refused, Breach) as e:
                    halt.setdefault("error", e)
                    raise
                damaged[n] = corrupt(n)
            return verify(n, "fault").ok
        c = run_leg("fault", split_stop, verifier=corrupting)
        rejected = [n for n in c["evidence"] if n in damaged]
        terminal = rejected[0] if rejected else None
        ok_c, why_c = interior(c, terminal)
        tied = False
        if terminal is not None:
            f, ds = damaged[terminal]
            vrec = [v for v in verifications if v["leg"] == "fault" and v["dump"] == terminal]
            tied = bool(vrec) and all(not v["ok"] for v in vrec) and \
                any(intended("payload", x, (f, ds)) for v in vrec for x in v["problems"])
        # the interrupted leg: the driver dies after the final is persisted, before the settle
        d = run_leg("interrupted", split_stop, die_after_final=True)
        reo = d.get("reopen") or {}
        cap = {
            "fault": c, "interrupted": d, "interior_stop": ok_c, "why": why_c,
            "rejected_without_advance": "final" not in c and terminal is not None and
                                        c["resume"] == (c["lineage"][0] if c["lineage"] else None),
            "rejection_tied_to_the_damage": tied,
            "reopen_after_death": reo,
            "charged_once_each": all(len(x["ledger_keys"]) == len(set(x["ledger_keys"])) == len(x["launches"])
                                     for x in (a, b, c)),
            "interrupted_charged_once_and_not_relaunched": reopened_once(d),
            "pinned_stops_within_intervals": all(x["stop_s"] <= x["interval_s"] for leg in (b, c, d)
                                                 for x in leg["budgets"]),
        }
        cap["verdict"] = bool(ok_c and cap["rejected_without_advance"] and tied and cap["charged_once_each"]
                              and cap["interrupted_charged_once_and_not_relaunched"]
                              and cap["pinned_stops_within_intervals"])
        out["cap"] = cap
    except (Refused, Late, Breach, chain.Failure, chain.StopRun) as e:
        problems.append(f"{type(e).__name__.lower()}: {e}")
    except Exception as e:
        problems.append(f"error: {type(e).__name__}: {e}")
    for k in ("chunk_adapter", "cap"):
        out[k]["problems"] = list(problems)
        if problems:
            out[k]["verdict"] = False
    # per launch: Enzo's seconds, launch-to-verified and the checkpoint-verification tail
    timings = []
    for leg in legs.values():
        for i, la in enumerate(leg["launches"]):
            ends = [v["end"] for v in verifications if v["leg"] == leg["tag"] and v["dump"] in la.get("dumps", [])]
            enzo = leg["enzo_s"][i] if i < len(leg["enzo_s"]) else None
            l2v = (max(ends) - la["start"]) if ends else None
            timings.append({"leg": leg["tag"], "launch": i, "enzo_s": enzo, "launch_to_verified_s": l2v,
                            "verification_tail_s": (l2v - (la["exit"] - la["start"])) if l2v is not None
                            and "exit" in la else None,
                            "first_cycle_s": "unavailable: Enzo prints no timestamped first cycle"})
    out.update(timings=timings, verifications=verifications, samples=samples, legs=legs)
    return out
