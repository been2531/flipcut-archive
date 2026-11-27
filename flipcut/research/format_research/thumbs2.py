#!/usr/bin/env python3
"""Download reference thumbnail frames (maxres + hq2 + hq3) for sample shorts per channel."""
import json, os, subprocess, concurrent.futures as cf

OUT = '/workspace/downloads/ref_styles'
stats = json.load(open('stats2.json'))
os.makedirs(OUT, exist_ok=True)

jobs = []
for r in stats:
    d = os.path.join(OUT, r['handle'])
    os.makedirs(d, exist_ok=True)
    for vid in r['ids'][:2]:
        for kind in ('maxresdefault', 'hq2', 'hq3'):
            jobs.append((d, vid, kind))


def get(d, vid, kind):
    p = os.path.join(d, f'{vid}_{kind}.jpg')
    if os.path.exists(p) and os.path.getsize(p) > 2000:
        return p, 'cached'
    for host in ('https://i.ytimg.com/vi', 'https://img.youtube.com/vi'):
        u = f'{host}/{vid}/{kind}.jpg'
        r = subprocess.run(['curl', '-sL', '--max-time', '25', u, '-o', p], capture_output=True, text=True)
        if os.path.exists(p) and os.path.getsize(p) > 2000:
            return p, 'ok'
    return p, 'fail'


with cf.ThreadPoolExecutor(max_workers=8) as ex:
    futs = [ex.submit(get, d, vid, kind) for d, vid, kind in jobs]
    fails = 0
    for f in futs:
        p, st = f.result()
        if st == 'fail':
            fails += 1
print('done', len(jobs), 'fails', fails)
