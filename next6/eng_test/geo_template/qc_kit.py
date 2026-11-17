"""qc_kit — opt-in per-frame layout QC for gt.Episode (no effect unless imported and called).
collect(ep, times, scale=0.5) renders every active actor alone on a transparent surface (and captions), returns per-frame
element masks + bboxes (full-res px), classified as text / icon / line / region. Labels drawn by composite actors (Cutout,
DashMeasure) are split out as separate text elements. check(...) flags: text overlapping any other text/icon/line/caption
(mask overlap after dilation), elements outside safe margins, and elements smaller than a reference size."""
import math, numpy as np, skia
import gt
from gt import M, W, H
TEXT={"CountryLabel","Pill","Label","SerifText","YearText","BigTag","GStamp","Tag","Counter","BigNum","Stamp"}
ICON={"Badge","NoSign","FlagBadge","Icon","FlagChar","Face","Prop","Swarm"}
LINE={"OpenRing","Glow","Pulse","Arrow","DashMeasure"}
SKIP={"Terr","Border","Inset","Custom","Globe"}
SPLIT={"Cutout","DashMeasure","Route"}          # composite: their M.label calls become separate text elements
SAFE=dict(l=0.05,r=0.95,t=0.065,b=0.80)  # Shorts UI-safe box (fractions of W/H): top bar, right/bottom UI
UI_COL=dict(x=0.86,y0=0.42,y1=0.80)        # Shorts right action column (like/comment/share): big place labels must stay clear (flag "ui")
UI_CHECK={"CountryLabel"}
REGION={"FadeCut","WipeCut","RadialCut","NeonTerr","StreetLines","GlowRoute","SatDim","Cutout","Dots","Streets","Route","Marker","Ring","Dim","Fill","Highlight","Wipe","TyphoonSpiralFX","StormDeckFX"}   # map-anchored regions (not margin-checked)
UNKNOWN=set()
def kind(a):                 # every actor must be classified: unknown classes are boxed as icons (and listed in UNKNOWN) instead of silently skipped
    n=type(a).__name__
    qk=getattr(a,"qc_kind",None)          # episode-local classes declare their QC kind (text/icon/line/region/skip)
    if qk: return qk
    if n in TEXT: return "text"
    if n in ICON: return "icon"
    if n in LINE: return "line"
    if n in SKIP: return "skip"
    if n in REGION: return "region"
    UNKNOWN.add(n); return "icon"
def name(i,a):
    n=type(a).__name__; d=getattr(a,"txt",None) or getattr(a,"name",None)
    if d is None and n=="Cutout" and a.label: d=a.label[0] if isinstance(a.label,tuple) else a.label
    if d is None and n=="FlagChar": d=getattr(a,"flagname","")
    return f"{i}:{n}:{str(d).replace(chr(10),' ')[:22] if d is not None else ''}"
class _Redir:
    on=False; cv=None
_orig_label=M.label
def _label(cv,*a,**k):
    if _Redir.on and _Redir.cv is not None:
        tc=_Redir.cv; tc.save(); tc.setMatrix(cv.getTotalMatrix()); r=_orig_label(tc,*a,**k); tc.restore(); return r
    return _orig_label(cv,*a,**k)
def _surf(sc):
    s=skia.Surface(int(W*sc),int(H*sc)); c=s.getCanvas(); c.clear(skia.Color4f(0,0,0,0)); c.scale(sc,sc); return s,c
def _mask(s,thr=0.35):
    a=s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)[...,3]; return a>int(255*thr)
def _bbox(m,sc):
    ys,xs=np.nonzero(m)
    if len(xs)==0: return None
    return [round(float(xs.min())/sc),round(float(ys.min())/sc),round(float(xs.max()+1)/sc),round(float(ys.max()+1)/sc)]
def collect(ep, times, sc=0.5, caption=True, only=None):
    M.label=_label; out=[]
    try:
        import sys as _sys_q
        _cs_q = _sys_q.modules.get("ggt_cinema_skills")
        for t in times:
            if _cs_q is not None: _cs_q._QC_CUR_T = round(float(t), 3)
            view=ep.camk.view(t); els=[]
            for i,a in enumerate(ep.actors):
                if _cs_q is not None: _cs_q._QC_CUR_IDX = i
                k=kind(a)
                if k=="skip" or not (a.t0-0.02<=t<=a.t1+0.3): continue
                if only is not None and i not in only: continue
                n=type(a).__name__; s,c=_surf(sc); ts=tc=None
                if n in SPLIT: ts,tc=_surf(sc); _Redir.on=True; _Redir.cv=tc
                rl=ep.roll_at(t) if hasattr(ep,"roll_at") else 0.0          # camera roll: same per-actor drawing as the renderer
                try:
                    if abs(rl)>1e-3:
                        import ggt_kit as _K; _K.draw_actor(a,c,view,t,rl)
                    else: a.draw(c,view,t)
                finally: _Redir.on=False; _Redir.cv=None
                m=_mask(s)
                lk="leader" if (n=="Label" and a.kw.get("leader")) else ("leader" if (n in ("SerifText","CountryLabel") and getattr(a,"leader",None)) else None)
                if lk and m.any():                         # split the leader line out of the text element
                    s2,c2=_surf(sc)
                    if n=="Label": sv=a.kw.pop("leader"); a.draw(c2,view,t); a.kw["leader"]=sv
                    else: sv=a.leader; a.leader=None; a.draw(c2,view,t); a.leader=sv
                    mt=_mask(s2); ml=m&~mt
                    if ml.any(): els.append(dict(id=name(i,a)+"/leader",idx=i,kind="line",mask=ml,bbox=_bbox(ml,sc),layer=a.layer))
                    m=mt
                if m.any() and k!="region": els.append(dict(id=name(i,a),idx=i,kind=k,mask=m,bbox=_bbox(m,sc),layer=a.layer))
                if ts is not None:
                    mt=_mask(ts)
                    if mt.any(): els.append(dict(id=name(i,a)+"/label",idx=i,kind="text",mask=mt,bbox=_bbox(mt,sc),layer=a.layer))
            if caption:
                cap=[c for c in ep.caps if c["start"]<=t<c["end"]]
                if cap:
                    s,c=_surf(sc); M.caption(c,cap[0]["text"],1.0,1.0); m=_mask(s)
                    if m.any(): els.append(dict(id="caption:"+cap[0]["text"].lstrip("*")[:22],idx=-1,kind="caption",mask=m,bbox=_bbox(m,sc),layer="screen"))
            out.append(dict(t=round(float(t),3),els=els))
    finally:
        M.label=_orig_label
        if _sys_q.modules.get("ggt_cinema_skills") is not None:
            _sys_q.modules["ggt_cinema_skills"]._QC_CUR_T = None
    return out
def _dil(m,r):
    if r<=0: return m
    o=m.copy()
    for dy in range(-r,r+1):
        for dx in range(-r,r+1):
            if dx*dx+dy*dy>r*r: continue
            o|=np.roll(np.roll(m,dy,0),dx,1)
    return o
def check(frames, sc=0.5, pad_px=8, refs=None, size_tol=0.10, allow=()):
    """returns list of flags: dict(t,type,a,b?,px?,bbox,...). refs: {actor idx: dict(h=px, t0=,t1=)} minimum on-screen bbox height.
    allow: set of (idA,idB) / id pairs that are intended (still reported as 'allowed')."""
    r=max(1,int(round(pad_px*sc))); fl=[]; last={}
    for fr in frames:
        els=fr["els"]; t=fr["t"]
        moving={}; dt=max(1e-3,t-last.get("_t",t-0.25)); thr=12*min(1.0,dt/0.25); last["_t"]=t      # motion threshold per 0.25 s, fps independent
        for e in els:
            last.setdefault("_first",{}).setdefault(e["id"],t)                                         # first time on screen (for the >=0.3 s clip rule)
            b=e["bbox"]; c=((b[0]+b[2])/2,(b[1]+b[3])/2,b[2]-b[0],b[3]-b[1]); p=last.get(e["id"])   # w and h: a screen-clipped bbox can keep its width while scaling
            moving[e["id"]]=p is None or (math.hypot(c[0]-p[0],c[1]-p[1])>thr or abs(c[2]-p[2])>thr or abs(c[3]-p[3])>thr)   # entering/exiting or zooming: margin is not a layout error
            last[e["id"]]=c
        for i,a in enumerate(els):
            for b in els[i+1:]:
                if a["idx"]==b["idx"] and a["idx"]>=0 and not (a["id"].endswith("/label") ^ b["id"].endswith("/label")): continue
                kinds={a["kind"],b["kind"]}
                if not (("text" in kinds) or ("caption" in kinds and kinds&{"icon","line"})): continue
                if a["idx"]==b["idx"]: continue                 # a composite's own label vs its own fill/line
                ta=a if a["kind"] in("text","caption") else b; ob=b if ta is a else a
                ov=int((_dil(ta["mask"],r)&ob["mask"]).sum())
                if ov>0:
                    key=tuple(sorted((a["id"].split(":",1)[1],b["id"].split(":",1)[1])))
                    fl.append(dict(t=t,type="overlap",a=a["id"],b=b["id"],px=int(ov/sc/sc),bbox_a=a["bbox"],bbox_b=b["bbox"],allowed=key in allow))
            x0,y0,x1,y1=a["bbox"]; L,R_,T_,B=SAFE["l"]*W,SAFE["r"]*W,SAFE["t"]*H,SAFE["b"]*H
            if a["kind"]!="caption" and not a["id"].endswith("/leader") and a["kind"]!="line" and (x0<=1 or y0<=1 or x1>=W-1 or y1>=H-1) and t-last["_first"].get(a["id"],t)>=0.3:
                fl.append(dict(t=t,type="clip",a=a["id"],bbox=a["bbox"],allowed=False))   # cut by the frame edge after >=0.3 s on screen: always an error, moving or not
            elif a["kind"]!="caption" and a["kind"]!="line" and (x0<L or x1>R_ or y0<T_ or y1>B):
                fl.append(dict(t=t,type="margin",a=a["id"],bbox=a["bbox"],out=[round(L-x0),round(x1-R_),round(T_-y0),round(y1-B)],allowed=moving.get(a["id"],False)))
            if a["id"].split(":")[1] in UI_CHECK and not a["id"].endswith("/leader") and x1>UI_COL["x"]*W and y1>UI_COL["y0"]*H and y0<UI_COL["y1"]*H:
                fl.append(dict(t=t,type="ui",a=a["id"],bbox=a["bbox"],allowed=False))
            if refs and a["idx"] in refs and not a["id"].endswith("/leader"):
                rf=refs[a["idx"]]
                if rf.get("t0",-1)<=t<=rf.get("t1",1e9):
                    h=y1-y0; w=x1-x0; meas=h if rf.get("dim","h")=="h" else w
                    if meas<rf["px"]*(1-size_tol): fl.append(dict(t=t,type="small",a=a["id"],px=meas,ref=rf["px"],ratio=round(meas/rf["px"],2)))
                    elif meas>rf["px"]*(1+size_tol): fl.append(dict(t=t,type="big",a=a["id"],px=meas,ref=rf["px"],ratio=round(meas/rf["px"],2)))
    return fl
def summarize(flags):
    """group consecutive flags of the same (type,a,b) into spans"""
    g={}
    for f in flags:
        k=(f["type"],f["a"],f.get("b")); g.setdefault(k,[]).append(f)
    out=[]
    for (ty,a,b),fs in g.items():
        ts=[f["t"] for f in fs]; d=dict(type=ty,a=a,b=b,t0=min(ts),t1=max(ts),n=len(fs),allowed=all(f.get("allowed",False) for f in fs))
        if ty=="overlap": d["max_px"]=max(f["px"] for f in fs)
        if ty in("small","big"): d["ratio_min"]=min(f["ratio"] for f in fs); d["ref"]=fs[0]["ref"]
        if ty=="margin": d["max_out"]=[max(f["out"][i] for f in fs) for i in range(4)]
        out.append(d)
    return sorted(out,key=lambda d:(d["t0"],d["type"]))
# ---------------------------------------------------------------- automatic label placement (opt-in, offline)
CAND=[(0,0)]+[(round(math.cos(a)*d),round(math.sin(a)*d*0.8)) for d in (40,80,130) for a in [i*math.pi/4 for i in range(8)]]
def _offkey(a): return "label_dxy" if type(a).__name__=="Cutout" else "off"
def auto_place(ep, idxs, fps=2.0, sc=0.5, cand=CAND, pad_px=8, w_margin=6.0, w_dist=0.6, log=print):
    """For each actor index in idxs (in order) pick the constant screen offset (kw 'off' / Cutout 'label_dxy', added to the
    existing one) that minimises, over its lifetime sampled at fps: overlap of its text with every other text/icon/line/caption
    (dilated by pad_px) + margin overflow + a small distance penalty. Returns {idx: (dx,dy)} (total offsets)."""
    r=max(1,int(round(pad_px*sc))); out={}
    L,R_,T_,B=SAFE["l"]*W*sc,SAFE["r"]*W*sc,SAFE["t"]*H*sc,SAFE["b"]*H*sc
    for i in idxs:
        a=ep.actors[i]; k=_offkey(a); base=tuple(a.kw.get(k,(0,0)))
        ts=np.arange(a.t0+0.3,min(a.t1,ep.TOT-0.05),1/fps)
        if len(ts)==0: continue
        frames=collect(ep,ts,sc=sc)
        others=[]
        for fr in frames:
            m=np.zeros((int(H*sc),int(W*sc)),bool)
            for e in fr["els"]:
                if e["idx"]!=i: m|=e["mask"]
            others.append(_dil(m,r))
        best=None
        for dx,dy in cand:
            a.kw[k]=(base[0]+dx,base[1]+dy); fs=collect(ep,ts,sc=sc,caption=False,only={i}); cost=0.0
            for fr,om in zip(fs,others):
                for e in fr["els"]:
                    if e["kind"]!="text": continue
                    cost+=float((e["mask"]&om).sum())
                    x0,y0,x1,y1=[v*sc for v in e["bbox"]]; cost+=w_margin*max(0,L-x0,x1-R_)*(y1-y0)+w_margin*max(0,T_-y0,y1-B)*(x1-x0)
            cost=cost/len(ts)+w_dist*math.hypot(dx,dy)
            if best is None or cost<best[0]: best=(cost,dx,dy)
        a.kw[k]=(base[0]+best[1],base[1]+best[2]); out[i]=a.kw[k]; log(f"place {name(i,a)} -> {a.kw[k]} cost {best[0]:.1f}")
    return out
