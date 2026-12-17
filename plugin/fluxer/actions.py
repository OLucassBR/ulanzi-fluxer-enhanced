"""Contrato local usado pelo painel, pelo gerador do Inspector e pelos testes."""
from fluxer_local.estados import SEM, INCERTO

STATES=dict(mic=["micOn","micOff"],deaf=["audioOn","audioOff"],timer=["timing"],
            channel=["voice"],summary=["overview"])
for items in STATES.values():
    items.extend(["idle","closed","offline","pending","error"])

SYMBOL=dict(mic="mic",deaf="phones",timer="clock",channel="channel",summary="summary")
MODES=dict(
    mic=dict(toggle="Alternar",off="Somente silenciar",on="Somente reativar"),
    deaf=dict(toggle="Alternar",on="Somente ensurdecer",off="Somente desensurdecer"),
    channel={"none":"Nenhuma","toggle-mute":"Alternar microfone","toggle-deafen":"Alternar ensurdecimento"},
    timer={},summary={})
BINDINGS={"none":"Nenhuma","toggle-mute":"Alternar microfone","mute":"Silenciar","unmute":"Reativar",
          "toggle-deafen":"Alternar ensurdecimento","deafen":"Ensurdecer","undeafen":"Desensurdecer"}
DEFAULTS=dict(gap=300,hold=750,gestures=False,single="native",double="none",long="none",
              hours=False,seconds=True,restart=False,channelName=False,top="",bottom="",
              mic=True,audio=True,duration=False,connection=True,limit=24,scroll=False)
LIMITS=dict(gap=(150,600),hold=(400,4000),limit=(4,80))
PARTS=dict(logo="Ícone",name="Canal",time="Duração",microphone="Microfone",sound="Áudio",
           connection="Conexão")
# Centros em porcentagem, tamanho da fonte ou símbolo em pixels.
LAYOUT={
    "square":[(50,50,30),(50,22,23),(50,49,31),(33,77,33),(67,77,33),(50,8,12)],
    "wide":[(10,50,54),(44,26,26),(46,54,36),(77,48,36),(89,48,36),(46,79,17)]}


def options(raw):
    if not isinstance(raw,dict):
        return dict(DEFAULTS)
    out=dict(DEFAULTS)
    for k,v in raw.items():
        if k not in DEFAULTS or type(v) is not type(DEFAULTS[k]):
            continue
        if k in LIMITS and not LIMITS[k][0]<=v<=LIMITS[k][1]:
            continue
        if k in ("single","double","long") and v not in BINDINGS and not(k=="single" and v=="native"):
            out[k]="none"
            continue
        if k in ("top","bottom") and (len(v)>64 or not v.isprintable()):
            continue
        out[k]=v
    return out


def mode(action,cfg):
    choices=MODES[action]
    return cfg["mode"] if cfg["mode"] in choices else next(iter(choices),"none")


def channel(data):
    name=data.get("canal")
    return name if name and name not in (SEM,INCERTO) else ""


def duration(seconds,o):
    minutes,sec=divmod(int(seconds),60)
    value=f"{minutes//60:02}:{minutes%60:02}" if o["hours"] else f"{minutes:02}"
    value+=f":{sec:02}" if o["seconds"] else ""
    return value


def shorten(name,o,elapsed):
    n=o["limit"]
    if len(name)<=n:
        return name
    if not o["scroll"]:
        return name[:n-1]+"…"
    loop=name+"   "
    i=int(elapsed)%len(loop)
    return (loop*2)[i:i+n]
