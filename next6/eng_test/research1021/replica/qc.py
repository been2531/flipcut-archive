"""qc.py [tag] -> qc/<tag>_flags.json (+ _summary.md): per-frame layout QC of ep_replica (4 fps)."""
import sys,os,json,numpy as np
sys.argv=[sys.argv[0]]+sys.argv[1:]
tag=sys.argv[1] if len(sys.argv)>1 else "q"
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
import ep_replica as E, qc_kit as Q
ep=E.ep; tl=ep.tl
for a in ep.actors:
    if not hasattr(a,"t0"): a.bind(tl)
ep.camk.bind(tl)
fps=float(os.environ.get("QCFPS","4")); ts=np.arange(0.05,ep.TOT-0.05,1/fps)
refs={i:a.ref for i,a in enumerate(ep.actors) if getattr(a,"ref",None)}
print("size refs",len(refs))
allow=set(tuple(x) for x in json.load(open(f"{HERE}/qc/allow.json"))) if os.path.exists(f"{HERE}/qc/allow.json") else set()
frames=Q.collect(ep,ts)
json.dump([dict(t=f["t"],els=[dict(id=e["id"],idx=e["idx"],kind=e["kind"],bbox=e["bbox"]) for e in f["els"]]) for f in frames],open(f"{HERE}/qc/{tag}_bboxes.json","w"))
fl=Q.check(frames,refs=refs,allow=allow); sm=Q.summarize(fl)
json.dump(dict(flags=fl,summary=sm),open(f"{HERE}/qc/{tag}_flags.json","w"),indent=0)
c={}
for d in sm: c[d["type"]+("(allowed)" if d["allowed"] else "")]=c.get(d["type"]+("(allowed)" if d["allowed"] else ""),0)+1
print(tag,"frames",len(frames),"flag spans",c)
with open(f"{HERE}/qc/{tag}_summary.md","w") as f:
    f.write(f"# QC {tag}: {c}\n\n| type | t0–t1 s | element | other | detail |\n|---|---|---|---|---|\n")
    for d in sm:
        det=f"{d.get('max_px','')}px" if d["type"]=="overlap" else (f"out l/r/t/b {d['max_out']}" if d["type"]=="margin" else f"ratio {d.get('ratio_min')} of ref {d.get('ref')}")
        f.write(f"| {d['type']}{' (allowed)' if d['allowed'] else ''} | {d['t0']:.2f}–{d['t1']:.2f} | {d['a']} | {d['b'] or ''} | {det} |\n")
