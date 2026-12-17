#!/usr/bin/python3 -B
"""Teste temporário do Inspector com o Panel real e transporte em memória."""
import json
import re
import sys
import tempfile
import time
from pathlib import Path
import gi

ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"plugin"
sys.path.insert(0,str(P))
from fluxer.panel import Panel
from fluxer.themes import Library
from fluxer import ID,ACTIONS,VERSION


def read(path):
    return (ROOT/path).read_text()


class Core:
    def __init__(self):
        gi.require_version("JavaScriptCore","4.1")
        from gi.repository import JavaScriptCore as J
        self.context=J.Context.new()
        ids=re.findall('id="([^"]+)"',read("plugin/inspector.html"))
        self.js("var ids="+json.dumps(ids))
        for path in ("tests/dom.js","plugin/schema.js","plugin/fallback.js","plugin/inspector.js"):
            self.js(read(path))

    def js(self,code):
        result=self.context.evaluate(code,-1)
        error=self.context.get_exception()
        if error:
            raise RuntimeError(error.report())
        return result.to_string()

    def wait(self):
        self.js("flush()")


class Browser:
    def __init__(self):
        gi.require_foreign("cairo")
        gi.require_version("Gtk","3.0")
        gi.require_version("WebKit2","4.1")
        from gi.repository import WebKit2 as Web, Gtk, GLib
        print("WebKitGTK",Web.get_major_version(),Web.get_minor_version(),Web.get_micro_version())
        if not Gtk.init_check()[0]:
            sys.exit("Sem acesso ao display. Execute no Konsole da sessão gráfica.")
        self.context=GLib.MainContext.default()
        self.window=Gtk.Window(title="Validação local do Inspector")
        self.window.set_default_size(420,840)
        self.view=Web.WebView.new_with_context(Web.WebContext.new_ephemeral())
        self.window.add(self.view)
        self.window.show_all()
        self.view.load_uri((P/"inspector.html").as_uri())
        self.spin(lambda:not self.view.is_loading())
        self.wait()

    def spin(self,condition):
        limit=time.monotonic()+12
        while not condition():
            if time.monotonic()>limit:
                raise TimeoutError("Sem resposta do WebKitGTK")
            self.context.iteration(False)
            time.sleep(.004)

    def wait(self):
        until=time.monotonic()+.28
        self.spin(lambda:time.monotonic()>=until)

    def js(self,code):
        box=[]
        self.view.evaluate_javascript(code,-1,None,None,None,lambda view,res:box.append(res))
        self.spin(lambda:box)
        return self.view.evaluate_javascript_finish(box[0]).to_string()

    def capture(self):
        from gi.repository import WebKit2 as Web
        box=[]
        self.view.get_snapshot(Web.SnapshotRegion.FULL_DOCUMENT,Web.SnapshotOptions.NONE,None,
                               lambda view,res:box.append(res))
        self.spin(lambda:box)
        dest=ROOT/"demos"/f"webkitgtk-{VERSION}.png"
        dest.parent.mkdir(exist_ok=True)
        self.view.get_snapshot_finish(box[0]).write_to_png(str(dest))
        print("Captura",dest)


def verify(engine,folder):
    js=engine.js
    engine.wait()
    js(read("tests/bridge.js")+"\ntrue;")
    def state():
        s=json.loads(js("snapshot()"))
        assert s["ready"] and s["states"]>=7 and s["themes"]>=11 and not s["error"],s
        return s
    assert state()["local"]
    if isinstance(engine,Browser):
        assert js('Array.from(field("local").getContext("2d").getImageData(0,0,196,196).data).some((x,i)=>i%4===1&&x>150)')=="true"
        assert js('document.documentElement.scrollWidth<=window.innerWidth')=="true"
    print("Inicialização sem host OK")
    messages=[]
    calls=[]
    panel=Panel(messages.append,calls.append,Library(Path(folder)))
    storage={"mic":{"extra":42},"deaf":{}}
    writes=[]
    def pump():
        for _ in range(6):
            engine.wait()
            out=json.loads(js("JSON.stringify(outbox.splice(0))"))
            if not out:
                return
            for m in out:
                if m["event"]=="registerPropertyInspector":
                    continue
                key=m["context"]
                if m["event"]=="setSettings":
                    writes.append(key)
                    storage[key]=m["payload"]
                if m["event"] in ("getSettings","setSettings"):
                    m=dict(m,event="didReceiveSettings",payload=dict(settings=storage[key]))
                    js("deliver("+json.dumps(m)+")")
                assert m["event"] in ("didReceiveSettings","sendToPlugin")
                panel.event(m)
                for response in messages:
                    if response["event"]=="sendToPropertyInspector":
                        js("deliver("+json.dumps(response)+")")
                messages.clear()
        raise RuntimeError("Ciclo de mensagens")
    def start(key):
        panel.event(dict(event="willAppear",action=ID+"."+key,context=key,payload=dict(settings=storage[key])))
        js("start("+json.dumps(key)+","+json.dumps(storage[key])+")")
        pump()
    start("mic")
    assert state()["width"]==196 and not state()["local"],state()
    if isinstance(engine,Browser):
        engine.capture()
    js('change("state","micOff");change("theme","Solid")')
    pump()
    assert not writes
    js('field("cancel").click();change("size","wide");change("v-iconSize","120")')
    pump()
    assert state()["width"]==452 and storage["mic"]["extra"]==42
    assert storage["mic"]["fluxer020"]["visual"]["states"]=={"micOff":{"iconSize":120}}
    js('field("advanced").click();change("v-opacity","70");field("basic").click()')
    pump()
    start("deaf")
    assert state()["size"]=="square" and state()["title"]=="Ensurdecimento"
    start("mic")
    js('change("state","micOff")')
    pump()
    assert state()["size"]=="wide" and int(state()["icon"])==120
    assert not calls and writes==["mic"]*3
    for key,title in list(ACTIONS.items())[2:]:
        storage[key]={}
        start(key)
        assert state()["title"]==title and state()["width"]==196 and not state()["local"],state()
        js('change("size","wide");field("advanced").click()')
        pump()
        assert state()["width"]==452 and not state()["local"],state()
        js('field("basic").click()')
        print(title,"OK")
    assert not calls
    panel.stop()
    print(state()["log"])
    print("OK · PNG dos dois formatos, edição, troca de ação e reabertura. Nenhum comando de voz.")


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        verify(Core() if "--core" in sys.argv else Browser(),tmp)
