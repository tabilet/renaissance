# Reproducing M13

Run from the repository root with Python 3, NumPy and SciPy. Matplotlib is needed for the figure. The [binding note](../../docs/m13-primordial-binding.md) explains the physics, controls and limits.

```sh
export OPENBLAS_NUM_THREADS=1
python -m experiments.m13.run --out /tmp/binding-results.json \
  --csv /tmp/binding-cases.csv --histories /tmp/binding-histories.json.gz
python -m experiments.m13.plot /tmp/binding-histories.json.gz /tmp/binding.png
python -m unittest discover -s experiments/m13
```

The summary links to the history archive by SHA-256. Times, radii, densities and velocities are proper. Supply and imposed confinement are independent controls. Trajectories stop at the declared model-domain, residence or evaluation limit, whichever comes first. The archived cases are deterministic model interventions, not a representative cosmological sample.
