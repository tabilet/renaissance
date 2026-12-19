"""The T1 runner (run sheet t1.md): builds, then each test problem from `t1/problems.py`, its
outputs read by `t1/collect.py` and judged through `t1/evaluate.py`, and a record per step.

Written here, not run. On yixin it runs only after Peter approves T1 from its run sheet. Every
command is a fixed argument list run without a shell; without --execute it only prints the
plan. Paths are the run sheet's. Stage A (builds, floor tests 1 to 7, the tracer, IC and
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
PATCH_SHA256 = "af9793dce8f551803b3026e295644aceadafd1047cb0a0ef530b09a2b8ca8013"
DIAG_SHA256 = "bd1c4e12a057064064c3c8c96da24492b116888bc28c362a779897a8da509418"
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


MUSIC_BINARY = f"{OPT}/build/music/MUSIC"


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
        cmds += [(f"enzo {build} configure", ["cmake", "-S", src, "-B", f"{OPT}/build/enzo-{build}",
                                               *g.cmake_args(g.BUILD_CMAKE)], None),
                 (f"enzo {build} build", ["cmake", "--build", f"{OPT}/build/enzo-{build}", "-j", JOBS],
                  None)]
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
    got = {PATCH: sha256(PATCH), DIAG_PATCH: sha256(DIAG_PATCH)}
    want = {PATCH: PATCH_SHA256, DIAG_PATCH: DIAG_SHA256}
    bad = {p: got[p] for p in got if got[p] != want[p]}
    if bad:
        raise SystemExit(f"patch hashes differ from the run sheet: {bad}")
    return got


def run_dir(problem, build, ranks, tag=""):
    return f"{OUT}/runs/{problem}/{build}-r{ranks}{tag}"


def run_commands(problem, build, ranks, param_name="t1.enzo", restart_from=None):
    """The command for one Enzo run: mpirun on the named ranks, the build's binary, the
    parameter file (or -r and the dump to restart from), in the run's own directory."""
    exe = enzo_binary(build)
    args = ["-r", restart_from] if restart_from else [param_name]
    return ["mpirun", "-np", str(ranks), exe, *args]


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
                if name in ("restart", "tracer_restart"):
                    half = {"StopTime": "1.0"} if name == "restart" else {"CosmologyFinalRedshift": "5"}
                    runs.append((name, build, r, "-half", problems.enzo_params(name, build, stop=half, **kw),
                                 None))
                    runs.append((name, build, r, "-resumed", None, "half"))
    return runs


def pulse_window(stage_a_record, steps=3):
    """[t_f, t_f + steps dt): from floor test 1's first dump with raised cells and the mean step
    between it and the dump before (CycleSkipDataDump cycles apart)."""
    f = stage_a_record["floor_acts"]
    dumps = f["dumps"]
    if not f.get("verdict") or not dumps:
        raise ValueError("stage B needs a passing floor test 1")
    first = min(dumps, key=lambda d: d["time"])
    prev = stage_a_record["floor_acts_dump_before"]
    dt = (first["time"] - prev["time"]) / (first["cycle"] - prev["cycle"])
    if not dt > 0:
        raise ValueError("no positive step before the floor's first action")
    return first["time"], first["time"] + steps * dt


def execute(argv, cwd, log, timeout):
    with open(log, "w") as f:
        t0 = time.time()
        p = subprocess.run(argv, cwd=cwd, stdout=f, stderr=subprocess.STDOUT, timeout=timeout,
                           shell=False)
    return {"argv": argv, "cwd": cwd, "returncode": p.returncode, "wall_s": time.time() - t0,
            "log": log}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="t1.run")
    ap.add_argument("step", choices=("plan", "build", "stageA", "stageB"))
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--phi-c", type=float)
    ap.add_argument("--camb-path", help="the M07 CAMB 2.0.5 build, for ic_64")
    ap.add_argument("--x-h2", type=float, help="initial x_H2 at z = 200, from the cited source")
    a = ap.parse_args(argv)
    if a.step == "plan":
        for label, cmd, _ in fetch_commands() + build_commands():
            print(label, ":", " ".join(cmd))
        for r in plan_runs("A"):
            print("run", r[0], r[1], f"ranks={r[2]}", r[3] or "")
        return 0
    if not a.execute:
        sys.exit("refusing to act without --execute")
    check_patch_hashes()
    os.makedirs(OUT, exist_ok=True)
    record = {"step": a.step, "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    if a.step == "build":
        record["commands"] = []
        for label, cmd, cwd in fetch_commands():
            r = execute(cmd, cwd, f"{OUT}/fetch-{label.replace(' ', '_')}.log", 3600)
            r["label"] = label
            record["commands"].append(r)
            if r["returncode"] != 0:
                sys.exit(f"fetch failed: {label}")
        record["sources"] = verify_sources()
        if not all(v["ok"] for v in record["sources"].values()):
            with open(f"{OUT}/record-build.json", "w") as f:
                json.dump(record, f, indent=1)
            sys.exit("a source does not match source notes §1; nothing is built")
        for label, cmd, cwd in build_commands():
            r = execute(cmd, cwd, f"{OUT}/build-{label.replace(' ', '_')}.log", 3 * 3600)
            r["label"] = label
            record["commands"].append(r)
            if r["returncode"] != 0:
                break
        record["binaries"] = {b: sha256(enzo_binary(b)) for b in ENZO_BUILDS
                              if os.path.exists(enzo_binary(b))}
    else:
        if a.step == "stageB" and a.phi_c is None:
            sys.exit("stage B needs --phi-c, frozen from stage A's leakage table")
        from experiments.stg04_3d.t1 import stages
        record.update(stages.run_stage(a.step[-1], a, execute, OUT))
    path = f"{OUT}/record-{a.step}.json"
    with open(path, "w") as f:
        json.dump(record, f, indent=1, default=str)
    print(path, sha256(path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
