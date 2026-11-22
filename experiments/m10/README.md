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

The original holdout protocol records calibration exclusively on the development set. A detector, generator, evaluator or seed-manifest hash change invalidates this holdout protocol. Regenerating the named output requires a fresh output path.

**Known evaluator limitation (review of 2026-11-22; frozen source unchanged).** `evaluate.deduplicate` ranks candidates by a `score` field that native flow candidates do not carry (they carry `strength`), then breaks ties by the string form of their integer IDs, so `"10"` sorts before `"2"`. When two flow candidates are scoring duplicates, the surviving one is therefore chosen by ID text rather than strength. The archived holdout is unaffected: no flow duplicates were suppressed in any of its 27 scenes, and no scene produced more than three flow candidates. A future protocol should rank flow candidates by `strength` and break ties by numeric ID.

Neither the held-out fixtures nor the affine controls estimate real first-star formation. Density amplitudes are prescribed. There is no independent hydrodynamic cooling, binding, or protostellar outcome in this milestone.
