#!/usr/bin/env python3
"""Get durations (and view counts) for sample shorts by reading watch-page HTML."""
import json, re, os, glob, subprocess, concurrent.futures as cf, statistics as st

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"
os.makedirs('dur', exist_ok=True)

CH = ['GeoGlobeTales','TheInfographicsShow','ItsAumSumTime','AsapSCIENCE','ZackDFilms',
      'BranchEducation','Animagraffs','JaredOwen','RealEngineering','SimpleHistory','DataBall',
      'NotWhatYouThink','InfiniteComparison','metaballstudios','JackSucksAtGeography','theb1m']
N = 6

def dur_of(vid):
    p = f'dur/{vid}.txt'
    if os.path.exists(p):
        return open(p).read().strip()
    r = subprocess.run(['curl','-sL','-A',UA,'-H','Accept-Language: en-US,en;q=0.9',
                        '-b','SOCS=CAI; CONSENT=YES+1',
                        f'https://www.youtube.com/shorts/{vid}'], capture_output=True, text=True, timeout=60)
    m = re.search(r'"lengthSeconds":"(\d+)"', r.stdout)
    d = m.group(1) if m else ''
    open(p,'w').write(d)
    return d

jobs = {}
for handle in CH:
    for f in (f'raw/{handle}_shorts.json', f'raw/{handle.lower()}_shorts.json'):
        if os.path.exists(f) and f not in jobs.values():
            try:
                d = json.load(open(f))
            except Exception:
                continue
            e = [x for x in d.get('entries') or [] if x.get('id')][:N]
            jobs[handle] = (f, e)
            break

res = {}
with cf.ThreadPoolExecutor(max_workers=4) as ex:
    fut = {}
    for handle, (f, ents) in jobs.items():
        for x in ents:
            fut[ex.submit(dur_of, x['id'])] = (handle, x)
    for fu in cf.as_completed(fut):
        handle, x = fut[fu]
        d = fu.result()
        res.setdefault(handle, []).append(dict(id=x['id'], views=x.get('view_count'),
                                               title=x.get('title'), len=d))
for h, v in res.items():
    ds = [int(x['len']) for x in v if x['len'].isdigit()]
    print(f"{h:22} n={len(ds):2} median={st.median(ds) if ds else '-'} all={ds}")
json.dump(res, open('durations.json','w'), indent=1)
