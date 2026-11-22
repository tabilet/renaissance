#!/usr/bin/env bash
# Actual upstream stellar structure execution; no seed-accretion qualification.
# Usage: bash experiments/s05/engine_smoke.sh NEW_WORK_DIR [PRE_DOWNLOADED_SOURCE_TAR]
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
for case in 'M015Z14S0 0.014' 'M015Z0S0 0.0'; do
  read -r star metallicity <<< "$case"
  mkdir "$target/$star"
  (
    cd "$target/$star"
    printf '%s\n15 %s\n0\n0\n0\n' "$star" "$metallicity" | "$src/bin/genec_makeini" > makeini.log 2>&1
    ini="ini_$star.com"
    grep -qx ' nzmod=1000' "$ini"
    grep -qx ' iauto= 1' "$ini"
    sed -i 's/nzmod=1000/nzmod=10/;s/iauto= 1/iauto= 2/' "$ini"
    timeout 60 "$src/bin/genec" < "$ini" > evolution.log 2>&1
    grep -q 'Sequence successfully computed' evolution.log
    grep -qE 'Sequence[[:space:]]+1[[:space:]]*-[[:space:]]*10' evolution.log
    test "$(grep -c 'Modele converge' evolution.log)" = 10
    test "$(wc -l < "$star.g0000001")" = 10
    test -s "${star}_StrucData_0000001.dat"
    sha256sum "$star.g0000001" "${star}_StrucData_0000001.dat"
  )
done
