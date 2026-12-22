"""T1's preflight (run sheet step 0, source notes §38), run before every executed step: the tools
the step needs are on the path, the CAMB 2.0.5 build has the pinned layout, the process is the
approved venv with every locked package at its locked version, h5py writes and reads back a real
HDF5 file with its Fletcher32 filter, and the free space on each filesystem the step writes is
measured and recorded. A step whose preflight fails stops before it starts anything, with the
record kept. The free-space figures are estimates with a factor 2 margin (source notes §38), not
measurements; the HS-23 gates measure again inside stage A and stop on a breach."""
import importlib
import importlib.metadata
import os
import re
import shutil
import sys

from experiments.stg04_3d.t1 import real_dump

HERE = os.path.dirname(os.path.abspath(__file__))
LOCK = os.path.join(os.path.dirname(HERE), "venv", "requirements-yixin.lock")
IMPORTS = ("numpy", "scipy", "h5py", "yt", "yt_astro_analysis")
TOOLS = {"camb": ("bash", "curl", "gfortran", "make"), "build": ("git", "cmake", "make", "mpicc", "mpicxx", "gfortran"),
         "stageA": ("mpirun",), "stageB": ("mpirun",)}
GB = 1_000_000_000
# What a step may still write on the output filesystem (the one holding ROOT), measured free
# before it starts:
# - build: the clone and three Enzo worktrees (about 0.3 GB each), three Enzo build trees (about
#   0.5 GB each), Grackle, MUSIC and the one-zone driver, about 3 GB, with a factor 2;
# - stage A: HS-23's whole allocation and what the rest of T1 needs after it (both in
#   real_dump), and the other stage A runs (16^3 to 32^3 grids and the 64^3 ICs, about 1 GB) with
#   a factor 2;
# - stage B: the rest of T1 (real_dump.REST_OF_T1_BYTES, the two pulse runs and the records).
# - camb: CAMB 2.0.5 and forutils, their build and the setuptools wheel, about 0.3 GB, with
#   margin;
NEED_BYTES = {"camb": 1 * GB, "build": 6 * GB,
              "stageA": real_dump.RESERVE_BYTES + real_dump.REST_OF_T1_BYTES + 2 * GB,
              "stageB": real_dump.REST_OF_T1_BYTES}
OTHER_FS_BYTES = 1 * GB      # any other filesystem the step writes (the temporary directory)


def locked_versions(path=LOCK):
    """{distribution name: version} from the hash-locked requirements file."""
    out = {}
    with open(path) as f:
        for line in f:
            m = re.match(r"^([A-Za-z0-9_.\-]+)==([^\s\\]+)", line)
            if m:
                out[m.group(1)] = m.group(2)
    return out


def _existing(p):
    while p and not os.path.exists(p):
        p = os.path.dirname(p)
    return p or "/"


def free_space(paths, free=lambda p: shutil.disk_usage(p).free, device=lambda p: os.stat(p).st_dev):
    """{device: {"paths": [...], "free_bytes": n}} for the filesystems holding `paths` (a path
    not yet made is measured at its nearest existing parent)."""
    fs = {}
    for p in paths:
        e = _existing(p)
        d = device(e)
        rec = fs.setdefault(str(d), {"paths": [], "free_bytes": free(e)})
        rec["paths"].append(p)
    return fs


def h5_roundtrip(h5py, directory):
    """Writes a small dataset with Fletcher32 and reads it back; True when the bytes agree."""
    import numpy as np
    os.makedirs(directory, exist_ok=True)
    p = os.path.join(directory, "preflight.h5")
    data = np.arange(4096, dtype="f8").reshape(16, 16, 16)
    try:
        with h5py.File(p, "w") as f:
            f.create_dataset("x", data=data, chunks=(8, 8, 8), fletcher32=True)
        with h5py.File(p, "r") as f:
            back = f["x"][...]
        return bool(back.shape == data.shape and (back == data).all())
    finally:
        if os.path.exists(p):
            os.remove(p)


def check(step, camb_path, root, out, opt, tmp, which=shutil.which, prefix=None,
          version=importlib.metadata.version, importer=importlib.import_module,
          free=lambda p: shutil.disk_usage(p).free, device=lambda p: os.stat(p).st_dev,
          roundtrip=h5_roundtrip, lock=LOCK):
    """The preflight record for `step`: {"ok", "problems", "filesystems", "needed_bytes"}."""
    problems = []
    rec = {"step": step, "tools": {}, "packages": {}}
    for t in TOOLS[step]:
        rec["tools"][t] = which(t)
        if not rec["tools"][t]:
            problems.append(f"{t} is not on the path")
    if step == "camb":
        pass                            # this step makes the CAMB build
    elif not camb_path:
        problems.append("no --camb-path")
    elif not os.path.isfile(os.path.join(camb_path, "camb", "camblib.so")):
        problems.append("the CAMB path has no camb/camblib.so (not the pinned CAMB 2.0.5 layout)")
    venv = os.path.join(root, "venv")
    prefix = sys.prefix if prefix is None else prefix
    rec["python_prefix"] = prefix
    if os.path.realpath(prefix) != os.path.realpath(venv):
        problems.append(f"not running in the approved venv {venv}")
    for name, want in sorted(locked_versions(lock).items()):
        try:
            have = version(name)
        except importlib.metadata.PackageNotFoundError:
            have = None
        rec["packages"][name] = have
        if have != want:
            problems.append(f"{name} is {have}, locked at {want}")
    mods = {}
    for m in IMPORTS:
        try:
            mods[m] = importer(m)
        except Exception as e:          # an import that fails for any reason stops T1
            problems.append(f"import {m} failed: {type(e).__name__}")
    if "h5py" in mods:
        try:
            rec["h5_roundtrip"] = roundtrip(mods["h5py"], os.path.join(out, "preflight"))
        except Exception as e:
            rec["h5_roundtrip"] = False
            problems.append(f"the HDF5 write and read failed: {type(e).__name__}")
        if rec["h5_roundtrip"] is False and not any("HDF5" in p for p in problems):
            problems.append("the HDF5 file read back differs from what was written")
    fs = free_space([root, out, opt, tmp], free, device)
    rec["filesystems"] = fs
    rec["needed_bytes"] = NEED_BYTES[step]
    root_dev = str(device(_existing(root)))
    for d, f in fs.items():
        need = NEED_BYTES[step] if d == root_dev else OTHER_FS_BYTES
        if f["free_bytes"] < need:
            problems.append(f"{', '.join(f['paths'])}: {f['free_bytes']} bytes free, {need} needed")
    rec["problems"] = problems
    rec["ok"] = not problems
    return rec
