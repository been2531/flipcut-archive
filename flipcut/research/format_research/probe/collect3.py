import json, sys, time
sys.path.insert(0,'probe')
import ytc

tabs=json.load(open('probe/tabs.json'))
CH=["CasuallyExplained","MinutePhysics","MinuteEarth","sprouts","Tapakapa","Domics","IceCreamSandwich",
    "PracticalEngineeringChannel","PracticalEngineering","kurzgesagt","ZackDFilms","CleoAbram","GeoGlobeTales"]
out={}
for ch in CH:
    items=tabs.get(ch) or []
    rows=[]
    for it in items[:5]:
        vid=it['video_id']
        try: r=ytc.get_comments(vid)
        except Exception as e: r={"video_id":vid,"error":repr(e)}
        r["channel_key"]=ch
        r["tab_acc"]=it.get('acc')
        r["tab_thumb"]=it.get('thumb')
        rows.append(r)
        pin=[c for c in r.get("comments",[]) if c.get("pinned")]
        print(f"{ch:28s} {vid} thr={r.get('n_threads')} cnt={r.get('comment_count')} pin={len(pin)} err={(r.get('error') or '')[:60]}", flush=True)
        time.sleep(0.35)
    out[ch]=rows
json.dump(out, open("probe/comments.json","w"), ensure_ascii=False, indent=1)
print("saved", sum(len(v) for v in out.values()))
