import json, os, sys, copy
from pathlib import Path
GGT=Path("/workspace/flipcut-archive/ggt_template")
sys.path.insert(0,str(GGT/"v2core")); sys.path.insert(0,str(GGT))
os.environ["GGT_EP"]="/workspace/work/fb_lite/ep"
import episode, comp, globe, render_lite as R
st,tl=episode.load_raw()
b=st["beats"][4]; tb=tl["beats"][4]
tb1=dict(tb,t0=0.0,t1=tb["t1"]-tb["t0"])
tb1["clauses"]=[dict(c,t0=max(0.0,c["t0"]-tb["t0"]),t1=c["t1"]-tb["t0"]) for c in tb["clauses"]]
t1=dict(tl,beats=[tb1],total=tb1["t1"])
s1=dict(st,beats=[b])
for lon in (-52.4,-52.5,-52.6,-52.7,-52.8):
  for lat in (3.3,3.5,3.7):
    cam=R.HoldCam(lon,lat,9.0); t=4.7
    comp.set_grade(s1); comp._PLAN.clear(); comp._PLAN_FOR=None; comp.ensure_plan(s1,t1,cam)
    c=globe.resolve(s1,t1,cam.at(t),t)
    items=comp.collect(s1,t1,c,t); comp.layout(items,c,t)
    bx=[x for k,l,x in comp.painted_bounds(items,c,t) if x]
    worst=0; pair=None
    for i in range(len(bx)):
      for j in range(i+1,len(bx)):
        a,d=bx[i],bx[j]
        ix=max(0,min(a[2],d[2])-max(a[0],d[0])); iy=max(0,min(a[3],d[3])-max(a[1],d[1]))
        if ix<=0 or iy<=0: continue
        o=ix*iy/min((a[2]-a[0])*(a[3]-a[1]),(d[2]-d[0])*(d[3]-d[1]))
        worst=max(worst,o)
    print(lon,lat,round(worst,3))
