"""qc_k.py [tag] -> qc/<tag>_*.json/md: layout QC of ep_ggt at QCFPS (default 10): text overlaps (text/icon/line/caption), safe margins,
minimum sizes (replica-measured: map labels >= 34 px glyph-bbox tall, props >= REFS width in ep_ggt)."""
import sys,os,json,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
tag=sys.argv[1] if len(sys.argv)>1 else "q"; sys.argv=[sys.argv[0]]
import ep_ggt as E, qc_kit as Q
ep=E.ep; tl=ep.tl; os.makedirs(f"{HERE}/qc",exist_ok=True)
fps=float(os.environ.get("QCFPS","10")); ts=np.arange(0.05,ep.TOT-0.05,1/fps)
frames=Q.collect(ep,ts)
fl=Q.check(frames)
TXT_MIN=34*0.9
for fr in frames:
    for e in fr["els"]:
        a=ep.actors[e["idx"]] if e["idx"]>=0 else None
        if a is None: continue
        x0,y0,x1,y1=e["bbox"]; full=(x0>2 and y0>2 and x1<E.W-2 and y1<E.H-2)
        hold=a.t0+0.45<=fr["t"]<=a.t1-0.3
        if not (full and hold): continue
        if e["kind"]=="text" and not e["id"].endswith("/leader") and type(a).__name__ not in("YearText","Route"):
            if y1-y0<TXT_MIN: fl.append(dict(t=fr["t"],type="small",a=e["id"],px=y1-y0,ref=34,ratio=round((y1-y0)/34,2)))
        rm=getattr(a,"ref_min",None)
        if rm and e["kind"]=="icon":
            m=(x1-x0) if rm["dim"]=="w" else (y1-y0)
            if m<rm["px"]: fl.append(dict(t=fr["t"],type="small",a=e["id"],px=m,ref=rm["px"],ratio=round(m/rm["px"],2)))
sm=Q.summarize(fl); c={}
for d in sm: k=d["type"]+("(allowed)" if d["allowed"] else ""); c[k]=c.get(k,0)+1
json.dump([dict(t=f["t"],els=[dict(id=e["id"],idx=e["idx"],kind=e["kind"],bbox=e["bbox"]) for e in f["els"]]) for f in frames],open(f"{HERE}/qc/{tag}_bboxes.json","w"))
json.dump(dict(flags=fl,summary=sm),open(f"{HERE}/qc/{tag}_flags.json","w"),indent=0)
print(tag,"frames",len(frames),"fps",fps,"flag spans",c)
with open(f"{HERE}/qc/{tag}_summary.md","w") as f:
    f.write(f"# Layout QC {tag} ({len(frames)} frames @ {fps:g} fps): {c or 'no flags'}\n\n'margin (allowed)' = element entering/exiting/zooming (moving), not a resting layout error.\n\n| type | t0–t1 s | element | other | detail |\n|---|---|---|---|---|\n")
    for d in sm:
        det=f"{d.get('max_px','')}px" if d["type"]=="overlap" else (f"out l/r/t/b {d['max_out']}" if d["type"]=="margin" else f"ratio {d.get('ratio_min')} of ref {d.get('ref')}")
        f.write(f"| {d['type']}{' (allowed)' if d['allowed'] else ''} | {d['t0']:.2f}–{d['t1']:.2f} | {d['a']} | {d['b'] or ''} | {det} |\n")
