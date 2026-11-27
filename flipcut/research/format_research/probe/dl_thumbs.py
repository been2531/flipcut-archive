import json, os, sys, time, urllib.request
sys.path.insert(0,'probe')
import ytc
OUT="probe/thumbs"
os.makedirs(OUT, exist_ok=True)
com=json.load(open("probe/comments.json"))
man={}
for ch, rows in com.items():
    man[ch]=[]
    for r in rows:
        vid=r["video_id"]; got={}
        for name in ("frame0","oar1","oar2","oar3","maxresdefault"):
            url=f"https://i.ytimg.com/vi/{vid}/{name}.jpg"
            p=os.path.join(OUT,f"{vid}_{name}.jpg")
            if not os.path.exists(p) or os.path.getsize(p)<2000:
                try:
                    data=ytc._open(url).encode('utf-8','surrogateescape')  # _open decodes; use bytes path instead
                except Exception:
                    data=None
                if data is None:
                    try:
                        req=urllib.request.Request(url, headers={"User-Agent":ytc.UA})
                        with urllib.request.urlopen(req, timeout=30) as rr: data=rr.read()
                        open(p,'wb').write(data)
                    except Exception as e:
                        got[name]=None; continue
                else:
                    open(p,'wb').write(data)
            got[name]=p if os.path.exists(p) and os.path.getsize(p)>2000 else None
        man[ch].append({"video_id":vid,"files":got})
        time.sleep(0.15)
json.dump(man, open("probe/thumbs_manifest.json","w"), indent=1)
print("done", sum(len(v) for v in man.values()))
