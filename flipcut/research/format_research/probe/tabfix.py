import sys,json,re; sys.path.insert(0,'probe')
import ytc

def tab_by_url(url):
    html=ytc._open(url)
    m=re.search(r'ytInitialData\s*=\s*(\{.*?\});</script>', html, re.S)
    if not m: return []
    d=json.loads(m.group(1))
    out=[]
    def walk(o):
        if isinstance(o,dict):
            if 'shortsLockupViewModel' in o:
                r=o['shortsLockupViewModel']
                try:
                    vid=r['onTap']['innertubeCommand']['reelWatchEndpoint']['videoId']
                    th=[t['url'] for t in r['onTap']['innertubeCommand']['reelWatchEndpoint'].get('thumbnail',{}).get('thumbnails',[])]
                except Exception: vid=None; th=[]
                out.append({'video_id':vid,'acc':r.get('accessibilityText'),'thumb':th[0] if th else None})
            for v in o.values(): walk(v)
        elif isinstance(o,list):
            for v in o: walk(v)
    walk(d)
    seen=set(); res=[]
    for r in out:
        if r['video_id'] in seen: continue
        seen.add(r['video_id']); res.append(r)
    return res

tabs=json.load(open('probe/tabs.json'))
tabs['sprouts']=tab_by_url('https://www.youtube.com/channel/UC-RKpEc4eE9PwJaupN91xYQ/shorts')
tabs['ZackDFilms']=tab_by_url('https://www.youtube.com/@zackdfilms/shorts')
tabs['GeoGlobeTales']=tab_by_url('https://www.youtube.com/channel/UCPKVNqfbunZCkbvjBgf6CdA/shorts')
json.dump(tabs, open('probe/tabs.json','w'), ensure_ascii=False, indent=1)
print({k:len(v) for k,v in tabs.items()})
