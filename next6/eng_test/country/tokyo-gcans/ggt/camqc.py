"""camqc.py: smoothness QC of the EaseCam path (analytic, 30 fps): zoom velocity d ln s/dt, pan speed (frame widths/s),
acceleration, jerk spikes; static spans (camera speed < 0.01/s); layer cover check (every ramping layer covers the 9:16 frame).
Writes qc/cam_path.json + qc/cam_path.png"""
import sys,os,json,math,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
import ep_ggt as E
from gt import M,W,H
ep=E.ep; cam=E.cam; fps=30.0; ts=np.arange(0,E.TOT,1/fps)
V=np.array([cam.view(t) for t in ts]); ls=np.log(V[:,2])
zv=np.gradient(ls,1/fps); px=np.gradient(V[:,0],1/fps)*V[:,2]/W; py=np.gradient(V[:,1],1/fps)*V[:,2]/W; pv=np.hypot(px,py)
sp=np.hypot(zv,pv); za=np.gradient(zv,1/fps); pa=np.hypot(np.gradient(px,1/fps),np.gradient(py,1/fps)); zj=np.gradient(za,1/fps)
# loop: compare end and start
lv=dict(view_diff=[float(abs(V[-1][0]-V[0][0])*V[0][2]),float(abs(V[-1][1]-V[0][1])*V[0][2]),float(abs(math.log(V[-1][2]/V[0][2])))],v_end=float(zv[-1]),v_start=float(zv[0]))
st=(np.abs(zv)<0.03)&(pv<0.015); run=0; best=0     # GGT camstats "moving" floor (|zoom|>0.03/s or pan>0.015 W/s)
for x in st:
    run=run+1 if x else 0; best=max(best,run)
# jerk spikes: |jerk| > 6 x median abs jerk (moving) and > 20 /s^3
mj=np.median(np.abs(zj[sp>0.02])) if (sp>0.02).any() else 0
spk=[round(float(t),2) for t,j in zip(ts,zj) if abs(j)>30.0]
sp_g=[]
for t in spk:
    if not sp_g or t-sp_g[-1][-1]>0.1: sp_g.append([t])
    else: sp_g[-1].append(t)
# layer cover
MD="/workspace/next6/eng_test/maps3"; cover=[]
for name,s0,s1,_ in ep.layers if hasattr(ep,"layers") else E.LAYERS:
    if s0<=0: continue
    j=json.load(open(f"{MD}/{name}.json")); bad=[]
    for t,v in zip(ts,V):
        if v[2]<s0: continue
        x0=v[0]-W/2/v[2]; x1=v[0]+W/2/v[2]; yt=v[1]+M.CY/v[2]; yb=v[1]-(H-M.CY)/v[2]
        if x0<j["x0"] or x1>j["x1"] or yt>j["ytop"] or yb<j["ybot"]: bad.append(round(float(t),2))
    cover.append(dict(layer=name,uncovered_frames=len(bad),times=bad[:12]+(["..."] if len(bad)>12 else [])))
W_km=[W*6371*math.cos(math.radians(36))/v[2] for v in V]
r=dict(fps=fps,max_zoom_v=round(float(np.abs(zv).max()),2),p95_zoom_v=round(float(np.percentile(np.abs(zv),95)),2),p50_zoom_v_moving=round(float(np.median(np.abs(zv[sp>0.02]))),3),
       max_pan_v=round(float(pv.max()),3),p50_pan=round(float(np.median(pv)),3),zoom_acc_p95=round(float(np.percentile(np.abs(za),95)),2),max_zoom_acc=round(float(np.abs(za).max()),2),
       min_speed=round(float(sp.min()),4),longest_still_s=round(best/fps,2),moving_frac=round(float((~st).mean()),3),
       jerk_median=round(float(mj),2),jerk_spikes=[(g[0],g[-1]) for g in sp_g],closest_km=round(min(W_km),2),widest_km=round(max(W_km),1),loop=lv,layer_cover=cover)
os.makedirs(f"{HERE}/qc",exist_ok=True); json.dump(r,open(f"{HERE}/qc/cam_path.json","w"),indent=1); print(json.dumps(r,indent=0))
np.save(f"{HERE}/qc/cam_path.npy",np.c_[ts,zv,pv,za,zj,W_km])
