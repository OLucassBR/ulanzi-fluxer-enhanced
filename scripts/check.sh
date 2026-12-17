#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
export PATH=/usr/bin:$PATH
/usr/bin/python3 -EsB scripts/source.py
(cd dist && sha256sum -c SHA256SUMS.txt)
/usr/bin/python3 -EsB scripts/upgrade_test.py
# Regenerate font-dependent fixtures only in a disposable tree.
sandbox=$(mktemp -d)
trap 'rm -rf "$sandbox"' EXIT
cp -r plugin scripts tests LICENSE THIRD_PARTY_NOTICES.md "$sandbox/"
cd "$sandbox"
/usr/bin/python3 -EsB -m compileall -q plugin scripts tests
/usr/bin/python3 -EsB scripts/demos.py
/usr/bin/python3 -EsB scripts/build.py
/usr/bin/python3 -EsB -W ignore::DeprecationWarning -m unittest discover -s tests
node --check plugin/inspector.js
node --check plugin/fallback.js
/usr/bin/python3 -EsB scripts/diagnose.py --core
node tests/inspector.cjs
/usr/bin/python3 -EsB scripts/bench.py
/usr/bin/python3 -EsB scripts/load.py
