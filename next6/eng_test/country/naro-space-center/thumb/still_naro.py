"""thumbnail hero still: the 15-degree window wedge from Oenaro Island with Nuri flying inside it (rocket held at ~330 km)."""
import sys,os,importlib
G="/workspace/next6/eng_test/country/naro-space-center/ggt"; sys.path.insert(0,G); os.chdir(G); sys.argv=[G+"/ep_ggt.py"]
m=importlib.import_module("ep_ggt"); import gt
from PIL import Image
gt.M.caption=lambda *a,**k: None
T=19.6
keep=[]
for a in m.ep.actors:
    n=type(a).__name__
    if n in ("BigNum","CountryLabel","DistLine","StageDrop","SatRelease"): continue
    if n=="WindowFan": a.t1=T+5; a.od=0.01
    if n=="RocketFX": a.keys=[(0,330),(99,330)]; a.t0=T-1
    keep.append(a)
m.ep.actors=keep
v=m.V(*[float(x) for x in sys.argv[1:4]]) if len(sys.argv)>3 else m.V(127.95,32.6,1150)
m.ep.cam=lambda tt,v=v:("2d",v)
im=Image.fromarray(gt.M.to_np(m.ep.frame(T))[...,:3]); im.save("/workspace/next6/eng_test/country/naro-space-center/thumb/hero.png"); print("ok")
