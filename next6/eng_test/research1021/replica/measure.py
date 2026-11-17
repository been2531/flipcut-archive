"""measure.py -> qc/measure.json + qc/measure_*.jpg : original on-screen sizes of every text/icon element.
Original element mask = |orig(t_m) - orig(t0-0.12)| (pop-in diff; GGT holds the camera while props appear), restricted to a
window around our element; fallback colour masks (white text / dark serif). Sheets show orig crop (+detected box, red) and
ours (+our box, green) at the same scale so every number can be eyeballed and overridden in qc/size_override.json."""
import sys,os,json,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFilter
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
import ep_replica as E, qc_kit as Q
from PIL import ImageFilter as IF
def morph(m):
    im=Image.fromarray((m*255).astype(np.uint8)).filter(IF.MaxFilter(5)).filter(IF.MinFilter(5)).filter(IF.MinFilter(3)).filter(IF.MaxFilter(3)); return np.asarray(im)>127
ep=E.ep
V=subprocess.run(['ffmpeg','-v','error','-i','orig.mp4','-vf','fps=30,scale=540:960','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
OV=np.frombuffer(V,np.uint8).reshape(-1,960,540,3)
def of(t): return OV[min(len(OV)-1,max(0,int(round(t*30))))].astype(np.int16)
items=[]
for i,a in enumerate(ep.actors):
    k=Q.kind(a)
    if k not in("text","icon") and type(a).__name__ not in Q.SPLIT: continue
    if type(a).__name__=="DashMeasure" and not a.txt: continue
    tm=min(a.t0+0.6,(a.t1+a.t0)/2 if a.t1<1e8 else a.t0+0.6)
    items.append((i,tm))
res={}
ours_cache={}
for i,tm in items:
    fr=Q.collect(ep,[tm],caption=False,only={i})[0]
    for e in fr["els"]:
        if e["kind"] not in("text","icon"): continue
        a=ep.actors[i]; x0,y0,x1,y1=e["bbox"]; cx,cy=(x0+x1)/2/2,(y0+y1)/2/2; hw,hh=max(60,(x1-x0)*0.9)/2+20,max(50,(y1-y0)*0.9)/2+20   # half-res window
        A=of(tm); B=of(a.t0-0.12)
        wx0,wx1,wy0,wy1=int(max(0,cx-hw*1.5)),int(min(540,cx+hw*1.5)),int(max(0,cy-hh*1.6)),int(min(960,cy+hh*1.6))
        win=np.zeros(A.shape[:2],bool); win[wy0:wy1,wx0:wx1]=True
        nm=type(a).__name__; mx=A.max(-1); mn=A.min(-1)
        if e["kind"]=="text" and nm in("SerifText","YearText"): d=mx<75
        elif e["kind"]=="text" and nm!="GStamp": d=(mn>222)&(mx-mn<35)
        else:
            dd=np.abs(A-B).max(-1)>38; glob=dd[~win].mean(); d=dd if glob<0.06 else np.zeros_like(dd)
        m=morph(d&win); box=None
        if m.sum()>=25:
            ys,xs=np.nonzero(m); box=[int(xs.min()*2),int(ys.min()*2),int(xs.max()*2+2),int(ys.max()*2+2)]
        res[e["id"]]=dict(idx=i,t=round(tm,2),kind=e["kind"],ours=e["bbox"],orig=box,win=[wx0*2,wy0*2,wx1*2,wy1*2])
json.dump(res,open("qc/measure.json","w"),indent=0)
# sheets
ids=list(res); per=4
for si in range(0,len(ids),per):
    cells=[]
    for eid in ids[si:si+per]:
        r=res[eid]; x0,y0,x1,y1=r["win"]; t=r["t"]
        o=Image.fromarray(of(t).astype(np.uint8)).resize((1080,1920)).crop((x0,y0,x1,y1))
        subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i','ep/replica_DO_NOT_UPLOAD.mp4','-frames:v','1','/tmp/ms.jpg']); u=Image.open('/tmp/ms.jpg').convert('RGB').crop((x0,y0,x1,y1))
        for im,bb,col in((o,r["orig"],'red'),(u,r["ours"],'lime')):
            d=ImageDraw.Draw(im)
            for g in range(0,max(im.size),25): L=14 if g%100==0 else 6; d.line([(g,0),(g,L)],fill='yellow'); d.line([(0,g),(L,g)],fill='yellow')
            if bb: d.rectangle([bb[0]-x0,bb[1]-y0,bb[2]-x0,bb[3]-y0],outline=col,width=2)
        sc=min(1.0,470/max(o.size)); o=o.resize((int(o.width*sc),int(o.height*sc))); u=u.resize(o.size)
        c=Image.new('RGB',(o.width*2+4,o.height+28),'black'); c.paste(o,(0,28)); c.paste(u,(o.width+4,28)); d=ImageDraw.Draw(c)
        oh=(r["orig"][3]-r["orig"][1]) if r["orig"] else None; uh=r["ours"][3]-r["ours"][1]
        d.text((2,2),f"{eid[:34]} t{t}",fill='yellow'); d.text((2,14),f"orig h={oh} ours h={uh} x{sc:.2f}",fill='white'); cells.append(c)
    W_=sum(c.width for c in cells[:2])+12; rows=[cells[:2],cells[2:]]; Ht=sum(max([c.height for c in rw] or [0]) for rw in rows)
    sh=Image.new('RGB',(max(W_,sum(c.width for c in cells[2:])+12),Ht+4),'gray'); y=0
    for rw in rows:
        x=0
        for c in rw: sh.paste(c,(x,y)); x+=c.width+4
        y+=max([c.height for c in rw] or [0])+4
    sh.save(f"qc/measure_{si//per}.jpg",quality=85)
print(len(res),"elements")
