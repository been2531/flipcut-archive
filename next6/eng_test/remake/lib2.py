import re, json, os, sys
sys.path.insert(0,"/workspace/lean_main/next6/eng_test/remake")
from lib import Ep, KP
import ig
def setup(slug,epfile):
    src=open(epfile).read(); L=eval(re.search(r"L=(\{.*?\})\n",src,re.S).group(1))
    e=Ep(slug,L,"",""); e.words(); OUT=f"{KP}/{e.A}"
    def P(name,im): ig.save(im,OUT+name); return dict(src=e.A+name,aspect=1080/1920)
    def CH(name,*a,**k): w=ig.chip_png(OUT+name,*a,**k); return e.A+name,w
    def LB(name,lines,**k): w=ig.label_png(OUT+name,lines,**k); return e.A+name,w
    return e,P,CH,LB
def pop(src,w,at,x,y,rot=0,until=None):
    d=dict(kind="img",src=src,w=w,at=at,keys=[dict(t=0,x=x,y=y,s=0.3,rot=rot),dict(t=0.2,x=x,y=y,s=1.0,rot=rot)])
    if until: d["until"]=until
    return d
def finish(e,version_dir):
    import shutil
    D=e.D; v=f"{D}/{e.slug.split('-')[0]}_v2.mp4"; shutil.copy(f"{D}/{e.slug}_en.mp4",v); shutil.copy(f"{D}/{e.slug}_en_contact.jpg",v.replace(".mp4","_contact.jpg"))
    r=json.load(open(f"{D}/result.json")); r["file"]=v; r["version"]="v2"; json.dump(r,open(f"{D}/result.json","w")); print("v2 ready",r)
