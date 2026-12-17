"""Importação local. Nenhum arquivo externo é resolvido pelo renderizador."""
import base64
import io
import re
import xml.etree.ElementTree as ET
from functools import lru_cache

import cairo
import gi
from PIL import Image
from defusedxml import ElementTree as Safe
gi.require_version("Rsvg", "2.0")
from gi.repository import Rsvg

MAX = 128 * 1024
TAGS = set("svg g path circle ellipse line polygon polyline rect".split())
ATTRS = set(("viewBox width height x y cx cy r rx ry x1 y1 x2 y2 d points fill stroke "
             "stroke-width stroke-linecap stroke-linejoin stroke-miterlimit fill-rule "
             "fill-opacity stroke-opacity opacity color transform").split())


def sanitize(data):
    if len(data) > 49152 or b"<!" in data or b"<?" in data.replace(b"<?xml ", b"", 1):
        raise ValueError("SVG complexo ou com declaração externa")
    root = Safe.fromstring(data, forbid_dtd=True)
    count = 0
    def rebuild(node, depth):
        nonlocal count
        count += 1
        tag = node.tag.removeprefix("{http://www.w3.org/2000/svg}")
        if tag not in TAGS or depth > 10 or count > 200 or (tag == "svg") != (depth == 0):
            raise ValueError("Elemento SVG não permitido")
        out = ET.Element(tag)
        for k, v in node.attrib.items():
            if k not in ATTRS or len(v)>24000 or not re.fullmatch(r"[a-zA-Z0-9.,#%+()\s-]+", v):
                raise ValueError("Atributo SVG não permitido")
            if "url" in v.lower() or "javascript" in v.lower():
                raise ValueError("Referência SVG não permitida")
            out.set(k,v)
        for sub in node:
            out.append(rebuild(sub,depth+1))
        return out
    clean = rebuild(root,0)
    clean.set("xmlns","http://www.w3.org/2000/svg")
    if "viewBox" not in clean.attrib:
        w,h = (float(clean.get(k,"0").removesuffix("px")) for k in ("width","height"))
        clean.set("viewBox",f"0 0 {w} {h}")
    x,y,w,h = map(float, clean.get("viewBox").replace(","," ").split())
    if not (0 < w <= 8192 and 0 < h <= 8192 and abs(x)<=8192 and abs(y)<=8192):
        raise ValueError("Área SVG inválida")
    return ET.tostring(clean,encoding="utf-8"), w/h


@lru_cache(maxsize=12)
def decode(uri):
    if not isinstance(uri,str) or len(uri)>175000:
        raise ValueError("Imagem muito grande")
    prefix, body = uri.split(",",1)
    data = base64.b64decode(body, validate=True)
    if len(data)>MAX:
        raise ValueError("Imagem excede 128 KiB")
    if prefix == "data:image/png;base64":
        with Image.open(io.BytesIO(data), formats=["PNG"]) as im:
            if im.width>2048 or im.height>2048 or im.width*im.height>2097152 or im.is_animated:
                raise ValueError("Resolução PNG excedida ou animação")
            im.load()
            im.thumbnail((904,904),Image.Resampling.LANCZOS)
            im = im.convert("RGBA")
            im.info.clear()
            buf = io.BytesIO()
            im.save(buf,"PNG")
        return cairo.ImageSurface.create_from_png(io.BytesIO(buf.getvalue()))
    if prefix != "data:image/svg+xml;base64":
        raise ValueError("Formato não permitido")
    safe, ratio = sanitize(data)
    w,h = max(1,round(904*min(ratio,1))),max(1,round(904*min(1/ratio,1)))
    out = cairo.ImageSurface(cairo.FORMAT_ARGB32,w,h)
    rect = Rsvg.Rectangle()
    rect.x = rect.y = 0
    rect.width,rect.height = w,h
    Rsvg.Handle.new_from_data(safe).render_document(cairo.Context(out),rect)
    return out
