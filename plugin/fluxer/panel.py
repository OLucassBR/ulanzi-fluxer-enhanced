"""Contextos SDK 2, prévias e configurações. As prévias nunca executam comandos."""
from dataclasses import dataclass
import time
import sys
from . import ID, ACTIONS
from . import themes as t
from .render import frame
from . import actions as a
from .interaction import Interaction
from fluxer_local.validacao import CONECTADO

COMMANDS={"mic":{"toggle":"toggle-mute","off":"mute","on":"unmute"},
          "deaf":{"toggle":"toggle-deafen","off":"undeafen","on":"deafen"}}


def source(action, data):
    if data.get("fonte")=="leitura indisponível":
        return "error"
    if data.get("aplicativo")=="fechado (inferido)" and data.get("fonte")=="item ausente":
        return "closed"
    if data.get("chamada","").startswith("desconectado"):
        return "idle"
    if data.get("chamada")==CONECTADO:
        if action=="mic":
            return {"ativo":"micOn","silenciado":"micOff"}.get(data.get("microfone"),"offline")
        return {"inativo":"audioOn","ativo":"audioOff"}.get(data.get("ensurdecimento"),"offline")
    return "offline"


@dataclass
class Key:
    action:str
    device:str
    config:dict
    last:tuple|None=None
    image:str=""
    down:bool=False
    active:bool=True
    preview:dict|None=None
    bad:bool=False


    click:float|None=None
    pressed:float|None=None
    second:bool=False
    diagnostic:float=0


class Panel(Interaction):
    def __init__(self, send, press, library):
        self.send,self.press,self.library=send,press,library
        self.keys={}
        self.data={}
        self.override=None
        self.detail="Conectando ao Fluxer"
        self.last_press=-1

    def update(self,data,override=None,detail="",origin=None):
        self.observe(data,origin)
        self.data,self.override,self.detail=data,override,detail
        for ctx,k in list(self.keys.items()):
            self.refresh(ctx,k)
        self.schedule()

    def real(self,k):
        if k.bad:
            return "error"
        base=source(k.action,self.data)
        if k.action in COMMANDS:
            return self.override or base
        if base in ("closed","error","idle"):
            return base
        return a.STATES[k.action][0] if self.data.get("chamada")==CONECTADO else "offline"

    def appearance(self,cfg,state):
        return t.style(self.library.get(cfg["theme"],cfg["revision"]==1),cfg["visual"],state)

    def refresh(self,ctx,k):
        if k.active:
            cfg=k.config
            state=self.real(k)
            style=self.content(k,cfg,state,self.appearance(cfg,state))
            signature=(k.action,cfg["size"],style)
            if k.last!=signature:
                image=frame(*signature)
                k.last=signature
                if image!=k.image:
                    self.send(dict(event="setImage",context=ctx,payload=dict(image=image,target=0)))
                    k.image=image
        if k.preview is not None:
            self.preview(ctx,k)

    def reply(self,ctx,k,**payload):
        self.send(dict(event="sendToPropertyInspector",context=ctx,
                       action=ID+"."+k.action,payload=payload))

    def preview(self,ctx,k):
        req=k.preview
        state=self.real(k) if req["state"]=="live" else req["state"]
        cfg=req["config"]
        style=self.appearance(cfg,state)
        rendered=self.content(k,cfg,state,style,req["state"]!="live")
        detail=self.detail
        if k.action in ("timer","channel","summary") and self.observed and self.start is not None and (
                not cfg["options"]["restart"] or self.start==self.entered):
            detail+=" · Tempo contado desde a primeira leitura da chamada"
        if k.bad:
            detail="Configuração rejeitada. Restaure os padrões."
        if self.library.problem:
            detail="Biblioteca de temas inválida"
        if cfg["theme"] and cfg["theme"] not in self.library.names:
            detail="Tema ausente. Usando Fluxer Original."
        signature=(state,rendered,self.real(k),detail)
        if req.get("sent")==signature:
            return
        req["sent"]=signature
        self.reply(ctx,k,type="preview",seq=req["seq"],state=state,real=self.real(k),
                   detail=detail,image=frame(k.action,cfg["size"],rendered),
                   values={n:v if n not in ("photo","image") else bool(v) for n,v in style.items()})

    def catalog(self,ctx,k):
        lib=self.library
        self.reply(ctx,k,type="catalog",names=lib.names,globalName=lib.default,
                   builtin=list(lib.fixed),copied=lib.clip is not None,states=t.LABELS,
                   clean=next(n for n in lib.fixed if n.startswith("Clean (") or n=="Clean"),
                   legacyOriginal=lib.legacy_original,keys=len(self.keys))

    def inspector(self,ctx,k,p):
        op=p.get("command")
        lib=self.library
        if op=="diagnose":
            self.cancel(k)
            k.diagnostic=time.monotonic() if p.get("enabled") is True else 0
            self.reply(ctx,k,type="diagnostic",active=bool(k.diagnostic))
            self.refresh(ctx,k)
            return
        if op=="close":
            k.diagnostic=0
            k.preview=None
            return
        if op=="hello":
            self.catalog(ctx,k)
            return
        if op=="preview":
            cfg=t.settings(p["config"])
            if p["state"] not in ["live",*t.LABELS] or type(p["seq"])!=int:
                raise ValueError("Estado ou sequência de prévia inválidos")
            k.preview=dict(config=cfg,seq=p["seq"],state=p["state"])
            self.preview(ctx,k)
            return
        if op=="validate":
            # Uma importação só entra nas configurações após a validação do visual inteiro.
            t.settings(p["config"])
            self.reply(ctx,k,type="validated",seq=p["seq"])
            return
        if op=="paste":
            if lib.clip is None:
                raise ValueError("Copie o visual de outra tecla primeiro")
            self.reply(ctx,k,type="paste",visual=lib.clip)
            return
        if op=="global":
            if p["name"] not in lib.names:
                raise ValueError("Tema global desconhecido")
            lib.save(default=p["name"])
        elif op=="import":
            doc=p["doc"]
            if set(doc)!={"format","version","visual"} or doc["format"]!="fluxer-enhanced" or doc["version"]!=1:
                raise ValueError("O arquivo precisa ser um tema Fluxer Enhanced de versão 1")
            if p["name"] in lib.names:
                raise ValueError("Esse nome de tema já existe")
            lib.save(p["name"],doc["visual"])
        elif op in ("export","save","copy"):
            cfg=t.settings(p["config"])
            visual=t.merge(lib.get(cfg["theme"],cfg["revision"]==1),cfg["visual"])
            if op=="export":
                self.reply(ctx,k,type="export",doc={"format":"fluxer-enhanced","version":1,"visual":visual})
                return
            if op=="save":
                if p["name"] in lib.names and p.get("replace") is not True:
                    raise ValueError("Nome de tema já utilizado")
                lib.save(p["name"],visual)
            else:
                lib.clip=visual
        else:
            return
        self.reply(ctx,k,type="done",operation=op,name=p.get("name",""))
        for other,key in list(self.keys.items()):
            if key.preview is not None or other==ctx:
                self.catalog(other,key)
            self.refresh(other,key)

    def event(self,msg):
        self.handle(msg)
        if msg.get("event") not in ("keyDown","keyUp"):
            self.schedule()

    def handle(self,msg):
        event,ctx,p=msg.get("event"),msg.get("context"),msg.get("payload",{})
        device=msg.get("device","")
        if event in ("deviceDidDisconnect","deviceDidConnect"):
            for c,key in self.keys.items():
                if not device or not key.device or key.device==device:
                    key.active=event=="deviceDidConnect"
                    self.cancel(key)
                    key.image=""
                    key.last=None
                    if key.active:
                        self.refresh(c,key)
                    else:
                        key.preview=None
            return
        if not isinstance(ctx,str) or not ctx or not isinstance(p,dict):
            return
        action=msg.get("action")
        if event=="willAppear":
            if action not in [ID+"."+a for a in ACTIONS]:
                return
            old=self.keys.get(ctx)
            key=Key(action.rsplit(".",1)[1],device,t.settings({}))
            if old and old.action==key.action and old.device==device:
                key.down=old.down
                key.diagnostic=old.diagnostic
            self.keys[ctx]=key
        k=self.keys.get(ctx)
        # O WebView pode pedir uma amostra antes de willAppear. Este contexto
        # temporário não é registrado como tecla e não pode acionar controles.
        if (not k and event=="sendToPlugin" and p.get("command") in ("hello","preview")
                and action in [ID+"."+a for a in ACTIONS]):
            k=Key(action.rsplit(".",1)[1],device,t.settings({}),active=False)
        if not k or (action and action!=ID+"."+k.action):
            return
        if event=="willDisappear":
            del self.keys[ctx]
        elif event in ("willAppear","didReceiveSettings"):
            try:
                settings=p.get("settings") or {}
                raw=settings.get("fluxer020",settings.get("fluxer",{}))
                cfg=t.settings(raw)
                if cfg!=k.config:
                    self.cancel(k)
                k.config=cfg
                k.bad=False
            except Exception:
                k.bad=True
            self.refresh(ctx,k)
        elif event=="propertyInspectorDidDisappear":
            k.diagnostic=0
            k.preview=None
        elif event=="sendToPlugin":
            try:
                self.inspector(ctx,k,p)
            except Exception as exc:
                op=p.get("command")
                labels={"hello":"Catálogo","preview":"Prévia","validate":"Imagem","save":"Salvar tema",
                        "import":"Importar tema","export":"Exportar tema","copy":"Copiar visual",
                        "paste":"Colar visual","global":"Tema global"}
                label=labels.get(op,"Painel") if isinstance(op,str) else "Painel"
                detail=type(exc).__name__
                if isinstance(exc, ValueError) and str(exc):
                    detail=str(exc)[:140]
                elif isinstance(exc, OSError):
                    detail=exc.strerror or "Falha de leitura ou gravação"
                print(f"Inspector · {label} · {type(exc).__name__}",file=sys.stderr,flush=True)
                self.reply(ctx,k,type="error",operation=op,seq=p.get("seq"),message=f"{label} — {detail}")
        elif event in ("keyDown","keyUp"):
            self.edge(ctx,k,event)
        elif k.diagnostic and event in ("doubleClick","longPress","keyDoubleClick","keyLongPress"):
            self.edge(ctx,k,event)

    def invalidate(self):
        for k in self.keys.values():
            self.cancel(k)
            k.last=None
            k.image=""
        self.schedule()
