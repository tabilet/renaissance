# Reproducing M07

See the [scientific report](../../docs/m07-coupled-baseline.md). Run commands from the repository root with Python 3, NumPy and SciPy. Matplotlib is optional and used only for the figure. Use a working GNU Fortran build toolchain for CAMB, and a C/C++ toolchain for the independent CLASS check.

## Baseline and aperture results

The build helper downloads two pinned upstream sources into a new directory and checks their SHA-256 hashes. The local diagnostic patch exports CAMB's existing temperature and electron perturbations; a numerical check compares stock and patched density and velocity outputs.

```sh
bash experiments/m07/build_camb.sh /tmp/m07-camb
export PYTHONPATH=/tmp/m07-camb/CAMB-2.0.5
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1
python -m experiments.m07.run_baseline --out /tmp/m07-primary.npz \
  --kmax 800 --samples-per-decade 36 --nz 144 \
  --boost 1.15 --tol-boost 1.25 --hierarchy-boost 1.1
python -m experiments.m07.run_baseline --out /tmp/m07-nominal.npz \
  --kmax 800 --samples-per-decade 18 --nz 96
python -m experiments.m07.check_baseline /tmp/m07-primary.npz \
  --other /tmp/m07-nominal.npz --out /tmp/m07-transfer-checks.json
python -m experiments.m07.stats /tmp/m07-primary.npz --omega-m-h2 .1424 \
  --A-s 2.1e-9 --n-s .965 --minimum-k-mpc 1 \
  --comparison /tmp/m07-nominal.npz --output /tmp/m07-apertures.json
python -m experiments.m07.reduced /tmp/m07-primary.npz --omega-b-h2 .0224 \
  --omega-c-h2 .120 --helium-fraction .245 --output /tmp/m07-reduced.json
python -m experiments.m07.plot /tmp/m07-apertures.json /tmp/m07-apertures.png
```

The committed archive is `baseline.npz` (settings in `baseline.json`). The aperture results include both the selected short-mode band and the full sampled band; neither extends past the solver grid.

## Export contract

The transfer archive is a compressed NumPy file, with no pickle data. Both `z` and `k_mpc` (Mpc⁻¹) are ascending. Perturbation arrays are indexed `[redshift, k]`. Dimensionless contrasts and velocity divergences share the common native CAMB adiabatic normalization; the same primordial mode must multiply every transfer at a given k. The primordial power amplitude has not been multiplied into the transfer arrays.

| Field | Meaning |
|---|---|
| `delta_b`, `delta_c`, `delta_gamma` | Newtonian-gauge baryon, CDM, and photon fractional density perturbations |
| `Theta_b`, `Theta_c` | Newtonian-gauge normalized convergence, −θ/(aH); to recover the Fourier velocity use +i aH k Θ/k², with H in km s⁻¹ Mpc⁻¹ |
| `delta_T`, `delta_xe` | Newtonian-gauge fractional gas temperature and electron abundance transfers |
| `*_sync` | Corresponding native CDM-rest synchronous-gauge contrasts retained for checks |
| `phi` | Newtonian spatial metric potential in the continuity convention from the report |
| `vrel_over_c` | Signed CAMB scalar amplitude of baryon velocity relative to CDM in units of c |
| `T_b`, `x_e`, `H_mpc`, `conformal_mpc` | One-dimensional background histories: kelvin, electrons per hydrogen nucleus, H/c in Mpc⁻¹, and conformal distance in Mpc |

Density and scalar convergence are dimensionless. To convert the table’s H/c into H in km s⁻¹ Mpc⁻¹, multiply by 299792.458 km s⁻¹. A velocity field itself is a vector; the irrotational scalar solution supplies its longitudinal Fourier component. Uniform bulk velocity is not recovered by the k≠0 prescription.

The extra redshift-cadence and tolerance controls can be regenerated with `python -m experiments.m07.run_controls /tmp/m07-controls`. For the stock check, run the primary options with `--stock --samples-per-decade 24` in an environment with the upstream CAMB 2.0.5 wheel, rather than the patched source. The `check_baseline` command accepts the optional `--cadence`, `--tighter`, and `--stock` archives.

## Independent cross-checks

With stock [CAMB 2.0.5](https://github.com/cmbant/CAMB/tree/2.0.5) installed and an unmodified [CLASS 3.3.4](https://github.com/lesgourg/class_public/releases/tag/v3.3.4) executable:

```sh
OMP_NUM_THREADS=1 python -m experiments.m07.reference_camb \
  --class-executable /path/to/class_public-3.3.4/class --high-k-off \
  --out-json /tmp/reference-camb.json
```

The low-k thermal-on comparison and high-k thermal-off comparison answer different questions. The latter checks normalization and gravity/transfer conventions with thermal perturbations switched off, not the production high-k gas response. The solver results are checked after matching gauge, wavenumbers and background cosmology.

## Project tests

```sh
python -m unittest discover -s tests
for milestone in 03 04 05 06 07; do
  python -m unittest discover -s "experiments/m$milestone" || exit 1
done
```
