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
PATCH_SHA256 = "16c606c188b1b53f672ff940198f13390e4c58240272c55f4f5cc0572e73154f"
DIAG_SHA256 = "ede3fe2b04ac04a5961ed3dcd98f2a8f9465e8d469d1b34a170bc934afe33e38"
JOBS = "8"

ENZO_BUILDS = {"patched": (PATCH,), "unpatched": (), "diag": (PATCH, DIAG_PATCH)}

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
    return f"{OPT}/build/enzo-{build}/src/enzo/enzo"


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
    cmds += [("onezone configure", ["cmake", "-S", ONEZONE_SRC, "-B", f"{OPT}/build/onezone",
                                    "-DCMAKE_BUILD_TYPE=Release",
                                    f"-DGrackle_DIR={g.BUILD_CMAKE['Grackle_DIR']}"], None),
             ("onezone build", ["cmake", "--build", f"{OPT}/build/onezone"], None)]
    return cmds


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def check_patch_hashes():
    got = {PATCH: sha256(PATCH), DIAG_PATCH: sha256(DIAG_PATCH)}
    want = {PATCH: PATCH_SHA256, DIAG_PATCH: DIAG_SHA256}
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
        """In-process work (CAMB, the judging) held to what is left of the cap: a real-time
        alarm raises CapReached in it when the cap runs out (Dots ebd2125 item 3)."""
        import signal
        left = self.timeout(float("inf"))

        def stop(signum, frame):
            raise CapReached(f"T1's cap ran out during {what}")
        old = signal.signal(signal.SIGALRM, stop)
        signal.setitimer(signal.ITIMER_REAL, max(left, 1e-3))
        try:
            return fn(*args, **kw)
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, old)


_CAP = None


def cap():
    global _CAP
    if _CAP is None:
        _CAP = Cap(f"{OUT}/cap.json")
    return _CAP


# Space kept free during every command (source notes §38, Dots' 20:23 UTC review item 4): a
# command does not start, and a running one is stopped, when the filesystem it writes has less
# free than this. It preserves room for the records and for the other users of the volume.
MIN_FREE_BYTES = 2_000_000_000
SPACE_POLL_S = 5.0
GRACE_S = 60.0           # after a cutoff: SIGTERM, up to GRACE_S, then SIGKILL, up to GRACE_S


def _free_at(path):
    import shutil
    p = path or OUT
    while p and not os.path.exists(p):
        p = os.path.dirname(p)
    return shutil.disk_usage(p or "/").free


class SpaceStop(SystemExit):
    pass


def execute(argv, cwd, log, timeout, the_cap=None, min_free=None, free=None, poll_s=None):
    """One command in its own process group, held to min(its limit, what is left of T1's cap)
    and to the space floor: it does not start with less than min_free free on any filesystem it
    may write (its cwd, OUT and OPT), and it is stopped if free space there falls below min_free
    while it runs, checked every poll_s. Past
    a limit the group gets SIGTERM, then SIGKILL after GRACE_S; the record says timed_out (and
    cap_reached when the cap was the limit) or space_stop."""
    c = the_cap or cap()
    limit = c.timeout(timeout)
    min_free = MIN_FREE_BYTES if min_free is None else min_free
    free = free or _free_at
    poll_s = SPACE_POLL_S if poll_s is None else poll_s
    watched = sorted({cwd or OUT, OUT, OPT})        # where it runs, the records and the builds

    def low():
        return min(free(w) for w in watched)
    if low() < min_free:
        rec = {"argv": argv, "cwd": cwd, "returncode": None, "wall_s": 0.0, "log": log,
               "limit_s": limit, "timed_out": False, "space_stop": True,
               "free_bytes": low(), "min_free_bytes": min_free, "watched": watched}
        raise SpaceStop(json.dumps(rec))
    space_stop = False
    with open(log, "w") as f:
        t0 = time.time()
        p = subprocess.Popen(argv, cwd=cwd, stdout=f, stderr=subprocess.STDOUT, shell=False,
                             start_new_session=True)
        timed_out = False
        try:
            while True:
                left = limit - (time.time() - t0)
                if left <= 0:
                    raise subprocess.TimeoutExpired(argv, limit)
                try:
                    rc = p.wait(timeout=min(poll_s, left))
                    break
                except subprocess.TimeoutExpired:
                    if low() < min_free:
                        space_stop = True
                        raise
        except BaseException as e:                 # the limit, the space floor or the cap's alarm
            timed_out = not space_stop
            for sig in (15, 9):
                try:
                    os.killpg(p.pid, sig)
                    p.wait(timeout=GRACE_S)
                    break
                except subprocess.TimeoutExpired:
                    continue
                except ProcessLookupError:
                    break
            rc = p.wait()
            if not isinstance(e, subprocess.TimeoutExpired):
                raise                              # its group is stopped first
    rec = {"argv": argv, "cwd": cwd, "returncode": rc, "wall_s": time.time() - t0, "log": log,
           "limit_s": limit, "timed_out": timed_out}
    if space_stop:
        rec.update(space_stop=True, free_bytes=low(), min_free_bytes=min_free, watched=watched)
        raise SpaceStop(json.dumps(rec))
    if timed_out and limit < timeout:
        rec["cap_reached"] = True
        raise CapReached(json.dumps(rec))
    return rec


EXIT_CODES = {"stage_b": 0, "patch_accepted": 0, "stop_for_peter": 3, "fallback": 4}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="t1.run")
    ap.add_argument("step", choices=("plan", "camb", "build", "stageA", "stageB"))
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
    patches = check_patch_hashes()
    os.makedirs(OUT, exist_ok=True)
    import fcntl
    lock = open(f"{OUT}/attempt.lock", "w")                 # one T1 step at a time
    try:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            sys.exit("another T1 step holds the attempt lock; steps run one at a time")
        return _main_locked(a, patches)
    finally:
        lock.close()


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


def camb_record_check(camb_path, commit):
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
    r = subprocess.run(argv, capture_output=True, text=True, timeout=cap().timeout(own_s))
    return {"argv": argv, "returncode": r.returncode, "stdout": r.stdout[-20000:],
            "stderr": r.stderr[-4000:]}


def _main_locked(a, patches):
    record = {"step": a.step, "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "cap_remaining_s_at_start": cap().remaining_s(), "commit": a.commit,
              "patch_sha256": {os.path.basename(p): h for p, h in patches.items()},
              "completed": False, "outcome": "running"}
    if record["cap_remaining_s_at_start"] <= 0:
        sys.exit("T1's six-hour cap is used up; nothing more starts")
    _keep_prior(a.step)
    try:
        persist(record)
        record["preflight"] = cap().bounded("the preflight", preflight_check, a.step, a)
        if not record["preflight"]["ok"]:
            record["outcome"] = "preflight_failed"
            with open(f"{OUT}/record-{a.step}-preflight.json", "w") as f:
                json.dump(record, f, indent=1, default=str)
            sys.exit("the preflight failed; nothing in this step starts: "
                     + "; ".join(record["preflight"]["problems"]))
        persist(record)
        if a.step == "camb":
            _camb_step(a, record)
        elif a.step == "build":
            _build_step(a, record)
        else:
            _stage_step(a, record)
    except BaseException as e:
        if record.get("outcome") == "running":
            record["outcome"] = ("cap_reached" if isinstance(e, CapReached) else
                                 "space_stop" if isinstance(e, SpaceStop) else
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
    return EXIT_CODES.get(record["outcome"], 0) if a.step.startswith("stage") else 0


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
    record["camblib_sha256"] = sha256(lib) if os.path.isfile(lib) else None
    record["camb_sha256"] = tree_sha256(CAMB_PATH) if os.path.isdir(CAMB_PATH) else None
    bad = [r["label"] for r in record["commands"] if r["returncode"] != 0]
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


def _build_step(a, record):
    retire_attempt()
    inputs = input_identity(a)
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
        record["commands"].append(r)
        persist(record)
        if r["returncode"] != 0:
            failed = label
            break
    record["binaries"] = {b: sha256(enzo_binary(b)) for b in ENZO_BUILDS
                          if os.path.exists(enzo_binary(b))}
    missing = [b for b in ENZO_BUILDS if b not in record["binaries"]]
    if not os.path.exists(MUSIC_BINARY):
        missing.append("music")
    if not os.path.exists(ONEZONE_BINARY):
        missing.append("onezone")
    if not failed and not missing:
        record["diag_only"] = diag_only_check(ENZO_BUILDS)
        if not record["diag_only"]["ok"]:
            failed = "diagnostic-only names in the binaries: " + "; ".join(record["diag_only"]["problems"])
    if failed or missing:
        record["failed"] = {"command": failed, "missing_binaries": missing}
        record["outcome"] = "build_failed"
        sys.exit(f"the build failed ({failed or 'missing ' + ', '.join(missing)}); "
                 "no attempt manifest is written and nothing more runs")
    from experiments.stg04_3d.t1 import stages
    record["attempt"], record["attempt_sha256"] = cap().bounded(
        "the attempt manifest", write_attempt, stages.binding(), inputs)
    record["outcome"] = "built"


def _stage_step(a, record):
    if a.step == "stageB" and a.phi_c is None:
        sys.exit("stage B needs --phi-c, frozen from stage A's leakage table")
    from experiments.stg04_3d.t1 import stages
    manifest, manifest_sha = read_attempt()
    if stages.binding() != manifest["binding"]:
        sys.exit("the patches, binaries or commit differ from the attempt manifest")
    inputs = input_identity(a)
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
    result = stages.run_stage(a.step[-1], a, execute, OUT, progress)
    record.pop("partial", None)
    record.update(result)
    record["outcome"] = ((result.get("gates") or {}).get("outcome") if a.step == "stageA"
                         else result.get("outcome")) or "stop_for_peter"


if __name__ == "__main__":
    sys.exit(main())
