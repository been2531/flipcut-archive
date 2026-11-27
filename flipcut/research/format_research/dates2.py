#!/usr/bin/env python3
"""Dates + durations for newest N shorts per channel via /shorts/{id} page HTML."""
import json, re, os, subprocess, concurrent.futures as cf

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"
CACHE = 'pages2b'
os.makedirs(CACHE, exist_ok=True)
N = 8

stats = json.load(open('stats2.json'))
jobs = [(r['handle'], vid, r['name']) for r in stats for vid in r['ids'][:N]]


def fetch(vid):
    p = f'{CACHE}/{vid}.txt'
    if os.path.exists(p):
        return open(p).read().split('\n')
    r = subprocess.run(['curl', '-sL', '-A', UA, '-H', 'Accept-Language: en-US,en;q=0.9',
                        '-b', 'SOCS=CAI; CONSENT=YES+1',
                        f'https://www.youtube.com/shorts/{vid}'], capture_output=True, text=True, timeout=60)
    h = r.stdout
    L = re.search(r'"lengthSeconds":"(\d+)"', h)
    d = re.search(r'"uploadDate":"(\d{4}-\d{2}-\d{2})', h)
    t = re.search(r'"title":\{"runs":\[\{"text":"(.*?)"\}\]', h) or re.search(r'"videoPrimaryInfoRenderer":\{"title":\{"runs":\[\{"text":"(.*?)"', h)
    out = '\n'.join([d.group(1) if d else '', L.group(1) if L else '', (t.group(1) if t else '')[:90]])
    open(p, 'w').write(out)
    return out.split('\n')


rows = {}
with cf.ThreadPoolExecutor(max_workers=8) as ex:
    futs = {ex.submit(fetch, vid): (h, vid, name) for h, vid, name in jobs}
    for f in cf.as_completed(futs):
        h, vid, name = futs[f]
        try:
            date, L, title = (f.result() + ['', '', ''])[:3]
        except Exception:
            date, L, title = '', '', ''
        rows.setdefault(h, {'name': name, 'items': []})
        rows[h]['items'].append({'id': vid, 'date': date, 'len': int(L) if L else None, 'title': title})

json.dump(rows, open('dates2.json', 'w'), indent=1)

for h, r in rows.items():
    ds = sorted(x['date'] for x in r['items'] if x['date'])
    ls = sorted(x['len'] for x in r['items'] if x['len'])
    print(f"{h[:22]:22} n={len(ds)} {ds[0] if ds else '-'}~{ds[-1] if ds else '-'} len={ls}")
