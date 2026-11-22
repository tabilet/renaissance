#!/usr/bin/env bash
# Build the M07 diagnostic-enabled CAMB 2.0.5 in a new user-selected folder.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
destination="${1:?usage: build_camb.sh NEW_BUILD_DIRECTORY}"
mkdir -- "$destination"
cd -- "$destination"
curl -fsSLo camb.tar.gz https://codeload.github.com/cmbant/CAMB/tar.gz/refs/tags/2.0.5
curl -fsSLo forutils.tar.gz https://codeload.github.com/cmbant/forutils/tar.gz/6741ac4f49657a52f41d98d5500513b669162d46
sha256sum -c <<'EOF'
861d16f7154a83d6222eb8504751ef4de7cd0b2252825fea1f38d58d37e05e4c  camb.tar.gz
354e7401f04e07937fef2a91265c3b0cb506b4a6329a08d3abf4ef3c4557ba94  forutils.tar.gz
EOF
tar -xzf camb.tar.gz
tar -xzf forutils.tar.gz --strip-components=1 -C CAMB-2.0.5/forutils
python "$here/extend_camb.py" CAMB-2.0.5
cd CAMB-2.0.5
python setup.py make
printf 'Use PYTHONPATH=%s in run_baseline.py\n' "$PWD"
