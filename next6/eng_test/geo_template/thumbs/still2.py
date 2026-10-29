import sys,os,importlib,json
HERE,mod,spec,out=sys.argv[1:5]   # spec: json list of [t, lon,lat,k] or [t]
sys.path.insert(0,HERE); os.chdir(HERE); sys.argv=[os.path.join(HERE,mod+".py")]
m=importlib.import_module(mod)
import gt
gt.M.caption=lambda *a,**k: None
from PIL import Image
orig=m.ep.cam
EX=os.environ.get('EXCL','').split(',')
if EX!=['']: m.ep.actors=[a for a in m.ep.actors if type(a).__name__ not in EX]
print(sorted(set(type(a).__name__ for a in m.ep.actors)))
if hasattr(m,'TL'): print({L:round(m.TL.a(L),2) for L in m.CAPS})
for i,sp in enumerate(json.loads(spec)):
    t=sp[0]
    if len(sp)>1:
        v=(m.V(*sp[1:4]) if hasattr(m,"V") else gt.M.mview(sp[1],sp[2],m.km(sp[3]))) if not isinstance(sp[1],list) else m.V(*m.loc2ll(*sp[1]),sp[2])
        m.ep.cam=lambda tt,v=v:("2d",v)
    else: m.ep.cam=orig
    im=Image.fromarray(gt.M.to_np(m.ep.frame(float(t)))[...,:3])
    iso=os.environ.get('OUTLINE_ISO')
    if iso:
        import numpy as np
        from PIL import ImageDraw,ImageFilter
        view=m.ep._view; rings=[]
        for r in gt.M.BYISO[iso]["rings"]:
            p=np.array([gt.scr(view,lo,la) for lo,la in r])
            if p.size and (p.max(0)-p.min(0)).max()>40: rings.append([tuple(q) for q in p])
        sh=Image.new('L',im.size,0); d=ImageDraw.Draw(sh)
        for r in rings: d.line(r+[r[0]],fill=200,width=8,joint='curve')
        sh=sh.filter(ImageFilter.GaussianBlur(7)); im=Image.composite(Image.new('RGB',im.size,(0,0,0)),im,sh.point(lambda v:int(v*0.55)).transform(im.size,Image.AFFINE,(1,0,0,0,1,-5)))
        ln=Image.new('L',im.size,0); d=ImageDraw.Draw(ln)
        for r in rings: d.line(r+[r[0]],fill=255,width=3,joint='curve')
        ln=ln.filter(ImageFilter.GaussianBlur(0.6)); im=Image.composite(Image.new('RGB',im.size,(250,250,246)),im,ln)
    im.save(out.replace("%",str(i))); print("saved",i,sp)
