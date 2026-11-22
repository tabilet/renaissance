"""Independent CAMB cross-check for the M07 linear reference.

Run with CAMB 2.0.5 installed, OMP_NUM_THREADS=1, and the M07 CLASS baseline NPZ.
Uses get_redshift_evolution (native amplitudes, NOT the k^-2 matter table).
Independent CLASS 3.3.4 overlap can be built by passing --class-executable;
the executable must be built with Recfast/HyRec support and headers enabled.
"""
import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np


Z = (10, 20, 50, 100, 150, 200, 400, 800, 1000, 1100)
K = (.05, .1, .3, 1., 3., 10., 30., 100.)
COSMOLOGY = dict(H0=67.4, ombh2=.0224, omch2=.120,
                 mnu=0., nnu=3.044, num_massive_neutrinos=0, YHe=.245, TCMB=2.7255)


def sync_density_to_newtonian(density_sync, theta_c_normalized, conformal_h, k_mpc):
    # The CDM-comoving synchronous density satisfies
    # delta_sync = delta_Newtonian + 3 Hconf theta_c_Newtonian/k².
    # Both fluids are treated as nonrelativistic and Theta_c = -theta_c/Hconf.
    return density_sync + 3 * theta_c_normalized * (conformal_h/k_mpc)**2


def calculate(k_mpc, z, thermal_perturbations=True, accuracy=1):
    import camb

    k_mpc, z = np.asarray(k_mpc), np.asarray(z)
    params = camb.CAMBparams()
    params.set_cosmology(**COSMOLOGY)
    params.InitPower.set_params(As=2.1e-9, ns=.965)
    params.Reion.Reionization = False
    params.WantCls = params.Want_CMB = False
    params.Evolve_baryon_cs = thermal_perturbations
    params.Evolve_delta_xe = thermal_perturbations
    params.set_accuracy(AccuracyBoost=accuracy, lAccuracyBoost=accuracy)
    result = camb.get_background(params)
    db_s, dc_s, tb, tc = result.get_redshift_evolution(
        k_mpc, z, ['delta_baryon', 'delta_cdm', 'v_newtonian_baryon', 'v_newtonian_cdm'],
        lAccuracyBoost=4).transpose(2, 1, 0)
    hc = np.asarray(result.hubble_parameter(z))/299792.458/(1+z)
    db, dc = (sync_density_to_newtonian(d, tc, hc[:, None], k_mpc) for d in [db_s, dc_s])
    data = dict(k_mpc=k_mpc, z=z, delta_b=db, delta_c=dc, Theta_b=tb, Theta_c=tc)
    if not all(np.all(np.isfinite(v)) for v in data.values()):
        raise ValueError("CAMB nonfinite transfer output")
    return data, camb.__version__, type(params.Recomb).__name__


def ratios(data):
    # Ratios remove the common R sign convention (CAMB vs CLASS).
    return {k + "_over_delta_c": data[k]/data["delta_c"] for k in
            ("delta_b", "Theta_b", "Theta_c")}


def compare(data, control):
    z, k = data["z"], data["k_mpc"]
    control_z, control_k = control["z"], control["k_mpc"]
    zi = np.array([np.argmin(np.abs(control_z-zz)) for zz in z])
    if not np.allclose(control_z[zi], z) or np.min(k)<np.min(control_k) or np.max(k)>np.max(control_k):
        raise ValueError("comparison must stay on exact common epochs and inside common k support")
    interp = {key: np.vstack([np.interp(np.log(k), np.log(control_k), row) for row in value[zi]])
              for key, value in ratios(control).items()}
    result = {}
    for metric, v in ratios(data).items():
        diff = v-interp[metric]
        result[metric] = {str(float(zz)): {"max_abs": float(np.max(np.abs(row))),
                                         "rms": float(np.sqrt(np.mean(row**2)))}
                          for zz, row in zip(z,diff)}
    return result


def read_class_tables(path):
    """Read native `dTk,vTk` Newtonian CLASS tables from this matched run."""
    from scipy.interpolate import PchipInterpolator

    bg, = path.glob("*background.dat")
    # CLASS background columns: redshift, proper time, conformal time, H [Mpc^-1].
    z_bg, H_bg = np.loadtxt(bg, usecols=(0, 3), unpack=True)
    H = PchipInterpolator(z_bg[::-1], H_bg[::-1])
    z, k = [], None
    fields = {name: [] for name in ("delta_b", "delta_c", "Theta_b", "Theta_c")}
    for tk in sorted(path.glob("*z*_tk.dat")):
        with tk.open() as handle:
            zz = float(handle.readline().split("redshift z=")[-1])
            header = next(row for row in handle if "1:k" in row)
        col = {name:int(i)-1 for i,name in re.findall(r"(\d+):([\w_]+)", header)}
        data = np.loadtxt(tk)
        kk = data[:,0] * (COSMOLOGY["H0"]/100)
        if k is not None and not np.array_equal(k,kk):
            raise ValueError("CLASS transfer grid changes across redshifts")
        k = kk
        z.append(zz)
        for name, label in zip(fields, ("d_b","d_cdm","t_b","t_cdm")):
            scale = -(1+zz)/H(zz) if name.startswith("Theta") else 1
            fields[name].append(data[:,col[label]]*scale)
    if not z:
        raise ValueError("no CLASS transfer files found")
    return dict(k_mpc=k,z=np.asarray(z),**{n:np.asarray(v) for n,v in fields.items()})


def compare_absolute(data, class_data):
    """Direct unit-curvature comparison after flipping the global CAMB phase."""
    kc, zc = class_data["k_mpc"], class_data["z"]
    ki = [np.flatnonzero(kc==kk).item() for kk in data["k_mpc"]]
    zi = [np.flatnonzero(zc==zz).item() for zz in data["z"]]
    ix = np.ix_(zi,ki)
    weights = np.abs(class_data["delta_c"][ix])
    return {key: {str(float(z)):float(np.max(np.abs(row))) for z,row in
                  zip(data["z"], (data[key]+class_data[key][ix])/weights)}
            for key in ("delta_b","delta_c","Theta_b","Theta_c")}


def run_class(executable, workdir, recombination, thermal, kmax=10, name=None):
    """Run restricted independent CLASS branch in a temporary directory."""
    folder = workdir / (name or ("on" if thermal else "off"))
    folder.mkdir()
    ini = folder / "reference.ini"
    settings = {
        "root": f"{folder}/run_", "gauge": "newtonian", "h": .674,
        "omega_b": .0224, "omega_cdm": .120, "N_ur": 3.044, "YHe": .245,
        "T_cmb": 2.7255, "A_s": 2.1e-9, "n_s": .965,
        "reio_parametrization": "reio_none", "recombination": recombination,
        "perturbed_recombination": "yes" if thermal else "no",
        "P_k_max_1/Mpc": kmax, "k_per_decade_for_pk": 12,
        "output": "dTk,vTk", "extra_metric_transfer_functions": "yes",
        "matter_source_in_current_gauge": "yes", "get_perturbations_in_current_gauge": "yes",
        "z_pk": ", ".join(map(str,Z)), "write_background": "yes", "headers": "yes",
    }
    ini.write_text("".join(f"{k} = {v}\n" for k,v in settings.items()))
    subprocess.run([str(executable.resolve()), str(ini)], check=True)
    return read_class_tables(folder)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--class-npz", type=Path)
    source.add_argument("--class-tables", type=Path)
    source.add_argument("--class-executable", type=Path)
    parser.add_argument("--class-recombination", default="Recfast", choices=("HyRec","Recfast"))
    parser.add_argument("--class-thermal-off", type=Path)
    parser.add_argument("--out-npz", type=Path)
    parser.add_argument("--out-json", type=Path, required=True)
    parser.add_argument("--max-k", type=float, default=100.)
    parser.add_argument("--high-k-off", action="store_true", help="auxiliary OFF comparison through ~300 Mpc^-1")
    args = parser.parse_args()
    control = np.load(args.class_npz) if args.class_npz else (
        read_class_tables(args.class_tables) if args.class_tables else None)
    off = read_class_tables(args.class_thermal_off) if args.class_thermal_off else None
    if args.class_executable:
        with tempfile.TemporaryDirectory(prefix="m07-class-overlap-") as tmp:
            control = run_class(args.class_executable, Path(tmp), args.class_recombination, thermal=True)
            off = run_class(args.class_executable, Path(tmp), args.class_recombination, thermal=False)
    high_off = None
    if args.high_k_off:
        if not args.class_executable:
            parser.error("--high-k-off requires --class-executable")
        with tempfile.TemporaryDirectory(prefix="m07-class-high-off-") as tmp:
            high_off = run_class(args.class_executable, Path(tmp), args.class_recombination,
                                 thermal=False, kmax=350)
    k = np.array([x for x in K if x<=args.max_k])
    z = np.array(Z)
    exact_class_grid = False
    if control is not None:
        kc = control["k_mpc"]
        k = np.unique([kc[np.argmin(np.abs(np.log(kc/x)))] for x in k
                       if np.min(kc)<=x<=np.max(kc)])
        z = np.array([zz for zz in z if np.any(np.isclose(control["z"],zz))])
        exact_class_grid = True
    camb, version, recombination = calculate(k,z)
    hi, _, _ = calculate(k,z,accuracy=2)
    mean_sound_speed, _, _ = calculate(k,z,thermal_perturbations=False,accuracy=2)
    if args.out_npz:
        np.savez(args.out_npz, **hi)
    out = dict(version=version, recombination=recombination, cosmology=COSMOLOGY,
               z=z.tolist(), k_mpc=k.tolist(), exact_class_grid=exact_class_grid,
               caveats=["CLASS and CAMB recombination implementations are not guaranteed identical, even with the Recfast label",
                        "No perturbed-recombination toggle equivalence or temperature validation claimed",
                        "Native curvature phase cancels in individual ratios; CLASS versus CAMB ratio differences are absolute"],
               accuracy_ratio_differences=compare(hi,camb),
               mean_sound_speed_ratio_differences=compare(hi,mean_sound_speed),
               ratios={k:v.tolist() for k,v in ratios(hi).items()})
    if control is not None:
        out["class_recombination"] = args.class_recombination
        out["camb_vs_class_ratio_differences"] = compare(hi,control)
        out["absolute_amplitude_difference_over_class_abs_delta_c"] = compare_absolute(hi,control)
        if off is not None:
            out["off_camb_vs_off_class_ratio_differences"] = compare(mean_sound_speed,off)
    if high_off is not None:
        grid = high_off["k_mpc"]
        highk = np.array([grid[np.argmin(np.abs(np.log(grid/kk)))] for kk in (30.,100.,300.)])
        hi_off, _, _ = calculate(highk,z,thermal_perturbations=False,accuracy=2)
        std_off, _, _ = calculate(highk,z,thermal_perturbations=False,accuracy=1)
        out["auxiliary_high_k_off"] = dict(
            k_mpc=highk.tolist(), z=z.tolist(),
            caveat="Both codes use background sound-speed closures; no high-k thermal-ON validation.",
            ratio_differences=compare(hi_off,high_off),
            accuracy_ratio_differences=compare(hi_off,std_off),
            absolute_amplitude_difference_over_class_abs_delta_c=compare_absolute(hi_off,high_off))
    args.out_json.write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")


if __name__ == "__main__":
    main()
