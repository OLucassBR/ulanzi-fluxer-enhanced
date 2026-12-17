"""Controlador serial para uso no thread dono do contexto GLib."""
from dataclasses import dataclass
from time import monotonic

from gi.repository import Gio, GLib

from .estados import inventario
from .validacao import Alvo, conferir, resolver


@dataclass
class Pedido:
    numero: int
    comando: str
    alvo: Alvo
    antes: dict
    origem: tuple
    revisao: int
    inicio: float
    sinal: float | None = None
    retorno: bool = False
    efeito: bool = False
    timer: int = 0


class Controle:
    def __init__(self, monitor, log, timeout_ms=2000):
        self.mon = monitor
        self.log = log
        self.timeout = timeout_ms
        self.numero = 0
        self.atual = None
        self.bloqueado = False
        self.ao_estado = lambda: None
        self.ao_fim = lambda resultado: None
        self.ao_perder = lambda: None
        monitor.ao_ler = self.lido
        monitor.ao_sinal = self.sinal
        monitor.ao_perder = self.perda

    def origem(self):
        return self.mon.geracao, self.mon.item, self.mon.menu

    def retrato(self):
        return self.origem(), self.mon.revisao, self.mon.ultimo

    def perda(self):
        if self.atual:
            self.finalizar("interrompido", "Proprietário ou menu alterado")
        self.ao_perder()

    def consultar(self):
        if self.atual:
            return
        self.mon.recarregar()
        if self.mon.revisao is not None:
            self.bloqueado = False

    def enviar(self, comando):
        """Não enfileira. Retorna False se a solicitação não foi admitida."""
        if self.atual or self.bloqueado:
            self.log("recusado", comando=comando, motivo="Em curso ou aguardando consulta manual")
            return False
        self.numero += 1
        numero = self.numero
        m = self.mon
        anterior = self.retrato()
        # Assinaturas instaladas em iniciar(). Reler inclusive a identidade do processo.
        m.recarregar()
        try:
            if not m.menu or not m.raiz or m.revisao is None or not m.assinaturas.get("menu"):
                raise ValueError("Menu indisponível")
            if anterior != self.retrato():
                raise ValueError("Origem, revisão ou estado mudou antes do envio")
            alvo = resolver(m.ultimo, comando)
            if alvo.ident is None:
                self.resultado(numero, comando, "já atendido", "Estado observado, sem envio")
                return True
            itens = [x for x in inventario(m.raiz) if x["id"] == alvo.ident]
            if (len(itens) != 1 or itens[0]["nome"] != alvo.acao or itens[0]["submenu"]
                    or not itens[0]["visível"] or not itens[0]["habilitado"]):
                raise ValueError("Identificador ambíguo ou item indisponível")
            if m.bus.is_closed():
                raise ValueError("Barramento fechado")
        except ValueError as erro:
            self.resultado(numero, comando, "cancelado", str(erro))
            return False
        params = GLib.Variant("(isvu)", (alvo.ident, "clicked", GLib.Variant("i", 0), 0))
        p = Pedido(numero, comando, alvo, m.ultimo, self.origem(), m.revisao, monotonic())
        self.atual = p
        p.timer = GLib.timeout_add(self.timeout, self.expirar, p)
        try:
            m.bus.call(*m.menu, "Event", params, GLib.VariantType.new("()"),
                       Gio.DBusCallFlags.NO_AUTO_START, self.timeout, None, self.resposta, p)
        except (GLib.Error, TypeError, ValueError) as erro:
            self.finalizar("erro", type(erro).__name__)
            return False
        self.log("enviado", pedido=numero, comando=comando, ação=alvo.acao, item=alvo.ident,
                 dono=m.menu[0], revisão=p.revisao)
        return True

    def resposta(self, bus, res, p):
        try:
            bus.call_finish(res)
        except GLib.Error as erro:
            if self.atual is p:
                remoto = Gio.DBusError.get_remote_error(erro)
                prazo = erro.matches(Gio.io_error_quark(), Gio.IOErrorEnum.TIMED_OUT)
                self.finalizar("timeout" if prazo else "erro", remoto or "Erro no transporte D-Bus")
            return
        if self.atual is p:
            p.retorno = True
            self.log("retorno", pedido=p.numero, ms_transporte=round((monotonic()-p.inicio)*1000, 3))
            self.confirmar(p)

    def sinal(self, nome):
        p = self.atual
        if p and p.sinal is None:
            p.sinal = monotonic()
            self.log("primeiro sinal", pedido=p.numero, nome=nome,
                     ms_sinal=round((p.sinal-p.inicio)*1000, 3))

    def lido(self):
        p = self.atual
        m = self.mon
        if p:
            if m.revisao is None or self.origem() != p.origem:
                self.finalizar("interrompido", "Fonte indisponível ou substituída")
            elif p.sinal is not None and (m.revisao != p.revisao or m.ultimo != p.antes):
                if conferir(p.alvo, p.antes, m.ultimo):
                    p.efeito = True
                    self.confirmar(p)
                else:
                    self.finalizar("divergência", "A nova leitura não confirma o alvo")
        self.ao_estado()

    def confirmar(self, p):
        if (monotonic()-p.inicio)*1000 >= self.timeout:
            self.finalizar("timeout", "Confirmação fora do prazo")
        elif p.efeito and p.retorno:
            self.finalizar("confirmado", "Retorno e leitura após sinal")

    def expirar(self, p):
        if self.atual is p:
            p.timer = 0
            self.finalizar("timeout", "Sem confirmação no prazo")
            self.mon.rever()  # Apenas diagnóstico. Não reenvia nem conta como sucesso.
        return GLib.SOURCE_REMOVE

    def finalizar(self, resultado, motivo):
        p = self.atual
        if p is None:
            return
        if p.timer:
            GLib.source_remove(p.timer)
        self.atual = None
        self.bloqueado = resultado != "confirmado"
        self.resultado(p.numero, p.comando, resultado, motivo, round((monotonic()-p.inicio)*1000, 3))

    def resultado(self, numero, comando, resultado, motivo, tempo=None):
        self.log("resultado", pedido=numero, comando=comando, resultado=resultado,
                 motivo=motivo, ms_total=tempo)
        self.ao_fim(resultado)
