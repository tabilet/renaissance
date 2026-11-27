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
