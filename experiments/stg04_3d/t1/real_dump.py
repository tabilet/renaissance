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
            self.records.append({"what": "end", "path": p, "free": self.free(p), "peak_held": self.peak[p]})


class Refused(RuntimeError):
    """An operation the remaining space or time cannot fund, refused before it writes."""


class Late(RuntimeError):
    """An operation that ended after T1's deadline; its evidence stays."""


def dump_bytes(ec, param_path):
    return sum(os.path.getsize(p) for p in ec.dump_files(param_path))


def dir_bytes(d):
    return sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(d) for f in fs)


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


def verifier_checks(sources, make_verify, backend, scratch, budget, ev, ec, clock=time.time,
                    reload_s=600.0, frozen=None, h5py=None):
    """Sub-verdict 1. `sources` are the clean dumps' parameter paths; `make_verify(run_dir_of)`
    returns the verifier T1 uses (HS-01's frozen schema for this build and role, in HS-01's
    authorized mode, with the no-step reload); `frozen`, that schema, whose coverage of each
    source's role is checked before the source gets credit. Every outcome is recorded as it
    happens, also on a refusal, a late operation or an exception; a fault copy is removed only
    when its corruption was rejected by its intended check in time, and kept as evidence
    otherwise. The sources' hashes and modes are taken before and again in a finally block,
    and their modes restored. The verdict is True only if all of it passed."""
    rec = {"clean": [], "faults": [], "problems": [], "coverage": {}}
    before = _inventory(ec, sources)
    run_of = {}
    verify = make_verify(lambda p: run_of.get(p, os.path.dirname(os.path.dirname(p))))

    def timed(p, what):
        t = clock()
        try:
            v = verify(p)
        finally:
            spent = clock() - t
        budget.after(what)
        return v, spent
    try:
        for p in sources:
            if frozen is not None:
                ok, cov = schema_covers(ev, h5py, frozen, p)
                rec["coverage"][p] = cov
                if not ok:
                    rec["problems"].append(f"{os.path.basename(p)}: the frozen schema does not cover its role")
            n = int(dump_bytes(ec, p) * ev.SPACE_FACTOR)
            key = budget.need(f"verify {os.path.basename(p)}", scratch, n, reload_s)
            budget.hold(key, n)
            entry = {"dump": p, "bytes": dump_bytes(ec, p)}
            rec["clean"].append(entry)
            v, s = timed(p, f"verify {os.path.basename(p)}")
            budget.drop(key, n)
            entry.update(ok=bool(v.ok), problems=list(v.problems)[:10], verify_s=s,
                         reload_s=(v.restart or {}).get("reload_s"))
        src = sources[0]
        for name, what, check in CORRUPTIONS:
            entry = {"name": name, "what": what, "check": check}
            rec["faults"].append(entry)
            copy_bytes = dir_bytes(os.path.dirname(src)) + 4096          # the directory and its OutputLog
            key = budget.need(f"fault copy {name}", scratch, copy_bytes, 0.0)
            run, p = fault_copy(src, scratch, f"fault-{name}", ev)
            budget.hold(key, dir_bytes(run))
            run_of[p] = run
            entry["copy"] = run
            reload_bytes = int(dump_bytes(ec, p) * ev.SPACE_FACTOR)
            budget.need(f"unmutated verify {name}", scratch, reload_bytes, reload_s)
            base, s0 = timed(p, f"unmutated verify {name}")
            entry.update(unmutated_ok=bool(base.ok), unmutated_problems=list(base.problems)[:5],
                         unmutated_reload_s=(base.restart or {}).get("reload_s"), verify_s=[s0])
            if not base.ok:
                continue                          # never mutate a copy that did not verify; kept
            _rewritable(os.path.dirname(p))
            target = apply(name, p, backend, ev)
            entry["target"] = list(target)
            budget.need(f"mutated verify {name}", scratch, reload_bytes, reload_s)
            v, s1 = timed(p, f"mutated verify {name}")
            hit = [x for x in v.problems if intended(check, x, target)]
            entry.update(rejected=not v.ok, by_intended=hit[:3], problems=list(v.problems)[:10],
                         verify_s=[s0, s1])
            if entry["rejected"] and hit:
                budget.drop(key, dir_bytes(run))
                shutil.rmtree(run)                # the copy goes; its record stays
                entry["copy"] = None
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
    ok = (not rec["problems"] and len(rec["clean"]) == len(sources)
          and all(c.get("ok") for c in rec["clean"])
          and len(rec["faults"]) == len(CORRUPTIONS)
          and all(f.get("unmutated_ok") and f.get("rejected") and f.get("by_intended") for f in rec["faults"])
          and rec["sources_unchanged"] and rec["source_modes_restored"]
          and all(isinstance(c.get("reload_s"), (int, float)) for c in rec["clean"])
          and all(isinstance(f.get("unmutated_reload_s"), (int, float)) for f in rec["faults"]))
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
# The bytes this step may use on T1's output filesystem, and the bytes the rest of T1 needs there:
# both are set in the frozen T1 request from its own estimate; unset, the step fails.
RESERVE_BYTES = None
REST_OF_T1_BYTES = None


def space_time(budget, *records):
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
    times = []
    for rec in records:
        for c in (rec or {}).get("clean", []):
            times += [("verify_s", c.get("verify_s")), ("reload_s", c.get("reload_s"))]
        for f in (rec or {}).get("faults", []):
            vs = list(f.get("verify_s", []))
            times += [("verify_s", x) for x in vs + [None] * (2 - len(vs))]
            times.append(("unmutated_reload_s", f.get("unmutated_reload_s")))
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
         execute, role="T3", mode="fletcher32", h5py=None):
    """HS-23 in T1's stage A, as far as it is written: sub-verdict 1 on the real clean dumps,
    sub-verdict 4's records for it; sub-verdicts 2 and 3 (the chunk_64 legs) not yet written,
    so the step fails until they are."""
    from experiments.stg04_3d.driver import enzo_chunk as ec, enzo_verify as ev
    if h5py is None:
        import h5py
    if rest_of_t1_bytes is None or reserve_bytes is None:
        return combine({"verifier": {"verdict": False, "why": "the step's reserve or the rest of T1's space "
                                                          "estimate is not set"}})
    kw = ev.load_schema(frozen_schema, build_sha, role)
    parent = os.path.dirname(os.path.abspath(scratch))
    try:                                          # preflight on the existing parent, then create
        budget = Budget({parent: reserve_bytes}, {parent: rest_of_t1_bytes}, deadline)
    except Refused as e:
        return combine({"verifier": {"verdict": False, "why": f"refused: {e}"}})
    if os.path.exists(scratch):
        return combine({"verifier": {"verdict": False, "why": f"{scratch} exists: each T1 run gets a fresh directory"}})
    os.makedirs(scratch)

    def make(run_dir_of):
        return ev.make_verifier(h5py, run_dir_of, binary, 8, os.path.join(scratch, "ev"), execute, mode=mode,
                                schema_kw=kw, deadline=lambda: deadline)
    ver = verifier_checks(sources, make, H5Backend(h5py, ev), scratch, budget, ev, ec, frozen=frozen_schema,
                          h5py=h5py)
    budget.end()
    return combine({"verifier": ver, "space_time": dict(space_time(budget, ver), records=budget.records)})
