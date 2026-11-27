import json, glob, os, sys, time
sys.path.insert(0,'probe')
import ytc

CH = ["CasuallyExplained","MinutePhysics","minutephysics","MinuteEarth","sprouts","Tapakapa","Domics",
      "IceCreamSandwich","PracticalEngineeringChannel","PracticalEngineering","kurzgesagt","ZackDFilms","CleoAbram"]
SEL={}
for ch in CH:
    f=f"raw2/{ch}_shorts.json"
    if not os.path.exists(f): continue
    d=json.load(open(f))
    ids=[e["id"] for e in d.get("entries") or []]
    title={e["id"]:(e.get("title") or "") for e in d.get("entries") or []}
    SEL[ch]=[(i,title.get(i)) for i in ids[:5]]
gl=json.load(open('probe/tabs.json'))
SEL["GeoGlobeTales"]=[(x['video_id'], (x['acc'] or '').split(',')[0]) for x in gl['GeoGlobeTales'][:5]]

out={}
for ch, pairs in SEL.items():
    rows=[]
    for vid,_ in pairs:
        try: r=ytc.get_comments(vid)
        except Exception as e: r={"video_id":vid,"error":repr(e)}
        r["channel_key"]=ch
        rows.append(r)
        pin=[c for c in r.get("comments",[]) if c.get("pinned")]
        print(f"{ch:28s} {vid} thr={r.get('n_threads')} cnt={r.get('comment_count')} pin={len(pin)} err={r.get('error','')}", flush=True)
        time.sleep(0.4)
    out[ch]=rows
json.dump(out, open("probe/comments.json","w"), ensure_ascii=False, indent=1)
print("saved", sum(len(v) for v in out.values()), "videos")
