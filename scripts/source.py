"""Package only the reviewed publication list, with fixed modes and timestamps."""
import hashlib
import json
from pathlib import Path
import re
import stat
import sys
import zipfile

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"plugin"))
from fluxer import VERSION
from manage import files
from build import build

def package():
    assert re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)",VERSION)
    names=(root/"scripts/files.txt").read_text().splitlines()
    assert names==sorted(set(names))
    for n in names:
        path=root/n
        assert path.resolve().is_relative_to(root) and path.is_file() and not path.is_symlink()
        assert not set(Path(n).parts)&{"..",".git","backups","dist",".env","__pycache__","demos"}
        assert not Path(n).is_absolute() and path.suffix not in {".zip",".pyc",".log",".key",".pem"}
    for doc in (root/n for n in names if n.endswith(".md")):
        for url in re.findall(r'\]\(([^ )]+)\)|<img [^>]*src="([^"]+)"',doc.read_text()):
            link=(url[0] or url[1]).split("#")[0]
            if link and "://" not in link:
                assert str((doc.parent/link).resolve().relative_to(root)) in names,link
    assert {"plugin/"+str(n) for n in files(root/"plugin")}=={n for n in names if n.startswith("plugin/")}
    schema=json.loads((root/"plugin/schema.js").read_text().split("=",1)[1].strip().rstrip(";"))
    assert schema["version"]==VERSION
    binary=build()
    source=binary.with_name(binary.stem+"-Source.zip")
    prefix=binary.stem+"/"
    with zipfile.ZipFile(source,"w") as z:
        for n in names:
            info=zipfile.ZipInfo(prefix+n,(2026,1,1,0,0,0))
            info.create_system=3
            mode=0o755 if n in ("plugin/manage.py","plugin/run-plugin") or n.endswith(".sh") else 0o644
            info.external_attr=(stat.S_IFREG|mode)<<16
            z.writestr(info,(root/n).read_bytes(),zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(source) as z:
        assert z.testzip() is None
        for n in names:
            assert z.read(prefix+n)==(root/n).read_bytes()
    with (binary.parent/"SHA256SUMS.txt").open("w") as f:
        for file in (binary,source):
            print(hashlib.sha256(file.read_bytes()).hexdigest(),file.name,sep="  ",file=f)
    print("Public source files and documentation links checked",len(names))

if __name__=="__main__":
    package()
