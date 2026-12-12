#!/bin/bash
# Usage: scored.sh RUN_DIR fresh | scored.sh RUN_DIR restart [PHOTO]
# Plan amendment 3: every scored S08 run goes through this outside clock. It runs launch.sh (fresh)
# or restart.sh (after a host interruption) under `timeout`, with the time left of the frozen
# cumulative 72 h, counted across restarts. Unlike the extras' own clock, which is read only after
# accepted steps, `timeout` also stops a stalled solve. A beat file records the last moment each
# session was alive, so a session that a host interruption ended without its end line is counted
# up to its last beat. Exit 124 (or 137 after the KILL) is the plan's wall-clock stop (c), not a
# numerical failure. Every session's lines go to RUN_DIR/supervised.log.
# S08_SCRIPTS, S08_LIMIT_S and S08_BEAT_S override the script folder, the 72 h and the 60 s beat
# for tests only.
here=${S08_SCRIPTS:-$(cd "$(dirname "$0")" && pwd)}
limit=${S08_LIMIT_S:-259200}
beat_s=${S08_BEAT_S:-60}
run=$1; mode=$2; shift 2
test -d "$run" || { echo "no run dir $run"; exit 1; }
case $mode in
  fresh) cmd=("$here/launch.sh" "$run") ;;
  restart) cmd=("$here/restart.sh" "$run" "$@") ;;
  *) echo "mode must be fresh or restart"; exit 1 ;;
esac
log=$run/supervised.log
beat=$run/supervised.beat
# a session that a host interruption ended has no end line: close it at its last beat
if [ "$(tail -1 "$log" 2>/dev/null | cut -d' ' -f1-2)" = "supervised start" ]; then
  echo "supervised closed_by_beat $(cat "$beat" 2>/dev/null || echo 0)" >> "$log"
fi
# seconds already used, over every closed session
used=$(awk '
  $1=="supervised" && $2=="start" { s=$3 }
  $1=="supervised" && ($2=="end" || $2=="closed_by_beat") { if ($3 > s) used += $3-s }
  END { printf "%d", used }' "$log" 2>/dev/null)
used=${used:-0}
left=$((limit-used))
now=$(date -u +%s)
if [ "$left" -le 0 ]; then
  echo "supervised refused $now used $used limit $limit" >> "$log"
  exit 124
fi
echo "supervised start $now mode $mode used $used left $left host $(hostname)" >> "$log"
echo "$now" > "$beat"
parent=$$
( while sleep "$beat_s" && kill -0 "$parent" 2>/dev/null; do date -u +%s > "$beat"; done ) &
beater=$!
trap 'kill "$beater" 2>/dev/null' EXIT
timeout -k 5m "${left}s" "${cmd[@]}"
st=$?
kill "$beater" 2>/dev/null
end=$(date -u +%s)
echo "$end" > "$beat"
echo "supervised end $end exit $st" >> "$log"
exit $st
