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

## Accepted plan runs (§3.1 to §3.3)

- `manifest.py`, `manifests/`: seed manifests, written and hashed before opening.
- `r5s.py`, `test_r5s.py`: the three R5s candidates, fit, §3.3 choice rule and set-6 veto.
- `runs/set5-choice.json`: set 5 (tuning 5, 270 scenes), opened 2026-12-14 after
  Peter's "Open set 5". No candidate qualified, so the plan stops here; set 6 is
  not opened.
- Dots confirmed the stop on 2026-12-14 (3ade19c): this selection attempt is
  closed with no R5s adopted, set 6 stays unopened, and sets 4 and 5 are
  development-only. V2 gained 18 sheet_only recoveries over R5 but lost a net
  15 elsewhere at the same budget.
