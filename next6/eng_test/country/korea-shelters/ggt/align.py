"""align.py: numeric check that the South Korea flag cut-out sits on the satellite coastline.
For each time: base = frame with no actors; mask = frame with only the cut-out drawn flat magenta (no label).
Coastline = edge of the base's land mask (land: R >= B-4 on the graded satellite); mask edge = edge of magenta region.
Offset = distance (px, 1080x1920 frame) from each mask-edge pixel to the nearest coastline pixel, skipping the top 22%
of the mainland (the DMZ land border has no coastline). Writes qc/align_<tag>.json and an overlay crop."""
import sys,os,json,numpy as np
sys.argv=['x']; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import ep_ggt as E, gt
from scipy import ndimage as nd
from PIL import Image,ImageDraw
tag=os.environ.get("ATAG","after"); T=[0.6,1.6,2.6,3.6,4.6,5.6,6.6]
ep=E.ep; C=E.KCUT; full=list(ep.actors)
C.tex=None; C.col=(255,0,255); C.edge=(255,0,255); C.kw["label"]=None; C.label=None
res=[]; crops=[]
for t in T:
    ep.actors=[]; base=gt.M.to_np(ep.frame(t))[...,:3].astype(np.int16)
    ep.actors=[C]; fm=gt.M.to_np(ep.frame(t))[...,:3].astype(np.int16)
    d=np.abs(fm-base).sum(-1); mag=(d>60)&(fm[...,0]>140)&(fm[...,2]>140)&(fm[...,1]<120)
    lab,n=nd.label(nd.binary_opening(mag,iterations=1)); sz=nd.sum(np.ones_like(lab),lab,range(1,n+1)); main=lab==(1+int(np.argmax(sz)))
    main=nd.binary_fill_holes(main)
    ys,xs=np.where(main); y0,y1,x0,x1=ys.min(),ys.max(),xs.min(),xs.max(); pad=40
    Y0,Y1,X0,X1=max(0,y0-pad),min(1920,y1+pad),max(0,x0-pad),min(1080,x1+pad)
    b=base[Y0:Y1,X0:X1]; land=(b[...,0]>=b[...,2]-4); land=nd.binary_opening(nd.binary_closing(land,iterations=2),iterations=2)
    coast=land^nd.binary_erosion(land); m=main[Y0:Y1,X0:X1]; medge=m^nd.binary_erosion(m)
    yy=np.arange(Y0,Y1)[:,None]*np.ones((1,X1-X0)); medge&=yy>y0+0.22*(y1-y0)
    dist=nd.distance_transform_edt(~coast); dd=dist[medge]
    r=dict(t=t,mask_h_px=int(y1-y0),n=int(dd.size),median_px=round(float(np.median(dd)),2),p90_px=round(float(np.percentile(dd,90)),2),within3=round(float((dd<=3).mean()),3))
    res.append(r); print(r,flush=True)
    ov=np.clip(base[Y0:Y1,X0:X1],0,255).astype(np.uint8).copy(); ov[coast]=(0,255,255); ov[medge]=(255,0,255)
    im=Image.fromarray(ov); im.thumbnail((360,520)); c=Image.new("RGB",(360,560),(20,20,20)); c.paste(im,(0,0))
    ImageDraw.Draw(c).text((6,526),f"{tag} t={t}s med {r['median_px']}px p90 {r['p90_px']}px",fill=(255,255,255)); crops.append(c)
os.makedirs("qc",exist_ok=True)
json.dump(dict(tag=tag,klift=E.KLIFT,frames=res,median_of_medians=float(np.median([r["median_px"] for r in res])),max_p90=max(r["p90_px"] for r in res)),open(f"qc/align_{tag}.json","w"),indent=1)
S=Image.new("RGB",(360*len(crops),560)); [S.paste(c,(i*360,0)) for i,c in enumerate(crops)]; S.save(f"qc/align_{tag}.jpg",quality=88)
