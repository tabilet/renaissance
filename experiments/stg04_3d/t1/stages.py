"""T1's two stages as `t1/run.py` executes them: write each problem's parameter file in a fresh
directory, run Enzo, read its dumps and judge them (run sheet t1.md step 4).

Stage A: floor tests 1 to 7 and the diagnostic build's equivalence check, the tracer known-flow
tests, IC check (c) on MUSIC's 64^3 ICs, and the streaming decay test. It records the leakage
table that phi_c is frozen from and the pulse window for stage B. Stage B: floor tests 8 and 9
at the frozen phi_c, and the patch decision (`judge.patch_accepted`).

A failure to run is recorded as the test's failure with its log; nothing is retried. Written
here, run only on yixin after Peter approves T1."""
import json
import math
import os
import time
import shutil
import sys

import numpy as np

from experiments.stg04_3d.t1 import collect, evaluate, judge, problems
from experiments.stg04_3d.t1 import run as runmod

COLLAPSE = {"gamma": 1.6667, "G": 1.39698e-3, "K": 16.0, "max_level": 8}
RUN_TIMEOUT_S = 2 * 3600


def set_param(path, key, value):
    """Sets one key in an Enzo parameter file (a restart dump's), keeping every other line."""
    with open(path) as f:
        lines = f.readlines()
    done = False
    for n, line in enumerate(lines):
        if line.split("=", 1)[0].strip() == key:
            lines[n] = f"{key:<32} = {value}\n"
            done = True
    if not done:
        lines.append(f"{key:<32} = {value}\n")
    with open(path, "w") as f:
        f.writelines(lines)


def _fresh(d):
    if os.path.exists(d):
        raise SystemExit(f"{d} exists: each T1 run gets a fresh directory")
    os.makedirs(d)
    return d


def verify_camb_origin(mod, camb_path, maps_path="/proc/self/maps"):
    """The CAMB that was imported is the frozen build: its package file lies inside the frozen
    directory (resolved, no symlinked layout), and every native library of CAMB's that the
    process has mapped (Linux's /proc/self/maps, any mapped file whose name holds "camb") lies
    there too, with at least one. Returns the resolved files, or raises SystemExit."""
    root = os.path.realpath(camb_path)
    f = os.path.realpath(getattr(mod, "__file__", "") or "")
    if not f.startswith(root + os.sep):
        raise SystemExit(f"the imported CAMB is {f or 'unknown'}, not inside {root}")
    try:
        with open(maps_path) as m:
            libs = sorted({line.split(None, 5)[5].strip() for line in m
                           if len(line.split(None, 5)) == 6 and "camb" in
                           os.path.basename(line.split(None, 5)[5]).lower()})
    except OSError as e:
        raise SystemExit(f"cannot read the mapped libraries: {e}")
    libs = [os.path.realpath(x) for x in libs]
    if not libs:
        raise SystemExit("no CAMB native library is loaded")
    outside = [x for x in libs if not x.startswith(root + os.sep)]
    if outside:
        raise SystemExit(f"CAMB's native library {outside[0]} is not inside {root}")
    return {"package": f, "libraries": libs}


def import_camb(camb_path, maps_path="/proc/self/maps"):
    """Import CAMB from the frozen build directory only. A CAMB imported earlier from anywhere
    else, a directory with no importable CAMB (so that another copy on the path is found), or a
    native library from elsewhere stops the stage."""
    import importlib
    if not camb_path or runmod.tree_sha256(camb_path) is None:
        raise SystemExit(f"{camb_path} is not a usable CAMB build directory")
    if "camb" in sys.modules:
        verify_camb_origin(sys.modules["camb"], camb_path, maps_path)
        return sys.modules["camb"]
    sys.path.insert(0, camb_path)
    mod = importlib.import_module("camb")
    verify_camb_origin(mod, camb_path, maps_path)
    return mod


def camb_witness(mod, args, maps_path="/proc/self/maps"):
    """The live record of the CAMB this process uses, read after the import: the build
    directory as resolved, the package file, each mapped CAMB native library with its SHA-256,
    and the directory's tree digest, which must equal the one in this attempt's manifest
    (args.attempt), or the stage stops (Dots' note in the review of the attempt manifest). The
    mapped libraries must include CAMB's camblib.so, the pinned Linux layout's library; any
    other layout stops here until it is checked."""
    att = getattr(args, "attempt", None)
    manifest = att[0] if isinstance(att, tuple) and isinstance(att[0], dict) else {}
    expected = (manifest.get("inputs") or {}).get("camb_sha256")
    origin = verify_camb_origin(mod, args.camb_path, maps_path)
    digest = runmod.tree_sha256(args.camb_path)
    w = {"path": os.path.realpath(args.camb_path), "package": origin["package"],
         "libraries": [{"path": p, "sha256": runmod.sha256(p)} for p in origin["libraries"]],
         "tree_sha256": digest, "manifest_tree_sha256": expected}
    if not any(os.path.basename(x["path"]) == "camblib.so" for x in w["libraries"]):
        raise SystemExit("no camblib.so is mapped: not the pinned CAMB layout")
    if expected is None:
        raise SystemExit("no attempt manifest names the CAMB build's digest")
    if digest != expected:
        raise SystemExit(f"the CAMB build's files changed since the attempt manifest "
                         f"({digest} != {expected})")
    return w


def onezone_runs(args, out):
    """Grackle's table-free cooling check (HS-17) and step 0 of the x_H2 recompute plan, with
    the one-zone driver T1 built, on CAMB's recombination history (the frozen CAMB build, as
    import_camb checks it). The check reads the parameters Grackle printed on Enzo's root in
    the ic_64 run's log. Step 0 never stops T1: its failures report it as not measured."""
    from experiments.stg04_3d.inputs import h2_history as h2
    from experiments.stg04_3d.t1 import onezone
    wd = _fresh(f"{out}/onezone")
    try:
        camb = import_camb(args.camb_path)
        witness = camb_witness(camb, args)
        hist = runmod.cap().bounded("CAMB's recombination history", h2.camb_history, camb)
    except (Exception, SystemExit) as e:
        why = f"no CAMB history: {type(e).__name__}: {e}"
        return {"verdict": False, "why": why}, {"measured": False, "why": why,
                                                "requested": getattr(args, "step0", False) is True}
    enzo_log = os.path.join(runmod.run_dir("ic_64", "patched", 8, ""), "enzo.log")
    check = runmod.cap().bounded("Grackle's table-free check", onezone.run_grackle_check,
                                 f"{wd}/check", runmod.execute, runmod.ONEZONE_BINARY, hist, enzo_log)
    # step 0 runs only when this invocation asks for it (--step0); otherwise an explicit skip
    # (Dots' 19:00 UTC review of 182edc8, item 3: the design approval is not a run approval)
    step0 = runmod.cap().bounded("x_H2 step 0", onezone.step0, hist, f"{wd}/step0",
                                 runmod.execute, runmod.ONEZONE_BINARY, enzo_log,
                                 getattr(args, "step0", False) is True)
    return dict(check, camb=witness), dict(step0, camb=witness)


def ic_inputs(d, args):
    """CAMB's table and gas state, MUSIC's ICs and the streaming boost, in directory d."""
    from experiments.stg04_3d.inputs import ic_pipeline as icp
    if not args.camb_path or args.x_h2 is None:
        raise SystemExit("ic_64 needs --camb-path (the M07 CAMB 2.0.5 build) and --x-h2")
    camb = import_camb(args.camb_path)
    witness = camb_witness(camb, args)
    import h5py
    cfg = problems.ic64_config()
    out = runmod.cap().bounded("CAMB", icp.camb_outputs, camb, z=cfg.z_init)
    icp.write_camb_table(f"{d}/camb_z200.dat", out["table"])
    with open(f"{d}/music.conf", "w") as f:
        f.write(icp.music_config(cfg, f"{d}/camb_z200.dat", out["sigma8"], f"{d}/ics"))
    rec = {"camb_origin": witness,
           "camb": {k: v for k, v in out.items() if k not in ("table", "check_a")},
           "music": runmod.execute([runmod.MUSIC_BINARY, f"{d}/music.conf"], d, f"{d}/music.log",
                                   RUN_TIMEOUT_S)}
    if rec["music"]["returncode"] != 0:
        return rec, None
    # IC checks (a) and (b) on the ICs as MUSIC wrote them, before the boost changes the gas's
    # x-velocity file (Peter, 2026-12-20 09:59 UTC: "Write the checks")
    rec["checks"] = runmod.cap().bounded("IC checks (a) and (b)", ic_checks, d, out, cfg, h5py)
    rec["boost"] = icp.apply_boost(h5py, f"{d}/ics/GridVelocities_x", icp.boost_code_units(cfg))
    gas = {"T": out["T_gas"], "x_e": out["x_e"], "x_h2": float(args.x_h2)}
    rec["gas_state"] = gas
    return rec, gas


IC_FIELDS = ("GridDensity",) + tuple(f"{b}_{a}" for b in ("GridVelocities", "ParticleVelocities",
                                                         "ParticleDisplacements") for a in "xyz")


def read_ic_fields(h5py, ics_dir, names=IC_FIELDS):
    """MUSIC's Enzo IC files, one dataset each named as its file (output_enzo.cc:223-234), and
    each dataset's stored type (MUSIC built in double precision writes 8-byte floats)."""
    out, kinds = {}, {}
    for n in names:
        with h5py.File(os.path.join(ics_dir, n), "r") as f:
            ds = f[n]
            kinds[n] = str(getattr(ds, "dtype", "unknown"))
            out[n] = np.asarray(ds[...], float)
    return out, kinds


def _guarded(fn):
    try:
        return fn()
    except Exception as e:
        return {"verdict": False, "why": f"could not check: {type(e).__name__}: {e}"}


def _ic_b(mc, icp, d, noise_name, table, h5py, linear):
    """Check (b) on one MUSIC run's directory: its log against the configuration written, pnorm
    and vfact against the declared cosmology, the stored precision, and every field."""
    with open(f"{d}/music.conf") as f:
        conf = f.read()
    log = mc.read_music_log(f"{d}/music.conf_log.txt")
    decl = mc.declared_config(conf)
    fields, kinds = read_ic_fields(h5py, f"{d}/ics")
    rec = {"declared": mc.check_declared(log, conf),
           "normalization": mc.check_normalization(table, log, conf),
           "precision": {"verdict": all(k in ("float64", ">f8", "<f8") for k in kinds.values()),
                         "kinds": kinds},
           "fields": mc.check_b(icp.read_wnoise(f"{d}/{noise_name}"), table, log, fields,
                                linear=linear, declared={"Omega_m": decl["cosmology/Omega_m"],
                                                         "Omega_b": decl["cosmology/Omega_b"]})}
    rec["verdict"] = all(v["verdict"] for v in rec.values())
    return rec, fields


def ic_checks(d, out, cfg, h5py, execute=None):
    """IC check (a) on the written CAMB table, and IC check (b) on two MUSIC runs of the same box
    and seed: the run's own (2LPT) ICs, every field against MUSIC's 2LPT branch replicated, and a
    second run with use_2LPT = no in d/linear, every field against the 1LPT branch, its white
    noise byte-identical to the run's. Each run's log must show the configuration written, its
    pnorm and vfact must agree with the declared cosmology, and its files must be 8-byte floats.
    The 2LPT term (the run's fields minus the linear run's) is reported. Displacements stand for
    the dark matter: MUSIC's Enzo output stores no dark matter density (write_dm_density writes
    the masks and parameters), so the CDM field checked is the displacement derived from the
    CDM density. A check that cannot be made is a failure with its reason."""
    from experiments.stg04_3d.inputs import ic_pipeline as icp
    from experiments.stg04_3d.inputs import music_check as mc
    execute = execute or runmod.execute
    h = icp.clock.PLAN.H0 / 100.0
    res = {}
    ca = out.get("check_a") or {}
    res["a"] = _guarded(lambda: mc.check_a(f"{d}/camb_z200.dat", h, ca["sigma8_z"], ca["k_h"],
                                           ca["pk"]))
    level = int(round(np.log2(cfg.root_grid)))
    noise_name = f"wnoise_{level:04d}.bin"
    table, run_fields = None, None
    try:
        table = mc.read_table(f"{d}/camb_z200.dat")
        res["b_2lpt"], run_fields = _ic_b(mc, icp, d, noise_name, table, h5py, linear=False)
    except Exception as e:
        res["b_2lpt"] = {"verdict": False, "why": f"could not check: {type(e).__name__}: {e}"}
    lin = os.path.join(d, "linear")
    os.makedirs(lin)
    with open(f"{lin}/music.conf", "w") as f:
        f.write(icp.music_config(cfg, f"{d}/camb_z200.dat", out["sigma8"], f"{lin}/ics",
                                 lpt2=False))
    res["linear_music"] = execute([runmod.MUSIC_BINARY, f"{lin}/music.conf"], lin,
                                  f"{lin}/music.log", RUN_TIMEOUT_S)
    try:
        if res["linear_music"]["returncode"] != 0 or res["linear_music"].get("timed_out"):
            raise RuntimeError("the linear MUSIC run failed or timed out")
        if runmod.sha256(f"{d}/{noise_name}") != runmod.sha256(f"{lin}/{noise_name}"):
            raise RuntimeError("the linear run's white noise differs from the run's")
        if table is None:
            raise RuntimeError("the CAMB table could not be read")
        res["b_linear"], lin_fields = _ic_b(mc, icp, lin, noise_name, table, h5py, linear=True)
        if run_fields is not None:
            res["second_order_share"] = mc.second_order_share(run_fields, lin_fields)
    except Exception as e:
        res["b_linear"] = {"verdict": False, "why": f"could not check: {type(e).__name__}: {e}"}
    res["verdict"] = bool(res["a"].get("verdict") and res["b_2lpt"].get("verdict")
                          and res["b_linear"].get("verdict"))
    return res


def run_one(name, build, ranks, tag, params, restart, args, out):
    d = _fresh(runmod.run_dir(name, build, ranks, tag))
    rec = {"problem": name, "build": build, "ranks": ranks, "tag": tag, "dir": d}
    timeout = problems.TIMEOUT_S.get(name, RUN_TIMEOUT_S)
    if restart:
        half = runmod.run_dir(name, build, ranks, "" if restart == "reload" else "-half")
        try:
            samples = collect.dump_paths(half)
        except (OSError, ValueError) as e:
            samples, rec["failed"] = [], f"the first half's output log: {e}"
        if not samples:
            rec.setdefault("failed", "the first half wrote no dump to resume from")
            rec["run"] = {"returncode": None, "timed_out": False, "not_started": rec["failed"]}
            return rec
        last = samples[-1]
        rec["resumed_from"] = last
        dest = os.path.join(d, os.path.basename(os.path.dirname(last)))
        # a heavy in-process copy: under the cap and the space floor before and after; a partial
        # copy left by a stop is kept, not removed
        runmod.space_floor(f"copying {last}")
        runmod.cap().bounded("copying the restart dump", shutil.copytree, os.path.dirname(last), dest)
        runmod.space_floor(f"after copying {last}")
        resumed = os.path.join(dest, os.path.basename(last))
        if restart == "reload":
            # two cycles past the reloaded dump, with no CPU-time stop in reach
            cycle = int(collect.param_value(resumed, "InitialCycleNumber"))
            rec["reload_cycle"] = cycle
            for key, value in dict(problems.RELOAD, StopCycle=str(cycle + 2)).items():
                set_param(resumed, key, value)
        else:
            full = problems.enzo_params(name, build, **_kw(name, args))
            for key in ("StopTime", "CosmologyFinalRedshift"):
                if key in full:
                    set_param(resumed, key, full[key])
        rec["run"] = runmod.execute(runmod.run_commands(name, build, ranks, restart_from=resumed), d,
                                    f"{d}/enzo.log", timeout)
        return rec
    if name == "ic_64":
        ic, gas = ic_inputs(d, args)
        rec["ic"] = ic
        if gas is None:
            return rec
        params = problems.enzo_params(name, build, gas_state=gas)
        for k, v in params.items():
            if k.startswith("CosmologySimulation") and k.endswith("Name"):
                params[k] = f"ics/{v}"
    runmod.write_params(f"{d}/t1.enzo", params)
    for fname, text in problems.extra_files(name).items():     # HS-21's must-refine time file
        with open(f"{d}/{fname}", "w") as f:
            f.write(text)
    rec["run"] = runmod.execute(runmod.run_commands(name, build, ranks), d, f"{d}/enzo.log",
                                timeout)
    if name == "pancake":
        # HS-19's write-time record of the outputs, taken as soon as Enzo exits (source notes §37)
        try:
            from experiments.stg04_3d.t1 import reducer_pancake as RP
            rec["outputs"] = runmod.cap().bounded(
                "the pancake's output record", lambda: RP.output_record(
                    d, args.attempt, binding()["binaries"]["patched"], f"{d}/t1.enzo"))
        except Exception as e:                 # recorded; HS-19 then fails for want of it
            rec["outputs"] = None
            rec["outputs_why"] = f"{type(e).__name__}: {e}"
    return rec


def _kw(name, args):
    if problems.REGISTRY[name][3] == "B":
        return {"phi_c": args.phi_c, "pulse": tuple(args.pulse)}
    return {}


def leaf_dumps(dl):
    """The dumps of one HS-20 to HS-22 run as leaf_record takes them: a list, one entry per dump
    read (never keyed here, so two dumps at one cycle reach the check and fail there), each with
    its cycle, time and tracers."""
    return [dict(x["tracers"], cycle=x["cycle"], time=x["time"], path=x.get("path"),
                 grids=[{k: g[k] for k in ("id", "level", "left", "right", "task")} for g in x.get("grids", [])])
            for x in dl]


def strict_dumps_of(name, build, ranks, tag=""):
    """HS-20 to HS-22's dumps: one per OutputLog row (collect.strict_dump_paths), so two
    dumps at one cycle reach the check, which refuses them."""
    return [collect.read_dump(p, diag=True)
            for p in collect.strict_dump_paths(runmod.run_dir(name, build, ranks, tag))]


def dumps_of(name, build, ranks, tag="", diag=False):
    return [collect.read_dump(p, diag=diag)
            for p in collect.dump_paths(runmod.run_dir(name, build, ranks, tag))]


def starts_at(dumps, z_init, rtol=1e-9):
    """IC check (c)'s leg: its one sample is the initial state, cycle 0 at the initial redshift."""
    return bool(dumps) and dumps[-1]["cycle"] == 0 and \
        abs(dumps[-1]["redshift"] - z_init) <= rtol * (1 + z_init)


# Each build's mandatory fields beyond its DataLabels (Dots ebd2125 third review, item 2): the
# patched build's floor colour. Only the patched build gets a frozen schema in T1; the
# unpatched read-back fallback stays blocked until a schema exists for its own binary.
REQUIRED_FIELDS = {"patched": ("Floor_Colour",)}
MIN_ATTRIBUTES = {"patched": 1}


def writable_copy(src_dir, dst_dir):
    """An independent copy of a dump directory the run user can change: copytree keeps the
    source's read-only modes (the reload made them 0444), so only the copy gets owner write."""
    shutil.copytree(src_dir, dst_dir)
    for root, _, files in os.walk(dst_dir):
        for f in files:
            os.chmod(os.path.join(root, f), 0o644)
    return dst_dir


def write_check_test(param_path, scratch, schema_kw=None, build=None, roles=("T3",), h5py=None,
                     execute=None, binary=None, flip=None, build_name="patched"):
    """The write-time check test (plan section 4, T1) with Fletcher32, through the same verifier
    the runs use. The schema is frozen first, with the build's mandatory fields and attribute
    minimum, and the clean dump is checked against that frozen schema as serialized (so a
    mandatory field missing from both DataLabel and the files fails), with the no-step reload,
    whose timeout counts as a failure. In an independent writable copy, one bit flipped inside
    one payload, which still opens, must fail; the source dump must not change."""
    import json
    from experiments.stg04_3d.driver import enzo_verify as ev
    if h5py is None:
        import h5py
    binary = binary or runmod.enzo_binary(build_name)
    if execute is None:
        def execute(argv, cwd, timeout=3600, on_start=None):
            r = runmod.execute(argv, cwd, f"{cwd}.log", timeout)
            return 124 if r.get("timed_out") else r["returncode"]
    flip = flip or ev.flip_one_bit
    run_dir = os.path.dirname(os.path.dirname(param_path))
    observed = ev.observed_schema(h5py, param_path)
    build = build or runmod.sha256(binary)
    frozen = {role: ev.freeze_schema(h5py, param_path, build, role,
                                     required_fields=REQUIRED_FIELDS.get(build_name, ()),
                                     min_attributes=MIN_ATTRIBUTES.get(build_name, 0))
              for role in roles}
    serialized = {role: json.loads(json.dumps(fz)) for role, fz in frozen.items()}
    kw = dict(ev.load_schema(serialized[roles[0]], build, roles[0]), **(schema_kw or {}))
    source_before = {os.path.basename(f): ev.ec.sha256(f) for f in ev.ec.dump_files(param_path)}
    clean = ev.make_verifier(h5py, lambda p: run_dir, binary, 8, scratch, execute,
                             mode="fletcher32", schema_kw=kw)(param_path)
    copy_dir = writable_copy(os.path.dirname(param_path),
                             os.path.join(scratch, "flipped", os.path.basename(os.path.dirname(param_path))))
    copy = os.path.join(copy_dir, os.path.basename(param_path))
    target = ev.grid_files(copy)[0]
    names = []
    with h5py.File(target, "r") as f:
        f.visititems(lambda n, o: names.append(n.lstrip("/"))
                     if hasattr(o, "shape") and n.lstrip("/").startswith("Grid") else None)
    grid0, field0 = sorted(names)[0].split("/", 1)
    at = flip(h5py, target, f"{grid0}/{field0}")
    with h5py.File(target, "r") as f:
        opens = f"{grid0}/{field0}" in f
    problems = [p for p in ev.check_file(h5py, target, {}, ev.Schema(fields=(), extra=(field0,)),
                                         "fletcher32")
                if f"{grid0}/{field0}:" in p and "schema" not in p]
    source_after = {os.path.basename(f): ev.ec.sha256(f) for f in ev.ec.dump_files(param_path)}
    unchanged = source_after == source_before
    ok = bool(clean) and opens and bool(problems) and unchanged
    return {"verdict": ok, "why": "the clean dump passes the frozen schema and the reload; the "
            "flipped bit is caught; the source is unchanged" if ok else
            "the clean dump failed, the flipped bit was not caught, or the source changed",
            "clean_problems": clean.problems[:10], "clean_hashes": clean.hashes,
            "restart": clean.restart, "observed_schema": observed, "frozen_schema": serialized,
            "flipped_at_byte": at, "flipped_problems": problems[:5],
            "source_unchanged": unchanged}


def publish_schemas(write_check, source_ok, out_dir):
    """Writes schema-<role>.json only when the source leg succeeded at its end without a timeout
    and the write check, its reload included, passed. Returns the paths written."""
    import json
    if not (source_ok and write_check.get("verdict")):
        return []
    paths = []
    for role, fz in (write_check.get("frozen_schema") or {}).items():
        p = os.path.join(out_dir, f"schema-{role}.json")
        with open(p, "w") as f:
            json.dump(fz, f, indent=1)
        paths.append(p)
    return paths


def finest_dx(max_level, root_cells=16, refine_by=2):
    return 1.0 / root_cells / refine_by ** max_level


def leg_ok(runs, key):
    """A run counts only if it exited 0 without timing out (a TERM can leave exit 0)."""
    for r in runs:
        if (r["problem"], r["build"], r["ranks"], r["tag"]) == key:
            run = r.get("run") or {}
            return run.get("returncode") == 0 and not run.get("timed_out", False)
    return False


def intended_end(name, build, tag, kw=None):
    """The run's own stop: any of StopCycle, StopTime (non-comoving) or CosmologyFinalRedshift,
    as `evaluate.reaches` takes them; a StopCPUTime stop is not the intended end."""
    p = problems.enzo_params(name, build, stop=problems.HALF.get(name) if tag == "-half" else None,
                             **(kw or {}))
    end = {}
    if "StopCycle" in p:
        end["end_cycle"] = int(p["StopCycle"])
    if "StopTime" in p and p.get("ComovingCoordinates", "0") == "0":
        end["end_time"] = float(p["StopTime"])
    if "CosmologyFinalRedshift" in p:
        end["end_redshift"] = float(p["CosmologyFinalRedshift"])
    return end


def required_samples(name, build, tag, kw=None):
    """The samples a run must have written, from its own parameters and not from OutputLog
    (Dots ebd2125 fourth review, item 2): each listed output redshift its leg passes (a resumed
    leg only those below its half's end; a half only those down to its end), and the cycle-0
    dump where FIRST_AND_LAST asks for one (not on a resumed leg, which starts from the half)."""
    p = problems.enzo_params(name, build, stop=problems.HALF.get(name) if tag == "-half" else None,
                             **(kw or {}))
    listed = sorted((float(v) for k, v in p.items() if k.startswith("CosmologyOutputRedshift[")),
                    reverse=True)
    out = {"redshifts": [], "cycle0": False}
    if "CosmologyFinalRedshift" in p:
        z_end = float(p["CosmologyFinalRedshift"])
        z_top = float(p.get("CosmologyInitialRedshift", "inf"))
        if tag == "-resumed":
            z_top = float(problems.HALF[name]["CosmologyFinalRedshift"])
            out["redshifts"] = [z for z in listed if z_end <= z < z_top]
        else:
            out["redshifts"] = [z for z in listed if z_end <= z <= z_top]
    # Enzo writes a dump at the start whenever a dump interval is set (InitializeNew.C:878-896
    # starts the last-dump marks one interval back), so cycle 0 is the baseline of every leg
    # but a resumed one, which starts from its half's dump.
    interval = (int(p.get("CycleSkipDataDump", "0")) > 0 or float(p.get("dtDataDump", "0")) > 0)
    out["cycle0"] = interval and tag != "-resumed"
    return out


def covers(dumps, req, step=0.0101):
    """Every required sample is there: cycle 0 first where asked, and for each listed redshift a
    dump written within one expansion step after it (CosmologyMaxExpansionRate 0.01: the
    output is written on the first cycle past the redshift)."""
    if req["cycle0"] and not (dumps and dumps[0]["cycle"] == 0):
        return False
    zs = [d["redshift"] for d in dumps]
    return all(any(z - step * (1 + z) <= x <= z * (1 + 1e-9) + 1e-9 for x in zs)
               for z in req["redshifts"])


def judged(fn, legs):
    """A judge run only when every leg behind it succeeded; any error while judging (a missing
    sample, an unreadable field) is a recorded failure, not a crash of the stage."""
    bad = [f"{k[0]} {k[1]} ranks={k[2]}{k[3]}" for k, ok in legs if not ok]
    if bad:
        return {"verdict": False, "why": "a contributing run failed, timed out, stopped before "
                "its end or lacks a required sample: " + ", ".join(bad), "legs_failed": bad}
    try:
        return fn()
    except Exception as e:                       # recorded, so the stage's record is written
        return {"verdict": False, "why": f"could not judge: {type(e).__name__}: {e}"}


def require(rec, legs):
    """A judged result counts only when every run behind it finished, without timing out, at
    its intended end (Dots 739e160 second review, item 2)."""
    bad = [f"{k[0]} {k[1]} ranks={k[2]}{k[3]}" for k, ok in legs if not ok]
    if bad:
        out = {k: (dict(v, verdict=False, why="a contributing run failed") if isinstance(v, dict)
                   and "verdict" in v else v) for k, v in rec.items()}
        return dict(out, verdict=False, why="a contributing run failed, timed out or stopped "
                    "before its end: " + ", ".join(bad), legs_failed=bad)
    return rec


def _nbytes(obj, seen=None):
    """Bytes held by the numpy arrays inside a judged sample (dicts, lists, tuples)."""
    seen = set() if seen is None else seen
    if id(obj) in seen:
        return 0
    seen.add(id(obj))
    if isinstance(obj, np.ndarray):
        return int(obj.nbytes)
    if isinstance(obj, dict):
        return sum(_nbytes(v, seen) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return sum(_nbytes(v, seen) for v in obj)
    return 0


def _part_verdicts(part, limit=12):
    """A judged part's verdicts and reasons, bounded, for the incomplete checkpoint: the part's
    own, or each named sub-result's (mixing_leakage's conservation, leakage, ...)."""
    if not isinstance(part, dict):
        return None

    def one(r):
        return {"verdict": r.get("verdict"), "why": str(r.get("why", ""))[:200]}
    if "verdict" in part:
        return one(part)
    return {k: one(v) for k, v in list(part.items())[:limit] if isinstance(v, dict) and "verdict" in v}


def _inventory(dumps):
    """A metadata inventory of each judged sample's files (path, size, mtime in ns), not a
    digest of their bytes, so a checkpoint names the dumps it was judged on (Dots' 07:47 UTC
    review). Returns {"metadata_sha256", "files", "complete", "errors"}; a listing or file that
    cannot be read makes it incomplete and is named in errors, never skipped silently."""
    import hashlib
    h = hashlib.sha256()
    files, errors = 0, []
    for x in dumps:
        base = os.path.dirname(x["path"])
        try:
            names = sorted(os.listdir(base))
        except OSError as e:
            errors.append(f"{base}: {e.strerror or e}")
            continue
        for n in names:
            full = os.path.join(base, n)
            try:
                st = os.stat(full)
            except OSError as e:
                errors.append(f"{full}: {e.strerror or e}")
                continue
            files += 1
            h.update(f"{full} {st.st_size} {st.st_mtime_ns}\n".encode())
    return {"metadata_sha256": h.hexdigest(), "files": files, "complete": not errors,
            "errors": errors}


def _peak_rss_mb():
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def judge_stage_a(runs, progress=None):
    """Every judge of stage A, each counting only when every run behind it finished at its
    intended end. Samples are read one leg or pair at a time and dropped once judged; each
    judged part is passed to `progress` as an incomplete checkpoint with the reading time,
    peak memory and bytes held, so a cap stop leaves a record of what was judged and nothing
    that reads as stage A's result (Dots' 20:32 UTC review, "Before Request 8")."""
    legs, R = {}, {}
    resources = {"legs": {}, "judges": {}}
    clock = [time.monotonic()]

    def mark(part):
        now = time.monotonic()
        resources["judges"][part] = {"wall_s": round(now - clock[0], 3),
                                     "peak_rss_mb": round(_peak_rss_mb(), 1),
                                     "verdicts": _part_verdicts(R.get(part))}
        clock[0] = now
        if progress is not None:
            progress({"complete": False, "judged_parts": sorted(R), "resources": resources})

    def leg(name, build, ranks, tag="", diag=False, kw=None):
        t0 = time.monotonic()
        try:
            d = dumps_of(name, build, ranks, tag, diag=diag)
        except Exception as e:                  # a logged dump missing or unreadable: recorded
            d = []
            R.setdefault("missing_samples", {})[f"{name} {build} ranks={ranks}{tag}"] = str(e)
        resources["legs"][f"{name} {build} ranks={ranks}{tag}"] = {
            "read_s": round(time.monotonic() - t0, 3), "samples": len(d),
            "bytes_held": _nbytes(d), "peak_rss_mb": round(_peak_rss_mb(), 1),
            "metadata_inventory": _inventory(d)}
        if name == "ic_64":
            end = {}
            ok = leg_ok(runs, (name, build, ranks, tag)) and starts_at(
                d, float(problems.ic64_config().z_init))
        else:
            end = intended_end(name, build, tag, kw)
            ok = (leg_ok(runs, (name, build, ranks, tag)) and evaluate.reaches(d, **end)
                  and covers(d, required_samples(name, build, tag, kw)))
        legs[(name, build, ranks, tag)] = ok
        return d, ok, end

    d, ok_f, _ = leg("floor_acts", "diag", 8, diag=True)
    try:
        # one streaming pass over the event log, keeping no event (source notes §42)
        S = evaluate.floor_event_summary(runmod.run_dir("floor_acts", "diag", 8), 8, d,
                                         finest_dx(COLLAPSE["max_level"]))
        R["floor_acts"] = evaluate.floor_acts_from_summary(d, **COLLAPSE, S=S)
    except (OSError, ValueError) as e:
        R["floor_acts"] = {"verdict": False, "why": f"floor event log: {e}"}
    except Exception as e:
        R["floor_acts"] = {"verdict": False, "why": f"could not judge: {type(e).__name__}: {e}"}
    R["floor_acts"] = require(R["floor_acts"], [(("floor_acts", "diag", 8, ""), ok_f)])
    d = S = None
    mark("floor_acts")
    names = ("Density", "x-velocity", "y-velocity", "z-velocity", "TotalEnergy", "GasEnergy")
    # the sheared flow runs without dual energy (source notes §41), so it writes no GasEnergy:
    # its five hydro fields are compared, and a missing field fails (Dots' 20:32 UTC review)
    kh_names = tuple(n for n in names if n != "GasEnergy")
    for name, fields in (("diag_equivalence", names + ("Floor_Colour",)),
                         ("diag_equivalence_kh", kh_names)):
        a, ok_a, end = leg(name, "patched", 8)
        b, ok_b, _ = leg(name, "diag", 8, diag=True)
        R[name] = judged(lambda: evaluate.compare_fields(a, b, fields, tracers=True, ok_a=ok_a,
                                                         ok_b=ok_b, end=end), [])
        a = b = None
        mark(name)
    R["diag_counts"] = bool(R["diag_equivalence"]["verdict"] and R["diag_equivalence_kh"]["verdict"])
    d, ok_n, _ = leg("no_floor_control", "patched", 8)
    R["no_floor_control"] = judged(lambda: evaluate.no_floor_control(d),
                                   [(("no_floor_control", "patched", 8, ""), ok_n)])
    d = None
    mark("no_floor_control")
    # unchanged_hydro's patched leg is read once, for the write check and the comparison
    a, ok_a, end = leg("unchanged_hydro", "patched", 8)
    paths = [x["path"] for x in a]
    src_paths, ok_src = paths, ok_a
    R["write_check"] = (judged(lambda: write_check_test(paths[-1], _fresh(f"{runmod.OUT}/write-check")),
                               [(("unchanged_hydro", "patched", 8, ""), ok_a)])
                        if paths else {"verdict": False, "why": "no dump"})
    R["write_check"]["schemas_published"] = publish_schemas(R["write_check"], ok_a, runmod.OUT)
    mark("write_check")
    b, ok_b, _ = leg("unchanged_hydro", "unpatched", 8)
    R["unchanged_hydro"] = judged(lambda: evaluate.compare_fields(a, b, names, ok_a=ok_a,
                                                                  ok_b=ok_b, end=end), [])
    a = b = None
    mark("unchanged_hydro")
    c1, ok1, end = leg("two_rank_clamp", "diag", 1, diag=True)
    c2, ok2, _ = leg("two_rank_clamp", "diag", 2, diag=True)
    R["two_rank_clamp"] = judged(lambda: evaluate.clamp_counters(c1, c2, ok1, ok2, end=end),
                                 [])                                     # diagnostic only
    c1 = c2 = None
    mark("two_rank_clamp")
    m, ok_m, _ = leg("mixing_leakage", "diag", 8, diag=True)
    k = [(("mixing_leakage", "diag", 8, ""), ok_m)]
    R["mixing_leakage"] = {"conservation": judged(lambda: evaluate.conservation(m), k),
                           "leakage": judged(lambda: evaluate.leakage(m), k),
                           "sticky": judged(lambda: evaluate.sticky(m), k)}
    R["mixing_leakage"]["phi_c"] = freeze_phi_c(m, ok_m,
                                                R["mixing_leakage"]["conservation"].get("verdict"))
    m = None
    mark("mixing_leakage")
    rd, ok_r, _ = leg("refine_derefine", "diag", 8, diag=True)
    k = [(("refine_derefine", "diag", 8, ""), ok_r)]
    R["refine_derefine"] = {"conservation": judged(lambda: evaluate.conservation(rd), k),
                            "sticky": judged(lambda: evaluate.sticky(rd), k),
                            "derefined": judged(lambda: evaluate.derefined(rd), k)}
    rd = None
    mark("refine_derefine")
    m1, ok1, end = leg("mpi_1_and_8", "diag", 1, diag=True)
    m8, ok8, _ = leg("mpi_1_and_8", "diag", 8, diag=True)
    R["mpi_1_and_8"] = {"identical": judged(lambda: evaluate.mpi_ranks(m1, m8, ok1, ok8, end=end), []),
                        "conservation_8": judged(lambda: evaluate.conservation(m8),
                                                 [(("mpi_1_and_8", "diag", 8, ""), ok8)])}
    m1 = m8 = None
    mark("mpi_1_and_8")
    for name, build, diag, positions in (("restart", "diag", True, False),
                                         ("tracer_restart", "patched", False, True)):
        full, ok_u, _ = leg(name, build, 8, diag=diag)
        _, ok_h, _ = leg(name, build, 8, "-half", diag=diag)
        res, ok_s, _ = leg(name, build, 8, "-resumed", diag=diag)
        R[name] = judged(lambda: evaluate.restarted(full[-1], res[-1], positions=positions),
                         [((name, build, 8, ""), ok_u), ((name, build, 8, "-half"), ok_h),
                          ((name, build, 8, "-resumed"), ok_s)])
        full = res = None
        mark(name)
    pc, ok_p, _ = leg("pancake", "patched", 8)
    samples = {"pancake": (ok_p and bool(pc) and pc[0]["cycle"] == 0, [x["path"] for x in pc])}
    R["pancake"] = judged(lambda: evaluate.pancake_positions(pc, 32, problems.PANCAKE_Z_COLLAPSE),
                          [(("pancake", "patched", 8, ""), ok_p)])
    pc = None
    mark("pancake")
    pf, ok_pf, _ = leg("periodic_flow", "patched", 8)
    R["periodic_flow"] = judged(lambda: evaluate.periodic_flow(pf),
                                [(("periodic_flow", "patched", 8, ""), ok_pf)])
    pf = None
    mark("periodic_flow")
    ic_rec = next((r.get("ic") or {} for r in runs if r["problem"] == "ic_64"), {})
    R["ic_a_b"] = ic_rec.get("checks") or {"verdict": False, "why": "IC checks (a) and (b) "
                                           "were not made: MUSIC or CAMB did not finish"}
    ic, ok_ic, _ = leg("ic_64", "patched", 8)
    R["ic_64"] = judged(lambda: evaluate.ic_energy(ic[0]), [(("ic_64", "patched", 8, ""), ok_ic)])
    ic_path = ic[0]["path"] if ic else None
    ic = None
    mark("ic_64")
    sd, ok_sd, _ = leg("streaming_decay", "patched", 1)
    R["streaming_decay"] = judged(lambda: evaluate.streaming_decay(sd),
                                  [(("streaming_decay", "patched", 1, ""), ok_sd)])
    sd = None
    mark("streaming_decay")
    phi_c = float(problems.PHI_C_PROVISIONAL)
    ts, ok_ts, _ = leg("tracer_leaf_static", "diag", 8, diag=True)
    samples["tracer_leaf_static"] = (ok_ts and bool(ts) and ts[0]["cycle"] == 0,
                                     [x["path"] for x in ts])
    R["tracer_leaf_static"] = judged(lambda: evaluate.tracer_leaf_static(ts, phi_c),
                                     [(("tracer_leaf_static", "diag", 8, ""), ok_ts)])
    ts = None
    mark("tracer_leaf_static")
    moving, oks = {}, {}
    for r in problems.ranks("tracer_leaf_moving"):
        moving[r], oks[r], end = leg("tracer_leaf_moving", "diag", r, diag=True)
    R["tracer_leaf_moving"] = judged(
        lambda: evaluate.tracer_leaf_moving(moving, phi_c, oks=oks, end=end),
        [(("tracer_leaf_moving", "diag", r, ""), ok) for r, ok in sorted(oks.items())])
    moving = None
    mark("tracer_leaf_moving")
    # HS-20 to HS-22 (source notes §35): the decision record and the dumps of each rank count
    from experiments.stg04_3d.t1 import leaf_record

    def leaf_runs(name):
        runs_, keys = {}, []
        for r in problems.ranks(name):
            _, ok, _ = leg(name, "diag", r, diag=True)
            if ok:
                try:
                    # the record, and every dump OutputLog lists, none merged by cycle
                    runs_[r] = (leaf_record.read(runmod.run_dir(name, "diag", r), r),
                                leaf_dumps(strict_dumps_of(name, "diag", r)))
                except (OSError, ValueError, leaf_record.RecordError) as e:    # recorded; the leg fails
                    R.setdefault("missing_samples", {})[f"{name} diag ranks={r}"] = str(e)
                    ok = False
            keys.append(((name, "diag", r, ""), ok))
        return runs_, keys
    gs, k_gs = leaf_runs("tracer_ghost_source")
    R["tracer_ghost_source"] = judged(lambda: leaf_record.ghost_source(gs, problems.ranks("tracer_ghost_source")),
                                      k_gs)
    gs = None
    mark("tracer_ghost_source")
    sm, k_sm = leaf_runs("tracer_removed_child_seam")
    R["tracer_removed_child_seam"] = judged(
        lambda: leaf_record.removed_child_seam(sm, problems.SEAM_CHILD, problems.ranks("tracer_removed_child_seam")),
        k_sm)
    sm = None
    mark("tracer_removed_child_seam")
    rf, k_rf = leaf_runs("tracer_right_face")
    R["tracer_right_face"] = judged(
        lambda: leaf_record.right_face(rf, problems.RIGHT_FACE_TRACERS, problems.RIGHT_FACE_EXPECT,
                                       problems.ranks("tracer_right_face")), k_rf)
    rf = None
    mark("tracer_right_face")
    for name, case in (("dump_model_stop", "stop"), ("dump_model_coincident", "coincident")):
        key = (name, "patched", 1, "")
        legs[key] = leg_ok(runs, key)
        R[name] = judged(lambda: judge_dump_model(name, case, runs), [(key, legs[key])])
    key, rkey = ("cpu_dump_split", "diag", 8, ""), ("cpu_dump_split", "diag", 8, "-reload")
    legs[key], legs[rkey] = leg_ok(runs, key), leg_ok(runs, rkey)
    R["cpu_dump_split"] = judged(lambda: judge_cpu_split(runs), [(key, legs[key]),
                                                                (rkey, legs[rkey])])
    # HS-23 (source notes §34): the verifier on the real clean dumps, then the chunk_64 legs,
    # which run only with their inputs set in the frozen T1 request
    from experiments.stg04_3d.t1 import real_dump
    hydro_paths = list(src_paths)
    fz = (R.get("write_check") or {}).get("frozen_schema", {}).get("T3")
    R["real_dump_checks"] = judged(
        lambda: real_dump.step([ic_path] + hydro_paths, fz, runmod.sha256(runmod.enzo_binary("patched")),
                               runmod.enzo_binary("patched"), f"{runmod.OUT}/real-dump-checks",
                               runmod.cap().deadline_s(), real_dump.RESERVE_BYTES, real_dump.REST_OF_T1_BYTES,
                               _execute_reload,
                               chunk_text=problems.chunk64_text(ic_rec.get("gas_state")) if ic_rec.get("gas_state")
                               else None,
                               ic_dir=os.path.join(runmod.run_dir("ic_64", "patched", 8, ""), "ics"),
                               phases=real_dump.CHUNK_PHASES, leg_bytes=real_dump.LEG_BYTES)
        if ic_path and fz else {"verdict": False, "why": "no ic_64 dump or no schema frozen by HS-01"},
        [(("ic_64", "patched", 8, ""), ok_ic), (("unchanged_hydro", "patched", 8, ""), ok_src)])
    mark("real_dump_checks")
    R["legs"] = {" ".join(map(str, k)): v for k, v in legs.items()}
    R["resources"] = resources
    R["_round_trip_samples"] = samples
    return R


def _execute_reload(argv, cwd, timeout=3600, on_start=None):
    r = runmod.execute(argv, cwd, f"{cwd}.log", timeout)
    return 124 if r.get("timed_out") else r["returncode"]


ROUND_TRIP_FIELDS = ("Density", "GasEnergy", "TotalEnergy", "x-velocity", "y-velocity",
                     "z-velocity", "Floor_Colour")


def round_trips(samples, h5py=None):
    """The yt round trip on real dumps (t1/roundtrip.py), on samples that judge_stage_a has
    verified (the leg finished at its intended end with every required sample, its first sample
    the cycle-0 baseline): for the pancake and the static tracer case (three levels and
    tracers), the baseline and the last dump each through both readers with ROUND_TRIP_FIELDS
    on both paths, and the pancake's last leaf mass against its baseline's (conserved).
    `samples`: {name: (ok, [dump paths])}."""
    if h5py is None:
        import h5py
    from experiments.stg04_3d.t1 import roundtrip
    out = {}
    for name in ("pancake", "tracer_leaf_static"):
        ok, paths = samples.get(name, (False, []))
        if not ok or len(paths) < 2:
            out[name] = {"verdict": False, "why": "the leg was not verified, or lacks its "
                         "baseline and last samples"}
            continue
        try:
            base = roundtrip.round_trip(paths[0], h5py, required=ROUND_TRIP_FIELDS)
            last = roundtrip.round_trip(
                paths[-1], h5py, required=ROUND_TRIP_FIELDS,
                expected_mass=base.get("leaf_mass") if name == "pancake" else None)
            out[name] = {"verdict": bool(base["verdict"] and last["verdict"]),
                         "why": "both dumps round-trip" if base["verdict"] and last["verdict"]
                         else "a dump does not round-trip", "baseline": dict(base, dump=paths[0]),
                         "last": dict(last, dump=paths[-1])}
        except Exception as e:
            out[name] = {"verdict": False, "why": f"could not check: {type(e).__name__}: {e}"}
    out["verdict"] = all(v["verdict"] for v in out.values())
    return out


def reducer_pancake(leg_ok, args, runs, h5py=None):
    """HS-19 (t1/reducer_pancake.py, source notes §37): the Enzo snapshot reader, the reducer and
    the reference pass on every dump OutputLog lists for the 8-rank pancake, none merged by
    cycle, against the leg's write-time output record, once the leg finished at its intended end
    with its baseline. The reader runs in the pancake's own configured mode: a test mode without
    chemistry."""
    if not leg_ok:
        return {"verdict": False, "why": "the pancake leg was not verified"}
    try:
        if h5py is None:
            import h5py
        from experiments.stg04_3d.readers import enzo as E
        from experiments.stg04_3d.t1 import reducer_pancake as RP
        d = runmod.run_dir("pancake", "patched", 8, "")
        param = os.path.join(d, "t1.enzo")
        used = E.read_params(param)
        record = next((r.get("outputs") for r in runs if (r.get("problem"), r.get("build"), r.get("ranks"),
                                                            r.get("tag")) == ("pancake", "patched", 8, "")), None)
        cfg = problems.enzo_params("pancake", "patched")
        mode = E.Mode(int(cfg.get("MultiSpecies", "0")), int(cfg["DualEnergyFormalism"]),
                      cfg.get("FloorHistory") == "1", production=False)
        return RP.judge(d, h5py, float(used["FloorHistoryThreshold"]),
                        args.attempt, param, record, mode, used, problems.PANCAKE_Z_COLLAPSE)
    except Exception as e:
        return {"verdict": False, "why": f"could not check: {type(e).__name__}: {e}"}


REDUCER_TESTS = ("experiments.stg04_3d.reducer.test_reducer",
                 "experiments.stg04_3d.reducer.test_surfaces")


def reducer_tests(execute, out):
    """The reducer's acceptance tests (plan section 4, T1: synthetic halos with known profiles,
    fluxes, potential and self-energy; the binding measure unchanged by a constant potential;
    the tree self-energy against direct summation; linking cases (a) and (b)), run on yixin in
    the approved venv, as they run here."""
    repo = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
    rec = execute([sys.executable, "-m", "unittest", *REDUCER_TESTS], repo,
                  f"{out}/reducer-tests.log", 3600)
    rec["verdict"] = rec.get("returncode") == 0 and not rec.get("timed_out")
    return rec


def judge_cpu_split(runs, h5py=None):
    """The multi-rank CPU-time regression (source notes §25 to §27): the decision logs of all 8
    ranks bound to the root's own trace and to OutputLog (evaluate.cpu_dump_split), and the
    root's RunFinished at the stopping cycle; every logged dump, each logged once, with its
    parameter file at its logged cycle and complete against the schema calibrated from the
    cycle-0 dump, every rank's grids in its own file (roundtrip.dump_inventory); and the reload:
    from the base leg's last logged dump, itself complete, running exactly two more cycles
    (RunFinished), stopping on its cycle limit, and writing exactly one dump, at that cycle by
    OutputLog and by its own parameter file, also complete."""
    if h5py is None:
        import h5py
    from experiments.stg04_3d.t1 import roundtrip
    norm = os.path.normpath
    d = runmod.run_dir("cpu_dump_split", "diag", 8, "")
    stop_cpu = float(problems.enzo_params("cpu_dump_split", "diag")["StopCPUTime"])
    try:
        logged = collect.output_log(d)
        trace = collect.enzo_cycles(os.path.join(d, "enzo.log"))
        rec = evaluate.cpu_dump_split(collect.cpu_decisions(d, 8),
                                      [(os.path.basename(p), c) for p, c, _ in logged], 8,
                                      trace, stop_cpu)
    except (OSError, ValueError) as e:
        return {"verdict": False, "why": f"could not read the run: {type(e).__name__}: {e}"}
    rec["stopped_on_cpu"] = trace["stopped_on_cpu"]
    rec["finished_cycle"] = collect.finished_cycle(d)
    paths = [norm(p) for p, _, _ in logged]
    if len(set(paths)) != len(paths):
        rec.update(verdict=False, why="OutputLog lists a dump twice")
        return rec
    if not logged or logged[0][1] != 0:
        rec.update(verdict=False, why="no cycle-0 dump to calibrate the schema from")
        return rec
    try:
        schema = roundtrip.grid_datasets(logged[0][0], h5py)
    except Exception as e:
        rec.update(verdict=False, why=f"the cycle-0 dump cannot be read: {type(e).__name__}: {e}")
        return rec
    rec["schema"] = schema
    inv = {norm(p): roundtrip.dump_inventory(p, h5py, 8, schema, cycle=c) for p, c, _ in logged}
    rec["inventory_ok"] = all(v["verdict"] for v in inv.values())
    rec["inventory"] = {os.path.basename(k): v for k, v in inv.items() if not v["verdict"]}
    rd = runmod.run_dir("cpu_dump_split", "diag", 8, "-reload")
    rr = next((r for r in runs if (r["problem"], r["tag"]) == ("cpu_dump_split", "-reload")), {})
    c0, src = rr.get("reload_cycle"), rr.get("resumed_from")
    rel = {"from_cycle": c0, "from": src and os.path.basename(src), "ok": False}
    try:
        reloaded = collect.output_log(rd)
        rel["logged"] = [(os.path.basename(p), c) for p, c, _ in reloaded]
        rel["stopped_on_cycle"] = collect.log_says(os.path.join(rd, "enzo.log"),
                                                   "Stopping on top grid cycle limit.")
        rel["finished_cycle"] = collect.finished_cycle(rd)
    except (OSError, ValueError) as e:
        rel["why"] = f"{type(e).__name__}: {e}"
        reloaded = []
    if len(reloaded) == 1 and c0 is not None:
        rel["inventory"] = roundtrip.dump_inventory(reloaded[0][0], h5py, 8, schema, cycle=c0 + 2)
    rel["ok"] = bool(
        c0 is not None and src and norm(src) == paths[-1] and c0 == logged[-1][1]
        and inv[paths[-1]]["verdict"] and len(reloaded) == 1 and reloaded[0][1] == c0 + 2
        and rel.get("stopped_on_cycle") and rel.get("finished_cycle") == c0 + 2
        and rel["inventory"]["verdict"])
    rec["reload"] = rel
    finished = rec["verdict"] and rec["finished_cycle"] == rec.get("stopping_cycle")
    ok = bool(rec["verdict"] and finished and rec["inventory_ok"] and rel["ok"])
    if rec["verdict"] and not ok:
        rec["why"] = ("RunFinished is not at the stopping cycle, a dump is incomplete or off its "
                      "logged cycle, or the reload is not two cycles from the last dump")
    rec["verdict"] = ok
    return rec


def judge_dump_model(name, case, runs):
    """Step 7 on one run: the model replayed on its cycles against its logged dumps, and the
    phase times it measured. A StopCPUTime stop is this run's intended end, so the leg needs
    only to have exited cleanly."""
    d = runmod.run_dir(name, "patched", 1, "")
    trace = collect.enzo_cycles(os.path.join(d, "enzo.log"))
    logged = [(os.path.basename(p), c, float(collect.param_value(p, "CosmologyCurrentRedshift")))
              for p, c, _ in collect.output_log(d)]
    p = problems.enzo_params(name, "patched")
    n = sum(1 for k in p if k.startswith("CosmologyOutputRedshift["))
    targets = [float(p[f"CosmologyOutputRedshift[{i}]"]) for i in range(n)]
    rec = evaluate.dump_model(trace, logged, float(p["StopCPUTime"]), targets, case=case)
    run = next((r.get("run") or {} for r in runs if (r["problem"], r["build"], r["ranks"],
                                                     r["tag"]) == (name, "patched", 1, "")), {})
    rec["profile"] = evaluate.phase_times(trace, collect.evtime(d), logged, run.get("wall_s"))
    return rec


def tests_1_to_8(a, b):
    """Tests 1 and 4 to 8 rest on the diagnostic build, so each counts only when both
    equivalence checks passed (`diag_counts`)."""
    diag = bool(a.get("diag_counts"))
    v = [a["floor_acts"]["verdict"] and diag, a["no_floor_control"]["verdict"],
         a["unchanged_hydro"]["verdict"],
         a["mixing_leakage"]["conservation"]["verdict"],
         a["refine_derefine"]["conservation"]["verdict"] and a["refine_derefine"]["sticky"]["verdict"]
         and a["refine_derefine"]["derefined"]["verdict"],
         a["mpi_1_and_8"]["identical"]["verdict"], a["restart"]["verdict"], b["pulse_traced"]["verdict"]]
    v = v[:3] + [x and diag for x in v[3:]]
    return [bool(x) if x is not None else False for x in v]


def freeze_phi_c(dumps, leg_ok, conservation_ok):
    """The approved phi_c rule on test 4; a dump it cannot read is still a stop for Peter with
    no value, never an exception that hides the disposition."""
    try:
        return evaluate.phi_c_rule(dumps, leg_ok, conservation_ok)
    except Exception as e:
        return {"verdict": False, "chosen": None, "stop_for_peter": True,
                "why": f"could not apply the rule: {type(e).__name__}: {e}"}


def binding():
    """What ties a stage B run to its stage A record: the two diffs' digests, every Enzo
    binary's digest, and the repository commit."""
    import subprocess
    bins = {b: runmod.sha256(runmod.enzo_binary(b)) for b in runmod.ENZO_BUILDS
            if os.path.exists(runmod.enzo_binary(b))}
    if os.path.exists(runmod.MUSIC_BINARY):
        bins["music"] = runmod.sha256(runmod.MUSIC_BINARY)
    if os.path.exists(runmod.ONEZONE_BINARY):
        bins["onezone"] = runmod.sha256(runmod.ONEZONE_BINARY)
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                                cwd=os.path.dirname(os.path.abspath(__file__))).stdout.strip() or None
    except OSError:
        commit = None
    return {"patches": {os.path.basename(p): h for p, h in runmod.check_patch_hashes().items()},
            "binaries": bins, "commit": commit}


# The stage A results that decide whether stage B runs (requests draft, Request 4; Dots' reviews
# of 12:31 and 12:34 UTC), each by a stable id and the path to its verdict in stage A's record.
# A hard stop goes to Peter and nothing more runs; a failed qualification test means the patch
# is not qualified and plan §6.2's fallback applies, so stage B (tests 8 and 9) is not run. Only
# a verdict that is exactly true passes: false, None (unverified) or missing all fail.
HARD_STOPS = (
    ("HS-01", "the write-time digest check", ("judged", "write_check")),
    ("HS-02", "unchanged hydrodynamics, patched against unpatched (floor test 3)",
     ("judged", "unchanged_hydro")),
    ("HS-03", "the streaming decay test", ("judged", "streaming_decay")),
    ("HS-04", "IC checks (a) and (b)", ("judged", "ic_a_b")),
    ("HS-05", "IC check (c), the 64^3 ICs in Enzo", ("judged", "ic_64")),
    ("HS-06", "the Zel'dovich pancake", ("judged", "pancake")),
    ("HS-07", "the periodic flow", ("judged", "periodic_flow")),
    ("HS-08", "the tracer restart", ("judged", "tracer_restart")),
    ("HS-09", "the static tracer leaf case", ("judged", "tracer_leaf_static")),
    ("HS-10", "the moving tracer leaf case", ("judged", "tracer_leaf_moving")),
    ("HS-11", "the dump model at the CPU-time stop", ("judged", "dump_model_stop")),
    ("HS-12", "the dump model with a coincident redshift dump", ("judged", "dump_model_coincident")),
    ("HS-13", "the multi-rank CPU-time checkpoint and reload", ("judged", "cpu_dump_split")),
    ("HS-14", "the yt round trip", ("judged", "round_trip")),
    ("HS-15", "the reducer's tests with the linking cases", ("reducer_tests",)),
    ("HS-16", "phi_c frozen by the approved rule", ("judged", "mixing_leakage", "phi_c")),
    ("HS-17", "Grackle's table-free cooling check", ("judged", "grackle_check")),
    ("HS-18", "floor test 1's floor physics: the floor acted on valid finest-level cells",
     ("judged", "floor_acts", "floor_physics")),
    ("HS-19", "the reducer on the real pancake", ("judged", "reducer_pancake")),
    ("HS-20", "the compiled ghost-zone source tracer case", ("judged", "tracer_ghost_source")),
    ("HS-21", "the compiled removed-child periodic seam case", ("judged", "tracer_removed_child_seam")),
    ("HS-22", "the compiled right-face tracer case", ("judged", "tracer_right_face")),
    ("HS-23", "the verifier, chunk adapter and cap on real dumps: integrity, time and space",
     ("judged", "real_dump_checks")),
)
# HS-17 is the table-free one-zone check (onezone_runs); HS-19 is judged by
# t1/reducer_pancake.py through the Enzo snapshot reader (source notes §37). HS-20 to HS-22 are
# judged from the diagnostic build's decision record (t1/leaf_record.py); until the build
# carries that record their runs write none and the judges fail.
# Test 4's precedence: the phi_c rule needs test 4's conservation (Q-04), so a real Q-04 failure
# also fails HS-16, and T1 then stops for Peter rather than taking the fallback.
QUALIFICATION = (
    ("Q-01", "the diagnostic build matches the patched build", ("judged", "diag_counts")),
    ("Q-02", "floor test 1, the patch marks where the floor acted", ("judged", "floor_acts", "marking")),
    ("Q-03", "floor test 2, the no-floor control", ("judged", "no_floor_control")),
    ("Q-04", "floor test 4, phi conserved in mixing", ("judged", "mixing_leakage", "conservation")),
    ("Q-05", "floor test 5, refinement: conserved", ("judged", "refine_derefine", "conservation")),
    ("Q-06", "floor test 5, refinement: flags kept", ("judged", "refine_derefine", "sticky")),
    ("Q-07", "floor test 5, refinement: derefined", ("judged", "refine_derefine", "derefined")),
    ("Q-08", "floor test 6, 1 and 8 ranks identical", ("judged", "mpi_1_and_8", "identical")),
    ("Q-09", "floor test 7, restart identical", ("judged", "restart")),
)


def _verdict(rec, path):
    x = rec
    for k in path:
        if not isinstance(x, dict) or k not in x:
            return None
        x = x[k]
    if isinstance(x, dict):
        x = x.get("verdict")
    return x is True


def stage_a_gates(a):
    """Each gate's result from stage A's record, recomputed from its verdicts, and the outcome:
    "stop_for_peter" if any hard stop failed (checked first), "fallback" if every hard stop
    passed and a qualification test failed (plan §6.2; stage B does not run), "stage_b"
    otherwise."""
    hard = {i: {"what": w, "passed": _verdict(a, p)} for i, w, p in HARD_STOPS}
    qual = {i: {"what": w, "passed": _verdict(a, p)} for i, w, p in QUALIFICATION}
    if not all(v["passed"] for v in hard.values()):
        outcome = "stop_for_peter"
    elif not all(v["passed"] for v in qual.values()):
        outcome = "fallback"
    else:
        outcome = "stage_b"
    return {"hard_stops": hard, "qualification": qual, "outcome": outcome,
            "failed": sorted(i for i, v in {**hard, **qual}.items() if not v["passed"])}


def stage_b_gate(a, args, now, record_sha):
    """Stage B runs only on the completed stage A record of this attempt: its digest is the one
    stage A printed (`--stage-a-sha256`), its attempt id and manifest digest are the current
    manifest's, every required binary is in the binding, the patches, binaries and commit are
    the same now, its inputs are the ones given now, test 4 froze phi_c by the approved rule,
    and `--phi-c` equals it. Returns the reason to stop, or None."""
    manifest, manifest_sha = getattr(args, "attempt", (None, None))
    expected = getattr(args, "stage_a_sha256", None)
    if not expected or record_sha != expected:
        return "the stage A record is not the one named by --stage-a-sha256"
    if not manifest or a.get("attempt_id") != manifest.get("attempt_id") \
            or a.get("attempt_sha256") != manifest_sha:
        return "the stage A record is from another attempt"
    if a.get("completed") is not True:
        return "the stage A record is incomplete"
    if not now.get("commit") or a.get("binding") != now or manifest.get("binding") != now \
            or sorted(now.get("binaries", {})) != sorted(list(runmod.ENZO_BUILDS) + ["music", "onezone"]):
        return "the stage A record is from another build, patch or commit, or a build is missing"
    given = runmod.input_identity(args)
    if a.get("inputs") != given or manifest.get("inputs") != given:
        return "stage A ran with other inputs"
    g = stage_a_gates(a)
    if g["outcome"] == "stop_for_peter":
        return "a hard stop failed in stage A (" + ", ".join(
            i for i in g["failed"] if i.startswith("HS")) + "); stop for Peter"
    if g["outcome"] == "fallback":
        return "the patch is not qualified (" + ", ".join(g["failed"]) + "); plan §6.2's " \
               "fallback applies and stage B does not run"
    if (a.get("gates") or {}).get("outcome") != "stage_b" or a.get("outcome") != "stage_b":
        return "the stage A record's own outcome is not stage_b (" + str(a.get("outcome")) + ")"
    phi_c = getattr(args, "phi_c", None)
    rule = (a.get("judged", {}).get("mixing_leakage") or {}).get("phi_c") or {}
    if not rule.get("verdict") or rule.get("chosen") is None:
        return "test 4 froze no phi_c (" + str(rule.get("why")) + "); stop for Peter"
    if phi_c is None or float(phi_c) != float(rule["chosen"]):
        return f"--phi-c {phi_c} is not the frozen {rule['chosen']}"
    return None


def run_stage(stage, args, execute, out, progress=None):
    """One stage's runs and judgement. `progress(rec)`, when given, is called with the record so
    far after each run and each judged part, so a stop part-way leaves what was done on disk."""
    progress = progress or (lambda rec: None)
    rec = {"runs": [], "binding": runmod.cap().bounded("the binding", binding)}
    if stage == "B":
        a, record_sha = runmod.read_json_bytes(f"{out}/record-stageA.json")
        why = stage_b_gate(a, args, rec["binding"], record_sha)
        if why:
            raise SystemExit(f"stage B stops: {why}")
        if not a["judged"].get("diag_counts"):
            raise SystemExit("the diagnostic build did not match the patched build on both "
                             "equivalence checks; stage B stops")
        args.pulse = runmod.pulse_window(a["judged"])
        rec["pulse"] = args.pulse
        rec["phi_c"] = args.phi_c
    for name, build, ranks, tag, params, restart in runmod.plan_runs(
            stage, phi_c=args.phi_c if stage == "B" else None,
            pulse=getattr(args, "pulse", None)):
        rec["runs"].append(run_one(name, build, ranks, tag, params, restart, args, out))
        progress(rec)
    if stage == "A":
        rec["reducer_tests"] = reducer_tests(execute, out)
        progress(rec)
        check, rec["step0"] = onezone_runs(args, out)
        progress(rec)
        def judging(p):
            rec["judging"] = p          # an incomplete checkpoint; never read by the gates
            progress(rec)
        rec["judged"] = runmod.cap().bounded("judging stage A", judge_stage_a, rec["runs"],
                                             progress=judging)
        rec["judging"] = {"complete": True, "judged_parts": sorted(rec["judged"])}
        rec["judged"]["grackle_check"] = check
        samples = rec["judged"].pop("_round_trip_samples", {})
        progress(rec)
        rec["judged"]["round_trip"] = runmod.cap().bounded("the yt round trip", round_trips, samples)
        progress(rec)
        rec["judged"]["reducer_pancake"] = runmod.cap().bounded(
            "the reducer on the pancake", reducer_pancake, samples.get("pancake", (False, []))[0], args,
            rec["runs"])
        progress(rec)
        rec["gates"] = stage_a_gates(rec)
    else:
        rec.update(runmod.cap().bounded("judging stage B", _judge_stage_b, rec, a, args, progress))
    return rec


def _pulse_leg(name, rec, args, kw):
    """One pulse leg's whole judgement (Dots ebd2125 fifth review, item 3). The sample contract:
    the cycle-0 baseline, the run's own end, and an output at or after the pulse's end (the
    first output after the pulse is the judged one); the event log matched to those samples;
    no floor action outside the window, checked first on both legs. Every result carries
    `evidence` (`pulse_evidence`): only "complete" can count as a measured pass or a measured
    qualification failure."""
    t0, t_end = args.pulse
    key = (name, "diag", 8, "")
    d = dumps_of(name, "diag", 8, diag=True)
    end = intended_end(name, "diag", "", kw)
    contract = {"required": required_samples(name, "diag", "", kw), "end": end,
                "after_pulse": t_end}
    ok = (leg_ok(rec["runs"], key) and evaluate.reaches(d, **end)
          and covers(d, contract["required"]) and any(x["time"] >= t_end for x in d))
    if not ok:
        return {"verdict": False, "evidence": "missing", "why": "the leg failed, stopped early or "
                "lacks a required sample (baseline, end or the output after the pulse)",
                "contract": contract}, d
    # one streaming pass, keeping no event (Dots' 05:41 UTC review, item 6)
    try:
        S = evaluate.pulse_window_summary(runmod.run_dir(name, "diag", 8), 8, d, t0, t_end)
    except (OSError, ValueError) as e:            # no log, or a malformed one: not judged
        return {"verdict": None, "evidence": "missing", "why": f"floor event log: {e}"}, d
    if S["outside"]:
        return {"verdict": False, "evidence": "floor_outside_window",
                "why": "the floor acted outside the pulse window",
                "outside": S["outside_examples"], "outside_count": S["outside"]}, d
    # both legs: the floor must have acted in the window, by the log's own valid events
    # (evaluate.valid_events: on active uncovered cells, zero-active events allowed beside them,
    # source notes §41), each with a valid finite marking (Dots' 20:32 UTC review item 6; no new
    # threshold); an empty or invalid series beside a
    # positive marked mass is contradictory evidence, never judged (Dots' 21:05 UTC review)
    if not S["inside"] or not (S["inside_valid"] > 0 and S["inside_other"] == 0):
        return {"verdict": None, "evidence": "missing", "events_in_window": S["inside"],
                "why": "no valid floor event in the pulse window" if not S["inside"] else
                       "a floor event in the pulse window is not a valid action"}, d
    if S["inside_unmarked"]:
        return {"verdict": None, "evidence": "missing", "events_in_window": S["inside"],
                "why": "a floor event in the pulse window is not validly marked"}, d
    if name == "pulse_traced":
        res = evaluate.pulse_traced_from_summary(d, t_end, S)
    else:
        res = evaluate.pulse_untraced(d, t_end, args.phi_c)
    res = dict(res)
    res["evidence"] = pulse_evidence(name, res)
    return res, d


def _finite_positive(x):
    try:
        return math.isfinite(float(x)) and float(x) > 0
    except (TypeError, ValueError):
        return False


def _finite(x):
    try:
        return math.isfinite(float(x))
    except (TypeError, ValueError):
        return False


def pulse_evidence(name, res):
    """"complete" only when the evaluator measured what the test needs; anything else is
    "unevaluable", a stop for Peter, never a fallback (Dots' 20:46 UTC review item 1):
    - traced: an exact True or False verdict, at least one event in the window, at least one
      exposed tracer, and every exposed tracer present at the next output (a missing one is not
      a measured flag);
    - untraced: an exact verdict, a finite positive floored mass, and a finite missed fraction
      and colour recovery."""
    if not isinstance(res, dict) or not isinstance(res.get("verdict"), bool):
        return "unevaluable"
    if res.get("outside"):
        return "floor_outside_window"
    if name == "pulse_traced":
        good = (isinstance(res.get("events"), int) and res["events"] > 0
                and isinstance(res.get("tracers"), int) and res["tracers"] > 0
                and res.get("missing") == [])
    else:
        good = (_finite_positive(res.get("floored_mass")) and _finite(res.get("missed_fraction"))
                and _finite(res.get("colour_recovery")))
    return "complete" if good else "unevaluable"


def _judge_stage_b(rec, a, args, progress=None):
    """Stage B's judging, held to the cap by its caller; each leg's whole evaluation guarded,
    and the record kept on disk after each leg."""
    progress = progress or (lambda r: None)
    kw = {"phi_c": args.phi_c, "pulse": tuple(args.pulse)}
    b = {}
    for name in ("pulse_traced", "pulse_untraced"):
        try:
            b[name], d = _pulse_leg(name, rec, args, kw)
        except Exception as e:
            b[name], d = {"verdict": False, "evidence": "missing",
                          "why": f"could not judge: {type(e).__name__}: {e}"}, None
        if name == "pulse_untraced":
            b["leakage_beside"] = judged(lambda: evaluate.leakage(d), []) if d else None
        rec["judged"] = b
        progress(rec)
    rec["judged"] = b
    # Missing or inconclusive evidence, or the floor acting outside the window, is a stop for
    # Peter with its cause kept, never a fallback (Dots' 20:23 UTC review item 2).
    missing = {n: {"evidence": b[n].get("evidence"), "why": b[n].get("why")}
               for n in ("pulse_traced", "pulse_untraced") if b[n].get("evidence") != "complete"}
    if missing:
        rec["outcome"], rec["stop_causes"] = "stop_for_peter", missing
        rec["patch_accepted"], rec["tests_1_to_8"] = None, None
        return {k: rec[k] for k in ("judged", "patch_accepted", "tests_1_to_8", "outcome",
                                    "stop_causes")}
    r18 = tests_1_to_8(a["judged"], b)
    u = b["pulse_untraced"]
    t9 = (u["verdict"], float(u["missed_fraction"]))        # both measured: evidence is complete
    rec["patch_accepted"] = judge.patch_accepted(r18, t9)
    rec["tests_1_to_8"] = r18
    rec["outcome"] = "patch_accepted" if _accepted(rec["patch_accepted"]) else "fallback"
    return {k: rec[k] for k in ("judged", "patch_accepted", "tests_1_to_8", "outcome")}


def _accepted(v):
    return (v.get("verdict") if isinstance(v, dict) else v) is True
