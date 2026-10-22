"""thumbnail hero still: the airport island 5 km out at sea (island outline + 5 km line to the Senshu shore), plane departing."""
import sys,os,importlib
G="/workspace/next6/eng_test/country/kansai-airport/ggt"; sys.path.insert(0,G); os.chdir(G); sys.argv=[G+"/ep_ggt.py"]
m=importlib.import_module("ep_ggt"); import gt, ggt_fx as FX
from PIL import Image
gt.M.caption=lambda *a,**k: None
T=m.w("L05",8,0.4)
keep=[]
for a in m.ep.actors:
    tg=getattr(a,"tag","")
    if tg in ("build","d_shore"): keep.append(a)
    elif tg=="hook": a.t0=T-2; a.t1=T+5; keep.append(a)

m.ep.actors=keep
v=m.V(135.268,34.428,13)
m.ep.cam=lambda tt,v=v:("2d",v)
im=Image.fromarray(gt.M.to_np(m.ep.frame(T))[...,:3]); im.save("/workspace/next6/eng_test/country/kansai-airport/thumb/hero.png"); print("ok")
