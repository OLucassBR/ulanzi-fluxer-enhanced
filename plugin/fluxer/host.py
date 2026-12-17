"""Cliente SDK 2 de loopback, sem servidor próprio."""
import json
import signal
import sys
import gi
gi.require_version("Soup","3.0")
from gi.repository import GLib, Gio, Soup
from .runtime import Runtime


def signal_watch():
    # Unix APIs moved between introspection namespaces across GLib releases.
    try:
        gi.require_version("GLibUnix","2.0")
        from gi.repository import GLibUnix
    except (ValueError, ImportError):
        GLibUnix=None
    for module,prefix in ((GLibUnix,""),(GLib,"unix_")):
        for suffix in ("signal_add","signal_add_full"):
            bind=getattr(module,prefix+suffix,None)
            if callable(bind):
                return bind
    raise ImportError("GLib sem suporte para sinais Unix")


class Host:
    def __init__(self,args):
        self.args=args
        self.session=Soup.Session(timeout=5)
        self.session.set_proxy_resolver(Gio.SimpleProxyResolver.new(None,None))
        self.ws=self.app=None
        self.attempt=0
        self.loop=GLib.MainLoop()

    def send(self,msg):
        if self.ws and self.ws.get_state()==Soup.WebsocketState.OPEN:
            self.ws.send_text(json.dumps(msg,ensure_ascii=False,separators=(",",":")))

    def connect(self):
        req=Soup.Message.new("GET",f"ws://127.0.0.1:{self.args.port}/")
        self.session.websocket_connect_async(req,None,None,GLib.PRIORITY_DEFAULT,None,self.ready)
        return False

    def ready(self,session,result):
        try:
            self.ws=session.websocket_connect_finish(result)
        except GLib.Error:
            self.disconnected(None)
            return
        self.attempt=0
        self.ws.set_max_incoming_payload_size(2*1024*1024)
        self.ws.connect("message",self.receive)
        self.ws.connect("closed",self.disconnected)
        self.app=Runtime(self.send)
        self.send(dict(event="registerPlugin",uuid=self.args.pluginUUID))
        self.app.start()

    def receive(self,ws,kind,raw):
        if ws!=self.ws or kind!=Soup.WebsocketDataType.TEXT:
            return
        try:
            msg=json.loads(raw.get_data())
            if isinstance(msg,dict):
                if msg.get("event")=="deviceDidConnect" and self.app.mon and not self.app.c.atual:
                    self.app.mon.recarregar()
                self.app.panel.event(msg)
        except (ValueError,TypeError,KeyError,RecursionError,GLib.Error):
            print("Fluxer Enhanced • evento rejeitado",file=sys.stderr)

    def disconnected(self,ws):
        if ws!=self.ws:
            return
        if self.app:
            self.app.close()
        self.app=self.ws=None
        self.attempt+=1
        if self.attempt>4:
            self.loop.quit()
        else:
            GLib.timeout_add(250*2**(self.attempt-1),self.connect)

    def run(self):
        signal_add=signal_watch()
        for sig in (signal.SIGINT,signal.SIGTERM):
            signal_add(GLib.PRIORITY_DEFAULT,sig,self.loop.quit)
        self.connect()
        try:
            self.loop.run()
        finally:
            if self.app:
                self.app.close()
