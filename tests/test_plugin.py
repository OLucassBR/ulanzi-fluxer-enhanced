from pathlib import Path
import sys,json,base64,tempfile,io,os,subprocess,zipfile,unittest
from types import SimpleNamespace
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'plugin'),str(ROOT/'scripts')]
from fluxer import ID, VERSION, themes as t, render
from fluxer.panel import Panel,source
from fluxer.runtime import Runtime
from fluxer.images import decode
from fluxer.__main__ import Host, Soup, GLib, Gio
from fluxer_local.validacao import CONECTADO
from fluxer_local import descoberta, eventos
from electron import Electron, aguardar
from PIL import Image
import gi
try:
    gi.require_version('GioUnix','2.0')
    from gi.repository import GioUnix
    Incoming,Outgoing=GioUnix.InputStream,GioUnix.OutputStream
except (ValueError,ImportError):
    Incoming,Outgoing=Gio.UnixInputStream,Gio.UnixOutputStream

LIVE=dict(chamada=CONECTADO,microfone="ativo",ensurdecimento="inativo",fonte="menu lido",aplicativo="aberto")


def msg(ctx="a",event="willAppear",action="mic",**p):
    return dict(event=event,context=ctx,action=ID+"."+action,device="D200",payload=p)


def png(uri):
    return Image.open(io.BytesIO(base64.b64decode(uri.split(",")[1])))


def svg(body):
    return "data:image/svg+xml;base64,"+base64.b64encode(body.encode()).decode()


class Base(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)
        self.lib=t.Library(self.path)
        self.sent=[]
        self.commands=[]
        self.panel=Panel(self.sent.append,self.commands.append,self.lib)

    def pi(self,command,**params):
        self.panel.event(msg(event="sendToPlugin",command=command,**params))
        return self.sent[-1]["payload"]


class Visual(Base):
    def test_all_states(self):
        for theme in self.lib.names:
            for state in t.LABELS:
                s=t.style(self.lib.get(theme),t.visual({}),state)
                for size,w in (("square",196),("wide",452)):
                    im=png(render.frame("deaf" if "audio" in state else "mic",size,s))
                    self.assertEqual(im.size,(w,196))
                    self.assertTrue(im.getbbox())
        self.assertLessEqual(render.cached.cache_info().currsize,24)

    def test_status(self):
        self.assertEqual(source("mic",LIVE),"micOn")
        self.assertEqual(source("mic",LIVE|dict(microfone="silenciado")),"micOff")
        self.assertEqual(source("deaf",LIVE),"audioOn")
        self.assertEqual(source("deaf",LIVE|dict(ensurdecimento="ativo")),"audioOff")
        self.assertEqual(source("mic",dict(chamada="desconectado (inferido)")),"idle")
        self.assertEqual(source("mic",dict(fonte="item ausente",aplicativo="fechado (inferido)")),"closed")
        self.assertEqual(source("mic",{}),"offline")
        self.assertEqual(source("mic",dict(fonte="leitura indisponível")),"error")

    def test_alpha(self):
        st=t.style(self.lib.get(""),t.visual({}),"micOn")
        style=dict(st,background="transparent",showBorder=False,showDot=False,showText=False,
                   showTag=False,showIcon=False,showHalo=False)
        self.assertFalse(png(render.frame("mic","square",style)).getbbox())

    def test_arquivos(self):
        good=svg('<svg viewBox="0 0 16 16"><path d="M1 2h12v10H1Z" fill="#ffc"/></svg>')
        self.assertEqual(decode(good).get_width(),904)
        p="data:image/png;base64,"+base64.b64encode((ROOT/'plugin/icon.png').read_bytes()).decode()
        self.assertEqual(decode(p).get_height(),196)
        st=t.style(t.visual(dict(common=dict(image=good,icon="custom",background="image",photo=p,
                     x=3,rotation=22,opacity=75))),t.visual({}),"micOn")
        self.assertTrue(png(render.frame("mic","wide",st)).getbbox())
        for invalido in [svg('<svg><script/></svg>'),svg('<svg><image href="file:///etc/passwd"/></svg>'),
            svg('<svg viewBox="0 0 1 1"><rect fill="url(test)"/></svg>'),
            svg('<!DOCTYPE svg><svg/>'),svg('<svg width="1" height="1" onload="a"/>'),
            "data:image/png;base64,"+"A"*175001,"data:image/png;base64,AA==","/tmp/test.png"]:
            with self.assertRaises(Exception):
                t.visual({"common":{"image":invalido}})

    def test_bad_theme(self):
        for invalido in (dict(common=dict(font="/etc/a")),dict(common=dict(angle=9999)),
                         dict(common=dict(wrong=True)),dict(states=dict(foo={})),dict(common=dict(label="a\n"))):
            with self.assertRaises(ValueError):
                t.visual(invalido)

    def test_heranca(self):
        self.panel.event(msg())
        self.panel.event(msg("b",settings=dict(fluxer={"visual":{"common":{"accent":"#334455"}}})))
        self.panel.event(msg("c",settings=dict(fluxer={"theme":"AMOLED"})))
        self.panel.update(LIVE)
        prev={n:k.image for n,k in self.panel.keys.items()}
        self.pi("global",name="Neon")
        self.assertNotEqual(prev["a"],self.panel.keys["a"].image)
        self.assertNotEqual(prev["b"],self.panel.keys["b"].image)
        self.assertEqual(prev["c"],self.panel.keys["c"].image)
        self.assertEqual(self.panel.appearance(self.panel.keys["b"].config,"micOn")["accent"],"#334455")
        self.assertEqual(t.Library(self.path).default,"Neon")

    def test_roundtrip(self):
        self.panel.event(msg())
        cfg={"theme":"Glass","visual":{"states":{"micOff":{"label":"Em silêncio","tx":13}}}}
        self.pi("save",name="Lago",config=cfg)
        doc=self.pi("export",config=dict(theme="Lago"))["doc"]
        self.assertNotIn(str(ROOT),json.dumps(doc))
        self.pi("import",name="Lago 2",doc=json.loads(json.dumps(doc)))
        lib=t.Library(self.path)
        self.assertEqual(lib.get("Lago"),lib.get("Lago 2"))
        self.assertEqual(lib.get("Lago")["states"]["micOff"]["label"],"Em silêncio")
        self.pi("copy",config=cfg)
        self.assertEqual(self.pi("paste")["visual"],doc["visual"])
        self.assertEqual(self.pi("import",name="Lago",doc=doc)["type"],"error")
        self.assertEqual(self.pi("import",name="Outro",doc={"format":"fluxer-enhanced","version":1,
                         "visual":{"common":{"photo":"/tmp/private"}}})["type"],"error")

    def test_persistencia_host(self):
        cfg={"size":"wide","mode":"off","theme":"Glass","visual":{"states":{"micOn":{"label":"Meu áudio"}}}}
        self.panel.event(msg())
        self.panel.update(LIVE)
        self.panel.event(msg(event="didReceiveSettings",settings={"fluxer":cfg}))
        image=self.panel.keys["a"].image
        self.panel.event(msg(event="willDisappear"))
        self.assertFalse(self.panel.keys)
        self.panel.event(msg(settings=json.loads(json.dumps({"fluxer":cfg}))))
        self.assertEqual(image,self.panel.keys["a"].image)
        self.assertEqual(png(image).size,(452,196))

    def test_isolamento_preview(self):
        self.panel.event(msg())
        self.panel.update(LIVE)
        before=self.panel.keys["a"].image
        live=self.pi("preview",state="live",seq=1,config={})
        self.assertEqual(before,live["image"])
        other=self.pi("preview",state="micOff",seq=2,config={})
        self.assertNotEqual(before,other["image"])
        self.assertEqual(before,self.panel.keys["a"].image)
        self.pi("close")
        self.sent.clear()
        self.panel.update(LIVE|dict(microfone="silenciado"))
        self.assertEqual([x["event"] for x in self.sent],["setImage"])
        self.assertFalse(self.commands)

    def test_dedup(self):
        self.panel.event(msg())
        self.panel.update(LIVE)
        self.sent.clear()
        with patch("fluxer.panel.frame",side_effect=AssertionError("redesenho")):
            self.panel.update(LIVE|{"ações":{"mutar":{"id":1234}}})
        self.assertFalse(self.sent)
        self.panel.event(msg(event="keyDown"))
        self.panel.event(msg(event="keyDown"))
        self.panel.event(msg(event="keyUp"))
        self.panel.event(msg(event="keyDown"))
        self.assertEqual(self.commands,["toggle-mute"])
        self.panel.event(msg(event="willDisappear"))
        self.panel.event(msg(event="keyDown"))
        self.assertFalse(self.panel.keys)

    def test_repeticao_ao_reaparecer(self):
        self.panel.event(msg())
        self.panel.event(msg(event="keyDown"))
        self.panel.event(msg())
        self.panel.last_press=-1
        self.panel.event(msg(event="keyDown"))
        self.assertEqual(self.commands,["toggle-mute"])
        self.panel.event(msg(event="keyUp"))
        self.panel.event(msg(event="keyDown"))
        self.assertEqual(self.commands,["toggle-mute","toggle-mute"])

    def test_usb(self):
        self.panel.event(msg())
        self.sent.clear()
        self.panel.event(msg(event="deviceDidDisconnect"))
        self.panel.event(msg(event="keyDown"))
        self.assertFalse(self.commands)
        self.panel.event(msg(event="deviceDidConnect"))
        self.assertEqual(len(self.sent),1)

    def test_comportamentos(self):
        for a,expected in [("mic",["toggle-mute","mute","unmute"]),("deaf",["toggle-deafen","undeafen","deafen"])]:
            self.commands.clear()
            for mode in ("toggle","off","on"):
                self.panel.event(msg(action=a,settings={"fluxer":{"mode":mode}}))
                self.panel.last_press=-1
                self.panel.event(msg(event="keyDown",action=a))
                self.panel.event(msg(event="keyUp",action=a))
            self.assertEqual(self.commands,expected)


class RuntimeFixture(Base):
    def setUp(self):
        super().setUp()
        env=patch.dict(os.environ,{"XDG_CONFIG_HOME":str(self.path)})
        env.start()
        self.addCleanup(env.stop)
        pid=patch.object(descoberta,"processo",lambda p:p==201)
        pid.start()
        self.addCleanup(pid.stop)
        app=patch.object(eventos,"aplicativo",lambda:"fechado (inferido)")
        app.start()
        self.addCleanup(app.stop)
        self.b=Electron()
        self.b.connect=lambda *_: 1
        self.b.disconnect=lambda *_: None
        self.b.set_exit_on_close=lambda *_: None
        bus=patch.object(Gio,"bus_get_sync",return_value=self.b)
        bus.start()
        self.addCleanup(bus.stop)
        self.runapp=Runtime(self.sent.append)
        self.runapp.connect()
        self.addCleanup(self.runapp.close)
        self.panel=self.runapp.panel
        for ctx,a in [("1","mic"),("2","mic"),("3","deaf")]:
            self.panel.event(msg(ctx,action=a))
        self.sent.clear()

class Integracao(RuntimeFixture):
    def test_multi(self):
        self.runapp.press("toggle-deafen")
        aguardar(lambda:self.runapp.c.atual is None)
        self.assertEqual([m['context'] for m in self.sent],["1","2","3"])
        self.assertEqual(self.sent[0]['payload'],self.sent[1]['payload'])
        self.sent.clear()
        self.runapp.press("toggle-mute")
        aguardar(lambda:self.runapp.c.atual is None)
        self.assertEqual([m['context'] for m in self.sent],["1","2","3"])
        self.assertFalse(self.b.mic or self.b.deaf)
        self.assertEqual(len(self.b.envios),2)

    def test_reconnexion(self):
        self.b.items=[]
        self.b.emit("StatusNotifierItemUnregistered")
        aguardar(lambda:self.runapp.mon.menu is None)
        self.assertEqual(self.panel.real(self.panel.keys["1"]),"closed")
        self.runapp.press("toggle-mute")
        self.assertFalse(self.b.envios)
        self.b.items=["org.example.Tray/Item"]
        self.b.owner=":1.304"
        self.b.emit("StatusNotifierItemRegistered")
        aguardar(lambda:self.runapp.mon.menu is not None)
        self.assertEqual(self.panel.real(self.panel.keys["1"]),"micOn")
        self.assertFalse(self.b.envios)

    def test_suspend(self):
        self.b.modo="silêncio"
        self.runapp.press("toggle-mute")
        self.runapp.sleep(None,None,None,None,None,GLib.Variant("(b)",(True,)))
        self.runapp.sleep(None,None,None,None,None,GLib.Variant("(b)",(False,)))
        self.runapp.press("toggle-mute")
        self.assertEqual(len(self.b.envios),1)
        self.assertIsNone(self.runapp.c.atual)
        self.assertEqual(self.panel.real(self.panel.keys["1"]),"micOn")

    def test_pending_timeout(self):
        self.b.modo="silêncio"
        self.runapp.c.timeout=180
        self.runapp.press("mute")
        aguardar(lambda:self.runapp.override=="pending")
        aguardar(lambda:self.runapp.override=="error")
        self.runapp.press("mute")
        self.assertEqual(len(self.b.envios),1)
        self.assertIsNone(self.runapp.override)


    def test_perda_antes_da_confirmacao(self):
        self.b.modo="silêncio"
        self.runapp.press("toggle-mute")
        self.b.emit("NameOwnerChanged",GLib.Variant("(sss)",(self.b.owner,self.b.owner,"")))
        self.b.owner=":1.777"
        self.b.modo="normal"
        aguardar(lambda:self.runapp.mon.menu[0]==self.b.owner)
        self.assertIsNone(self.runapp.c.atual)
        self.assertEqual(len(self.b.envios),1)
        self.runapp.press("mute")
        aguardar(lambda:self.runapp.c.atual is None)
        self.assertEqual(len(self.b.envios),2)
        self.assertTrue(self.b.mic)

    def test_comando_por_evento(self):
        self.panel.event(msg("1","keyDown"))
        self.panel.event(msg("1","keyDown"))
        self.panel.event(msg("2","keyDown"))
        aguardar(lambda:self.runapp.c.atual is None)
        self.assertEqual(len(self.sent),2)
        self.assertEqual(len(self.b.envios),1)
        self.assertTrue(self.b.mic)


class Transport(Base):
    def test_libsoup(self):
        # Dois fluxos locais anônimos, sem rede nem sessão gráfica.
        a,b=os.pipe()
        c,d=os.pipe()
        def stream(r,w,role):
            pipe=Gio.SimpleIOStream.new(Incoming.new(r,True),Outgoing.new(w,True))
            uri=GLib.Uri.parse("ws://127.0.0.1/",GLib.UriFlags.NONE)
            return Soup.WebsocketConnection.new(pipe,uri,role,None,None,[])
        server=stream(a,d,Soup.WebsocketConnectionType.SERVER)
        client=stream(c,b,Soup.WebsocketConnectionType.CLIENT)
        out=[]
        server.connect("message",lambda ws,kind,data:out.append(json.loads(data.get_data())))
        h=Host(SimpleNamespace(pluginUUID="runtime"))
        fake=SimpleNamespace(websocket_connect_finish=lambda r:client)
        with patch.dict(os.environ,{"XDG_CONFIG_HOME":str(self.path)}),patch.object(Runtime,"start",lambda self:None):
            h.ready(fake,None)
            aguardar(lambda:out)
            self.assertEqual(out.pop(),dict(event="registerPlugin",uuid="runtime"))
            server.send_text(json.dumps(msg()))
            aguardar(lambda:out)
            self.assertEqual(out.pop()["event"],"setImage")
            server.send_text(json.dumps(msg(event="sendToPlugin",command="preview",config={},seq=99,state="micOn")))
            aguardar(lambda:out)
            self.assertEqual(out.pop()["payload"]["seq"],99)
            server.send_text(json.dumps(msg(event="willDisappear")))
            aguardar(lambda:not h.app.panel.keys)
            h.app.close()
            h.ws=None
            server.close(1000,None)
            aguardar(lambda:client.get_state()==Soup.WebsocketState.CLOSED)


class Installation(Base):
    def test_isolated(self):
        data=self.path/"data"
        current=data/"io.github.taurilanzi.d200x"/"plugins"
        old=data/"com.taurilanzi.desktop"/"plugins"
        for folder in (current,old):
            for pl in ["mpris","soundpad","podshub","discord"]:
                (folder/pl).mkdir(parents=True)
                (folder/pl/"marker").write_text("intacto")
        def snapshot():
            return {p:p.read_bytes() for p in data.rglob("marker")}
        before=snapshot()
        with zipfile.ZipFile(ROOT/f"dist/Fluxer-Enhanced-{VERSION}.zip") as z:
            self.assertIsNone(z.testzip())
            self.assertTrue(z.getinfo(ID+".sdPlugin/run-plugin").external_attr>>16&0o111)
            z.extractall(self.path)
        source=self.path/(ID+".sdPlugin")
        env=dict(os.environ,HOME=str(self.path),XDG_DATA_HOME=str(data),XDG_CONFIG_HOME=str(self.path/"cfg"))
        def call(op,success=True):
            res=subprocess.run(["/usr/bin/python3","-EsB",source/"manage.py",op,"--host","d200x"],env=env,capture_output=True)
            self.assertEqual(res.returncode==0,success,res.stderr)
            self.assertEqual(before,snapshot())
            self.assertFalse((old/source.name).exists())
        call("verificar")
        call("instalar")
        call("instalar",False)
        target=current/source.name
        self.assertTrue(os.access(target/"run-plugin",os.X_OK))
        subprocess.run([target/"run-plugin","--help"],env=env,check=True,capture_output=True)
        call("atualizar")
        call("remover")
        self.assertFalse(target.exists())
        self.assertEqual(len(list((current.parent/"fluxer-enhanced-backups").iterdir())),2)




class Inspector011(Base):
    def test_catalogo_real(self):
        self.panel.event(msg())
        catalog=json.loads(json.dumps(self.pi("hello")))
        self.assertEqual(catalog["clean"],"Clean")
        self.assertEqual(len(catalog["builtin"]),11)
        self.assertEqual(catalog["globalName"],"Clean")
        self.assertFalse(self.commands)

    def test_antigo_e_novo(self):
        self.panel.event(msg(settings=dict(fluxer=dict(theme="",visual=dict(common=dict(x=3))))))
        self.panel.event(msg("b"))
        def style(ctx):
            return self.panel.appearance(self.panel.keys[ctx].config,"micOn")
        self.assertEqual(style("a")["x"],3)
        self.assertEqual(style("a")["background"],"gradient")
        self.assertEqual(style("b")["bg"],"#000000")
        self.pi("global",name="Glass")
        self.assertEqual(style("a")["bg"],style("b")["bg"])
        self.assertEqual(style("a")["x"],3)

    def test_imagem_validada(self):
        self.panel.event(msg())
        before=self.panel.keys["a"].image
        response=self.pi("validate",seq=4,config={"visual":{"common":{"image":svg("<svg><script/></svg>")}}})
        self.assertEqual(response["type"],"error")
        self.assertIn("Imagem",response["message"])
        self.assertEqual(self.pi("validate",seq=5,config={})["type"],"validated")
        self.assertEqual(before,self.panel.keys["a"].image)
        self.assertFalse(self.commands)

    def test_png_local(self):
        spec=json.loads((ROOT/"plugin/schema.js").read_text().split("=",1)[1].strip().rstrip(";"))
        for action in ("mic","deaf"):
            self.panel.event(msg(action=action))
            for state in t.LABELS:
                for size in ("square","wide"):
                    name=action+state+size
                    if name in spec["frames"]:
                        p=self.pi("preview",action=action,seq=1,config={"size":size},state=state)
                        self.assertTrue(p["image"]==spec["frames"][name])
        self.assertEqual(len(spec["frames"]),64)
        self.assertFalse(self.commands)

    def test_clean(self):
        for state in ("micOn","micOff","audioOn","audioOff","idle","closed"):
            s=t.style(self.lib.get("Clean"),t.visual({}),state)
            self.assertEqual(s["bg"],"#000000")
            self.assertFalse(any(s[n] for n in ("showText","showTag","showDot","showBorder","showHalo","showShadow")))
            for action in ("mic","deaf"):
                for size in ("square","wide"):
                    images=set()
                    for style in ("outline","filled","rounded"):
                        uri=render.frame(action,size,dict(s,iconStyle=style))
                        images.add(uri)
                        im=png(uri).convert("RGB")
                        l,top,r,b=im.getbbox()
                        self.assertLessEqual(abs(l+r-im.width),3)
                        self.assertLessEqual(abs(top+b-196),4)
                        self.assertTrue(.59<=(b-top)/196<=.70)
                    self.assertEqual(len(images),3)

    def test_antes_da_tecla(self):
        self.assertEqual(self.pi("hello")["type"],"catalog")
        preview=self.pi("preview",seq=17,config={},state="micOn")
        self.assertEqual(preview["type"],"preview")
        self.assertFalse(self.panel.keys)
        self.assertFalse(self.commands)
        self.assertNotIn("setImage",[m["event"] for m in self.sent])
