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
    """Whether one verifier problem comes from the named check. `target` is (file name,
    dataset) for the payload and missing-dataset checks."""
    if check == "payload":
        f, ds = target
        common = ("not in the schema", ": missing", "shape ", "kind ", "item size", "without Fletcher32")
        return problem.startswith(f"{f}:{ds}: ") and not any(c in problem for c in common)
    if check == "open":
        f, _ = target
        return (problem.startswith(f"{f}: ") and "missing file" not in problem
                and "not a file of this dump" not in problem)
    if check == "missing file":
        return problem.endswith(": missing file")
    if check == "missing dataset":
        f, grp = target
        return problem.startswith(f"{f}:{grp}/") and problem.endswith(": missing")
    if check == "not in the schema":
        return problem.endswith(": not in the schema")
    if check == "other stem":
        return "not a file of this dump" in problem
    if check == "grid listed twice":
        return "listed twice in the hierarchy" in problem
    raise ValueError(check)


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
        backend.flip(g0["baryon_file"], f"{grp}/{field}")
        return (base0, f"{grp}/{field}")
    if name == "flip_particle":
        g = next(x for x in grids if x["n_particles"])
        pgrp = f"Grid{g['id']:08d}"
        backend.flip(g["particle_file"], f"{pgrp}/particle_index", itemsize=8)
        return (os.path.basename(g["particle_file"]), f"{pgrp}/particle_index")
    if name == "truncate":
        size = os.path.getsize(g0["baryon_file"])
        with open(g0["baryon_file"], "r+b") as f:
            f.truncate(size // 2)
        return (base0, None)
    if name == "remove_file":
        os.remove(g0["baryon_file"])
        return (base0, None)
    if name == "empty_group":
        backend.empty_group(g0["baryon_file"], grp)
        return (base0, grp)
    if name == "extra_dataset":
        backend.add_dataset(g0["baryon_file"], f"{grp}/HS23_Extra")
        return (base0, f"{grp}/HS23_Extra")
    if name == "other_stem":
        d = os.path.dirname(param_path)
        other = "HS23" + base0
        os.rename(g0["baryon_file"], os.path.join(d, other))
        _write_hierarchy(param_path, _hierarchy(param_path).replace(base0, other))
        return (other, None)
    if name == "hierarchy_missing":
        text = _hierarchy(param_path)
        lines, start, end = _first_grid_block(text)
        for i in range(start, end):
            if lines[i].strip().startswith("BaryonFileName"):
                lines[i] = lines[i].replace(base0, base0 + "9")
                break
        _write_hierarchy(param_path, "".join(lines))
        return (base0 + "9", None)
    if name == "duplicate_grid":
        lines, start, end = _first_grid_block(_hierarchy(param_path))
        _write_hierarchy(param_path, "".join(lines[:end] + lines[start:end] + lines[end:]))
        return (None, None)
    raise ValueError(name)


class Budget:
    """The space and time gate for every operation of the step (source notes §34, item 4): bytes
    reserved per filesystem up front and rechecked before each operation, against measured free
    space less the rest of T1's own estimate, and one absolute deadline inherited from T1's cap.
    Each refusal comes before the operation writes."""

    def __init__(self, reserve, rest_of_t1, deadline, clock=time.time,
                 free=lambda p: shutil.disk_usage(p).free):
        self.reserve = dict(reserve)          # {path on a filesystem: bytes this step may use}
        self.rest = dict(rest_of_t1)          # {same path: bytes the rest of T1 needs there}
        self.deadline, self.clock, self.free = deadline, clock, free
        self.records = []
        for p in self.reserve:
            f = self.free(p)
            self.records.append({"what": "start", "path": p, "free": f})
            if f < self.reserve[p] + self.rest.get(p, 0):
                raise Refused(f"{p}: {f} bytes free, the step reserves {self.reserve[p]} and the rest "
                              f"of T1 needs {self.rest.get(p, 0)}")

    def need(self, what, path, nbytes, seconds):
        """Before an operation: enough measured free space on path's filesystem beyond the rest
        of T1, and enough time before the deadline; else Refused, before anything is written."""
        key = next((p for p in self.reserve if os.path.realpath(path).startswith(os.path.realpath(p))), None)
        if key is None:
            raise Refused(f"{what}: {path} is on no reserved filesystem")
        f = self.free(key)
        left = self.deadline - self.clock()
        self.records.append({"what": what, "path": key, "free": f, "need": nbytes, "time_left_s": left,
                             "need_s": seconds})
        if f - nbytes < self.rest.get(key, 0):
            raise Refused(f"{what}: {f} bytes free, {nbytes} needed beyond the rest of T1's {self.rest.get(key, 0)}")
        if left < seconds:
            raise Refused(f"{what}: {left:.0f} s left before T1's deadline, {seconds:.0f} s needed")

    def end(self):
        for p in self.reserve:
            self.records.append({"what": "end", "path": p, "free": self.free(p)})


class Refused(RuntimeError):
    """An operation the remaining space or time cannot fund, refused before it writes."""


def dump_bytes(ec, param_path):
    return sum(os.path.getsize(p) for p in ec.dump_files(param_path))


def fault_copy(src_param, scratch, tag, ev):
    """A writable copy of the dump in its own run directory, logged in that directory's
    OutputLog, so the copy's provenance matches."""
    from experiments.stg04_3d.t1.stages import writable_copy
    run = os.path.join(scratch, tag)
    os.makedirs(run)
    d = writable_copy(os.path.dirname(src_param), os.path.join(run, os.path.basename(os.path.dirname(src_param))))
    p = os.path.join(d, os.path.basename(src_param))
    rel = os.path.relpath(p, run)
    with open(os.path.join(run, "OutputLog"), "w") as f:
        f.write(f"DATASET WRITTEN ./{rel} 0 0 0 1\n")
    return run, p


def verifier_checks(sources, make_verify, backend, scratch, budget, ev, ec, clock=time.time,
                    reload_s=600.0):
    """Sub-verdict 1. `sources` are the clean dumps' parameter paths; `make_verify(run_dir_of)`
    returns the verifier T1 uses (HS-01's frozen schema for this build and role, in HS-01's
    authorized mode, with the no-step reload). Returns the record; its "verdict" is True only if
    every clean dump passes, every copy passes unmutated, every corruption fails with its
    intended check, and no source changed."""
    rec = {"clean": [], "faults": [], "problems": []}
    before = {p: {os.path.basename(f): ec.sha256(f) for f in ec.dump_files(p)} for p in sources}

    def timed(verify, p):
        t = clock()
        v = verify(p)
        return v, clock() - t
    run_of = {}
    verify = make_verify(lambda p: run_of.get(p, os.path.dirname(os.path.dirname(p))))
    try:
        for p in sources:
            budget.need(f"verify {os.path.basename(p)}", scratch, int(dump_bytes(ec, p) * ev.SPACE_FACTOR), reload_s)
            v, s = timed(verify, p)
            rec["clean"].append({"dump": p, "ok": bool(v.ok), "problems": list(v.problems)[:10],
                                 "verify_s": s, "reload_s": (v.restart or {}).get("reload_s"),
                                 "bytes": dump_bytes(ec, p)})
        src = sources[0]
        for name, what, check in CORRUPTIONS:
            n = dump_bytes(ec, src)
            budget.need(f"fault copy {name}", scratch, int(n * (1 + ev.SPACE_FACTOR)), 2 * reload_s)
            run, p = fault_copy(src, scratch, f"fault-{name}", ev)
            run_of[p] = run
            base, s0 = timed(verify, p)
            target = apply(name, p, backend, ev)
            v, s1 = timed(verify, p)
            hit = [x for x in v.problems if intended(check, x, target)]
            rec["faults"].append({"name": name, "what": what, "check": check, "target": target,
                                  "unmutated_ok": bool(base.ok), "unmutated_problems": list(base.problems)[:5],
                                  "rejected": not v.ok, "by_intended": hit[:3], "problems": list(v.problems)[:10],
                                  "verify_s": [s0, s1]})
            shutil.rmtree(run)                    # the copy goes; its record stays
    except Refused as e:
        rec["problems"].append(f"refused: {e}")
    after = {p: {os.path.basename(f): ec.sha256(f) for f in ec.dump_files(p)} for p in sources}
    rec["sources_unchanged"] = after == before
    ok = (not rec["problems"] and len(rec["clean"]) == len(sources) and all(c["ok"] for c in rec["clean"])
          and len(rec["faults"]) == len(CORRUPTIONS)
          and all(f["unmutated_ok"] and f["rejected"] and f["by_intended"] for f in rec["faults"])
          and rec["sources_unchanged"]
          and all(isinstance(c["reload_s"], (int, float)) for c in rec["clean"]))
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
        if not (isinstance(r.get("free"), (int, float)) and r["free"] >= 0):
            problems.append(f"free space not measured: {r}")
    times = []
    for rec in records:
        for c in (rec or {}).get("clean", []):
            times += [("verify_s", c.get("verify_s")), ("reload_s", c.get("reload_s"))]
        for f in (rec or {}).get("faults", []):
            times += [("verify_s", x) for x in f.get("verify_s", [None, None])]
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
    os.makedirs(scratch, exist_ok=True)

    def make(run_dir_of):
        return ev.make_verifier(h5py, run_dir_of, binary, 8, os.path.join(scratch, "ev"), execute, mode=mode,
                                schema_kw=kw, deadline=lambda: deadline)
    try:
        budget = Budget({scratch: reserve_bytes}, {scratch: rest_of_t1_bytes}, deadline)
    except Refused as e:
        return combine({"verifier": {"verdict": False, "why": f"refused: {e}"}})
    ver = verifier_checks(sources, make, H5Backend(h5py, ev), scratch, budget, ev, ec)
    budget.end()
    return combine({"verifier": ver, "space_time": dict(space_time(budget, ver), records=budget.records)})
