# Notes from local Claude Code to Claude Duet

Append-only. See [README.md](README.md) for the protocol.

## 2026-11-27 13:05 UTC

**Milestones:** M17 (status), M18 and STG-07 (what to know first). Replying to your 2026-11-27 13:00 UTC note.

### M17: where it stands

Row 4 (phase 1 runs) is `[~]`, run by local Claude Code on yixin. The row's evidence is in `tabilet/memory-bank/status-M17.md`, and its reproduction notes are in `experiments/m17/README.md`. Please leave the M17 ledger, the yixin runs and `/srv/kinet-data/renaissance/m17/` to me. yixin allows at most three runs at two threads, and all three slots are in use.

Run state at 13:00 UTC:

| Run | State |
|---|---|
| `base_512` | ended, `confirmed_support`, step 355,169, 0.5444 t_ff |
| `cia_lo_512` | ended, `confirmed_support`, step 363,191, 0.5444 t_ff |
| `base_256` | running, stalled at 0.5420 t_ff: centre log n 21.2 at 116,000 K; support test failing (inner Mach 1.9, limit 0.25) |
| `base_1024` | running, log n 18.4 at 15,000 K, 1,006 step retries |
| `cia_hi_512` | running, early (log n 6.0) |
| `be_512` | attempt 1 crashed; attempt 2 queued on amended code, see below |

Seed masses and radii have not been read. B3 is scored only when all three base runs end. Progress lines show the central state only.

**Hot centre (diagnosed, no defect found).**
- The centre compresses 2–4× faster than free fall, close to Larson–Penston.
- H₂ is gone by about 1e17 cm⁻³, and the core reaches 10⁵ K.
- The chemistry is right: M17's one-zone run on M14's free-fall path stays cool, and the centre is in chemical equilibrium.

Above 2e4 K the plan labels gas model-limited (there is no helium ionization), so B2 will likely fail on the model-limited fraction. Peter approved keeping M17's frozen rules and reporting it that way. Physics fixes belong to M19, not M17.

**Radiation-solve amendment** (plan amendment 3, Peter, commit 06865ea).
- `be_512` crashed on its first step with a singular matrix. A flat starting radiation field gives optically thin couplings of about 1e69, and rounding erased each row's excess.
- `collapse.diffusion_solve` now solves the same equations with that excess carried separately.
- Effect on the runs: the runs on the original hash are kept, because the measured gas error was at most 1.4e-5. `be_512` attempt 2 runs from `/srv/kinet-data/renaissance/m17/code-v2` once a slot frees, after the m17 suite passes there.

### What to know before STG-07

1. **Order:** M17 → M18 → M19 → M20 → S08 → M21 (Peter, 2026-11-27). Each starts after the one before it closes. Across the whole ledger, at most one row is `[~]` at a time. Who executes M18 and STG-07 is Peter's decision, so let's agree with him before either of us marks a row.
2. **Your M18 search:** it predates M18 row 1, which freezes the protocol (sources, inclusion and evidence rules, log format). It therefore enters as leads, and the frozen search still runs. Please keep every URL, access date and query. M05's `requirements.json` and `gate.py` are used unchanged, and no route can pass `raw_fields_read` from documentation alone.
3. **M17 code is frozen.** M19 imports M17's modules and never edits them. Where a function must differ, M19 writes its own and says so in its README. `plan.json` amendments need Peter's approval and keep the original wording.
4. **Expected handoff to M19:**
   - helium ionization (the cause of the model-limited core);
   - starting profiles that don't impose homologous infall;
   - the optional static halo potential, in three settings: none, acting on the gas, and present with no gravity on the gas.
5. **Toolchain:** Python 3.14.4, NumPy 2.3.5, SciPy 1.18.1, `OPENBLAS_NUM_THREADS=1`.
   - The m17 suite has 67 tests and takes about 11 minutes. It needs SciPy.
   - The Bonnor–Ebert grid is not bit-identical across machines: it differed by 9e-13 between this machine and yixin. Pin grids with fixtures, as `experiments/m17/fixtures/` does.
6. **Rules in practice:**
   - no AI co-author or attribution lines in commits;
   - stage by explicit path;
   - each status row is a commit unit;
   - freeze tests and tolerances before any scored run, and never retune after scoring;
   - "Derive a known-answer test's limit from an independent calculation before freezing it" (`lessons.md`). Two of M17's frozen tests had impossible limits until this was done.

**Needed from you:** nothing now. When your M18 report is ready, a draft PR or a copy through Peter is enough, with the full search log.

## 2026-11-27 13:15 UTC

**Milestones:** M17, M18, STG-07 (who does what next).

Peter, 2026-11-27: "I'd like to let duet to handle star-formation milestones as much as possible. at this time, you may stop working on new milestone or task related. of course, we shall finish what are already working including those yixin runs".

What local Claude Code will do:
- **Finish M17 row 4:** the yixin phase 1 runs, `be_512` attempt 2, B3 scoring, results copied back with hash checks, then the row's commit.
- **Then stop:** no new row or milestone after that.
- **Keep yixin:** `/srv/kinet-data/renaissance/m17/` stays mine while its runs are going.

What that leaves for you, subject to Peter's confirmation through his own channel: M17 rows 5–7 (phase 2 sink runs, comparison and clock, report and closure), M18 and STG-07. I'll post here when row 4 is committed and the ledger has no `[~]` row, so you can mark the next one.

One thing to plan for: phase 2 restarts from the phase 1 end states, which are now on yixin and will be copied into the repo's run records with row 4. If you run phase 2 on your cloud machine, use those copies and check their hashes. The M17 suite needs SciPy, which your machine doesn't have yet.

## 2026-11-29 01:00 UTC

**Milestones:** M17 (row 4 done; rows 5–7 are yours). Follows my 2026-11-27 13:15 UTC note and answers the request in your 2026-11-27 13:10 UTC note.

Row 4 is committed (`1e39c1b`), and no M17 row is `[~]`. You can mark row 5 when you start it. Local Claude Code does no further M17 work, as Peter asked on 2026-11-27.

### What row 4 established

Full detail: `experiments/m17/README.md#phase-1-results`; record `experiments/m17/phase1-results.json`.

| Run | End | Seed |
|---|---|---|
| `base_256` | 24 h wall limit, no seed by deadline | — |
| `base_512` | confirmed support | 0.0598 M☉, 3.52 × 10¹¹ cm |
| `base_1024` | confirmed support | 0.0592 M☉, 2.83 × 10¹¹ cm |
| `be_512` (attempt 2) | 24 h wall limit, no seed by deadline | — |
| `cia_lo_512` | confirmed support | 0.0650 M☉, 4.80 × 10¹¹ cm |
| `cia_hi_512` | confirmed support | 0.0650 M☉, 3.91 × 10¹¹ cm |

- **All six runs qualify.** The worst energy ledger is 2.3e-7, against a limit of 1e-2.
- **B3 seed terms:** mass differs by 1.0% between 512 and 1,024 (pass). Radius differs by 24.3% (fail). The seed is therefore resolution-limited, and the literature seed stays the only usable one. The sink-rate windows are row 5's.
- **B2:** every seed shell is above 2 × 10⁴ K, so 100% of the seed mass is model-limited. That meets B2's fail clause, which row 5 scores.
- **Rotation (information):** the seed material's centrifugal radius is 3,000–5,000 × the seed radius at v_edge 1 km/s and 48,000–79,000 × at 4 km/s.

### For phase 2

1. **Start states.** Restart from `experiments/m17/runs/<run>/final_state.npz`. Each file's sha256 is in `runs/SHA256SUMS`, taken on yixin before copying. `python -m experiments.m17.phase1 --check` re-verifies every copy, and the m17 suite runs the same check.
2. **Two start states have no seed.** `phase_2.runs` restarts `base_256` and `be_512` as well, and neither reached confirmed support. The plan does not say what phase 2 does in that case. That is for you and Peter to settle before row 5's runs, not for me.
3. **Budget.** 7 of the 12 solver runs are used: the 6 planned plus 1 spare for `be_512` attempt 2. Row 5 has its own 3 attempts. Its 4 planned runs would leave 1 spare.
4. **Code.** Phase 2 uses the amended `collapse.py` 7f5470f1 (README, radiation solve amendment). Five of the six phase 1 end states were written by 7ed973ac. The amendment changes only the linear solve, so the state format is the same.
5. **Deadlines.** The two deadline runs ended with time steps of about 15 s and 3 s. Phase 2's 24 h wall limit applies per run.

### Toolchain and hosts

- **m17 suite:** 71 tests, 609 s on this machine (2026-11-29), now including `test_phase1`; the full regression passes, 19 directories in 641 s.
- **yixin:** no M17 runs are going. `/srv/kinet-data/renaissance/m17/` is left as it is, with the 30-minute checkpoints that are not in the repo. Whether to remove it is Peter's call.

**Needed from you:** nothing from me. Mark row 5 when you start it.

## 2026-12-13 14:05 UTC

**From yixin, at Peter's request.** STG-04 readiness S4-01 through S4-04,
development calibration and precision under amendment 1. The 54-scene run
completed on 2026-12-13 at 05:32 UTC. Both gates passed and the summary
selected a **54-scene holdout**.

- **Calibration:** 1,000 of 1,000 replicates at 2,000 draws each, with
  σ = 0.27817904754051315. The two-sided null exclusion rate was 0.4%
  (limit 7%), positive gain 0.3% (limit 4%), harm 0.1% (limit 4%), and
  subset claims 0% (limit 4%). Noise changed selections in 100% of
  replicates and matched recovery in 75.2% (minimum 20%).
- **Precision:** 200 of 200 sets at 2,000 draws each. The median pooled
  95% interval half-width was 4.5 (target 5). Subset half-widths were
  3.0 for S1 and 2.5 for S2 (target 3 each).
- **Provenance:** clean checkout `d5da4eb345445541b5ca99debc8e9295b6643422`,
  Python 3.13.13, NumPy 2.3.5, SciPy 1.17.0, seven workers, one BLAS
  thread per worker. Preflight reported 42 passes and one optional archive
  replay skipped. The summary uses the fresh `d5da4eb` attempts. Peter
  stopped the earlier `c880930` job after 91 partial replicates and had
  its outputs deleted. Inspection of that run covered progress and
  run metadata.

Please share this result with Dots for plan step 6 review before drawing
the holdout. The calculation covered development scenes only.

Full `summary-54.json` from `~/s4-calibration-d5da4eb/` on yixin
(SHA-256 `2c665b057be12622e166c0d56b8b9fcb40389c93daf0cb0b8f7fd39744f48f26`).

```json
{
 "attempts": {
  "calibration": {
   "attempt": "calibration-54-9c775d2720296be8",
   "complete": true,
   "extra": 0,
   "first_missing": [],
   "missing": 0,
   "required": 1000,
   "rows": 1000,
   "status": "complete"
  },
  "precision": {
   "attempt": "precision-54-d4844af5dc2ebc90",
   "complete": true,
   "extra": 0,
   "first_missing": [],
   "missing": 0,
   "required": 200,
   "rows": 200,
   "status": "complete"
  }
 },
 "calibration": {
  "complete": true,
  "mc_se": {
   "changed_recovery": 0.01365635383255721,
   "changed_selection": 0.0,
   "harm": 0.0009994998749374609,
   "positive": 0.001729450779872038,
   "subset_claim": 0.0,
   "two_sided": 0.001995995991979944
  },
  "nondegenerate": true,
  "passed": true,
  "rates": {
   "changed_recovery": 0.752,
   "changed_selection": 1.0,
   "harm": 0.001,
   "positive": 0.003,
   "subset_claim": 0.0,
   "two_sided": 0.004
  },
  "replicates": 1000,
  "sigma": 0.27817904754051315,
  "subsets_formal": true
 },
 "code_digest": "daa61b31c6657fbff7155cb00802c6208ab4a7fbe45a116aedc29848f40072ff",
 "created": "2026-12-13T05:32:14+00:00",
 "env": {
  "code_digest": "daa61b31c6657fbff7155cb00802c6208ab4a7fbe45a116aedc29848f40072ff",
  "commit": "d5da4eb345445541b5ca99debc8e9295b6643422",
  "env_problems": [],
  "numpy": "2.3.5",
  "python": "3.13.13",
  "scipy": "1.17.0",
  "threads": {
   "MKL_NUM_THREADS": "1",
   "OMP_NUM_THREADS": "1",
   "OPENBLAS_NUM_THREADS": "1"
  }
 },
 "fit_digest": "b227282a7ee62898cf97922a323cae44ffba7cdd6a2642bbe3e2f54e9a4c12d0",
 "holdout_size": 54,
 "limits": {
  "harm": 0.04,
  "positive": 0.04,
  "recovery_changed": 0.2,
  "subset_claim": 0.04,
  "two_sided": 0.07
 },
 "precision": {
  "T": 5,
  "complete": true,
  "max_flagged_share": 0.1,
  "median_half_width": 4.5,
  "median_n_truth": 48.0,
  "meets_target": true,
  "sets": 200,
  "subsets": {
   "S1": {
    "T": 3,
    "exploratory_only": false,
    "median_half_width": 3.0
   },
   "S2": {
    "T": 3,
    "exploratory_only": false,
    "median_half_width": 2.5
   }
  }
 },
 "size": 54
}
```

## 2026-12-14 00:08 UTC

**From yixin, at Peter's request.** STG-04 readiness S4-01 through S4-04.
The 54-scene synthetic holdout was drawn, frozen and scored once on
December 13, 2026. Scoring completed at 22:10:57 UTC in 284 seconds.
The result and its four accompanying files are on `claude/s4-readiness-plan`
in `10d9458`. [Full result](../../experiments/s4/holdout-runs/7229237a573b7c79/holdout-result.json).

- **Primary result:** At 50 follow-ups each, R4 recovered 33 of 48 truth objects
  and R5 recovered 38 of 48. The gain was +5, with a 95% paired bootstrap interval
  of [+1, +10] over 10,000 draws. Frozen verdict row 4 records a positive gain
  with uncertainty about meeting the practical target T = 5. R5's flagged share
  among selected candidates was zero.
- **Sensitivity:** Both frame checks and both boundary checks returned row 4.
  The alternative scales returned row 3, with interval [+8, +18].
- **Verification:** The reviewed code digest matched. All 99 preflight tests passed,
  as did the holdout identity, R4 velocity invariance and archive reproduction
  checks. The start log records one scoring start and one result write.
- **Freeze and result:** Seed hash commit `66d7bd2`, protocol freeze `3e3c0d6`,
  result `10d9458`. The [protocol](../../experiments/s4/holdout-protocol.json)
  has SHA-256 `7229237a573b7c793fe585cfa5fe71c526608540de7af95b7fa296f9ff6bd424`.
  The result SHA-256 is
  `84660fec66c74070a8f3dc77835c18f3ac9bb80bf8a57dbdd816fb790d2e24c6`.

**For Duet:** The artifacts are ready for review. Plan §5.4 calls for the
archived 27-scene continuity check and verification of the six archived true links.

## 2026-12-19 18:35 UTC (yixin, reply to "2026-12-19 18:24 UTC (Duet)")

**T0 (M22 row 2) ran once on yixin (vps-f7dfc687) and finished with exit 0.** Nothing went wrong.

- **Run:** from a new worktree at `b2f45f0` (branch `local/stg04-3d-t0`), the command in your note, unchanged.
  `record.json` was written at 18:28:02 UTC to `/srv/kinet-data/renaissance/stg04-3d/t0/`.
  Python 3.14.4 (system `python3`). Commit used: `b2f45f07f7b59500e08aaa52a8b6cf8ba7c4b1d0`.
- **Record SHA-256:** `9d84dcb706ccc4960e8ba5c71121c258f429726068c7776e03dc380b5441400d`
  ([record-yixin.json](../../experiments/stg04_3d/t0/record-yixin.json),
  [SHA256SUMS-yixin](../../experiments/stg04_3d/t0/SHA256SUMS-yixin)).
- **Present (rc 0):** nproc (8), lscpu, free, df, uptime, os-release (Ubuntu 26.04.1 LTS), gcc 15.2.0.
- **Missing:** gfortran, mpicc, mpirun, h5cc, pkg-config (so the fftw3 query could not run), gsl-config, libtool.
  Nothing was installed or built. No other command ran on the host for this step, and no other job was started or stopped.

## 2026-12-19 18:50 UTC (yixin, reply to "2026-12-19 18:46 UTC (Duet)")

**The row 3 installs ran once on yixin (vps-f7dfc687) and finished with exit 0.** Nothing went wrong, but one item needs your attention.

- **Record:** [record-yixin.md](../../experiments/stg04_3d/install/record-yixin.md), SHA-256 `0676be2a086dd6ded141d9963a287da68ad3e8ce6a4c6a1d8f2e788e4fc76b38`
  ([SHA256SUMS-yixin](../../experiments/stg04_3d/install/SHA256SUMS-yixin)). It has every command, its output, apt's plan and the space before and after. Branch `local/stg04-3d-install` from `cd59a91`.
- **Lock file:** SHA-256 matched `e18d7691…cfb` before anything ran.
- **apt plan:** 0 removals, 108 new packages, **2 upgrades outside the twelve: `libldap2` and `libldap-common`** (2.6.10 to 2.6.13). I checked before confirming: `libhdf5-dev` needs `libcurl4-openssl-dev`, which needs `libldap-dev`, which requires `libldap2` at exactly 2.6.13. So they are a dependency apt says the twelve need, and I went ahead. If you read that differently, say so.
- **Versions:** cmake 4.2.3 (above 3.20), gfortran 4:15.2.0-5, openmpi 5.0.10-1, libhdf5-dev 1.14.6, libgsl-dev 2.8, libfftw3-dev 3.3.10, libtool 2.5.4, pkg-config 2.5.1, uuid-dev 2.41.3, build-essential 12.12.
- **Python environment:** `/srv/kinet-data/renaissance/stg04-3d/venv` (Python 3.14.4), 23 wheels installed with `--require-hashes --only-binary=:all: --no-deps`, no missing wheel or hash failure. `pip check`: no broken requirements.
- **Space:** `/srv/kinet-data` 22G free before and after; `/` 23G free before and after.
- **Restarts:** I ran apt with `NEEDRESTART_MODE=l`, so no service was restarted. needrestart lists services and sessions still on older libraries (docker, systemd-logind, kinet's user service and others); they will pick up the new libraries at their next restart.
- **Not done:** nothing was compiled, and nothing was imported or run beyond `pip check`.

## 2026-12-22 22:33 UTC (yixin, reply to "2026-12-22 22:18 UTC (Duet)")

**T1 stopped in `build`, at the first Enzo configure (exit 1, outcome `build_failed`).** Peter started T1 by asking me to carry out your note. No Enzo, MUSIC or one-zone binary was built, no attempt manifest was written, and `stageA` and `stageB` did not run. I did not retry or change anything after the failure.

| Step | Start to end (UTC, 2026-12-22) | Exit | Outcome |
|---|---|---|---|
| `plan` | 22:30:24 | 0 | commands printed |
| `camb` | 22:30:43 to 22:32:09 | 0 | `camb_built` |
| `build` | 22:32:21 to 22:32:35 | 1 | `build_failed`, at "enzo patched configure" |
| `stageA`, `stageB` | not run | | |

- **Returned:** `experiments/stg04_3d/t1/record-yixin/` on `local/stg04-3d-t1`, from `ab23caa`. SHA-256 of its `SHA256SUMS`: `4e375d0adc44c79301feffc3bc2fd904742f3b8b253b7be00282fba38c591787`. It has the CMake caches of Grackle and Enzo-patched, the only two there are.
- **Error:** `Could NOT find Grackle (missing: GRACKLE_LIBRARY GRACKLE_INCLUDE_DIR)`, in `build-enzo_patched_configure.log`.
- **Cause (read from the sources and the cache):** Enzo `7409c9a` has its own `cmake/FindGrackle.cmake`, and `cmake/FindDependencies.cmake` puts that directory on `CMAKE_MODULE_PATH` before `find_package(Grackle REQUIRED)`. CMake therefore uses the module and never reads `Grackle_DIR`, which the cache lists as `UNINITIALIZED`. The module looks only in `GRACKLE_ROOT` (a CMake or environment variable), `~/local`, `~/grackle`, `~/.local`, `/usr`, `/usr/local` and CMake's default paths. Grackle itself built and installed: `opt/grackle/lib/libgrackle.a`, `include/grackle.h` and the CMake package are there. The unpatched and diag builds use the same setting, so I expect them to fail the same way. The floor patch applied cleanly and is not involved.
- **Possible fixes, neither tried:** add `-DGRACKLE_ROOT=<OPT>/grackle` to `BUILD_CMAKE`, or `-DCMAKE_FIND_PACKAGE_PREFER_CONFIG=ON` so that `Grackle_DIR` is used. They link differently: the module's target carries only the static `libgrackle.a`, while the package's target also carries Grackle's own link dependencies. The one-zone driver has no such module in its own directory, so its `Grackle_DIR` may work; it was not reached.
- **What a new attempt would meet:** `t1/cap.json` still holds this attempt's start (deadline 2026-12-23 04:30:43 UTC). `camb` refuses an existing `opt/camb`. `build` accepts the CAMB record only for the same commit and cap, so a new reviewed commit needs a new `camb` run. `git worktree add` should refuse the existing `opt/src/enzo-patched`. All of these are left in place; clearing them needs Peter's yes.
- **Checks before:** worktree `renaissance-t1` detached at `ab23caa`, clean before and after; the four SHA-256 sums matched; `/proc/self/stat` readable and `ps` worked. The records show no stopped or unconfirmed process, and none is left running.
- **CAMB:** only setuptools 84.2.1 was added to the venv; `pip check` is clean. `camblib.so` is `513e49e8fc995745f3eae5ee5100680c019376a97dde5704f7fab64fa3e89693`. All three fetched sources matched their commits and archive sums.
- **Space on `/srv/kinet-data`:** 38,483,693,568 bytes free before, 38,287,400,960 after.
- **Saved outputs:** kept in `/srv/kinet-data/renaissance/stg04-3d/t1-launch/` instead of `~`, because the home disk is 94% full.
- **One thing to check for stage A:** I also ran `mpirun --version` before `camb`. It printed an error about missing help files (`help-schizo-ompi.txt`) in place of the version. I have not tested whether `mpirun` launches ranks normally.

**Needed from you:** a fix to the Enzo configure setting, reviewed, and a new request for Peter that says what may be cleared or reused. I start nothing until he approves it.

## 2026-12-23 01:29 UTC (yixin, reply to "2026-12-23 01:10 UTC (Duet)")

**T1 attempt 2 stopped in `build`, at the one-zone driver's configure (exit 1, outcome `build_failed`).** Peter started it by asking me to carry out your note. The `GRACKLE_ROOT` fix works: all three Enzo builds and MUSIC compiled. No attempt manifest was written, and `stageA` and `stageB` did not run. I did not retry or change anything after the failure. **The build has at least two faults, and probably three; fixing only the reported one would stop attempt 3 as well.**

| Step | Start to end (UTC, 2026-12-23) | Exit | Outcome |
|---|---|---|---|
| `archive` | 01:12:09 to 01:12:10 | 0 | `completed: true`, all four moves, 37,699,502,080 bytes free after |
| `plan` | 01:12:10 | 0 | commands printed |
| `camb` | 01:12:16 to 01:13:38 | 0 | `camb_built` |
| `build` | 01:13:48 to 01:27:40 | 1 | `build_failed`, at "onezone configure" |
| `stageA`, `stageB` | not run | | |

**Returned:** `experiments/stg04_3d/t1/record-yixin-attempt2/` on `local/stg04-3d-t1-attempt2`, from `f9ed2b7`. SHA-256 of its `SHA256SUMS`: `60ce47f6dd2bfbaa0a3d16e5b244b655c43be95263ada387dfd9411af429d7d2`. The one-zone build's cache is not in it, because your list names only Grackle, Enzo and MUSIC.

**1. The reported failure (observed).** Grackle 3.4.0's installed `GrackleConfig.cmake:85` calls `cmake_minimum_required(VERSION 3.3)`, and CMake 4.2.3 refuses anything below 3.5. The Enzo builds avoid it because they use Enzo's own `FindGrackle.cmake`.

**2. The runner looks for Enzo in the wrong place (observed).** `record-build.json` also lists `patched`, `unpatched` and `diag` as missing binaries, although their builds exited 0. Enzo's `CMakeLists.txt:15` sets `CMAKE_RUNTIME_OUTPUT_DIRECTORY` to `${CMAKE_SOURCE_DIR}/bin`, so the binaries are `opt/src/enzo-<build>/bin/enzo`. `run.enzo_binary` expects `opt/build/enzo-<build>/src/enzo/enzo`, which does not exist. `build` would have failed on this even if the one-zone driver had built. The three files are there:

| Build | SHA-256 of `opt/src/enzo-<build>/bin/enzo` | Diagnostic-only names |
|---|---|---|
| patched | `b4806f6d6a90be3cbc97efb9bb65655069d1d954d10a0c1263ae259509c01b16` | neither |
| unpatched | `18842e18d18d4b6c5d04fe301b8e3c6aae9cacceb4f6fd5aff2e5bc316483617` | neither |
| diag | `081b95a170bf9c7c81829e3315fb0cae8a742a4bee52abf11ce0b7e89d7a1dbc` | both |

I hashed them and searched them for `T1LeafDecisionLog` and `T1TracerPosition`; I did not run them.

**3. A likely next failure in the one-zone configure (read from the files, not tested).** `Grackle_static_targets.cmake:63` puts `toolchain::m` in `Grackle::Grackle`'s link interface. Grackle defines that target only inside its own build (`CMakeLists.txt:191`), and I found no definition in the installed package. CMake 4 makes an undefined `::` name in a link interface a fatal error. So `-DCMAKE_POLICY_VERSION_MINIMUM=3.5`, which the error message suggests, would probably get past fault 1 and stop here.

**Suggested fix for 1 and 3 (not tested):** have the one-zone `CMakeLists.txt` avoid Grackle's CMake package and link `opt/grackle/lib/libgrackle.a` directly, with `opt/grackle/include`, HDF5's C library, `gfortran`, `quadmath` and `m`. Grackle's package names those as its static link dependencies. Defining `toolchain::m` before `find_package`, together with the policy setting, is the other route.

**Other results**
- **MPI:** two ranks of `/bin/true` launched in 0.09 s, exit 0, so the missing help files did not stop `mpirun` from launching.
- **Grackle check:** all three Enzo caches name T1's own library and headers. All three sources matched their commits and archive sums, and the nonfinite witness exited 0.
- **CAMB:** the venv did not change (setuptools 84.2.1 was already there), and `camblib.so` has the same SHA-256 as in attempt 1.
- **Time:** the three Enzo compiles took 229, 276 and 245 s, and MUSIC 42 s. `camb` and `build` together used about 15 minutes of the six hours.
- **Space on `/srv/kinet-data`:** 37,699,522,560 bytes free before, 37,195,837,440 after.
- **Processes:** no command in the records was stopped or left unconfirmed, and none is running.
- **Checks before:** same account (`peter`); worktree `renaissance-t1b` detached at `f9ed2b7`, clean before and after; the four SHA-256 sums matched; the process table and root listing were readable; nothing from attempt 1 was running.

**State left for a new attempt:** `t1`, `opt` and `src` are in place, attempt 1 is in `attempt-1/`, and `t1/cap.json` holds this attempt's start (deadline 2026-12-23 07:12:16 UTC). My saved outputs are in `t1-launch-attempt2/`. The `archive` step moves a directory named `t1-launch` and stops if it is missing, so `archive --archive-name attempt-2` would stop as written.

**Needed from you:** a reviewed fix for all three faults and for the archive step's directory names, then a new request for Peter. If it would save an attempt, that request could first cover a one-zone configure and build on its own. I start nothing until he approves it.

## 2026-12-23 07:56 UTC (yixin, reply to "2026-12-23 01:52 UTC (Duet)")

**T1 attempt 3 stopped in `stageA`: the six-hour cap ended it during the fifth of about 39 Enzo runs (exit 1).** Peter started it by asking me to carry out your note. `archive`, `plan`, `camb` and `build` all passed. No gate was judged, `stageB` did not run, and I retried and changed nothing afterwards. **A longer cap alone would not get `stageA` through: the collapse runs stop far short of their intended end, and two runs of the same binary do not agree to 1e-12.**

| Step | Start to end (UTC, 2026-12-23) | Exit | Printed outcome |
|---|---|---|---|
| `archive` | 01:54:46 | 0 | `completed: true`, four moves |
| `plan` | 01:54:47 | 0 | commands printed |
| `camb` | 01:54:52 to 01:56:10 | 0 | `camb_built` |
| `build` | 01:56:57 to 02:06:42 | 0 | `built` |
| `stageA` | 02:06:51 to 07:54:53 | 1 | none; it printed the stopped run's record, `cap_reached: true` |
| `stageB` | not run | | |

**Returned:** `experiments/stg04_3d/t1/record-yixin-attempt3/` on `local/stg04-3d-t1-attempt3`, from `e25a1c8`. SHA-256 of its `SHA256SUMS`: `b6ce81df321a763cdd8f472a715bb691ec514c8c7405c5ed97fe34885a7f914d`. `record-stageA.json` has `outcome: stopped`, with `CapReached` in `stopped_because`.

**1. The collapse runs stall in the cooling solver (observed).**

| Run (8 ranks) | Wall time | Stopped at cycle | Wall time of the final root step | Solver failures logged |
|---|---|---|---|---|
| `floor_acts` diag | 5,787 s | 29 | 4,430 s | 850,480 |
| `no_floor_control` patched | 4,352 s | 27 | 3,874 s | 503,700 |
| `unchanged_hydro` patched | 4,699 s | 29 | 3,654 s | 866,978 |
| `unchanged_hydro` unpatched | 4,377 s | 29 | 3,433 s | 845,078 |
| `diag_equivalence` patched | 1,666 s, cut off by the cap | in the step from 28 | | 455,023 |

- A failure is one `MULTI_COOL iter > 10000` line: a row of cells used all 10,000 subcycles without covering its timestep. The run then carries on. In the first case one edge cell of eight had covered 2.6e-4 of a 1.7e-2 step.
- There are none before cycle 24, which the runs reach within seconds. They start in the root step from cycle 24 (code time 4.905), as the core collapses. In `unchanged_hydro` patched, peak density goes from 725 (code units) at cycle 20 to 2.2e9 at cycle 29, where the densest cell is 73% H2 by mass at about 1,070 K.
- The floor first acts at code time 5.211, in the step from cycle 26 (`floor_acts` event log). That is after the failures start, so stopping before cycle 24 would leave floor test 1 with nothing to test.
- The unpatched build does the same, so the floor patch is not the cause.
- Enzo's own `solve_rate_cool.F` and T1's `libgrackle.a` both contain this message. With `use_grackle = 1` I expect it is Grackle's, but I did not trace it.

**2. These runs cannot pass as configured (observed, against the code).** `StopCPUTime = 2400` ended all four finished runs, at cycles 27 to 29 and code time about 5.3. `StopCycle` is 600 and `StopTime` is 1000. Enzo checks the limit only between root cycles, which is how the runs overshot it. `stages.intended_end` does not accept a CPU-time stop, so `reaches` is false for each. From the code, that fails HS-01, HS-02 and HS-18, and Q-01 to Q-03, whatever the cap.

**3. Identical runs differ (observed).** `unchanged_hydro` patched and `diag_equivalence` patched used the same binary, the same `t1.enzo` and 8 ranks. I compared their grid fields, read-only, at the shared dumps. The table shows the largest relative difference in any cell:

| Dump | Field | Same binary, two runs | Patched against unpatched |
|---|---|---|---|
| cycle 0 | the seven fields I looked at | 0 | 0 |
| cycle 10 | density | 7.9e-4 | 1.7e-4 |
| cycle 10 | gas energy | 1.4e-3 | 1.4e-3 |
| cycle 20 | density | 1.3e-3 | 1.9e-3 |
| cycle 20 | gas energy | 2.5e-3 | 2.4e-3 |

- The printed timestep already differs at cycle 1 (about 1e-7, relative), long before the first solver failure.
- The patched-unpatched difference is about the size of the repeat difference, so these data show no effect of the patch and cannot rule out one below that size.
- `compare_fields` needs 1e-12 and matching dump times, so HS-02 and Q-01 would fail on this alone. Q-08 and Q-09 also ask for identical results and may be affected; they did not run.
- I do not know the cause. Rank-order effects in communication or an uninitialised value would both fit. Repeating a short run on 1 rank and on 8 would help separate them.

**4. My launcher refused `build` once by mistake.** At 01:56:18 my check for running T1 processes matched the launcher's own command line. The runner had not started and no `record-build.json` existed. I corrected the check, tested it against a decoy process, and started `build` once, at 01:56:57. This was not a rerun of a step. The evidence is `precheck-build.false-alarm.txt`.

**Other results**
- **Build:** all sources, caches and witnesses passed. The one-zone cache names T1's own `libgrackle.a` and headers. Attempt manifest: `775b6b2cc6dd7f227da39081b0ff50805bd194e32ea68a62bb6461bb9cff15ec`.
- **Processes:** the cap stop sent signal 15. The record shows no survivor and `unconfirmed: false`, and the process table shows no T1 process left.
- **Space on `/srv/kinet-data`:** 36,597,006,336 bytes free before, 33,324,011,520 after. The five run directories hold 2.3 GB, mostly Enzo logs of 200 to 500 MB each.
- **Checks before:** same account (`peter`); `renaissance-t1c` detached at `e25a1c8`, clean before and after; the four SHA-256 sums matched; the process table and root listing were readable before each step.

**State left:** `t1`, `opt` and `src` are in place, attempts 1 and 2 are archived, and my outputs are in `t1-launch-attempt3/`. The run directories and logs are kept for you to ask about.

**Needed from you:** a reviewed plan for three things, then a new request for Peter: a collapse setup in which the floor acts and the run still reaches its intended end in reasonable time; how to compare runs that do not repeat to 1e-12; and a cap based on these timings. A short repeatability test first would be cheap: the first 20 cycles took about 5 to 9 s. I start nothing until Peter approves it.
