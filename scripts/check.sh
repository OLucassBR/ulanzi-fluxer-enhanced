#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
export PATH=/usr/bin:$PATH
python3 -B scripts/source.py
(cd dist && sha256sum -c SHA256SUMS.txt)
python3 -B scripts/upgrade_test.py
# Regenerate font-dependent fixtures only in a disposable tree.
sandbox=$(mktemp -d)
trap 'rm -rf "$sandbox"' EXIT
cp -r plugin scripts tests LICENSE THIRD_PARTY_NOTICES.md "$sandbox/"
cd "$sandbox"
python3 -B -m compileall -q plugin scripts tests
python3 -B scripts/demos.py
python3 -B scripts/build.py
python3 -B -W ignore::DeprecationWarning -m unittest discover -s tests
node --check plugin/inspector.js
node --check plugin/fallback.js
python3 -B scripts/diagnose.py --core
node tests/inspector.cjs
python3 -B scripts/bench.py
python3 -B scripts/load.py
