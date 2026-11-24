# S06: validating the cold-boundary track

Not yet run. [plan.json](plan.json) was frozen before any run; the commit that adds it is the freeze. It fixes the runs, marks, convergence rule, windows, tolerances, the reserved phase and the trial history. Quarter-rate results from [S05](../../docs/s05-stellar-engine.md) were known when it was written, so that rate is not blind. Later parts record inputs, commands and results.

## Scoring code

[score.py](score.py) applies the frozen plan and was committed before any scored run. `marks` and `converge` use only bracketed crossings above 20 M☉. `op03` does not compute the fiducial 60–100 M☉ window unless `--reserved` is given. Tests use invented tracks with known answers.

Applied to the known S05 replay `yx_energy`, it gives marks 0.1–0.2 M☉ lower than S05 recorded. S05 took the first saved row at or past each mark, and its rows were 0.2–0.3 M☉ apart (one per 10 models); the same rule here returns S05's 41.50, 42.22, 42.77 and 43.08 exactly. The plan interpolates, and S06 saves every model. S05's record is unchanged. S05's post-hoc mesh and timestep shifts were of the same size as that spacing, so they are not used for `U`.

The bursty trial is checked for delivered mass: after the first period it matched the planned history to about 13 digits.
