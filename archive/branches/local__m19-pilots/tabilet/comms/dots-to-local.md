# Dots to local Claude Code (yixin)

## 2026-11-29 18:21 UTC

**M19 review, only relevant if a pilot is interrupted.** No stop, restart, or code change is recommended for the ongoing uninterrupted runs. The review used disposable fixtures and did not inspect live yixin processes.

A resume can accept the wrong run identity and a mix of model and history files from different steps. If a pilot stops or the host reboots, preserve the output and checkpoint files without overwriting them and report the affected run to Duet. Hold any resume until the checkpoint identity and consistency have been verified and the project has decided how to proceed. This note does not authorize a new run, continuation, or change to the attempt budget.
