"""streak_qc.py: vertical streak / seam detector for map frames.
streak_score(rgb) -> dict(v=vertical-streak energy, h=horizontal, sea_frac) on the SEA area:
  luma at 540x960 -> horizontal high-pass (x minus 9-px box) -> vertical box average (41 px) keeps only vertically coherent
  structure (streaks, tile seams) and cancels isotropic texture/noise; RMS over sea pixels.  h is the same with axes swapped.
CLI: python streak_qc.py ours.mp4 orig.mp4 [fps] -> per-second v/h for both + flagged seconds (ours_v > max(1.5*orig_v, orig_v+0.25) when sea area matches within 0.6-1.6x, else ours_v>1.0; frames with <5% sea skipped)."""
import sys,json,subprocess,numpy as np
from PIL import Image
W2,H2=540,960
def _box(a,k,ax):
    c=np.cumsum(np.pad(a,[(k,k) if i==ax else (0,0) for i in range(a.ndim)],mode='edge'),axis=ax)
    sl=lambda s,e:tuple(slice(s,e) if i==ax else slice(None) for i in range(a.ndim))
    c=np.concatenate([np.zeros_like(c[sl(0,1)]),c],axis=ax); n=a.shape[ax]
    return (c[sl(2*k+1,2*k+1+n)]-c[sl(0,n)])/(2*k+1)
def seamask(rgb):
    r,g,b=[rgb[...,i].astype(np.int32) for i in range(3)]; return (b>r+28)&(b>g-12)&(rgb.max(-1)<200)          # clearly-blue open water only
def streak_score(rgb,mask=None):
    im=np.asarray(Image.fromarray(rgb).resize((W2,H2),Image.BILINEAR)).astype(np.float32); L=im@np.array([0.299,0.587,0.114],np.float32)
    m=seamask(im.astype(np.uint8)) if mask is None else mask
    m=_box(m.astype(np.float32),21,0); m=_box(m,5,1)>0.999                       # erode to the filter support (+-20 rows, +-4 cols): a coast/caption/label edge can never leak into v
    hx=L-_box(L,4,1); v=_box(hx,20,0)                                           # vertical streaks
    hy=L-_box(L,4,0); h=_box(hy,20,1)                                           # horizontal streaks
    r,g,b=im[...,0],im[...,1],im[...,2]; ld=(b<r+5)&(im.max(-1)<225)&(im.max(-1)-im.min(-1)>18)                  # natural land (no white text/flags' white)
    ld=_box(ld.astype(np.float32),21,0); ld=_box(ld,5,1)>0.999
    out=dict(sea_frac=round(float(m.mean()),3),land_frac=round(float(ld.mean()),3))
    out.update(v=round(float(np.sqrt((v[m]**2).mean())),3) if m.sum()>=2000 else None,h=round(float(np.sqrt((h[m]**2).mean())),3) if m.sum()>=2000 else None)
    out.update(vl=round(float(np.sqrt((v[ld]**2).mean())),3) if ld.sum()>=2000 else None,hl=round(float(np.sqrt((h[ld]**2).mean())),3) if ld.sum()>=2000 else None)
    return out
def frames(path,fps=2):
    raw=subprocess.run(['ffmpeg','-v','error','-i',path,'-vf',f'fps={fps},scale={W2}:{H2}','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    return np.frombuffer(raw,np.uint8).reshape(-1,H2,W2,3)
if __name__=="__main__":
    ours=sys.argv[1]; ref=sys.argv[2] if len(sys.argv)>2 and sys.argv[2]!="-" else None; fps=float(sys.argv[3]) if len(sys.argv)>3 else 2
    A=frames(ours,fps); B=frames(ref,fps) if ref else None; rows=[]
    for i in range(len(A)):
        r=dict(t=round(i/fps,2),ours=streak_score(A[i]))
        if B is not None and i<len(B): r["ref"]=streak_score(B[i])
        rows.append(r)
    def flag(r):
        o=r["ours"]["v"]
        if o is None or r["ours"]["sea_frac"]<0.05: return False      # too little sea to judge
        R=r.get("ref")
        if R and R["v"] is not None and 0.6<=r["ours"]["sea_frac"]/max(R["sea_frac"],1e-3)<=1.6:   # same composition -> relative
            return o>max(1.5*R["v"],R["v"]+0.25)
        return o>1.0
    fl=[r["t"] for r in rows if flag(r)]
    vs=[r["ours"]["v"] for r in rows if r["ours"]["v"] is not None]; rs=[r["ref"]["v"] for r in rows if "ref" in r and r["ref"]["v"] is not None]
    vl=[r['ours']['vl'] for r in rows if r['ours'].get('vl') is not None]
    print(json.dumps(dict(n=len(rows),ours_vl_median=round(float(np.median(vl)),3) if vl else None,ours_v_median=round(float(np.median(vs)),3) if vs else None,ref_v_median=round(float(np.median(rs)),3) if rs else None,flagged=fl)))
    out=sys.argv[4] if len(sys.argv)>4 else None
    if out: json.dump(rows,open(out,"w"),indent=0)
