"""Static examples drawn from synthetic call states, using the shipping renderer."""
import io
import sys
from pathlib import Path
import cairo
from PIL import Image
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"plugin"))
from fluxer import render as r, themes as t, dashboard
assets=root/"assets"
mint="#67E8BA"
paper="#ECEFF1"
themes=t.presets()

def canvas(w,h):
    global surface,c
    surface=cairo.ImageSurface(cairo.FORMAT_ARGB32,w,h)
    c=cairo.Context(surface)
    r.paint(c,"#14191B")
    c.paint()

def mark(x,y,size):
    c.save()
    c.translate(x,y)
    c.scale(size/100,size/100)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_width(9)
    for i,h in enumerate((10,34,57,22,41,15)):
        r.paint(c,paper if i==5 else mint)
        c.move_to(15+i*14,50-h/2)
        c.line_to(15+i*14,50+h/2)
        c.stroke()
    c.restore()

def save(name):
    surface.write_to_png(str(assets/name))

def tile(state,action="mic",theme="Clean",wide=False):
    style=t.style(themes[theme],t.visual({}),state)
    cfg=t.settings(dict(size="wide" if wide else "square"))
    return r.draw(action,wide,dashboard.compose(action,state,cfg,style,dashboard.SAMPLE,163))

def place(data,x,y,scale=1):
    image=cairo.ImageSurface.create_from_png(io.BytesIO(data))
    c.save()
    c.translate(x,y)
    c.scale(scale,scale)
    c.set_source_surface(image,0,0)
    c.paint()
    c.restore()

def title(label,x,y,width,size,color=paper):
    r.text(c,label,x,y,width,size,650,color,align="left")

canvas(256,256)
mark(0,0,256)
save("branding/logo.png")
for social in (False,True):
    canvas(1280,640 if social else 380)
    if social:
        c.translate(0,130)
    mark(51,34,88)
    title("LINUX     /     TAURILANZI     /     D200",160,79,550,21,mint)
    title("Fluxer Enhanced",58,178,690,78)
    title("Voice controls and call details on your deck",64,264,660,27)
    place(tile("micOn"),794,92)
    place(tile("audioOff","deaf"),1016,92)
    save("branding/social.png" if social else "branding/banner.png")
canvas(1140,885)
title("Eleven themes",42,58,600,40,mint)
for i,name in enumerate(themes):
    x,y=43+i%4*276,114+i//4*253
    place(tile("micOn",theme=name),x,y)
    title(name,x,y+220,232,20)
save("themes/gallery.png")
frames=[Image.open(io.BytesIO(tile(k))).convert("RGB") for k in ("micOn","micOff")]
frames[0].save(assets/"previews/mic.gif",save_all=True,append_images=frames[1:],duration=1900,loop=0)
