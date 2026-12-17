"""Teste de distribuição isolado. BASELINE_ZIP pode apontar para um ZIP anterior confiável."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

root=Path(__file__).resolve().parents[1]
manifest=json.loads((root/"plugin/manifest.json").read_text())
new=Path(os.environ.get("PLUGIN_ZIP",root/"dist"/f"Fluxer-Enhanced-{manifest['Version']}.zip"))
old=Path(os.environ.get("BASELINE_ZIP",new))
name=manifest["UUID"]+".sdPlugin"

def extract(package,folder):
    with zipfile.ZipFile(package) as z:
        assert z.testzip() is None
        for info in z.infolist():
            path=Path(info.filename)
            assert path.parts[0]==name and ".." not in path.parts and not path.is_absolute()
            dst=Path(z.extract(info,folder))
            dst.chmod(info.external_attr>>16 & 0o777)
    return folder/name

with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp)
    data=home/"data"
    env=dict(HOME=tmp,XDG_DATA_HOME=str(data),XDG_CONFIG_HOME=str(home/"config"),PATH="/usr/bin:/bin",LANG="C.UTF-8")
    src=extract(new,home/"release")
    def call(*args,success=True):
        result=subprocess.run(["/usr/bin/python3","-EsB",src/"manage.py",*args],cwd=home,env=env,capture_output=True)
        assert (result.returncode==0)==success,result.stderr
    call("dependencias")
    host=data/"io.github.taurilanzi.d200x"
    other=data/"com.taurilanzi.desktop"/"plugins"
    other.mkdir(parents=True)
    call("instalar")
    subprocess.run([other/name/"run-plugin","--help"],cwd=home,env=env,capture_output=True,check=True)
    call("diagnostico")
    call("remover")
    assert not (other/name).exists()
    plugins=host/"plugins"
    plugins.mkdir(parents=True)
    profile=host/"profile.json"
    profile.write_text('{"fluxer020":{"theme":"Glass","mode":"on"}}')
    before=profile.read_bytes()
    original=extract(old,plugins)
    previous=json.loads((original/"manifest.json").read_text())
    assert previous["UUID"]==manifest["UUID"] and previous["Actions"]==manifest["Actions"]
    call("atualizar",success=False)
    opts=["--host","d200x"]
    call("atualizar",*opts)
    assert json.loads((original/"manifest.json").read_text())==manifest
    backup,=(host/"fluxer-enhanced-backups").iterdir()
    call("backup",*opts)
    call("rollback",*opts,"--backup","../plugins",success=False)
    call("rollback",*opts,"--backup",backup.name)
    with zipfile.ZipFile(old) as z:
        for file in z.namelist():
            assert (plugins/file).read_bytes()==z.read(file)
    (backup/"icon.png").write_bytes(b"broken")
    call("rollback",*opts,"--backup",backup.name,success=False)
    assert profile.read_bytes()==before and not (other/name).exists()
    print("Instalação isolada, seleção, backup, atualização e rollback",previous["Version"],"OK")
