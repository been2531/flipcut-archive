"""Fit our mercator view (cx,cy,s) to every 4fps frame of the original by land/sea mask matching.
usage: viewfit.py  -> fit/views.json  [{t, cx,cy,s, lon,lat, score, style}]"""
import sys,json,math,numpy as np,pickle
from PIL import Image,ImageDraw,ImageFilter
from multiprocessing import Pool
sys.path.insert(0,'/workspace/next6/eng_test/geo_template')
W,H,CY=1080,1920,880; R=12; w,h=W//R,H//R
def merc(lon,lat): lat=np.clip(lat,-85,85); return np.radians(lon),np.log(np.tan(np.pi/4+np.radians(lat)/2))
RINGS=pickle.load(open('fit/rings.pkl','rb'))   # list of (merc xy array, bbox)
def our_mask(cx,cy,s):
    im=Image.new('L',(w,h),0); d=ImageDraw.Draw(im)
    hw=W/2/s; vx0,vx1=cx-hw,cx+hw; vy1=cy+CY/s; vy0=cy-(H-CY)/s
    for xy,(x0,y0,x1,y1) in RINGS:
        if x1<vx0 or x0>vx1 or y1<vy0 or y0>vy1: continue
        if (x1-x0)*s<3 and (y1-y0)*s<3: continue
        X=(W/2+(xy[:,0]-cx)*s)/R; Y=(CY-(xy[:,1]-cy)*s)/R
        d.polygon(list(zip(X.tolist(),Y.tolist())),fill=255)
    return np.asarray(im.filter(ImageFilter.GaussianBlur(1.0)),np.float32)/255
def orig_mask(i):
    im=np.asarray(Image.open(f'orig_frames/f_{i:04d}.jpg').convert('RGB').resize((w,h),Image.BILINEAR)).astype(np.float32)
    r,g,b=im[...,0],im[...,1],im[...,2]
    parch=np.mean(np.abs(im-np.array([0x6D,0x82,0x80])).sum(-1)<45)>0.25
    if parch: sea=np.abs(im-np.array([0x6D,0x82,0x80])).sum(-1)<50
    else: sea=(b-r>18)&(b>=g-6)
    land=(~sea).astype(np.float32)
    wt=np.ones((h,w),np.float32); wt[int(h*0.66):int(h*0.75)]=0      # captions
    if not parch: wt[(r>200)&(g>200)&(b>200)]=0.2                      # white labels/ice
    lm=np.asarray(Image.fromarray((land*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0)),np.float32)/255
    return lm,wt,parch,float(sea.mean())
def cost(p,lm,wt):
    cx,cy,ls=p; m=our_mask(cx,cy,math.exp(ls)); return float((wt*(m-lm)**2).sum()/wt.sum())
def refine(p,lm,wt,steps=None,it=60):
    p=list(p); c=cost(p,lm,wt); s=math.exp(p[2]); st=steps or [60/s,60/s,0.08]
    for _ in range(it):
        imp=False
        for k in range(3):
            for sg in(1,-1):
                q=list(p); q[k]+=sg*st[k]; cq=cost(q,lm,wt)
                if cq<c-1e-6: p,c=q,cq; imp=True; break
        if not imp:
            st=[x*0.5 for x in st]
            if st[2]<0.004: break
    return p,c
def glob_search(i):
    lm,wt,parch,_=orig_mask(i); best=(9,None)
    for s in [260,420,700,1150,1900,3100,5000]:
        hw=W/2/s
        for lon in np.arange(-110,50,max(3,math.degrees(hw)*0.5)):
            for lat in np.arange(-55,70,max(2.5,math.degrees(hw)*0.4)):
                x,y=merc(lon,lat); c=cost((x,y,math.log(s)),lm,wt)
                if c<best[0]: best=(c,(float(x),float(y),math.log(s)))
    p,c=refine(best[1],lm,wt); return i,p,c
if __name__=="__main__":
    import glob
    if not __import__('os').path.exists('fit/rings.pkl'): pass
    N=len(glob.glob('orig_frames/f_*.jpg'))
    cuts=[float(x) for x in sys.argv[1].split(',')] if len(sys.argv)>1 else []
    # 1) global search on every 2nd frame (0.5 s) in parallel
    idx=list(range(1,N+1,2))
    with Pool(8) as pool: G=dict((i,(p,c)) for i,p,c in pool.map(glob_search,idx))
    json.dump({str(k):v for k,v in G.items()},open('fit/glob.json','w'))
    print('glob done',flush=True)
