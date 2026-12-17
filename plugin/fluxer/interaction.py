"""Gestos por contexto e um único agendador para as teclas visíveis."""
import math
import time
from gi.repository import GLib
from . import actions as a
from .dashboard import compose,SAMPLE
from fluxer_local.validacao import CONECTADO


class Interaction:
    timer=0
    start=None
    entered=None
    observed=True
    origin=None

    def cancel(self,k,keep_down=False):
        k.click=k.pressed=None
        k.second=False
        if not keep_down:
            k.down=False

    def observe(self,data,origin):
        now=time.monotonic()
        connected=data.get("chamada")==CONECTADO
        changed=origin!=self.origin
        switched=a.channel(self.data)!=a.channel(data)
        if changed or switched or data.get("chamada")!=self.data.get("chamada"):
            for k in self.keys.values():
                self.cancel(k,keep_down=True)
        if not connected:
            self.start=self.entered=None
        elif changed or self.start is None:
            self.start=self.entered=now
            self.observed=changed or not self.data.get("chamada","").startswith("desconectado")
        elif switched:
            self.entered=now
        self.origin=origin

    def content(self,k,cfg,state,s,sample=False):
        if state not in ("timing","voice","overview"):
            return s
        start=self.entered if cfg["options"]["restart"] else self.start
        elapsed=max(0,time.monotonic()-start) if start is not None else 0
        return compose(k.action,state,cfg,s,SAMPLE if sample else self.data,163 if sample else elapsed)

    def interval(self,k,cfg):
        o=cfg["options"]
        action=k.action
        if action not in ("timer","channel","summary") or self.start is None:
            return None
        overview=self.appearance(cfg,"overview") if action=="summary" else None
        has_name=(action=="channel" or (action=="timer" and o["channelName"]) or (overview and overview["nameVisible"]))
        if o["scroll"] and has_name and len(a.channel(self.data))>o["limit"]:
            return 1
        if action=="channel" and not o["duration"]:
            return None
        if overview and not overview["timeVisible"]:
            return None
        return 1 if o["seconds"] else 60

    def schedule(self):
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer=0
        now=time.monotonic()
        deadlines=[]
        for k in self.keys.values():
            if not k.active:
                continue
            if k.click is not None:
                deadlines.append(k.click)
            configs=[k.config]
            if k.preview and k.preview["state"]=="live":
                configs.append(k.preview["config"])
            for cfg in configs:
                gap=self.interval(k,cfg)
                if gap:
                    ref=self.entered if cfg["options"]["restart"] else self.start
                    deadlines.append(now+gap-(now-ref)%gap)
        if deadlines:
            self.timer=GLib.timeout_add(max(1,math.ceil((min(deadlines)-now)*1000)),self.tick)

    def tick(self):
        self.timer=0
        now=time.monotonic()
        for ctx,k in list(self.keys.items()):
            if not k.active:
                continue
            if k.click is not None and now>=k.click:
                due=k.click
                k.click=None
                if now-due<.5:
                    self.invoke(ctx,k,"single")
            if self.interval(k,k.config) or (k.preview and k.preview["state"]=="live" and self.interval(k,k.preview["config"])):
                self.refresh(ctx,k)
        self.schedule()
        return False

    def stop(self):
        self.keys.clear()
        self.schedule()

    def invoke(self,ctx,k,gesture):
        from .panel import COMMANDS
        if not k.active or k.bad or k.diagnostic:
            return
        cfg=k.config
        o=cfg["options"]
        action=k.action
        mode=a.mode(action,cfg)
        cmd=o[gesture] if o["gestures"] else "native"
        if cmd=="native":
            cmd=COMMANDS[action][mode] if action in COMMANDS else mode
        if cmd in a.BINDINGS and cmd!="none":
            self.press(cmd)

    def edge(self,ctx,k,event):
        now=time.monotonic()
        if k.diagnostic:
            self.reply(ctx,k,type="gesture",event=event,ms=round((now-k.diagnostic)*1000))
            return
        if not k.active or k.bad:
            return
        o=k.config["options"]
        double=o["gestures"] and o["double"]!="none"
        long=o["gestures"] and o["long"]!="none"
        if event=="keyDown":
            if k.down:
                return
            k.down=True
            if not double and not long:
                if now-self.last_press>=.10:
                    self.last_press=now
                    self.invoke(ctx,k,"single")
                return
            k.pressed=now
            k.second=k.click is not None and now<=k.click
            if k.click is not None and not k.second and now-k.click<.5:
                self.invoke(ctx,k,"single")
            k.click=None
            self.schedule()
            return
        if not k.down:
            return
        k.down=False
        if k.pressed is None:
            return
        held=now-k.pressed
        k.pressed=None
        if held>15:
            return
        if long and held>=o["hold"]/1000:
            self.invoke(ctx,k,"long")
        elif k.second:
            self.invoke(ctx,k,"double")
        elif double:
            k.click=now+o["gap"]/1000
        else:
            self.invoke(ctx,k,"single")
        self.schedule()
