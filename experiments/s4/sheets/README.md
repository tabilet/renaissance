# Sheet diagnosis (development scenes only)

Scripts behind `docs/drafts/s4-sheets-plan.md`. Frozen S4 fit, no retuning.
The spent S4 holdout and the archived scenes are not used.

Run from the repository root with `PYTHONPATH=$PWD` and one BLAS thread.

- `coverage.py` → `coverage.txt`: flow detection on tuning set 0 sheets; state,
  half-widths, box-corner reach, minimum face coverage by axis, support, IoU.
- `records.py 4 30 <out.pkl>`: compact records for tuning set 4 (270 scenes,
  about 5 minutes on one core). The analysis scripts read `/tmp/sheet/recs4.pkl`.
- `r5_sheets.py` → `r5_sheets.txt`: R4 against R5 at the frozen budget rule,
  by kind, and the best-matching sheet candidate in each scene.
- `features_by_truth.py` → `features_by_truth.txt`: velocity feature medians by
  matched truth object and axis count.
- `probe_per_axis.py` → `probe_per_axis.txt`: exploratory probe, flux_net per
  compressed axis. Same set 4, so not evidence.
- `missing_samples.py` → `missing_samples.txt`: every missing face sample of
  sheet flux boxes, by epoch, classed as outside the grid or masked (flow on
  tuning set 0; shared pipeline on tuning set 4). Answers Dots' finding 5 on
  draft 2.
