#!/usr/bin/env python3
"""Pick sample shorts per channel: newest, plus top-viewed in first 80 entries."""
import json, glob, os, sys, statistics as st

CH = {
 'GeoGlobeTales':3, 'NotWhatYouThink':3, 'TheInfographicsShow':3,
 'JackSucksAtGeography':2, 'DataBall':2, 'BranchEducation':1,
}
out = {}
for handle, k in CH.items():
    p = f'raw/{handle}_shorts.json'
    if not os.path.exists(p):
        continue
    d = json.load(open(p))
    e = [x for x in d['entries'] if x.get('id')]
    picks = []
    if e:
        picks.append(e[0])                       # newest
    top = sorted(e[:80], key=lambda x: -(x.get('view_count') or 0))
    for x in top:
        if len(picks) >= k:
            break
        if x['id'] not in [y['id'] for y in picks]:
            picks.append(x)
    out[handle] = [dict(id=x['id'], title=x.get('title'), views=x.get('view_count')) for x in picks]
    print(handle, [(x['id'], x['views'], x['title'][:50]) for x in out[handle]])
json.dump(out, open('samples.json','w'), indent=1)
