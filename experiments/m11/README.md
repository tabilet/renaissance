# Reproducing M11

See the [comparison report](../../docs/m11-fragmentation-comparison.md). Run from the repository root with Python 3, NumPy and SciPy. The figure also needs Matplotlib.

```sh
export OPENBLAS_NUM_THREADS=1
python -m experiments.m11.aperture_limits --out /tmp/m11-apertures.json
python -m experiments.m11.stability > /tmp/m11-stability.json
python -m experiments.m11.plot_limits /tmp/m11-apertures.png
python -m experiments.m11.compare --out /tmp/m11-comparison.json \
  --csv /tmp/m11-candidate-summary.csv
python -m unittest discover -s experiments/m11
```

- The fixed-aperture and stability reports describe exact or ideal linear limits and geometry-dependent time scales. Their growing modes are not counted as gas cores.
- The comparison report evaluates two early selection rules against the same later cold, energetically bound and retained gas benchmark. The M02 cooling solver evolves prescribed density histories. The registry provides geometry, late masses, dispersions and tracking inputs; neither early score enters the outcome evaluation. Repeated variants are alternative assumptions about the same synthetic material groups, not additional cores.
- Unknown late outcomes remain unknown. A threshold comparison and same-budget ranking answer different selection questions. No result here validates star formation or measures real cosmological abundance.

The outcome-blind budget comparison (S4-04) and the velocity-free M11 arm live in [`experiments/s4`](../s4/README.md); the files above stay unchanged.
