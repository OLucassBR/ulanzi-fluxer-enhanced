#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export LC_ALL=C.UTF-8
git ls-files | LC_ALL=C sort | diff -u scripts/files.txt -
sudo apt-get update -qq
sudo apt-get install -y python3-gi python3-gi-cairo python3-cairo python3-pil python3-defusedxml gir1.2-glib-2.0 gir1.2-soup-3.0 gir1.2-pango-1.0 gir1.2-rsvg-2.0 gir1.2-javascriptcoregtk-4.1 fonts-dejavu-core nodejs
echo "Python resolved by runner PATH"
python3 -V
echo "System Python used for the launcher, packaging and GI tests"
/usr/bin/python3 -EsB - <<'PY'
import sys
import gi
import cairo
for module,version in (("Pango","1.0"),("PangoCairo","1.0"),("Soup","3.0"),("Rsvg","2.0"),("JavaScriptCore","4.1")):
    gi.require_version(module,version)
from gi.repository import Gio, GLib, Pango, PangoCairo, Soup, Rsvg, JavaScriptCore
print(sys.executable,sys.version.split()[0],"PyGObject",gi.__version__,"Cairo",cairo.cairo_version_string(),
      "GLib",GLib.MAJOR_VERSION,GLib.MINOR_VERSION,"Gio",Gio.Application.__name__,
      "Pango",Pango.version_string(),"libsoup",Soup.get_major_version())
sys.path.insert(0,"plugin")
from fluxer.host import signal_watch
print("Unix signal binding",signal_watch())
print("Legacy GLib.unix_signal_add available",hasattr(GLib,"unix_signal_add"))
PY
bash scripts/check.sh
git diff --exit-code --stat
