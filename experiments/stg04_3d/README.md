# STG-04 3D comparison: implementation

Code for the accepted plan `docs/drafts/stg04-3d-minimal-run-plan.md` (draft 11), built
in the phases of `docs/drafts/stg04-3d-implementation-prep.md`. Phases A1 (clock, grid,
keys, T0 sheet) and A2 (P1 statistics, mock-study calibration and the family-effect
refit) are written and tested here. Nothing in this folder installs software, downloads
data or runs on yixin.

Requirements: Python 3.11 or later and NumPy. No SciPy, h5py or yt.

Run every test from the repository root:

    python3 -m unittest discover -s experiments/stg04_3d -t .

About 130 tests run in under a minute. `TRACEABILITY.md` maps each plan rule to its
function and test. The mock-study sizes in `analysis/mockstudy.py: Config` are the plan's
values; the tests shrink them. The grid of 12 coefficient values there is a placeholder
until the amendment freezes it.
