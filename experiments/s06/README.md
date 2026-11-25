# S06: validating the cold-boundary track

The scored runs have run and the open windows were committed first, then the reserved window was opened; all scores are in [results.json](results.json) and the [report](../../docs/s06-stellar-validation.md). [plan.json](plan.json) was frozen before any run; the commit that adds it is the freeze. It fixes the runs, marks, convergence rule, windows, tolerances, the reserved phase and the trial history. Quarter-rate results from [S05](../../docs/s05-stellar-engine.md) were known when it was written, so that rate is not blind. Later parts record inputs, commands and results.

## Scoring code

[score.py](score.py) applies the frozen plan and was committed before any scored run. `marks` and `converge` use only bracketed crossings above 20 M☉. `op03` does not compute the fiducial 60–100 M☉ window unless `--reserved` is given. Tests use invented tracks with known answers.

Applied to the known S05 replay `yx_energy`, it gives marks 0.1–0.2 M☉ lower than S05 recorded. S05 took the first saved row at or past each mark, and its rows were 0.2–0.3 M☉ apart (one per 10 models); the same rule here returns S05's 41.50, 42.22, 42.77 and 43.08 exactly. The plan interpolates, and S06 saves every model. S05's record is unchanged. S05's post-hoc mesh and timestep shifts were of the same size as that spacing, so they are not used for `U`.

The bursty trial is checked for delivered mass: after the first period it matched the planned history to about 13 digits.

## Bursty trial

Unscored, run alone on `yixin` (2 threads, `nice`), 2026-11-24 10:57–12:27 UTC, from the frozen `inlist_trial` (`85810d50…`) and extras (`30a57078…`); seed hash `bc15c08f…`, the S05 value. Outputs are kept in `~/mesa-runs/s06/trial/` (not in the repository); SHA-256 starts: `history.data` `1f719cc502c9f137`, `s05_export.dat` `dba4de8ad83956ab`, `run.log` `ab753e57543102f9`, `final_trial.mod` `cdb4246b2bda9361`, and `star` `82b6536f9ab3a1a5` on `yixin`.

**Outcome: not converged.** The stall guard ended it at model 7,253, 27.177 M☉, 23,092.89 yr, after 23 complete bursts and 92.9 yr of the 24th. Target was 100 M☉ or onset. No onset mark was reached. 101 of 150 retries were used, so the limit of 150 was not what stopped it; the 200 final steps under 10⁻³ yr were. The delivered mass matched the planned history to 4 × 10⁻¹³ M☉.

What the output shows:

- From 16 to 25 M☉ (cycles 14–22) each burst swelled the star to 17–26 R☉ and it returned to 7–13 R☉ in the quiet phase. The peak ratio of photospheric luminosity to the electron-scattering Eddington value (my estimate, X = 0.753) rose with each burst: 0.34, 0.37, … 0.61, 0.73.
- In the last burst that ratio rose to 0.95 at 22.5 R☉ (model 7,053), and the step then collapsed by a factor of 2,000. The next model has 36.6 R☉ and ratio 1.004. That change, over 3.7 × 10⁻⁵ yr, would need about 8,000 km/s, against an escape speed near 700 km/s, and the model is hydrostatic. The energy error first exceeds the plan's 10⁻³ at model 7,056. Everything after model 7,053, including the final 122 R☉, is therefore not a physical result.
- Reading: a star near its Eddington luminosity and an outer layer the solver cannot follow. This is the recorded cause of the stop in the output, not a tested one. It is neither evidence that cold-accreting stars bloat nor evidence that they do not. It agrees in kind with the plan's own warning about the burst rate (8.82 × 10⁻³ M☉/yr, above the range where outer-layer treatment matters), chosen by the executor.

**Checks:** central H-1 bookkeeping passes (worst residual 3.4 × 10⁻⁸ of the nuclear term); the energy check fails only through the models after 7,053 (2.6 × 10⁻⁶ up to there, 0.08 at the end).

**Limit:** one trial at one burst amplitude and spacing. Feasibility of bursty histories for S03 is not shown, and not excluded for gentler ones. A gentler trial is [plan-trial2.json](plan-trial2.json), frozen before its run; its pass criteria are checked by `score.py trial`. This plan and its thresholds are unchanged.

## Second bursty trial

Unscored; `score.py trial plan-trial2.json`, 2026-11-24. Ran on `yixin` from `inlist_trial2` (`aa62b21c…`), seed `bc15c08f…`. SHA-256 starts, copies checked against `yixin`: `history.data` `07498ab013ee1af8`, `s05_export.dat` `8510ddcce51c8c08`, `run.log` `ad9d2b33e1549c85`, `final_trial2.mod` `e0a3f695698a2f43`. Stopped by `star_mass_max_limit`.

**Passed all five frozen checks:** 100.041 M☉ at 89,250 yr; past onset (share 0.9 at 42.84 M☉, fuel 10⁻³ at 43.81 M☉, both above 20 M☉ and bracketed); largest energy error 1.2 × 10⁻⁶; central H-1 closes; delivered mass within 10⁻¹³ M☉. It used 45 retries, so the raised cap of 300 was not needed.

**What it shows:** a bursty history of this amplitude runs through to 100 M☉. **What it does not show:** that burst accretion changes onset. Its marks are printed by the checker but are not compared with a smooth run; S03 compares, under its own rules. Its numerical shift is unknown: the mesh and timestep tests in the plan are for the smooth runs.

A schema version 2 export of this run passes `validate.py` (119 snapshots; not authenticated, no ignition verdict). This closes FND-02 and FND-03's remaining condition.

## Scored runs: open windows

All six runs ended at 100 M☉ (`star_mass_max_limit`), one attempt each. Copies in `~/mesa-runs/s06/<run>/` match `yixin` by SHA-256; history hash starts: `q0` `4dd957d2`, `q_mesh` `1de9fa55`, `q_dt` `2f40aa97`, `f0` `7a51a31c`, `f_mesh` `e09c165e`, `f_dt` `a1d62d2b`.

[open-windows.json](open-windows.json) was committed before the reserved fiducial 60–100 M☉ window was opened. Tolerance 0.1 dex in R and L.

| Window | Quarter rate (`q0`, not blind) | Fiducial (`f0`) |
|---|---|---|
| Early 1–5 M☉ | miss | miss |
| Swelling 8–15 M☉ | miss | miss |
| Contraction 20–40 M☉ | miss (20 M☉ radius −0.108; passes at 30 and 40) | miss (passes only radius at 40) |
| Late 60–100 M☉ | pass (largest 0.017 dex) | reserved |

The early and swelling misses were expected in the frozen plan: 1 M☉ seed, cold boundary, no deuterium. Nothing was tuned.

Schema version 2 passed `q0`, `q_dt` and `f_dt`. It failed `f0` (largest energy error 3.2 × 10⁻³, above the frozen 10⁻³), `q_mesh` (one interval, at 40 M☉, where transport and MESA's mixing term differ by 1.2 × 10⁻³ of the nuclear term) and `f_mesh` (three intervals, at 37, 40 and 74 M☉, by 3.6–4.9 × 10⁻³, and also the energy check, 1.6 × 10⁻³). The validator stops at its first error, so its message names only one. No limit was changed; the [report](../../docs/s06-stellar-validation.md) gives what the energy and hydrogen failures are.
