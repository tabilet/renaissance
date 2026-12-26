"""The initial-condition pipeline that T1's IC checks and every later run use (plan section 1;
prep plan §3.2): CAMB 2.0.5 (the M07 build) writes the transfer table at z_init and reports
sigma_8, T_gas and x_e; MUSIC v2 reads the table and writes Enzo's IC files; the streaming
boost is added to the gas velocity file in Enzo's own velocity units; MUSIC's stored white noise
is read back for the mode-by-mode check.

Written for yixin, not run here. CAMB, h5py and MUSIC are used only through the arguments the
caller passes (the `camb` module, an `h5py`-like module, file paths), so the tests here run the
same code on stand-ins. Nothing in this file downloads, installs or starts a process."""
import math
import os
import struct

import numpy as np

from experiments.stg04_3d.common import clock
from experiments.stg04_3d.inputs import streaming

A_S = 2.10e-9            # plan section 1, at k = 0.05 / Mpc
N_S = 0.965
PIVOT_MPC = 0.05
Y_HE = 0.245
K_MAX_H_PER_MPC = 1200.0  # ic_settings' k_max

# CAMB's transfer output, in the column order MUSIC v2's camb_file reader takes
# (plugins/transfer_camb.cc:73-85 at e66441e): k/h, cdm, baryon, photon, nu, mass_nu, total,
# no_nu, total_de, Weyl, v_cdm, v_b, v_b - v_cdm.
CAMB_COLUMNS = ("k/h", "delta_cdm", "delta_baryon", "delta_photon", "delta_nu", "delta_mass_nu",
                "delta_tot", "delta_nonu", "delta_tot_de", "Weyl", "v_newtonian_cdm",
                "v_newtonian_baryon", "v_baryon_cdm")


def camb_params(camb, cosmo=clock.PLAN, z=200.0):
    """CAMB's parameters for the plan's cosmology, with matter power and transfers at z."""
    p = camb.CAMBparams()
    p.set_cosmology(H0=cosmo.H0, ombh2=cosmo.ombh2, omch2=cosmo.omch2, TCMB=cosmo.T_cmb,
                    YHe=Y_HE, nnu=clock.N_EFF, mnu=0.0, omk=0.0)
    p.InitPower.set_params(As=A_S, ns=N_S, pivot_scalar=PIVOT_MPC)
    p.Reion.Reionization = False
    p.WantCls = p.Want_CMB = False
    h = cosmo.H0 / 100.0
    p.set_matter_power(redshifts=sorted({float(z), 0.0}, reverse=True),
                       kmax=K_MAX_H_PER_MPC * h * 1.05)
    return p


def camb_outputs(camb, cosmo=clock.PLAN, z=200.0):
    """Runs CAMB once and returns the transfer table at z (13 columns, k in h/Mpc), sigma_8 at
    z = 0, and T_gas and x_e at z from CAMB's recombination (RECFAST), the plan's sources for
    the IC generator's sigma_8 entry and the initial gas state's T and x_e."""
    res = camb.get_results(camb_params(camb, cosmo, z))
    version = getattr(camb, "__version__", None)
    if version != "2.0.5":
        raise ValueError(f"CAMB 2.0.5 required, found {version}")
    tr = res.get_matter_transfer_data()
    data = np.asarray(tr.transfer_data, float)       # (13, nk, nz)
    if data.shape[0] != len(CAMB_COLUMNS):
        raise ValueError(f"CAMB transfer data has {data.shape[0]} columns, expected 13")
    iz = int(np.argmin(np.abs(np.asarray(tr.transfer_z, float) - z)))
    if abs(float(tr.transfer_z[iz]) - z) > 1e-6:
        raise ValueError(f"no CAMB transfer at z = {z}")
    table = data[:, :, iz].T                           # (nk, 13)
    if table[-1, 0] < K_MAX_H_PER_MPC:
        raise ValueError(f"CAMB table stops at k = {table[-1, 0]:g} h/Mpc")
    sigma8 = float(np.atleast_1d(res.get_sigma8_0())[0])
    ev = res.get_background_redshift_evolution([z], ["x_e", "T_b"], format="dict")
    # CAMB's own sigma_8 and linear matter power at z, for IC check (a) against the table
    # (inputs/music_check.check_a), which reads the written table back independently
    zs = np.asarray(res.transfer_redshifts, float)
    s8 = np.atleast_1d(res.get_sigma8())
    jz = int(np.argmin(np.abs(zs - z)))
    if abs(zs[jz] - z) > 1e-6 or len(s8) != len(zs):
        raise ValueError(f"no CAMB sigma_8 at z = {z}")
    interp = res.get_matter_power_interpolator(nonlinear=False, hubble_units=True, k_hunit=True,
                                               var1="delta_tot", var2="delta_tot")
    kh = table[:, 0]
    pk = np.asarray(interp.P(z, kh), float).ravel()
    return {"table": table, "sigma8": sigma8, "x_e": float(np.atleast_1d(ev["x_e"])[0]),
            "T_gas": float(np.atleast_1d(ev["T_b"])[0]), "z": float(z), "camb": version,
            "check_a": {"sigma8_z": float(s8[jz]), "k_h": kh, "pk": pk}}


def write_camb_table(path, table):
    table = np.asarray(table, float)
    if table.ndim != 2 or table.shape[1] != len(CAMB_COLUMNS):
        raise ValueError("a CAMB transfer table has 13 columns")
    if np.any(np.diff(table[:, 0]) <= 0):
        raise ValueError("k must increase")
    with open(path, "w") as f:
        f.write("# " + " ".join(CAMB_COLUMNS) + "\n")
        for row in table:
            f.write(" ".join(f"{v:.10e}" for v in row) + "\n")


def music_config(cfg, transfer_file, sigma8, out_dir, cosmo=clock.PLAN, lpt2=True):
    """MUSIC v2's configuration for a unigrid box from the run config (generator.ic_settings):
    the plan's cosmology, CAMB's table and sigma_8, baryons with separate velocities, 2LPT, the
    run's seed at the root level, Enzo output, and the white noise kept on disk (disk_cached),
    which the mode-by-mode check reads. lpt2=False is IC check (b)'s second, linear run of the
    same box and seed (inputs/music_check)."""
    if not (isinstance(sigma8, float) and 0.5 < sigma8 < 1.2):
        raise ValueError("sigma_8 from CAMB is required")
    h = cosmo.H0 / 100.0
    om = (cosmo.ombh2 + cosmo.omch2) / h ** 2
    ob = cosmo.ombh2 / h ** 2
    lmin = int(round(math.log2(cfg.root_grid)))
    if 2 ** lmin != cfg.root_grid:
        raise ValueError("root grid must be a power of two")
    lines = [
        "[setup]",
        f"boxlength = {cfg.box_mpc_h:g}",
        f"zstart = {cfg.z_init:g}",
        f"levelmin = {lmin}", f"levelmin_TF = {lmin}", f"levelmax = {lmin}",
        "padding = 8", "overlap = 4",
        "ref_center = 0.5, 0.5, 0.5", "ref_extent = 1.0, 1.0, 1.0",
        "align_top = yes", "baryons = yes", f"use_2LPT = {'yes' if lpt2 else 'no'}",
        "use_LLA = no",
        "periodic_TF = yes",
        "[cosmology]",
        f"Omega_m = {om:.6f}", f"Omega_L = {1 - om:.6f}", f"Omega_b = {ob:.6f}",
        f"H0 = {cosmo.H0:.4f}", f"sigma_8 = {sigma8:.6f}", f"nspec = {N_S}",
        "w_0 = -1.0", "w_a = 0.0", f"YHe = {Y_HE}", f"Tcmb = {cosmo.T_cmb}",
        "transfer = camb_file", f"transfer_file = {transfer_file}",
        "[random]", f"seed[{lmin}] = {cfg.seed}", "disk_cached = yes",
        "[output]", "format = enzo", f"filename = {out_dir}",
        "[poisson]", "fft_fine = yes", "accuracy = 1e-5", "grad_order = 6", "laplace_order = 6",
    ]
    return "\n".join(lines) + "\n"


def velocity_unit_kms(box_mpc_h, omega_m, z_init):
    """Enzo's cosmological velocity unit in km/s (CosmologyGetUnits.C:79 at 7409c9a)."""
    return 1.22475e7 * box_mpc_h * math.sqrt(omega_m) * math.sqrt(1 + z_init) / 1e5


def boost_code_units(cfg, cosmo=clock.PLAN):
    h = cosmo.H0 / 100.0
    om = float(f"{(cosmo.ombh2 + cosmo.omch2) / h ** 2:.5f}")   # as the parameter file writes it
    return streaming.v_bc(cfg.z_init) / velocity_unit_kms(cfg.box_mpc_h, om, cfg.z_init)


def apply_boost(h5py, path, dv_code, dataset="GridVelocities_x"):
    """Adds the streaming offset to MUSIC's gas x-velocity file in place, once: the file is
    marked with an attribute, and a marked file is refused. Enzo then sets the total energy
    from the gas energy and the boosted velocity (Grid_CosmologySimulationInitializeGrid.C:
    561-583), which IC check (c) reads back from the cycle-0 dump."""
    if not (np.isfinite(dv_code) and dv_code > 0):
        raise ValueError("the boost must be positive and finite")
    with h5py.File(path, "r+") as f:
        d = f[dataset]
        if "STG04StreamingBoost" in d.attrs:
            raise ValueError(f"{path} is already boosted")
        before = float(np.mean(d[...]))
        d[...] = d[...] + dv_code
        d.attrs["STG04StreamingBoost"] = dv_code
        after = float(np.mean(d[...]))
    return {"mean_before": before, "mean_after": after, "dv_code": dv_code}


def read_wnoise(path):
    """MUSIC's stored root-level white noise (plugins/random_music.cc:378-396 at e66441e): three
    unsigned ints N, then N planes of N x N values, single or double precision by file size."""
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        n = struct.unpack("<3I", f.read(12))
        if not (n[0] == n[1] == n[2] and n[0] > 0):
            raise ValueError(f"{path}: not a cubic noise file")
        cells = n[0] ** 3
        rest = size - 12
        if rest == 4 * cells:
            dtype = "<f4"
        elif rest == 8 * cells:
            dtype = "<f8"
        else:
            raise ValueError(f"{path}: {rest} bytes for {cells} values")
        return np.fromfile(f, dtype=dtype, count=cells).reshape(n[0], n[0], n[0]).astype(float)
