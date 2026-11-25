#!/usr/bin/env python3
"""Convert an S06 MESA run (LOGS/s05_export.dat with DIAG lines) to schema version 2.

The shared record lines are parsed by the S05 exporter, unchanged.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "s05_export", Path(__file__).resolve().parents[1]/"s05"/"mesa"/"export_s05.py")
_s05 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_s05)


def parse(path: Path):
    snapshots, intervals = _s05.parse_export(path)
    diag, mixing = [], []
    with path.open(encoding="utf-8") as f:
        for line in f:
            parts = line.split()
            if not parts:
                continue
            if parts[0] == "DIAG":
                diag.append([float(x) for x in parts[2:]])
            elif parts[0] == "INTERVAL":
                vals = [float(x) for x in parts[2:]]
                if len(vals) < 10:
                    raise ValueError("INTERVAL line lacks the mixing term")
                mixing.append(vals[9])
    if len(diag) != len(snapshots) or len(mixing) != len(intervals):
        raise ValueError(f"{len(snapshots)} snapshots, {len(diag)} DIAG; "
                         f"{len(intervals)} intervals, {len(mixing)} mixing terms")
    for s, (emax, eerr, nuc, mix) in zip(snapshots, diag):
        s["L_shock_lsun"] = None
        s["L_shock_status"] = "unavailable_no_shock_model"
        s["max_rel_energy_error"], s["run_energy_error_erg"] = emax, eerr
        s["run_h1_nuclear_msun"], s["run_h1_mixing_msun"] = nuc, mix
    for d, m in zip(intervals, mixing):
        d["central_h1_mixing_change_msun"] = m
    return snapshots, intervals


def provenance(args, run, hashes):
    return {
        "run_id": args.run_id, "engine_name": "MESA", "engine_version": "r26.04.1",
        "engine_revision": f"MESA r26.04.1 (Zenodo 19722306, MD5 994fd28f38da92efc80e38ca11d8317b) + MESASDK x86_64-linux-26.6.1, OMP_NUM_THREADS={args.threads}",
        "network": "pp_and_cno_extras.net (25 isotopes; 3-alpha and CN/CNO from zero initial carbon)",
        "rates": "MESA r26.04.1 default screened nuclear reaction rates",
        "mesh_controls": args.mesh_desc,
        "boundary_conditions": "Cold surface-state accretion, no shock or precursor; history: "+args.history,
        "initial_model": args.initial_model,
        "output_extraction": "run_star_extras.f90 s05_export.dat; one cell split at 0.1 Msun, no chemistry interpolation; outer model radius, not photosphere",
        "power_definitions": "L_intrinsic = L(1); L_nuclear_net = sum(eps_nuc dm); L_other_internal = sum((eps_mdot - non_nuc_neu) dm); L_gravothermal = the difference. L_shock_lsun is null and L_shock_status says why: this model has no shock. Energy error is MESA error_in_energy_conservation / (L dt), the largest of any step so far.",
        "h1_budget_method": "step integration of dxdt_nuc in m <= 0.1 Msun; mixing is MESA's own dxdt_mix, exported separately from transport",
        **hashes}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run-dir", type=Path, required=True)
    p.add_argument("--run-id", required=True)
    p.add_argument("--inlist", default="inlist_run")
    p.add_argument("--final-model", required=True)
    p.add_argument("--mesh-desc", required=True)
    p.add_argument("--history", required=True)
    p.add_argument("--initial-model", default="S05 inlist_seed recipe, 1.000 Msun pure H+He pre-main-sequence, X=0.753, Y=0.247, no D or He3, Z=0")
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--mesa-dir", type=Path, default=Path.home()/"mesa/mesa-26.04.1")
    p.add_argument("--out-dir", type=Path, required=True)
    a = p.parse_args()
    run, out = a.run_dir.resolve(), a.out_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    snaps, ints = parse(run/"LOGS"/"s05_export.dat")
    sources = {
        "engine_sha256": ("star", run/"star"),
        "model_sha256": ("seed_1msun.mod", run/"seed_1msun.mod"),
        "config_sha256": (a.inlist, run/a.inlist),
        "rate_data_sha256": ("pp_and_cno_extras.net", a.mesa_dir/"data/net_data/nets/pp_and_cno_extras.net"),
        "mesh_controls_sha256": ("run_star_extras.f90", run/"src/run_star_extras.f90"),
        "native_output_sha256": ("history.data", run/"LOGS/history.data")}
    manifest, hashes = {}, {}
    for key, (name, src) in sources.items():
        dst = out/name
        if dst.resolve() != src.resolve():
            dst.write_bytes(src.read_bytes())
        manifest[key], hashes[key] = name, _s05.sha256_file(dst)
    gap = max(b["time_yr"]-a_["time_yr"] for a_, b in zip(snaps, snaps[1:]))
    record = {"schema_version": 2, "artifact_kind": "engine_output",
              "provenance": provenance(a, run, hashes),
              "initial": {k: snaps[0][k] for k in ("time_yr", "mass_msun")},
              "final": {k: snaps[-1][k] for k in ("time_yr", "mass_msun")},
              "central_region_mass_msun": 0.1, "maximum_snapshot_gap_yr": math.ceil(gap+1.0),
              "snapshots": snaps, "intervals": ints}
    (out/"normalized-output.json").write_text(json.dumps(record, allow_nan=False), encoding="utf-8")
    (out/"artifact-paths.json").write_text(json.dumps(manifest, indent=2, allow_nan=False), encoding="utf-8")
    print(f"{a.run_id}: {len(snaps)} snapshots, {len(ints)} intervals, max gap {gap:.2f} yr")


if __name__ == "__main__":
    main()
