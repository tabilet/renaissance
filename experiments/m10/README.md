# Reproducing M10

See the [research note](../../docs/m10-nested-patches.md). Run from the repository root with Python 3, NumPy and SciPy.

- `scenes.py` creates analytic synthetic inputs with noisy, rotated sheets, filaments and compact knots, plus distractors. Uniform drift and coherent snapshots exercise the moving-frame measurements. The detector does not receive the truth labels.
- `detect.py` measures oriented strain and mass flux across opposing faces, compares frames, suppresses duplicates across scales and attempts parent–child associations. It does not follow individual gas elements in these snapshots.
- `evaluate.py` separates disclosed development scenes from the held-out comparison, checks the source and configuration before scoring and preserves class-level misses and false detections. The tidal proxy is derived from the synthetic density and is a comparator, not a measurement of a physical host tidal field.
- `continuity-control.json` and `feeding-control.json` are independent exact affine controls. They separate how density grows from how the shape changes, and distinguish normal sheet supply, in-plane cross-spine supply, and flow along the spine.

```sh
export OPENBLAS_NUM_THREADS=1
python -m experiments.m10.continuity_control --out /tmp/continuity-control.json
python -m experiments.m10.feeding_control --out /tmp/feeding-control.json
python -m unittest discover -s experiments/m10
```

Reproduce the first scored holdout without overwriting the archived results:

```sh
python -m experiments.m10.evaluate evaluate \
  --holdout experiments/m10/holdout-seeds.json \
  --freeze experiments/m10/holdout-protocol.json \
  --null experiments/m09/null-results.json --output /tmp/m10-repeat.json
python -m experiments.m10.resolution_control \
  --freeze experiments/m10/holdout-protocol.json --out /tmp/m10-resolution.json
```

The original holdout protocol records calibration exclusively on the development set. Apart from the disclosed evaluator correction below, any detector, generator, evaluator or seed-manifest hash change invalidates this holdout protocol. Regenerating the named output requires a fresh output path.

**Post-holdout evaluator correction (2026-11-22).** `evaluate.deduplicate` previously ranked candidates by a `score` field that native flow candidates do not carry (they carry `strength`), then broke ties by the text form of their IDs, so `"10"` sorted before `"2"`. It now falls back to `strength` and breaks ties by input order: detector strength order for flow, and the baseline's own rank, radius and centre order for spheres. This changed `evaluate.py` after the holdout was scored, so `holdout-protocol.json` now records the corrected evaluator's hash, and `holdout-results.json` records the updated protocol hash. Rescoring the holdout and the resolution control with the corrected evaluator reproduced every count, identity, match and label of the archived results. In the same environment, its output is byte-identical to the original evaluator's apart from the protocol hash; float values differ from the archive only by the environment's last-digit rounding (at most 4 × 10⁻¹² relative). The archived values are kept. No flow duplicates occur in the holdout, so the correction does not change its outcome. No detector or generator setting was retuned.

Neither the held-out fixtures nor the affine controls estimate real first-star formation. Density amplitudes are prescribed. There is no independent hydrodynamic cooling, binding, or protostellar outcome in this milestone.

Revised code for S4-01 to S4-04 lives in [`experiments/s4`](../s4/README.md); the files above are the archived benchmark and stay unchanged.
