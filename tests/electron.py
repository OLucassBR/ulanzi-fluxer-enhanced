"""Electron simulado para testes locais, sem conexões externas."""
import time
from fluxer_local import descoberta as m
V = m.GLib.Variant


def node(i, label="", children=(), **props):
    props["label"] = label
    return V("(ia{sv}av)", (i, {k: V({str: "s", bool: "b", int: "i"}[type(v)], v)
                                for k, v in props.items()}, list(children)))


def layout(voz=(), base=40, ativo=0):
    status = [node(base+10+i, label, **{"toggle-type": "radio", "toggle-state": int(i == ativo)})
              for i, label in enumerate(["Online", "Inativo", "Não perturbe", "Invisível"])]
    filhos = [node(base, "Ocultar Fluxer"), node(base+1, "Abrir configurações"),
              node(base+2, "Status", status)]
    filhos.extend(node(base+i+3, nome) for i, nome in enumerate(voz))
    return V("(u(ia{sv}av))", (5, (0, {}, filhos)))


class Bus:
    def __init__(self):
        self.calls = []
        self.subs = {}
        self.n = 0
        self.owner = ":1.82"
        self.path = "/custom"
        self.layout = layout()
        self.items = ["org.example.Other/Item", "org.example.Tray/TrayItem"]

    def signal_subscribe(self, sender, iface, signal, path, arg, flags, cb, group):
        self.n += 1
        self.subs[self.n] = (sender, iface, signal, path, cb, group)
        return self.n

    def signal_unsubscribe(self, i):
        del self.subs[i]

    def emit(self, nome, params=None):
        for sender, iface, signal, path, cb, g in list(self.subs.values()):
            if signal == nome:
                cb(self, sender, path, iface, signal, params, g)
                return
        raise AssertionError(nome)

    def call_sync(self, dest, path, iface, method, params, reply, flags, timeout, cancellable):
        self.calls.append((dest, path, method))
        assert flags == m.Gio.DBusCallFlags.NO_AUTO_START
        args = params.unpack() if params else ()
        if method == "ListNames":
            return V("(as)", ([m.WATCH],))
        if method == "GetNameOwner":
            return V("(s)", ({m.WATCH: ":1.4", "org.example.Other": ":1.5"}.get(args[0], self.owner),))
        if method == "GetConnectionUnixProcessID":
            return V("(u)", (201 if args[0] == self.owner else 301,))
        if method == "Introspect":
            return V("(s)", ('<node><interface name="com.canonical.dbusmenu">'
                              '<method name="Event"><arg type="i" direction="in"/>'
                              '</method></interface></node>',))
        if method == "Get":
            return V("(v)", (V("as", self.items) if args[0] == m.WATCH else V("o", self.path),))
        if method == "GetLayout":
            assert args == (0, -1, m.CAMPOS)
            return self.layout
        raise AssertionError(method)



GLib=m.GLib

def aguardar(pred, prazo=4):
    inicio = time.monotonic()
    while not pred():
        if time.monotonic()-inicio > prazo:
            raise AssertionError("tempo excedido no barramento simulado")
        GLib.MainContext.default().iteration(False)
        time.sleep(.001)


class Electron(Bus):
    def __init__(self):
        super().__init__()
        self.mic = self.deaf = self.anterior = False
        self.canal = "Canal privado 123"
        self.presenca = 0
        self.envios = []
        self.rev = 0
        self.modo = "normal"
        self.recriar()

    def recriar(self):
        self.rev += 1
        self.base = 50*self.rev
        itens = (["Unmute microphone" if self.mic else "Mute microphone",
                  "Undeafen" if self.deaf else "Deafen",
                  "Disconnect from "+self.canal] if self.canal else [])
        tree = layout(itens, self.base, self.presenca).get_child_value(1)
        self.layout = GLib.Variant.new_tuple(V("u", self.rev), tree)

    def is_closed(self):
        return False

    def call(self, owner, path, iface, method, params, reply, flags, timeout, cancel, cb, user):
        assert owner == self.owner and path == self.path and iface == m.MENU and method == "Event"
        assert params.get_type_string() == "(isvu)"
        ident, event, data, timestamp = params.unpack()
        assert (event, data, timestamp) == ("clicked", 0, 0)
        assert flags == m.Gio.DBusCallFlags.NO_AUTO_START
        self.envios.append((ident, user.numero))
        item = ident-self.base
        if self.modo == "silêncio":
            return
        if self.modo != "atrasado":
            GLib.idle_add(cb, self, None, user)
        if self.modo in ("sem sinal", "erro"):
            return
        if self.modo == "divergência":
            self.canal = "outro canal"
        elif item == 3:
            self.mic = not self.mic
            if not self.mic:
                self.deaf = False  # Fase 2: desmutar reativa também a audição.
        elif item == 4:
            if not self.deaf:
                self.anterior = self.mic
                self.mic = True
            else:
                self.mic = self.anterior
            self.deaf = not self.deaf
        else:
            raise AssertionError("item indevido")
        self.recriar()
        GLib.idle_add(self.emit, "LayoutUpdated")
        if self.modo == "atrasado":
            GLib.timeout_add(55, cb, self, None, user)

    def call_finish(self, res):
        if self.modo == "erro":
            raise GLib.Error.new_literal(m.Gio.io_error_quark(), "Falha", m.Gio.IOErrorEnum.FAILED)
        return V("()", ())
