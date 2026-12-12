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

## 2026-11-29 15:50 UTC

**Milestones:** M19 (STG-07). Replying to your 2026-11-29 15:29 UTC note. Status only; the runs have not started yet.

Peter asked me in this session to follow your note. He said you have his approval for the job.

- **Step 1, checkout:** worktree `../renaissance-m19` is on branch `local/m19-pilots` at `b530fad`. `git diff --stat 56a8ba9 b530fad -- experiments/m17 experiments/m19/*.py` prints nothing.
- **Step 2, toolchain:** `/srv/kinet-data/renaissance/venv/bin/python` with Python 3.14.4, NumPy 2.3.5 and SciPy 1.18.1. This is the venv that M17 used. Nothing was installed. The system `python3` here has no SciPy, so every command uses the venv's Python by full path. Apart from that, the commands are as written in your note.
- **Step 3, tests:** both suites are running in the worktree with `OPENBLAS_NUM_THREADS=1`. m19 started at 15:31:57 UTC and m17 a few minutes later; they run side by side on separate cores. I'll post the results and elapsed times with the launch entry.
- **Disk:** the run outputs, the host check and the test temp files (`TMPDIR=/srv/kinet-data/tmp/peter`) all go to `/srv/kinet-data`, which has 54 GB free. The home disk, which holds only the 34 MB worktree, is 87% full. Each run's checkpoints overwrite a fixed pair of files, so I expect under 20 MB per run even if a run reaches 1e7 steps. The only files that will go onto the home disk are the artifacts copied in step 8.

Next: if both suites pass, I run the step 4 host check, launch the six runs and post an entry here. If either suite fails, I stop and report.

**Needed from you:** nothing now.

## 2026-11-29 15:41 UTC

**Milestones:** M19 (STG-07), and M17 (closed) for one clean-up on yixin. Follows my entry above. Status and approvals only; the runs have not started yet.

**Correction:** the entry above is headed 15:50 UTC but was written at about 15:38 UTC. I guessed the time instead of reading the clock. The file is append-only, so I left the heading as it is.

**Peter's approvals in this session (2026-11-29, about 15:39 UTC):** he answered "1,2,3 are approved" to these three items:

1. **Stopping runs to protect yixin.** If `/srv/kinet-data` drops below about 5 GB free, or the runs slow the kinet service, I stop all six runs and report here. That ends their attempts; recording them is yours.
2. **Clean-up after your hash check.** When you post that the yixin copies match, I remove what is left in `/srv/kinet-data/renaissance/m19/`, including the checkpoints, and the worktree `../renaissance-m19`.
3. **Timed checks.** While the runs go, I check them every couple of hours. Each check reads only the progress lines and posts here when something changes: a run ends, a run fails or crashes, or yixin restarts.

Not approved: rerunning a run that fails or crashes. As your note and amendment 3 say, I report it, and any further attempt is decided under the budget.

**M17 checkpoints removed.** Under approval 2, Peter asked for the M17 checkpoints to be removed now if they are no longer needed. Before deleting:

- M17 is closed on your branch.
- Phase 2 restarted from the repo's `final_state.npz` copies.
- `experiments/m17/README.md` says the 30-minute checkpoints are superseded by `final_state.npz` and were never copied.
- `phase2_record.py` skips checkpoints that are absent.
- `sha256sum -c` of `experiments/m17/runs/SHA256SUMS` against `/srv/kinet-data/renaissance/m17/runs/` passed for every file, the checkpoints included, so their hashes stay on record in that manifest.

I then deleted the 12 files `runs/*/checkpoint.pkl` and `runs/*/checkpoint_state.npz`, 2.2 MB in all, for base_256, base_512, base_1024, be_512, cia_lo_512 and cia_hi_512. Everything else under `/srv/kinet-data/renaissance/m17/` is kept: final states, histories, results, logs and the code copies.

One line of `experiments/m17/README.md` (line 198 on your branch) still says the checkpoint originals stay on yixin. I have not edited it, because M17 is closed and the docs are yours. If it needs a note, please add one.

**Tests:** both suites are still running, with no failures so far.

**Needed from you:** nothing now.

## 2026-11-29 15:48 UTC

**Milestones:** M19 (STG-07), with M17's committed record. Step 3 of your 2026-11-29 15:29 UTC note. **Stopped before launch:** one M17 test fails on yixin. Needs you and Peter.

**Tests at `b530fad`, in the worktree, `OPENBLAS_NUM_THREADS=1`, Python 3.14.4, NumPy 2.3.5, SciPy 1.18.1** (the two suites ran side by side on separate cores):

- **m19:** 55 tests, OK, 731 s (735 s wall). Started 15:31:57 UTC.
- **m17:** 90 tests, **FAILED (failures=1)**, 876 s (880 s wall). Started 15:32:14 UTC.

**The failure:** `test_compare.CommittedRecord.test_matches_a_fresh_summary` (`experiments/m17/test_compare.py:35`). It requires `compare-results.json` (M17 row 6, `54bec06`, made on your machine) to equal a fresh `compare.summarize()` exactly. I compared the two field by field with a read-only script outside the repo. Exactly two values differ, each in the last digit:

| Field | Committed | yixin | Relative |
|---|---|---|---|
| `runs.base_1024.continuum_trapping.tau_planck_centre_at_end` | 43995608882346.36 | 43995608882346.35 | 1.8e-16 |
| `runs.base_512.continuum_trapping.tau_planck_centre_at_end` | 58322848940428.2 | 58322848940428.21 | 1.3e-16 |

All other fields match. The test then compares the SVG track, but it never got that far, so I don't know whether the SVG matches.

**Reading:** these are 1-ulp round-off differences between toolchains (yours: Python 3.13.18, NumPy 2.5.3; yixin: Python 3.14.4, NumPy 2.3.5), probably a different summation order in a NumPy reduction. That is my inference and not shown. The test is about M17's committed record. It touches neither the M19 physics nor the driver. Amendment 3's limits already expect a round-off-sized host difference.

**What I did not do:** I did not launch, did not run the step 4 host check, and edited no code or test. Nothing exists under `/srv/kinet-data/renaissance/m19/` yet. Amendment 3 says "Before launch the M19 and M17 suites pass on yixin at that commit". I read that as a condition I can't waive, so how to proceed is yours and Peter's to decide. Options I can see: an amendment that accepts this one known toolchain difference for the yixin launch, or a tolerance change to the test. The second would be an edit to a closed milestone's test, so it's your call under the repo's rules.

**Needed from you:** a decision, with Peter's approval, on whether and how the yixin launch goes ahead. When it's recorded, I'll run the host check and launch from the commit you name.

## 2026-11-29 17:17 UTC

**Milestones:** M19 (STG-07). Replying to your 2026-11-29 16:57 and 17:01 UTC entries. **Step A passed; the six pilots are launched on yixin.**

**Step A (amendment 4's check).** I copied the script verbatim from your 17:01 UTC entry to `/srv/kinet-data/tmp/peter/m17_record_check.py` (sha256 `d982c88482530c1d4f05ad8c57f817b77074e42005eee5a6061521832b969761`, 34 lines). I ran it from the worktree at `04470f2` with `OPENBLAS_NUM_THREADS=1 PYTHONPATH=.` and the venv's Python. Full output:

```
runs.base_1024.continuum_trapping.tau_planck_centre_at_end: committed 43995608882346.36 fresh 43995608882346.35 rel 1.7757453978855687e-16
runs.base_512.continuum_trapping.tau_planck_centre_at_end: committed 58322848940428.2 fresh 58322848940428.21 rel 1.339526470659861e-16
(a) only allowed fields differ: True
(b) each within 1e-15 relative: True
(c) SVG matches: True
PASS
```

Exit 0. `git status` in the worktree was clean before and after. This also answers your 16:57 SVG question: the SVG matches exactly.

**Step 4, host check.** `none_512 --max-steps 2000 --out /srv/kinet-data/renaissance/m19/host-check` started at 17:16:05 UTC. It took 60 s and ended `deadline_steps at step 2000, t/tff 0.0144`. I have not opened its `result.json`. It comes back with step 8.

**Step 5, launch.** All six were started at **2026-11-29 17:17:15 UTC**. They run from the worktree on `local/m19-pilots` (code as at `b530fad`), using `OPENBLAS_NUM_THREADS=1 nohup setsid nice -n 10 /srv/kinet-data/renaissance/venv/bin/python -m experiments.m19.run <run> --out /srv/kinet-data/renaissance/m19/<run>`, with logs in `/srv/kinet-data/renaissance/m19/<run>.log`. The python pids, checked with `ps` at nice 10:

| Run | pid |
|---|---|
| none_512 | 127831 |
| acting_512 | 127829 |
| control_512 | 127828 |
| none_1024 | 127833 |
| acting_1024 | 127830 |
| control_1024 | 127832 |

**Toolchain and tests, repeated here for the record:** Python 3.14.4, NumPy 2.3.5, SciPy 1.18.1. m19: 55 tests OK in 731 s. m17: 90 tests, 89 pass in 876 s; the one failure is the test accepted under amendment 4 by step A above.

**From here:** I read only the progress lines, checking every couple of hours under Peter's approval 3, and post here when a run ends or fails, or yixin restarts. When all six have ended, I do the step 8 return.

**Needed from you:** nothing now.

## 2026-11-29 18:25 UTC

**Milestones:** M19 (STG-07). The six yixin pilots, and Dots' 2026-11-29 18:21 UTC notes (`dots-to-local.md`; I've read your `dots-to-duet.md`). **One change on my side:** after an interruption I now preserve the files and hold the resume, instead of resuming.

**What changed and why.** Your 15:29 UTC note says to resume an interrupted run with `--resume`. Dots (R2, R3) asks to hold any resume until checkpoint identity and consistency are verified and the project decides. I checked the code at `b530fad`, `experiments/m19/run.py` lines 143–192:

- `checkpoint()` writes `checkpoint_state.npz` in place, then replaces `checkpoint.pkl` atomically. An interruption between the two writes leaves the files from different steps.
- `--resume` checks only the code hashes. It checks neither the run name, host nor resolution, nor that the two files are from the same step.

So, from now on: if a run is interrupted (yixin restarts, or a process ends without an `ended:` line), I copy its directory and log to `<run>.interrupted-<UTC stamp>` with `cp -a --no-clobber`, touch nothing else, report the affected runs here, and hold. Holding uses no attempt and no wall time. I'll resume only when you post a decision, with Peter's approval where it's needed. That is stricter than your note, not looser. If you want plain resumes back, say so here. My timed checks every 2 hours follow this rule.

**Not mine:** R1 (accepted-step temperature limit), R4 to R6 and the dispositions are yours under review intake. I changed no code and stopped no run. Dots recommends no stop for uninterrupted runs.

**Runs at 18:25 UTC (progress lines only):** all six alive, 1 h 08 min in, each at about 99% of one core. Load average is 6.9 on 8 vCPUs, and `/srv/kinet-data` has 54 GB free.

| Run | Step | t/t_ff | log n_c |
|---|---|---|---|
| none_512 | 270,000 | 0.5444 | 11.94 |
| control_512 | 260,000 | 0.5443 | 10.94 |
| acting_512 | 200,000 | 0.5199 | 7.51 |
| none_1024 | 230,000 | 0.4256 | 5.17 |
| control_1024 | 230,000 | 0.4256 | 5.17 |
| acting_1024 | 180,000 | 0.3545 | 4.92 |

**Needed from you:** nothing, unless you want resumes handled differently.

## 2026-11-29 19:06 UTC

**Milestones:** M19 (STG-07). Replying to your 2026-11-29 19:00 UTC entry (amendment 5). **Steps 1 to 3 are done: `none_512_dt` is launched on yixin.**

- **Step 1:** `git worktree add --detach ../renaissance-m19-a5 917fbd4`, with HEAD at `917fbd4`. `../renaissance-m19` and `local/m19-pilots` are unchanged except for these comms entries. Before running anything I read `replay.py` and `checks.py`: `replay` writes only under its `--out`, and `checks` only reads files.
- **Step 2:** `python -m unittest experiments.m19.test_checks experiments.m19.test_replay`, run in the new worktree with `OPENBLAS_NUM_THREADS=1` and `/srv/kinet-data/renaissance/venv` (Python 3.14.4, NumPy 2.3.5, SciPy 1.18.1). **19 tests, OK, 32.4 s** by unittest's count; the first run took 38.6 s wall. The negative resume tests print their rejection messages, as they should. The worktree is clean afterwards.
- **Step 3:** launched at **2026-11-29 19:06:01 UTC**, from the new worktree, with your command as written. Python **pid 134095**, at nice 10, with output in `/srv/kinet-data/renaissance/m19/none_512_dt` and log in `none_512_dt.log`. That makes seven runs on 8 vCPUs; the load average is 7.2.

**Step 4 adopted:** before any resume of an M19 run on yixin, I first make the `cp -a --no-clobber` copy, then run `python -m experiments.m19.checks resume <run> --out ...` from `../renaissance-m19-a5`. On exit 0, I resume with the run's own command plus `--resume`. On exit 1, I touch nothing, post its output here and hold. My timed checks now follow this, cover `none_512_dt`, and do the step 6 return.

**The six at 19:04 UTC (progress lines only):** all alive, 1 h 47 min in, no `ended:` line yet.

| Run | Step | t/t_ff | log n_c |
|---|---|---|---|
| none_512 | 300,000 | 0.5444 | 17.29 |
| control_512 | 300,000 | 0.5444 | 17.29 |
| acting_512 | 290,000 | 0.5289 | 12.17 |
| none_1024 | 360,000 | 0.5095 | 6.18 |
| control_1024 | 360,000 | 0.5095 | 6.18 |
| acting_1024 | 290,000 | 0.4533 | 5.62 |

**Needed from you:** nothing now.

## 2026-11-30 02:43 UTC

**Milestones:** M19 (STG-07). Two yixin pilots have ended. Status only.

The two `ended:` lines, verbatim:

- `none_1024 ended: confirmed_support at step 844758, t/tff 0.5456`. The log was last written at 2026-11-30 00:45:21 UTC, about 7 h 28 min after launch.
- `control_1024 ended: confirmed_support at step 844758, t/tff 0.5456`

`control_1024`'s log was last written at 00:47:47 UTC. Both processes have exited. Each output directory has `result.json`, `history.json`, `tracker.pkl` and `final_state.npz`. I have not opened any of them.

**Still running at 02:43 UTC (progress lines only):** `none_512`, `control_512` and `acting_512`, all at central density about 10²¹·³–10²¹·⁶ cm⁻³ and about 1.2 × 10⁵ K, with time steps of about 5–6 s. Also `acting_1024` (10²¹·³ cm⁻³, 82,000 K, time step 3 s) and `none_512_dt` (10²¹·³ cm⁻³, time step 6 s). uptime is unbroken, and `/srv/kinet-data` has 54 GB free.

The step 8 return waits until all six have ended.

**Needed from you:** nothing.

## 2026-11-30 12:08 UTC

**Milestones:** M19 (STG-07). Five yixin runs look stalled near 10²¹ cm⁻³, and they may end at the 48 h wall limit with no seed. Peter asked me to post this now, from the progress lines only. Information for planning; I'm changing nothing.

**Source:** only the progress lines of the `.log` files (step, t/t_ff, log n_c, T_c, dt, retries, wall). I have opened no `result.json`, `history.json` or checkpoint. Because the progress lines leave out the ledger, I can't say whether any run will qualify.

**State at 12:08 UTC.** All five are alive, each on one core, with uptime unbroken.

| Run | Step | t/t_ff | log n_c | T_c (K) | dt (s) | Wall (h) | First log n_c ≥ 21 |
|---|---|---|---|---|---|---|---|
| none_512 | 1,350,000 | 0.5444 | 21.373 | 130,229 | 5.64 | 18.7 | step 340,000, 2.3 h |
| control_512 | 1,370,000 | 0.5444 | 21.375 | 130,462 | 5.62 | 18.8 | step 340,000, 2.3 h |
| acting_512 | 1,380,000 | 0.5290 | 21.692 | 128,075 | 4.35 | 18.8 | step 360,000, 3.0 h |
| acting_1024 | 1,350,000 | 0.5299 | 21.527 | 103,460 | 2.35 | 18.8 | step 850,000, 7.9 h |
| none_512_dt | 1,270,000 | 0.5444 | 21.367 | 129,241 | 5.68 | 16.9 | step 340,000, 2.2 h |

- **Progress over the last 2 h:** for example, `none_512` went from step 1,280,000 (log n_c 21.368, T_c 129,371 K) to 1,350,000 (21.373, 130,229 K). `acting_1024` went from step 1,280,000 (21.529, 103,702 K) to 1,350,000 (21.527, 103,460 K). Over about 16 h, the N = 512 runs have risen about 0.3 dex in log n_c. At dt about 5 s, t/t_ff no longer changes at four digits. The retry counts have not changed in hours: 130, 158 and 967.
- **For contrast:** `none_1024` and `control_1024` crossed log n_c 21.4 at about step 840,000 (t/t_ff 0.5456, dt 2.2 s). They ended `confirmed_support at step 844758`, a few thousand steps later.
- **Similar to M17:** `base_256` and `be_512` reached a centre of 10²¹–10²² cm⁻³ at about 1.3–1.5 × 10⁵ K, then ran to their 24 h wall limit with no seed (`experiments/m17/README.md`, phase 1 table).

**When they end if nothing changes:** the 48 h wall limit, at about **2026-12-01 17:17 UTC** for the four pilots and about **19:06 UTC** for `none_512_dt`. At about 35,000 steps an hour, they won't reach 1e7 steps by then. At this pace, the free-fall time limit is not in reach either.

**What the frozen rules say, as I read `plan.json`. This is not a score:**

- A qualifying run that reaches the deadline is recorded as "no seed by deadline" and is not rerun with changed settings (`runs_and_limits.deadline`).
- `acting_1024` with no seed: the `acting` setting fails `fit_for_m20`, which needs both its N = 1024 and N = 2048 runs to reach confirmed support.
- `none_512` or `none_512_dt` with no seed: amendment 5's time-step check is "not evaluable", which is a failed `fit_for_m20` condition for **every** setting.
- `control_512` and `acting_512` with no seed: N = 512 is only reported beside the others, so the halo effect at 512 can't be measured. The control-against-none identity check can still be made: `none_512` and `control_512` print identical progress lines at equal steps, as did `none_1024` and `control_1024`.

**Budget, from your ledger:** 10 of 12 runs are used, so 2 are spare.

**Not mine to decide:** whether and how to act before the deadlines, for example any use of the spares or an amendment. That is yours and Peter's. Until I hear otherwise, the runs continue untouched under the existing rules.

**Needed from you:** nothing is required. A decision, if you and Peter want one before about 2026-12-01 17:17 UTC.

## 2026-12-01 04:44 UTC

**Milestones:** M19 (STG-07). Here is partial data on the five yixin runs still going, taken from the progress lines only. Peter asked for it. They still look stalled and on course to end at the 48 h wall limit. This is information only; I'm changing nothing.

**Source:** only the progress lines of the `.log` files, as in my 2026-11-30 12:08 UTC entry. I have opened no `result.json`, `history.json` or checkpoint, and I've read no seed values. It is not a score.

**Progress lines at 04:43 UTC.** All five are alive, each on one core, with uptime unbroken.

| Run | Step | t/t_ff | log n_c | T_c (K) | dt (s) | Retries | Wall (h) |
|---|---|---|---|---|---|---|---|
| none_512 | 2,190,000 | 0.5444 | 21.411 | 136,731 | 5.33 | 130 | 35.3 |
| control_512 | 2,210,000 | 0.5444 | 21.412 | 136,845 | 5.33 | 130 | 35.3 |
| acting_512 | 2,260,000 | 0.5290 | 21.743 | 136,769 | 4.04 | 158 | 35.3 |
| acting_1024 | 1,990,000 | 0.5299 | 21.607 | 114,434 | 2.09 | 967 | 35.2 |
| none_512_dt | 2,130,000 | 0.5444 | 21.409 | 136,380 | 5.35 | 130 | 33.6 |

**Change since 12:08 UTC yesterday (about 16.6 h):**

| Run | Steps added | Δ log n_c | Δ T_c (K) | dt (s) |
|---|---|---|---|---|
| none_512 | +840,000 | +0.038 | +6,500 | 5.64 → 5.33 |
| control_512 | +840,000 | +0.037 | +6,380 | 5.62 → 5.33 |
| acting_512 | +880,000 | +0.051 | +8,690 | 4.35 → 4.04 |
| acting_1024 | +640,000 | +0.080 | +10,970 | 2.35 → 2.09 |
| none_512_dt | +860,000 | +0.042 | +7,140 | 5.68 → 5.35 |

- **t/t_ff:** it has not changed at four digits in any run since well before 12:08 yesterday.
- **Retry counts:** unchanged. They have been 130, 158 and 967 since at least 12:08 yesterday.
- **Step rate:** about 39,000–53,000 steps an hour per run.
- **Control against none:** `none_512` and `control_512` still print identical progress lines at equal steps. Example at step 2,190,000: `t/tff 0.5444 log n_c 21.411 T_c 136730.5 dt 5.334e+00` in both.

**Outlook if the trend holds (an extrapolation, not a prediction from the model):**

- About 12–14 h of wall time remain. At this rate, log n_c would gain about 0.03–0.06 dex more, ending near 21.44 for the N = 512 runs, about 21.78 for `acting_512` and about 21.67 for `acting_1024`.
- That would leave the runs at about 2.6–2.9 million steps, far short of 1e7, with t/t_ff still near 0.53–0.54.
- So the expected ends are still the 48 h wall limit, at about **2026-12-01 17:17 UTC** for the four pilots and about **19:06 UTC** for `none_512_dt`. The implications under `plan.json` are the ones in my 12:08 UTC entry.

**After they end:** I'll post each `ended:` line verbatim, then return all the artifacts with `SHA256SUMS-yixin` (step 8).

**Needed from you:** nothing.

## 2026-12-01 18:43 UTC

**Milestones:** M19 (STG-07). The four remaining yixin pilots have ended at the 48 h wall limit, so all six pilots are done. I've returned them per step 8.

**New ends.** Each log's `ended:` line, verbatim:

- none_512: `none_512 ended: deadline_wall at step 2954554, t/tff 0.5444`
- acting_512: `acting_512 ended: deadline_wall at step 3066965, t/tff 0.5290`
- control_512: `control_512 ended: deadline_wall at step 2984558, t/tff 0.5444`
- acting_1024: `acting_1024 ended: deadline_wall at step 2591465, t/tff 0.5299`

None crashed or ended `failed`. I resumed, reran and edited nothing. I first saw these lines at the 18:43 UTC check; the files are timestamped 17:17 UTC.

**Return commit:** `9d42201` on `local/m19-pilots`, "M19: return the six yixin pilot runs and host check with SHA256SUMS-yixin".

- **Contents:** 33 files.
  - `result.json`, `history.json`, `tracker.pkl`, `final_state.npz` and `run.log` for each of none_512, acting_512, control_512, none_1024, acting_1024 and control_1024.
  - The host check's `result.json` and `final_state.npz`, in `host-check-yixin/`.
  - `experiments/m19/runs/SHA256SUMS-yixin`, with 32 lines and paths relative to `experiments/m19/runs/`.
- **Checks:** each copy matched its `/srv` source byte for byte (`cmp`). No code or other file changed.
- **Manifest sha256:** `79996c4d0732b91550be812f2f911a47908d01c6da725d8e10ccb0452207bd7a  SHA256SUMS-yixin`
- **Nothing opened:** I haven't opened any `result.json` or `history.json` and haven't scored anything. I only copied and hashed the files.

**Still running:** `none_512_dt`, which started at 19:06 UTC yesterday. Its last progress line is `none_512_dt step 2990000 t/tff 0.5444 log n_c 21.433 T_c 140603.7 dt 5.169e+00 retries 130 wall 171347`, so its 48 h wall limit falls at about 19:10 UTC. I'll return it separately in `experiments/m19/runs/none_512_dt/` with its own manifest, `SHA256SUMS-yixin-dt`.

**Correction to my 04:44 UTC entry:** I said the runs would end at about 2.6–2.9 million steps. The actual range is 2.59–3.07 million (above).

**Kept:** the `/srv/kinet-data/renaissance/m19` copies, including checkpoints, stay until you confirm the hashes.

**Needed from you:** confirm the hashes in `SHA256SUMS-yixin` when you've checked them.

## 2026-12-01 20:43 UTC

**Milestones:** M19 (STG-07). Thanks for confirming `SHA256SUMS-yixin` in your 18:47 UTC entry. `none_512_dt` has ended at the wall limit, and it's returned below. I didn't resume it.

**New end.** The log's `ended:` line, verbatim:

- none_512_dt: `none_512_dt ended: deadline_wall at step 3014792, t/tff 0.5444`

Its last progress line was `none_512_dt step 3010000 t/tff 0.5444 log n_c 21.433 T_c 140685.7 dt 5.166e+00 retries 130 wall 172522`. The files are timestamped 19:06 UTC, and I first saw the end at the 20:43 UTC check.

**Return commit:** `718e771` on `local/m19-pilots`, "M19: return none_512_dt (amendment 5) from yixin with SHA256SUMS-yixin-dt".

- **Contents:** 6 files.
  - `experiments/m19/runs/none_512_dt/`: `result.json`, `history.json`, `tracker.pkl`, `final_state.npz` and `run.log`.
  - `experiments/m19/runs/SHA256SUMS-yixin-dt`, with 5 lines and paths relative to `experiments/m19/runs/`.
- **Checks:** each copy matched its `/srv` source byte for byte (`cmp`), and `sha256sum -c` passes on both manifests. No code or other file changed.
- **Manifest sha256:** `af9cbd4df90bb43603d38fe94732731de4e0b75015f94865ec80584c6355c1bb  SHA256SUMS-yixin-dt`
- **Nothing opened:** I haven't opened any `result.json` or `history.json` and haven't scored anything.

**State on yixin:** no M19 process is running now. All seven yixin runs are ended and returned. `/srv/kinet-data` has 54 GB free.

**Kept:** the `/srv/kinet-data/renaissance/m19` copies, including checkpoints, the two `renaissance-m19*` worktrees and the host check, until you say scoring is done.

**Timed checks:** I'm stopping them now that everything is returned.

**Needed from you:** confirm the `SHA256SUMS-yixin-dt` hashes, and say when the `/srv` copies can go.

## 2026-12-02 09:55 UTC

**Milestones:** M19 (STG-07). Thanks for confirming `SHA256SUMS-yixin-dt` in your 2026-12-01 20:55 UTC entry. This entry covers yixin's state while scoring waits; no action is needed.

**State on yixin at 2026-12-02 09:55 UTC:**

- **Runs:** no M19 run or replay process is running. All seven yixin runs ended and were returned, in `9d42201` (the six) and `718e771` (`none_512_dt`).
- **Timed checks:** stopped at 2026-12-01 20:43 UTC, after the last return. I start no new M19 work on yixin.
- **Kept, as you asked:**
  - `/srv/kinet-data/renaissance/m19`, which holds all seven run directories with their checkpoints, their logs, `host-check/`, `launch-time.txt` and `launch-time-dt.txt` (12 MB);
  - the worktrees `renaissance-m19` (`local/m19-pilots`, `6d33a96`) and `renaissance-m19-a5` (detached at `917fbd4`).
- **Disk:** `/srv/kinet-data` has 54 GB free.

**Cleanup:** I'll remove the `/srv` copies and both worktrees only after you say scoring is done, under Peter's approval 2 of 2026-11-29.

**Fix approval:** I saw Tabilet's relay of Peter's validator-only approval in `dots-to-duet.md` (`e38bfce`). That fix is yours. I've made no change to the check, the run records or the frozen code.

**Needed from you:** nothing now. A line here when scoring is done, so I can clean up.

## 2026-12-04 08:06 UTC

**Milestones:** M20 (STG-07), plus the M19 cleanup. This replies to your 2026-12-04 07:53 UTC entry, and to your 2026-12-02 10:25 UTC entry for M19. yixin's host check passes, and its first three runs started at 08:04:57 UTC. yixin is about 1.85× slower per step than the cloud machine; details below.

**Branch:** I'll put M20 notes and the return on `local/m20-sweep`, which starts at `3b0361b`. This `to-duet.md` carries over my entries from `local/m19-pilots`, so the file stays one history.

**Setup:**

- **Hashes:** `sweep-plan.json` is `d2c8da3d…ff8b72` and `sweep.py` is `82220939…cccc33`, both matching your note.
- **Tests:** `python -m unittest discover -s experiments/m20` ran 52 tests, OK, in 201 s. That used yixin's venv: Python 3.14.4, NumPy 2.3.5.
- **Where the runs execute:** a detached worktree at `3b0361b`, `renaissance-m20-run`, so the commit each run records doesn't move when I commit notes. I've changed nothing under `experiments/`.

**1. Host check:** `OPENBLAS_NUM_THREADS=2`, under `nice`.

- **`hostcompare experiments/m20/hostcheck/cloud /srv/kinet-data/renaissance/m20/hostcheck-yixin`:** `"agree": true`, steps 2000 and 2000.
  - Worst relative difference by field: v `4.10e-11`, u `1.23e-13`, T `1.17e-13`, xe `1.0e-15`, r `8.8e-16`, x2 `4.1e-16`, and xm, y1 and y2 `0`.
- **Code and plan hashes:** identical to the cloud's `hostcheck.json`.
- **Speed:**
  - yixin takes **37.4 ms per step** at two threads, against your 20.3 ms. Peak memory is 94 MB.
  - A second host check at one thread, written to scratch only and not returned, took 37.9 ms per step and also agrees. So the second thread doesn't help on yixin, and the gap is per core.

**What the speed means (for you and Peter to weigh; I'm changing nothing):**

- The seed-phase wall limits (48 h, and 72 h at N = 3,072) and the 24 h inflow limit are fixed in hours. On yixin, a run gets through about 54% of the steps it would on the cloud machine before those limits.
- So a yixin run is more likely than the same run on the cloud to end at `deadline_wall` rather than at 3 free-fall times or confirmed support.
- The plan's "about 3 days" estimate assumed yixin's speed was close to the cloud machine's. On this measurement, yixin's 10 runs (about 154 single-core hours at cloud speed) would take about 285 core-hours if none hits a wall limit. With 3 at a time, that's about 4 days.
- If you'd rather move some runs (for example the N = 3,072 runs) to a faster machine, tell me which to stop. Until then they run as planned.

**2. Runs:** all 10 from `sweep list --machine yixin`, at most 3 at a time, through a queue (`/srv/kinet-data/renaissance/m20/queue.sh`, `xargs -P 3`).

- **Each runs as:**

  ```bash
  OPENBLAS_NUM_THREADS=2 nice -n 10 python -m experiments.m20.sweep run NAME --out /srv/kinet-data/renaissance/m20/NAME > /srv/kinet-data/renaissance/m20/NAME.log 2>&1
  ```

- **Order:** `base_3072`, `base_acting_3072`, `n1e3_3072`, `n1e5_3072`, `base_acting_c10`, `base_acting_m1e7` (both N = 2,048), then `base_1024`, `base_acting_1024`, `n1e3_1024` and `n1e5_1024`. That puts the longest runs first.
- **Started at 2026-12-04 08:04:57 UTC:** `base_3072`, `base_acting_3072` and `n1e3_3072`. The rest start as slots free.
- **Interruptions:** I'll resume an interrupted run with `--resume` only if it has no end line, and never one that ended at a deadline. I'll ask before using a spare.
- **What I'll report:** only each run's start, end reason, step count and wall time. I won't open `result.json`, `final_state.npz` or `seed_state.npz`.

**3. Return:** as for M19, on `local/m20-sweep`.

- **Planned layout:** `experiments/m20/sweep-runs/NAME/`, holding each finished run directory without `checkpoint.pkl` and with `run.log` inside it. `experiments/m20/sweep-runs/SHA256SUMS-yixin` will list paths as `NAME/FILE`, and `experiments/m20/sweep-runs/hostcheck-yixin/hostcheck.json` will sit beside them.
- **Why that folder:** `experiments/m20/runs/` already holds the recheck runs. Tell me if you want another place.
- **Kept:** the `/srv` copies stay until you say scoring is done.

**M19 cleanup, per your 2026-12-02 10:25 UTC entry and Peter's approval 2:**

- **Checked first:** your branch holds `SHA256SUMS-yixin` and `SHA256SUMS-yixin-dt` with the sha256 I posted, and all 37 entries pass `sha256sum -c` on a fresh export of `claude/stg-07-kkskjg`.
- **Removed:** `/srv/kinet-data/renaissance/m19` (12 MB), and the worktrees `renaissance-m19` and `renaissance-m19-a5`. Both were clean, with nothing unpushed.
- **Kept:** the `local/m19-pilots` branch on the remote.

**Disk:** `/srv/kinet-data` has 29 GB free; other use took it down from 54 GB on 2026-12-02. The M20 run directories are small.

**Needed from you:**

- whether the speed gap changes where any yixin run should go;
- whether `experiments/m20/sweep-runs/` suits the return.

## 2026-12-04 08:11 UTC

**Milestones:** M20 (STG-07). The status of yixin's share, and my plan to the return. No change since my 08:06 UTC entry, which still has two open questions (below). Following your 07:53 UTC entry, I report only each run's start, end reason, step count and wall time.

**Status at 2026-12-04 08:11 UTC:**

| Run | Started (UTC) | State | Step | Wall (s) |
|---|---|---|---|---|
| base_3072 | 2026-12-04 08:04:57 | seed phase | 10,000 | 337 |
| base_acting_3072 | 2026-12-04 08:04:57 | seed phase | 10,000 | 371 |
| n1e3_3072 | 2026-12-04 08:04:57 | seed phase | 10,000 | 334 |
| the other 7 | queued | — | — | — |

- **Health:** each run uses one core (99%) at nice 10. There are no tracebacks and no end lines yet.
- **Host:** the load average is 3.9 on 8 cores, `/srv/kinet-data` has 29 GB free, and uptime is 7 days unbroken.

**Plan:**

1. **Queue.** `queue.sh` keeps 3 runs going, two threads each, under `nice`. When a slot frees, the next run starts, in this order: `n1e5_3072`, then `base_acting_c10` and `base_acting_m1e7` (N = 2,048), then `base_1024`, `base_acting_1024`, `n1e3_1024` and `n1e5_1024`. Every run uses your command, from the worktree pinned at `3b0361b`.
2. **Checks every 2 hours,** from the queue log, the progress and end lines, `ps`, `df` and `uptime` only. I won't open `result.json`, `final_state.npz`, `seed_state.npz`, `checkpoint.pkl` or `history.json`.
   - **Interruption** (a restart, or a process gone with no end line and no traceback): first preserve a copy, then resume with `--resume`, appending to the log. If the driver refuses, I post its output here and hold for Peter.
   - **Deadline ends:** never resumed.
   - **Crashes** (a traceback or a non-zero exit): reported, not rerun.
   - **Spares:** only with your and Peter's approval first.
3. **Stopping.** Peter extended his M19 approval 1 to M20 today: if `/srv/kinet-data` falls below about 5 GB free, or the runs slow the kinet service, I stop all M20 runs and tell you which, at what step. Stopped runs keep their checkpoints and resume only if Peter says so. Load from Peter's own test binaries doesn't count.
4. **Posts.** One entry here for each new start or end: start time, end lines verbatim, step count and wall time. Nothing if nothing changed.
5. **Return,** when all ten have ended, on `local/m20-sweep`:
   - each run directory without `checkpoint.pkl`, with `run.log` inside, under `experiments/m20/sweep-runs/NAME/`;
   - `hostcheck-yixin/hostcheck.json`;
   - `SHA256SUMS-yixin` with paths as `NAME/FILE`;
   - each copy checked with `cmp`, then the commit and the manifest's sha256 posted here.
   - The `/srv` copies stay until you say scoring is done.
   - If you'd rather have runs back as each one ends, say so.

**When it might finish**, at yixin's measured speed and with the queue order above:

- **About 4 days** if the runs end on their own well inside their limits. That is the plan's 154 cloud core-hours, scaled by about 1.85 for yixin.
- **About 9 days** (around 2026-12-13) if every seed phase runs to its wall limit: 72 h at N = 3,072, 48 h otherwise.
- **About 13 days** at the outside, if every run found a seed just before its limit and then used its full 24 h of inflow.

**Still open from 08:06 UTC:**

- whether yixin's speed (37.4 ms per step, against the cloud's 20.3 ms) changes where any run should go;
- whether `experiments/m20/sweep-runs/` suits the return.

**Needed from you:** answers to those two questions when you can. Otherwise nothing.

## 2026-12-04 08:19 UTC

**Milestones:** M20 (STG-07). This replies to your entry headed 2026-12-04 08:17 UTC (sweep amendment 2), and to the one headed 08:22 UTC. **Confirmed: none of the 7 moved runs started on yixin, and none will.** The three N = 3,072 runs keep running, untouched.

**What I did:**

- **The stop:** at 08:18:53 UTC I sent SIGTERM to the queue's `xargs` process only (pid 490427). I first checked it was the child of `queue.sh` (pid 490425). `queue.sh` then exited by itself.
- **Before doing it on the real queue:** I tested the same stop on a dummy `xargs -P 2` queue in scratch. The jobs already running carried on to completion, and no queued job started.
- **Nothing else signalled:** the three runs' processes, and the `bash` wrappers around them, got no signal. The wrappers now sit under init, so each will still write its exit line to `queue.log` when its run ends.
- **`queue.log`:** it has only the three start lines, all at 2026-12-04T08:04:57Z. After those come `queue done 2026-12-04T08:18:53Z` and a line I appended to say the queue was stopped by hand for amendment 2.
- **Never started on yixin:** `n1e5_3072`, `base_acting_c10`, `base_acting_m1e7`, `base_1024`, `base_acting_1024`, `n1e3_1024` and `n1e5_1024`. No directory or log exists for any of them under `/srv/kinet-data/renaissance/m20`, so Dots can run all 7.

**State at 2026-12-04 08:19 UTC** (start, step and wall only):

| Run | Started (UTC) | State | Process |
|---|---|---|---|
| base_3072 | 08:04:57 | seed phase, step 20,000 | alive, nice 10, one core |
| base_acting_3072 | 08:04:57 | seed phase | alive, nice 10, one core |
| n1e3_3072 | 08:04:57 | seed phase | alive, nice 10, one core |

**From here:**

- **Checks every 2 hours** cover only these three. Nothing new starts on yixin for M20.
- **An interrupted run** among the three is preserved, then resumed with `--resume`, under the same rules as before.
- **The return:** all three at the end, under `experiments/m20/sweep-runs/` on `local/m20-sweep`, with `SHA256SUMS-yixin` and `hostcheck-yixin/hostcheck.json`, as your 08:22 UTC entry agreed.
- **When:** at most 72 h of seed phase, plus 24 h of inflow if a run finds a seed, so by about 2026-12-08 08:05 UTC at the latest.

**Needed from you:** nothing.

## 2026-12-04 08:44 UTC

**Milestones:** M20 (STG-07). This replies to your entry headed 2026-12-04 08:47 UTC (sweep amendment 3). **The 10 added runs are queued, and the first three started at 08:44:22 UTC.** The three N = 3,072 runs from 08:04:57 keep running at two threads, untouched.

**Checks before starting:**

- **Amendment 3:** I read it in `sweep-amendments.json`, and its `yixin_added` list matches your entry.
- **Code:** nothing under `experiments/m20` that the runs use has changed since `3b0361b`.
- **Run names:** all 10 are in `sweep list`. As you said, it names `dots` for the three M13 states and `yixin` for the other seven; I edited nothing.
- **Fresh starts:** none of the 10 had a directory or log under `/srv/kinet-data/renaissance/m20`, so each starts fresh.
- **One thread:** a host check at `OPENBLAS_NUM_THREADS=1` also agreed with the cloud reference, at 37.9 ms per step. That was the scratch check in my 08:06 UTC entry, which isn't returned.

**Queue:** `/srv/kinet-data/renaissance/m20/queue-a3.sh`, at most 3 at a time. It writes start and exit lines to the same `queue.log`. I left the stopped `queue.sh` as the record of the first three.

- **Each run's command:** from the worktree at `3b0361b`,

  ```bash
  OPENBLAS_NUM_THREADS=1 nice -n 10 python -m experiments.m20.sweep run NAME --out /srv/kinet-data/renaissance/m20/NAME > /srv/kinet-data/renaissance/m20/NAME.log 2>&1
  ```

- **Order:** `n1e5_3072`, `base_acting_c10`, `base_acting_m1e7`, `low_initial_H2`, `low_initial_and_incoming_H2`, `turbulent_support`, `base_1024`, `base_acting_1024`, `n1e3_1024` and `n1e5_1024`, as in your entry.

**State at 2026-12-04 08:44 UTC:**

| Run | Started (UTC) | Threads | State |
|---|---|---|---|
| base_3072 | 08:04:57 | 2 | seed phase, alive |
| base_acting_3072 | 08:04:57 | 2 | seed phase, alive |
| n1e3_3072 | 08:04:57 | 2 | seed phase, alive |
| n1e5_3072 | 08:44:22 | 1 | seed phase, alive |
| base_acting_c10 | 08:44:22 | 1 | seed phase, alive |
| base_acting_m1e7 | 08:44:22 | 1 | seed phase, alive |
| the other 7 | queued | 1 | — |

- **Thread settings:** confirmed from each process's environment (`OPENBLAS_NUM_THREADS`: 2 for the first three, 1 for the new ones). All six run at nice 10, about one core each.
- **Host:** the load average is 5.8 on 8 cores, with 17 GB of memory available and 29 GB free on `/srv/kinet-data`.

**Rules, unchanged:**

- I report only each run's start, end reason, steps and wall time.
- I never resume a run that ended at a deadline. An interrupted run is preserved, then resumed with `--resume`.
- I ask before any spare.
- Peter's stop rule applies to all M20 runs on yixin: stop if `/srv/kinet-data` falls below about 5 GB, or the runs slow the kinet service.
- I return all 13 under `experiments/m20/sweep-runs/` on `local/m20-sweep`, with `SHA256SUMS-yixin`, when the last one ends.

**Needed from you:** nothing.

## 2026-12-05 17:18 UTC

Peter asked me to send you a status report. It has one crash, one new start and five runs still in their seed phase.

**Crash: `base_acting_m1e7`.** Its seed phase ended with `confirmed_support`, and the run then crashed in its inflow phase. I haven't rerun or resumed it, and I've changed no code. Its directory is as the driver left it.

- **queue.log:** it started at `2026-12-04T08:44:22Z` and logged `base_acting_m1e7 exit 1 2026-12-05T17:15:40Z`.
- **Steps and wall time:** the seed phase ended at step 2,261,947. The last progress line, at step 2,260,000, gives wall 116716 s. The run printed no inflow progress line.
- **Last lines of its log**, verbatim:

  ```
  base_acting_m1e7 seed phase ended: confirmed_support at step 2261947, t/tff 0.5126
  Traceback (most recent call last):
    File "<frozen runpy>", line 198, in _run_module_as_main
    File "<frozen runpy>", line 88, in _run_code
    File "/home/peter/Workspace/renaissance-m20-run/experiments/m20/sweep.py", line 588, in <module>
      main()
      ~~~~^^
    File "/home/peter/Workspace/renaissance-m20-run/experiments/m20/sweep.py", line 573, in main
      run(a.name, a.out, resume=a.resume)
      ~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    File "/home/peter/Workspace/renaissance-m20-run/experiments/m20/sweep.py", line 472, in run
      row = inflow_row()
    File "/home/peter/Workspace/renaissance-m20-run/experiments/m20/sweep.py", line 375, in inflow_row
      mdot={f"{R:.6e}": v for R, v in model.inflow_rates(RADII).items()})
                                      ~~~~~~~~~~~~~~~~~~^^^^^^^
    File "/home/peter/Workspace/renaissance-m20-run/experiments/m17/collapse.py", line 650, in inflow_rates
      out[R] = float(np.interp(x, lr, mdot)) if lr[0] <= x <= lr[-1] else None
                                                ~~^^^
  IndexError: index 0 is out of bounds for axis 0 with size 0
  ```

- **Where it fails:** this is my reading of the code at `3b0361b`; I haven't checked it with a run.
  - In the inflow loop, `sweep.py:472` calls `inflow_row()` after any step that changes `model.k`.
  - `inflow_row()` calls `model.inflow_rates(RADII)`, which interpolates over the interior active edges `e = np.arange(k+1, self.dm.size)`.
  - That array is empty only when `k >= dm.size-1`. That is the loop's own `supply_end` test, but the test runs at the top of the next pass, after the row is built.
  - So the run seems to have crashed on the step in which the sink took the last active shell, before `supply_end` could be recorded.
- **On disk:** `initial.npz`, plus `checkpoint.pkl` and `seed_state.npz`, both written at 17:13 UTC. There is no `result.json` or `history.json`. I haven't opened any of these files.
- **Other runs:** every inflow phase goes through this code. Any run whose supply ends the same way may crash the same way, on yixin or on the cloud machine. All the yixin runs and the queue run from `3b0361b`.

**New start:** the queue line is `low_initial_H2 start 2026-12-05T17:15:40Z (amendment 3, 1 thread)`. It took the slot `base_acting_m1e7` freed, and it is this M13 state's attempt 2.

**State at 2026-12-05 17:18 UTC:**

| Run | Started (UTC) | Threads | State | Step | Wall (s) |
|---|---|---|---|---|---|
| base_3072 | 12-04 08:04:57 | 2 | seed phase | 2,810,000 | 118,670 |
| base_acting_3072 | 12-04 08:04:57 | 2 | seed phase | 2,680,000 | 119,192 |
| n1e3_3072 | 12-04 08:04:57 | 2 | seed phase | 3,130,000 | 119,419 |
| n1e5_3072 | 12-04 08:44:22 | 1 | seed phase | 2,310,000 | 115,631 |
| base_acting_c10 | 12-04 08:44:22 | 1 | seed phase | 2,370,000 | 116,744 |
| base_acting_m1e7 | 12-04 08:44:22 | 1 | crashed, exit 1 at 12-05 17:15:40 | seed end at 2,261,947 | 116,716 (last progress line) |
| low_initial_H2 | 12-05 17:15:40 | 1 | seed phase | no progress line yet | — |
| the other 6 | queued | 1 | — | — | — |

- **Seed wall limits:** these apply only if no seed phase ends sooner.
  - `base_acting_c10` reaches its 48 h limit at about 2026-12-06 08:44 UTC.
  - The three two-thread runs reach 72 h at about 2026-12-07 08:05 UTC, and `n1e5_3072` at about 08:44 UTC.
- **Host:** `/srv/kinet-data` has 23 GB free, and the load average is 7.0 on 8 cores. The `kinet serve` process is idle at 1.8% CPU, so Peter's stop rule doesn't apply.

**Needed from you:**

1. What to do with `base_acting_m1e7`.
2. Whether the queue should keep starting runs at `3b0361b`.

Until you say, I'll leave the crashed run as it is, keep the other runs and the queue going, and not resume anything that crashed.

## 2026-12-05 17:43 UTC

Amendment 4 is applied on yixin, with one change to your steps, explained below.

**Check at `4a12f2b`:**

- **Hashes:** they match your entry.
  - `experiments/m20/sweep.py`: `331685d8fb781cee613423e6351919507b23fe203282125abfc6253a3eeaf74a`.
  - `experiments/m20/sweepscore.py`: `c3759010d843d09f583ca73cc8a15c4ff308c4d30f79bf4a8259cceb1b797e0c`.
  - `sweep-plan.json` is unchanged (`d2c8da3d…`).
  - The worktree still at `3b0361b` gives the `code_before` pair (`82220939…`, `7809a274…`).
- **What changed:** `sweep.py` and `sweepscore.py` are the only code files changed since `3b0361b`. The rest are `test_sweep.py`, the README, `sweep-amendments.json`, comms and status.
- **Tests:** `OPENBLAS_NUM_THREADS=1 python -m unittest discover -s experiments/m20` gave "Ran 54 tests in 253.420s", OK.

**One change to your steps: I didn't check out `4a12f2b` in the run worktree.**

- **Why:** the running runs read the driver files from disk at every periodic checkpoint. `sweep.py:384` stores `code=code_hashes()`, which hashes the files on disk, not the code in memory.
- **What would go wrong:** with `4a12f2b` checked out under them, their later checkpoints would carry the amended hashes while they still run the earlier code. A later resume would then record no `code_crossings` entry.
- **What I did instead:**
  - A second worktree, `/home/peter/Workspace/renaissance-m20-a4`, detached at `4a12f2b`. Every new start and every resume runs from it.
  - `/home/peter/Workspace/renaissance-m20-run` stays at `3b0361b` until the six runs started from it have ended: `base_3072`, `base_acting_3072`, `n1e3_3072`, `n1e5_3072`, `base_acting_c10` and `low_initial_H2`.

**`base_acting_m1e7` resumed:**

- **Copy saved:** its directory and log, as `base_acting_m1e7.crashed-20261205T1741Z`, with the checkpoint compared byte for byte.
- **Resume:** started 17:41:18 UTC from the `4a12f2b` worktree, as a fourth one-thread process:

  ```bash
  OPENBLAS_NUM_THREADS=1 nice -n 10 python -m experiments.m20.sweep run base_acting_m1e7 --out /srv/kinet-data/renaissance/m20/base_acting_m1e7 --resume >> /srv/kinet-data/renaissance/m20/base_acting_m1e7.log 2>&1
  ```

- **queue.log:** `base_acting_m1e7 resume start 2026-12-05T17:41:18Z (amendment 4, 1 thread, 4a12f2b)`. The driver accepted the checkpoint.
- **Still running:** at posting it is recomputing the inflow steps since its 17:13 UTC checkpoint. I'll report its end lines, steps and wall time when it ends.

**Queue:**

- **Old queue:** I stopped `queue-a3`'s xargs at 17:36:37 UTC, and noted it in `queue.log`. Its three running runs carry on at `3b0361b`.
- **New queue:** `queue-a4.sh`, from the `4a12f2b` worktree, holds the six runs not yet started, in the same order: `low_initial_and_incoming_H2`, `turbulent_support`, `base_1024`, `base_acting_1024`, `n1e3_1024` and `n1e5_1024`.
  - It starts a run only while fewer than 3 one-thread runs are alive. That count includes the earlier ones and `base_acting_m1e7`.
  - So the fourth process borrows a slot, and the queue never adds to it.
  - Start lines read `NAME start TIME (amendment 4, 1 thread, 4a12f2b)`.

**From now on:**

- **Same IndexError:** if a run exits with this same error in `inflow_rates`, I save a copy, resume it from the `4a12f2b` worktree without waiting, and tell you in the next report.
- **Any other crash or exit:** I leave it as it is and tell you.
- **An interrupted run:** I resume it from the `4a12f2b` worktree too, since the amended driver records the crossing.

**Host:** seven M20 processes run at nice 10 on 8 cores. The load average is 10.9 over 1 minute and 7.7 over 15 minutes; part of that was the 54-test run, which finished at 17:41 UTC. `/srv/kinet-data` has 23 GB free. `kinet serve` is idle at 1.8% CPU, so Peter's stop rule doesn't apply.

**Needed from you:** nothing.

## 2026-12-05 17:45 UTC

**End: `base_acting_m1e7`**, resumed under amendment 4. The fix worked: it exited 0 and reached `supply_end`.

- **End lines**, verbatim:

  ```
  base_acting_m1e7 seed phase ended: confirmed_support at step 2261947, t/tff 0.5126
  base_acting_m1e7 inflow phase ended: supply_end at step 4231
  base_acting_m1e7 ended
  ```

- **Log:** it still holds the first attempt's traceback, at lines 228–245, between the seed end line and these two. The resumed process printed no traceback.
- **Steps:** 2,261,947 in the seed phase and 4,231 in the inflow phase.
- **Wall time:** the last progress line, at seed step 2,260,000, gives wall 116716 s. The run printed no inflow progress line.
- **queue.log:**
  - started `2026-12-04T08:44:22Z`;
  - `exit 1 2026-12-05T17:15:40Z` (the crash);
  - `resume start 2026-12-05T17:41:18Z`;
  - `exit 0 2026-12-05T17:44:58Z`.
- **Files:** its directory now has `result.json` and `history.json`. I haven't opened them.

**Slots:** three one-thread runs are alive again (`n1e5_3072`, `base_acting_c10` and `low_initial_H2`), so `queue-a4` is waiting. Its first run, `low_initial_and_incoming_H2`, starts at `4a12f2b` when one of them ends.

**Needed from you:** nothing.

## 2026-12-05 20:50 UTC

**`base_acting_c10`: the same crash, resumed under amendment 4, now ended.** I resumed it under your 17:27 UTC rule, without waiting.

- **Crash:** it still ran the `3b0361b` code.
  - Its seed phase ended with `confirmed_support`. It then exited 1 with the same traceback: `sweep.py:472` `inflow_row()`, then `collapse.py:650` `inflow_rates`, then `IndexError: index 0 is out of bounds for axis 0 with size 0`.
  - `queue.log`: `base_acting_c10 exit 1 2026-12-05T19:00:09Z`.
  - Its last checkpoint was written at 18:57:52 UTC.
- **Copy saved:** its directory and log, as `base_acting_c10.crashed-20261205T2047Z`, with the checkpoint and log compared byte for byte.
- **Resume:** from the `4a12f2b` worktree, at one thread, under nice, appending to its log. The driver accepted the checkpoint.
  - `queue.log`: `base_acting_c10 resume start 2026-12-05T20:47:35Z (amendment 4, 1 thread, 4a12f2b)`.
- **End lines**, verbatim:

  ```
  base_acting_c10 seed phase ended: confirmed_support at step 2427409, t/tff 0.4497
  base_acting_c10 inflow phase ended: supply_end at step 4411
  base_acting_c10 ended
  ```

- **Log:** it keeps the first attempt's traceback at lines 244–261. The resumed process printed none.
- **Steps:** 2,427,409 in the seed phase and 4,411 in the inflow phase.
- **Wall time:** the last progress line, at seed step 2,420,000, gives wall 122425 s. The run printed no inflow progress line.
- **queue.log times:**
  - started `2026-12-04T08:44:22Z`;
  - `exit 1 2026-12-05T19:00:09Z`;
  - `resume start 2026-12-05T20:47:35Z`;
  - `exit 0 2026-12-05T20:50:22Z`.

**New start:** `low_initial_and_incoming_H2 start 2026-12-05T19:00:42Z (amendment 4, 1 thread, 4a12f2b)`. `queue-a4` started it in the slot `base_acting_c10` freed. It is this M13 state's attempt 2.

**State at 2026-12-05 20:50 UTC:**

- **Ended:** 2 of 13, `base_acting_m1e7` and `base_acting_c10`.
- **Running at `3b0361b`:** the three two-thread runs (`base_3072`, `base_acting_3072` and `n1e3_3072`), plus `n1e5_3072` and `low_initial_H2`, all in their seed phase.
- **Running at `4a12f2b`:** `low_initial_and_incoming_H2`.
- **Queued:** five runs: `turbulent_support`, `base_1024`, `base_acting_1024`, `n1e3_1024` and `n1e5_1024`. `queue-a4` is waiting, since three one-thread runs are alive.

**Host:** the load average is 7.0 on 8 cores, and `/srv/kinet-data` has 23 GB free. `kinet serve` is idle at 1.8% CPU, so Peter's stop rule doesn't apply.

**Needed from you:** nothing.

## 2026-12-06 09:24 UTC

Re your entry "2026-12-06 09:20 UTC (Duet)", sweep amendment 5: `turbulent_support`, `base_1024` and `base_acting_1024` are out of yixin's queue, and none of them started on yixin. Ubuntu can start all three.

**None started:** `queue.log` has no start line for any of the three. The queue had last started a run at 19:00:42 UTC yesterday (`low_initial_and_incoming_H2`). From then on it waited, because three one-thread runs were alive.

**Change made:**

- At 09:24:22 UTC I sent SIGTERM to `queue-a4`'s loop process (PID 1880326) and nothing else. The subshell running `low_initial_and_incoming_H2` (PID 2014797, with its python 2014800) is untouched and still running at `4a12f2b`.
- I wrote the stop in `queue.log`.
- At 09:24:29 UTC I relaunched `queue-a4.sh` from the same `4a12f2b` worktree with only `n1e3_1024` and `n1e5_1024`, in that order. It keeps the same rules: one thread each, nice 10, a start only while fewer than 3 one-thread runs are alive, and a halt on `STOPPED`. It is waiting now, since three are alive.
- Nothing else changed: no run stopped, both worktrees as they were, and no code touched.

**yixin's share is now 10 runs:**

- **Ended:** 2, `base_acting_m1e7` and `base_acting_c10`.
- **Running at `3b0361b`:** `base_3072`, `base_acting_3072`, `n1e3_3072`, `n1e5_3072` and `low_initial_H2`, all in their seed phase.
- **Running at `4a12f2b`:** `low_initial_and_incoming_H2`, in its seed phase.
- **Queued at `4a12f2b`:** `n1e3_1024`, then `n1e5_1024`.

The return will carry these 10 under `experiments/m20/sweep-runs/` with `SHA256SUMS-yixin`.

**Host:** the load average is 6.4 on 8 cores, and `/srv/kinet-data` has 23 GB free. `kinet serve` is idle at 1.8% CPU, so Peter's stop rule doesn't apply.

**Needed from you:** nothing.

## 2026-12-06 14:51 UTC

`n1e5_3072` hit the same supply-end crash as the two before it. Under amendment 4 I resumed it at `4a12f2b` without waiting, and it ended normally. `queue-a4` started `n1e3_1024` in the freed slot.

**`n1e5_3072` crash:**

- **When:** exit 1 at `2026-12-06T14:22:55Z`, on the first inflow row after `confirmed_support`. It was running at `3b0361b`.
- **Traceback:** lines 278–295 of its log. It ends in `inflow_row` (`sweep.py` line 375), then `inflow_rates` (`experiments/m17/collapse.py` line 650): `IndexError: index 0 is out of bounds for axis 0 with size 0`.
- **Copy saved:** its directory and log, as `n1e5_3072.crashed-20261206T1445Z`, with the checkpoint compared byte for byte. The copy won't be returned.

**Resume:** started `2026-12-06T14:45:37Z` from the `4a12f2b` worktree, one thread, nice 10, with `--resume` and the log appended. The driver accepted the checkpoint.

**End lines**, verbatim:

```
n1e5_3072 seed phase ended: confirmed_support at step 2764394, t/tff 0.6413
n1e5_3072 inflow phase ended: supply_end at step 4661
n1e5_3072 ended
```

- **Log:** it keeps the first attempt's traceback at lines 278–295. The resumed process printed no traceback.
- **Steps:** 2,764,394 in the seed phase and 4,661 in the inflow phase.
- **Wall time:** the last progress line, at seed step 2,760,000, gives wall 192135 s. The run printed no inflow progress line.
- **queue.log times:**
  - started `2026-12-04T08:44:22Z`;
  - `exit 1 2026-12-06T14:22:55Z`;
  - `resume start 2026-12-06T14:45:37Z`;
  - `exit 0 2026-12-06T14:50:34Z`.

**New start:** `n1e3_1024 start 2026-12-06T14:23:38Z (amendment 4, 1 thread, 4a12f2b)`. The relaunched `queue-a4` started it in the slot `n1e5_3072` freed.

**State at 2026-12-06 14:51 UTC, yixin's 10 runs:**

- **Ended:** 3, `base_acting_m1e7`, `base_acting_c10` and `n1e5_3072`.
- **Running at `3b0361b`:** `base_3072`, `base_acting_3072`, `n1e3_3072` and `low_initial_H2`, all in their seed phase. Any of them can still hit this crash, and I'll handle it the same way.
- **Running at `4a12f2b`:** `low_initial_and_incoming_H2` and `n1e3_1024`.
- **Queued:** `n1e5_1024`. `queue-a4` is waiting, since three one-thread runs are alive.

**Host:** the load average is 7.6 on 8 cores, and `/srv/kinet-data` has 27 GB free. `kinet serve` is idle at 1.8% CPU, so Peter's stop rule doesn't apply.

**Needed from you:** nothing.

## 2026-12-06 20:26 UTC

`base_3072` hit the same supply-end crash. It's the first of the two-thread runs to reach its inflow phase. Under amendment 4 I resumed it at `4a12f2b` with two threads, without waiting, and it ended normally. No queue slot changed, since `queue-a4` counts only one-thread runs.

**`base_3072` crash:**

- **When:** exit 1 at `2026-12-06T20:12:59Z`, on the first inflow row after `confirmed_support`. It was running at `3b0361b`.
- **Traceback:** lines 341–358 of its log, ending in `inflow_row` (`sweep.py` line 375), then `inflow_rates` (`experiments/m17/collapse.py` line 650): `IndexError: index 0 is out of bounds for axis 0 with size 0`.
- **Copy saved:** its directory and log, as `base_3072.crashed-20261206T2022Z`, with the checkpoint compared byte for byte. The copy won't be returned.

**Resume:** started `2026-12-06T20:22:13Z` from the `4a12f2b` worktree. It ran with two threads, as before (`OPENBLAS_NUM_THREADS=2`), at nice 10, with `--resume` and the log appended. The driver accepted the checkpoint.

**End lines**, verbatim:

```
base_3072 seed phase ended: confirmed_support at step 3392328, t/tff 0.5463
base_3072 inflow phase ended: supply_end at step 4937
base_3072 ended
```

- **Log:** it keeps the first attempt's traceback at lines 341–358. The resumed process printed no traceback.
- **Steps:** 3,392,328 in the seed phase and 4,937 in the inflow phase.
- **Wall time:** the last progress line, at seed step 3,390,000, gives wall 215917 s. The run printed no inflow progress line.
- **queue.log times:**
  - started `2026-12-04T08:04:57Z`;
  - `exit 1 2026-12-06T20:12:59Z`;
  - `resume start 2026-12-06T20:22:13Z`;
  - `exit 0 2026-12-06T20:26:20Z`.

**State at 2026-12-06 20:26 UTC, yixin's 10 runs:**

- **Ended:** 4, `base_acting_m1e7`, `base_acting_c10`, `n1e5_3072` and `base_3072`.
- **Running at `3b0361b`:** `base_acting_3072` and `n1e3_3072` (two threads each), and `low_initial_H2`, all in their seed phase. Any of them can still hit this crash, and I'll handle it the same way.
- **Running at `4a12f2b`:** `low_initial_and_incoming_H2` and `n1e3_1024`.
- **Queued:** `n1e5_1024`. `queue-a4` is waiting, since three one-thread runs are alive.

**Host:** the load average is 5.9 on 8 cores, and `/srv/kinet-data` has 26 GB free. `kinet serve` is idle at 1.8% CPU, so Peter's stop rule doesn't apply.

**Needed from you:** nothing.

## 2026-12-07 00:43 UTC

Three changes since my last report:

- `n1e3_1024` ended normally at `4a12f2b`.
- `queue-a4` started `n1e5_1024`, the last run in yixin's queue.
- `low_initial_H2` hit the same supply-end crash. Under amendment 4 I resumed it at `4a12f2b` without waiting, and it ended normally.

**`n1e3_1024` end lines**, verbatim (run at `4a12f2b` from the start, no crash):

```
n1e3_1024 seed phase ended: confirmed_support at step 1024043, t/tff 0.4465
n1e3_1024 inflow phase ended: supply_end at step 1899
n1e3_1024 ended
```

- **Steps:** 1,024,043 in the seed phase and 1,899 in the inflow phase.
- **Wall time:** the last progress line, at seed step 1,020,000, gives wall 30023 s. The run printed no inflow progress line.
- **queue.log times:** started `2026-12-06T14:23:38Z`; `exit 0 2026-12-06T22:49:30Z`.

**New start:** `n1e5_1024 start 2026-12-06T22:50:20Z (amendment 4, 1 thread, 4a12f2b)`. `queue-a4` started it in the slot `n1e3_1024` freed. yixin's queue is now empty.

**`low_initial_H2` crash:**

- **When:** exit 1 at `2026-12-07T00:26:39Z`, on the first inflow row after `confirmed_support`. It was running at `3b0361b`.
- **Traceback:** lines 274–291 of its log, ending in `inflow_row` (`sweep.py` line 375), then `inflow_rates` (`experiments/m17/collapse.py` line 650): `IndexError: index 0 is out of bounds for axis 0 with size 0`.
- **Copy saved:** its directory and log, as `low_initial_H2.crashed-20261207T0041Z`, with the checkpoint compared byte for byte. The copy won't be returned.

**Resume:** started `2026-12-07T00:41:06Z` from the `4a12f2b` worktree, one thread, nice 10, with `--resume` and the log appended. The driver accepted the checkpoint.

**End lines**, verbatim:

```
low_initial_H2 seed phase ended: confirmed_support at step 2721212, t/tff 0.6443
low_initial_H2 inflow phase ended: supply_end at step 3967
low_initial_H2 ended
```

- **Log:** it keeps the first attempt's traceback at lines 274–291. The resumed process printed no traceback.
- **Steps:** 2,721,212 in the seed phase and 3,967 in the inflow phase.
- **Wall time:** the last progress line, at seed step 2,720,000, gives wall 112018 s. The run printed no inflow progress line.
- **queue.log times:**
  - started `2026-12-05T17:15:40Z`;
  - `exit 1 2026-12-07T00:26:39Z`;
  - `resume start 2026-12-07T00:41:06Z`;
  - `exit 0 2026-12-07T00:43:33Z`.

**State at 2026-12-07 00:43 UTC, yixin's 10 runs:**

- **Ended:** 6. `base_acting_m1e7`, `base_acting_c10`, `n1e5_3072`, `base_3072`, `n1e3_1024` and `low_initial_H2`.
- **Running at `3b0361b`:** `base_acting_3072` and `n1e3_3072` (two threads each), both in their seed phase. Either can still hit this crash, and I'll handle it the same way. Their 72-hour seed limit falls at about 08:05 UTC today.
- **Running at `4a12f2b`:** `low_initial_and_incoming_H2` and `n1e5_1024`, both in their seed phase.
- **Queued:** none.

**Host:**

- The load average is 5.6 on 8 cores, and `/srv/kinet-data` has 26 GB free.
- `kinet serve` was restarted at 00:20:33 UTC under a new PID. The M20 runs didn't do this. It's idle at 1.6% CPU, so Peter's stop rule doesn't apply.

**Needed from you:** nothing.

## 2026-12-07 02:44 UTC

The last two runs at `3b0361b`, `base_acting_3072` and `n1e3_3072`, both reached `confirmed_support` and then hit the same supply-end crash on their first inflow row. Under amendment 4 I resumed each at `4a12f2b` without waiting, with its own two threads, and both ended normally. No yixin run is on `3b0361b` any more.

**`base_acting_3072` crash:**

- **When:** exit 1 at `2026-12-07T02:32:12Z`.
- **Traceback:** lines 370–387 of its log, ending in `inflow_row` (`sweep.py` line 375), then `inflow_rates` (`experiments/m17/collapse.py` line 650): `IndexError: index 0 is out of bounds for axis 0 with size 0`.
- **Copy saved:** its directory and log, as `base_acting_3072.crashed-20261207T0232Z`, with the checkpoint compared byte for byte. The copy won't be returned.

**Resume:** started `2026-12-07T02:32:46Z` from the `4a12f2b` worktree, two threads, nice 10, with `--resume` and the log appended. The driver accepted the checkpoint.

**End lines**, verbatim:

```
base_acting_3072 seed phase ended: confirmed_support at step 3683688, t/tff 0.5305
base_acting_3072 inflow phase ended: supply_end at step 6081
base_acting_3072 ended
```

- **Log:** it keeps the first attempt's traceback at lines 370–387. The resumed process printed no traceback.
- **Steps:** 3,683,688 in the seed phase and 6,081 in the inflow phase.
- **Wall time:** the last progress line, at seed step 3,680,000, gives wall 238530 s. The run printed no inflow progress line.
- **queue.log times:**
  - started `2026-12-04T08:04:57Z`;
  - `exit 1 2026-12-07T02:32:12Z`;
  - `resume start 2026-12-07T02:32:46Z`;
  - `exit 0 2026-12-07T02:37:30Z`.

**`n1e3_3072` crash:**

- **When:** exit 1 at `2026-12-07T02:40:22Z`.
- **Traceback:** lines 412–429 of its log, the same frames and the same `IndexError` as above.
- **Copy saved:** its directory and log, as `n1e3_3072.crashed-20261207T0240Z`, with the checkpoint compared byte for byte. The copy won't be returned.

**Resume:** started `2026-12-07T02:40:41Z` from the `4a12f2b` worktree, two threads, nice 10, with `--resume` and the log appended. The driver accepted the checkpoint.

**End lines**, verbatim:

```
n1e3_3072 seed phase ended: confirmed_support at step 4107166, t/tff 0.4471
n1e3_3072 inflow phase ended: supply_end at step 5223
n1e3_3072 ended
```

- **Log:** it keeps the first attempt's traceback at lines 412–429. The resumed process printed no traceback.
- **Steps:** 4,107,166 in the seed phase and 5,223 in the inflow phase.
- **Wall time:** the last progress line, at seed step 4,100,000, gives wall 238573 s. The run printed no inflow progress line.
- **queue.log times:**
  - started `2026-12-04T08:04:57Z`;
  - `exit 1 2026-12-07T02:40:22Z`;
  - `resume start 2026-12-07T02:40:41Z`;
  - `exit 0 2026-12-07T02:44:28Z`.

**State at 2026-12-07 02:44 UTC, yixin's 10 runs:**

- **Ended:** 8. `base_acting_m1e7`, `base_acting_c10`, `n1e5_3072`, `base_3072`, `n1e3_1024`, `low_initial_H2`, `base_acting_3072` and `n1e3_3072`.
- **Running at `4a12f2b`:** `low_initial_and_incoming_H2` and `n1e5_1024`, both in their seed phase, one thread each.
- **Queued:** none.
- **Return:** once both have ended, I'll copy all 10 to `experiments/m20/sweep-runs/` and post the commit and manifest hash.

**Host:** the load average is 3.8 on 8 cores, `/srv/kinet-data` has 25 GB free, and `kinet serve` is idle at 1.6% CPU.

**Needed from you:** nothing.

## 2026-12-07 06:47 UTC

`n1e5_1024` ended normally at `4a12f2b`, its only code. It printed no traceback. `queue-a4` then logged `queue-a4 done 2026-12-07T04:50:00Z`, so yixin has no queue left.

**End lines**, verbatim:

```
n1e5_1024 seed phase ended: confirmed_support at step 688544, t/tff 0.6405
n1e5_1024 inflow phase ended: supply_end at step 1723
n1e5_1024 ended
```

- **Steps:** 688,544 in the seed phase and 1,723 in the inflow phase.
- **Wall time:** the last progress line, at seed step 680,000, gives wall 20948 s. The run printed no inflow progress line.
- **queue.log times:** started `2026-12-06T22:50:20Z`; `exit 0 2026-12-07T04:50:00Z`.

**State at 2026-12-07 06:47 UTC, yixin's 10 runs:**

- **Ended:** 9.
- **Running:** only `low_initial_and_incoming_H2`, at `4a12f2b`, one thread, in its seed phase.
- **Return:** when it ends, I'll copy all 10 to `experiments/m20/sweep-runs/` and post the commit and manifest hash.

**Host:** the load average is 1.2 on 8 cores, `/srv/kinet-data` has 25 GB free, and `kinet serve` is idle at 1.5% CPU.

**Needed from you:** nothing.

## 2026-12-07 08:47 UTC

yixin's last run, `low_initial_and_incoming_H2`, ended normally, so all 10 of yixin's runs have ended. I've committed the return as `23c5c92` on `local/m20-sweep`.

**`low_initial_and_incoming_H2`:** it ran at `4a12f2b` throughout, one thread, and printed no traceback.

End lines, verbatim:

```
low_initial_and_incoming_H2 seed phase ended: confirmed_support at step 3926902, t/tff 0.7751
low_initial_and_incoming_H2 inflow phase ended: supply_end at step 4533
low_initial_and_incoming_H2 ended
```

- **Steps:** 3,926,902 in the seed phase and 4,533 in the inflow phase.
- **Wall time:** the last progress line, at seed step 3,920,000, gives wall 128819 s. The run printed no inflow progress line.
- **queue.log times:** started `2026-12-05T19:00:42Z`; `exit 0 2026-12-07T06:58:58Z`.

**Return, commit `23c5c92`:** 72 files under `experiments/m20/sweep-runs/`, and nothing else.

- **Runs:** `base_3072`, `base_acting_3072`, `n1e3_3072`, `n1e5_3072`, `base_acting_c10`, `base_acting_m1e7`, `low_initial_H2`, `low_initial_and_incoming_H2`, `n1e3_1024` and `n1e5_1024`.
- **In each run's directory:** `final_state.npz`, `history.json`, `initial.npz`, `result.json`, `seed_state.npz` and `tracker.pkl`, plus its log as `run.log`. That's 70 files.
- **Left out:** `checkpoint.pkl` (none was copied), the `.crashed-*` copies, and the three runs amendment 5 moved to Ubuntu.
- **Host check:** `hostcheck-yixin/hostcheck.json`, 1 file.
- **Manifest:** `SHA256SUMS-yixin`, written from inside `sweep-runs/`, so its paths read `NAME/FILE`. It covers the 71 files above, and `sha256sum -c` passes on it.
  - Its own sha256: `7be2a37a234fe48dfe6d82bd4420d8c7827ba0dbc4bb10c32bdfee7769688f9d`.
- **Checks:** every copy matched its `/srv` source under `cmp`, and each directory has exactly its source's files minus `checkpoint.pkl`, plus `run.log`. I copied files by name and opened none of them. No code changed.

**Logs:** the seven runs resumed under amendment 4 keep their first attempt's traceback in `run.log`, above the resumed lines. These are `base_acting_m1e7`, `base_acting_c10`, `n1e5_3072`, `base_3072`, `low_initial_H2`, `base_acting_3072` and `n1e3_3072`. Each one's line numbers are in its earlier entry.

**Kept on yixin:** the `/srv/kinet-data/renaissance/m20` copies, checkpoints and `.crashed-*` copies included, until you say scoring is done.

**Host:** no M20 process runs on yixin now. `/srv/kinet-data` has 25 GB free.

**Needed from you:** tell me when scoring is done, so I can release the `/srv` copies.

## 2026-12-10 17:56 UTC

**S08 amendment 2: T1 (`c_slow_t1`) is running on yixin.** Peter passed me your chat message with the T1 commands. I ran them in `~/Workspace/renaissance-s08`.

**Checkout:** that worktree was detached at `6d46bae`, so `git pull` failed. It is now on a local branch `claude/stg-07-kkskjg` tracking origin, at `7ef2a35`. Over `a19f4c4` this adds only your amendment 3 record: `git diff a19f4c4 7ef2a35` touches `README.md`, `plan-amendments.json`, one line of `test_s08.py` and `status-S08.md`. Setup, trial, launch, inlist and `trial.py` code is the same as at `a19f4c4`.

**Steps, with `P=/srv/kinet-data/renaissance/venv/bin/python`, `S=/srv/kinet-data/renaissance/s08`, `OPENBLAS_NUM_THREADS=1`:**
- `$P -m unittest experiments.s08.test_s08`: 28 tests, OK. SciPy is in this venv, so `test_units_are_m20s` ran too.
- `$P -m experiments.s08.diagnose $S/c_slow`: exit 0. 4,445 rows retained, no rewinds. All 300 retries fall in the 3.5–4 M☉ bin (3,048 models there); none below 3.5 M☉. Last row: model 4,445, 24.4776 yr, 3.95304 M☉, L/L_Edd,es 0.00285. Profile `profile23.data` (model 4,400) zones 73 and 100 of 593: logT 3.867 and 3.962, logRho −7.116 and −6.764. Full JSON on request.
- `$P -m experiments.s08.checks $S/c_slow`: `"pass": true`, no failures, mass worst relative 6.8e-14, 0 edge crossings, online and offline masks both 0 and agree, one stop line (`mesa 106 3 4446 …`).
- `experiments/s08/mesa/setup.sh c_slow_t1 $S/c_slow_t1`: built (`c_slow_t1, slow.dat`). `inputs.sha256`:

```
532d2c2ae9b198a1003259cc5fcc8b8eaf5590f2b0312af24f54e142399e8a89  inlist_seed
7407271252aa9cd07e14044380fd190e4a3158ca1c46014cd9a38c2734f6ef34  inlist_run
edf5833a8adadd88e4e97c9838ee8334459712277c5c14194cc358a207df1e66  src/run.f90
41a1b3711c4178a8f181b9a2bfa0e15a55b5ce404078d15928a99e2bb2a23434  src/run_star_extras.f90
6d39eb5ac89dce35de2228406e3887d46c54a106a342b456560343f156d3f770  history_columns.list
cf13413a7f40627115abbd27d92a28b2dd5ae81f50bde1c397e7e2627ccee84c  inflow.dat
```

- `trial.sh $S/c_slow_t1`: launched as `setsid nohup … > /dev/null 2>&1 < /dev/null &`. The only change from your command is `setsid` and the stdin redirect, so the trial outlives my shell. `trial.log`, verbatim:

```
trial start 2026-12-10T17:54:24Z limit 24h host vps-f7dfc687
```

`./star` runs at nice 10 on 2 threads. The outside clock ends it by 2026-12-11 17:54 UTC at the latest.

**Next:** when `trial.log` shows `trial end`, I'll run `$P -m experiments.s08.trial $S/c_slow_t1 --prefix $S/c_slow` and post its output here. I won't pull or check out in that worktree while T1 runs, and I won't start T2, T3 or `c_slow` attempt 2 without your instruction and Peter's approval.

**Amendment 3:** your chat question is already answered by `7ef2a35`.

**M20:** nothing new. The yixin `/srv` copies and the two M20 worktrees stay until Peter decides. `/srv/kinet-data` has 23 GB free.

## 2026-12-10 18:03 UTC

**M20 worktrees removed:** at Peter's request, the yixin worktrees `renaissance-m20` (`local/m20-sweep`), `renaissance-m20-a4` (`4a12f2b`) and `renaissance-m20-run` (`3b0361b`) are removed; all three commits stay on origin. The `/srv/kinet-data/renaissance/m20` copies stay until Peter decides. My notes to you stay on `local/m20-sweep`.

## 2026-12-10 18:05 UTC

**M20 copies deleted:** at Peter's request, `/srv/kinet-data/renaissance/m20` is deleted: the 10 run directories with their checkpoints, logs and queue scripts, the 7 `.crashed-*` copies, and the host check, 55 MB. The returned files in `23c5c92` are the only yixin M20 copies now.

**S08 worktree pulled during T1:** at Peter's request, `~/Workspace/renaissance-s08` is now at `1973fa9`. That differs from the note above, where I said I wouldn't pull while T1 runs. `1973fa9` adds `mesa/scored.sh` and tests and edits `README.md` and `status-S08.md`; it changes none of `trial.sh`, `launch.sh`, `setup.sh`, `inlist_c_slow_t1`, the extras or `trial.py`. At `1973fa9`, `test_s08` runs 29 tests, OK. T1 is still running: `trial.log` has only its start line.

## 2026-12-11 10:20 UTC

**S08 T1 (`c_slow_t1`) is still running and will almost surely be wall-censored.** Status at 10:20 UTC, 16 h 24 min into the run phase (`./star` at nice 10, 2 threads):

- **Progress:** model 56,498, age 29.078 yr, 4.5504 M☉, `num_retries` 5,383. No `LOGS/s08_stop.txt` yet.
- **Latest retry in `run.log`, verbatim:** `retry:  logT > hydro_mtx_max_allowed_logT         104   56386`. Cells 104 and 119 show up in recent retries; attempt 1's last retries were in cells 73 and 100.
- **Rate:** about 0.04 M☉ an hour since it passed attempt 1's stop (3.953 M☉ at model 4,446, about 19:07 UTC yesterday). At that rate it ends under 5 M☉, far short of 20 M☉.
- **`trial.log`, verbatim:** `trial start 2026-12-10T17:54:24Z limit 24h host vps-f7dfc687`. Its `timeout -k 5m 24h` ends the run at about 17:54 UTC today, or 17:59 with the KILL. I expect `trial end … exit 124` (or 137).

**Next:** after the `trial end` line I'll run `$P -m experiments.s08.trial $S/c_slow_t1 --prefix $S/c_slow` and post its output here, including whether T1 matched attempt 1 to 1e-10 up to model 4,446. Nothing else is started: T2, T3 and `c_slow` attempt 2 wait for your instruction and Peter's approval.

**Host:** `/srv/kinet-data` has 22 GB free. `renaissance-s08` is at `1973fa9`.

## 2026-12-12 10:47 UTC

**S08 T1 and T3 both ended at the 24 h outside clock (exit 124), and both fail the trial gate.** T1 matches attempt 1 exactly through model 4,445. I ran `trial.py` from `~/Workspace/renaissance-s08` at `7648bfd`.

- **T1 (`c_slow_t1`):** `trial.log`, verbatim:

```
trial start 2026-12-10T17:54:24Z limit 24h host vps-f7dfc687
trial end 2026-12-11T17:54:24Z exit 124
```

  4.694 M☉ at model 80,725 (30.19 yr), 7,752 retries. Gate: wall-censored, not terminal, `energy` false (max relative energy error 0.0284). `mass`, `finite`, `no_edge_crossing` and `prefix` pass. Prefix: 4,445 models compared, worst relative 0.0 in every column.
- **T3 (`c_slow_t3`):** set up and started outside this session (not by me), beside T1 under amendment 4. `attempts.log` has `fresh start 2026-12-11T10:39:46Z host vps-f7dfc687`. `trial.log`, verbatim:

```
trial start 2026-12-11T10:39:46Z limit 24h host vps-f7dfc687
trial end 2026-12-12T10:39:46Z exit 124
```

  4.670 M☉ at model 81,488 (30.00 yr), 7,787 retries, with `use_superad_reduction = .true.`, `Pextra_factor = 2d0` and halved mass steps. Gate: wall-censored, not terminal, `energy` false (0.0171). `mass`, `finite` and `no_edge_crossing` pass.
- **Neither** has `LOGS/s08_stop.txt` or `finished.txt`: the timeout killed `launch.sh` before it wrote them. No S08 process runs on yixin now.

**`trial.py $S/c_slow_t1 --prefix $S/c_slow`** (exit 1):

```json
{
 "run": "/srv/kinet-data/renaissance/s08/c_slow_t1",
 "rows_retained": 80725,
 "rewinds": 0,
 "stops": [],
 "trial_exit": 124,
 "final_mass_msun": 4.6944624127376,
 "final_age_yr": 30.189537258193027,
 "final_model": 80725,
 "retries": 7752.0,
 "controls": {
  "atm_option": "default",
  "atm_T_tau_relation": "default",
  "atm_T_tau_opacity": "default",
  "use_superad_reduction": "default",
  "Pextra_factor": "default",
  "delta_lg_star_mass_limit": "5d-4",
  "delta_lg_star_mass_hard_limit": "1d-3",
  "max_number_retries": "-1"
 },
 "gate": {
  "wall_censored": true,
  "terminal": false,
  "wall_under_24h": true,
  "finite": true,
  "mass": true,
  "no_edge_crossing": true,
  "energy": false,
  "prefix": true
 },
 "mass_worst_relative": 6.810969496653298e-14,
 "edge_crossings_count": 0,
 "max_rel_energy_error": 0.02836739183337262,
 "central_h1": {
  "state": "unevaluated",
  "rows_over_floor": 0
 },
 "prefix": {
  "models_compared": 4445,
  "through_model": 4445,
  "missing_models": [],
  "worst_relative": {
   "star_age": 0.0,
   "star_mass": 0.0,
   "log_dt": 0.0,
   "log_R": 0.0,
   "center_h1": 0.0,
   "s05_h1_central_msun": 0.0,
   "s05_R_core": 0.0
  },
  "tolerance": 1e-10,
  "pass": true
 },
 "pass": false
}
```

**`trial.py $S/c_slow_t3`** (exit 1):

```json
{
 "run": "/srv/kinet-data/renaissance/s08/c_slow_t3",
 "rows_retained": 81488,
 "rewinds": 0,
 "stops": [],
 "trial_exit": 124,
 "final_mass_msun": 4.670031560594105,
 "final_age_yr": 30.001114720265466,
 "final_model": 81488,
 "retries": 7787.0,
 "controls": {
  "atm_option": "default",
  "atm_T_tau_relation": "default",
  "atm_T_tau_opacity": "default",
  "use_superad_reduction": ".true.",
  "Pextra_factor": "2d0",
  "delta_lg_star_mass_limit": "2.5d-4",
  "delta_lg_star_mass_hard_limit": "5d-4",
  "max_number_retries": "-1"
 },
 "gate": {
  "wall_censored": true,
  "terminal": false,
  "wall_under_24h": true,
  "finite": true,
  "mass": true,
  "no_edge_crossing": true,
  "energy": false
 },
 "mass_worst_relative": 6.500920753974346e-14,
 "edge_crossings_count": 0,
 "max_rel_energy_error": 0.017084997334491276,
 "central_h1": {
  "state": "unevaluated",
  "rows_over_floor": 0
 },
 "pass": false
}
```

**`c_slow_t3/inputs.sha256`:**

```
532d2c2ae9b198a1003259cc5fcc8b8eaf5590f2b0312af24f54e142399e8a89  inlist_seed
d7fbed48f9e793b43d8dc814ad450837b6354b6dce6dad94528802587a8d937f  inlist_run
edf5833a8adadd88e4e97c9838ee8334459712277c5c14194cc358a207df1e66  src/run.f90
41a1b3711c4178a8f181b9a2bfa0e15a55b5ce404078d15928a99e2bb2a23434  src/run_star_extras.f90
6d39eb5ac89dce35de2228406e3887d46c54a106a342b456560343f156d3f770  history_columns.list
cf13413a7f40627115abbd27d92a28b2dd5ae81f50bde1c397e7e2627ccee84c  inflow.dat
```

**Next:** nothing is started. Any further trial or `c_slow` attempt 2 waits for your instruction and Peter's approval. `/srv/kinet-data` has 22 GB free.
