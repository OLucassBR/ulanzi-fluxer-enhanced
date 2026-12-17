"""PNG nativo dos dois formatos. A prévia e o dispositivo usam a mesma função."""
from functools import lru_cache
import base64
import io
import math
import sys
import cairo
import gi
gi.require_version("Pango","1.0")
gi.require_version("PangoCairo","1.0")
from gi.repository import Pango, PangoCairo
from PIL import Image, ImageFilter
from .images import decode
from .actions import SYMBOL
from . import ACTIONS

TAU=math.tau


def rgb(code):
    return tuple(int(code[i:i+2],16)/255 for i in (1,3,5))


def paint(c,code,opacity=1):
    c.set_source_rgba(*rgb(code),opacity)


def rect(c,x,y,w,h,r):
    r=min(r,w/2,h/2)
    c.new_sub_path()
    for i,(cx,cy) in enumerate(((x+w-r,y+r),(x+w-r,y+h-r),(x+r,y+h-r),(x+r,y+r))):
        c.arc(cx,cy,r,(i-1)*TAU/4,i*TAU/4)
    c.close_path()


def disk(c,x,y,r):
    c.new_sub_path()
    c.arc(x,y,r,0,TAU)
    c.fill()


def line(c,*points):
    c.move_to(*points[:2])
    for i in range(2,len(points),2):
        c.line_to(*points[i:i+2])
    c.stroke()


def vector(c,kind,style="outline"):
    rounded=style=="rounded"
    def shell():
        if style=="filled":
            c.fill_preserve()
        c.stroke()
    c.set_line_width(10 if rounded else 8)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    if kind.startswith("mic"):
        rect(c,34,8,32,54,16)
        shell()
        c.arc(50,46,30,0,math.pi)
        c.stroke()
        line(c,50,77,50,92)
        line(c,36,92,64,92)
    elif kind.startswith("phones"):
        c.arc(50,51,39,math.pi,TAU)
        c.line_to(89,70)
        c.stroke()
        for x in (11,68):
            rect(c,x,48,21,39,10 if rounded else 6)
            shell()
    elif kind=="channel":
        c.move_to(10,36)
        for x,y in ((27,36),(48,17),(48,83),(27,64),(10,64)):
            c.line_to(x,y)
        c.close_path()
        shell()
        for r in (20,36):
            c.arc(55,50,r,-.85,.85)
            c.stroke()
    elif kind=="summary":
        if style=="filled":
            disk(c,50,50,47)
            c.set_operator(cairo.OPERATOR_CLEAR)
        for y in (39,68):
            c.move_to(20,y)
            c.curve_to(32,y-35,60,y+25,78,y-8)
            c.stroke()
    elif kind=="clock":
        c.arc(50,50,38,0,TAU)
        shell()
        if style=="filled":
            c.set_operator(cairo.OPERATOR_CLEAR)
        line(c,50,26,50,51,66,61)
    elif kind=="alert":
        line(c,50,10,95,87,5,87,50,10)
        line(c,50,38,50,57)
        disk(c,50,73,4)
    elif kind=="power":
        c.arc(50,53,36,-1.05,math.pi+1.05)
        c.stroke()
        line(c,50,9,50,48)
    elif kind=="call":
        c.move_to(8,60)
        c.curve_to(12,24,88,24,92,60)
        c.line_to(72,70)
        c.line_to(64,53)
        c.line_to(36,53)
        c.line_to(28,70)
        c.close_path()
        c.stroke()
    elif kind=="offline":
        for r in (22,44,66):
            c.arc(50,86,r,-2.27,-.87)
            c.stroke()
        disk(c,50,86,4)
    else:
        for i,h in enumerate((15,43,78,48,24)):
            line(c,14+18*i,50-h/2,14+18*i,50+h/2)
    if kind.endswith("Off") or kind=="offline":
        c.save()
        c.set_operator(cairo.OPERATOR_CLEAR)
        c.set_line_width(20 if rounded else 18)
        line(c,10,10,90,90)
        c.restore()
        line(c,10,10,90,90)


def asset(c,uri,w,h,cover=False,tint=None):
    surface=decode(uri)
    sw,sh=surface.get_width(),surface.get_height()
    factor=(max if cover else min)(w/sw,h/sh)
    c.save()
    c.translate((w-sw*factor)/2,(h-sh*factor)/2)
    c.scale(factor,factor)
    if tint:
        paint(c,tint)
        c.mask_surface(surface)
    else:
        c.set_source_surface(surface)
        c.paint()
    c.restore()


def text(c,string,x,y,width,size,weight,colour,font="Inter",spacing=0,align="center",digits=False):
    if not string:
        return
    layout=PangoCairo.create_layout(c)
    layout.set_text(string,-1)
    desc=Pango.FontDescription()
    desc.set_family(font or "Sans")
    desc.set_weight(min((Pango.Weight.THIN,Pango.Weight.ULTRALIGHT,Pango.Weight.LIGHT,
                         Pango.Weight.NORMAL,Pango.Weight.MEDIUM,Pango.Weight.SEMIBOLD,
                         Pango.Weight.BOLD,Pango.Weight.ULTRABOLD,Pango.Weight.HEAVY,
                         Pango.Weight.ULTRAHEAVY), key=lambda w:abs(int(w)-weight)))
    attrs=Pango.AttrList()
    if digits:
        attrs.insert(Pango.attr_font_features_new("tnum=1, kern=0"))
    else:
        attrs.insert(Pango.attr_letter_spacing_new(int(spacing*Pango.SCALE)))
    layout.set_attributes(attrs)
    desc.set_absolute_size(size*Pango.SCALE)
    layout.set_font_description(desc)
    if digits:
        # Mesmas células inclusive quando a fonte não oferece algarismos tabulares.
        while True:
            widths={}
            for char in "0123456789:":
                layout.set_text(char,-1)
                widths[char],h=layout.get_pixel_size()
            cell=max(widths[str(i)] for i in range(10))
            slots=[widths[":"] if char==":" else cell for char in string]
            total=sum(slots)+(len(string)-1)*spacing
            if total<=width or size<=8:
                break
            size=max(8,min(size-1,int(size*width/total)))
            desc.set_absolute_size(size*Pango.SCALE)
            layout.set_font_description(desc)
        pos=x+{"left":0,"center":(width-total)/2,"right":width-total}[align]
        paint(c,colour)
        for char,slot in zip(string,slots):
            layout.set_text(char,-1)
            c.move_to(pos+(slot-widths[char])/2,y-h/2)
            PangoCairo.show_layout(c,layout)
            pos+=slot+spacing
        return
    w,h=layout.get_pixel_size()
    if w>width:
        desc.set_absolute_size(max(8,size*width/w)*Pango.SCALE)
        layout.set_font_description(desc)
        layout.set_ellipsize(Pango.EllipsizeMode.END)
        layout.set_width(width*Pango.SCALE)
        w,h=layout.get_pixel_size()
    offset={"left":0,"center":(width-w)/2,"right":width-w}[align]
    c.move_to(x+offset,y-h/2)
    paint(c,colour)
    PangoCairo.show_layout(c,layout)


def png(surface):
    out=io.BytesIO()
    surface.write_to_png(out)
    return out.getvalue()


def draw(action,wide,s):
    w,h=(452 if wide else 196),196
    surface=cairo.ImageSurface(cairo.FORMAT_ARGB32,w,h)
    c=cairo.Context(surface)
    rect(c,0,0,w,h,s["radius"])
    c.clip()
    bg=s["background"]
    if s["showBack"] and bg!="transparent":
        if bg=="image" and s["photo"]:
            asset(c,s["photo"],w,h,True)
        else:
            paint(c,s["bg"])
            if bg=="gradient":
                a=math.radians(s["angle"])
                x,y=math.cos(a),math.sin(a)
                half=(abs(x)*w+abs(y)*h)/2
                gradient=cairo.LinearGradient(w/2-x*half,h/2-y*half,w/2+x*half,h/2+y*half)
                gradient.add_color_stop_rgb(0,*rgb(s["bg"]))
                gradient.add_color_stop_rgb(1,*rgb(s["end"]))
                c.set_source(gradient)
            c.paint()
    accent=s["accent"]
    iz=s["iconSize"]
    captions=s["showTag"] or s["showText"]
    ix=(96 if wide and captions else w/2)+s["x"]
    iy=(94 if not wide and captions else 98)+s["y"]
    if s["showHalo"]:
        g=cairo.RadialGradient(ix,iy,2,ix,iy,iz*1.38)
        g.add_color_stop_rgba(0,*rgb(accent),s["glow"]/100)
        g.add_color_stop_rgba(1,*rgb(accent),0)
        c.set_source(g)
        c.paint()
        paint(c,accent,.20)
        c.set_line_width(1.2)
        c.arc(ix,iy,iz*.68,0,TAU)
        c.stroke()
        paint(c,accent,.55)
        c.set_line_width(2)
        c.arc(ix,iy,iz*.68,-.50,.50)
        c.stroke()
        c.arc(ix,iy,iz*.68,math.pi-.50,math.pi+.50)
        c.stroke()
    for kind,content,x,y,width,size,ink,font,weight in s.get("_lines",()):
        if kind in ("text","time"):
            text(c,content,x-width/2,y,width,size,weight,ink,font,s["spacing"],s["align"],digits=kind=="time")
        else:
            c.save()
            c.translate(x-size/2,y-size/2)
            c.scale(size/100,size/100)
            paint(c,ink)
            c.push_group()
            vector(c,kind,s["iconStyle"])
            c.pop_group_to_source()
            c.paint()
            c.restore()
    if s["showIcon"]:
        layer=cairo.ImageSurface(cairo.FORMAT_ARGB32,w,h)
        d=cairo.Context(layer)
        d.translate(ix,iy)
        d.rotate(math.radians(s["rotation"]))
        d.scale(iz/100,iz/100)
        d.translate(-50,-50)
        paint(d,accent)
        if s["icon"]=="custom" and s["image"]:
            asset(d,s["image"],100,100,tint=accent if s["tint"] else None)
        else:
            kind=s["icon"]
            if kind=="action":
                kind=SYMBOL[action]
            vector(d,kind,s["iconStyle"])
        alpha=s["opacity"]/100
        if s["showShadow"] and s["shadow"]:
            # Apenas a máscara alfa entra no desfoque.
            layer.flush()
            channel=3 if sys.byteorder=="little" else 0
            alpha_bytes=bytes(layer.get_data())[channel::4]
            mask=Image.frombytes("L",(w,h),alpha_bytes).filter(ImageFilter.GaussianBlur(s["blur"]))
            buf=bytearray(mask.tobytes())
            shadow=cairo.ImageSurface.create_for_data(buf,cairo.FORMAT_A8,w,h,w)
            paint(c,accent,alpha*s["shadow"]/100)
            c.mask_surface(shadow,0,3)
        c.set_source_surface(layer)
        c.paint_with_alpha(alpha)
    if s["showTag"]:
        tag="ÁUDIO" if action=="deaf" else ACTIONS[action].upper()
        if wide:
            text(c,tag,180,59,230,15,700,accent,spacing=2.3)
        else:
            text(c,tag,18,22,160,12,700,accent,spacing=1.6)
    if s["showDot"]:
        x,y=(414,32) if wide else (w-23,22)
        paint(c,accent,.14)
        disk(c,x,y,s["dotSize"]*.93)
        paint(c,accent)
        disk(c,x,y,s["dotSize"]*.5)
    if s["showText"]:
        text(c,s["label"],(169 if wide else 12)+s["tx"],(109 if wide else 168)+s["ty"],
             257 if wide else 172,round(s["fontSize"]*(1.5 if wide else 1)),s["weight"],
             s["color"],s["font"],s["spacing"],s["align"])
    b=s["border"]
    if s["showBorder"] and b:
        rect(c,b/2,b/2,w-b,h-b,max(0,s["radius"]-b/2))
        paint(c,s["borderColor"])
        c.set_line_width(b)
        c.stroke()
    return png(surface)


@lru_cache(maxsize=24)
def cached(action,wide,fields):
    return "data:image/png;base64,"+base64.b64encode(draw(action,wide,dict(fields))).decode()


def frame(action,size,style):
    return cached(action,size=="wide",tuple(sorted(style.items())))
