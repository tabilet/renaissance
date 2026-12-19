# STG-04 3D comparison: implementation

Code for the accepted plan `docs/drafts/stg04-3d-minimal-run-plan.md` (draft 11), built
in the phases of `docs/drafts/stg04-3d-implementation-prep.md`. Phases A1 to A7 are written
and tested here. Nothing in this folder installs software, downloads data or runs on yixin.

| Folder | Phase | What it holds |
|---|---|---|
| `common/` | A1 | Cosmology clock, the segment-2 save grid, keys and hashes, two-way record comparison, the timeline policy |
| `t0/`, `runsheets/` | A1 | The read-only T0 inventory and its run sheet |
| `analysis/` | A2, A5 | P1, the mock study, the outcome-law fit; P2's Jeans control and S4 wiring; V1's replay harness |
| `driver/` | A3 | The chunk driver, gates, dump verification, corruption injector, durable record store, watcher, and fakes |
| `readers/` | A4 | The HDF5 reader, the only code the reducer and the reference pass share (stand-in format here) |
| `reducer/` | A4 | The per-dump reducer |
| `reference/` | A4 | The native reference pass, written apart from the reducer |
| `fixtures/` | A4, A5 | Synthetic fixtures with hand-derived answers, and the 30-dump synthetic run |
| `rebuild/` | A5 | Links by DM share, outcomes, features, brackets, the cohort ledger, validation and the full-cadence gate |
| `forecast/` | A6 | The forecast and the choice rule |
| `params/` | A6 | The Enzo parameter-file generator and its golden files |
| `inputs/` | A6 | Streaming boost, transfer-table checks, IC mode comparison |
| `t1/` | A6 | Judging scripts for T1's floor-patch, tracer and streaming tests |

Requirements: Python 3.11 or later and NumPy. No SciPy, h5py or yt. The one test that needs
SciPy (S4's detectors for P2) is skipped without it.

Run every test from the repository root:

    python3 -m unittest discover -s experiments/stg04_3d -t .

About 400 tests run in under three minutes, one of them skipped without SciPy. `TRACEABILITY.md` maps each plan rule to its function
and test, and lists the stand-ins and what waits for phase B or for T2. The mock-study sizes
in `analysis/mockstudy.py: Config` are the plan's values; the tests shrink them. The grid of
12 coefficient values there is a placeholder until the amendment freezes it.
