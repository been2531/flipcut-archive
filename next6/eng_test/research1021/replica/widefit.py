"""widefit.py t1,t2,... -> fit/wide_<tag>.json : register the original's wide satellite frames against the world texture
by land/sea masks (robust to colour/labels). Model: screen = centre + (sx*dlon, -sy*(proj(lat)-proj(lat0))) with
proj = mercator blended toward equirect by k, plus optional curvature g (same model as GlobeEpisode).  Reports whether the
original is anisotropic (ax=sx/sy) and which family fits."""
import sys,os,json,math,subprocess,numpy as np
sys.path.insert(0,'/workspace/next6/eng_test/geo_template')
from PIL import Image,ImageFilter
SC=6; w,h=1080//SC,1920//SC; CY=880
M3='/workspace/next6/eng_test/remake/b1v3/maps3' if os.path.exists('/workspace/next6/eng_test/remake/b1v3/maps3') else None
import gt; M3=gt.M.M3
tex=np.asarray(Image.open(f"{M3}/world4.jpg").convert("RGB").resize((2048,2048),Image.LANCZOS)).astype(np.float32); n=2048
def seamask(a):
    r,g,b=a[...,0],a[...,1],a[...,2]; return ((b>r+12)&(b>g-18)&(np.maximum.reduce([r,g,b])<200)).astype(np.float32)
def _landmask():
    """sea mask of the texture from the country polygons (dark forests in the texture look like sea by colour); ice = land"""
    import skia,ggt_kit as K
    fn='fit/_landmask2048.npy'
    if os.path.exists(fn): return np.load(fn)
    p=K._GGTBase().land(); sf=skia.Surface(n,n); c=sf.getCanvas(); c.clear(skia.ColorWHITE)
    c.translate(n/2,n/2); c.scale(n/(2*math.pi),-n/(2*math.pi)); c.drawPath(p,skia.Paint(AntiAlias=True,Color=skia.ColorBLACK))
    a=sf.makeImageSnapshot().toarray()[...,0].astype(np.float32)/255
    rows=np.arange(n); my=np.pi-(rows+0.5)/n*2*np.pi; a[my<-1.62]=0            # Antarctica (lat < ~-63) counts as land
    np.save(fn,a); return a
TS=_landmask()
yy,xx=np.mgrid[0:h,0:w].astype(np.float32); X=(xx*SC+SC/2-540); Y=(CY-(yy*SC+SC/2))
def inv(p):
    lon0,lat0,ls,ax,k=p[:5]; rl=math.radians(p[5]) if len(p)>5 else 0.0; s=math.exp(ls); sx,sy=s*ax,s
    Xr=X*math.cos(rl)-Y*math.sin(rl); Yr=X*math.sin(rl)+Y*math.cos(rl)
    f=lambda la:(1-k)*np.log(np.tan(np.pi/4+np.clip(la,-1.45,1.45)/2))+k*la
    y0=f(math.radians(lat0)); lon=math.radians(lon0)+Xr/sx; yv=y0+Yr/sy
    # invert f numerically (monotone): Newton from mercator inverse
    la=2*np.arctan(np.exp(yv))-np.pi/2
    for _ in range(6):
        fp=(1-k)/np.cos(np.clip(la,-1.45,1.45))+k; la=np.clip(la-(f(la)-yv)/fp,-1.5,1.5)
    return lon,la
def render(p):
    lon,la=inv(p); my=np.log(np.tan(np.pi/4+np.clip(la,-1.45,1.45)/2))
    u=((lon+np.pi)%(2*np.pi))/(2*np.pi)*(n-1); v=np.clip((np.pi-my)/(2*np.pi)*(n-1),0,n-1)
    return TS[v.astype(int),u.astype(int)]
def blur(m,r=1.5): return np.asarray(Image.fromarray((m*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32)/255
def orig(t,src='orig.mp4'):
    raw=subprocess.run(['ffmpeg','-v','error','-ss',str(t),'-i',src,'-frames:v','1','-vf',f'scale={w}:{h}','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    return np.frombuffer(raw,np.uint8).reshape(h,w,3).astype(np.float32)
def valid(a):
    v=np.ones((h,w),np.float32); v[int(h*0.52):int(h*0.68)]=0          # caption band
    sat=a.max(-1)-a.min(-1); v[(sat>110)]=0                            # saturated flag cutouts
    return blur(v,0.1)>0.5
def cost(p,om,vm,r=1.5): return float(np.abs(blur(render(p),r)-om)[vm].mean())
def fit(t,init,free_ax=True,free_k=True,src='orig.mp4',iters=900):
    """coarse-to-fine bounded local search (blur 8 -> 4 -> 2 px) around init"""
    a=orig(t,src); m=seamask(a); vm=valid(a); rng=np.random.default_rng(int(t*100)); p=np.array(init,float); p0=p.copy()
    lo=p0-[15,15,0.6,0.45,0]; hi=p0+[15,15,0.6,0.6,1]
    for r,stp in ((8,[3,3,0.12,0.08,0.2]),(4,[1.5,1.5,0.06,0.04,0.1]),(2,[0.6,0.6,0.025,0.02,0.05])):
        om=blur(m,r); stp=np.array(stp)*[1,1,1,1 if free_ax else 0,1 if free_k else 0]; c=cost(p,om,vm,r)
        for it in range(iters//3):
            q=np.clip(p+rng.normal(size=5)*stp,lo,hi); cq=cost(q,om,vm,r)
            if cq<c: p,c=q,cq
    return cost(p,blur(m,2),vm,2),p
if __name__=="__main__":
    ts=[float(x) for x in sys.argv[1].split(',')]; tag=sys.argv[2]
    os.environ["NOSFXMATCH"]="1"; sys.argv=['ep_replica.py']; import ep_replica as R
    out=[]
    for t in ts:
        cx,cy,s=R.cam.view(t); init=[math.degrees(cx),math.degrees(math.atan(math.sinh(cy))),math.log(s),1.0,0.0]
        a=orig(t); om=blur(seamask(a),2); vm=valid(a); c0=cost(np.array(init),om,vm,2)
        ci,pi=fit(t,init,free_ax=False,free_k=False); ca,pa=fit(t,pi,free_ax=True,free_k=True)
        r=dict(t=t,cur=round(c0,4),iso=dict(cost=round(ci,4),lon=round(pi[0],2),lat=round(pi[1],2),s=round(math.exp(pi[2]),1)),
               aniso=dict(cost=round(ca,4),lon=round(pa[0],2),lat=round(pa[1],2),s=round(math.exp(pa[2]),1),ax=round(pa[3],3),k=round(pa[4],3)))
        print(r,flush=True); out.append(r)
    json.dump(out,open(f'fit/wide_{tag}.json','w'),indent=0)
def fit_roll(t,init,iters=1200,src='orig.mp4'):
    """mercator + roll (deg): coarse-to-fine bounded search, multi-start roll in {0,-15,+15}"""
    a=orig(t,src); m=seamask(a); vm=valid(a); best=None
    for r0 in (0.0,-15.0,15.0):
        rng=np.random.default_rng(abs(int(t*100)+int(r0)+100)); p=np.array(list(init[:5])+[r0],float); p0=p.copy()
        lo=p0-[18,18,0.7,0,0,25]; hi=p0+[18,18,0.7,0,0,25]
        for r,stp in ((8,[3,3,0.12,0,0,4]),(4,[1.5,1.5,0.06,0,0,2]),(2,[0.6,0.6,0.025,0,0,0.8])):
            om=blur(m,r); c=cost(p,om,vm,r)
            for it in range(iters//3):
                q=np.clip(p+rng.normal(size=6)*stp,lo,hi); cq=cost(q,om,vm,r)
                if cq<c: p,c=q,cq
        c=cost(p,blur(m,2),vm,2)
        if best is None or c<best[0]: best=(c,p)
    return best
