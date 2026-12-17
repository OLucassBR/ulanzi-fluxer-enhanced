"""Observação passiva por sinais. Nunca emite operações de controle."""
import collections
import time

from gi.repository import Gio, GLib

from .descoberta import Descoberta, DB, BUS, MENU, PROP, CAMPOS, aplicativo
from .estados import INCERTO, interpretar, vazio


class Monitor(Descoberta):
    def __init__(self, bus, log):
        self.bus, self.log = bus, log
        self.watcher = self.item = self.menu = None
        self.alvos = set()
        self.assinaturas = {}
        self.sinais = collections.Counter()
        self.leituras = self.pendente = self.tentativas = 0
        self.ultimo = self.primeiro_sinal = None
        self.descobrir = self.reler_menu = True
        self.catalogo = set()
        self.revisao = self.raiz = None
        self.geracao = 0
        self.ao_ler = lambda: None
        self.ao_perder = lambda: None
        self.ao_sinal = lambda nome: None
        self.fechado = False
        self.atrasada = 0

    def assinar(self, grupo, dono, caminho, interface, nomes):
        for nome in nomes:
            ident = self.bus.signal_subscribe(dono, interface, nome, caminho, None,
                        Gio.DBusSignalFlags.NONE, self.sinal, grupo)
            self.assinaturas.setdefault(grupo, []).append(ident)

    def remover(self, grupo):
        for ident in self.assinaturas.pop(grupo, []):
            self.bus.signal_unsubscribe(ident)

    def vincular(self, grupo, alvo):
        if getattr(self, grupo) == alvo:
            return
        self.geracao += 1
        self.remover(grupo)
        setattr(self, grupo, alvo)
        if not alvo:
            return
        dono, caminho, interface = alvo
        nomes = {"watcher": ["StatusNotifierItemRegistered", "StatusNotifierItemUnregistered"],
                 "item": ["NewMenu", "NewStatus", "NewTitle"],
                 "menu": ["LayoutUpdated", "ItemsPropertiesUpdated"]}[grupo]
        self.assinar(grupo, dono, caminho, interface, nomes)
        self.assinar(grupo, dono, caminho, PROP, ["PropertiesChanged"])
        self.catalogar(alvo)

    def atualizar(self):
        if self.descobrir:
            self.reler_menu = True
            candidatos, motivo = self.localizar()
            alvo = candidatos[0] if len(candidatos) == 1 else None
            if alvo != self.item:
                self.vincular("menu", None)
            self.vincular("item", alvo)
            if not alvo:
                self.estado(vazio(), aplicativo(), motivo)
                return
            self.descobrir = False
        if not self.menu or self.reler_menu:
            self.reler_menu = False
            caminho = self.propriedade(self.item, "Menu")
            if not caminho or caminho == "/":
                self.vincular("menu", None)
                self.estado(vazio(), "aberto", "menu indisponível")
                return
            self.vincular("menu", (self.item[0], caminho, MENU))
        dono, caminho, iface = self.menu
        revisao, raiz = self.ler(dono, caminho, iface, "GetLayout", "(iias)", 0, -1, CAMPOS)
        self.raiz = raiz
        self.estado(interpretar(raiz), "aberto", "menu lido", revisao)

    def estado(self, dados, app, motivo, revisao=None):
        self.revisao = revisao
        if revisao is None:
            self.raiz = None
        dados.update(aplicativo=app, fonte=motivo)
        if dados != self.ultimo or self.primeiro_sinal is not None:
            atraso = None if self.primeiro_sinal is None else round(
                (time.monotonic()-self.primeiro_sinal)*1000, 2)
            self.log("estado", **dados, revisão=revisao, sinal_até_leitura_ms=atraso,
                     mudança=dados != self.ultimo)
        self.ultimo = dados
        self.ao_ler()

    def executar(self):
        self.pendente = 0
        try:
            self.atualizar()
            self.tentativas = 0
        except (GLib.Error, TypeError, ValueError, IndexError, AttributeError) as erro:
            self.log("falha de leitura", tipo=type(erro).__name__,
                     erro=Gio.DBusError.get_remote_error(erro) if isinstance(erro, GLib.Error) else None)
            self.estado(vazio(INCERTO), aplicativo(), "leitura indisponível")
            self.descobrir = self.reler_menu = True
            if self.tentativas < 3:
                self.pendente = GLib.timeout_add(250 * 4**self.tentativas, self.executar)
                self.tentativas += 1
        self.primeiro_sinal = None
        return GLib.SOURCE_REMOVE

    def agendar(self, espera=25):
        if not self.pendente:
            self.pendente = GLib.timeout_add(espera, self.executar)

    def sinal(self, bus, sender, path, iface, nome, params, grupo):
        if grupo == "bus":
            servico, antigo, novo = params.unpack()
            if servico not in self.alvos and not servico.endswith(".StatusNotifierWatcher"):
                return
        elif getattr(self, grupo) is None or (sender, path) != getattr(self, grupo)[:2]:
            return
        if self.fechado:
            return
        if grupo == "bus" or nome == "NewMenu":
            self.geracao += 1
            self.ao_perder()
        if grupo == "menu":
            self.ao_sinal(nome)
        if self.primeiro_sinal is None:
            self.primeiro_sinal = time.monotonic()
        self.sinais[nome] += 1
        self.log("sinal", origem=grupo, nome=nome)
        if grupo in ("watcher", "bus"):
            self.descobrir = True
            self.reler_menu = True
        if grupo == "item":
            self.reler_menu = True
        self.agendar()
        if nome == "StatusNotifierItemUnregistered" or (grupo == "bus" and antigo and not novo):
            # Na saída o processo pode sobreviver ao ícone por alguns instantes.
            if self.atrasada:
                GLib.source_remove(self.atrasada)
            self.atrasada = GLib.timeout_add(1500, self._tardia)

    def _tardia(self):
        self.atrasada = 0
        return self.rever()

    def fechar(self):
        self.fechado = True
        for grupo in list(self.assinaturas):
            self.remover(grupo)
        for ident in (self.pendente, self.atrasada):
            if ident:
                GLib.source_remove(ident)
        self.pendente = self.atrasada = 0

    def recarregar(self):
        if self.pendente:
            GLib.source_remove(self.pendente)
        self.descobrir = self.reler_menu = True
        self.executar()

    def rever(self):
        self.descobrir = self.reler_menu = True
        self.agendar()
        return GLib.SOURCE_REMOVE

    def iniciar(self):
        self.reler_menu = True
        self.assinar("bus", DB, BUS, DB, ["NameOwnerChanged"])
        self.executar()
