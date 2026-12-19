"""T1's two stages as `t1/run.py` executes them: write each problem's parameter file in a fresh
directory, run Enzo, read its dumps and judge them (run sheet t1.md step 4).

Stage A: floor tests 1 to 7 and the diagnostic build's equivalence check, the tracer known-flow
tests, IC check (c) on MUSIC's 64^3 ICs, and the streaming decay test. It records the leakage
table that phi_c is frozen from and the pulse window for stage B. Stage B: floor tests 8 and 9
at the frozen phi_c, and the patch decision (`judge.patch_accepted`).

A failure to run is recorded as the test's failure with its log; nothing is retried. Written
here, run only on yixin after Peter approves T1."""
import json
import os
import shutil
import sys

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


def ic_inputs(d, args):
    """CAMB's table and gas state, MUSIC's ICs and the streaming boost, in directory d."""
    from experiments.stg04_3d.inputs import ic_pipeline as icp
    if not args.camb_path or args.x_h2 is None:
        raise SystemExit("ic_64 needs --camb-path (the M07 CAMB 2.0.5 build) and --x-h2")
    sys.path.insert(0, args.camb_path)
    import camb
    import h5py
    cfg = problems.ic64_config()
    out = runmod.cap().bounded("CAMB", icp.camb_outputs, camb, z=cfg.z_init)
    icp.write_camb_table(f"{d}/camb_z200.dat", out["table"])
    with open(f"{d}/music.conf", "w") as f:
        f.write(icp.music_config(cfg, f"{d}/camb_z200.dat", out["sigma8"], f"{d}/ics"))
    rec = {"camb": {k: v for k, v in out.items() if k != "table"},
           "music": runmod.execute([runmod.MUSIC_BINARY, f"{d}/music.conf"], d, f"{d}/music.log",
                                   RUN_TIMEOUT_S)}
    if rec["music"]["returncode"] != 0:
        return rec, None
    rec["boost"] = icp.apply_boost(h5py, f"{d}/ics/GridVelocities_x", icp.boost_code_units(cfg))
    gas = {"T": out["T_gas"], "x_e": out["x_e"], "x_h2": float(args.x_h2)}
    rec["gas_state"] = gas
    return rec, gas


def run_one(name, build, ranks, tag, params, restart, args, out):
    d = _fresh(runmod.run_dir(name, build, ranks, tag))
    rec = {"problem": name, "build": build, "ranks": ranks, "tag": tag, "dir": d}
    if restart:
        half = runmod.run_dir(name, build, ranks, "-half")
        last = collect.dump_paths(half)[-1]
        dest = os.path.join(d, os.path.basename(os.path.dirname(last)))
        shutil.copytree(os.path.dirname(last), dest)
        resumed = os.path.join(dest, os.path.basename(last))
        full = problems.enzo_params(name, build, **_kw(name, args))
        for key in ("StopTime", "CosmologyFinalRedshift"):
            if key in full:
                set_param(resumed, key, full[key])
        rec["run"] = runmod.execute(runmod.run_commands(name, build, ranks, restart_from=resumed), d,
                                    f"{d}/enzo.log", RUN_TIMEOUT_S)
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
    rec["run"] = runmod.execute(runmod.run_commands(name, build, ranks), d, f"{d}/enzo.log",
                                RUN_TIMEOUT_S)
    return rec


def _kw(name, args):
    if problems.REGISTRY[name][3] == "B":
        return {"phi_c": args.phi_c, "pulse": tuple(args.pulse)}
    return {}


def dumps_of(name, build, ranks, tag="", diag=False):
    return [collect.read_dump(p, diag=diag)
            for p in collect.dump_paths(runmod.run_dir(name, build, ranks, tag))]


def write_check_test(param_path, scratch, schema_kw=None, build=None, roles=("T3",)):
    """The write-time check test (plan section 4, T1) with Fletcher32, through the same verifier
    the runs use: the clean dump passes it in full (schema, Fletcher32 on every dataset, the
    no-step reload), and what it holds beyond the expected datasets is recorded so the schema's
    extras and item sizes are frozen from this real build; in a copy, one bit flipped inside one
    payload, which still opens, fails the verifier."""
    import h5py
    from experiments.stg04_3d.driver import enzo_verify as ev
    ex = lambda argv, cwd, timeout=3600, on_start=None: runmod.execute(
        argv, cwd, f"{cwd}.log", timeout)["returncode"]
    run_dir = os.path.dirname(os.path.dirname(param_path))
    observed = ev.observed_schema(h5py, param_path)
    build = build or runmod.sha256(runmod.enzo_binary("patched"))
    # The schema each run loads (driver.run --schema): bound to this build's hash and its role,
    # sizes as the build declares them and as this dump shows them (Dots ebd2125, item 1).
    frozen = {role: ev.freeze_schema(h5py, param_path, build, role, min_attributes=1)
              for role in roles}
    kw = dict(schema_kw or {}, extra=tuple(observed["extra"]))
    clean = ev.make_verifier(h5py, lambda p: run_dir, runmod.enzo_binary("patched"), 8, scratch,
                             ex, mode="fletcher32", schema_kw=kw)(param_path)
    copy_dir = os.path.join(scratch, "flipped", os.path.basename(os.path.dirname(param_path)))
    shutil.copytree(os.path.dirname(param_path), copy_dir)
    copy = os.path.join(copy_dir, os.path.basename(param_path))
    target = ev.grid_files(copy)[0]
    with h5py.File(target, "r") as f:
        grid0 = sorted(k for k in f.keys() if k.startswith("Grid"))[0]
        field0 = sorted(f[grid0].keys())[0]
    at = ev.flip_one_bit(h5py, target, f"{grid0}/{field0}")
    with h5py.File(target, "r") as f:
        opens = f"{grid0}/{field0}" in f
    problems = [p for p in ev.check_file(h5py, target, {}, ev.Schema(fields=(), extra=(field0,)),
                                         "fletcher32")
                if f"{grid0}/{field0}:" in p and "schema" not in p]
    ok = bool(clean) and opens and bool(problems)
    return {"verdict": ok, "why": "the clean dump passes the full verifier; the flipped bit is "
            "caught" if ok else "the clean dump failed or the flipped bit was not caught",
            "clean_problems": clean.problems[:10], "clean_hashes": clean.hashes,
            "restart": clean.restart, "observed_schema": observed, "frozen_schema": frozen,
            "flipped_at_byte": at,
            "flipped_problems": problems[:5]}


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


def require(rec, legs):
    """A judged result counts only when every run behind it finished, without timing out, at
    its intended end (Dots 739e160 second review, item 2)."""
    bad = [f"{k[0]} {k[1]} ranks={k[2]}{k[3]}" for k, ok in legs if not ok]
    if bad:
        return dict(rec, verdict=False, why="a contributing run failed, timed out or stopped "
                    "before its end: " + ", ".join(bad), legs_failed=bad)
    return rec


def judge_stage_a(runs):
    """Every judge of stage A, each counting only when every run behind it finished at its
    intended end."""
    legs = {}

    def leg(name, build, ranks, tag="", diag=False, kw=None):
        d = dumps_of(name, build, ranks, tag, diag=diag)
        end = intended_end(name, build, tag, kw) if name != "ic_64" else {}
        ok = leg_ok(runs, (name, build, ranks, tag)) and (not end or evaluate.reaches(d, **end))
        legs[(name, build, ranks, tag)] = ok
        return d, ok, end

    R = {}
    d, ok_f, _ = leg("floor_acts", "diag", 8, diag=True)
    try:
        events, until = evaluate.read_floor_events(runmod.run_dir("floor_acts", "diag", 8), 8)
        R["floor_acts"] = evaluate.floor_acts(d, **COLLAPSE, events=events, checked_until=until,
                                              finest_dx=finest_dx(COLLAPSE["max_level"]))
    except (OSError, ValueError) as e:
        R["floor_acts"] = {"verdict": False, "why": f"floor event log: {e}"}
    R["floor_acts"] = require(R["floor_acts"], [(("floor_acts", "diag", 8, ""), ok_f)])
    names = ("Density", "x-velocity", "y-velocity", "z-velocity", "TotalEnergy", "GasEnergy")
    for name, fields in (("diag_equivalence", names + ("Floor_Colour",)), ("diag_equivalence_kh", names)):
        a, ok_a, end = leg(name, "patched", 8)
        b, ok_b, _ = leg(name, "diag", 8, diag=True)
        R[name] = evaluate.compare_fields(a, b, fields, tracers=True, ok_a=ok_a, ok_b=ok_b, end=end)
    R["diag_counts"] = bool(R["diag_equivalence"]["verdict"] and R["diag_equivalence_kh"]["verdict"])
    paths = collect.dump_paths(runmod.run_dir("unchanged_hydro", "patched", 8))
    R["write_check"] = (write_check_test(paths[-1], _fresh(f"{runmod.OUT}/write-check"))
                        if paths else {"verdict": False, "why": "no dump"})
    for role, fz in (R["write_check"].get("frozen_schema") or {}).items():
        if R["write_check"]["verdict"]:                    # frozen only from a passing check
            with open(f"{runmod.OUT}/schema-{role}.json", "w") as f:
                json.dump(fz, f, indent=1)
    d, ok_n, _ = leg("no_floor_control", "patched", 8)
    R["no_floor_control"] = require(evaluate.no_floor_control(d), [(("no_floor_control", "patched", 8, ""), ok_n)])
    a, ok_a, end = leg("unchanged_hydro", "patched", 8)
    b, ok_b, _ = leg("unchanged_hydro", "unpatched", 8)
    R["unchanged_hydro"] = evaluate.compare_fields(a, b, names, ok_a=ok_a, ok_b=ok_b, end=end)
    c1, ok1, end = leg("two_rank_clamp", "diag", 1, diag=True)
    c2, ok2, _ = leg("two_rank_clamp", "diag", 2, diag=True)
    R["two_rank_clamp"] = evaluate.clamp_counters(c1, c2, ok1, ok2, end=end)  # diagnostic only
    m, ok_m, _ = leg("mixing_leakage", "diag", 8, diag=True)
    k = [(("mixing_leakage", "diag", 8, ""), ok_m)]
    R["mixing_leakage"] = {"conservation": require(evaluate.conservation(m), k),
                           "leakage": evaluate.leakage(m), "sticky": require(evaluate.sticky(m), k)}
    rd, ok_r, _ = leg("refine_derefine", "diag", 8, diag=True)
    k = [(("refine_derefine", "diag", 8, ""), ok_r)]
    R["refine_derefine"] = {"conservation": require(evaluate.conservation(rd), k),
                            "sticky": require(evaluate.sticky(rd), k),
                            "derefined": require(evaluate.derefined(rd), k)}
    m1, ok1, end = leg("mpi_1_and_8", "diag", 1, diag=True)
    m8, ok8, _ = leg("mpi_1_and_8", "diag", 8, diag=True)
    R["mpi_1_and_8"] = {"identical": evaluate.mpi_ranks(m1, m8, ok1, ok8, end=end),
                        "conservation_8": require(evaluate.conservation(m8),
                                                  [(("mpi_1_and_8", "diag", 8, ""), ok8)])}
    for name, build, diag, positions in (("restart", "diag", True, False),
                                         ("tracer_restart", "patched", False, True)):
        full, ok_u, _ = leg(name, build, 8, diag=diag)
        _, ok_h, _ = leg(name, build, 8, "-half", diag=diag)
        res, ok_s, _ = leg(name, build, 8, "-resumed", diag=diag)
        r = (evaluate.restarted(full[-1], res[-1], positions=positions) if full and res else
             {"verdict": False, "why": "no final dump"})
        R[name] = require(r, [((name, build, 8, ""), ok_u), ((name, build, 8, "-half"), ok_h),
                              ((name, build, 8, "-resumed"), ok_s)])
    pc, ok_p, _ = leg("pancake", "patched", 8)
    R["pancake"] = require(evaluate.pancake_positions(pc, 32, problems.PANCAKE_Z_COLLAPSE),
                           [(("pancake", "patched", 8, ""), ok_p)])
    pf, ok_pf, _ = leg("periodic_flow", "patched", 8)
    R["periodic_flow"] = require(evaluate.periodic_flow(pf), [(("periodic_flow", "patched", 8, ""), ok_pf)])
    ic, ok_ic, _ = leg("ic_64", "patched", 8)
    R["ic_64"] = require(evaluate.ic_energy(ic[0]) if ic else {"verdict": False, "why": "no initial dump"},
                         [(("ic_64", "patched", 8, ""), ok_ic)])
    sd, ok_sd, _ = leg("streaming_decay", "patched", 1)
    R["streaming_decay"] = require(evaluate.streaming_decay(sd), [(("streaming_decay", "patched", 1, ""), ok_sd)])
    R["legs"] = {" ".join(map(str, k)): v for k, v in legs.items()}
    return R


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


def run_stage(stage, args, execute, out):
    rec = {"runs": []}
    if stage == "B":
        with open(f"{out}/record-stageA.json") as f:
            a = json.load(f)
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
    if stage == "A":
        rec["judged"] = runmod.cap().bounded("judging stage A", judge_stage_a, rec["runs"])
    else:
        rec.update(runmod.cap().bounded("judging stage B", _judge_stage_b, rec, a, args))
    return rec


def _judge_stage_b(rec, a, args):
    """Stage B's judging, held to the cap by its caller."""
    t0, t_end = args.pulse
    kw = {"phi_c": args.phi_c, "pulse": tuple(args.pulse)}
    b = {}
    for name in ("pulse_traced", "pulse_untraced"):
        d = dumps_of(name, "diag", 8, diag=True)
        end = intended_end(name, "diag", "", kw)
        ok = leg_ok(rec["runs"], (name, "diag", 8, "")) and evaluate.reaches(d, **end)
        try:
            ev, _ = evaluate.read_floor_events(runmod.run_dir(name, "diag", 8), 8)
        except (OSError, ValueError) as e:
            b[name] = {"verdict": False, "why": f"floor event log: {e}"}
            continue
        if name == "pulse_traced":
            r = evaluate.pulse_traced(d, t_end, events=ev, t_start=t0)
        else:
            outside = evaluate.outside_window(ev, t0, t_end)
            r = (evaluate.pulse_untraced(d, t_end, args.phi_c) if not outside else
                 {"verdict": False, "why": "the floor acted outside the pulse window",
                  "outside": outside[:10]})
            b["leakage_beside"] = evaluate.leakage(d) if d else None
        b[name] = require(r, [((name, "diag", 8, ""), ok)])
    rec["judged"] = b
    r18 = tests_1_to_8(a["judged"], b)
    t9 = (bool(b["pulse_untraced"]["verdict"]), float(b["pulse_untraced"].get("missed_fraction", 1.0)))
    rec["patch_accepted"] = judge.patch_accepted(r18, t9)
    rec["tests_1_to_8"] = r18
    return {k: rec[k] for k in ("judged", "patch_accepted", "tests_1_to_8")}
