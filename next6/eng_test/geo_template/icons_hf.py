"""Opt-in PNG prop icons (assets/icons_hf/*.png) for ggt_kit.Icon.

Nothing changes unless you call enable():
    import ggt_kit as K, icons_hf
    icons_hf.enable()                         # registers K.ICONS["hf:siren"], "hf:bunker", ... (all manifest icons)
    K.Icon(2.0, 5.0, "hf:siren", pos, size=90)
    icons_hf.enable(override={"bunker2": "bunker"})   # optional: make an existing vector name draw the PNG instead
Draw contract (same as vector ICONS): fn(cv, r, t, al, **kw), origin = icon centre, longest side = 2*r px.
kw: shadow=True (soft contact drop shadow like GGT props), shadow_a=0.45, anchor="center"|"bottom", tilt=deg, glow=None|(r,g,b)
"""
import os,json,math,skia
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),"assets","icons_hf")
_IMG={}
def names():
    m=json.load(open(os.path.join(D,"manifest.json")))
    return [k for k,v in m["icons"].items() if v.get("status")=="ok"]
def img(name):
    if name not in _IMG:
        _IMG[name]=skia.Image.MakeFromEncoded(skia.Data.MakeFromFileName(os.path.join(D,f"{name}.png")))
    return _IMG[name]
def draw(cv,r,t,al,name,shadow=True,shadow_a=0.45,anchor="center",tilt=0.0,glow=None,**_):
    im=img(name); w,h=im.width(),im.height(); s=2*r/max(w,h); dw,dh=w*s,h*s
    y0=-dh if anchor=="bottom" else -dh/2
    rect=skia.Rect.MakeXYWH(-dw/2,y0,dw,dh)
    cv.save()
    if tilt: cv.rotate(tilt)
    samp=skia.SamplingOptions(skia.FilterMode.kLinear,skia.MipmapMode.kLinear)
    if glow is not None:
        p=skia.Paint(ColorFilter=skia.ColorFilters.Blend(skia.Color(*glow),skia.BlendMode.kSrcIn),ImageFilter=skia.ImageFilters.Blur(r*0.12,r*0.12),Alphaf=0.8*al)
        cv.drawImageRect(im,rect,samp,p)
    if shadow:
        p=skia.Paint(ColorFilter=skia.ColorFilters.Blend(skia.ColorBLACK,skia.BlendMode.kSrcIn),ImageFilter=skia.ImageFilters.Blur(r*0.06,r*0.06),Alphaf=shadow_a*al)
        cv.save(); cv.translate(r*0.05,r*0.08); cv.drawImageRect(im,rect,samp,p); cv.restore()
    cv.drawImageRect(im,rect,samp,skia.Paint(Alphaf=al,AntiAlias=True))
    cv.restore()
def _mk(name): return lambda cv,r,t,al,**kw: draw(cv,r,t,al,name,**kw)
def enable(override=None,prefix="hf:"):
    import ggt_kit as K
    for n in names(): K.ICONS[prefix+n]=_mk(n)
    for vec,png in (override or {}).items(): K.ICONS[vec]=_mk(png)
    return sorted(prefix+n for n in names())
