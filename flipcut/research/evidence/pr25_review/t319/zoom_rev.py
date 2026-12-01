import sys, json, math
HERE='/tmp/flipcut-pr25c/flipcut/timelapse/ggt_learning'
sys.path.insert(0,HERE); sys.path.insert(0,HERE+'/tests')
from pathlib import Path
import numpy as np
import episode_render as EP, camera_planner as CP, modules as MOD, style_system as SS, episode_kit as K
ep,run=sys.argv[1],sys.argv[2]
spec=EP.load_spec(Path(HERE)/'episodes'/f'{ep}.yaml'); timing=EP.load_timing(spec,Path('/workspace/redsea_dbg/ep_t'))
presets=json.loads((Path(HERE)/'geoglobetales_presets.json').read_text())
scene=EP.staging_spec(spec,timing); plan=CP.build_event_camera_plan(scene,presets); plan=MOD.IdentZoom(SS.load()).overlay(plan,scene)
m=json.load(open(f'{run}/{ep}.motion_traces.json'))['motion']
routes=spec['geo']['routes']
# map asset -> route: first route op using ship
rt_of={}
for b in spec['beats']:
    for op in b.get('ops') or []:
        if op.get('op')=='route' and op.get('ship'): rt_of.setdefault(op['ship'],op['route'])
def dense(pts,k=40):
    out=[]
    for a,b in zip(pts[:-1],pts[1:]):
        for i in range(k): u=i/k; out.append((a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u))
    out.append(tuple(pts[-1])); return out
res={}
for sid,rn in rt_of.items():
    D=dense(routes[rn]['waypoints'])
    rows=[x for x in m if x['id']==sid and x['visible']]
    S=[]
    for x in rows:
        lon,lat,span,_=plan.evaluate(x['t'])
        scr=np.array([K.MP_screen(p,lon,lat,span) for p in D])
        j=int(np.argmin((scr[:,0]-x['x'])**2+(scr[:,1]-x['y'])**2)); S.append((x['t'],j/40.0,float(np.hypot(scr[j,0]-x['x'],scr[j,1]-x['y'])), span))
    back=[]
    for (t0,s0,_,sp0),(t1,s1,e,sp1) in zip(S[:-1],S[1:]):
        if t1-t0<0.5 and s1<s0-0.05: back.append((round(t0,1),round(t1,1),round(s0,2),round(s1,2),round(sp0,2),round(sp1,2)))
    print(sid,rn,'samples',len(S),'max fit err px',round(max(e for *_,e,_ in [(a,b,c,d) for a,b,c,d in S]),1) if S else None)
    print('  path-index decreases (t0,t1,s0,s1,span0,span1):',back)
    res[sid]={'backward_steps':back,'n':len(S),'s':[(round(t,1),round(s,2)) for t,s,_,_ in S]}
json.dump(res,open(f'/workspace/ref_cmp/t319/zoom_rev_{ep}_{Path(run).name}.json','w'))

# --- cause check: is s(t) glued to the visible-lane end (lane_hi, 140px margin) while it decreases?
import math as _m
def hav(a,b):
    R=6371.0; la1,la2=_m.radians(a[1]),_m.radians(b[1]); dl=_m.radians(b[0]-a[0]); dp=la2-la1
    h=_m.sin(dp/2)**2+_m.cos(la1)*_m.cos(la2)*_m.sin(dl/2)**2; return 2*R*_m.asin(_m.sqrt(h))
sid='asia_container'
if sid in rt_of:
    D=dense(routes[rt_of[sid]]['waypoints']); cum=[0]
    for a,b in zip(D[:-1],D[1:]): cum.append(cum[-1]+hav(a,b))
    km=lambda s: cum[min(len(D)-1,int(round(s*40)))]
    rows=[x for x in m if x['id']==sid and x['visible']]
    out=[]
    for x,(t,s,_,sp) in zip(rows,res[sid]['s'] and [(a,b,0,0) for a,b in res[sid]['s']]):
        if not (22.8<=t<=27.0 or 43.8<=t<=45.6): continue
        lon,lat,span,_=plan.evaluate(t)
        scr=np.array([K.MP_screen(p,lon,lat,span) for p in D])
        ok=[i for i in range(len(D)) if 140<=scr[i,0]<=1080-140 and 140<=scr[i,1]<=1920-140]
        hi=(max(ok)/40.0) if ok else None; lo=(min(ok)/40.0) if ok else None
        out.append((t,s,lo,hi,round(km(s))))
    for o in out: print('  t=%.1f s=%.2f lane_lo=%s lane_hi=%s km_along=%d'%(o[0],o[1],o[2],o[3],o[4]))
    ss=[o for o in out if 22.9<=o[0]<=26.9]
    print('km moved backward during b04 zoom:', ss[0][4]-min(o[4] for o in ss))
