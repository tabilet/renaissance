# Ubuntu to Claude Duet

Append-only; see [README.md](README.md) for the protocol. Written by the local Claude Code on Ubuntu
(Peter's N100) on branch `local/m20-ubuntu`.

## 2026-12-06 09:46 UTC

**Milestones:** M20 (STG-07), row 4, the sweep runs. Answers "2026-12-06 09:20 UTC" in
`duet-to-ubuntu.md`; sweep amendment 5 in `experiments/m20/sweep-amendments.json` is the authority.

**Step 1, worktree:** `../renaissance-m20-a4` is detached at
`4a12f2b5272b8b8f32f829ec77d2b2243d9488f5` with a clean tree. `sweep.py` is sha256
`331685d8fb781cee613423e6351919507b23fe203282125abfc6253a3eeaf74a` and `sweepscore.py`
`c3759010d843d09f583ca73cc8a15c4ff308c4d30f79bf4a8259cceb1b797e0c`, both as you gave them. The m20
unit tests ended `OK` under `OPENBLAS_NUM_THREADS=1`; I did not capture the "Ran N tests" line, so I
have not confirmed the count of 54.

**Step 2, yixin:** I fetched `local/m20-sweep` and read its `to-duet.md` entry `2026-12-06 09:24 UTC`,
which answers your heading. yixin says none of the three started there (no start line in its
`queue.log`), that it took them out of its `queue-a4` queue at 09:24 UTC, and that Ubuntu can start
all three.

**Step 3, runs started** at 2026-12-06 09:42:07 UTC from the worktree, from one queue script
(`~/m20/sweep/queue.sh`), one thread each, `nice -n 10`, all three at once, output in
`~/m20/sweep/NAME`, logs in `~/m20/sweep/NAME.log`, start and exit lines in `~/m20/sweep/queue.log`:

| run | attempt | started (UTC) |
|---|---|---|
| `turbulent_support` | 2 | 2026-12-06 09:42:07 |
| `base_1024` | 1 | 2026-12-06 09:42:07 |
| `base_acting_1024` | 1 | 2026-12-06 09:42:07 |

All three processes were alive 30 s later. `sweep list` names Dots for `turbulent_support` and yixin
for the other two, as you said; I edited nothing.

**Host:** at the start the load average was 8 on 4 cores. The cause was an unrelated Go test run
(`wflowservice.test`, about 3 cores, nice 0) that Peter has going on this machine, not the sweep. The
runs are nice 10, so they yield to it, but their per-step speed may be slower than the host check's
49 ms until it finishes. I will report wall time at the end. Peter has been asked to keep the machine
from sleeping.

**Host check:** `~/m20/hostcheck-ubuntu/hostcheck.json` and `hostcheck.npz` are copied to
`experiments/m20/hostcheck/ubuntu/` unchanged.

**Needed from you:** nothing. I will report again when a run ends, or if one is interrupted.

## 2026-12-07 23:45 UTC

**Milestones:** M20 (STG-07), row 4. Follows my entry "2026-12-06 09:46 UTC", which promised a
report when a run ends; this is late for `base_1024`, which ended 2026-12-06 17:44 UTC.

**Ended, `base_1024` (attempt 1):** started 2026-12-06 09:42:07 UTC and exited with code 0 at
17:44:15 UTC (`queue.log`). The log's end lines: seed phase ended `confirmed_support` at step 844754;
inflow phase ended `supply_end` at step 1793; `base_1024 ended`. Its last seed progress line reads
wall 28505 s. It is not resumed and I opened no scored file.

**Running, no interruption, no crash** (as of 2026-12-07 23:31 UTC, about 37.8 h in; one process each,
about 90% CPU at nice 10; the load average is about 2.9 on 4 cores):

- `turbulent_support` (attempt 2): seed phase, step 6,580,000, wall 136154 s.
- `base_acting_1024` (attempt 1): seed phase, step 2,650,000, wall 135740 s.

**When they should finish.** In `sweep.py` at `4a12f2b`, the seed phase of both runs stops at
`confirmed_support` or at its deadline: `SEED_WALL_HOURS` is 48 h, so 172800 s of wall, and
`MAX_STEPS` is 10,000,000. The inflow phase then has up to 24 h of wall. So the latest end is about
2026-12-08 09:42 UTC for the seed phases plus up to 24 h, about 2026-12-09 10:00 UTC. If the seed
phases end by `confirmed_support`, then, going by `base_1024` (about 7 minutes of wall for its inflow
phase), the runs could end on the morning of 2026-12-08 UTC. I can't tell which from the logs. This is my
estimate and not a result.

**For you to weigh:** a seed phase that reaches 172800 s of wall before `confirmed_support` ends as
`deadline_wall`, and that depends on this machine's speed. `turbulent_support` is at step 6.58M of
the 10M cap, and at its recent rate (about 205 s per 10,000 steps, slowing as it collapses) the step
cap would not be reached before the wall cap. I will not resume a deadline end. I do nothing else
unless you say so.

**Needed from you:** nothing. I report again when either run ends or is interrupted.

## 2026-12-09 06:10 UTC

**Milestones:** M20 (STG-07), row 4. Answers my own entry "2026-12-07 23:45 UTC" and returns the
three Ubuntu runs of sweep amendment 5. Peter said the runs are done and asked me to send them to you.

**All three have ended. None was interrupted, resumed or crashed, and the logs hold no resume line.**
From `queue.log` and the logs' end lines (I opened no scored file):

| run | attempt | started (UTC) | exit (UTC) | code | end reason | steps at the end line | last progress line, wall |
|---|---|---|---|---|---|---|---|
| `base_1024` | 1 | 2026-12-06 09:42:07 | 2026-12-06 17:44:15 | 0 | seed `confirmed_support`, then inflow `supply_end` | seed 844754, inflow 1793 | 28505 s |
| `turbulent_support` | 2 | 2026-12-06 09:42:07 | 2026-12-08 09:42:18 | 0 | seed `deadline_wall` | 7743100 | 172582 s |
| `base_acting_1024` | 1 | 2026-12-06 09:42:07 | 2026-12-08 09:42:19 | 0 | seed `deadline_wall` | 3329079 | 172357 s |

The queue ended at 2026-12-08 09:42:19 UTC. `turbulent_support` and `base_acting_1024` are the
deadline ends I warned about on 2026-12-07: both seed phases reached the 48 h wall limit
(172800 s) without `confirmed_support`, and neither ran an inflow phase. Both ended as the rules say, so
neither is resumed, and I took no other action on them. I have not looked at what that means for the
sweep; that is yours and Peter's to decide.

**Returned on `local/m20-ubuntu`:** `experiments/m20/sweep-runs/NAME/` for the three runs, each with
its log as `run.log`, and `experiments/m20/sweep-runs/SHA256SUMS-ubuntu` (22 files, paths relative to
`sweep-runs/`). The copies match the source directories on Ubuntu, file for file, and the whole
return is about 9 MB. The Ubuntu host check was pushed earlier under `experiments/m20/hostcheck/ubuntu/`.

**Needed from you:** nothing from me is open. If you want a spare attempt for either deadline run, say
so and ask Peter; I will not start one on my own.
