# Reproducing M09

See the [scientific report and Stage 4 handoff](../../docs/m09-linear-boundaries.md). M09 uses the full-gravity M07 transfer archive and the M08 reduced equations. It needs Python 3, NumPy and SciPy. Matplotlib is needed only for the figure. Run from the repository root:

```sh
export OPENBLAS_NUM_THREADS=1
python -m experiments.m09.geometry > experiments/m09/geometry.json
python -m experiments.m09.linear_limits experiments/m07/baseline.npz \
  --out experiments/m09/linear-limits.json
python -m experiments.m09.null experiments/m07/baseline.npz \
  --output experiments/m09/null-results.json
python -m experiments.m09.pressure experiments/m07/baseline.npz \
  --out experiments/m09/pressure.json
python -m experiments.m09.plot_geometry experiments/m09/geometry.json \
  experiments/m09/aperture-comparison.png
python -m unittest discover -s experiments/m09
```

- **geometry.json:** One prescribed pressureless planar sheet, measured through equal-volume sphere, aligned oblate q = 0.25 and rotated oblate windows at three nominal masses. Each centre-flux diagnostic is paired at the same position. Caps use the same parametric cosine cut; their actual areas and normals differ. The fixed shape is measured relative to the chosen moving pattern; a positive flux is inward. Includes compact-versus-planar, uniform throughflow and quadrature controls.
- **linear-limits.json:** One-point joint Gaussian distribution sampled from the M07 covariance in a sphere or fixed-axis oblate window. Density bands `|δ| ≥ 0.5` and `δ ≥ 1` are regime diagnostics, with `δ ≤ −1` explicitly flagged as unphysical. Positive proper contraction thresholds use the identity Hubble term, rather than sign of peculiar shear alone. The random sample has no connected objects. Zero Monte Carlo events do not prove zero probability.
- **null-results.json:** Full-volume Fourier density predictor on matched seeds, projected component and mask-first controls. Report actual FFT support in addition to the broader archive support. Zero and even-grid Nyquist modes are explicitly excluded.
- **pressure.json:** Jeans reference wavelengths and an explicitly matched diagnostic switch of post-match pressure at z = 200 and 150. No full historical filtering scale, sheet thickness, or fragment spacing is inferred.

Small platform-dependent rounding and random-count changes are possible. For Stage 4 keep one persistent identity per coherent region across scales; this milestone neither measures a count of distinct real sheets nor tests their eventual cold-core outcomes.
