"""gap2.py ours.mp4 tag -> cmp/<tag>_gap2.json : improved per-second gap metric.
Grain is masked (median 5 + blur) before anything else. Three separate scores per second:
  struct = 1 - tolerant edge F1 (edges within 3 px count as matched)  -> layout/shape differences
  colour = chroma (Cb/Cr) mean abs diff of 20x20-block means / 20      -> grade / palette
  tone   = luma block-mean abs diff / 40                                -> brightness/contrast
gap2 = mean(struct, colour, tone), each clipped to [0,1]."""
import sys,subprocess,json,numpy as np
from PIL import Image,ImageFilter
W,H=180,320
def frames(path,fps=4):
    raw=subprocess.run(['ffmpeg','-v','error','-i',path,'-vf',f'fps={fps},scale={W}:{H}','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    return np.frombuffer(raw,np.uint8).reshape(-1,H,W,3)
def prep(a):
    im=Image.fromarray(a).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(1.2))
    return np.asarray(im.convert('YCbCr')).astype(np.float32)
def edges(y):
    gx=np.zeros_like(y); gy=np.zeros_like(y); gx[:,1:-1]=y[:,2:]-y[:,:-2]; gy[1:-1]=y[2:]-y[:-2]
    m=np.hypot(gx,gy); thr=max(12.0,np.percentile(m,85)); return m>thr
def dil(e,r=3): return np.asarray(Image.fromarray((e*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(2*r+1)))>0
def blk(x,b=20): h,w=x.shape[:2]; return x[:h//b*b,:w//b*b].reshape(h//b,b,w//b,b,-1).mean((1,3))
def score(a,b):
    A,B=prep(a),prep(b); ea,eb=edges(A[...,0]),edges(B[...,0])
    p=(eb&dil(ea)).sum()/max(1,eb.sum()); r=(ea&dil(eb)).sum()/max(1,ea.sum()); f=2*p*r/max(1e-6,p+r)
    ba,bb=blk(A),blk(B); col=np.abs(ba[...,1:]-bb[...,1:]).mean(); tone=np.abs(ba[...,0]-bb[...,0]).mean()
    return 1-f,min(1,col/20),min(1,tone/40)
if __name__=='__main__':
    ours,tag=sys.argv[1],sys.argv[2]; A=frames('orig.mp4'); B=frames(ours); n=min(len(A),len(B)); rows=[]
    for s in range(n//4):
        sc=np.array([score(A[i],B[i]) for i in range(s*4,s*4+4)]).mean(0)
        rows.append(dict(sec=s,struct=round(float(sc[0]),3),colour=round(float(sc[1]),3),tone=round(float(sc[2]),3),gap2=round(float(sc.mean()),3)))
    json.dump(rows,open(f'cmp/{tag}_gap2.json','w'),indent=0)
    m={k:round(float(np.mean([r[k] for r in rows])),3) for k in ('struct','colour','tone','gap2')}
    print(tag,m,'worst',[(r['sec'],r['gap2']) for r in sorted(rows,key=lambda r:-r['gap2'])[:8]])
