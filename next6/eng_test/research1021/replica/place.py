"""place.py -> qc/placement.json: auto-placement of labels (qc_kit.auto_place) for the label actors of shots A and F"""
import sys,os,json; sys.argv=[sys.argv[0]]
if not os.environ.get("KEEP"): os.environ["NOPLACE"]="1"   # KEEP=1: other labels keep their current placement while one is placed
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
import ep_replica as E, qc_kit as Q
ep=E.ep; want=[]
for i,a in enumerate(ep.actors):
    n=type(a).__name__; k=getattr(a,"txt",None) or (a.label[0] if n=="Cutout" and a.label else None)
    if (n=="Cutout" and a.label and a.t0<20) or (n=="Label" and a.t0<20) or (n=="SerifText" and "GUIANA" in (k or "")):
        if not os.environ.get("ONLY") or any(x in (k or "") for x in os.environ["ONLY"].split(",")): want.append(i)
print("placing",[Q.name(i,ep.actors[i]) for i in want],flush=True)
res=Q.auto_place(ep,want,fps=float(os.environ.get("PFPS","2")),log=lambda m:print(m,flush=True))
old=json.load(open(f"{HERE}/qc/placement.json")) if os.path.exists(f"{HERE}/qc/placement.json") and os.environ.get("ONLY") else {}
old.update({Q.name(k,ep.actors[k]).split(":",1)[1]+f"@{ep.actors[k].t0r}":list(v) for k,v in res.items()})
json.dump(old,open(f"{HERE}/qc/placement.json","w"),indent=0)
