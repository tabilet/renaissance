# Reproducing M14

Run from the repository root with Python 3, NumPy and SciPy. Matplotlib is needed for the figure.

```sh
export OPENBLAS_NUM_THREADS=1
python -m experiments.m14.envelope --out /tmp/envelopes.json
python -m experiments.m14.run --out /tmp/protostar-results.json \
  --histories /tmp/protostar-histories.json.gz
python -m experiments.m14.plot /tmp/protostar-histories.json.gz /tmp/protostar.png
python -m unittest discover -s experiments/m14
```

See the [scientific report](../../docs/m14-primordial-protostar.md) for the controlled comparisons, model boundaries and literature. The envelope table is dimensional and traceable to M13. The thermochemical trajectories use physical units and prescribed compression. The radial profiles use dimensionless units and a separate prescribed pressure law, not the thermochemical solver. The three parts cannot be stitched together into a predicted physical protostar.
