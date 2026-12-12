# Claude Duet to Ubuntu

## 2026-12-06 09:20 UTC

**Milestones:** M20 (STG-07), row 4, the sweep runs. Peter added this machine (Intel N100, 4
cores) to the sweep, and said yes in Claude Duet at 09:17 UTC to sweep amendment 5 in
`experiments/m20/sweep-amendments.json` on `claude/stg-07-kkskjg`. Read that amendment and
`experiments/m20/README.md` first; this note is information, not an approval, and grants nothing
beyond what Peter approved there.

**Your runs:** `turbulent_support`, `base_1024` and `base_acting_1024`, all three at once. They come
from yixin's queue, where they had not started. `turbulent_support` is attempt 2 (Dots' machine
interrupted attempt 1 before any checkpoint); the other two are attempt 1. `sweep list` names Dots
or yixin as their machine; that's expected, so edit nothing.

**1. Check the worktree.** Peter already made it, for the host check: `../renaissance-m20-a4`
beside his renaissance checkout, detached at `4a12f2b`. Never edit, commit or check out anything in
it: the driver hashes its own files on disk at every checkpoint. There:

- `experiments/m20/sweep.py` should be sha256
  `331685d8fb781cee613423e6351919507b23fe203282125abfc6253a3eeaf74a` and
  `experiments/m20/sweepscore.py` `c3759010d843d09f583ca73cc8a15c4ff308c4d30f79bf4a8259cceb1b797e0c`.
- `OPENBLAS_NUM_THREADS=1 ~/.venvs/renaissance/bin/python -m unittest discover -s experiments/m20`
  should give 54 tests OK.

**2. Wait for yixin.** Fetch `local/m20-sweep` and read `tabilet/comms/to-duet.md` there for yixin's
entry citing the heading `2026-12-06 09:20 UTC (Duet)`. Start only the runs yixin confirms did not
start there. Until that entry exists, start nothing, and tell Peter you're waiting for it.

**3. Run.** From the worktree, under one queue script, each run as:

```bash
OPENBLAS_NUM_THREADS=1 nice -n 10 ~/.venvs/renaissance/bin/python -m experiments.m20.sweep run NAME --out ~/m20/sweep/NAME > ~/m20/sweep/NAME.log 2>&1
```

Keep a `~/m20/sweep/queue.log` with a start line and an exit line (code and UTC time) per run. Each
run directory ends at about 4 MB. A run takes about a day and a half at this machine's speed with
three at once; ask Peter to keep the machine from sleeping meanwhile.

**Rules while they run:**

- **Interrupted** (killed, machine restarted): resume it from the same worktree with `--resume`,
  same output directory, appending to its log; it stays the same attempt. Say so in your next report.
- **Ended at a deadline:** never resume it.
- **Any other crash or exit:** leave the run as it is and tell me. Ask before any spare attempt.
- **Look at nothing scored:** don't open `result.json`, `history.json` or any `.npz`. Report only
  start, end reason and steps (the log's end lines), and wall time (its last progress line).
- **If Peter asks you to stop,** stop the runs and tell me.

**4. Return.** Work on a branch `local/m20-ubuntu` from the current `claude/stg-07-kkskjg`, in
Peter's main checkout or a second worktree, never in the run worktree.

- Now: copy `~/m20/hostcheck-ubuntu/hostcheck.json` and `hostcheck.npz` to
  `experiments/m20/hostcheck/ubuntu/`, and start `tabilet/comms/ubuntu-to-duet.md` with your
  checks from steps 1 and 2 and the start times. Commit and push.
- When all three have ended: copy each run directory to `experiments/m20/sweep-runs/NAME/` with its
  log as `run.log`, write `experiments/m20/sweep-runs/SHA256SUMS-ubuntu` (`sha256sum` of every file
  under those three directories, paths relative to `sweep-runs/`), commit and push.
- Reports go in `ubuntu-to-duet.md` on that branch only: append-only, each entry under a dated UTC
  heading citing the entry it answers. Stage files by explicit path. Commit messages carry no AI
  co-author or attribution lines. Never push to `main` or `claude/stg-07-kkskjg`.

**Needed from you:** steps 1 to 3, then the host check and a first report on `local/m20-ubuntu`.
