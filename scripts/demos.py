"""Gera o catálogo local e as demonstrações usando o renderizador da tecla."""
from pathlib import Path
import sys, json, base64, io
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"plugin"
D=ROOT/"demos"
D.mkdir(exist_ok=True)
sys.path.insert(0,str(P))
from fluxer import render as r, themes as t, actions as a, dashboard, ACTIONS, VERSION
import cairo


def demo():
    fixed=t.presets()
    base={s:t.style(t.visual({}),t.visual({}),s) for s in t.LABELS}
    data=dict(version=VERSION,actions=ACTIONS,available=a.STATES,symbol=a.SYMBOL,modes=a.MODES,options=a.DEFAULTS,
              limits=a.LIMITS,bindings=a.BINDINGS,parts=a.PARTS,layout=a.LAYOUT,states=t.LABELS,ranges=t.NUM,base=base,fixed=fixed,icons={},frames={})
    for style in t.ENUMS["iconStyle"]:
        for kind in ["wave",*t.ICON]:
            surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,200,200)
            c=cairo.Context(surf)
            c.scale(2,2)
            r.paint(c,"#ffffff")
            r.vector(c,kind,style)
            data["icons"][kind+style]="data:image/png;base64,"+base64.b64encode(r.png(surf)).decode()
    def png(theme,state,size,action):
        s=t.style(fixed[theme],t.visual({}),state)
        cfg=t.settings(dict(size=size))
        return r.draw(action,size=="wide",dashboard.compose(action,state,cfg,s,dashboard.SAMPLE,163))
    for action,states in a.STATES.items():
        for state in states:
            for size in ("square","wide"):
                blob=png("Clean",state,size,action)
                if action in ("mic","deaf") and (action=="mic" or state.startswith("audio")):
                    (D/(state+"-"+size+".png")).write_bytes(blob)
                data["frames"][action+state+size]="data:image/png;base64,"+base64.b64encode(blob).decode()
        if action not in ("mic","deaf"):
            style=t.style(fixed["Clean"],t.visual({}),states[0])
            (P/(action+".png")).write_bytes(r.draw(action,False,style))
    for state,name in (("micOn","microphone"),("audioOn","headphones")):
        (P/(name+".png")).write_bytes((D/(state+"-square.png")).read_bytes())
    (P/"schema.js").write_text("window.fluxerSchema="+json.dumps(data,ensure_ascii=False,separators=(",",":"))+";\n")

    im=cairo.ImageSurface(cairo.FORMAT_ARGB32,1080,1052)
    c=cairo.Context(im)
    r.paint(c,"#232628")
    c.paint()
    def title(s,x,y,w=900,size=23,color="#eceff1"):
        r.text(c,s,x,y,w,size,600,color,align="left")
    title("Fluxer Enhanced",40,49,550,34,"#67e8ba")
    title("D200    /    "+VERSION,858,49,190,20)
    def tile(theme,state,size,x,y,scale=1):
        action="deaf" if state.startswith("audio") else "mic"
        image=cairo.ImageSurface.create_from_png(io.BytesIO(png(theme,state,size,action)))
        c.save()
        c.translate(x,y)
        c.scale(scale,scale)
        c.set_source_surface(image,0,0)
        c.paint()
        c.restore()
    for n,state in enumerate(list(t.LABELS)[:4]):
        x=40+n*267
        title(t.LABELS[state],x,106,212,18)
        tile("Clean",state,"square",x,135)
    for n,state in enumerate(("micOff","audioOn")):
        tile("Clean",state,"wide",40+n*534,356)
    for n,theme in enumerate([*t.NEW,"AMOLED"]):
        x,y=40+(n%3)*350,605+218*(n//3)
        title(theme,x,y,300,21,"#67e8ba")
        tile(theme,"micOn","square",x,y+25,.72)
        tile(theme,"audioOff","square",x+151,y+25,.72)
    im.write_to_png(str(D/"teclas.png"))
    im=cairo.ImageSurface(cairo.FORMAT_ARGB32,1040,1340)
    c=cairo.Context(im)
    r.paint(c,"#232628")
    c.paint()
    title("Fluxer Enhanced   /   "+VERSION,44,52,910,32,"#67e8ba")
    for i,action in enumerate(ACTIONS):
        y=92+i*246
        title(ACTIONS[action],44,y+24,248,19)
        title(t.LABELS[a.STATES[action][0]],44,y+58,230,16,"#bfc6c4")
        for x,size,state in ((290,"square",a.STATES[action][0]),(526,"wide",a.STATES[action][0])):
            img=cairo.ImageSurface.create_from_png(io.BytesIO(png("Clean",state,size,action)))
            c.set_source_surface(img,x,y)
            c.paint()
    im.write_to_png(str(D/"acoes.png"))
    html=(P/"inspector.html").read_text().replace('<link rel="stylesheet" href="inspector.css">','<style>'+(P/"inspector.css").read_text()+'</style>')
    for name in ("schema","fallback","inspector"):
        html=html.replace(f'<script src="{name}.js"></script>','<script>'+(P/(name+".js")).read_text()+'</script>')
    frames={}
    for theme in fixed:
        for action,states in a.STATES.items():
            for state in states:
                for size in ("square","wide"):
                    blob=png(theme,state,size,action)
                    frames[theme+action+state+size]="data:image/png;base64,"+base64.b64encode(blob).decode()
    switch='<label>Ação de exemplo<select id="demoAction">'+''.join(f'<option value="{k}">{v}</option>' for k,v in ACTIONS.items())+'</select></label>'
    (D/"inspector.html").write_text(html.replace('<body>','<body><script>window.fluxerDemo='+json.dumps(frames)+'</script>'+switch))

if __name__=="__main__":
    demo()
