import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"plugin"),str(ROOT/"scripts")]
from fluxer import VERSION, ACTIONS
from fluxer_local import descoberta as db
from manage import verify

class Distribution(unittest.TestCase):
    def test_metadata(self):
        p=ROOT/"plugin"
        self.assertEqual(verify(p),VERSION)
        self.assertRegex(VERSION,r"^\d+\.\d+\.\d+$")
        schema=json.loads((p/"schema.js").read_text().split("=",1)[1].strip().rstrip(";"))
        self.assertEqual(schema["version"],VERSION)
        self.assertEqual(schema["actions"],ACTIONS)
        self.assertEqual(len(schema["fixed"]),11)
        for filename in ("LICENSE","THIRD_PARTY_NOTICES.md"):
            self.assertEqual((p/filename).read_bytes(),(ROOT/filename).read_bytes())

    def test_process_identity(self):
        with patch.object(db.shutil,"which",return_value=sys.executable):
            self.assertTrue(db.processo(os.getpid()))
        with patch.object(db,"executaveis",return_value=[Path("/bin/sh")]):
            self.assertFalse(db.processo(os.getpid()))

    def test_bounded_introspection(self):
        monitor=db.Descoberta()
        monitor.catalogo=set()
        monitor.ler=lambda *args:("<node/>",)
        monitor.log=lambda *args,**kwargs:None
        for n in range(200):
            monitor.catalogar((str(n),"/","test"))
            self.assertLessEqual(len(monitor.catalogo),64)

    def test_persisted_size(self):
        from tempfile import TemporaryDirectory
        from fluxer.themes import Library,json_size
        with TemporaryDirectory() as folder:
            library=Library(Path(folder))
            library.save("Example",dict(common=dict(x=1,y=2)))
            raw=library.target.read_bytes()
            self.assertEqual(len(raw),json_size(json.loads(raw)))
            self.assertEqual(Library(Path(folder)).custom,library.custom)

    def test_child_diagnostics(self):
        from tempfile import TemporaryDirectory
        from child import run_child
        with TemporaryDirectory() as tmp:
            command='import os,sys;print(os.getcwd());print("token=example",file=sys.stderr);sys.exit(3)'
            with self.assertRaises(AssertionError) as caught:
                run_child(["/usr/bin/python3","-c",command],tmp,{"HOME":tmp})
            detail=str(caught.exception)
            self.assertIn("stdout: <dir>",detail)
            self.assertIn("stderr: [redacted]",detail)
            self.assertNotIn(tmp,detail)
            self.assertNotIn("example",detail)

    def test_signal_binding(self):
        from fluxer.host import signal_watch,GLib
        import signal
        watch=signal_watch()
        ident=watch(GLib.PRIORITY_DEFAULT,signal.SIGTERM,lambda:False)
        self.assertTrue(GLib.source_remove(ident))

    def test_archive_metadata(self):
        import zipfile
        path=ROOT/"dist"/f"Fluxer-Enhanced-{VERSION}.zip"
        with zipfile.ZipFile(path) as archive:
            self.assertEqual(archive.namelist(),sorted(archive.namelist()))
            for item in archive.infolist():
                self.assertEqual(item.date_time,(2026,1,1,0,0,0))
                self.assertEqual(item.compress_type,zipfile.ZIP_STORED)
                self.assertEqual(item.create_system,3)
                self.assertFalse(item.extra or item.comment)
                mode=0o755 if Path(item.filename).name in ("run-plugin","manage.py") else 0o644
                self.assertEqual(item.external_attr>>16,0o100000|mode)

    def test_legacy_signal_binding(self):
        from types import SimpleNamespace
        from fluxer import host
        legacy=SimpleNamespace(unix_signal_add=lambda:None)
        with patch.object(host.gi,"require_version",side_effect=ValueError),patch.object(host,"GLib",legacy):
            self.assertIs(host.signal_watch(),legacy.unix_signal_add)
