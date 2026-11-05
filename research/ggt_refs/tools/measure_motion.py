"""Quantitative motion / region-mark / beat-sync measurement for GGT refs and ours.
Never invent numbers — every figure comes from ffmpeg frames + optical flow / frame-diff / captions.
"""
import os, json, subprocess, re, math, sys
from collections import defaultdict
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

D = '/workspace/research/ggt_refs'
OUT = f'{D}/motion'
os.makedirs(OUT, exist_ok=True)
FONT = '/usr/share/fonts/truetype/sand-box/google/Archivo Black/ArchivoBlack-Regular.ttf'

def dur(f):
    return float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f],
                                capture_output=True,text=True).stdout)

def words_json3(p):
    if not os.path.exists(p): return []
    j=json.load(open(p)); ws=[]
    for e in j.get('events',[]):
        t0=e.get('tStartMs',0)/1000
        for s in e.get('segs',[]) or []:
            w=(s.get('utf8') or '').strip()
            if w and w!='\n': ws.append((t0+s.get('tOffsetMs',0)/1000, w))
    return ws

def words_lines(slug):
    """ours: absolute word onsets from tts/words.json [[rel_start,rel_end,word],...] + layout line starts."""
    base=f'/workspace/next6/eng_test/country/{slug}/ggt'
    L=json.load(open(f'{base}/lines.json'))
    lay=json.load(open(f'{base}/layout.json'))
    TL=lay.get('lines') or {}
    W=json.load(open(f'{base}/tts/words.json')) if os.path.exists(f'{base}/tts/words.json') else {}
    ws=[]
    for lid, txt in (L.items() if isinstance(L,dict) else []):
        span=TL.get(lid)
        if isinstance(span,(list,tuple)) and len(span)>=2: a,b=float(span[0]),float(span[1])
        else: continue
        rel=W.get(lid) or []
        toks=txt.split()
        if rel and isinstance(rel[0],(list,tuple)) and len(rel[0])>=3:
            for r in rel:
                ws.append((a+float(r[0]), str(r[2])))
        elif rel and len(rel)==len(toks):
            for i,w in enumerate(toks):
                r=rel[i]
                if isinstance(r,(int,float)): t=a+float(r)
                elif isinstance(r,(list,tuple)): t=a+float(r[0])
                elif isinstance(r,dict): t=a+float(r.get('start') or r.get('t') or 0)
                else: t=a+i*(b-a)/max(1,len(toks))
                ws.append((t,w))
        else:
            dt=(b-a)/max(1,len(toks))
            for i,w in enumerate(toks): ws.append((a+i*dt,w))
    return ws


PLACE_RE = re.compile(
    r'\b(Alaska|Russia|Russian|USA|America|American|Britain|British|Canada|Canadian|'
    r'St\.?\s*Petersburg|Crimea|Crimean|Yukon|Klondike|Prudhoe|Bering|Seward|'
    r'Spain|Spanish|Morocco|Moroccan|Ceuta|Melilla|Portugal|Portuguese|Manhattan|'
    r'Europe|European|Africa|African|EU|New York|'
    r'Egypt|Egyptian|Nile|Cairo|Damietta|Rosetta|Delta|Belgium|Belgian|desert|valley|'
    r'Chile|Bolivia|Korea|Korean|Pakistan|Afghanistan|Iran|India|Taliban|Wallace|'
    r'Texas|Canada|Mexico|China|Japan|Israel|Palestine|Ukraine|Germany|France|'
    r'Gibraltar|Strait|Pacific|Atlantic|Mediterranean)\b', re.I)

def place_mentions(ws):
    """collapse consecutive same-place mentions; return list of (t, canonical)."""
    out=[]; last=None
    for t,w in ws:
        m=PLACE_RE.search(w)
        if not m: 
            # multi-word: peek
            continue
        name=m.group(1)
        can=name.title()
        # normalize
        for a,b in [('Russian','Russia'),('Americans','USA'),('American','USA'),('Usa','USA'),
                    ('British','Britain'),('Canadian','Canada'),('Spanish','Spain'),
                    ('Moroccan','Morocco'),('Portuguese','Portugal'),('Egyptian','Egypt'),
                    ('Belgian','Belgium'),('European','Europe'),('African','Africa'),
                    ('St. Petersburg','St Petersburg'),('Crimean','Crimea')]:
            if can==a: can=b
        if can==last and out and t-out[-1][0]<1.5: continue
        out.append((t,can)); last=can
    # also scan joined windows of 3 words for multi-word places
    for i in range(len(ws)-1):
        phrase=' '.join(w for _,w in ws[i:i+3])
        for m in PLACE_RE.finditer(phrase):
            can=m.group(1).title()
            t=ws[i][0]
            if not any(abs(t-tt)<0.4 and c==can for tt,c in out):
                out.append((t,can))
    out.sort(); return out

def optical_flow_series(f, sample_hz=6):
    """Return list of (t, zoom_pct_s, pan_h_s, moving_bool). moving = zoom>1%/s or pan>2%H/s (same as measure.py)."""
    cap=cv2.VideoCapture(f); fps=cap.get(5) or 30; step=max(1,int(round(fps/sample_hz)))
    prev=None; out=[]; i=0
    while True:
        ok,fr=cap.read()
        if not ok: break
        if i%step==0:
            g=cv2.cvtColor(cv2.resize(fr,(270,480)),cv2.COLOR_BGR2GRAY)
            if prev is not None:
                p0=cv2.goodFeaturesToTrack(prev,300,0.01,6)
                z=pan=None
                if p0 is not None and len(p0)>12:
                    p1,st,_=cv2.calcOpticalFlowPyrLK(prev,g,p0,None)
                    a=p0[st==1]; b=p1[st==1]
                    if len(a)>12:
                        M,inl=cv2.estimateAffinePartial2D(a,b,ransacReprojThreshold=2.0)
                        if M is not None and inl.sum()>10:
                            s=float(np.hypot(M[0,0],M[1,0])); z=abs(np.log(s))*sample_hz*100
                            pan=float(np.hypot(M[0,2],M[1,2]))*sample_hz/480
                if z is None: z,pan=0.0,0.0
                moving=(z>1.0) or (pan>0.02)
                out.append((i/fps, z, pan, moving))
            prev=g
        i+=1
    return out

def longest_false_run(flags, times):
    """flags aligned with times; return longest contiguous False duration and its start."""
    best=0.0; best_t=0.0; run=0.0; run_t=None; prev_t=None
    for t,f in zip(times, flags):
        if not f:
            if run_t is None: run_t=t; run=0.0
            if prev_t is not None: run += t-prev_t
            if run>best: best=run; best_t=run_t
        else:
            run_t=None; run=0.0
        prev_t=t
    return round(best,2), round(best_t or 0,2)

def local_events(f, hz=10):
    """Frame-diff local graphic events (same idea as events.py). Returns event times."""
    cap=cv2.VideoCapture(f); fps=cap.get(5) or 30; step=max(1,int(round(fps/hz)))
    prev=None; sig=[]; i=0
    while True:
        ok,fr=cap.read()
        if not ok: break
        if i%step==0:
            g=cv2.cvtColor(cv2.resize(fr,(108,192)),cv2.COLOR_BGR2GRAY).astype(np.int16)
            if prev is not None:
                d=np.abs(g-prev); sig.append((i/fps, float(np.percentile(d,98)), float(d.mean())))
            prev=g
        i+=1
    if not sig: return [], {}
    t=np.array([s[0] for s in sig]); p98=np.array([s[1] for s in sig]); mn=np.array([s[2] for s in sig])
    thr=max(25, float(np.median(p98))*2.2)
    ev=[]
    for k in range(1,len(t)-1):
        if p98[k]>=thr and p98[k]>=p98[k-1] and p98[k]>=p98[k+1] and (not ev or t[k]-ev[-1]>0.35):
            ev.append(float(t[k]))
    # classify rough entrance style by looking at mean vs p98 around event
    styles=[]
    for et in ev:
        ks=[k for k,tt in enumerate(t) if abs(tt-et)<0.25]
        if not ks: styles.append('unknown'); continue
        local_mn=float(np.mean(mn[ks])); local_p=float(np.mean(p98[ks]))
        # whole-frame flash/whip vs local pop
        if local_mn>35: styles.append('flash_or_whip')
        elif local_p>60 and local_mn<20: styles.append('snap_pop')
        elif local_p>40: styles.append('draw_or_wipe')
        else: styles.append('soft')
    gaps=np.diff(ev) if len(ev)>1 else np.array([0.0])
    meta=dict(events=len(ev), events_per_10s=round(len(ev)/max(0.1,t[-1])*10,2),
              median_gap_s=round(float(np.median(gaps)),2) if len(gaps) else None,
              p90_gap_s=round(float(np.percentile(gaps,90)),2) if len(gaps) else None,
              max_gap_s=round(float(gaps.max()),2) if len(gaps) else None,
              style_counts={s:styles.count(s) for s in sorted(set(styles))})
    return ev, meta

def cam_moves_per_10s(series):
    """Count distinct camera-move segments (contiguous moving=True runs) per 10s of duration."""
    if not series: return 0.0, []
    T=series[-1][0]
    segs=[]; in_m=False; st=None
    for t,z,p,m in series:
        if m and not in_m: in_m=True; st=t
        elif not m and in_m: segs.append((st,t)); in_m=False
    if in_m: segs.append((st, series[-1][0]))
    # also count direction changes as separate moves if gap in zoom sign... keep simple: segments
    rate=len(segs)/max(0.1,T)*10
    return round(rate,2), [(round(a,2),round(b,2)) for a,b in segs]

def keyword_offsets(ev, places):
    """For each place mention, nearest graphic event offset (event - word). Negative = graphic before word."""
    if not ev or not places: return []
    offs=[]
    for t,name in places:
        nearest=min(ev, key=lambda e: abs(e-t))
        offs.append(dict(place=name, word_t=round(t,3), event_t=round(nearest,3), offset_ms=round((nearest-t)*1000)))
    return offs

def measure_video(tag, path, words=None, places_manual=None):
    print(f'== {tag}', flush=True)
    T=dur(path)
    series=optical_flow_series(path)
    times=[s[0] for s in series]
    moving=[s[3] for s in series]
    Z=np.array([s[1] for s in series]); P=np.array([s[2] for s in series])
    moving_frac=float(np.mean(moving)) if moving else 0.0
    longest_still, still_at = longest_false_run(moving, times)
    cam_rate, cam_segs = cam_moves_per_10s(series)

    ev, emeta = local_events(path)
    # graphic motion = local event OR camera moving
    # build combined motion flag at series times
    graphic_flags=[]
    for t,z,p,m in series:
        near_ev = any(abs(t-e)<0.4 for e in ev)
        graphic_flags.append(m or near_ev)
    longest_nographic, ng_at = longest_false_run(graphic_flags, times)

    ws = words if words is not None else []
    places = places_manual if places_manual is not None else place_mentions(ws)
    offs = keyword_offsets(ev, places)
    # sync quality: share of places with an event within [-0.08, +0.35] s of word (graphic slightly before or just after)
    if offs:
        tight=[o for o in offs if -80 <= o['offset_ms'] <= 350]
        sync_share=round(len(tight)/len(offs),2)
        med_off=int(np.median([o['offset_ms'] for o in offs]))
    else:
        sync_share=None; med_off=None

    # region mark share: for refs we cannot perfectly know markers from pixels alone;
    # approximate: a place is "marked" if a local event falls within 1.0 s of its mention
    # (fills/loops/labels create local change). Manual override later for ours via scenes.
    marked=0
    for t,name in places:
        if any(abs(e-t)<=1.0 for e in ev): marked+=1
    mark_share=round(marked/len(places),2) if places else None

    r=dict(
        file=os.path.basename(path), duration=round(T,2),
        camera=dict(
            moves_per_10s=cam_rate, n_move_segments=len(cam_segs),
            moving_frac=round(moving_frac,3),
            zoom_pct_s_median=round(float(np.median(Z)),2) if len(Z) else None,
            pan_h_s_median=round(float(np.median(P)),3) if len(P) else None,
            longest_no_camera_s=longest_still, longest_no_camera_at=still_at,
            move_segments=cam_segs[:40],
        ),
        graphics=dict(
            entrances_per_10s=emeta.get('events_per_10s'),
            n_entrances=emeta.get('events'),
            median_gap_s=emeta.get('median_gap_s'),
            p90_gap_s=emeta.get('p90_gap_s'),
            max_gap_s=emeta.get('max_gap_s'),
            style_counts=emeta.get('style_counts'),
            longest_no_graphic_s=longest_nographic, longest_no_graphic_at=ng_at,
            event_times=[round(x,2) for x in ev],
        ),
        region_marks=dict(
            narrated_places=[{'t':round(t,2),'name':n} for t,n in places],
            n_places=len(places), n_marked_approx=marked, mark_share_approx=mark_share,
            note='approx=local-event within 1.0s of place mention; ours also get scene-audit below',
        ),
        beat_sync=dict(
            n_place_mentions=len(places),
            median_offset_ms=med_off,
            share_within_m80_p350=sync_share,
            offsets=offs[:40],
        ),
    )
    json.dump(r, open(f'{OUT}/{tag}.json','w'), indent=1)
    print(json.dumps({k:r[k] for k in ('duration','camera','graphics')}, indent=1)[:900], flush=True)
    return r

def median_of(vals):
    vals=[v for v in vals if v is not None]
    return None if not vals else round(float(np.median(vals)),2)

if __name__=='__main__':
    refs=[
        ('ref_O96MiXxXz6k', f'{D}/ref_O96MiXxXz6k.mp4', f'{D}/ref_O96MiXxXz6k.en.json3'),
        ('ref_b-2lOYwi9q8', f'{D}/ref_b-2lOYwi9q8.mp4', f'{D}/ref_b-2lOYwi9q8.en.json3'),
        ('ref_mB1U5W8nwTg', f'{D}/ref_mB1U5W8nwTg.mp4', f'{D}/ref_mB1U5W8nwTg.en.json3'),
        ('ref_v-LJaB8y438', f'{D}/ref_v-LJaB8y438.mp4', f'{D}/ref_v-LJaB8y438.en.json3'),
        ('ref_yMplWGXdA3Q', f'{D}/ref_yMplWGXdA3Q.mp4', f'{D}/ref_yMplWGXdA3Q.en.json3'),
        ('ref2_sBbMTPhw91U', f'{D}/ref2_sBbMTPhw91U.mp4', f'{D}/ref2_sBbMTPhw91U.en.json3'),
        ('ref3_Fbc6mTjcDqg', f'{D}/ref3_Fbc6mTjcDqg.mp4', f'{D}/ref3_Fbc6mTjcDqg.en.json3'),
    ]
    ours=[
        ('ours_alaska_cur', f'{OUT}/ours_alaska_cur.mp4', 'alaska-purchase'),
        ('ours_spain_cur', f'{OUT}/ours_spain_cur.mp4', 'spain-africa-cities'),
        ('ours_egypt_cur', f'{OUT}/ours_egypt_cur.mp4', 'egypt-nile-ribbon'),
    ]
    allr={}
    for tag,path,sub in refs:
        ws=words_json3(sub)
        allr[tag]=measure_video(tag, path, words=ws)
    for tag,path,slug in ours:
        # prefer json3 if we have captions; else lines
        ws=words_lines(slug)
        allr[tag]=measure_video(tag, path, words=ws)

    # summary medians for GGT refs only (primary bar) and all refs
    ggt=[allr[k] for k in allr if k.startswith('ref_')]
    def collect(path):
        cur=ggt
        vals=[]
        for r in cur:
            x=r
            for p in path.split('.'): x=x.get(p) if isinstance(x,dict) else None
            vals.append(x)
        return median_of(vals), vals

    summary=dict(
        ggt_medians=dict(
            cam_moves_per_10s=collect('camera.moves_per_10s'),
            moving_frac=collect('camera.moving_frac'),
            longest_no_camera_s=collect('camera.longest_no_camera_s'),
            entrances_per_10s=collect('graphics.entrances_per_10s'),
            longest_no_graphic_s=collect('graphics.longest_no_graphic_s'),
            mark_share_approx=collect('region_marks.mark_share_approx'),
            median_offset_ms=collect('beat_sync.median_offset_ms'),
            sync_share=collect('beat_sync.share_within_m80_p350'),
            zoom_pct_s_median=collect('camera.zoom_pct_s_median'),
        ),
        ours_cur={k:allr[k] for k in allr if k.startswith('ours_')},
    )
    json.dump(dict(videos=allr, summary=summary), open(f'{OUT}/MOTION_RAW.json','w'), indent=1)
    print('SUMMARY', json.dumps(summary['ggt_medians'], indent=1), flush=True)
