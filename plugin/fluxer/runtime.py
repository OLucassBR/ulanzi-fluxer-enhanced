"""Um controlador por processo. Reinicialização descarta a geração anterior."""
import time

from gi.repository import Gio, GLib
from fluxer_local.eventos import Monitor
from fluxer_local.comandos import Controle
from fluxer_local.validacao import CONECTADO
from .panel import Panel
from .themes import Library


class Runtime:
    def __init__(self, send):
        self.panel=Panel(send,self.press,Library())
        self.c=self.mon=self.bus=self.system=None
        self.retry=self.pending=self.resume_id=self.wait=0
        self.halted=False
        self.cooldown=0
        self.override=None
        self.previous_owner=None
        self.detail="Conectando ao barramento"
        self.closing=False

    def start(self):
        try:
            self.system=Gio.bus_get_sync(Gio.BusType.SYSTEM,None)
            self.resume_id=self.system.signal_subscribe(
                "org.freedesktop.login1","org.freedesktop.login1.Manager","PrepareForSleep",
                "/org/freedesktop/login1",None,Gio.DBusSignalFlags.NONE,self.sleep)
        except GLib.Error:
            pass
        self.connect()

    def connect(self):
        self.retry=0
        if self.closing or self.halted:
            return False
        try:
            self.bus=Gio.bus_get_sync(Gio.BusType.SESSION,None)
            if self.bus.is_closed():
                self.lost()
                return False
            self.bus.set_exit_on_close(False)
            self.closed_id=self.bus.connect("closed",self.lost)
            self.mon=Monitor(self.bus, self.log)
            self.c=Controle(self.mon,self.log)
            self.c.ao_estado=self.refresh
            self.c.ao_fim=self.finished
            self.c.ao_perder=self.invalidate
            self.wait=0
            self.detail="Barramento conectado"
            self.mon.iniciar()
        except GLib.Error:
            self.lost()
        return False

    def detach(self):
        if self.retry:
            GLib.source_remove(self.retry)
            self.retry=0
        if self.pending:
            GLib.source_remove(self.pending)
            self.pending=0
        if self.c:
            self.c.ao_fim=lambda *_: None
            self.c.finalizar("interrompido","Fonte encerrada")
        if self.mon:
            self.mon.fechar()
        if self.bus and getattr(self,"closed_id",0):
            self.bus.disconnect(self.closed_id)
            self.closed_id=0
        self.mon=self.c=self.bus=None
        self.override=None

    def lost(self,*args):
        self.detach()
        self.panel.update({},None,"Barramento indisponível")
        if not self.closing and not self.halted:
            self.wait=min(30,max(1,2*self.wait))
            self.retry=GLib.timeout_add_seconds(self.wait,self.connect)

    def sleep(self,bus,sender,path,iface,name,params):
        self.halted=params.unpack()[0]
        self.detach()
        self.panel.invalidate()
        self.panel.update({},None,"Aguardando retomada")
        if not self.halted:
            self.cooldown=time.monotonic()+.7
            self.connect()

    def invalidate(self):
        self.override=None
        self.detail="Aguardando nova leitura"
        self.panel.update({},None,self.detail)

    def log(self,kind,**d):
        if kind=="resultado":
            self.detail=d["motivo"]
        elif kind=="enviado":
            self.detail="Aguardando confirmação"
        elif kind=="falha de leitura":
            self.detail="Falha ao ler o menu"
        elif kind=="estado" and d.get("fonte")=="menu lido" and self.detail=="Aguardando nova leitura":
            self.detail="Menu redescoberto"

    def refresh(self):
        if not self.mon:
            return
        info=self.mon.ultimo or {}
        if self.mon.revisao is None or info.get("chamada")!=CONECTADO:
            self.override=None
        if self.mon.menu and self.mon.revisao is not None and self.mon.menu[0]!=self.previous_owner:
            self.previous_owner=self.mon.menu[0]
            self.c.bloqueado=False
            self.override=None
            self.detail="Menu conectado"
        self.panel.update(info,self.override,self.detail+" · "+info.get("fonte","aguardando"),self.c.origem())

    def delayed(self):
        self.pending=0
        if self.c and self.c.atual:
            self.override="pending"
            self.refresh()
        return False

    def finished(self,result):
        if self.pending:
            GLib.source_remove(self.pending)
            self.pending=0
        ok=result in ("confirmado","já atendido")
        self.override=None if ok else "error"
        if self.c and self.c.bloqueado:
            self.detail="Sem confirmação. Próximo toque apenas reconfirma."
        self.refresh()

    def press(self,cmd):
        if self.halted or not self.c or self.c.atual or time.monotonic()<self.cooldown:
            return
        if self.c.bloqueado or self.override=="error":
            self.override=None
            self.detail="Revalidando sem enviar comando"
            self.c.consultar()
            return
        if self.mon.pendente or (self.mon.ultimo or {}).get("chamada")!=CONECTADO:
            self.c.consultar()
            return
        if self.c.enviar(cmd) and self.c.atual:
            # Evita um piscar intermediário em cada confirmação normal (~55 ms).
            self.pending=GLib.timeout_add(120,self.delayed)

    def close(self):
        self.closing=True
        self.detach()
        if self.resume_id:
            self.system.signal_unsubscribe(self.resume_id)
            self.resume_id=0
        self.panel.stop()
