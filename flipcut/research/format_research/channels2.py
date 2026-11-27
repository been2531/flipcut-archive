#!/usr/bin/env python3
"""Merge stats + dates into a final channel table (cadence, length, recency)."""
import json, statistics as st
from datetime import date

stats = {r['handle']: r for r in json.load(open('stats2.json'))}
dates = json.load(open('dates2.json'))
metrics = json.load(open('style_metrics.json'))

rows = []
for h, r in stats.items():
    d = dates.get(h, {}).get('items', [])
    ds = sorted(x['date'] for x in d if x['date'] and len(x['date']) == 10)
    ls = [x['len'] for x in d if x['len']]
    span = None
    if len(ds) >= 2:
        y0, m0, dd0 = map(int, ds[0].split('-'))
        y1, m1, dd1 = map(int, ds[-1].split('-'))
        days = (date(y1, m1, dd1) - date(y0, m0, dd0)).days
        span = round((len(ds) - 1) / (days / 7), 2) if days > 0 else None
    latest = ds[-1] if ds else ''
    rows.append(dict(
        handle=h, name=r['name'], subs=r['subs'], n=r['n'],
        med_rec=r['med_rec'], med_all=r['med_all'], maxv=r['maxv'], p1m=round(r['p1m']),
        vps=round(r['med_rec'] / r['subs'], 3) if r['subs'] else None,
        latest=latest, per_week=span, len_med=int(st.median(ls)) if ls else None,
        len_min=min(ls) if ls else None, len_max=max(ls) if ls else None,
        n90=(metrics.get(h) or {}).get('n90'), neutral=(metrics.get(h) or {}).get('neutral'),
        sat=(metrics.get(h) or {}).get('sat'), soft=(metrics.get(h) or {}).get('soft'),
        edge=(metrics.get(h) or {}).get('edge'), bg=(metrics.get(h) or {}).get('bg'),
    ))

rows.sort(key=lambda r: -(r['med_rec'] or 0))
json.dump(rows, open('channels2.json', 'w'), indent=1)
print(f"{'handle':24}{'subs':>10}{'n':>4}{'med30':>10}{'max':>10}{'v/s':>7}{'latest':>12}{' /wk':>6}{'len':>6}")
for r in rows:
    print(f"{r['handle'][:24]:24}{r['subs']:>10,}{r['n']:>4}{int(r['med_rec']):>10,}{r['maxv']:>10,}"
          f"{(r['vps'] or 0):>7.2f}{r['latest']:>12}{str(r['per_week']):>6}{str(r['len_med']):>6}")
