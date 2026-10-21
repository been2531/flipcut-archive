"""globefit.py -> fit/globe.json : fit (lon,lat,s,g) of the curved-earth camera to the original's wide shots (sat texture, low res)"""
import sys,os,json,math,subprocess,numpy as np
sys.path.insert(0,'/workspace/next6/eng_test/geo_template')
import gt, ggt_kit as K
from gt import M
from PIL import Image,ImageFilter
M.set_grade(os.environ.get("RGRADE","ggt2")) if False else None
SC=8; w,h=1080//SC,1920//SC
G=K._globe_tex(); tex=G["w"]; n=tex.shape[0]
yy,xx=np.mgrid[0:h,0:w].astype(np.float32); xx=xx*SC+SC/2; yy=yy*SC+SC/2
def lum(a): return np.asarray(Image.fromarray(a.astype(np.uint8)).convert('L').filter(ImageFilter.GaussianBlur(1.0))).astype(np.float32)
def edges(l): gx=np.zeros_like(l); gy=np.zeros_like(l); gx[:,1:-1]=l[:,2:]-l[:,:-2]; gy[1:-1]=l[2:]-l[:-2]; return np.hypot(gx,gy)
def render(lon,lat,s,g):
    view=(math.radians(lon),math.log(math.tan(math.pi/4+math.radians(lat)/2)),s)
    if g<0.01: lo=view[0]+(xx-540)/s; my=view[1]-(yy-M.CY)/s; ins=np.ones_like(xx,bool)
    else: lo,my,ins,Z,r,Rs=K.globe_inverse(view,g,xx,yy)
    c=K._bil(tex,(lo+np.pi)/(2*np.pi)*n,(np.pi-my)/(2*np.pi)*n); c[~ins]=8; return c
def orig(t):
    raw=subprocess.run(['ffmpeg','-v','error','-ss',str(t),'-i','orig.mp4','-frames:v','1','-vf',f'scale={w}:{h}','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    return np.frombuffer(raw,np.uint8).reshape(h,w,3).astype(np.float32)
def cost(o,p):
    mask=np.ones((h,w),bool); mask[int(h*0.55):int(h*0.66)]=False     # caption band
    eo,ep=edges(lum(o))[mask],edges(lum(p))[mask]; c=np.corrcoef(eo,ep)[0,1]
    return (1-c)+np.abs(o-p)[mask].mean()/255
if __name__=="__main__":
    os.environ["NOSFXMATCH"]="1"; sys.argv=['ep_replica.py']; import ep_replica as R
    out=[]
    for t in [float(x) for x in (sys.argv[1:] or "0.05,0.3,0.6,0.9,15.7,16.5,17.5,18.2,18.7,19.2,19.6,67.05,67.4,67.8,68.2,68.6,69.0".split(","))]:
        o=orig(t); cx,cy,s=R.cam.view(t); lon,lat=math.degrees(cx),math.degrees(math.atan(math.sinh(cy)))
        best=None
        for g in (0.0,0.35,0.7,1.0):
            x=np.array([lon,lat,math.log(s),g]); c=cost(o,render(lon,lat,s,g)); st=np.array([3.0,3.0,0.12,0.0])
            for it in range(260):
                y=x+np.random.default_rng(it).normal(size=4)*st*(1-it/300); y[3]=g if it<120 else min(1,max(0,x[3]+np.random.default_rng(it+999).normal()*0.12))
                cy_=cost(o,render(y[0],y[1],math.exp(y[2]),y[3]))
                if cy_<c: c,x=cy_,y
            if best is None or c<best[0]: best=(c,x)
        c,x=best; flatc=cost(o,render(lon,lat,s,0))
        r=dict(t=t,lon=round(float(x[0]),2),lat=round(float(x[1]),2),s=round(float(math.exp(x[2])),1),g=round(float(x[3]),2),cost=round(float(c),3),cur_cost=round(float(flatc),3))
        print(r,flush=True); out.append(r)
    json.dump(out,open('fit/globe.json','w'),indent=0)
