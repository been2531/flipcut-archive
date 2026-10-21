"""Opt-in PNG prop icons (assets/icons_hf/*.png) for ggt_kit.Icon.

Nothing changes unless you call enable():
    import ggt_kit as K, icons_hf
    icons_hf.enable()                         # registers K.ICONS["hf:siren"], "hf:bunker", ... (all manifest icons)
    K.Icon(2.0, 5.0, "hf:siren", pos, size=90)
    icons_hf.enable(override={"bunker2": "bunker"})   # optional: make an existing vector name draw the PNG instead
Draw contract (same as vector ICONS): fn(cv, r, t, al, **kw), origin = icon centre, longest side = 2*r px.
kw: shadow=True (soft contact drop shadow like GGT props), shadow_a=0.45, anchor="center"|"bottom", tilt=deg, glow=None|(r,g,b)

Free 3D icon library (assets/icon_lib, Fluent 3D MIT + 3dicons CC0; search with assets/icon_lib/find.py):
    icons_hf.enable_lib()                     # registers K.ICONS["lib:police_car_light"], "lib:3dicons/clock", ... (all catalog icons)
    K.Icon(2.0, 5.0, "lib:money_bag", pos, size=120)
    icons_hf.enable_lib(override={"siren": "police_car_light"})   # make an existing name draw a library PNG
    icons_hf.lib_path("water_wave")           # absolute png path (bare names prefer the fluent source)
"""
import os,json,math,skia
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),"assets","icons_hf")
_IMG={}
def names():
    m=json.load(open(os.path.join(D,"manifest.json")))
    return [k for k,v in m["icons"].items() if v.get("status")=="ok"]
LIB=os.path.join(os.path.dirname(os.path.abspath(__file__)),"assets","icon_lib")
def _lib():
    import importlib.util
    sp=importlib.util.spec_from_file_location("icon_lib_find",os.path.join(LIB,"find.py")); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
def lib_path(name): return _lib().path(name)
def img(name):
    if name not in _IMG:
        p=name if os.path.isabs(name) else os.path.join(D,f"{name}.png")
        _IMG[name]=skia.Image.MakeFromEncoded(skia.Data.MakeFromFileName(p))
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
def _mk(name,**dk): return lambda cv,r,t,al,**kw: draw(cv,r,t,al,name,**{**dk,**kw})
DW=os.path.join(os.path.dirname(os.path.abspath(__file__)),"assets","icons_hf_web")     # Higgsfield Seedream 4.5 set (tools_icons_web.py)
def web_path(name): return os.path.join(DW,f"{name}.png")
def enable_web(prefix="hw:",shadow_a=0.25):
    """registers K.ICONS["hw:<name>"] from assets/icons_hf_web (baked soft contact shadow -> lighter drop shadow by default)"""
    import ggt_kit as K
    m=json.load(open(os.path.join(DW,"manifest.json")))
    for n,v in m["icons"].items():
        if v.get("status")=="ok": K.ICONS[prefix+n]=_mk(web_path(n),shadow_a=shadow_a)
    return [n for n,v in m["icons"].items() if v.get("status")=="ok"]
def enable(override=None,prefix="hf:"):
    import ggt_kit as K
    for n in names(): K.ICONS[prefix+n]=_mk(n)
    for vec,png in (override or {}).items(): K.ICONS[vec]=_mk(png)
    return sorted(prefix+n for n in names())
def enable_lib(override=None,prefix="lib:"):
    """Register every assets/icon_lib icon as K.ICONS[prefix+name] and K.ICONS[prefix+source/name]. Opt-in; nothing changes unless called."""
    import ggt_kit as K
    F=_lib(); out=[]
    for e in sorted(F.icons(),key=lambda e:e["source"]!="fluent"):      # fluent wins the bare name
        ap=os.path.join(LIB,e["path"]); full=prefix+e["source"]+"/"+e["name"]
        K.ICONS[full]=_mk(ap); out.append(full)
        if prefix+e["name"] not in K.ICONS: K.ICONS[prefix+e["name"]]=_mk(ap)
    for vec,name in (override or {}).items(): K.ICONS[vec]=_mk(F.path(name))
    return out
