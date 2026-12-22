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
TOOLS = {"camb": ("bash", "curl", "gfortran", "make"), "build": ("git", "cmake", "make", "mpicc", "mpicxx", "gfortran", "mpirun"),
         "stageA": ("mpirun",), "stageB": ("mpirun",)}
GB = 1_000_000_000
# What each step may still write, by destination (source notes §38). Each figure is an estimate
# with a factor 2 margin, in GB of 10^9 bytes, not a measurement:
# - camb: CAMB 2.0.5 and forutils with their build, about 0.3 GB, into opt; the setuptools wheel
#   into the venv; the records into out; pip's and the build's temporary files;
# - build: the three sources' clones, about 0.5 GB, into src (UPSTREAM); the three Enzo worktrees
#   (OPT/src/enzo-*, about 0.3 GB each), three Enzo build trees (about 0.5 GB each), Grackle,
#   MUSIC and the one-zone driver, about 2.5 GB, into opt; the compilers' temporary files;
# - stage A, into out: HS-23's whole allocation and what the rest of T1 needs after it (both in
#   real_dump), and the other stage A runs (16^3 to 32^3 grids and the 64^3 ICs, about 1 GB),
#   doubled;
# - stage B, into out: the rest of T1 (real_dump.REST_OF_T1_BYTES).
NEEDS = {"camb": {"opt": 1 * GB, "venv": GB // 10, "out": GB // 10, "tmp": GB // 2},
         "build": {"src": 1 * GB, "opt": 5 * GB, "out": GB // 5, "tmp": 1 * GB},
         "stageA": {"out": real_dump.RESERVE_BYTES + real_dump.REST_OF_T1_BYTES + 2 * GB,
                    "tmp": 1 * GB},
         "stageB": {"out": real_dump.REST_OF_T1_BYTES, "tmp": 1 * GB}}
NEED_BYTES = {step: sum(v.values()) for step, v in NEEDS.items()}


def min_free_bytes():
    """The floor every command keeps free while it runs (t1/run.MIN_FREE_BYTES)."""
    from experiments.stg04_3d.t1 import run
    return run.MIN_FREE_BYTES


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


def free_space(dests, needs, floor, free=lambda p: shutil.disk_usage(p).free,
               device=lambda p: os.stat(p).st_dev):
    """{device: {"paths", "roles", "free_bytes", "needed_bytes"}} for the filesystems holding the
    step's destinations ({role: path}; a path not yet made is measured at its nearest existing
    parent). A device needs the sum of what the step writes to every destination on it, plus
    the floor kept free during commands; no two devices are treated as one."""
    fs = {}
    for role, p in dests.items():
        e = _existing(p)
        d = str(device(e))
        rec = fs.setdefault(d, {"paths": [], "roles": [], "free_bytes": int(free(e)),
                                "needed_bytes": floor})
        rec["paths"].append(p)
        rec["roles"].append(role)
        rec["needed_bytes"] += needs.get(role, 0)
    return fs


def h5_roundtrip(h5py, directory):
    """Writes a small dataset with Fletcher32 to a new file of its own (a unique name, created
    exclusively), reads it back, and removes that one file; True when the values agree."""
    import tempfile
    import numpy as np
    os.makedirs(directory, exist_ok=True)
    fd, p = tempfile.mkstemp(prefix="preflight-", suffix=".h5", dir=directory)
    os.close(fd)
    data = np.arange(4096, dtype="f8").reshape(16, 16, 16)
    try:
        with h5py.File(p, "w") as f:
            f.create_dataset("x", data=data, chunks=(8, 8, 8), fletcher32=True)
        with h5py.File(p, "r") as f:
            back = f["x"][...]
        return bool(back.shape == data.shape and (back == data).all())
    finally:
        os.remove(p)                    # only the file this probe made


def mpi_launch(ranks=2, timeout_s=120):
    """A two-rank launch of /bin/true with mpirun (T1 attempt 1 saw `mpirun --version` print a
    missing help-file error in place of its version): exit 0 in time, or the problem."""
    import subprocess
    try:
        r = subprocess.run(["mpirun", "-np", str(ranks), "true"], capture_output=True, text=True,
                           timeout=timeout_s)
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"returncode": None, "error": f"{type(e).__name__}: {e}"}
    return {"returncode": r.returncode, "stdout": r.stdout[-4000:], "stderr": r.stderr[-4000:]}


MPI_STEPS = ("build", "stageA", "stageB")


def check(step, camb_path, root, out, opt, tmp, which=shutil.which, prefix=None,
          version=importlib.metadata.version, importer=importlib.import_module,
          free=lambda p: shutil.disk_usage(p).free, device=lambda p: os.stat(p).st_dev,
          roundtrip=h5_roundtrip, lock=LOCK, mpi=None):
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
    dests = {"root": root, "venv": os.path.join(root, "venv"), "src": os.path.join(root, "src"),
             "out": out, "opt": opt, "tmp": tmp}
    fs = free_space(dests, NEEDS[step], min_free_bytes(), free, device)
    rec["filesystems"] = fs
    rec["needed_bytes"] = NEED_BYTES[step]
    short = False
    for d, f in fs.items():
        if f["free_bytes"] < f["needed_bytes"]:
            short = True
            problems.append(f"{', '.join(f['paths'])}: {f['free_bytes']} bytes free, "
                            f"{f['needed_bytes']} needed")
    mods = {}
    for m in IMPORTS:
        try:
            mods[m] = importer(m)
        except Exception as e:          # an import that fails for any reason stops T1
            problems.append(f"import {m} failed: {type(e).__name__}")
    if "h5py" in mods and not short:    # space is checked before the probe writes anything
        try:
            rec["h5_roundtrip"] = roundtrip(mods["h5py"], os.path.join(out, "preflight"))
        except Exception as e:
            rec["h5_roundtrip"] = False
            problems.append(f"the HDF5 write and read failed: {type(e).__name__}")
        if rec["h5_roundtrip"] is False and not any("HDF5" in p for p in problems):
            problems.append("the HDF5 file read back differs from what was written")
    elif short:
        rec["h5_roundtrip"] = None
    if step in MPI_STEPS and rec["tools"].get("mpirun", which("mpirun")):
        rec["mpi_launch"] = (mpi or mpi_launch)()
        if rec["mpi_launch"].get("returncode") != 0:
            problems.append("mpirun could not launch two ranks of /bin/true")
    rec["problems"] = problems
    rec["ok"] = not problems
    return rec
