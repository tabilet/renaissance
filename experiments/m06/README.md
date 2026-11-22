# M06 regression fixtures

Run from the repository root with Python 3 and NumPy (the existing Stage 1 scientific dependency):

```sh
python -m unittest discover -s experiments/m06 -v
python experiments/m06/fixtures.py
```

`results.json` records a reference run. Last digits may differ by platform. The tests use finite differences for the coupled EdS continuity and Euler residuals and for the plane-wave gradient, and a true 3D FFT for the two-mode sightline comparison. The four enumerated input signs reproduce the prescribed second moments; they do not sample a Gaussian random field. The rectangular FFT box uses k_parallel=2 rather than 1, preserving the ratio of the two wavevector magnitudes.

The axial strain is −H at z=2, while the 3D volume still expands at divergence +H. The sightline residual variance is 9/32; with the full synthetic 3D density it disappears to numerical precision. These outputs test signs, units and loss of information on projection. They do not predict actual cosmological rates.

See the [equations and the handoff](../../docs/m06-linear-physics.md) for the neutral gas calculation planned in M07.
