"""Cenários de regressão. O único serviço é o Electron em memória da Fase 2."""
import json
from unittest.mock import patch
import test_plugin as base
from fluxer import ACTIONS, actions as a, themes as t
from fluxer.panel import Panel
from gi.repository import GLib
from test_plugin import msg

LIVE=base.LIVE|dict(canal="Sala A",presença="online",janela="visível")
OUT=dict(chamada="desconectado (inferido)",presença="ausente",janela="oculta ou minimizada")


class Keys(base.Base):
    def setUp(self):
        super().setUp()
        self.addCleanup(self.panel.stop)
        self.now=100.
        clock=patch("fluxer.interaction.time.monotonic",lambda:self.now)
        clock.start()
        self.addCleanup(clock.stop)
        self.panel.update(OUT)
        self.panel.update(LIVE)

    def add(self,action,mode="toggle",key="a",**opts):
        self.panel.event(msg(key,action=action,settings={"fluxer":dict(mode=mode,options=opts)}))
        return self.panel.keys[key]

    def press(self,key="a",length=.06):
        action=self.panel.keys[key].action
        self.now+=.12
        self.panel.event(msg(key,"keyDown",action))
        self.now+=length
        self.panel.event(msg(key,"keyUp",action))

    def advance(self,seconds):
        self.now+=seconds
        if self.panel.timer:
            GLib.source_remove(self.panel.timer)
        self.panel.tick()

    def test_clock(self):
        k=self.add("timer",seconds=False)
        self.assertFalse(self.panel.observed)
        self.sent.clear()
        self.advance(40)
        self.assertFalse(self.sent)
        self.advance(23)
        self.assertEqual(len(self.sent),1)
        self.assertIn("01",k.last[2]["_lines"][0][1])
        self.panel.update(LIVE|dict(canal="B"))
        self.assertIn("01",k.last[2]["_lines"][0][1])
        k=self.add("timer",restart=True,hours=True)
        self.assertIn("00:00:00",str(k.last))
        self.panel.update(OUT)
        self.assertIsNone(self.panel.start)
        self.assertFalse(self.panel.timer)
        self.panel.update({})
        self.panel.update(LIVE)
        self.assertTrue(self.panel.observed)
        self.assertEqual("00:00:00",k.last[2]["_lines"][0][1])

    def test_summary(self):
        k=self.add("summary")
        self.assertIn("Sala A",str(k.last))
        self.assertIn("mic",str(k.last[2]["_lines"]))
        self.panel.update(LIVE|dict(microfone="silenciado",ensurdecimento="ativo"))
        self.assertIn("phonesOff",str(k.last[2]["_lines"]))
        self.assertIn("micOff",str(k.last[2]["_lines"]))
        self.press()
        self.assertFalse(self.commands)

    def test_channel(self):
        k=self.add("channel","toggle-mute",limit=5)
        self.assertIn("Sala…",str(k.last))
        self.press()
        self.assertEqual(self.commands,["toggle-mute"])
        k=self.add("channel","toggle-deafen",scroll=True,limit=5)
        old=k.image
        self.advance(1.1)
        self.assertNotEqual(k.image,old)
        self.press()
        self.assertEqual(self.commands[-1],"toggle-deafen")

    def test_gestures(self):
        k=self.add("mic",gestures=True,double="toggle-deafen",long="mute")
        self.press()
        self.assertFalse(self.commands)
        self.press()
        self.advance(.4)
        self.press(length=1)
        self.advance(.4)
        self.press()
        self.advance(.32)
        self.assertEqual(self.commands,["toggle-deafen","mute","toggle-mute"])
        self.press()
        self.panel.event(msg(event="willDisappear"))
        self.advance(.4)
        self.assertEqual(len(self.commands),3)

    def test_probe(self):
        self.add("mic")
        self.pi("diagnose",enabled=True)
        self.press()
        self.assertFalse(self.commands)
        self.assertEqual(self.sent[-1]["payload"]["event"],"keyUp")
        self.pi("diagnose",enabled=False)
        self.press()
        self.assertEqual(self.commands,["toggle-mute"])

    def test_all(self):
        for key in ACTIONS:
            self.add(key,key=key)
        self.sent.clear()
        self.advance(1.01)
        self.assertEqual({m["context"] for m in self.sent},{"timer","summary"})
        self.panel.event(msg(event="deviceDidDisconnect"))
        self.assertFalse(self.panel.timer)
        self.sent.clear()
        self.advance(3)
        self.assertFalse(self.sent)
        self.panel.event(msg(event="deviceDidConnect"))
        self.assertEqual(len(self.sent),5)

    def test_legacy(self):
        raw=dict(theme="Glass",mode="on",size="wide",visual={"states":{"micOn":{"x":25}}})
        self.panel.event(msg(settings={"fluxer":raw}))
        k=self.panel.keys["a"]
        self.assertEqual(k.config["mode"],"on")
        self.assertFalse(k.config["options"]["gestures"])
        self.assertEqual(k.last[2]["x"],25)
        self.assertEqual(base.png(k.image).size,(452,196))
        self.assertNotIn("options",raw)
        self.press()
        self.assertEqual(self.commands,["unmute"])


class Migration(base.Base):
    def test_library(self):
        data={"version":1,"default":"Teste","themes":{"Teste":{"common":{"accent":"#113344"}}}}
        path=self.path/"themes.json"
        path.write_text(json.dumps(data))
        library=t.Library(self.path)
        self.assertEqual(library.default,"Teste")
        self.assertFalse(library.target.exists())
        library.save("Novo",t.visual(dict(states=dict(voice=dict(icon="channel")))))
        self.assertEqual(json.loads(path.read_text()),data)
        self.assertIn("Novo",t.Library(self.path).names)

    def test_restart(self):
        old=dict(theme="Glass",mode="off",size="square")
        new=dict(theme="Neon",mode="on",size="wide",options={"gestures":True,"long":"mute"})
        packet=msg(settings=dict(fluxer=old,fluxer020=new))
        self.panel.event(packet)
        fresh=Panel(self.sent.append,self.commands.append,self.lib)
        fresh.event(json.loads(json.dumps(packet)))
        self.assertEqual(self.panel.keys["a"].image,fresh.keys["a"].image)
        self.assertEqual(fresh.keys["a"].config["mode"],"on")
        self.assertEqual(packet["payload"]["settings"]["fluxer"],old)

    def test_library_roundtrip(self):
        self.panel.event(msg(action="summary"))
        config=dict(theme="Clean",visual={"states":{"overview":{"timeX":20,"timeFont":"Sans","nameVisible":False}}})
        doc=self.pi("export",action="summary",config=config)["doc"]
        self.pi("import",action="summary",name="Resumo",doc=doc)
        self.assertEqual(self.lib.get("Resumo")["states"]["overview"]["timeX"],20)
        self.assertEqual(self.lib.get("Resumo")["states"]["overview"]["nameVisible"],False)

    def test_png_examples(self):
        from fluxer import actions
        spec=json.loads((base.ROOT/"plugin/schema.js").read_text().split("=",1)[1].strip().rstrip(";"))
        for action,states in actions.STATES.items():
            self.panel.event(msg(action=action))
            for state in states:
                for size in ("square","wide"):
                    p=self.pi("preview",action=action,seq=2,config=dict(size=size),state=state)
                    self.assertTrue(p["image"]==spec["frames"][action+state+size],(action,state,size))
        self.assertFalse(self.commands)

class Release021(base.Base):
    def test_contract(self):
        from fluxer_local.validacao import resolver
        self.assertEqual(list(ACTIONS),["mic","deaf","timer","channel","summary"])
        self.assertEqual(set(a.BINDINGS),{"none","toggle-mute","toggle-deafen","mute","unmute","deafen","undeafen"})
        for old in ("disconnect","presence","window","settings","toggle-window","show","hide","presence dnd"):
            with self.assertRaises(ValueError):
                resolver(LIVE,old)
            self.panel.event(msg(action=old))
            self.assertFalse(self.panel.keys)
            self.assertEqual(a.options(dict(single=old))["single"],"none")
        self.assertFalse(self.commands)

    def test_old_visual(self):
        raw={"theme":"Glass","visual":{"common":{"statusVisible":True,"fontSize":31},
             "states":{"online":{"icon":"person"},"overview":{"statusSize":21,"nameX":11,"icon":"gear"}}}}
        result=t.settings(raw)
        self.assertEqual(result["theme"],"Glass")
        self.assertEqual(result["visual"],{"common":{"fontSize":31},"states":{"overview":{"nameX":11}}})
        self.assertIn("online",raw["visual"]["states"])

    def test_all_clocks(self):
        from fluxer.dashboard import compose
        from fluxer.render import frame
        for theme in self.lib.names:
            for name,state in (("timer","timing"),("channel","voice"),("summary","overview")):
                style=t.style(self.lib.get(theme),t.visual({}),state)
                for size in ("square","wide"):
                    for seconds,expected in [(163,"02:43"),(932,"15:32"),(5140,"01:25:40")]:
                        cfg=t.settings(dict(size=size,options=dict(duration=True,hours=seconds>=3600)))
                        view=compose(name,state,cfg,style,LIVE,seconds)
                        times=[row[1] for row in view["_lines"] if row[0]=="time"]
                        self.assertEqual(times,[expected])
                        self.assertTrue(frame(name,size,view).startswith("data:image/png;base64,"))
                        self.assertNotIn("Online",str(view["_lines"]))

    def test_midcall_and_time_only(self):
        self.addCleanup(self.panel.stop)
        self.panel.update(LIVE)
        self.assertTrue(self.panel.observed)
        for size,width in (("square",196),("wide",452)):
            self.panel.event(msg(action="timer",settings={"fluxer020":dict(theme="Neon",size=size,
                options=dict(channelName=True,top="A",bottom="B"),
                visual={"states":{"timing":dict(onlyTime=True,fontSize=108,color="#F0D011")}})}))
            style=self.panel.keys["a"].last[2]
            self.assertFalse(any(style[k] for k in ("showIcon","showDot","showHalo","showText","showTag")))
            row,=style["_lines"]
            self.assertEqual(row[:4],("time","00:00",width/2,98))
            self.assertEqual(row[6],"#F0D011")

    def test_digit_positions(self):
        import cairo
        from fluxer.render import text,PangoCairo
        c=cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32,452,196))
        starts=[]
        for value in ("11:11","88:88","20:31"):
            positions=[]
            with patch.object(PangoCairo,"show_layout",side_effect=lambda c,l:positions.append(c.get_current_point())):
                text(c,value,0,98,452,96,700,"#FFFFFF","Sans",digits=True)
            starts.append(positions)
        self.assertEqual(starts[0],starts[1])
        self.assertEqual(starts[1],starts[2])
