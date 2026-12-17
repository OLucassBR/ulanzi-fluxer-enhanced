"""Gera e audita o arquivo ZIP, sem executar o instalador."""
from pathlib import Path
import sys,hashlib,zipfile,stat

ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"plugin"
sys.path.insert(0,str(P))
from manage import verify, FOLDER, files

def build():
    version=verify(P)
    dest=ROOT/"dist"/f"Fluxer-Enhanced-{version}.zip"
    dest.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(dest,"w") as z:
        for name in sorted(files(P),key=lambda name:name.as_posix()):
            info=zipfile.ZipInfo(FOLDER+"/"+name.as_posix(),(2026,1,1,0,0,0))
            info.create_system=3
            mode=0o755 if str(name) in ("run-plugin","manage.py") else 0o644
            info.external_attr=(stat.S_IFREG|mode)<<16
            z.writestr(info,(P/name).read_bytes(),zipfile.ZIP_STORED)
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        assert len(z.namelist())==len(set(z.namelist()))==len(files(P))
        for name in files(P):
            n=FOLDER+"/"+name.as_posix()
            assert ".." not in name.parts and not name.is_absolute()
            assert z.read(n)==(P/name).read_bytes()
            assert bool(z.getinfo(n).external_attr>>16 & 0o111)==(str(name) in ("run-plugin","manage.py"))
    digest=hashlib.sha256(dest.read_bytes()).hexdigest()
    print(dest, len(files(P)),digest)
    return dest

if __name__=="__main__":
    build()
