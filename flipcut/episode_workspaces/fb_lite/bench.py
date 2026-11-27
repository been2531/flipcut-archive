import json,os,sys,time
from pathlib import Path
GGT=Path("/workspace/flipcut-archive/ggt_template")
sys.path.insert(0,str(GGT/"v2core")); sys.path.insert(0,str(GGT))
os.environ["GGT_EP"]="/workspace/work/fb_lite/ep"
import episode, comp, globe, render_v2, gv2
import render_lite as R
st,tl=episode.load_raw()
def cut(i,t):
    b=st["beats"][i]; tb=tl["beats"][i]
    s1=dict(st,beats=[b]); tb1=dict(tb,t0=0.0,t1=tb["t1"]-tb["t0"])
    tb1["clauses"]=[dict(c,t0=max(0.0,c["t0"]-tb["t0"]),t1=c["t1"]-tb["t0"]) for c in tb["clauses"]]
    t1=dict(tl,beats=[tb1],total=tb1["t1"])
    cam=R.HoldCam(*b["cam"]["moves"][0][1:])
    return s1,t1,cam,t
for i in range(1,2):
    s1,t1,cam,t0=cut(i,0)
    t=time.time(); fr,_=render_v2.frame(s1,t1,cam,t0+1.0); print("frame1",round(time.time()-t,2),"s",fr.size)
    t=time.time(); fr,_=render_v2.frame(s1,t1,cam,t0+1.1); print("frame2",round(time.time()-t,2),"s")
