import json,sys,numpy as np,collections
R,ep=sys.argv[1],sys.argv[2]
d=json.load(open(f'{R}/{ep}.label_traces.json'))['traces']
by=collections.defaultdict(list)
for r in d: by[r['id']].append(r)
rows=[]
for k,v in by.items():
    v=sorted(v,key=lambda r:r['t']); v=[r for r in v if r['alpha']>=0.5]
    if len(v)<4: continue
    t=np.array([r['t'] for r in v]); 
    cx=np.array([(r['ink'][0]+r['ink'][2])/2 for r in v]); cy=np.array([(r['ink'][1]+r['ink'][3])/2 for r in v])
    ax=np.array([r['ax'] for r in v]); ay=np.array([r['ay'] for r in v])
    ox=cx-ax; oy=cy-ay    # label centre relative to its geo anchor
    dt=np.diff(t); ok=dt<0.35
    sp=np.hypot(np.diff(cx),np.diff(cy))[ok]/dt[ok]; asp=np.hypot(np.diff(ax),np.diff(ay))[ok]/dt[ok]
    osp=np.hypot(np.diff(ox),np.diff(oy))[ok]/dt[ok]
    if not len(sp): continue
    rows.append({'id':k,'kind':v[0]['kind'],'text':v[0]['text'],'t0':float(t[0]),'t1':float(t[-1]),'dwell_s':round(float(t[-1]-t[0]),1),
      'speed_med':round(float(np.median(sp)),1),'speed_p90':round(float(np.percentile(sp,90)),1),
      'anchor_speed_med':round(float(np.median(asp)),1),'offset_drift_med':round(float(np.median(osp)),1),'offset_drift_p90':round(float(np.percentile(osp,90)),1),
      'path_px':round(float(np.hypot(np.diff(cx),np.diff(cy)).sum()),0)})
json.dump(rows,open(f'/workspace/ref_cmp/t319/textmotion_{ep}_{R.rstrip("/").split("/")[-1]}.json','w'),indent=0)
for r in sorted(rows,key=lambda r:-r['speed_med'])[:14]: print(r['id'][:34].ljust(34),r['kind'][:9].ljust(9),'dwell',r['dwell_s'],'spd med/p90',r['speed_med'],r['speed_p90'],'anchor',r['anchor_speed_med'],'offset_drift med/p90',r['offset_drift_med'],r['offset_drift_p90'])
for k in ['number','country','water_body','place','event_title']:
    s=[r['speed_med'] for r in rows if r['kind']==k]
    if s: print(k,'n',len(s),'median-of-medians px/s',round(float(np.median(s)),1))
