"""widekeys.py -> fit/wide_keys.json : camera keys (lon,lat,s) + roll keys from the per-frame registration fit/wide_c_*.json.
A frame is used only if the fit clearly beats our current camera (cost < 0.85*cur and cur-cost > 0.005); values are
median-smoothed (3 taps) so the camera eases like the original instead of jittering."""
import json,glob,math,numpy as np
R=sorted([r for f in glob.glob('fit/wide_c_*.json') for r in json.load(open(f))],key=lambda r:r['t'])
ok=[r for r in R if r['cost']<0.85*r['cur'] and r['cur']-r['cost']>0.005 and r['cost']<0.25]
def med(v): v=np.array(v,float); o=v.copy(); o[1:-1]=np.median(np.stack([v[:-2],v[1:-1],v[2:]]),0); return o
out=[]
# contiguous runs (step 0.25) are smoothed separately
runs=[];cur=[]
for r in ok:
    if cur and r['t']-cur[-1]['t']>0.26: runs.append(cur); cur=[]
    cur.append(r)
if cur: runs.append(cur)
for run in runs:
    L=med([r['lon'] for r in run]); A=med([r['lat'] for r in run]); S=np.exp(med([math.log(r['s']) for r in run])); Ro=med([r['roll'] for r in run])
    for r,l,a,s,ro in zip(run,L,A,S,Ro): out.append(dict(t=r['t'],lon=round(float(l),3),lat=round(float(a),3),s=round(float(s),1),roll=round(float(ro),2),gain=round(r['cur']-r['cost'],4)))
json.dump(dict(keys=out,runs=[[run[0]['t'],run[-1]['t']] for run in runs]),open('fit/wide_keys.json','w'),indent=0)
print('frames',len(R),'accepted',len(ok),'runs',[[run[0]['t'],run[-1]['t']] for run in runs])
