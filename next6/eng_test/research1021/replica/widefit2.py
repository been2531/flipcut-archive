"""widefit2.py t0 t1 step tag : like widefit_run but pixels covered by the episode's flag cut-outs are excluded from the
land/sea cost (flag colours, e.g. France's navy band, read as sea).  -> fit/wide2_<tag>.json"""
import sys,os,json,math,numpy as np
t0,t1,st,tag=float(sys.argv[1]),float(sys.argv[2]),float(sys.argv[3]),sys.argv[4]
os.environ["NOSFXMATCH"]="1"; sys.argv=['ep_replica.py']; import ep_replica as R
import widefit as F, skia
n=F.n
def _excl(t):
    """texture-space mask (1 = cut-out country visible at t) rasterised from the Cutout shapes alive at t (dilated)"""
    sf=skia.Surface(n,n); c=sf.getCanvas(); c.clear(skia.ColorBLACK)
    c.translate(n/2,n/2); c.scale(n/(2*math.pi),-n/(2*math.pi))
    p=skia.Paint(AntiAlias=True,Color=skia.ColorWHITE,Style=skia.Paint.kStrokeAndFill_Style,StrokeWidth=0.012)
    k=0
    for a in R.EP_ACTORS if hasattr(R,'EP_ACTORS') else R.A:
        if type(a).__name__=="Cutout" and a.t0-0.2<=t<=a.t1+0.2:
            c.drawPath(a.shape if hasattr(a,'shape') else a.path,p); k+=1
    return sf.makeImageSnapshot().toarray()[...,0].astype(np.float32)/255,k
_cache={}
def fit_t(t,init):
    ex,k=_excl(t); TS0=F.TS
    oc=F.cost
    def cost(p,om,vm,r=1.5):
        lon,la=F.inv(p); my=np.log(np.tan(np.pi/4+np.clip(la,-1.45,1.45)/2))
        u=(((lon+np.pi)%(2*np.pi))/(2*np.pi)*(n-1)).astype(int); v=np.clip((np.pi-my)/(2*np.pi)*(n-1),0,n-1).astype(int)
        keep=vm&(ex[v,u]<0.5)
        return float(np.abs(F.blur(TS0[v,u],r)-om)[keep].mean())
    F.cost=cost
    try:
        a=F.orig(t); m=F.seamask(a); vm=F.valid(a); c0=cost(np.array(init+[0.0]),F.blur(m,2),vm,2)
        c,p=F.fit_roll(t,init)
    finally: F.cost=oc
    return c0,c,p,k
out=[]; prev=None
for t in np.arange(t0,t1+1e-6,st):
    cx,cy,s=R.cam.view(t); init=[math.degrees(cx),math.degrees(math.atan(math.sinh(cy))),math.log(s),1.0,0.0]
    c0,c,p,k=fit_t(t,init)
    if prev is not None:
        _,c2,p2,_=fit_t(t,list(prev[:5]))
        if c2<c: c,p=c2,p2
    prev=p
    r=dict(t=round(float(t),2),cur=round(c0,4),cost=round(c,4),lon=round(float(p[0]),2),lat=round(float(p[1]),2),s=round(math.exp(p[2]),1),roll=round(float(p[5]),1),ncut=k)
    print(r,flush=True); out.append(r)
json.dump(out,open(f'fit/wide2_{tag}.json','w'),indent=0)
