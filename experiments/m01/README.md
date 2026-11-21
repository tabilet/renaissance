# M01: blind 3D kinematic recovery benchmark

Run from the repository root with Python 3.12 and the versions in `experiments/m01/requirements.txt`.

```sh
python -m unittest discover -s tests -v
python experiments/m01/benchmark.py --split development --out /tmp/m01-development.json
python experiments/m01/benchmark.py --split heldout --out /tmp/m01-heldout.json
```

## Frozen design

- Positive case: a translating, randomly rotated finite feeding region with two-sided approach to a common layer, on a 56³ Cartesian grid. Use 0, 1, or 3 injected weak density enhancements. In the synthetic reference frame, the approach speed falls off smoothly around an ellipsoid. The reference mask is its dimensionless elliptical radius ≤1, inside the tapered shoulder, an operational injection definition rather than a physical boundary.
- Negative controls for the sheet classifier: one-way localized throughflow, a noise-only null, and localized shear. Compact three-axis convergence is reported separately; it is a possible feeding patch of another class. A sheet with one side at 45% strength and a coherent transverse background is an out-of-family sensitivity case, also reported separately. The base family uses smaller-scale uncorrelated noise and a constant translation.
- Detector: subtract the spatial componentwise median velocity, smooth the vector field, and find connected one-axis compression seeds using the symmetric velocity gradient. Fit a seed center and unoriented normal, then grow into connected opposite-sign normal-velocity lobes directed toward the plane. A two-sided volume and balance check helps reject one-way motion; the balance rule can also reject strongly asymmetric feeding. Density is accepted as input but unused by this baseline. The box median is a bulk-motion proxy that assumes the patch occupies a minority of the field; it need not match a real layer's motion.
- Scorer: only the scorer receives the hidden masks and geometry. Each primary sheet case passes if its best-overlap candidate has intersection-over-union ≥0.55, center error ≤2 grid cells and unsigned normal error ≤15°. The benchmark passes if ≥80% of primary sheets pass, ≤10% of runs in each gating control produce a detection, and there are at most two additional detections across primary sheet fields. With 18 cases per type this allows at most one false-positive field per control. A field with any detection is a control hit even if it returns several candidates.
- Independence: development and held-out seeds are disjoint. Detector thresholds, fixture recipes, gate, and held-out seeds are in the protocol freeze commit. No detector receives case type, seed, or answers; the freeze is local and reproducible, rather than a third-party blinded trial. All candidate selection uses only the supplied fields. The core gate tests new realizations of the same basic fixture family.
- Scope: instantaneous kinematics in a non-expanding frame. Neither the prescribed geometry nor software performance establishes gas retention, star formation, or comparison against halo models. Real tests need thermal history, resolution checks, multiple times and a separately defined late core outcome.
