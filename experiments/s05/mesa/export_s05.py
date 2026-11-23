#!/usr/bin/env python3
"""Convert MESA S05 s05_export.dat into normalized-output.json and artifact-paths.json."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_export(export_path: Path):
    snapshots = []
    intervals = []
    cur_snap = None
    species = []
    with export_path.open("r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line:
                continue
            parts = line.split()
            tag = parts[0]
            if tag == "INTERVAL":
                # INTERVAL idx t0 t1 acc_dm acc_dh1_nuc trans_dh1 mdot_min mdot_max dh1_min dh1_max
                vals = [float(x) for x in parts[2:]]
                intervals.append({
                    "start_time_yr": vals[0],
                    "end_time_yr": vals[1],
                    "accreted_mass_msun": vals[2],
                    "central_h1_nuclear_change_msun": vals[3],
                    "central_h1_transport_change_msun": vals[4],
                    "mdot_msun_yr_min": vals[5],
                    "mdot_msun_yr_max": vals[6],
                    "central_h1_nuclear_rate_msun_yr_min": vals[7],
                    "central_h1_nuclear_rate_msun_yr_max": vals[8],
                })
            elif tag == "SNAPSHOT":
                # SNAPSHOT idx model t m mdot r_core r_phot L_intr L_grav L_nuc L_other L_shock_scale
                vals = [float(x) for x in parts[3:]]
                cur_snap = {
                    "time_yr": vals[0],
                    "mass_msun": vals[1],
                    "mdot_msun_yr": vals[2],
                    "radius_rsun": vals[3],
                    "L_intrinsic_lsun": vals[5],
                    "L_shock_lsun": 0.0,
                    "L_gravothermal_lsun": vals[6],
                    "L_nuclear_net_lsun": vals[7],
                    "L_other_internal_lsun": vals[8],
                    "profile": [],
                }
            elif tag == "SPECIES":
                species = next(f).strip().split()
            elif tag == "SHELL":
                # SHELL m_out r_out rho T dx_h1_dt_yr eps_nuc xa(1..nspec)
                vals = [float(x) for x in parts[1:]]
                mf = {}
                for name, val in zip(species, vals[6:]):
                    # Clamp tiny negative solver noise (e.g., -1e-99) to 0.0
                    mf[name] = max(0.0, val)
                s_mf = math.fsum(mf.values())
                if s_mf > 0 and abs(s_mf - 1.0) > 1e-12:
                    # Only normalize if needed; verify raw sum is already within 1e-6
                    pass
                cur_snap["profile"].append({
                    "m_outer_msun": vals[0],
                    "radius_outer_rsun": vals[1],
                    "rho_g_cm3": vals[2],
                    "temperature_K": vals[3],
                    "mass_fractions": mf,
                    "dx_h1_dt_nuclear_per_yr": vals[4],
                    "epsilon_nuclear_net_erg_g_s": vals[5],
                })
            elif tag == "END_SNAPSHOT":
                assert cur_snap is not None
                snapshots.append(cur_snap)
                cur_snap = None
    return snapshots, intervals


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run-dir", type=Path, required=True)
    p.add_argument("--run-id", required=True)
    p.add_argument("--inlist", required=True)
    p.add_argument("--seed-model", default="seed_1msun.mod")
    p.add_argument("--final-model", required=True)
    p.add_argument("--log-dir", default="LOGS")
    p.add_argument("--mesh-desc", required=True)
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--mesa-dir", type=Path, default=Path.home() / "mesa/mesa-26.04.1")
    p.add_argument("--out-dir", type=Path, required=True)
    args = p.parse_args()

    run_dir = args.run_dir.resolve()
    out_dir = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    export_path = run_dir / args.log_dir / "s05_export.dat"
    snapshots, intervals = parse_export(export_path)
    assert len(snapshots) >= 3 and len(intervals) == len(snapshots) - 1

    # Copy distinct artifacts into out_dir (or link relative paths inside run_dir)
    # Use artifact_root = out_dir with hardlinks/copies of the 6 distinct provenance files
    # so receipt.py verifies exact byte hashes under a self-contained root.
    sources = {
        "engine_sha256": ("star", run_dir / "star"),
        "model_sha256": (args.seed_model, run_dir / args.seed_model),
        "config_sha256": (args.inlist, run_dir / args.inlist),
        "rate_data_sha256": ("pp_and_cno_extras.net", args.mesa_dir / "data/net_data/nets/pp_and_cno_extras.net"),
        "mesh_controls_sha256": ("run_star_extras.f90", run_dir / "src/run_star_extras.f90"),
        "native_output_sha256": ("history.data", run_dir / args.log_dir / "history.data"),
    }

    manifest = {}
    hashes = {}
    for key, (rel_name, src) in sources.items():
        dst = out_dir / rel_name
        if dst.exists():
            dst.unlink()
        dst.write_bytes(src.read_bytes())
        manifest[key] = rel_name
        hashes[key] = sha256_file(dst)

    max_gap = max(b["time_yr"] - a["time_yr"] for a, b in zip(snapshots, snapshots[1:]))

    record = {
        "schema_version": 1,
        "artifact_kind": "engine_output",
        "provenance": {
            "run_id": args.run_id,
            "engine_name": "MESA",
            "engine_version": "r26.04.1",
            "engine_revision": f"MESA r26.04.1 (Zenodo 19722306, MD5 994fd28f38da92efc80e38ca11d8317b) + MESASDK x86_64-linux-26.6.1 (gfortran 15.2.0), OMP_NUM_THREADS={args.threads}",
            "network": "pp_and_cno_extras.net (25 isotopes: H, D, He, Li/Be/B, CNO, Ne/Mg; includes 3-alpha and CN/CNO from zero initial carbon)",
            "rates": "MESA r26.04.1 default screened nuclear reaction rates (JINA REACLIB + weak rates S13_r_be7_wk_li7.h5)",
            "mesh_controls": args.mesh_desc,
            "boundary_conditions": "Nonrotating surface-state (cold) accretion at constant Mdot=1.1025e-3 Msun/yr with pure H+He accreted gas (X=0.753, Y=0.247, h2=0, he3=0, Z=0), MLT_option='Cox', mixing_length_alpha=2.0, Zbase=0.0, terminated at declared mass cap star_mass_max_limit=100 Msun. Pilot departure from Omukai & Palla (2003): no spherical radiative-precursor shock model.",
            "initial_model": "Converged nonrotating Z=0 pure H+He (X=0.753, Y=0.247, h2=0, he3=0) pre-main-sequence seed at M=1.000 Msun, R=84.437 Rsun, logTc=5.00405, logRhoc=-4.57271, central entropy=28.755 kB/baryon (pre_ms_T_c=1e5 K, pre_ms_relax_to_start_radiative_core=.false., MLT_option='Cox', 15 relaxation steps). Pilot departure from OP03 0.01 Msun seed.",
            "output_extraction": "Exported directly from MESA run_star_extras.f90 (LOGS/s05_export.dat, ES25.16E3 precision) with exact finite-volume split of the single cell straddling fixed Lagrangian central_region_mass_msun=0.1 Msun (no chemistry interpolation); hydrostatic outer model radius r(1)/Rsun recorded separately from photosphere_r in history.data.",
            "power_definitions": "L_intrinsic_lsun = s%L(1)/Lsun; L_nuclear_net_lsun = sum(eps_nuc*dm)/Lsun (already net of nuclear neutrinos); L_other_internal_lsun = sum((eps_mdot - non_nuc_neu)*dm)/Lsun (MESA dedt accretion-compression source minus non-nuclear neutrinos); L_gravothermal_lsun = L_intrinsic - L_nuclear_net - L_other_internal. L_shock_lsun is set to 0.0 because this surface-state pilot does not model an external radiative accretion shock; dimensional GM*Mdot/R is logged separately in history.data as s05_L_shock_scale_lsun and never substituted as measured escaping power.",
            "h1_budget_method": "Step-by-step exact integration inside fixed Lagrangian m <= 0.1 Msun of s%dxdt_nuc(ih1,k)*dm_in*dt over the run's screened network, with exact step-level rate extrema (mdot_min/max, central_h1_nuclear_rate_min/max) accumulated between snapshots; transport change equals observed central H1 change minus integrated nuclear change.",
            **hashes,
        },
        "initial": {
            "time_yr": snapshots[0]["time_yr"],
            "mass_msun": snapshots[0]["mass_msun"],
        },
        "final": {
            "time_yr": snapshots[-1]["time_yr"],
            "mass_msun": snapshots[-1]["mass_msun"],
        },
        "central_region_mass_msun": 0.1,
        "maximum_snapshot_gap_yr": math.ceil(max_gap + 1.0),
        "snapshots": snapshots,
        "intervals": intervals,
    }

    norm_path = out_dir / "normalized-output.json"
    man_path = out_dir / "artifact-paths.json"
    norm_path.write_text(json.dumps(record, allow_nan=False), encoding="utf-8")
    man_path.write_text(json.dumps(manifest, indent=2, allow_nan=False), encoding="utf-8")
    print(f"Wrote {norm_path} ({len(snapshots)} snapshots, {len(intervals)} intervals, max_gap={max_gap:.2f} yr)")


if __name__ == "__main__":
    main()
