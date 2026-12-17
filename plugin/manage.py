#!/usr/bin/python3 -EsB
"""Instalação local restrita ao próprio UUID."""
import hashlib
import re
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from datetime import datetime

ROOT=Path(__file__).resolve().parent
UUID="io.github.taurilanzi.fluxerenhanced"
FOLDER=UUID+".sdPlugin"
HOSTS={"d200x":"io.github.taurilanzi.d200x","desktop":"com.taurilanzi.desktop"}
ICONS=("microphone","headphones","timer","channel","summary")
FILES=tuple(n+".png" for n in ICONS[2:])+("manifest.json","icon.png","microphone.png","headphones.png","inspector.html",
       "inspector.css","schema.js","fallback.js","inspector.js","run-plugin","manage.py","dependencies.arch.txt","README.md","LICENSE","THIRD_PARTY_NOTICES.md")


def files(source):
    names=[Path(x) for x in FILES]
    modules={
        "fluxer":"__init__ __main__ actions dashboard host images interaction panel render runtime themes",
        "fluxer_local":"__init__ comandos descoberta estados eventos validacao",
    }
    for part, entries in modules.items():
        names.extend(Path(part)/(name+".py") for name in entries.split())
    return names


def identity(root):
    m=json.loads((root/"manifest.json").read_text())
    if m.get("UUID")!=UUID or m.get("Name")!="Fluxer Enhanced":
        raise ValueError("Identidade do pacote não corresponde ao Fluxer Enhanced.")
    return m


def verify(source):
    m=identity(source)
    if (m["SDKVersion"]!=2 or m["CodePath"]!="run-plugin" or m["CodePathLin"]!="run-plugin"
        or [a["UUID"] for a in m["Actions"]]!=[UUID+"."+n for n in ("mic","deaf",*ICONS[2:])]):
        raise ValueError("Manifesto incompatível.")
    for a in m["Actions"]:
        if a["PropertyInspectorPath"]!="inspector.html" or a["Icon"] not in ICONS:
            raise ValueError("Recurso da ação inválido.")
    for name in files(source):
        path=source/name
        if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(source.resolve()):
            raise ValueError(f"Arquivo inválido ou ausente — {name}")
    if sys.version_info < (3,10):
        raise ValueError("Requer Python 3.10 ou posterior.")
    import gi
    gi.require_version("Soup","3.0")
    gi.require_version("PangoCairo","1.0")
    from gi.repository import Gio, GLib, Soup, PangoCairo
    from fluxer import render,themes,runtime
    from fluxer.host import signal_watch
    signal_watch()
    from fluxer_local import comandos
    from PIL import Image
    for n in ("icon",*ICONS):
        with Image.open(source/(n+".png")) as im:
            if im.format!="PNG":
                raise ValueError("Formato de ícone inválido")
            im.verify()
    render.draw("mic",False,themes.style(themes.visual({}),themes.visual({}),"micOn"))
    return m["Version"]


def directory(host=None):
    base=Path(os.environ.get("XDG_DATA_HOME") or Path.home()/".local/share")
    roots={k:base/v/"plugins" for k,v in HOSTS.items()}
    found=[r for r in roots.values() if r.is_dir()]
    if not host and len(found)>1:
        raise ValueError("Selecione a edição com --host d200x ou --host desktop.")
    root=roots[host] if host else next(iter(found),None)
    if not root or not base.is_absolute() or not root.is_dir() or root.is_symlink() or root.parent.is_symlink():
        raise ValueError("Abra primeiro a edição desejada do Taurilanzi para criar a árvore de plugins.")
    if root.stat().st_uid!=os.getuid() or root.parent.stat().st_uid!=os.getuid():
        raise ValueError("A árvore não pertence ao usuário atual.")
    return root


def digest(path):
    result={}
    for item in sorted(path.rglob("*")):
        if item.is_symlink() or not (item.is_dir() or item.is_file()):
            raise ValueError("Item especial recusado no plugin.")
        if item.is_file():
            result[str(item.relative_to(path))]=hashlib.sha256(item.read_bytes()).hexdigest()
    return result


def snapshot(target,backups):
    original=digest(target)
    dest=backups/datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    shutil.copytree(target,dest,symlinks=True)
    if digest(dest)!=original:
        raise ValueError("Falha na integridade do backup.")
    (dest/".sha256.json").write_text(json.dumps(original,sort_keys=True))
    print("Backup SHA-256 verificado —",dest)
    return dest


def manage(op,host=None,backup=None):
    if os.getuid()==0:
        raise ValueError("Execute como usuário comum.")
    os.umask(0o077)
    if op not in ("remover","backup","rollback"):
        print("Versão e dependências verificadas —",verify(ROOT))
    if op=="dependencias":
        return
    root=directory(host)
    target=root/FOLDER
    print("Destino —",target)
    if target.is_symlink():
        raise ValueError("Destino simbólico recusado.")
    if target.exists():
        print("Versão instalada —",identity(target)["Version"])
    if op in ("verificar","diagnostico"):
        if op=="diagnostico":
            from fluxer_local.descoberta import executaveis
            print("Binário Fluxer encontrado —",bool(executaveis()))
            print("Sessão D-Bus indicada —",bool(os.environ.get("DBUS_SESSION_BUS_ADDRESS")))
            if target.exists():
                changed=[str(n) for n in files(ROOT) if not (target/n).is_file() or (target/n).read_bytes()!=(ROOT/n).read_bytes()]
                print("Arquivos diferentes da distribuição —",len(changed))
        return
    if op=="instalar" and target.exists():
        raise ValueError("Já instalado. Use atualizar com a nova distribuição.")
    if op not in ("instalar","rollback") and not target.is_dir():
        raise ValueError("Não há instalação deste plugin.")
    if op=="atualizar" and target.resolve()==ROOT:
        raise ValueError("Execute a atualização pela nova cópia extraída.")
    backups=root.parent/"fluxer-enhanced-backups"
    if backups.is_symlink():
        raise ValueError("Diretório de backup inválido.")
    if target.exists():
        backups.mkdir(exist_ok=True)
    if op=="backup":
        snapshot(target,backups)
        return
    with tempfile.TemporaryDirectory(prefix=".fluxer-",dir=root.parent) as path:
        stage=Path(path)/FOLDER
        previous=Path(path)/"previous"
        if op=="rollback":
            if not backup or not re.fullmatch(r"[0-9]{8}-[0-9]{6}-[0-9]{6}",backup):
                raise ValueError("Indique o nome do backup com --backup.")
            src=backups/backup
            if src.is_symlink():
                raise ValueError("Backup simbólico recusado.")
            actual=digest(src)
            actual.pop(".sha256.json",None)
            if actual!=json.loads((src/".sha256.json").read_text()):
                raise ValueError("Backup corrompido.")
            identity(src)
            shutil.copytree(src,stage,symlinks=True)
            (stage/".sha256.json").unlink()
            if digest(stage)!=actual or not os.access(stage/"run-plugin",os.X_OK):
                raise ValueError("Restauração inválida.")
        elif op!="remover":
            for name in files(ROOT):
                out=stage/name
                out.parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(ROOT/name,out)
                out.chmod(0o755 if str(name) in ("run-plugin","manage.py") else 0o644)
            verify(stage)
            if digest(stage)!={str(n):hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in files(ROOT)}:
                raise ValueError("Falha de cópia.")
        if target.exists():
            snapshot(target,backups)
            target.rename(previous)
        if op!="remover":
            try:
                stage.rename(target)
            except OSError:
                if previous.exists():
                    previous.rename(target)
                raise
    print("Operação concluída. Perfis, temas e outros plugins foram preservados.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("op",choices=("verificar","dependencias","diagnostico","instalar","atualizar","remover","backup","rollback"))
    p.add_argument("--host",choices=HOSTS)
    p.add_argument("--backup")
    args=p.parse_args()
    try:
        manage(args.op,args.host,args.backup)
    except (OSError,ImportError,KeyError,ValueError,TypeError) as e:
        sys.exit(f"Não foi possível concluir — {e}")
