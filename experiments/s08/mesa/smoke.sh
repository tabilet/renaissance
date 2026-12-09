#!/bin/bash
# Usage: smoke.sh DIR. Driver check on yixin before any S08 run; it is not one of the plan's
# runs and produces no result. Builds h_fast's inputs in DIR (hot boundary, fast table), stops
# at model 300 with a photo every 100 models, restarts from the photo before the last, and
# leaves DIR for: python3 -m experiments.s08.checks DIR --smoke
set -e
here=$(cd "$(dirname "$0")" && pwd)
"$here/setup.sh" h_fast "$1"
cd "$1"
sed -i 's/^   photo_interval = 1000$/   photo_interval = 100\n   max_model_number = 300/' inlist_run
grep -q '^   max_model_number = 300$' inlist_run
"$here/launch.sh" "$1"
ls -t photos
photo=$(ls -t photos | sed -n 2p)
"$here/restart.sh" "$1" "$photo"
cat attempts.log LOGS/s08_stop.txt
