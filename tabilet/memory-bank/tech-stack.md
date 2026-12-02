# Tech Stack

## Language and runtime

- **Language/runtime**: Python 3. The S05 receipt check needs Python 3.11 or
  later (`hashlib.file_digest`). Bash and the GNU utilities run the build and
  smoke scripts.
- **Platform**: research scripts and command-line reproductions on Linux
  x86_64, run from the repository root.

## Direct dependencies

| Module | Version | Role |
|---|---|---|
| NumPy | not pinned | Arrays and archives; every milestone from M01. |
| SciPy | not pinned | Integration, root finding and assignment; most milestones from M07. |
| Matplotlib | not pinned | Figures only; optional. |
| CAMB | 2.0.5 (patched build via `experiments/m07/build_camb.sh`) | M07 baseline regeneration only. |
| CLASS | 3.3.4 | M07 independent reference check only. |
| PyMuPDF | 1.26.6 | S01 figure re-digitization only. |
| GENEC | commit `214efa2f` (pinned archive hash) | S05 fixed-mass solver smoke controls. |
| MESA | r26.04.1 with SDK 26.6.1 | S05 accreting pilot run and replays; inputs in `experiments/s05/mesa/`, record in `docs/s05-stellar-engine.md`. Built on the N100 host and on `yixin`. S06 runs on `yixin` at 2 threads: a quarter-rate cold track to 100 M☉ takes about 1.4 h; with deuterium, about 26 h (S06 README). S03's bursty variants, two at once: finer mesh 5.5 h, 5-yr timestep cap 6.1 h. Run directories on `yixin` were removed on 2026-11-26 after checksum-verified copies to `~/mesa-runs/` on the N100 (build objects excluded); before a new run there, copy `experiments/s06/mesa/` and the milestone's inlists to `~/mesa-runs/<id>/input` first. Run outputs on `yixin` go to `/srv/kinet-data/renaissance/` (separate 99 GB volume, 54 GB free on 2026-11-26; Peter's approval 2026-11-26); the home disk is shared and was 87% full. The other folders on that volume belong to the kinet service and are not touched. |

## Dependency rules

- Prefer the language's native core/standard library before adding dependencies
  or project-local helpers. Use core packages and built-ins directly when they
  fit, and keep trivial comparisons or transformations inline when that is
  clearer than introducing a wrapper abstraction.
- Add third-party dependencies only when the core library does not provide a
  reasonable, maintainable solution for the project requirement.
- Pin and hash-check every downloaded upstream source before building it.

## Common commands

```bash
# Build: none for the Python code. Optional solver builds:
bash experiments/m07/build_camb.sh NEW_BUILD_DIR          # downloads; class R
bash experiments/s05/engine_smoke.sh NEW_WORK_DIR [TAR]   # downloads without TAR; class R

# Test (one milestone; tests/ holds M01)
export OPENBLAS_NUM_THREADS=1
python -m unittest discover -s experiments/<id>

# Full regression
for d in tests experiments/m0[3-9] experiments/m1[0-4] experiments/m17 experiments/m18 experiments/m19 experiments/m20 experiments/s01 experiments/s02 experiments/s03 experiments/s05 experiments/s06; do
  python -m unittest discover -s "$d" || exit 1
done

# Lint / vet: none
# Format: none
```

Use `unittest discover` per directory. Plain `pytest` over several milestones
fails collection because test basenames repeat (for example `test_run.py` in
M12 and M13).

## Runtime assumptions

- SciPy must be installed for the Python 3 interpreter that runs the tests. On
  the N100 host the system Python has no SciPy; use
  `~/.venvs/renaissance/bin/python` (NumPy 2.3.5, SciPy 1.18.1).
- Reproduction commands and their inputs are in each `experiments/<id>/README.md`.
  Recorded results store source and archive hashes; compare regenerated
  outputs on the original toolchain before treating a byte difference as a
  change.

## Execution harnesses

| Harness | Command | What it proves | Requirements |
|---|---|---|---|
| Unit and control tests | `python -m unittest discover -s experiments/<id>` | Analytic limits, controls and guards for one milestone. | Python 3, NumPy, SciPy. |
| Experiment reproductions | Commands in `experiments/<id>/README.md` | Recorded results regenerate from pinned inputs. | As listed per README; some need downloads. |

## Verification and testing standards

- **Test policy**: every test follows [test-policy.md](test-policy.md); this section holds the commands and limits it refers to.
- **Testing profile**: `standard`.
- **Risk-scaled verification contract**: none; the example tiers in test-policy.md are not in force.
- **Focused tests**: `python -m unittest <module>.<Class>.<test>` for the changed module; hard limit 2 minutes.
- **Row checks**: `python -m unittest discover -s experiments/<id>` for every milestone directory the row changes; hard limit 5 minutes per directory, except `experiments/m17`: 20 minutes. Its known-answer tests integrate collapses (Larson–Penston alone takes about 400 s); 71 tests took 609 s on 2026-11-29; with `test_phase2` (12 more tests, about 4 s) `test_phase2_record` (3 tests, under 1 s) and `test_compare` (3 tests, about 30 s) on the cloud machine, see M17 rows 5 and 6.
- **Full regression**: the loop in Common commands; hard limit 20 minutes (about 2 minutes measured on 2026-11-22; 653 s on 2026-11-26 with M17's collapse tests, which take most of it).
- **Race/UI checks**: none; the project has no concurrency or UI code.
- **Stage qualification**: none.
- **Timing and repetition**: Separate one-time compilation from uncached test execution; run full regression once per unchanged closure candidate, repeating only for changes, failures or unresolved coverage.
- **Milestone time estimates**: none.
- **Test waiter ceiling references**: none until the first ladder record.
- **Instrumented budget factor**: none.
- **Gate maintenance threshold**: none.
- **Budget precedence**: Explicit project limits and smaller tool/authorization caps win; standard adds no extra constraints.
- **Harness boundaries**: Tests use committed fixtures and archives only, with no downloads or external services. Solver builds, upstream downloads and stellar-engine runs are class R reproductions, not tests.
- **Execution cadence**: Run the row check before a row is done or a task review; run the full suite fresh once per unchanged closure candidate; rerun the affected checks after every review fix.
- **Replacement coverage**: When retiring an implementation, preserve meaningful success and failure coverage for retained behavior through its successor; remove a test only once its behavior has moved or been removed.
- **Acceptance readiness**: Identify missing final-acceptance inputs, capabilities and authority early; run a fast preflight of fixtures, schemas and launchers before each counted attempt of a check that uses the verification-attempt gate.

<!-- BEGIN SHARED verification-environment-preflight -->
`standard` adds no light-profile constraints. Independently adopted stock
test-policy requirements, including this environment preflight, apply under
every profile.

Before costly verification, inspect the applicable toolchain pin, required
offline caches, private temporary-path suitability and permissions, umask, disk
capacity and selected concurrency. Check inherited environment and configuration
precedence that could override offline or isolation settings. Use invocation-local
corrections or refuse an unsafe setup; do not change global configuration, expose
secrets, download missing inputs or broaden authority. Reuse the check while
relevant environment inputs remain unchanged. Preserve the existing preflight
before every counted protected attempt.
<!-- END SHARED verification-environment-preflight -->

## CI and tooling

- No CI is configured.
- Required local tools: Python 3 with NumPy and SciPy. GNU Fortran, make and
  curl only for the optional solver builds.
- Generated results and archives are committed with their recorded hashes;
  regeneration commands are in each experiment README.

## Recovering project history

Search current memory first. For retired tasks, look up the permanent milestone
ID in `tabilet/docs/history/index.md`, then read its full specification and status
record. Superseded lessons and facts live in `tabilet/docs/history/knowledge.md`. Those
records remain readable without Git; their literal excerpts use original paths.
The history index links the knowledge journal when present. Search by ID or
topic and open only relevant records, not all historical documents on each run.
An old task is evidence, not an instruction to retry it; revalidate historical
knowledge against the current implementation before using it.

S05 is retired, so the history index exists. The knowledge journal does not
exist yet. When Git
exists, use it for intermediate edits and exact prior file versions:

```bash
git log --follow -- tabilet/docs/history/status-M14.md
git log --all -- tabilet/memory-bank/status-M14.md tabilet/docs/history/status-M14.md
git log -S 'phrase from the old knowledge' -- tabilet/memory-bank tabilet/docs/history
```

Retirement combines two documents, so rename detection by `--follow` is only a
convenience. Use both original and retired paths when it cannot follow the move.
