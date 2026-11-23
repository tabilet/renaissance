#!/usr/bin/env bash
# Actual upstream stellar structure execution; no seed-accretion qualification.
# Usage: bash experiments/s05/engine_smoke.sh NEW_WORK_DIR [PRE_DOWNLOADED_SOURCE_TAR]
# Native outputs must match the hashes recorded in engine-smoke.json. Set
# S05_ALLOW_NATIVE_DRIFT=1 to report, not fail, byte drift from another compiler.
set -euo pipefail
export LC_ALL=C OMP_NUM_THREADS=1
commit=214efa2f475587a6fe64d95aa7152d110f715723
sha=668de8c9a9bbad5710ecaf74a31819a9bae2bf7d7edc451fbdd44acda5953744
target=${1:?new working directory is required}
mkdir -- "$target"
target=$(cd "$target" && pwd -P)
archive=${2:-"$target/genec.tar.gz"}
if [[ $# == 1 ]]; then
  curl -fLsS --max-time 120 --max-filesize 35000000 \
    "https://codeload.github.com/GESEG/GENEC/tar.gz/$commit" -o "$archive"
fi
printf '%s  %s\n' "$sha" "$archive" | sha256sum -c -
tar -xzf "$archive" -C "$target"
src="$target/GENEC-$commit"
gfortran --version > "$target/compiler.log"
(cd "$src/src" && make -j1 "GIT_COMMIT=${commit:0:10}" GENEC_PGPLOT=FALSE genec genec_makeini) \
  > "$target/build.log" 2>&1
export GENEC_INPUT_DIR="$src/src/" GENEC_EMAIL_ADDRESS=""
# star, Z, then history_sha256 and structure_sha256 from engine-smoke.json.
for case in \
  'M015Z14S0 0.014 3c1e26c5dbd67547c4ef15737c3a59935feb379cbc5dcf816917b08dfd892ef4 94a5d01ecae1d504b61f71c61cac2e1bb5bf628eaca07aa349cd6a4c67b4f4c7' \
  'M015Z0S0 0.0 e242fda980c75b29e1f71eb67d14fae2ad631caf562e7831ba87850ae224382d 35cdd5f1d78f20bb4d59d22257a1e322ca82d99b37d5bcce937a28aa06d515af'; do
  read -r star metallicity history_sha structure_sha <<< "$case"
  mkdir "$target/$star"
  (
    cd "$target/$star"
    printf '%s\n15 %s\n0\n0\n0\n' "$star" "$metallicity" | "$src/bin/genec_makeini" > makeini.log 2>&1
    ini="ini_$star.com"
    grep -qx ' nzmod=1000' "$ini"
    grep -qx ' iauto= 1' "$ini"
    sed -i 's/^ nzmod=1000$/ nzmod=10/;s/^ iauto= 1$/ iauto= 2/' "$ini"
    grep -qx ' nzmod=10' "$ini"
    grep -qx ' iauto= 2' "$ini"
    timeout 60 "$src/bin/genec" < "$ini" > evolution.log 2>&1
    grep -q 'Sequence successfully computed' evolution.log
    grep -qE 'Sequence[[:space:]]+1[[:space:]]*-[[:space:]]*10([^0-9]|$)' evolution.log
    test "$(grep -c 'Modele converge' evolution.log)" = 10
    test "$(wc -l < "$star.g0000001")" = 10
    test -s "${star}_StrucData_0000001.dat"
    printf '%s  %s\n' "$history_sha" "$star.g0000001" \
      "$structure_sha" "${star}_StrucData_0000001.dat" > expected.sha256
    # Keep this subshell out of any && or || list so errexit stays active.
    if ! sha256sum -c expected.sha256; then
      [[ ${S05_ALLOW_NATIVE_DRIFT:-0} == 1 ]] || exit 1
      sha256sum "$star.g0000001" "${star}_StrucData_0000001.dat" >> "$target/native-drift.sha256"
    fi
  )
done
if [[ -e "$target/native-drift.sha256" ]]; then
  echo "native bytes differ from engine-smoke.json (see native-drift.sha256); model counts passed" >&2
fi
