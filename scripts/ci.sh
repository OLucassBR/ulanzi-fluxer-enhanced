#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export LC_ALL=C.UTF-8
git ls-files | LC_ALL=C sort | diff -u scripts/files.txt -
sudo apt-get update -qq
sudo apt-get install -y python3-gi python3-gi-cairo python3-cairo python3-pil python3-defusedxml gir1.2-glib-2.0 gir1.2-soup-3.0 gir1.2-pango-1.0 gir1.2-rsvg-2.0 gir1.2-javascriptcoregtk-4.1 fonts-dejavu-core nodejs
bash scripts/check.sh
