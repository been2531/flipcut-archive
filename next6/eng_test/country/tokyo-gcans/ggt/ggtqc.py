"""ggtqc.py [tag]: Tokyo QC vs the GGT-measured ranges (research1021/GGT_PLAYBOOK.md H/I):
 layout  qc_kit strict (text/caption overlaps, clip, margins) + icon-icon overlap
 place   per frame (10 fps): 3D props on screen <= 2, icon/number bbox clear of the caption band (bottom <= 0.655H while holding),
         prop centre x 0.2-0.8 W / y 0.15-0.55 H, badge centre y 0.10-0.65 H, sizes (prop 220-360 px longest side, badge 110-160 px)
 timing  entrance start - key-word onset (flag |d| > 0.3 s); exit start vs beat end (flag > +0.3 s = lingers); on-screen < 0.6 s = flash
 counts  share of seconds with >= 1 icon, icon groups per 10 s, per-beat counts; heatmap of icon centres -> qc/<tag>_heat.png"""
import sys,os,json,math,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
tag=sys.argv[1] if len(sys.argv)>1 else "t"; sys.argv=[sys.argv[0]]
import ep_ggt as E, qc_kit as Q, ggt_motion as GM
from gt import W,H
ep=E.ep; A=ep.actors; os.makedirs(f"{HERE}/qc",exist_ok=True)
fps=10.0; ts=np.round(np.arange(0.05,E.TOT-0.05,1/fps),3)
frames=Q.collect(ep,ts)
fl=Q.check(frames)
ICONC=("Prop","Badge","NoSign","FlagBadge"); ALLOW={("NoSign","Prop:lib:up_arrow")}
def cls(i): return type(A[i]).__name__
def hold(a,t): return a.t0+0.3<=t<=a.t1
place=[]; ov=[]; per_t=[]
for fr in frames:
    t=fr["t"]; els=[e for e in fr["els"] if e["idx"]>=0]
    ic=[e for e in els if cls(e["idx"]) in ICONC]; props=[e for e in ic if cls(e["idx"])=="Prop"]
    per_t.append(dict(t=t,icons=len(ic),props=len(props)))
    if len(props)>2: place.append(dict(t=t,type="props>2",a=[e["id"] for e in props]))
    for e in ic+[e for e in els if cls(e["idx"]) in("BigNum","Pill","CountryLabel")]:
        a=A[e["idx"]]; x0,y0,x1,y1=e["bbox"]; cx,cy=(x0+x1)/2/W,(y0+y1)/2/H; c=cls(e["idx"])
        if not hold(a,t): continue
        if y1>0.655*H: place.append(dict(t=t,type="caption_band",a=e["id"],y1=round(y1/H,3)))
        if c=="Prop" and getattr(a,"role","prop")!="badge":
            if not(0.2<=cx<=0.8 and 0.15<=cy<=0.55): place.append(dict(t=t,type="prop_pos",a=e["id"],c=(round(cx,2),round(cy,2))))
            m=max(x1-x0,y1-y0)
            if not(0.8*220<=m<=360*1.05): place.append(dict(t=t,type="prop_size",a=e["id"],px=m))
        if c=="Badge":
            if not(0.10<=cy<=0.65): place.append(dict(t=t,type="badge_pos",a=e["id"],c=(round(cx,2),round(cy,2))))
            m=x1-x0
            if not(0.85*110<=m<=165): place.append(dict(t=t,type="badge_size",a=e["id"],px=m))
    for i,p in enumerate(ic):
        for q in ic[i+1:]:
            if p["idx"]==q["idx"]: continue
            k=tuple(sorted((p["id"].split(":",1)[1].split(":")[0]+(":"+p["id"].split(":",2)[2] if cls(p["idx"])=="Prop" else ""),
                            q["id"].split(":",1)[1].split(":")[0]+(":"+q["id"].split(":",2)[2] if cls(q["idx"])=="Prop" else ""))))
            n=int((Q._dil(p["mask"],2)&q["mask"]).sum())
            if n>0 and not any(set(al)<=set(k) or (al[0] in k[0]+k[1] and al[1] in k[0]+k[1]) for al in ALLOW):
                ov.append(dict(t=t,a=p["id"],b=q["id"],px=int(n*4)))
# timing
tim=[]
for i,a in enumerate(A):
    if getattr(a,"word",None) is None: continue
    d=a.t0-a.word_t; lin=a.t1-a.beat_end; dur=a.t1+getattr(a,"dur_out",GM.EXIT[a.exit])-a.t0   # CountryLabel: letter-shrink exit
    f=[]
    if abs(d)>0.3: f.append("on>0.3")
    if lin>0.3: f.append("lingers")
    if dur<0.6: f.append("flash")
    tim.append(dict(i=i,id=Q.name(i,a),word=f"{a.word[0]}:{E.TL.words[a.word[0]][a.word[1]][2] if hasattr(E.TL,'words') else a.word[1]}",word_t=round(a.word_t,2),on=round(a.t0,2),d_on=round(d,2),
                    off=round(a.t1,2),beat_end=round(a.beat_end,2),d_off=round(lin,2),enter=a.enter,exit=a.exit,flags=f))
# counts
sec=np.zeros(int(math.ceil(E.TOT)),int)
for p in per_t: sec[int(p["t"])]=max(sec[int(p["t"])],p["icons"])
ents=sorted(a.t0 for a in A if getattr(a,"word",None) is not None and type(a).__name__ in ICONC)
groups=[]
for t in ents:
    if not groups or t-groups[-1]>0.8: groups.append(t)
g10=[sum(1 for g in groups if k<=g<k+10) for k in range(0,int(E.TOT),10)]
beats={}
for a in A:
    if getattr(a,"word",None) is not None and type(a).__name__ in ICONC: beats[a.word[0]]=beats.get(a.word[0],0)+1
# heatmap
hm=np.zeros((10,10),int)
for fr in frames:
    for e in fr["els"]:
        if e["idx"]>=0 and cls(e["idx"]) in ICONC and hold(A[e["idx"]],fr["t"]):
            x0,y0,x1,y1=e["bbox"]; hm[min(9,int((y0+y1)/2/H*10)),min(9,int((x0+x1)/2/W*10))]+=1
sm=Q.summarize(fl); lay={}
for d in sm: k=d["type"]+("(allowed)" if d["allowed"] else ""); lay[k]=lay.get(k,0)+1
def spans(lst,key):
    g={}
    for f in lst: g.setdefault((f["type"] if "type" in f else "ov",f.get("a"),f.get("b")),[]).append(f["t"])
    return [dict(type=k[0],a=k[1],b=k[2],t0=min(v),t1=max(v),n=len(v)) for k,v in g.items()]
R=dict(tag=tag,frames=len(frames),layout_flags=lay,layout_spans=sm,unknown_classes=sorted(Q.UNKNOWN),
       icon_overlaps=spans(ov,"ov"),placement=spans(place,"type"),
       timing=tim,timing_flags=sum(1 for x in tim if x["flags"]),d_on_median=round(float(np.median([x["d_on"] for x in tim])),3),
       d_on_range=[min(x["d_on"] for x in tim),max(x["d_on"] for x in tim)],
       max_props=max(p["props"] for p in per_t),max_icons=max(p["icons"] for p in per_t),share_seconds_with_icon=round(float((sec>0).mean()),3),
       labels=[dict(i=i,id=Q.name(i,a),on=round(a.t0,2),off=round(a.t1,2),hold=round(a.t1-a.t0-a.dur_in,2),cap_pct_h=round(a.cap/H*100,2),tilt=a.tilt,
                    arrow=bool(a.leader),word_t=(round(a.word_t,2) if a.word_t is not None else None)) for i,a in enumerate(A) if type(a).__name__=="CountryLabel"],
       groups_total=len(groups),groups_per_10s=g10,per_beat=beats,heat=hm.tolist())
json.dump(R,open(f"{HERE}/qc/{tag}_ggtqc.json","w"),indent=1)
print(json.dumps({k:v for k,v in R.items() if k not in("timing","layout_spans","heat")},indent=0))
try:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(3,5.3)); ax.imshow(hm,cmap="magma",extent=(0,1,1,0)); ax.axhline(0.70,c="c",ls="--"); ax.axhspan(0.66,0.74,color="c",alpha=0.2)
    ax.set_title(f"icon centres {tag}"); fig.tight_layout(); fig.savefig(f"{HERE}/qc/{tag}_heat.png",dpi=90)
except Exception as ex: print("heat plot skipped",ex)
