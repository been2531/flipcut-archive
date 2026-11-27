import json, re, sys
sys.path.insert(0,'probe')
import ytc

def shorts_tab(handle):
    html=ytc._open("https://www.youtube.com/%s/shorts"%handle)
    m=re.search(r'ytInitialData\s*=\s*(\{.*?\});</script>', html, re.S)
    d=json.loads(m.group(1))
    out=[]
    def walk(o):
        if isinstance(o,dict):
            if 'shortsLockupViewModel' in o:
                r=o['shortsLockupViewModel']
                vid=None; th=None
                try:
                    vid=r['onTap']['innertubeCommand']['reelWatchEndpoint']['videoId']
                    ths=r['onTap']['innertubeCommand']['reelWatchEndpoint'].get('thumbnail',{}).get('thumbnails',[])
                    th=[t['url'] for t in ths]
                except Exception: pass
                if vid is None:
                    try:
                        vid=r['entityId'].replace('shorts-shelf-item-','')
                    except Exception: pass
                acc=r.get('accessibilityText')
                out.append({'video_id':vid,'acc':acc,'thumb':th[0] if th else None})
            for v in o.values(): walk(v)
        elif isinstance(o,list):
            for v in o: walk(v)
    walk(d)
    seen=set(); res=[]
    for r in out:
        if r['video_id'] in seen: continue
        seen.add(r['video_id']); res.append(r)
    return res
