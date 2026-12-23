"""The T1 runner (run sheet t1.md): builds, then each test problem from `t1/problems.py`, its
outputs read by `t1/collect.py` and judged through `t1/evaluate.py`, and a record per step.

Written here, not run. On yixin it runs only after Peter approves T1 from its run sheet. Every
command is a fixed argument list run without a shell; without --execute it only prints the
plan. Paths are the run sheet's. T1 has one six-hour wall cap across the build, stage A,
stage B and the pauses between them (`Cap`, kept in t1/cap.json from the first command), and
every command runs within what is left of it. Stage A (builds, floor tests 1 to 7, the tracer, IC and
streaming tests) records phi_c's leakage table and the pulse window; stage B (floor tests 8 and
9) runs only when given the frozen phi_c, and reads the window from stage A's record.

    python -m experiments.stg04_3d.t1.run plan
    python -m experiments.stg04_3d.t1.run build  --execute
    python -m experiments.stg04_3d.t1.run stageA --execute
    python -m experiments.stg04_3d.t1.run stageB --phi-c <value> --execute
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time

from experiments.stg04_3d.params import generator as g
from experiments.stg04_3d.t1 import problems

ROOT = "/srv/kinet-data/renaissance/stg04-3d"
OPT = g.OPT
OUT = f"{ROOT}/t1"
UPSTREAM = f"{ROOT}/src"            # the pinned sources, unpacked by the build step
PATCH = "experiments/stg04_3d/enzo-patch/stg04-floor-history.diff"
DIAG_PATCH = "experiments/stg04_3d/enzo-patch/stg04-t1-diagnostics.diff"
PATCH_SHA256 = "7f0e45a246fc757580e088c2dfc241eb64fb4e8deb22b8de2bf3fd4c1f792827"   # §41: phi below 1e-20 flushed to 0
DIAG_SHA256 = "2d3c39a33319665203d50d4546a0d6d90bbd867e81385c97f8e41e0709e859b9"   # §41: T1PlaceTracers counts on every rank
# Enzo handles receives in the order they complete, so sums into shared cells (mass deposits,
# overlapping mass fields, flux corrections) change at round-off with arrival order and runs on
# more than two ranks do not repeat (T1 attempt 3; source notes §41). This waits for all and
# handles them in posted order; it goes into all three builds, so every comparison keeps it on
# both sides.
ORDER_PATCH = "experiments/stg04_3d/enzo-patch/stg04-ordered-receives.diff"
ORDER_SHA256 = "1a33cda19ba70ff0b5281157ca56ef35dd6d3d789398d7adb738287f37db3492"
JOBS = "8"

ENZO_BUILDS = {"patched": (ORDER_PATCH, PATCH), "unpatched": (ORDER_PATCH,),
               "diag": (ORDER_PATCH, PATCH, DIAG_PATCH)}

# The pinned sources (source notes §1): repository, commit, and the sha256 of
# `git archive --format=tar <commit>`, checked before anything is built.
SOURCES = {
    "enzo-dev": ("https://github.com/enzo-project/enzo-dev", g.ENZO_COMMIT,
                 "26219ffff1d85b5409839aaf607555b99b7bfc3c6016516c7bc35326a62b8fd4"),
    "grackle-3.4.0": ("https://github.com/grackle-project/grackle",
                      "d70ea7181d8c30e5a3d8a460260d6da0e3cfd97d",
                      "c93316831f1ab48977c24993df3d4f850a9586e2869a0afa8d36f42ec55d9182"),
    "MUSIC": ("https://github.com/cosmo-sims/MUSIC", "e66441e6266df62af7dc29eecb848463fddf0e46",
              "795e553f9d09035322f624b69733bef9cf4fc4f9a7c8df2014ffc3b785f8eebd"),
}


def fetch_commands():
    """Each source fetched at depth 1 by commit into its own empty directory, checked out
    detached; `verify_sources` then checks the commit and the archive hash."""
    cmds = []
    for name, (url, commit, _) in SOURCES.items():
        d = f"{UPSTREAM}/{name}"
        cmds += [(f"{name} init", ["git", "init", "-q", d], None),
                 (f"{name} fetch", ["git", "-C", d, "fetch", "--depth", "1", url, commit], None),
                 (f"{name} checkout", ["git", "-C", d, "checkout", "-q", "--detach", commit], None)]
    return cmds


def verify_sources():
    out = {}
    for name, (_, commit, archive_sha) in SOURCES.items():
        d = f"{UPSTREAM}/{name}"
        head = subprocess.run(["git", "-C", d, "rev-parse", "HEAD"], capture_output=True,
                              text=True, shell=False).stdout.strip()
        tar = subprocess.run(["git", "-C", d, "archive", "--format=tar", commit],
                             capture_output=True, shell=False).stdout
        got = hashlib.sha256(tar).hexdigest()
        out[name] = {"head": head, "archive_sha256": got,
                     "ok": head == commit and got == archive_sha}
    return out


def enzo_binary(build):
    """Enzo 7409c9a's CMakeLists.txt:15 sets CMAKE_RUNTIME_OUTPUT_DIRECTORY to the source tree's
    bin/, so each build's binary is in its worktree, not its build tree (T1 attempt 2)."""
    return f"{OPT}/src/enzo-{build}/bin/enzo"


# HS-20 to HS-22 (source notes §35): the leaf decision record and the tracer placement are in the
# diagnostic diff only, so their parameter names must appear in the diagnostic binary and in no
# run binary.
DIAG_ONLY_NAMES = (b"T1LeafDecisionLog", b"T1TracerPosition")


def diag_only_check(builds, binary=None, read=None):
    """Per build: the diagnostic-only names found in its binary's bytes; the problems where a
    run binary carries one or the diagnostic binary lacks one."""
    binary = binary or enzo_binary
    read = read or (lambda p: open(p, "rb").read())
    found, problems = {}, []
    for b in builds:
        data = read(binary(b))
        found[b] = [n.decode() for n in DIAG_ONLY_NAMES if n in data]
        if b == "diag" and len(found[b]) != len(DIAG_ONLY_NAMES):
            problems.append(f"the diagnostic binary lacks {sorted(set(n.decode() for n in DIAG_ONLY_NAMES) - set(found[b]))}")
        if b != "diag" and found[b]:
            problems.append(f"the {b} binary carries {found[b]}")
    return {"found": found, "problems": problems, "ok": not problems}


MUSIC_BINARY = f"{OPT}/build/music/MUSIC"
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
ONEZONE_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "onezone")
ONEZONE_BINARY = f"{OPT}/build/onezone/grackle_onezone"


def build_commands():
    """(label, argv, cwd) for every build step, in order, as the run sheet lists them."""
    cmds = []
    gk = f"{UPSTREAM}/grackle-3.4.0"
    cmds += [("grackle configure", ["cmake", "-S", gk, "-B", f"{OPT}/build/grackle",
                                    *g.cmake_args(g.GRACKLE_CMAKE)], None),
             ("grackle build", ["cmake", "--build", f"{OPT}/build/grackle", "-j", JOBS], None),
             ("grackle install", ["cmake", "--install", f"{OPT}/build/grackle"], None)]
    # the one-zone driver next, right after Grackle: the smallest build, so a fault in linking
    # T1's Grackle shows in minutes, before the three Enzo builds (T1 attempt 2)
    cmds += [("onezone configure", ["cmake", "-S", ONEZONE_SRC, "-B", f"{OPT}/build/onezone",
                                    "-DCMAKE_BUILD_TYPE=Release",
                                    f"-DGRACKLE_ROOT={g.BUILD_CMAKE['GRACKLE_ROOT']}"], None),
             ("onezone build", ["cmake", "--build", f"{OPT}/build/onezone"], None)]
    for build, patches in ENZO_BUILDS.items():
        src = f"{OPT}/src/enzo-{build}"
        cmds.append((f"enzo {build} export", ["git", "-C", f"{UPSTREAM}/enzo-dev", "worktree", "add",
                                              "--detach", src, g.ENZO_COMMIT], None))
        for p in patches:
            cmds += [(f"enzo {build} check {os.path.basename(p)}",
                      ["git", "-C", src, "apply", "--check", os.path.abspath(p)], None),
                     (f"enzo {build} apply {os.path.basename(p)}",
                      ["git", "-C", src, "apply", os.path.abspath(p)], None)]
        # the diagnostic build also writes its compile commands, for the nonfinite witness
        extra = ["-DCMAKE_EXPORT_COMPILE_COMMANDS=ON"] if build == "diag" else []
        cmds += [(f"enzo {build} configure", ["cmake", "-S", src, "-B", f"{OPT}/build/enzo-{build}",
                                               *g.cmake_args(g.BUILD_CMAKE), *extra], None),
                 (f"enzo {build} build", ["cmake", "--build", f"{OPT}/build/enzo-{build}", "-j", JOBS],
                  None)]
        if build == "diag":
            # the floor log's nonfinite test under the diagnostic build's own compile command
            # (Dots' 19:00 UTC review of 182edc8, item 1; t1/nonfinite_witness.py)
            cmds.append(("enzo diag nonfinite witness",
                         [sys.executable, "-m", "experiments.stg04_3d.t1.nonfinite_witness",
                          f"{OPT}/build/enzo-diag", f"{OUT}/nonfinite-witness"], REPO_ROOT))
    cmds += [("music configure", ["cmake", "-S", f"{UPSTREAM}/MUSIC", "-B", f"{OPT}/build/music",
                                  *g.cmake_args(g.MUSIC_CMAKE)], None),
             ("music build", ["cmake", "--build", f"{OPT}/build/music", "-j", JOBS], None)]
    return cmds


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def check_patch_hashes():
    got = {PATCH: sha256(PATCH), DIAG_PATCH: sha256(DIAG_PATCH), ORDER_PATCH: sha256(ORDER_PATCH)}
    want = {PATCH: PATCH_SHA256, DIAG_PATCH: DIAG_SHA256, ORDER_PATCH: ORDER_SHA256}
    bad = {p: got[p] for p in got if got[p] != want[p]}
    if bad:
        raise SystemExit(f"patch hashes differ from the run sheet: {bad}")
    return got


def attempt_path():
    return f"{OUT}/attempt.json"


def tree_sha256(path):
    """One digest of a directory's files (relative path and content, sorted), caches left out;
    None if the path is not a directory, holds no file, or holds a symbolic link anywhere (a
    symlinked layout is refused, so the digest covers exactly the files used)."""
    if not path or not os.path.isdir(path) or os.path.islink(path):
        return None
    h, n = hashlib.sha256(), 0
    for root, dirs, files in os.walk(path):
        if any(os.path.islink(os.path.join(root, x)) for x in dirs + files):
            return None
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for name in sorted(files):
            if name.endswith(".pyc"):
                continue
            p = os.path.join(root, name)
            h.update(os.path.relpath(p, path).encode() + b"\0" + sha256(p).encode() + b"\0")
            n += 1
    return h.hexdigest() if n else None


def input_identity(args):
    """The inputs frozen for an attempt: the seed, the CAMB build's path and the digest of its
    files as they are now."""
    camb = getattr(args, "camb_path", None)
    return {"x_h2": getattr(args, "x_h2", None), "camb_path": camb,
            "camb_sha256": tree_sha256(camb)}


def read_json_bytes(path):
    """A JSON file parsed from the same bytes that are hashed, so the object and its digest
    cannot come from two versions of the file."""
    with open(path, "rb") as f:
        b = f.read()
    return json.loads(b), hashlib.sha256(b).hexdigest()


def retire_attempt():
    """Before any build work, the current manifest is moved aside (kept as evidence), so a
    failed or interrupted rebuild leaves no attempt eligible."""
    p = attempt_path()
    if os.path.isfile(p):
        old, _ = read_json_bytes(p)
        os.replace(p, f"{OUT}/attempt-{old.get('attempt_id', 'unknown')}.retired.json")


def write_attempt(binding, inputs):
    """The attempt manifest, published atomically by a `build` step that built and found every
    required binary: a fresh attempt id, the build's binding and the frozen inputs. Stages A
    and B run only under it."""
    import uuid
    m = {"attempt_id": uuid.uuid4().hex, "created_utc":
         time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "binding": binding,
         "inputs": inputs}
    data = json.dumps(m, indent=1, sort_keys=True).encode()
    tmp = attempt_path() + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, attempt_path())
    return m, hashlib.sha256(data).hexdigest()


def read_attempt():
    """The current attempt manifest and the digest of the same bytes; a missing one stops the
    stage."""
    p = attempt_path()
    if not os.path.isfile(p):
        raise SystemExit("no attempt manifest: run the build step first")
    return read_json_bytes(p)


def run_dir(problem, build, ranks, tag=""):
    return f"{OUT}/runs/{problem}/{build}-r{ranks}{tag}"


def run_commands(problem, build, ranks, param_name="t1.enzo", restart_from=None):
    """The command for one Enzo run: mpirun on the named ranks, the build's binary, the
    parameter file (or -r and the dump to restart from), in the run's own directory."""
    exe = enzo_binary(build)
    args = ["-r", restart_from] if restart_from else [param_name]
    debug = ["-d"] if problem in problems.ENZO_DEBUG else []   # step 7 reads -d's cycle lines
    return ["mpirun", "-np", str(ranks), exe, *debug, *args]


def write_params(path, params):
    with open(path, "w") as f:
        f.write(problems.render(params))


def plan_runs(stage, phi_c=None, pulse=None, gas_state=None):
    """(problem, build, ranks, tag, params, restart) for each run of a stage. The restart
    tests run the problem twice: unbroken, and stopped halfway and restarted."""
    runs = []
    for name, (_, builds, _, st) in problems.REGISTRY.items():
        if st != stage:
            continue
        kw = {}
        if stage == "B":
            kw = {"phi_c": phi_c, "pulse": pulse}
        for build in builds:
            for r in problems.ranks(name):
                if name == "ic_64":
                    # its parameters wait for CAMB's T and x_e, written in the run directory
                    p = problems.enzo_params(name, build, gas_state=gas_state) if gas_state else None
                    runs.append((name, build, r, "", p, None))
                    continue
                p = problems.enzo_params(name, build, **kw)
                runs.append((name, build, r, "", p, None))
                if name == "cpu_dump_split":
                    runs.append((name, build, r, "-reload", None, "reload"))
                if name in ("restart", "tracer_restart"):
                    half = problems.HALF[name]
                    runs.append((name, build, r, "-half", problems.enzo_params(name, build, stop=half, **kw),
                                 None))
                    runs.append((name, build, r, "-resumed", None, "half"))
    return runs


def pulse_window(stage_a_record, steps=3):
    """[t_f, t_f + steps dt): from floor test 1's event log, the first time the floor acted on
    the finest level and the median step between the first distinct event times there."""
    f = stage_a_record["floor_acts"]
    times = f.get("event_times") or []
    if not f.get("verdict") or len(times) < 2:
        raise ValueError("stage B needs a passing floor test 1 with at least two event times")
    gaps = sorted(b - a for a, b in zip(times, times[1:]))
    dt = gaps[len(gaps) // 2]
    if not dt > 0:
        raise ValueError("no positive step between the floor's events")
    return times[0], times[0] + steps * dt


# T1's CAMB 2.0.5 build (source notes §38): no M07 CAMB build is on record on yixin, so T1's
# first step makes one with the pinned M07 script at a pinned path, inside the cap.
CAMB_ROOT = f"{ROOT}/opt/camb"
CAMB_PATH = f"{CAMB_ROOT}/CAMB-2.0.5"
CAMB_BUILD_S = 1800.0          # one bound for both camb commands together
CAMB_SETUPTOOLS = "84.2.1"
CAMB_BUILD_LOCK = os.path.join(REPO_ROOT, "experiments", "stg04_3d", "venv",
                               "requirements-camb-build.lock")


def camb_commands(python=None):
    """The `camb` step: the setuptools wheel into the approved venv (hash-pinned), then the M07
    script with the venv's python first on the path."""
    python = python or sys.executable
    vbin = os.path.dirname(python)
    return [("setuptools for the CAMB build",
             [python, "-m", "pip", "install", "--no-cache-dir", "--require-hashes",
              "--only-binary=:all:", "--no-deps", "-r", CAMB_BUILD_LOCK]),
            ("CAMB 2.0.5 (M07 script)",
             ["env", f"PATH={vbin}:{os.environ.get('PATH', '/usr/bin:/bin')}", "bash",
              os.path.join(REPO_ROOT, "experiments", "m07", "build_camb.sh"), CAMB_ROOT])]


CAP_S = 6 * 3600.0          # T1's one cap: build, stage A, stage B and every pause between


class CapReached(SystemExit):
    pass


class Cap:
    """T1's single six-hour wall cap (Dots 739e160 item 3), kept on disk from T1's first command
    so it runs on across steps, pauses and a restarted process: every command's timeout is the
    smaller of its own limit and what is left, and nothing starts with none left."""

    def __init__(self, path, cap_s=CAP_S, clock=time.time):
        self.path, self.cap_s, self.clock = path, cap_s, clock
        if os.path.exists(path):
            with open(path) as f:
                st = json.load(f)
            if st["cap_s"] != cap_s:
                raise ValueError("the cap on disk differs")
            self.started = float(st["started"])
        else:
            self.started = clock()
            os.makedirs(os.path.dirname(path), exist_ok=True)
            tmp = path + ".new"
            with open(tmp, "w") as f:
                json.dump({"started": self.started, "cap_s": cap_s}, f)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, path)

    def remaining_s(self):
        return self.cap_s - (self.clock() - self.started)

    def deadline_s(self):
        """T1's one absolute deadline, in clock seconds."""
        return self.started + self.cap_s

    def timeout(self, own_s):
        left = self.remaining_s()
        if left <= 0:
            raise CapReached(f"T1's {self.cap_s / 3600:.0f}-hour cap is used up; nothing more starts")
        return min(own_s, left)

    def bounded(self, what, fn, *args, **kw):
        """In-process work (CAMB, hashing, the judging) held to what is left of the cap: a
        real-time alarm raises CapReached in it when the cap runs out (Dots ebd2125 item 3). A
        nested call never removes its enclosing deadline: it arms the sooner of the two and, on
        leaving, re-arms what is left of the outer one."""
        import signal
        left = self.timeout(float("inf"))

        def stop(signum, frame):
            raise CapReached(f"T1's cap ran out during {what}")
        outer_left, _ = signal.getitimer(signal.ITIMER_REAL)
        t0 = time.monotonic()
        mine = max(left, 1e-3)
        if outer_left > 0:
            mine = min(mine, outer_left)
        old = signal.signal(signal.SIGALRM, stop)
        signal.setitimer(signal.ITIMER_REAL, mine)
        try:
            return fn(*args, **kw)
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, old)
            if outer_left > 0:
                signal.setitimer(signal.ITIMER_REAL,
                                 max(outer_left - (time.monotonic() - t0), 1e-3))


_CAP = None


def cap():
    global _CAP
    if _CAP is None:
        _CAP = Cap(f"{OUT}/cap.json")
    return _CAP


# Space kept free during every command (source notes §38, Dots' 20:23 and 20:46 UTC reviews): a
# command does not start, is stopped while it runs, and fails on completion, when any
# destination it may write has less free than this. It is a stop threshold sampled every
# SPACE_POLL_S, not a guaranteed minimum: a fast write can dip below it between samples.
MIN_FREE_BYTES = 2_000_000_000
SPACE_POLL_S = 5.0
GRACE_S = 60.0           # after a cutoff: SIGTERM, up to GRACE_S, then SIGKILL, up to GRACE_S
REAP_S = 10.0            # the last bounded wait for the leader's exit status


def _free_at(path):
    import shutil
    p = path
    while p and not os.path.exists(p):
        p = os.path.dirname(p)
    return shutil.disk_usage(p or "/").free


def destinations(cwd=None):
    """Every place a T1 command or step may write, by role: the same roles the preflight budgets
    (t1/preflight.py), plus the command's own directory."""
    import tempfile
    d = {"out": OUT, "opt": OPT, "src": UPSTREAM, "venv": f"{ROOT}/venv",
         "tmp": tempfile.gettempdir()}
    if cwd:
        d["cwd"] = cwd
    return d


def space_low(cwd=None, min_free=None, free=None):
    """None when every destination has at least min_free free, else what was seen: the
    offending role and path, its free bytes and the time."""
    min_free = MIN_FREE_BYTES if min_free is None else min_free
    free = free or _free_at
    for role, path in sorted(destinations(cwd).items()):
        f = free(path)
        if f < min_free:
            return {"role": role, "path": path, "free_bytes": int(f), "min_free_bytes": min_free,
                    "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    return None


class SpaceStop(SystemExit):
    pass


def space_floor(what, cwd=None):
    """Raises SpaceStop when a destination is below the floor, around in-process writes."""
    low = space_low(cwd)
    if low:
        raise SpaceStop(json.dumps({"space_stop": low, "at": what}))


class ShutdownStop(SystemExit):
    """A command's process group could not be shown stopped: nothing more starts."""


def _proc_table():
    """{pid: (ppid, pgid, state, start ticks)} from /proc, or None where it cannot be read."""
    try:
        names = os.listdir("/proc")
    except OSError:
        return None
    out = {}
    for n in names:
        if not n.isdigit():
            continue
        try:
            with open(f"/proc/{n}/stat") as f:
                st = f.read()
        except OSError:
            continue
        fields = st[st.rindex(")") + 2:].split()
        try:
            out[int(n)] = (int(fields[1]), int(fields[2]), fields[0], int(fields[19]))
        except (IndexError, ValueError):
            continue
    return out


def _descendants(root, table):
    """{pid: start ticks} of root's live descendants, by parent links, whatever their group."""
    kids = {}
    for pid, (ppid, _, state, start) in table.items():
        kids.setdefault(ppid, []).append(pid)
    out, todo = {}, [root]
    while todo:
        for c in kids.get(todo.pop(), []):
            if c not in out and table[c][2] != "Z":
                out[c] = table[c][3]
                todo.append(c)
    return out


def _tracked_alive(tracked, table=None):
    """The descendants seen during the run (pid and start time, so a reused pid is not taken
    for one) that are still alive, in the command's group or not."""
    table = _proc_table() if table is None else table
    if table is None:
        return []
    return sorted(pid for pid, start in tracked.items()
                  if pid in table and table[pid][3] == start and table[pid][2] != "Z")


def _group_members(pgid):
    """The live (not zombie) processes of a process group, read from /proc; None where /proc
    cannot be read. A zombie has exited and holds nothing open; it waits only to be reaped."""
    try:
        names = os.listdir("/proc")
    except OSError:
        return None
    live = []
    for n in names:
        if not n.isdigit():
            continue
        try:
            with open(f"/proc/{n}/stat") as f:
                st = f.read()
        except OSError:
            continue
        fields = st[st.rindex(")") + 2:].split()
        if len(fields) > 2 and int(fields[2]) == pgid and fields[0] != "Z":
            live.append(int(n))
    return live


def _group_alive(pgid):
    members = _group_members(pgid)
    if members is not None:
        return bool(members)
    try:
        os.killpg(pgid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def _stop_group(p, grace=None, tracked=None):
    """SIGTERM to the whole group and to every descendant seen during the run that left it (an
    MPI launcher may put ranks in groups of their own), then SIGKILL to whatever is left, each
    followed by a bounded wait in which the leader is reaped; never an unbounded wait. Returns
    what was seen: the signals sent, the leader's status, whether any group member is left, and
    which tracked descendants outside the group were signalled or are still alive."""
    grace = GRACE_S if grace is None else grace
    tracked = tracked or {}
    seen = {"signals": [], "escaped": sorted(tracked)}

    def left():
        p.poll()
        return _group_alive(p.pid) or bool(_tracked_alive(tracked))
    for sig in (15, 9):
        if not left():
            break
        try:
            os.killpg(p.pid, sig)
        except ProcessLookupError:
            pass
        for pid in _tracked_alive(tracked):
            try:
                os.kill(pid, sig)
            except (ProcessLookupError, PermissionError):
                pass
        seen["signals"].append(sig)
        t = time.monotonic()
        while time.monotonic() - t < grace:
            if not left():
                break
            time.sleep(0.05)
    try:
        p.wait(timeout=REAP_S)
    except subprocess.TimeoutExpired:
        pass
    seen["leader_returncode"] = p.poll()
    seen["group_alive"] = _group_alive(p.pid)
    seen["descendants_alive"] = _tracked_alive(tracked)
    seen["unconfirmed"] = seen["group_alive"] or bool(seen["descendants_alive"])
    return seen


def execute(argv, cwd, log, timeout, the_cap=None, min_free=None, free=None, poll_s=None,
            grace=None):
    """One command in its own process group, held to min(its limit, what is left of T1's cap)
    and to the space floor on every destination it may write. It fails closed: past a limit
    (the cap's or its own, whatever exit status the leader gives), when a member of its group
    outlives the leader, or when space falls below the floor, the group is stopped with bounded
    waits and the record's returncode is never 0 (124 stands in for a leader that exited 0).
    The cap's limit raises CapReached, the floor SpaceStop, and a group that cannot be shown
    stopped ShutdownStop, so no next command starts."""
    c = the_cap or cap()
    limit = c.timeout(timeout)                   # refuses at once when the cap is used up
    by_cap = c.remaining_s() <= timeout          # equality counts as the cap's limit
    poll_s = SPACE_POLL_S if poll_s is None else poll_s
    low = space_low(cwd, min_free, free)
    if low:
        rec = {"argv": argv, "cwd": cwd, "returncode": None, "wall_s": 0.0, "log": log,
               "limit_s": limit, "timed_out": False, "space_stop": low, "started": False}
        raise SpaceStop(json.dumps(rec))
    timed_out = False
    if os.path.exists(log):                        # an earlier log is kept, never overwritten
        os.replace(log, f"{log}.prior-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}-{os.getpid()}")
    # the absolute cutoff, checked again immediately before the launch (the space checks and
    # the log above take time); the wait below counts from the launch with this limit
    cap_left = c.remaining_s()
    if cap_left <= 0:
        raise CapReached(json.dumps({"argv": argv, "started": False, "cap_left_s": cap_left}))
    limit = min(timeout, cap_left)
    by_cap = cap_left <= timeout
    tracked = {}
    with open(log, "w") as f:
        t0 = time.time()
        p = subprocess.Popen(argv, cwd=cwd, stdout=f, stderr=subprocess.STDOUT, shell=False,
                             start_new_session=True)
        try:
            while True:
                left = limit - (time.time() - t0)
                if left <= 0:
                    timed_out = True
                    break
                try:
                    p.wait(timeout=min(poll_s, left))
                    break
                except subprocess.TimeoutExpired:
                    table = _proc_table()
                    if table is not None:
                        tracked.update(_descendants(p.pid, table))
                    low = space_low(cwd, min_free, free)
                    if low:
                        break
        except BaseException:                       # the cap's alarm, an interrupt
            stop = _stop_group(p, grace, tracked)
            if stop["unconfirmed"]:
                raise ShutdownStop(json.dumps({"argv": argv, "stop": stop}))
            raise
        stop = None
        if timed_out or low or (p.poll() is not None
                                and (_group_alive(p.pid) or _tracked_alive(tracked))):
            stop = _stop_group(p, grace, tracked)
        rc = p.poll()
    rec = {"argv": argv, "cwd": cwd, "wall_s": time.time() - t0, "log": log, "limit_s": limit,
           "own_limit_s": timeout, "cap_left_s": cap_left, "limited_by": "cap" if by_cap else "own",
           "timed_out": timed_out, "leader_returncode": rc, "started": True}
    if stop:
        rec["stop"] = stop
    if not timed_out and not low:
        low = space_low(cwd, min_free, free)        # a fast write can end between samples
        rec["space_checked_at_end"] = True
    outlived = bool(stop) and not timed_out and not low
    if outlived:
        rec["descendants_outlived_leader"] = True
    rec["descendants_seen"] = {str(k): v for k, v in sorted(tracked.items())}
    failed = timed_out or bool(low) or outlived or (stop or {}).get("unconfirmed")
    rec["returncode"] = (124 if rc in (0, None) else rc) if failed else rc
    if stop and stop["unconfirmed"]:
        raise ShutdownStop(json.dumps(rec))
    if low:
        rec["space_stop"] = low
        raise SpaceStop(json.dumps(rec))
    if timed_out and by_cap:
        rec["cap_reached"] = True
        raise CapReached(json.dumps(rec))
    return rec


# Exit codes: 0 only for an outcome that lets the next step run; 3 a stop for Peter (any
# stop, incomplete step or unknown outcome); 4 plan §6.2's fallback, a completed scientific
# result. Anything not listed fails closed as 3.
EXIT_CODES = {"camb_built": 0, "built": 0, "stage_b": 0, "patch_accepted": 0, "fallback": 4}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="t1.run")
    ap.add_argument("step", choices=("plan", "archive", "camb", "build", "stageA", "stageB"))
    ap.add_argument("--archive-name", help="archive: the new directory under ROOT, e.g. attempt-1")
    ap.add_argument("--launch-dir", help="archive: the stopped attempt's launch-output directory")
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--commit", help="the reviewed commit: the code must equal it and the tree be clean")
    ap.add_argument("--phi-c", type=float)
    ap.add_argument("--camb-path", help="the CAMB 2.0.5 build that the camb step made")
    ap.add_argument("--x-h2", type=float, help="initial x_H2 at z = 200, from the cited source")
    ap.add_argument("--step0", action="store_true",
                    help="stage A also runs step 0 of the x_H2 recompute plan (off unless given)")
    ap.add_argument("--stage-a-sha256", help="for stage B: the digest stage A printed for its record")
    a = ap.parse_args(argv)
    if a.step == "plan":
        for label, cmd in camb_commands():
            print(label, ":", " ".join(cmd))
        for label, cmd, _ in fetch_commands() + build_commands():
            print(label, ":", " ".join(cmd))
        for r in plan_runs("A"):
            print("run", r[0], r[1], f"ranks={r[2]}", r[3] or "")
        return 0
    if not a.execute:
        sys.exit("refusing to act without --execute")
    if a.step == "archive":
        return archive_attempt(a.archive_name, a.commit, launch_dir=a.launch_dir)
    import fcntl
    # the stable lock under ROOT, outside every moved directory, shared with the archive step
    # and held for the whole step, taken before anything is written
    steps = take_steps_lock()
    try:
        unfinished = unfinished_archives()
        if unfinished:
            sys.exit(f"an archive step did not complete ({', '.join(unfinished)}); "
                     "nothing starts until Peter decides")
        os.makedirs(OUT, exist_ok=True)
        lock = open(f"{OUT}/attempt.lock", "w")             # the earlier per-attempt lock, kept
        try:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                sys.exit("another T1 step holds the attempt lock; steps run one at a time")
            return _main_locked(a)
        finally:
            lock.close()
    finally:
        steps.close()


ARCHIVED_FIXED = ("t1", "opt", "src")
ARCHIVED = ARCHIVED_FIXED + ("t1-launch",)     # attempt 1's set; the launch directory is named
                                               # per attempt (--launch-dir, T1 attempt 2)


def steps_lock_path(root=None):
    """The stable lock every executing T1 step and the archive step hold: under ROOT, outside
    t1, opt, src and t1-launch, so no move takes it away (Dots' 23:18 UTC review)."""
    return os.path.join(root or os.path.dirname(OUT), "t1-steps.lock")


def take_steps_lock(root=None):
    """Takes the stable lock without blocking, or stops having written nothing else."""
    import fcntl
    p = steps_lock_path(root)
    f = open(p, "a")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        sys.exit("another T1 step or the archive step is running; steps run one at a time")
    return f


def unfinished_archives(root=None):
    """Archive records under ROOT that did not complete: after one, nothing may start on the
    assumption of a fresh root."""
    root = root or os.path.dirname(OUT)
    out = []
    try:
        names = sorted(os.listdir(root))
    except OSError:
        return out
    for n in names:
        if re.fullmatch(r"archive-attempt-[0-9]+\.json", n):
            try:
                with open(os.path.join(root, n)) as f:
                    done = json.load(f).get("completed") is True
            except (OSError, ValueError):
                done = False
            if not done:
                out.append(n)
    return out


def _other_t1_processes():
    """Other processes running the T1 runner, from /proc command lines; None if unreadable."""
    try:
        names = os.listdir("/proc")
    except OSError:
        return None
    me, out = os.getpid(), []
    for n in names:
        if not n.isdigit() or int(n) == me:
            continue
        try:
            with open(f"/proc/{n}/cmdline", "rb") as f:
                argv = f.read().decode(errors="replace").split("\0")
        except OSError:
            continue
        if is_t1_runner(argv):
            out.append(int(n))
    return out


def is_t1_runner(argv):
    """A process is a T1 runner when its own argv runs the module (`-m
    experiments.stg04_3d.t1.run`), not when it is a shell whose command string merely contains
    that text (the shell that started this very step, for instance)."""
    return any(a == "-m" and b == "experiments.stg04_3d.t1.run" for a, b in zip(argv, argv[1:]))


def archive_attempt(name, commit, root=None, others=None, lock_free=None, launch_dir="t1-launch"):
    """Moves a stopped attempt's directories (ARCHIVED) into root/<name>, one rename each on the
    same filesystem, deleting nothing (source notes §39, Dots' 23:03 UTC review item 2). Before
    any change: the reviewed commit and a clean tree; no other T1 runner process and the attempt
    lock free; every directory present, a real directory (no symlink) and no mount point, on
    root's own device; the destination absent. Each rename is os.rename, which on one filesystem
    is a rename and never a copy (across devices it fails), into a path checked absent just
    before; each completed rename is recorded at once in root/archive-<name>.json, outside the
    moved directories. Any unexpected state stops with the record as it stands; nothing is
    retried or undone. Free space on root is recorded after."""
    import fcntl
    import shutil
    root = root or ROOT
    rec_path = os.path.join(root, f"archive-{name}.json")
    rec = {"step": "archive", "name": name, "commit": commit, "moved": [], "completed": False,
           "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}

    def save():
        tmp = rec_path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(rec, f, indent=1)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, rec_path)

    def stop(why):
        rec["stopped_because"] = why
        save()
        sys.exit(f"the archive step stopped: {why}; nothing more was moved")
    if not name or not re.fullmatch(r"attempt-[0-9]+", name):
        sys.exit("--archive-name must be attempt-<n>")
    if not launch_dir or not re.fullmatch(r"t1-launch(-[a-z0-9]+)?", launch_dir):
        sys.exit("--launch-dir must be the stopped attempt's t1-launch directory")
    rec["directories"] = list(ARCHIVED_FIXED) + [launch_dir]
    steps = take_steps_lock(root)                 # before anything is written; held to the end
    held = []
    try:
        if os.path.exists(rec_path):
            sys.exit(f"{rec_path} exists: an archive under that name was already tried")
        return _archive_checked(name, root, rec_path, rec, save, stop, others, lock_free, held)
    finally:
        for f in held:
            f.close()
        steps.close()


def _archive_checked(name, root, rec_path, rec, save, stop, others, lock_free, held):
    import fcntl
    import shutil
    commit = rec["commit"]
    save()
    repo = repo_check(commit)
    rec["repo"] = repo
    if repo["problems"]:
        stop("; ".join(repo["problems"]))
    procs = (others or _other_t1_processes)()
    rec["other_t1_processes"] = procs
    if procs is None:
        stop("the process table cannot be read")
    if procs:
        stop(f"another T1 runner is running: {procs}")
    lockp = os.path.join(root, "t1", "attempt.lock")
    if lock_free is None:
        def lock_free(p):
            # the earlier per-attempt lock (the first attempt's steps took only it): taken and
            # held, never released, until the archive ends
            if not os.path.exists(p):
                return True
            f = open(p, "a")
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                f.close()
                return False
            held.append(f)
            return True
    if not lock_free(lockp):
        stop("the attempt lock is held")
    root_dev = os.stat(root).st_dev
    dest = os.path.join(root, name)
    if os.path.lexists(dest):
        stop(f"{dest} exists")
    for d in rec["directories"]:
        p = os.path.join(root, d)
        if not os.path.lexists(p):
            stop(f"{p} is missing")
        if os.path.islink(p) or not os.path.isdir(p):
            stop(f"{p} is not a real directory")
        if os.path.ismount(p) or os.lstat(p).st_dev != root_dev:
            stop(f"{p} is on another filesystem")
    os.mkdir(dest)
    if os.stat(dest).st_dev != root_dev:
        stop(f"{dest} is on another filesystem")
    rec["destination"] = dest
    save()
    for d in rec["directories"]:
        src, to = os.path.join(root, d), os.path.join(dest, d)
        if os.path.lexists(to):
            stop(f"{to} exists")
        try:
            os.rename(src, to)
        except OSError as e:
            stop(f"renaming {src}: {type(e).__name__}: {e}")
        rec["moved"].append({"from": src, "to": to,
                             "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
        save()
    rec["free_bytes_after"] = shutil.disk_usage(root).free
    rec["completed"] = True
    save()
    print(rec_path)
    return 0


def repo_check(commit, repo=REPO_ROOT, run=subprocess.run):
    """The code being run is the reviewed commit's: the working tree is clean (untracked files
    included), the commit is HEAD or an ancestor of it, and nothing under experiments/ differs
    between them (a later commit may add only notes and records outside the code)."""
    def git(*args):
        return run(["git", "-C", repo, *args], capture_output=True, text=True, timeout=60)
    out = {"commit": commit, "problems": []}
    if not commit or not re.fullmatch(r"[0-9a-f]{40}", commit):
        out["problems"].append("no --commit naming the reviewed commit in full")
        return out
    st = git("status", "--porcelain", "--untracked-files=all")
    if st.returncode != 0 or st.stdout.strip():
        out["problems"].append("the working tree is not clean")
    head = git("rev-parse", "HEAD")
    out["head"] = head.stdout.strip() if head.returncode == 0 else None
    if git("merge-base", "--is-ancestor", commit, "HEAD").returncode != 0:
        out["problems"].append("the reviewed commit is not HEAD or an ancestor of it")
    elif git("diff", "--quiet", commit, "HEAD", "--", "experiments").returncode != 0:
        out["problems"].append("the code differs from the reviewed commit")
    return out


def preflight_check(step, a):
    """Run sheet step 0 before every executed step (t1/preflight.py, source notes §38), with the
    commit and clean-tree check."""
    import tempfile
    from experiments.stg04_3d.t1 import preflight
    rec = preflight.check(step, a.camb_path, ROOT, OUT, OPT, tempfile.gettempdir())
    rec["repo"] = repo_check(a.commit)
    if rec["repo"]["problems"]:
        rec["problems"] = list(rec["problems"]) + rec["repo"]["problems"]
        rec["ok"] = False
    return rec


def camb_record_check(camb_path, commit, cap_started=None):
    """Before `build` and each stage: the CAMB build is the pinned one that the camb step made
    and recorded for this reviewed commit, and its library and tree are still those bytes."""
    problems = []
    if camb_path != CAMB_PATH:
        problems.append(f"--camb-path is not the pinned {CAMB_PATH}")
    p = f"{OUT}/record-camb.json"
    if not os.path.isfile(p):
        return problems + ["no record of the camb step"]
    rec, _ = read_json_bytes(p)
    if rec.get("completed") is not True or rec.get("outcome") != "camb_built":
        problems.append("the camb step did not complete")
    if rec.get("commit") != commit:
        problems.append("the camb step ran for another commit")
    started = cap().started if cap_started is None else cap_started
    if (rec.get("cap") or {}).get("started") != started:
        problems.append("the camb step ran under another cap, not this T1 attempt's")
    lib = os.path.join(CAMB_PATH, "camb", "camblib.so")
    now_lib = sha256(lib) if os.path.isfile(lib) else None
    now_tree = tree_sha256(CAMB_PATH) if os.path.isdir(CAMB_PATH) else None
    if not now_lib or now_lib != rec.get("camblib_sha256"):
        problems.append("camb/camblib.so is missing or not the recorded bytes")
    if not now_tree or now_tree != rec.get("camb_sha256"):
        problems.append("the CAMB tree is missing or not the recorded bytes")
    return problems


def persist(record):
    """record-<step>.json written atomically (temporary file, fsync, rename), so a stop at any
    point leaves the last complete version; returns its path and the digest of its bytes."""
    path = f"{OUT}/record-{record['step']}.json"
    data = json.dumps(record, indent=1, default=str).encode()
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
    return path, hashlib.sha256(data).hexdigest()


def _keep_prior(step):
    """An earlier record of this step is kept beside the new one, never overwritten."""
    p = f"{OUT}/record-{step}.json"
    if os.path.isfile(p):
        os.replace(p, f"{OUT}/record-{step}.prior-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}"
                      f"-{os.getpid()}.json")


def _capture(argv, own_s=300):
    """A short read-only command's whole output (a package list is never truncated)."""
    r = subprocess.run(argv, capture_output=True, text=True, timeout=cap().timeout(own_s))
    return {"argv": argv, "returncode": r.returncode, "stdout": r.stdout,
            "stderr": r.stderr[-4000:]}


def _freeze(text):
    out = {}
    for line in text.splitlines():
        if "==" in line:
            k, v = line.split("==", 1)
            out[k.strip().lower().replace("_", "-")] = v.strip()
    return out


# The MPI launch witness (source notes §39): after the rest of the preflight has passed, before
# build and each stage, two ranks of /bin/true through the same guarded path as every command
# (the cap, the space floor, group and descendant tracking, bounded shutdown). An exit 0 shows
# only that mpirun launches; it says nothing of the production rank layout.
MPI_STEPS = ("build", "stageA", "stageB")
MPI_WITNESS_S = 120.0


def mpi_witness(step, record):
    r = execute(["mpirun", "-np", "2", "/bin/true"], OUT, f"{OUT}/mpi-witness-{step}.log",
                MPI_WITNESS_S)
    record["mpi_witness"] = r
    persist(record)
    if r["returncode"] != 0:
        record["outcome"] = "preflight_failed"
        sys.exit("mpirun could not launch two ranks of /bin/true; nothing in this step starts")


def _cap_info():
    c = cap()
    return {"started": c.started, "deadline": c.deadline_s(), "cap_s": c.cap_s}


def _main_locked(a):
    record = {"step": a.step, "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "commit": a.commit, "completed": False, "outcome": "running"}
    _keep_prior(a.step)
    try:
        # bound to the cap (its start is T1's run identity) before anything else, and kept on
        # disk at once, so a stop even at entry leaves a record
        record["cap"] = _cap_info()
        record["cap_remaining_s_at_start"] = cap().remaining_s()
        persist(record)
        if record["cap_remaining_s_at_start"] <= 0:
            record["outcome"] = "cap_reached"
            raise CapReached("T1's six-hour cap is used up; nothing more starts")
        patches = cap().bounded("the patch digests", check_patch_hashes)
        record["patch_sha256"] = {os.path.basename(p): h for p, h in patches.items()}
        record["preflight"] = cap().bounded("the preflight", preflight_check, a.step, a)
        if not record["preflight"]["ok"]:
            record["outcome"] = "preflight_failed"
            with open(f"{OUT}/record-{a.step}-preflight.json", "w") as f:
                json.dump(record, f, indent=1, default=str)
            sys.exit("the preflight failed; nothing in this step starts: "
                     + "; ".join(record["preflight"]["problems"]))
        persist(record)
        if a.step in MPI_STEPS:
            mpi_witness(a.step, record)
        if a.step == "camb":
            _camb_step(a, record)
        elif a.step == "build":
            _build_step(a, record)
        else:
            _stage_step(a, record)
        if cap().remaining_s() <= 0:               # no success is published after the deadline
            record["outcome"] = "cap_reached"
            raise CapReached("T1's cap ran out before the step's record was final")
    except BaseException as e:
        if record.get("outcome") in ("running",) or record.get("outcome") in EXIT_CODES:
            record["outcome"] = ("cap_reached" if isinstance(e, CapReached) else
                                 "space_stop" if isinstance(e, SpaceStop) else
                                 "shutdown_unconfirmed" if isinstance(e, ShutdownStop) else
                                 "interrupted" if isinstance(e, KeyboardInterrupt) else "stopped")
        record["stopped_because"] = f"{type(e).__name__}: {e}"[:8000]
        record["completed"] = False
        record["stopped_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        persist(record)
        raise
    record["completed"] = True
    path, digest = persist(record)
    print(path, digest)
    print("outcome:", record["outcome"])
    if a.step == "stageA":
        rule = ((record.get("judged") or {}).get("mixing_leakage") or {}).get("phi_c") or {}
        print("phi_c:", rule.get("chosen"))
    return EXIT_CODES.get(record["outcome"], 3)


def _camb_step(a, record):
    python = sys.executable
    record["locks"] = {os.path.basename(p): sha256(p) for p in
                       (os.path.join(REPO_ROOT, "experiments", "stg04_3d", "venv",
                                     "requirements-yixin.lock"), CAMB_BUILD_LOCK)}
    if os.path.exists(CAMB_ROOT):
        sys.exit(f"{CAMB_ROOT} exists; the CAMB step builds only into a new directory")
    import importlib.metadata
    try:
        have = importlib.metadata.version("setuptools")
    except importlib.metadata.PackageNotFoundError:
        have = None
    record["setuptools_before"] = have
    if have not in (None, CAMB_SETUPTOOLS):
        sys.exit(f"setuptools {have} is already in the venv; the CAMB step installs only "
                 f"{CAMB_SETUPTOOLS}, and changes nothing")
    if os.path.commonpath([os.path.realpath(OPT), os.path.realpath(ROOT)]) != os.path.realpath(ROOT):
        sys.exit("the build directory is outside the approved root")
    os.makedirs(OPT, exist_ok=True)
    record["venv_before"] = _capture([python, "-m", "pip", "freeze", "--all"])
    if record["venv_before"]["returncode"] != 0 or not _freeze(record["venv_before"]["stdout"]):
        sys.exit("the venv's package list could not be read before the CAMB step; nothing changed")
    record["commands"] = []
    start = time.time()
    for label, cmd in camb_commands(python):
        left = CAMB_BUILD_S - (time.time() - start)          # one bound for both commands
        if left <= 0:
            record["outcome"] = "camb_failed"
            sys.exit("the CAMB step's 30 minutes are used up")
        r = execute(cmd, REPO_ROOT, f"{OUT}/camb-{len(record['commands'])}.log", left)
        r["label"] = label
        record["commands"].append(r)
        persist(record)
        if r["returncode"] != 0:
            break
    record["venv_after"] = _capture([python, "-m", "pip", "freeze", "--all"])
    record["pip_check"] = _capture([python, "-m", "pip", "check"])
    v = _capture([python, "-c", "import importlib.metadata as m; print(m.version('setuptools'))"])
    record["setuptools_after"] = v["stdout"].strip() if v["returncode"] == 0 else None
    lib = os.path.join(CAMB_PATH, "camb", "camblib.so")
    record["camb_path"] = CAMB_PATH
    record["camblib_sha256"] = cap().bounded("the CAMB library digest", lambda: sha256(lib)
                                             if os.path.isfile(lib) else None)
    record["camb_sha256"] = cap().bounded("the CAMB tree digest", lambda: tree_sha256(CAMB_PATH)
                                          if os.path.isdir(CAMB_PATH) else None)
    bad = [r["label"] for r in record["commands"] if r["returncode"] != 0]
    before, after = _freeze(record["venv_before"]["stdout"]), _freeze(record["venv_after"]["stdout"])
    if record["venv_after"]["returncode"] != 0 or not after:
        bad.append("the venv's package list could not be read after the CAMB step")
    changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    record["venv_changed"] = changed
    if changed not in ([], ["setuptools"]) or after.get("setuptools") != CAMB_SETUPTOOLS:
        bad.append(f"the venv changed beyond setuptools {CAMB_SETUPTOOLS}: {changed}")
    if len(record["commands"]) < 2:
        bad.append("not every command ran")
    if record["setuptools_after"] != CAMB_SETUPTOOLS:
        bad.append(f"setuptools is {record['setuptools_after']}")
    if record["pip_check"]["returncode"] != 0:
        bad.append("pip check failed")
    if record["camblib_sha256"] is None or record["camb_sha256"] is None:
        bad.append("no camb/camblib.so or no tree digest")
    if bad:
        record["outcome"] = "camb_failed"
        sys.exit(f"the CAMB build failed ({'; '.join(bad)}); nothing more runs")
    record["outcome"] = "camb_built"


def grackle_found(build_tree, prefix=None):
    """After an Enzo configure: the Grackle that Enzo's FindGrackle.cmake found is T1's own,
    the static library and headers installed under OPT/grackle, never another one on the
    system's paths. Returns the problems (empty when it is)."""
    prefix = prefix or f"{OPT}/grackle"
    want = {"GRACKLE_LIBRARY": f"{prefix}/lib/libgrackle.a",
            "GRACKLE_INCLUDE_DIR": f"{prefix}/include"}
    p = os.path.join(build_tree, "CMakeCache.txt")
    if not os.path.isfile(p):
        return [f"no CMakeCache.txt in {build_tree}"]
    seen = {}
    with open(p) as f:
        for line in f:
            for k in want:
                if line.startswith(k + ":"):
                    seen[k] = line.split("=", 1)[1].strip()
    return [f"{k} is {seen.get(k)}, not {v}" for k, v in want.items()
            if os.path.normpath(seen.get(k) or "") != os.path.normpath(v)]


def _build_step(a, record):
    retire_attempt()
    inputs = cap().bounded("the input digests", input_identity, a)
    if inputs["x_h2"] is None or inputs["camb_sha256"] is None:
        record["outcome"] = "build_failed"
        sys.exit("the build step needs --x-h2 and --camb-path naming the CAMB build; "
                 "no attempt manifest is written")
    why = cap().bounded("the CAMB record check", camb_record_check, a.camb_path, a.commit)
    if why:
        record["outcome"] = "build_failed"
        sys.exit("the CAMB build is not the recorded one: " + "; ".join(why))
    record["inputs"] = inputs
    record["commands"] = []
    for label, cmd, cwd in fetch_commands():
        r = execute(cmd, cwd, f"{OUT}/fetch-{label.replace(' ', '_')}.log", 3600)  # within the cap
        r["label"] = label
        record["commands"].append(r)
        persist(record)
        if r["returncode"] != 0:
            record["outcome"] = "build_failed"
            sys.exit(f"fetch failed: {label}")
    record["sources"] = cap().bounded("the source check", verify_sources)
    if not all(v["ok"] for v in record["sources"].values()):
        record["outcome"] = "build_failed"
        sys.exit("a source does not match source notes §1; nothing is built")
    persist(record)
    failed = None
    for label, cmd, cwd in build_commands():
        r = execute(cmd, cwd, f"{OUT}/build-{label.replace(' ', '_')}.log", 3 * 3600)
        r["label"] = label
        if r["returncode"] == 0 and label.startswith("enzo ") and label.endswith(" configure"):
            build = label.split()[1]
            r["grackle_found"] = grackle_found(f"{OPT}/build/enzo-{build}")
            if r["grackle_found"]:
                r["returncode_configure"] = r["returncode"]
                r["returncode"] = 1                 # another Grackle, or none: a build stop
        record["commands"].append(r)
        persist(record)
        if r["returncode"] != 0:
            failed = label
            break
    record["binaries"] = cap().bounded("the binary digests", lambda: {
        b: sha256(enzo_binary(b)) for b in ENZO_BUILDS if os.path.exists(enzo_binary(b))})
    missing = [b for b in ENZO_BUILDS if b not in record["binaries"]]
    if not os.path.exists(MUSIC_BINARY):
        missing.append("music")
    if not os.path.exists(ONEZONE_BINARY):
        missing.append("onezone")
    if not failed and not missing:
        record["diag_only"] = cap().bounded("the diagnostic-name check", diag_only_check, ENZO_BUILDS)
        if not record["diag_only"]["ok"]:
            failed = "diagnostic-only names in the binaries: " + "; ".join(record["diag_only"]["problems"])
    if failed or missing:
        record["failed"] = {"command": failed, "missing_binaries": missing}
        record["outcome"] = "build_failed"
        sys.exit(f"the build failed ({failed or 'missing ' + ', '.join(missing)}); "
                 "no attempt manifest is written and nothing more runs")
    from experiments.stg04_3d.t1 import stages
    bind = cap().bounded("the binding", stages.binding)
    if cap().remaining_s() <= 0:
        raise CapReached("T1's cap ran out before the attempt manifest")
    record["attempt"], record["attempt_sha256"] = cap().bounded(
        "the attempt manifest", write_attempt, bind, inputs)
    record["outcome"] = "built"


def _stage_step(a, record):
    if a.step == "stageB" and a.phi_c is None:
        sys.exit("stage B needs --phi-c, frozen from stage A's leakage table")
    from experiments.stg04_3d.t1 import stages
    manifest, manifest_sha = read_attempt()
    if cap().bounded("the binding", stages.binding) != manifest["binding"]:
        sys.exit("the patches, binaries or commit differ from the attempt manifest")
    inputs = cap().bounded("the input digests", input_identity, a)
    if inputs != manifest.get("inputs"):
        sys.exit("the seed, the CAMB path or the CAMB build's files differ from the attempt "
                 "manifest")
    why = cap().bounded("the CAMB record check", camb_record_check, a.camb_path, a.commit)
    if why:
        sys.exit("the CAMB build is not the recorded one: " + "; ".join(why))
    record.update(attempt_id=manifest["attempt_id"], attempt_sha256=manifest_sha, inputs=inputs)
    a.attempt = (manifest, manifest_sha)

    def progress(partial):
        record["partial"] = partial
        persist(record)
        low = space_low()                           # in-process writes between parts
        if low:
            raise SpaceStop(json.dumps({"space_stop": low}))
    result = stages.run_stage(a.step[-1], a, execute, OUT, progress)
    record.pop("partial", None)
    record.update(result)
    record["outcome"] = ((result.get("gates") or {}).get("outcome") if a.step == "stageA"
                         else result.get("outcome")) or "stop_for_peter"
    if record["outcome"] not in ("stage_b", "patch_accepted", "fallback", "stop_for_peter"):
        record["outcome"] = "stop_for_peter"        # an unexpected outcome fails closed


if __name__ == "__main__":
    sys.exit(main())
