"""Teste de distribuição isolado. BASELINE_ZIP pode apontar para um ZIP anterior confiável."""
import json
import os
from pathlib import Path
from child import run_child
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
        run_child(["/usr/bin/python3","-EsB",src/"manage.py",*args],home,env,success)
    call("dependencias")
    host=data/"io.github.taurilanzi.d200x"
    other=data/"com.taurilanzi.desktop"/"plugins"
    other.mkdir(parents=True)
    call("instalar")
    installed=other/name
    assert os.access(installed/"run-plugin",os.X_OK)
    help_text=run_child([installed/"run-plugin","--help"],home,env).stdout
    assert b"-pluginUUID" in help_text and b"-registerEvent" in help_text
    # Also parse the actual entry point without site-packages (including gi).
    bare=run_child(["/usr/bin/python3","-EsBS","-m","fluxer","--help"],installed,env)
    assert bare.stdout==help_text
    print("Launcher and stdlib-only help OK")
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
