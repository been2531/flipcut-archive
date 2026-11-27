import json, glob, os, sys, time, traceback
sys.path.insert(0,'probe')
import ytc

CH = ["CasuallyExplained","MinutePhysics","minutephysics","MinuteEarth","sprouts","Tapakapa","Domics",
      "IceCreamSandwich","PracticalEngineeringChannel","PracticalEngineering","kurzgesagt","ZackDFilms","CleoAbram"]
SEL = {}
for ch in CH:
    f=f"raw2/{ch}_shorts.json"
    if not os.path.exists(f): continue
    d=json.load(open(f))
    ids=[e["id"] for e in d.get("entries") or []]
    SEL[ch]=ids[:3]

out={}
for ch, ids in SEL.items():
    rows=[]
    for vid in ids:
        try:
            r=ytc.get_comments(vid)
        except Exception as e:
            r={"video_id":vid,"error":repr(e)}
        r["channel_key"]=ch
        rows.append(r)
        print(ch, vid, "pinned" if any(c.get("pinned") for c in r.get("comments",[])) else "-", r.get("n_threads"), r.get("error",""))
        time.sleep(0.6)
    out[ch]=rows

json.dump(out, open("probe/comments_pass1.json","w"), ensure_ascii=False, indent=1)
print("saved")
