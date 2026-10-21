"""streak_qc.py: vertical streak / seam detector for map frames.
streak_score(rgb) -> dict(v=vertical-streak energy, h=horizontal, sea_frac) on the SEA area:
  luma at 540x960 -> horizontal high-pass (x minus 9-px box) -> vertical box average (41 px) keeps only vertically coherent
  structure (streaks, tile seams) and cancels isotropic texture/noise; RMS over sea pixels.  h is the same with axes swapped.
land_steps(rgb) -> long straight land seams (swath/mosaic bands), flagged when > 8 (and > ref+3).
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

def land_steps_v1(rgb,angles=tuple(range(-24,25,4)),win=30,d=4,minblk=4):
    """long straight low-frequency luminance/colour STEPS on land (satellite swath / mosaic seams).
    Shear the frame by each angle; in row blocks of 2*win+1 rows average luma/chroma over land only; signed step across +-d px;
    per column take the MEDIAN signed step over all land blocks (needs >= minblk blocks): a straight seam crossing the whole land
    area keeps its sign and survives, coasts/rivers/fields that appear in a few blocks do not. Score = max |median step| (8-bit)."""
    im=np.asarray(Image.fromarray(rgb).resize((W2,H2),Image.BILINEAR)).astype(np.float32)
    r,g,b=im[...,0],im[...,1],im[...,2]; L=im@np.array([0.299,0.587,0.114],np.float32); Cb=(b-L)*0.6; Cr=(r-L)*0.6
    sat=im.max(-1)-im.min(-1)
    ld=(b<g+4)&(b<r+20)&(g>=r-30)&(im.max(-1)<190)&(im.max(-1)>25)&(sat>10)&(sat<90)       # vegetated/bare land; no sea, white text, flags, yellow rings
    ld=_box(_box(ld.astype(np.float32),3,0),3,1)>0.999                                       # stay 3 px away from anything else (edges/shadows)
    best=(0.0,0,[])
    yy=np.arange(H2)[:,None]; xx=np.arange(W2)[None,:]; cs=np.arange(win,H2-win,2*win+1)
    for a in angles:
        sh=np.round(np.tan(np.radians(a))*(yy-H2/2)).astype(int); ix=np.clip(xx+sh,0,W2-1); ok=(xx+sh>=0)&(xx+sh<W2)
        M=(ld[yy,ix]&ok).astype(np.float32); cov=_box(M,win,0)[cs]; va=cov>0.85; va=va&np.roll(va,-d,1)&np.roll(va,d,1); va[:,:d+1]=False; va[:,-d-1:]=False
        St=[]
        for ch in (L,Cb,Cr):
            V=_box(ch[yy,ix]*M,win,0)[cs]/np.maximum(cov,1e-3); St.append(np.roll(V,-d,1)-np.roll(V,d,1))
        n=va.sum(0); good=n>=minblk
        if not good.any(): continue
        med=[np.nan_to_num(np.nanmedian(np.where(va,S_,np.nan)[:,good],axis=0)) for S_ in St]; med=[np.pad(m_,(0,0)) for m_ in med]
        full=[np.zeros(W2,np.float32) for _ in St]
        for f_,m_ in zip(full,med): f_[good]=m_
        med=full
        mag=np.sqrt(med[0]**2+med[1]**2+med[2]**2)
        pk=[]; m2=mag.copy()                                   # parallel seams: sum of the 3 strongest separated peaks above a 6-level floor
        for _ in range(3):
            x=int(m2.argmax()); pk.append(float(m2[x])); m2[max(0,x-15):x+16]=0
        sc=sum(max(0.0,v-6.0) for v in pk)
        if sc>best[0]: best=(round(sc,2),a,[round(v,1) for v in pk])
    return dict(step=best[0],step_ang=best[1],step_peaks=best[2])
def land_steps(rgb,angles=tuple(range(-24,25,4)),win=30,d=3,minblk=6,agree=0.75):
    im=np.asarray(Image.fromarray(rgb).resize((W2,H2),Image.BILINEAR)).astype(np.float32)
    r,g,b=im[...,0],im[...,1],im[...,2]; L=im@np.array([0.299,0.587,0.114],np.float32); Cb=(b-L)*0.6; Cr=(r-L)*0.6
    sat=im.max(-1)-im.min(-1)
    ld=(b<g+4)&(b<r+20)&(g>=r-30)&(im.max(-1)<190)&(im.max(-1)>25)&(sat>10)&(sat<90)
    ld=_box(_box(ld.astype(np.float32),3,0),3,1)>0.999
    """v2 (pass 10): long STRAIGHT low-frequency luminance/colour steps on land = satellite swath/mosaic seams.
    Shear by each angle; 61-row blocks; land-only block means of luma/chroma; signed step across +-3 px. Per column take the median step
    over >=6 land blocks (>=360 px of 960) AND require >=70% of those blocks to agree with it (projection >0.5): a straight seam crossing
    the land keeps its sign everywhere; natural rainforest/savanna edges, rivers, flags and coasts do not. Score = sum of the 3 strongest
    separated peaks above 5 (8-bit). Validated: French Guiana 13.9 s pass9 18.2 / pass7 27.3 vs original 0.0 and pass10 3.6."""
    best=(0.0,0,[]); yy=np.arange(H2)[:,None]; xx=np.arange(W2)[None,:]; cs=np.arange(win,H2-win,2*win+1)
    for a in angles:
        sh=np.round(np.tan(np.radians(a))*(yy-H2/2)).astype(int); ix=np.clip(xx+sh,0,W2-1); ok=(xx+sh>=0)&(xx+sh<W2)
        M=(ld[yy,ix]&ok).astype(np.float32); cov=_box(M,win,0)[cs]; va=cov>0.85; va=va&np.roll(va,-d,1)&np.roll(va,d,1); va[:,:d+8]=False; va[:,-d-8:]=False
        St=np.stack([np.roll(V,-d,1)-np.roll(V,d,1) for V in (_box(ch[yy,ix]*M,win,0)[cs]/np.maximum(cov,1e-3) for ch in (L,Cb,Cr))],-1)  # blocks x W x 3
        n=va.sum(0); good=n>=minblk
        if not good.any(): continue
        Sn=np.where(va[...,None],St,np.nan); med=np.nan_to_num(np.nanmedian(Sn[:,good],axis=0))    # good x 3
        mm=(med**2).sum(-1)
        dot=np.nansum(Sn[:,good]*med[None],-1)/np.maximum(mm,1e-6)                                   # projection of each block on the median step
        ag=((dot>0.5)&va[:,good]).sum(0)/np.maximum(n[good],1)                                        # straight seam: nearly every block agrees
        mag=np.zeros(W2,np.float32); mag[good]=np.sqrt(mm)*(ag>=agree)
        pk=[]; px=[]; m2=mag.copy()
        for _ in range(3):
            x=int(m2.argmax()); pk.append(float(m2[x])); px.append(x); m2[max(0,x-15):x+16]=0
        sc=sum(max(0.0,v-5.0) for v in pk)
        if sc>best[0]: best=(round(sc,2),a,[round(v,1) for v in pk],px)
    return dict(step=best[0],step_ang=best[1],step_peaks=best[2],step_x=(best[3] if len(best)>3 else []))
def frames(path,fps=2):
    raw=subprocess.run(['ffmpeg','-v','error','-i',path,'-vf',f'fps={fps},scale={W2}:{H2}','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    return np.frombuffer(raw,np.uint8).reshape(-1,H2,W2,3)
if __name__=="__main__":
    ours=sys.argv[1]; ref=sys.argv[2] if len(sys.argv)>2 and sys.argv[2]!="-" else None; fps=float(sys.argv[3]) if len(sys.argv)>3 else 2
    A=frames(ours,fps); B=frames(ref,fps) if ref else None; rows=[]
    for i in range(len(A)):
        r=dict(t=round(i/fps,2),ours={**streak_score(A[i]),**land_steps(A[i])})
        if B is not None and i<len(B): r["ref"]={**streak_score(B[i]),**land_steps(B[i])}
        rows.append(r)
    def flag(r):
        o=r["ours"]["v"]
        if o is None or r["ours"]["sea_frac"]<0.05: return False      # too little sea to judge
        R=r.get("ref")
        if R and R["v"] is not None and 0.6<=r["ours"]["sea_frac"]/max(R["sea_frac"],1e-3)<=1.6:   # same composition -> relative
            return o>max(1.5*R["v"],R["v"]+0.25)
        return o>1.0
    LSEAM=4.0
    def lflag(r):   # land seams (v2): straight, block-consistent land steps; original <=1.2, pass10 <=3.7, pass9 French Guiana 18.2
        o=r["ours"].get("step",0.0); R=r.get("ref")
        return o>LSEAM and (R is None or o>R.get("step",0.0)+2.0)
    fl=[r["t"] for r in rows if flag(r)]; lfl=[r["t"] for r in rows if lflag(r)]
    st=[r["ours"].get("step",0.0) for r in rows]; rst=[r["ref"].get("step",0.0) for r in rows if "ref" in r]
    vs=[r["ours"]["v"] for r in rows if r["ours"]["v"] is not None]; rs=[r["ref"]["v"] for r in rows if "ref" in r and r["ref"]["v"] is not None]
    vl=[r['ours']['vl'] for r in rows if r['ours'].get('vl') is not None]
    print(json.dumps(dict(n=len(rows),ours_vl_median=round(float(np.median(vl)),3) if vl else None,ours_v_median=round(float(np.median(vs)),3) if vs else None,ref_v_median=round(float(np.median(rs)),3) if rs else None,flagged=fl,land_step_median=round(float(np.median(st)),2),land_step_max=round(float(max(st)),2),ref_land_step_median=round(float(np.median(rst)),2) if rst else None,ref_land_step_max=round(float(max(rst)),2) if rst else None,land_flagged=lfl)))
    out=sys.argv[4] if len(sys.argv)>4 else None
    if out: json.dump(rows,open(out,"w"),indent=0)
