#!/usr/bin/env python3
import json, glob, os, statistics as st

def load(p):
    try:
        return json.load(open(p))
    except Exception:
        return None

rows = []
for p in sorted(glob.glob('raw/*_shorts.json')):
    d = load(p)
    if not d or not d.get('entries'):
        continue
    e = [x for x in d['entries'] if x.get('id')]
    views = [x.get('view_count') or 0 for x in e]
    rec = views[:30]
    old = views[30:]
    rows.append(dict(
        name=d.get('channel') or os.path.basename(p),
        handle=os.path.basename(p).replace('_shorts.json', ''),
        subs=d.get('channel_follower_count'),
        n=len(e),
        med_all=st.median(views) if views else 0,
        med_rec=st.median(rec) if rec else 0,
        maxv=max(views) if views else 0,
        p1m=sum(1 for v in views if v >= 1_000_000) / len(views) * 100 if views else 0,
        p100k=sum(1 for v in views if v >= 100_000) / len(views) * 100 if views else 0,
        minv=views[-1] if views else 0,
    ))

rows.sort(key=lambda r: -(r['med_rec'] or 0))
print(f"{'channel':28} {'subs':>12} {'n':>5} {'med_all':>10} {'med_rec30':>10} {'max':>12} {'%>=1M':>6} {'%>=100k':>7} {'oldest':>10}")
for r in rows:
    print(f"{r['name'][:28]:28} {(r['subs'] or 0):>12,} {r['n']:>5} {int(r['med_all']):>10,} {int(r['med_rec']):>10,} {r['maxv']:>12,} {r['p1m']:>6.1f} {r['p100k']:>7.1f} {r['minv']:>10,}")

json.dump(rows, open('summary.json', 'w'), indent=1)
