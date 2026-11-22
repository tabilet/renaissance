# Reproducing M08

See the [milestone report](../../docs/m08-gravity-sensitivity.md). M08 uses the committed M07 signed transfer archive and manifest. It needs Python 3, NumPy and SciPy; it does not rebuild CAMB. The plot additionally uses Matplotlib. Run from the repository root:

```sh
export OPENBLAS_NUM_THREADS=1
python -m experiments.m08.gravity experiments/m07/baseline.npz \
  --out experiments/m08/transfers.npz --control-out /tmp/m08_loose.npz
python -m experiments.m08.report experiments/m08/transfers.npz \
  --nominal /tmp/m08_loose.npz --output experiments/m08/report.json \
  --csv experiments/m08/aperture.csv
python -m experiments.m08.plot experiments/m08/transfers.npz \
  experiments/m07/baseline.json experiments/m08/gravity-impact.png
python -m unittest discover -s experiments/m08
```

The archives:

- `transfers.npz` contains signed `delta_b`, `delta_c`, `Theta_b`, `Theta_c` and `delta_T` prefixed with `full_`, `no_baryon_`, `closure_only_` and `reference_`. Their axes are `z_match`, `z`, `k_mpc`, in ascending order. Values before the corresponding matching epoch are structurally undefined (NaN). The two physics controls each change just one setting from the full reduced evolution.
- `transfers.json` records the M07 input hash, base/tight accuracy comparison and model choices. The exported results use the tighter tolerance. The `reference_` arrays are selected rows and modes of M07 CAMB, not an independent rerun for this milestone.
- `aperture.csv` and `report.json` compare RMS amplitudes and the RMS of the **difference field** with the same top-hat window and same k support. The report also preserves signed sample transfers, near-zero ratio guards, and the comparison between matching epochs. `test_sigma/reference_sigma-1` and RMS(test minus reference)/RMS(reference) answer different questions.
