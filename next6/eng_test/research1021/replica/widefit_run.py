"""widefit_run.py t0 t1 step tag -> fit/wide_<tag>.json: per-frame mercator+roll registration of the original (mask based)"""
import sys,os,json,math,numpy as np
t0,t1,st,tag=float(sys.argv[1]),float(sys.argv[2]),float(sys.argv[3]),sys.argv[4]
os.environ["NOSFXMATCH"]="1"; sys.argv=['ep_replica.py']; import ep_replica as R
import widefit as F
out=[]; prev=None
for t in np.arange(t0,t1+1e-6,st):
    cx,cy,s=R.cam.view(t); init=[math.degrees(cx),math.degrees(math.atan(math.sinh(cy))),math.log(s),1.0,0.0]
    a=F.orig(t); m=F.seamask(a); vm=F.valid(a); c0=F.cost(np.array(init+[0.0]),F.blur(m,2),vm,2)
    c,p=F.fit_roll(t,init)
    if prev is not None:                                   # also try starting from the previous frame's fit
        c2,p2=F.fit_roll(t,list(prev[:5])) if False else F.fit_roll(t,list(prev[:5]))
        if c2<c: c,p=c2,p2
    prev=p
    r=dict(t=round(float(t),2),cur=round(c0,4),cost=round(c,4),lon=round(float(p[0]),2),lat=round(float(p[1]),2),s=round(math.exp(p[2]),1),roll=round(float(p[5]),1),
           cur_lon=round(math.degrees(cx),2),cur_lat=round(math.degrees(math.atan(math.sinh(cy))),2),cur_s=round(s,1))
    print(r,flush=True); out.append(r)
json.dump(out,open(f'fit/wide_{tag}.json','w'),indent=0)
