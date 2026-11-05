#!/usr/bin/env python3
"""GlobeFlip reference measurement + motion gate (t899u/t900u/t901u/t904u).

  refmeasure.py ref <tag> <mp4> [--json3 captions.en.json3] [--group ggt|cog] [--types size,people,...]
      measure one reference video and store it in refs_metrics.json (then recomputes medians + thresholds)
  refmeasure.py medians            recompute medians + thresholds from all stored refs
  refmeasure.py ours <slug> <mp4> [--out file.json]
      measure our built mp4 the same way; exit 1 and print BLOCK lines if it misses a threshold (ggt_build 'refgate' stage)

Method (same for refs and ours; MOTION.md):
  camera  = OpenCV LK optical flow + affine-partial fit on frames 1/6 s apart (270x480). moving = zoom > 1 %/s or pan > 0.02 H/s.
  graphic = frame-diff peaks at 10 Hz (p98 >= max(25, 1.8 x rolling median p98 over +-3 s), min gap 0.35 s), style heuristic snap_pop/draw_or_wipe/flash_or_whip.
  places  = toponym regex on caption words (json3) or our tts/words.json; sync offset = nearest graphic entrance - word onset.
  transitions = per camera-move segment: zoom_push_in / zoom_pull_out / pan_follow / whip_blur / dive_zoom_through, + hard cuts (scene>0.30).
Thresholds are the medians of the 'ggt' group (primary copy bar, t901u). The checker (engine/anim) reads them from refs_metrics.json.
Judgment-only items (icon quality, transition feel) are NOT measured here: see REF_REVIEW_CHECKLIST.md."""
import os, sys, json, re, subprocess, math
import numpy as np
TPL=os.path.dirname(os.path.abspath(__file__)); DB=os.path.join(TPL,'refs_metrics.json')
MOVE_ZOOM=1.0; MOVE_PAN=0.02
TOPO=re.compile(r"\b(Alaska|Russia|Russian|USA|America|American|Britain|British|Canada|Canadian|Petersburg|Crimea|Crimean|Yukon|Klondike|"
    r"Prudhoe|Bering|Spain|Spanish|Morocco|Moroccan|Ceuta|Melilla|Portugal|Manhattan|Europe|European|Africa|African|Egypt|Egyptian|Nile|"
    r"Cairo|Damietta|Rosetta|Delta|Belgium|desert|valley|Chile|Bolivia|Peru|Argentina|Korea|Korean|Pakistan|Afghanistan|Iran|India|"
    r"Wallace|Texas|Mexico|China|Japan|Ukraine|Germany|France|Gibraltar|Strait|Pacific|Atlantic|Mediterranean|Asia|Australia|Bali|Lombok|Borneo)\b",re.I)
def dur(f): return float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f],capture_output=True,text=True).stdout)
def words_json3(p):
    if not p or not os.path.exists(p): return []
    j=json.load(open(p)); ws=[]
    for e in j.get('events',[]):
        t0=e.get('tStartMs',0)/1000
        for s in e.get('segs',[]) or []:
            w=(s.get('utf8') or '').strip()
            if w and w!='\n': ws.append((t0+s.get('tOffsetMs',0)/1000,w))
    return ws
def words_ours(slug):
    base=f'/workspace/next6/eng_test/country/{slug}/ggt'
    L=json.load(open(f'{base}/lines.json')); TL=json.load(open(f'{base}/layout.json')).get('lines',{}); W=json.load(open(f'{base}/tts/words.json'))
    ws=[]
    for k,txt in L.items():
        if k not in TL: continue
        a=float(TL[k][0])
        for r in W.get(k) or []:
            if isinstance(r,(list,tuple)) and len(r)>=3: ws.append((a+float(r[0]),str(r[2])))
    return sorted(ws)
def places(ws):
    out=[]
    for t,w in ws:
        m=TOPO.search(w)
        if not m: continue
        n=m.group(1).title()
        if out and out[-1][1]==n and t-out[-1][0]<1.5: continue
        out.append((t,n))
    return out
def flow(f,hz=6):
    import cv2
    cap=cv2.VideoCapture(f); fps=cap.get(5) or 30; step=max(1,int(round(fps/hz))); prev=None; out=[]; i=0
    while True:
        ok,fr=cap.read()
        if not ok: break
        if i%step==0:
            g=cv2.cvtColor(cv2.resize(fr,(270,480)),cv2.COLOR_BGR2GRAY)
            if prev is not None:
                z=p=0.0; diff=float(np.abs(g.astype(np.int16)-prev.astype(np.int16)).mean()); sharp=float(cv2.Laplacian(g,cv2.CV_64F).var())
                p0=cv2.goodFeaturesToTrack(prev,300,0.01,6)
                if p0 is not None and len(p0)>12:
                    p1,st,_=cv2.calcOpticalFlowPyrLK(prev,g,p0,None); a=p0[st==1]; b=p1[st==1]
                    if len(a)>12:
                        M,inl=cv2.estimateAffinePartial2D(a,b,ransacReprojThreshold=2.0)
                        if M is not None and inl.sum()>10:
                            z=float(np.log(np.hypot(M[0,0],M[1,0])))*hz*100; p=float(np.hypot(M[0,2],M[1,2]))*hz/480
                out.append((i/fps,z,p,abs(z)>MOVE_ZOOM or p>MOVE_PAN,diff,sharp))
            prev=g
        i+=1
    return out
def events(f,hz=10):
    import cv2
    cap=cv2.VideoCapture(f); fps=cap.get(5) or 30; step=max(1,int(round(fps/hz))); prev=None; sig=[]; i=0
    while True:
        ok,fr=cap.read()
        if not ok: break
        if i%step==0:
            g=cv2.cvtColor(cv2.resize(fr,(108,192)),cv2.COLOR_BGR2GRAY).astype(np.int16)
            if prev is not None:
                d=np.abs(g-prev); sig.append((i/fps,float(np.percentile(d,98)),float(d.mean())))
            prev=g
        i+=1
    if len(sig)<3: return [],{}
    t=np.array([s[0] for s in sig]); p98=np.array([s[1] for s in sig]); mn=np.array([s[2] for s in sig])
    # local baseline (t902u fix): a graphic entrance is a p98 peak >= 1.8 x the rolling median over +-3 s (floor 25).
    # A global median let long waving flag fills / textured zooms hide every pop (Alaska 1.56 vs 3.24 local).
    W=30; thr=np.array([max(25.0,1.8*float(np.median(p98[max(0,k-W):k+W+1]))) for k in range(len(p98))]); ev=[]; st={}
    for k in range(1,len(t)-1):
        if p98[k]>=thr[k] and p98[k]>=p98[k-1] and p98[k]>=p98[k+1] and (not ev or t[k]-ev[-1]>0.35):
            ev.append(float(t[k])); s='flash_or_whip' if mn[k]>35 else 'snap_pop' if (p98[k]>60 and mn[k]<20) else 'draw_or_wipe' if p98[k]>40 else 'soft'; st[s]=st.get(s,0)+1
    return ev,st
def cuts(f):
    r=subprocess.run(['ffmpeg','-v','info','-i',f,'-vf',"scale=270:480,select='gt(scene,0.30)',showinfo",'-an','-f','null','-'],capture_output=True,text=True).stderr
    return [float(x) for x in re.findall(r'pts_time:([\d.]+)',r)]
def longest(flags,times):
    best=(0.0,0.0); st=None
    for t,f in zip(times,flags):
        if f: st=None
        else:
            if st is None: st=t
            if t-st>best[0]: best=(t-st,st)
    return round(best[0],2),round(best[1],2)
def measure(f,ws):
    T=dur(f); fl=flow(f); ev,styles=events(f); ct=cuts(f)
    ts=[x[0] for x in fl]; mv=[x[3] for x in fl]
    segs=[]; st=None
    for x in fl:
        if x[3] and st is None: st=x
        elif not x[3] and st is not None: segs.append((st[0],x[0])); st=None
    if st is not None: segs.append((st[0],fl[-1][0]))
    # transitions per segment (mid-sample)
    tr=dict(zoom_push_in=0,zoom_pull_out=0,pan_follow=0,whip_blur=0,dive_zoom_through=0,hard_cut=len(ct))
    for a,b in segs:
        if b-a<0.3: continue
        mid=min(fl,key=lambda x:abs(x[0]-(a+b)/2)); _,z,p,_,diff,sharp=mid
        if diff>30 and sharp<60: tr['whip_blur']+=1
        elif abs(z)>40: tr['dive_zoom_through']+=1
        elif z>MOVE_ZOOM and z>=p*100: tr['zoom_push_in']+=1
        elif z<-MOVE_ZOOM and -z>=p*100: tr['zoom_pull_out']+=1
        else: tr['pan_follow']+=1
    gfx=[x[3] or any(abs(x[0]-e)<0.4 for e in ev) for x in fl]
    pl=places(ws); offs=[]
    for t,n in pl:
        if ev: e=min(ev,key=lambda q:abs(q-t)); offs.append(round((e-t)*1000))
    marked=sum(1 for t,_ in pl if any(abs(e-t)<=1.0 for e in ev))
    Z=[abs(x[1]) for x in fl]; P=[x[2] for x in fl]
    lc,lca=longest(mv,ts); lg,lga=longest(gfx,ts)
    return dict(file=f,duration=round(T,2),
        cam_moves_per_10s=round(len(segs)/T*10,2),moving_frac=round(float(np.mean(mv)) if mv else 0,3),
        zoom_pct_s_median=round(float(np.median(Z)),2) if Z else None,pan_h_s_median=round(float(np.median(P)),3) if P else None,
        longest_no_camera_s=lc,longest_no_camera_at=lca,longest_no_graphic_s=lg,longest_no_graphic_at=lga,
        entrances_per_10s=round(len(ev)/T*10,2),entrance_styles=styles,transitions=tr,
        n_places=len(pl),mark_share_approx=round(marked/len(pl),2) if pl else None,
        median_offset_ms=int(np.median(offs)) if offs else None)
KEYS=['cam_moves_per_10s','moving_frac','zoom_pct_s_median','pan_h_s_median','longest_no_camera_s','longest_no_graphic_s','entrances_per_10s','mark_share_approx','median_offset_ms']
def load(): return json.load(open(DB)) if os.path.exists(DB) else dict(refs={},medians={},thresholds={})
def recompute(D):
    for g in ('ggt','cog','all'):
        R=[r for r in D['refs'].values() if g=='all' or r.get('group')==g]
        D['medians'][g]={k:(round(float(np.median([r[k] for r in R if r.get(k) is not None])),3) if any(r.get(k) is not None for r in R) else None) for k in KEYS}
        D['medians'][g]['n']=len(R)
    m=D['medians']['ggt']
    D['thresholds']=dict(
        cam_still_max_s=m['longest_no_camera_s'], gfx_still_max_s=m['longest_no_graphic_s'], entrance_min_per_10s=m['entrances_per_10s'],
        moving_frac_min=round(m['moving_frac']*0.9,3),   # gate: >= 90 % of the GGT median moving share
        sync_tol_ms=80, sync_share_min=0.70, snap_lead_ms=40,
        source='medians of group ggt (5 GeoGlobeTales refs), recomputed by refmeasure.py; t901u copy-first bar')
    # type coverage
    cov={t:0 for t in ('size','people','borders','why','route')}
    for r in D['refs'].values():
        for t in r.get('types',[]): cov[t]=cov.get(t,0)+1
    D['type_coverage']=cov; D['types_under_2']=[t for t,n in cov.items() if n<2]
    json.dump(D,open(DB,'w'),indent=1); return D
def thresholds():
    D=load(); return D.get('thresholds') or {}
def gate(r,th):
    bad=[]
    if r['longest_no_camera_s']>th['cam_still_max_s']+0.01: bad.append(f"STATIC_VIDEO cam still {r['longest_no_camera_s']}s at {r['longest_no_camera_at']}s > {th['cam_still_max_s']}s")
    if r['longest_no_graphic_s']>th['gfx_still_max_s']+0.01: bad.append(f"STATIC_VIDEO no-graphic {r['longest_no_graphic_s']}s at {r['longest_no_graphic_at']}s > {th['gfx_still_max_s']}s")
    if r['entrances_per_10s']<th['entrance_min_per_10s']-0.01: bad.append(f"BEAT_SYNC_VIDEO entrances {r['entrances_per_10s']}/10s < {th['entrance_min_per_10s']}")
    if r['moving_frac']<th['moving_frac_min']-0.001: bad.append(f"STATIC_VIDEO moving share {r['moving_frac']} < {th['moving_frac_min']}")
    return bad
def main(a):
    if len(a)<2: print(__doc__); return 2
    cmd=a[1]; opt=lambda k,d=None: a[a.index(k)+1] if k in a else d
    if cmd=='ref':
        tag,f=a[2],a[3]; D=load(); r=measure(f,words_json3(opt('--json3')))
        r.update(group=opt('--group','ggt'),types=[x for x in (opt('--types','') or '').split(',') if x]); D['refs'][tag]=r; recompute(D)
        print(json.dumps({k:r[k] for k in KEYS+['transitions','entrance_styles']})); return 0
    if cmd=='medians': D=recompute(load()); print(json.dumps(dict(medians=D['medians'],thresholds=D['thresholds'],coverage=D['type_coverage']),indent=1)); return 0
    if cmd=='ours':
        slug,f=a[2],a[3]; th=thresholds()
        if not th: print('BLOCK no refs_metrics.json thresholds'); return 1
        r=measure(f,words_ours(slug)); bad=gate(r,th); r.update(thresholds=th,blocking=bad)
        out=opt('--out')
        if out: json.dump(r,open(out,'w'),indent=1)
        for b in bad: print('BLOCK',b)
        print('METRICS '+json.dumps({k:r[k] for k in KEYS}))
        return 1 if bad else 0
    print(__doc__); return 2
if __name__=='__main__': sys.exit(main(sys.argv))
