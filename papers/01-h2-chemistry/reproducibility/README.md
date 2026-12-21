# H₂ chemistry · Evidence guide

[Paper overview](../README.md)

- [Dense residence](residence.md) records the evolving-redshift scenarios, fast extension, refinement checks and [conditional results](../residence-results.md).
- [Validation](validation.md) fixes the unseen histories and decision rules. See the [report](../validation-results.md), [interval check](check_validation.py) and [output checksums](validation/SHA256SUMS).
- [Thermal feedback](feedback.md) documents the revised calculation and comparison against the original primary cases.
- [Analytical checks](analytical-checks.md) give the worked limits, numerical checks and source of the M12 timing example.
- [Numerical experiment](../numerical-experiment.md) and [draft inputs](m12-extension.json) specify the matched histories, forecast, score and convergence checks. The primary results are linked below.
- [M12 reproduction instructions](../../../experiments/m12/README.md) describe the archived cooling calculations.
- [M22 Step 0](https://github.com/tabilet/renaissance/blob/0ec08cab984b4d89fdf9db9d2d395c700d17f82c/experiments/stg04_3d/runsheets/t1-xh2-step0.md) defines the proposed sensitivity check.

For each comparison record the starting H₂ molecules per hydrogen nucleus,
rate settings, density history, temperature treatment and time window. Keep
the convergence evidence with the paired results. Distinguish a change in
abundance from a change in whether the gas cooled in time.

When a figure or table is added, link its identifier to the generating command,
code revision, input manifest and output checksum.

## Reproduce the primary experiment

[Results](../primary-results.md) · [Protocol](../numerical-experiment.md) · [Input manifest](primary/inputs.json)

From the repository root use Python 3.12.16 with NumPy 2.3.5 and SciPy 1.17.0 for the recorded environment. Use a fresh output directory. No downloaded data, M22 files or M12 archive writes are required. Each solver phase uses up to four processes. Keep assertions enabled.

```sh
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
p=papers/01-h2-chemistry/reproducibility
python3 -B "$p/primary.py" prepare primary
python3 -B "$p/primary.py" forecast primary
# Preserve inputs.json, forecast.json and forecast/ before the next step.
python3 -B "$p/primary.py" target primary
python3 -B "$p/primary.py" score primary
python3 -B "$p/summarize.py" primary
```

The first phase checks the M12 settings, rates, manufactured solutions, event geometry and score fixtures. Read the [source](primary.py) for the scope of each check. Files are exclusive-create. The script checks its own hash, dependency versions, input files and preceding phase digests before continuing. The forecast commit provides the independent ordering record. Exact bytes can vary by platform. Compare the numerical tolerances in the protocol as well as the checksums.

### Reading the data

- [Forecast index](primary/forecast.json) and [target index](primary/target.json) contain SHA-256 checksums. In each block name, n is the final proper H nuclei per cm³, r is the ramp in Myr, and v0 and v1 are the coarser and finer settings. Each block holds one full history and resolution. Reconstruct the coupled grid from the reference in forecast and eight non-reference entries in target. Grid keys are electron/seed multipliers. Local keys name the log axis and signed offset.
- Times start with compression unless explicitly labeled hold. State rows give K, electrons per nucleus and H₂ molecules per nucleus at holds 0, 0.1, 0.5, 1.5, 3 and 6 Myr. Forecast rows append the two seed bounds from (8), molecular then thermal. Null rows lie beyond validity. A null crossing time requires the stop time to distinguish censoring from missing coverage.
- Spells give entry and end times, truncated at the validity horizon. Roots include individual cuts. Switches mark the coupled 300 K branch changes. The heat arrays list Compton, abundance and per-molecule contributions, actual weighted temperature difference in K and scaled residual of (12). Equal-exposure samples apply to the two shorter ramps. The dense interpolants are regenerated from the solver, with event records and selected states retained here.
- [Scores](primary/scores.json) records the column names, paired scores, history means and decision checks. Miss, spurious and reversed masses exclude disputed pieces. Unknown includes event-location uncertainty. Use the first-entry uniform effective score for the primary decision. Individual_min is the lower bound on the mean individual disagreement over pair members. The zero-change comparison has loss M. Suppressing the varied initial coordinate produces zero contrast by construction.
- [Summary code](summarize.py) writes [cells](primary/cells.csv), [windows](primary/windows.csv), [derivatives](primary/derivatives.csv), [boundaries](primary/boundaries.csv) and the [figure](primary/windows.svg). Windows are hold coordinates clipped to [0,6], with 6 also marking no observed entry. Always consult the cell horizon. Tangent_upper is the larger of the two signed derivatives. The fd columns center the uncertainty intervals for log steps 0.02 and 0.01. Scores include all eligible comparisons. Boundary columns low, mid, high refer to the three inner seeds and p denotes forecast. Empty entries indicate unknown or censored quantities.

[Output checksums](primary/SHA256SUMS) cover the two block indexes, inputs and summary files. Each block index covers its twelve JSON files.

## Recheck the prospective validation

Follow the [validation commands](validation.md) through scoring, then run
`python3 -B papers/01-h2-chemistry/reproducibility/check_validation.py validation`
from the same repository root. This writes intervals.csv and validation.svg in the fresh output folder. The independent check uses Python’s standard library and the saved event times. Each observed and predicted pair supplies a signed interval clipped to [0,6] Myr after compression. The loss is the sum of both lengths less twice their overlap when direction agrees, divided by six. Each of the two resolutions must fall inside the stored bounds.

For existing results, run `sha256sum -c SHA256SUMS` inside the published validation directory. The two JSON indexes also contain SHA-256 digests of each prediction and target block. The scoring phase checks both indexes.
