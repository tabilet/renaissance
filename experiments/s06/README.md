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

## Sensitivity runs: seed entropy and deuterium

Frozen in [plan-sensitivity.json](plan-sensitivity.json) (`a328cbd`) before either run. Both runs are at the quarter rate and change one thing from `q0`. `q_entropy` changes only the seed (`pre_ms_T_c` 3.16 × 10⁵ K, so R 25.78 R☉ against 84.44). `q_deut` sets D and He-3 to 3 × 10⁻⁵ in the seed and the accreted gas. Results are in [sensitivity-results.json](sensitivity-results.json), with full SHA-256 hashes. Reproduce the gate with:

```bash
python3 experiments/s06/score.py sensitivity ~/mesa-runs/s06/q0 ~/mesa-runs/s06/q_entropy ~/mesa-runs/s06/q_deut
```

Each run was one attempt on `yixin` (2 threads, `nice`). Both seeds started at 2026-11-25 07:28 UTC; the wall clock below is for the track after the seed. Each was stopped by `star_mass_max_limit`. The copies in `~/mesa-runs/s06/<run>/` match `yixin` by SHA-256.

| Run | Inlist, seed inlist, seed | Models, retries | Wall clock | History hash |
|---|---|---|---|---|
| `q_entropy` | `9caaa302`, `5527e94f`, `cbeb959a` (the frozen value) | 5,267, 10 | 1 h 18 min | `6a121200` |
| `q_deut` | `e0a72f3c`, `87dec376`, `8280ebd8` (rebuilt at launch, as the plan says) | 28,336, 7 | 25 h 46 min | `11e1d00e` |

Both used extras `30a57078`, the file every scored run used.

**Gate: pass.** Both runs reach 100 M☉ and all five marks. No shift exceeds 0.20:

| Mark (M☉) | `q0` | `q_entropy` | shift | `q_deut` | shift |
|---|---|---|---|---|---|
| CNO over pp | 41.331 | 40.489 | −2.0% | 42.646 | +3.2% |
| share 0.5 | 41.988 | 41.061 | −2.2% | 43.279 | +3.1% |
| share 0.9 | 42.685 | 41.780 | −2.1% | 43.967 | +3.0% |
| share 1.0 | 42.901 | 41.995 | −2.1% | 44.185 | +3.0% |
| fuel 10⁻³ | 42.910 | 41.838 | −2.5% | 44.388 | +3.4% |

Not gating, as reported in the plan:

- **Energy** (limit 10⁻³ per step). `q_entropy` fails at 1.4 × 10⁻³. All of the excess is in models 1,795–1,798 at 7.46 M☉, in the swelling; up to model 1,794 the largest value is 4.9 × 10⁻⁴. The error summed over the run is 8.7 × 10⁻¹¹ of the change in total energy. `q_deut` passes (1.1 × 10⁻⁴).
- **Central H-1.** Both runs pass the cumulative check (4.0 × 10⁻⁷ and 4.3 × 10⁻⁵ of the nuclear term). By intervals, `q_entropy` has no failure. `q_deut` has one, at 22.0 M☉: 1.95 × 10⁻³ of that interval's nuclear term, or 7.7 × 10⁻¹⁰ M☉.
- **Schema version 2** fails both runs on those two points; `validate.py` names only its first error.
- **OP03 windows** (quarter case; not blind; nothing rescored). `q_entropy` misses early, swelling and contraction (20 M☉ radius −0.149 dex) and passes late. `q_deut` misses early and swelling. Its contraction anchors all lie within 0.1 dex (largest −0.055 dex, radius at 20 M☉), and it passes late.

The deuterium run needed 5.1 times as many models as `q0` (5,554) and took about 20 times as long.
