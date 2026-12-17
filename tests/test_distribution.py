import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugin"))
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
