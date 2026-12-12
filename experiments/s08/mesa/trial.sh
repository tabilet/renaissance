#!/bin/bash
# Usage: trial.sh RUN_DIR. Plan amendment 2, stage B: one unscored trial under an outside clock.
# launch.sh runs inside `timeout`, which signals its whole process group (launch.sh, ./rn and
# ./star) at 24 h of elapsed time, even inside a stalled solve where the extras' own clock, checked
# only after accepted steps, cannot act. Exit 124 (or 137 after the KILL) means wall-censored, not
# an engine failure. The result line goes to RUN_DIR/trial.log for trial.py.
here=$(cd "$(dirname "$0")" && pwd)
run=$1
test -d "$run" || { echo "no run dir $run"; exit 1; }
echo "trial start $(date -u +%FT%TZ) limit 24h host $(hostname)" >> "$run/trial.log"
timeout -k 5m 24h "$here/launch.sh" "$run"
st=$?
echo "trial end $(date -u +%FT%TZ) exit $st" >> "$run/trial.log"
