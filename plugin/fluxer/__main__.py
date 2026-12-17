"""Cliente SDK 2 de loopback, sem servidor próprio."""
import argparse
import json
import os
import signal
import sys
import gi
gi.require_version("Soup","3.0")
from gi.repository import GLib, Gio, Soup
try:
    from gi.repository import GLibUnix
    signal_add=GLibUnix.signal_add
except ImportError:
    signal_add=GLib.unix_signal_add
from .runtime import Runtime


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
        for sig in (signal.SIGINT,signal.SIGTERM):
            signal_add(GLib.PRIORITY_DEFAULT,sig,self.loop.quit)
        self.connect()
        try:
            self.loop.run()
        finally:
            if self.app:
                self.app.close()


def main():
    if os.getuid()==0:
        sys.exit("Inicie pelo Taurilanzi como usuário comum.")
    parser=argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("-port",required=True,type=int)
    parser.add_argument("-pluginUUID",required=True)
    parser.add_argument("-registerEvent",choices=["registerPlugin"],required=True)
    parser.add_argument("-info")
    args=parser.parse_args()
    if not 0<args.port<65536:
        parser.error("Porta inválida")
    os.umask(0o077)
    Host(args).run()


if __name__=="__main__":
    main()
