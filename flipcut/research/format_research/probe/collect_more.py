import json, os, sys, time
sys.path.insert(0,'probe')
import ytc
CH=["theodd1sout","HalfAsInteresting","johnnyharris","TEDEd","PolyMatter","metaballstudios","ReversHub",
    "NobodyGetsIn","WhatIf","Vox","yellowdudeshorts","MindKnown","ProductivePeter","GlobalData","STICKTOIT"]
out=json.load(open('probe/comments.json')) if os.path.exists('probe/comments.json') else {}
for ch in CH:
    f=f"raw2/{ch}_shorts.json"
    d=json.load(open(f))
    ids=[e['id'] for e in d.get('entries') or []][:5]
    rows=[]
    for vid in ids:
        for attempt in range(3):
            try:
                r=ytc.get_comments(vid)
            except Exception as e:
                r={"video_id":vid,"error":repr(e)}
            if r.get('n_threads') is not None: break
            time.sleep(1.2)
        r['channel_key']=ch
        rows.append(r)
        pin=sum(1 for c in r.get('comments',[]) if c.get('pinned'))
        print(f"{ch:20s} {vid} thr={r.get('n_threads')} pin={pin}", flush=True)
        time.sleep(0.3)
    out[ch]=rows
json.dump(out, open('probe/comments.json','w'), ensure_ascii=False, indent=1)
print('saved')
