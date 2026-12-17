"""Composição imutável das informações observadas. Exemplos só no Inspector."""
from .actions import PARTS,LAYOUT,channel,duration,shorten
from . import themes

SAMPLE=dict(canal="Sala de voz",microfone="ativo",ensurdecimento="inativo")


def compose(action,state,cfg,style,data,seconds):
    if state not in ("timing","voice","overview"):
        return style
    s=style.copy()
    wide=cfg["size"]=="wide"
    w=452 if wide else 196
    o=cfg["options"]
    name=shorten(channel(data) or "Canal indisponível",o,seconds)
    clock=duration(seconds,o)
    lines=[]
    def label(value,x,y,width,size,ink=None,font=None,weight=None,*,digits=False):
        if value:
            lines.append(("time" if digits else "text",value,x,y,width,size,ink or s["color"],font or s["font"],weight or s["weight"]))
    s.update(showText=False,showTag=False)
    if action=="summary":
        for key,(px,py,scale) in zip(PARTS,LAYOUT[cfg["size"]]):
            if (not wide and key in ("logo","connection")) or not s[key+"Visible"]:
                if key=="logo":
                    s["showIcon"]=False
                continue
            x=round(w*px/100)+s[key+"X"]
            y=round(196*py/100)+s[key+"Y"]
            size=s[key+"Size"] or scale
            ink=s[key+"Color"]
            if key=="logo":
                s.update(iconSize=size,x=x-w/2+s["x"],y=y-98+s["y"],accent=ink)
            elif key in ("microphone","sound"):
                symbol=({"ativo":"mic","silenciado":"micOff"}.get(data.get("microfone")) if key=="microphone"
                        else {"inativo":"phones","ativo":"phonesOff"}.get(data.get("ensurdecimento")))
                if symbol:
                    if ink==themes.BASE[key+"Color"]:
                        ink="#FF5252" if symbol.endswith("Off") else "#65DDB5"
                    lines.append((symbol,"",x,y,0,size,ink,"",0))
                else:
                    label("?",x,y,35,22)
            else:
                value=dict(name=name,time=clock,
                           connection="Conectado")[key]
                width=(164 if key=="connection" else 208) if wide else 176
                label(value,x,y,width,size,ink,s[key+"Font"],s[key+"Weight"],digits=key=="time")
    elif action=="timer":
        alone=s["onlyTime"]
        if alone:
            s.update(showIcon=False,showDot=False,showHalo=False)
        if s["showIcon"]:
            s.update(iconSize=round(s["iconSize"]*.33),y=s["y"]-47)
        y=113 if s["showIcon"] else 98
        if not alone:
            label(o["top"],w/2,17,w-24,15,s["accent"])
            if o["channelName"]:
                label(name,w/2,151,w-24,17)
            label(o["bottom"],w/2,173,w-24,15,s["accent"])
        height=74 if s["showIcon"] or (not alone and (o["bottom"] or o["channelName"])) else 154
        label(clock,w/2+s["tx"],y+s["ty"],w-20,min(height,round(s["fontSize"]*(2.8 if wide else 2))),
              digits=True)
        if alone:
            s["_lines"]=tuple(lines)
            return s
    else:
        has_icon=s["showIcon"]
        if has_icon:
            s.update(iconSize=round(s["iconSize"]*(.58 if wide else .33)),
                     x=s["x"]+(-165 if wide else 0),y=s["y"]+(0 if wide else -44))
        x=275 if wide and has_icon else w/2
        width=w-(132 if wide and has_icon else 20)
        y=108 if has_icon and not wide else 90
        label(name,x+s["tx"],y+s["ty"],width,round(s["fontSize"]*(1.65 if wide else 1.25)))
        if o["connection"]:
            label("Conectado",x,16,width,14,s["accent"])
        info=[]
        if o["mic"]:
            info.append("Mic "+str(data.get("microfone","?")))
        if o["audio"]:
            info.append({"ativo":"Ensurdecido","inativo":"Ouvindo"}.get(data.get("ensurdecimento"),"Áudio ?"))
        label(" · ".join(info),x,144,width,16)
        if o["duration"]:
            label(clock,x,171,width,17,s["color"],digits=True)
    if style["showTag"]:
        label(dict(timer="DURAÇÃO",channel="CANAL",summary="RESUMO")[action],w/2,8,w-20,10,s["accent"])
    if style["showText"]:
        label(style["label"],w/2,188,w-20,11)
    s["_lines"]=tuple(lines)
    return s
