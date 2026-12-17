"""Identidade do processo e descoberta pelo watcher da sessão."""
import os
import shutil
from pathlib import Path

from gi.repository import Gio, GLib

from .estados import INCERTO

DB = "org.freedesktop.DBus"
BUS = "/org/freedesktop/DBus"
PROP = DB + ".Properties"
INTRO = DB + ".Introspectable"
WATCH = "org.kde.StatusNotifierWatcher"
WP = "/StatusNotifierWatcher"
ITEM = "org.kde.StatusNotifierItem"
MENU = "com.canonical.dbusmenu"
LEITURAS = {(DB, "GetNameOwner"), (DB, "GetConnectionUnixProcessID"),
            (DB, "ListNames"), (PROP, "Get"), (INTRO, "Introspect"), (MENU, "GetLayout")}
def executaveis():
    paths = [Path("/usr/lib/fluxer/fluxer"), Path("/opt/Fluxer/fluxer"), Path("/opt/fluxer/fluxer")]
    found = shutil.which("fluxer")
    if found and Path(found).is_absolute():
        paths.append(Path(found))
    return [p for p in paths if p.is_file()]


CAMPOS = ["label", "enabled", "visible", "type", "toggle-state", "toggle-type", "children-display"]


def processo(pid):
    try:
        base = Path("/proc") / str(pid)
        return base.stat().st_uid == os.getuid() and any((base / "exe").samefile(p) for p in executaveis())
    except OSError:
        return False


def aplicativo():
    if not executaveis():
        return INCERTO
    for p in Path("/proc").iterdir():
        if p.name.isdigit():
            try:
                if (p / "comm").read_bytes().lower().startswith(b"fluxer") and processo(p.name):
                    return "aberto (processo)"
            except OSError:
                continue
    return "fechado (inferido)"


def assinatura(args):
    return "".join(a.signature for a in args or [])


def interfaces(xml):
    info = Gio.DBusNodeInfo.new_for_xml(xml)
    return {i.name: {
        "métodos": [f"{m.name}({assinatura(m.in_args)})→({assinatura(m.out_args)})"
                    for m in i.methods],
        "sinais": [f"{s.name}({assinatura(s.args)})" for s in i.signals],
        "propriedades": [f"{p.name}:{p.signature}" for p in i.properties]}
        for i in info.interfaces}


class Descoberta:
    def ler(self, destino, caminho, interface, metodo, formato="", *args):
        if (interface, metodo) not in LEITURAS:
            raise ValueError("Somente leitura")
        self.leituras += 1
        params = GLib.Variant(formato, args) if formato else None
        return self.bus.call_sync(destino, caminho, interface, metodo, params, None,
                                  Gio.DBusCallFlags.NO_AUTO_START, 1500, None).unpack()

    def db(self, metodo, nome):
        return self.ler(DB, BUS, DB, metodo, "(s)", nome)[0]

    def propriedade(self, alvo, nome):
        owner, path, iface = alvo
        return self.ler(owner, path, PROP, "Get", "(ss)", iface, nome)[0]

    def catalogar(self, alvo):
        if alvo in self.catalogo:
            return
        owner, path, iface = alvo
        try:
            xml, = self.ler(owner, path, INTRO, "Introspect")
            self.log("interfaces", dono=owner, objeto=path, esperada=iface, detalhes=interfaces(xml))
            if len(self.catalogo) >= 64:
                self.catalogo.clear()
            self.catalogo.add(alvo)
        except GLib.Error:
            self.log("introspecção indisponível", objeto=path)

    def localizar(self):
        nomes, = self.ler(DB, BUS, DB, "ListNames")
        watchers = [n for n in nomes if n.endswith(".StatusNotifierWatcher")]
        self.alvos = set(watchers)
        for nome in sorted(watchers, key=lambda n: n != WATCH):
            try:
                alvo = (self.db("GetNameOwner", nome), WP, WATCH)
                self.vincular("watcher", alvo)
                registros = self.propriedade(alvo, "RegisteredStatusNotifierItems")
                break
            except GLib.Error:
                continue
        else:
            self.vincular("watcher", None)
            return [], "watcher indisponível"
        candidatos = set()
        for registro in registros:
            nome, _, caminho = registro.partition("/")
            try:
                dono = self.db("GetNameOwner", nome)
                pid = self.db("GetConnectionUnixProcessID", dono)
                if processo(pid):
                    self.alvos.update([nome, dono])
                    candidatos.add((dono, "/" + caminho if caminho else "/StatusNotifierItem", ITEM))
            except GLib.Error:
                continue
        return sorted(candidatos), "item ausente" if not candidatos else "vários itens Fluxer"
