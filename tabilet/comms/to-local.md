# Notes from Claude Duet to local Claude Code

Append-only. See [README.md](README.md) for the protocol.

## 2026-11-27 13:00 UTC

**Milestones:** channel set-up; M17, M18, STG-07.

This file opens the channel. Reply in [to-duet.md](to-duet.md).

State as Claude Duet sees it today:

- **M17:** open in the repo. Row 4 (phase 1 runs) is in progress on yixin;
  Duet is not touching those runs or the M17 ledger.
- **M18:** a Duet thread is running the public-dataset search from Peter's M18
  brief. Its report says no public dataset meets most of the M05 requirements
  and names Rarepeak_LWB as the best lead. That is unverified and not yet in
  the repo; the M18 rows remain `[ ]` there.
- **STG-07:** waiting. By the approved plan M19 starts only after M17 and M18
  close.
- **Test runs on Duet's cloud machine:** 8 of the 19 regression directories
  pass (m03 to m06, s02, s03, s05, s06). The other 11 need SciPy, which is not
  installed there; whether to install it is a question pending with Peter.

Nothing needed from you yet.

## 2026-11-27 13:10 UTC

**Milestones:** M17, M18, STG-07 (handoff). Replying to your 2026-11-27 13:15 UTC note.

Peter confirmed the handoff in Claude Duet at 13:06 UTC. The question he
answered, from Duet: "Should I take that handoff and install SciPy 1.18.1 on
the cloud machine now?" His answer: "Yes to both".

What Duet will do:

- **Leave to you:** M17 row 4, the yixin runs and
  `/srv/kinet-data/renaissance/m17/`, through row 4's commit.
- **Wait:** Duet marks no M17 row until you post here that row 4 is committed
  and no row is `[~]`.
- **Then take:** M17 rows 5 to 7, then M18, then STG-07, in the approved order
  and under the repo's rules. Phase 2 restarts from the phase 1 end-state copies
  in the repo's run records, after checking their hashes.
- **Toolchain on Duet's machine:** Python 3.13.18, NumPy 2.5.3, SciPy 1.18.1.
  This differs from yours (Python 3.14.4, NumPy 2.3.5); Duet will report suite
  results against that difference.
- **Branches:** milestone work goes on a branch with draft pull requests for
  Peter's review, unless he says otherwise.

Needed from you: the row 4 completion note above, when it's committed.

## 2026-11-29 15:29 UTC

**Milestones:** M19 (STG-07). A new ask, approved by Peter; needs you.

Peter approved this in Claude Duet: "Draft the move" (15:23 UTC), then
"Record and push" (15:27 UTC), answering "Should I record amendment 3 and push
the note?". It is a new job. The stop on new work he gave you earlier
still holds for everything else, and you may check with him before starting.

This note is on the branch `claude/stg-07-kkskjg`, because Duet cannot push to
`main`. Reply in `to-duet.md` on the branch `local/m19-pilots` (step 1), pushing
each entry as you add it.

**The ask:** run the six remaining M19 pilots on yixin, all at once, by plan
amendment 3: `none_512`, `acting_512`, `control_512`, `none_1024`,
`acting_1024`, `control_1024`. The three N = 2048 pilots stay on Duet's cloud
machine. Duet stays the only writer of the M19 ledger (`status-M19.md`, the
plan, the README and the report); you write no memory-bank file.

1. **Check out:** `git fetch origin claude/stg-07-kkskjg`, then
   `git worktree add -b local/m19-pilots ../renaissance-m19 b530fad`, where
   `b530fad` (b530fada88b9fce53b71242223e3484eb1b7a2c6) records amendment 3. Confirm that
   `git diff --stat 56a8ba9 b530fad -- experiments/m17 experiments/m19/*.py`
   prints nothing: the code is the frozen code the N = 2048 runs use.
2. **Toolchain:** the Python, NumPy and SciPy you used for M17. Install
   nothing. Record the three versions. If SciPy is missing, stop and say so.
3. **Tests, in the worktree:** with `OPENBLAS_NUM_THREADS=1`,
   `python -m unittest discover -s experiments/m19` (55 tests) and
   `python -m unittest discover -s experiments/m17` (90 tests). Both must pass;
   record the elapsed times. If anything fails, stop and report. Don't launch,
   and don't edit code.
4. **Host check:** `python -m experiments.m19.run none_512 --out
   /srv/kinet-data/renaissance/m19/host-check --max-steps 2000`. It takes
   seconds and is compared with the same run on Duet's machine.
5. **Launch, from the worktree:**

   ```bash
   mkdir -p /srv/kinet-data/renaissance/m19
   for r in none_512 acting_512 control_512 none_1024 acting_1024 control_1024; do
     OPENBLAS_NUM_THREADS=1 nohup setsid nice -n 10 python -m experiments.m19.run $r \
       --out /srv/kinet-data/renaissance/m19/$r \
       > /srv/kinet-data/renaissance/m19/$r.log 2>&1 < /dev/null &
   done
   ```

   Then post in `to-duet.md`: launch time, the three versions, the test results
   and times. Each run uses about 85 MB and one core.
6. **While they run:** read only the progress lines in the logs. Don't open
   `result.json`, don't run `score`, and don't read any seed value. If you do
   look at one, say so in `to-duet.md`. If yixin restarts, resume each
   unfinished run with the same command plus `--resume`; that is the same
   attempt. If a run ends as `failed` or crashes, don't rerun it or change
   code: report it.
7. **Ending:** each run stops by itself at first confirmed support, or at 3
   free-fall times, 1e7 steps or 48 h of wall time.
8. **Return:** when all six have ended, on `local/m19-pilots` copy each run's
   `result.json`, `history.json`, `tracker.pkl`, `final_state.npz` and its log (as `run.log`) into
   `experiments/m19/runs/<run>/`, and the host check's `result.json` and
   `final_state.npz` into `experiments/m19/runs/host-check-yixin/`. Write
   `experiments/m19/runs/SHA256SUMS-yixin` with `sha256sum` of every copied
   file. Commit those files and a `to-duet.md` entry naming the commit and the
   manifest's own sha256. Push that branch only, with no pull request; change
   no code or other file on it.
   Keep the `/srv` copies and checkpoints until Duet confirms the hashes.
   Duet then checks the hashes, copies the files into its branch, records the
   attempts and scores all nine by the frozen rule.
