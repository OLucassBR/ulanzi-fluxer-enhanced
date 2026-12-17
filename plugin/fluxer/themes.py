"""Temas globais com substituições locais, sem dependência de caminhos de arquivos."""
import json
import os
import re
import tempfile
from pathlib import Path

from .images import decode
from . import actions as a

LABELS = {
    "micOn":"Microfone ativo", "micOff":"Microfone silenciado",
    "audioOn":"Áudio ativo", "audioOff":"Ensurdecimento ativo",
    "idle":"Fora da chamada", "closed":"Fluxer fechado",
    "offline":"Comunicação indisponível", "pending":"Aguardando confirmação",
    "error":"Erro de comunicação",
}
TITLES = ["Ativo","Silenciado","Ativo","Ensurdecido","Sem chamada","Fluxer fechado","Indisponível","Aguardando","Erro de conexão"]
ICON = ["mic","micOff","phones","phonesOff","call","power","offline","clock","alert"]
COLORS = ["#50f2be","#ff778b","#71c9ff","#ffab65","#b7b5ef","#adb4cc","#a1b0c8","#fcd275","#ff7975"]
ORIGINAL = "Fluxer Original"
BASE = dict(onlyTime=False,iconStyle="outline",glow=19,background="gradient",bg="#242154",end="#0b1026",angle=65,photo="",
            accent="#50f2be",color="#ffffff",icon="auto",image="",tint=True,
            iconSize=82,opacity=100,x=0,y=0,rotation=0,label="",font="Inter",
            fontSize=23,weight=700,align="center",spacing=0,tx=0,ty=0,
            radius=26,border=1,borderColor="#554f8d",shadow=45,blur=12,
            showIcon=True,showText=True,showTag=True,showDot=True,showBorder=True,
            showShadow=True,showBack=True,showHalo=True,dotSize=9)
PRESETS = {
    ORIGINAL: {},
    "AMOLED":dict(background="solid",bg="#000000",showBorder=False,showShadow=False,showHalo=False),
    "Minimalista":dict(background="solid",bg="#141923",showHalo=False,showTag=False,
                       showShadow=False,showBorder=False,fontSize=19,weight=500,iconSize=68),
    "Neon":dict(bg="#100b24",end="#090618",angle=110,shadow=95,blur=15,border=2,
                borderColor="#954dff",radius=16,font="JetBrains Mono",fontSize=20),
    "Glass":dict(bg="#475e8d",end="#171834",borderColor="#94a6de",angle=72,
                 radius=36,shadow=58,showHalo=True),
    "Monocromático":dict(background="solid",bg="#171719",borderColor="#57575a",
                        accent="#f7f7f7",showShadow=False,showHalo=False,weight=600)
}
CLEAN = dict(background="solid",bg="#000000",radius=0,iconSize=142,
             showTag=False,showText=False,showDot=False,showHalo=False,
             showShadow=False,showBorder=False,border=2)
NEW = {"Clean":CLEAN, "Clean Label":CLEAN | dict(iconSize=108,showText=True,fontSize=21),
       "Clean White":CLEAN, "Solid":CLEAN | dict(accent="#ffffff"),
       "Outline":CLEAN | dict(showBorder=True,radius=16)}
INK = ["#65DDB5","#FF5252","#65DDB5","#FF5252","#707070","#414141",
       "#898989","#FFC85A","#FF5252"]


EXTRA={
    "timing":("Duração","clock","#65DDB5"),"voice":("Canal de voz","channel","#65DDB5"),
    "overview":("Resumo da chamada","summary","#65DDB5")}
for key,(title,symbol,color) in EXTRA.items():
    LABELS[key]=title
    TITLES.append(title)
    ICON.append(symbol)
    COLORS.append(color)
    INK.append(color)


def presets():
    result={}
    for name, common in NEW.items():
        states={}
        for state, color in zip(LABELS,INK):
            if name=="Clean White" and state in ("micOn","audioOn"):
                color="#ffffff"
            if name=="Solid":
                color={"#65DDB5":"#13845F","#FF5252":"#D43643"}.get(color,color)
                item=dict(bg=color)
            else:
                item=dict(accent=color,borderColor=color)
            if state in ("idle","closed"):
                item["icon"]="action"
            states[state]=item
        result[name]=visual(dict(common=common,states=states))
    result.update({k:visual({"common":v}) for k,v in PRESETS.items()})
    return result


ENUMS = dict(iconStyle=("outline","filled","rounded"),background=("solid","transparent","gradient","image"),
             align=("left","center","right"),icon=["action","auto","custom","wave",*ICON])
NUM = dict(glow=(0,100),angle=(0,360),iconSize=(12,180),opacity=(0,100),x=(-226,226),y=(-98,98),
           rotation=(-180,180),fontSize=(8,160),weight=(100,1000),spacing=(-2,12),
           tx=(-226,226),ty=(-98,98),radius=(0,98),border=(0,20),
           shadow=(0,100),blur=(0,28),dotSize=(3,28))
SIMPLE=BASE.copy()
for part in a.PARTS:
    BASE.update({part+"Visible":True,part+"Color":"#ECEFF1",part+"Size":0,part+"X":0,
                 part+"Y":0,part+"Font":"Inter",part+"Weight":600})
    NUM.update({part+"Size":(0,160),part+"X":(-226,226),part+"Y":(-98,98),part+"Weight":(100,1000)})
BASE.update(logoColor="#65DDB5",connectionColor="#ADB8B5")
LIMIT = 390000


def json_size(obj):
    return len(json.dumps(obj, ensure_ascii=False,separators=(",",":"),allow_nan=False).encode())


# Migração de temas 0.2.0. Só descartar campos de componentes descontinuados.
RETIRED_STATES={"connected","confirm","leaving","online","away","dnd","invisible","shown","hidden","settings"}
RETIRED_ICONS={"hangup","check","person","moon","minus","invisible","window","hidden","gear"}
RETIRED_FIELDS={"status"+suffix for suffix in ("Visible","Color","Size","X","Y","Font","Weight")}


def patch(values):
    if isinstance(values,dict):
        values={k:v for k,v in values.items() if k not in RETIRED_FIELDS}
        if isinstance(values.get("icon"),str) and values["icon"] in RETIRED_ICONS:
            values.pop("icon")
    if not isinstance(values,dict) or not values.keys() <= BASE.keys():
        raise ValueError("Propriedade de tema inválida")
    for k,v in values.items():
        if type(v) is not type(BASE[k]):
            raise ValueError(f"Tipo inválido em {k}")
        if k in NUM:
            a,b = NUM[k]
            if not a<=v<=b:
                raise ValueError(f"{k} deve estar entre {a} e {b}")
        elif k in ENUMS:
            if v not in ENUMS[k]:
                raise ValueError("Opção inválida")
        elif k in ("image","photo"):
            if v:
                decode(v)
        elif k in ("font","label") or k.endswith("Font"):
            if len(v)>64 or not v.isprintable() or "/" in v or "\\" in v:
                raise ValueError("Use até 64 caracteres de texto sem barras ou caracteres de controle")
        elif isinstance(v,str) and not re.fullmatch("#[0-9a-fA-F]{6}",v):
            raise ValueError("Cor inválida")
    return dict(values)


def visual(v):
    if not isinstance(v,dict) or v.keys()-{"common","states"} or json_size(v)>LIMIT:
        raise ValueError("Visual inválido ou muito grande")
    states = v.get("states",{})
    if isinstance(states,dict):
        states={k:v for k,v in states.items() if k not in RETIRED_STATES}
    if not isinstance(states,dict) or states.keys()-LABELS.keys():
        raise ValueError("Estado inválido")
    return dict(common=patch(v.get("common",{})), states={k:patch(p) for k,p in states.items()})


def settings(raw):
    if not isinstance(raw,dict):
        raw={}
    name=raw.get("theme","")
    return dict(revision=1 if "visual" in raw and raw.get("revision",1)==1 else 2,
                size="wide" if raw.get("size")=="wide" else "square",
                mode=raw.get("mode") if isinstance(raw.get("mode"),str) and any(raw["mode"] in m for m in a.MODES.values()) else "toggle",
                options=a.options(raw.get("options")),
                theme=name if isinstance(name,str) and len(name)<=48 else "",
                visual=visual(raw.get("visual",{})))


def style(theme,local,state):
    i=list(LABELS).index(state)
    s=(BASE if state=="overview" else SIMPLE) | dict(accent=COLORS[i],label=TITLES[i])
    for layer in (theme,local):
        s.update(layer["common"])
        s.update(layer["states"].get(state,{}))
    if s["icon"]=="auto":
        s["icon"]=ICON[i]
    return s


def merge(theme,local):
    # Uma substituição comum da tecla também supera o estado específico herdado.
    c=theme["common"]|local["common"]
    states={}
    for k in LABELS:
        item={a:v for a,v in theme["states"].get(k,{}).items() if a not in local["common"]}
        item.update(local["states"].get(k,{}))
        if item:
            states[k]=item
    return visual(dict(common=c,states=states))


def name_ok(name):
    return isinstance(name,str) and re.fullmatch(r"[\w .()\-]{1,48}",name) and name.strip()==name and name not in PRESETS


class Library:
    def __init__(self, folder=None):
        self.path=(folder or Path(os.environ.get("XDG_CONFIG_HOME") or Path.home()/".config")/"fluxer-enhanced")/"themes.json"
        # Leitura compatível. A primeira edição cria uma biblioteca independente.
        self.target=self.path.with_name("themes-v020.json")
        if self.target.exists():
            self.path=self.target
        self.fixed=presets()
        self.custom={}
        self.default="Clean"
        self.legacy_original=True
        self.clip=None
        self.problem=False
        if self.path.exists():
            try:
                if self.path.stat().st_size>8_000_000:
                    raise ValueError()
                data=json.loads(self.path.read_bytes())
                if data["version"]!=1 or not isinstance(data["themes"],dict) or not all(name_ok(k) for k in data["themes"]):
                    raise ValueError()
                self.custom={k:visual(v) for k,v in data["themes"].items()}
                # Preserve nomes que já existiam antes dos novos temas de fábrica.
                for key in NEW.keys() & self.custom.keys():
                    self.fixed[key+" (padrão)"]=self.fixed.pop(key)
                if data["default"] in self.names:
                    self.default=data["default"]
                    self.legacy_original=data.get("legacy_original",False) is True
            except Exception:
                self.problem=True

    @property
    def names(self):
        return [*self.fixed,*self.custom]

    def get(self,name,legacy=False):
        name=name or (ORIGINAL if legacy and self.legacy_original else self.default)
        return self.custom.get(name,self.fixed.get(name,self.fixed[ORIGINAL]))

    def save(self,name=None,theme=None,default=None):
        if self.problem:
            raise ValueError("Biblioteca inválida. Preserve o arquivo antes de recuperar.")
        new=dict(self.custom)
        if name is not None:
            if not name_ok(name) or name in self.fixed:
                raise ValueError("Nome inválido ou reservado")
            new[name]=visual(theme)
        legacy=self.legacy_original and default is None
        default=default or self.default
        if default not in self.fixed and default not in new:
            raise ValueError()
        data=dict(version=1,default=default,themes=new,legacy_original=legacy)
        if len(new)>32 or json_size(data)>7_800_000:
            raise ValueError("Biblioteca cheia")
        self.path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        with tempfile.NamedTemporaryFile(dir=self.path.parent,delete=False) as f:
            tmp=Path(f.name)
            try:
                f.write(json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode())
                f.flush()
                os.fsync(f.fileno())
                os.replace(tmp,self.target)
                self.path=self.target
            finally:
                tmp.unlink(missing_ok=True)
        self.custom,self.default=new,default
        self.legacy_original=data["legacy_original"]
