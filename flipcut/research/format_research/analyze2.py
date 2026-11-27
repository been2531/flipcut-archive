#!/usr/bin/env python3
"""Stats from raw2 shorts tabs -> stats2.json + print table."""
import json, glob, os, statistics as st

rows = []
for p in sorted(glob.glob('raw2/*_shorts.json')):
    try:
        d = json.load(open(p))
    except Exception:
        continue
    e = [x for x in (d.get('entries') or []) if x.get('id')]
    if not e:
        continue
    views = [x.get('view_count') or 0 for x in e]
    rec = views[:30]
    handle = os.path.basename(p).replace('_shorts.json', '')
    rows.append(dict(
        name=d.get('channel') or handle,
        handle=handle,
        subs=d.get('channel_follower_count'),
        n=len(e),
        med_all=st.median(views),
        med_rec=st.median(rec),
        maxv=max(views),
        p1m=sum(1 for v in views if v >= 1_000_000) / len(views) * 100,
        p100k=sum(1 for v in views if v >= 100_000) / len(views) * 100,
        minv=views[-1],
        newest_id=e[0]['id'],
        newest_title=(e[0].get('title') or '')[:60],
        ids=[x['id'] for x in e[:8]],
    ))

rows.sort(key=lambda r: -(r['med_rec'] or 0))
print(f"{'handle':24} {'subs':>10} {'n':>3} {'med_rec30':>10} {'med_all':>10} {'max':>11} {'%1M':>5}")
for r in rows:
    print(f"{r['handle'][:24]:24} {(r['subs'] or 0):>10,} {r['n']:>3} {int(r['med_rec']):>10,} {int(r['med_all']):>10,} {r['maxv']:>11,} {r['p1m']:>5.0f}")
json.dump(rows, open('stats2.json', 'w'), indent=1)
