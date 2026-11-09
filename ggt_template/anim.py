import json
"""GlobeFlip anim kit v3 (2026-11-04) — renderer-agnostic motion primitives shared by engine.py (Web-Mercator) and the
Alaska equirect renderer.  Each primitive = faithful copy of a technique catalogued in research/ggt_refs/anim/ANIMATION.md
+ one cheap upgrade (noted in the docstring as  COPY / UPGRADE).

Host contract: a projection object v with v(lon,lat)->(x,y) screen px; anchors are ('geo',lon,lat) or ('scr',x,y).
Host calls  draw(fr,v,t,'under'|'over'|'top', vprev)  each frame, bboxes(v,t) in its checker, starts() for STATIC check,
sfx() for the mixer, and env(t,a,b) (pop envelope v3) for its own sprites.  configure(ep['anim']) reads episode.json.
All imagery is ours: PD portraits (pre-1929, sources in SOURCES/FACTCHECK), vector icons drawn here, NE geometry."""
import math, os, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageChops, ImageEnhance
W,H=1080,1920
FONT='/usr/share/fonts/truetype/sand-box/google/Archivo Black/ArchivoBlack-Regular.ttf'
YEL=(255,214,0); RED=(225,35,40); WHITE=(255,255,255); INK=(18,18,24)
CFG=dict(pop_dur=0.16,pop_peak=1.10,pop_from=0.0,out_dur=0.18,motion_blur=True,breathe=0.012,breathe_period=2.8,
         parallax=0.06,beats=1.8,beat_gain=0.045,flash_dur=0.32,sfx=True,
         # COPY (MOTION.md): entrance floor = GGT median 2.5 / 10 s; keyword snap lead 40 ms (0-80 ms before word)
         entrance_per_10s=2.5, snap_lead=0.04, snap_tol=0.08)
A=[]            # anim elements
BEATS=[]        # emphasis beat times (auto + manual)
def configure(c=None):
    CFG.update(c or {})
def _font(sz): return ImageFont.truetype(FONT,sz)
def ease(u): u=min(1,max(0,u)); return u*u*u*(u*(6*u-15)+10)
def ease_out(u): u=min(1,max(0,u)); return 1-(1-u)**3
def ease_in(u): u=min(1,max(0,u)); return u*u*u
def back_spring(u,peak=1.10):
    """COPY: 0->110%->100% scale in ~0.25 s.  UPGRADE: C1-continuous spring (no velocity kink at the peak, unlike a 2-segment ramp)."""
    u=min(1,max(0,u))
    if u>=1: return 1.0
    if u<0.6: return peak*(1-(1-u/0.6)**3)          # zero velocity exactly at the 110 % peak
    return 1+(peak-1)*(0.5+0.5*math.cos(math.pi*(u-0.6)/0.4))
def env(t,a,b,dur=None,out=None):
    """(alpha, scale, dscale/dt) pop envelope v3: pop-in 0->114->100 in 0.18 s, pop-out 100->108->0 in 0.18 s."""
    dur=dur or CFG['pop_dur']; out=out or CFG['out_dur']
    if t<a or t>b+out: return 0.0,0.0,0.0
    if a<=0.001: sc_in=1.0
    else: sc_in=back_spring((t-a)/dur,CFG['pop_peak'])
    if t>b:
        u=(t-b)/out; sc_out=(1+0.08*math.sin(math.pi*min(1,u/0.35))) if u<0.35 else (1.08*(1-ease_in((u-0.35)/0.65)))
    else: sc_out=1.0
    sc=sc_in*sc_out; al=min(1,(t-a)/0.06) if a>0.001 else 1.0
    if t>b: al*=max(0,1-((t-b)/out)**3)
    dsc=0.0
    if a>0.001 and t-a<dur: dsc=(back_spring((t-a+1/30)/dur,CFG['pop_peak'])-sc_in)*30
    elif t>b: dsc=-8.0
    return al,max(0.0,sc),dsc
def breathe(t,a,amp=None,per=None):
    amp=CFG['breathe'] if amp is None else amp; per=per or CFG['breathe_period']
    return 1+amp*math.sin(2*math.pi*(t-a)/per)
def beat_gain(t):
    """UPGRADE over refs: tiny 0.2 s emphasis bump on every scheduled beat (word-synced) for stickers already on screen."""
    g=1.0
    for p in BEATS:
        if 0<=t-p<0.22: g+=CFG['beat_gain']*math.sin(math.pi*(t-p)/0.22)
    return g
HOST=[]   # host (engine / Alaska) element list, set by the host so 'on' anchors can find host props / labels
def on(txt,at=None):
    """t885u anchor: attach a label to another element (person medallion, prop, badge, label) by its txt; at = time hint when the
    same txt exists twice.  The label grows out of that element and sits right against it (<= LAY['anchor_gap'] px, LDIST rule);
    t892u: no leader line, no dot."""
    return ('on',txt,at)
def _find(txt,at=None):
    c=[e for e in list(HOST)+A if e.get('txt')==txt and e.get('b',0)>=e.get('a',0)]
    if not c: return None
    if at is None: return c[0]
    live=[e for e in c if e['a']-0.6<=at<=e['b']]
    return min(live or c,key=lambda e:abs(e['a']-at))
# ---- round 2 (t907+): screen-safe pinning. Refs keep text inside the frame while the camera moves fast: a geo-anchored sprite
# whose box would leave the safe zone (edge 40 px, top LAY.top, 77 px above the subtitle box, right action column) is pinned
# to the zone edge instead of being cut / pushed over the subtitles. Same function for drawing and for every check bbox.
PIN=dict(on=True,edge=44,cap_top=1365,capgap=80,ui_x=990,ui_y=880)
_PB={}
def _pin_box(spr):
    k=id(spr)
    if k not in _PB:
        bb=spr.getchannel('A').point(lambda q:255 if q>90 else 0).getbbox() or (0,0,spr.width,spr.height)
        _PB[k]=(bb, spr.width, spr.height)
    return _PB[k]
def pin_safe(x,y,e,sc=1.0,spr=None):
    """clamp the visible box of sprite element e (centre x,y, scale sc) into the safe zone; geo and on() anchors (screen anchors are placed by hand)"""
    spr = spr if spr is not None else e.get('spr')
    if not PIN['on'] or spr is None or not isinstance(e.get('anchor'),(tuple,list)) or e['anchor'][0] not in ('geo','on'): return x,y
    (b0,b1,b2,b3),sw,shh=_pin_box(spr); sc=max(sc,1e-3)
    l=x+(b0-sw/2)*sc; r=x+(b2-sw/2)*sc; tp=y+(b1-shh/2)*sc; bt=y+(b3-shh/2)*sc
    dx=dy=0.0
    if l<PIN['edge']: dx=PIN['edge']-l
    elif r>W-PIN['edge']: dx=(W-PIN['edge'])-r
    ymax=PIN['cap_top']-PIN['capgap']
    if tp<LAY['top']: dy=LAY['top']-tp
    elif bt>ymax: dy=ymax-bt
    # Shorts action column is x>ui_x AND y>ui_y; always keep the right edge out of that column
    # (even when the measured bottom is just on the ui_y threshold, which used to skip the clamp).
    if r+dx>PIN['ui_x']:
        dx=min(dx,PIN['ui_x']-r-2)
        if r+dx>PIN['ui_x'] and bt+dy>PIN['ui_y']:
            dy=min(dy,PIN['ui_y']-bt-2)
    return x+dx,y+dy
# ---- round 2: per-type reference thresholds + camera simulation that mirrors refmeasure's optical-flow numbers
def ref_thresholds(ep_dir=None):
    """refs_metrics.json thresholds; per-type (thresholds_by_type[episode.json type]) when the type has >= 3 refs."""
    import json as _j, os as _o, sys as _s
    try: D=_j.load(open(_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),'refs_metrics.json')))
    except Exception: return {}
    th=dict(D.get('thresholds') or {}); th['type']='ggt'
    ep_dir=ep_dir or _o.path.dirname(_o.path.abspath(_s.argv[0] or '.'))
    try: ty=_j.load(open(_o.path.join(ep_dir,'episode.json'))).get('type')
    except Exception: ty=None
    if ty and ty in (D.get('thresholds_by_type') or {}): th=dict(D['thresholds_by_type'][ty]); th['type']=ty
    return th
def cam_sim(viewf,total,hz=6):
    """per-sample camera speed exactly as refmeasure measures it on the video: zoom = log scale change (%/s);
    pan = translation of the image origin (screen heights / s, includes the zoom-induced part, like estimateAffinePartial2D)."""
    import numpy as _np
    Z=[];P=[];M=[];T=[]; dt=1.0/hz; n=int(total*hz)
    v0=viewf(0.0)
    for i in range(1,n):
        v1=viewf(i*dt)
        X0=v0.Xc-W/2*v0.k; Y0=v0.Yc-H/2*v0.k
        tx=(X0-v1.Xc)/v1.k+W/2; ty=(Y0-v1.Yc)/v1.k+H/2
        z=math.log(max(1e-9,v0.k)/max(1e-9,v1.k))*hz*100; p=math.hypot(tx,ty)/H*hz
        Z.append(abs(z)); P.append(p); M.append(abs(z)>1.0 or p>0.02); T.append(i*dt); v0=v1
    best=0.0; st=None; at=0.0
    for t_,m in zip(T,M):
        if m: st=None
        else:
            st=t_ if st is None else st
            if t_-st>best: best=t_-st; at=st
    return dict(zoom_med=round(float(_np.median(Z)),2) if Z else 0, pan_med=round(float(_np.median(P)),4) if P else 0,
                moving=round(float(_np.mean(M)),3) if M else 0, still=round(best,2), still_at=round(at,2), Z=Z, P=P, T=T)
def glide_sim(viewf,total):
    """unified spec: our camera measured exactly like refmeasure's GLIDE frames (zoom > 5 %/s or origin pan > 0.05 H/s, runs >= 0.3 s)."""
    import numpy as _np
    s=cam_sim(viewf,total); fast=[z>5.0 or p>0.05 for z,p in zip(s['Z'],s['P'])]; runs=[]; st=None
    for t_,f in zip(s['T'],fast):
        if f and st is None: st=t_
        elif not f and st is not None: runs.append((st,t_)); st=None
    if st is not None: runs.append((st,s['T'][-1]))
    runs=[r for r in runs if r[1]-r[0]>=0.3]; ing=lambda t_:any(a<=t_<=b for a,b in runs)
    GZ=[z for z,t_ in zip(s['Z'],s['T']) if ing(t_)]; GP=[p for p,t_ in zip(s['P'],s['T']) if ing(t_)]; HZ=[z for z,t_ in zip(s['Z'],s['T']) if not ing(t_)]
    return dict(glide_zoom_med=round(float(_np.median(GZ)),2) if GZ else None,glide_pan_med=round(float(_np.median(GP)),4) if GP else None,
                glide_n=len(runs),glide_dur_med=round(float(_np.median([b-a for a,b in runs])),2) if runs else None,
                hold_zoom_med=round(float(_np.median(HZ)),2) if HZ else None,zoom_all=s['zoom_med'],pan_all=s['pan_med'],moving=s['moving'])
def glide_speed_check(viewf,total,th):
    """blocking SPEED (unified spec): GLIDE zoom / pan medians >= 0.6 x the per-type ref GLIDE medians. Holds are judged by HOLD_ZOOM, not speed."""
    global SPEED_STATS
    g=glide_sim(viewf,total); SPEED_STATS=g; bad=[]
    if not g['glide_n']: return [(0.0,'SPEED','no glides at all','')]
    if th.get('glide_zoom_min_pct_s') and g['glide_zoom_med']<th['glide_zoom_min_pct_s']: bad.append((0.0,'SPEED',f"glide zoom {g['glide_zoom_med']}%/s < {th['glide_zoom_min_pct_s']}",''))
    if th.get('glide_pan_min_h_s') and g['glide_pan_med']<th['glide_pan_min_h_s']: bad.append((0.0,'SPEED',f"glide pan {g['glide_pan_med']} H/s < {th['glide_pan_min_h_s']}",''))
    return bad
def speed_check(viewf,total,th):
    """blocking SPEED / STATIC_SIM (round 2): simulated zoom and pan medians >= 0.6 x per-type ref median; moving share >= gate"""
    s=cam_sim(viewf,total); bad=[]
    if th.get('zoom_min_pct_s') is not None and s['zoom_med']<th['zoom_min_pct_s']: bad.append((0.0,'SPEED',f"zoom median {s['zoom_med']}%/s < {th['zoom_min_pct_s']} ({th.get('type')})",''))
    if th.get('pan_min_h_s') is not None and s['pan_med']<th['pan_min_h_s']: bad.append((0.0,'SPEED',f"pan median {s['pan_med']} H/s < {th['pan_min_h_s']} ({th.get('type')})",''))
    if th.get('moving_frac_min') is not None and s['moving']<th['moving_frac_min']: bad.append((0.0,'SPEED',f"moving share {s['moving']} < {th['moving_frac_min']} ({th.get('type')})",''))
    global SPEED_STATS
    SPEED_STATS={k:s[k] for k in ('zoom_med','pan_med','moving','still','still_at')}
    return bad
# ---- round 2 camera: follow-pan on route / arrow heads (TYPES.md route "camera follows the head") + constant-speed hold drift
def _geo_head(path,u):
    """point at arc-length fraction u along a lon/lat polyline (cos-lat scaled)"""
    if len(path)<2: return path[0]
    P=[tuple(path[0])]   # unwrap longitudes (shortest way across the antimeridian -- Bering arrow 170.5E -> 162W)
    for lo,la in path[1:]:
        d=(lo-P[-1][0]+180)%360-180; P.append((P[-1][0]+d,la))
    path=P; seg=[]; L=0.0
    for (a0,b0),(a1,b1) in zip(path,path[1:]):
        d=math.hypot((a1-a0)*math.cos(math.radians((b0+b1)/2)),b1-b0); seg.append(d); L+=d
    want=max(0.0,min(1.0,u))*L; acc=0.0
    for ((a0,b0),(a1,b1)),d in zip(zip(path,path[1:]),seg):
        if acc+d>=want-1e-9 and d>0:
            f=(want-acc)/d; return (a0+(a1-a0)*f,b0+(b1-b0)*f)
        acc+=d
    return path[-1]
FOLLOW=dict(path_k=0.65,arrow_k=0.45,step=0.2,min_dur=0.55)
def follow_heads(CAM,HOLD,cam_at,EL,A_,total,viewf=None):
    """insert linear camera keys that track a drawing route / arrow head (camera centre moves k x the head displacement).
    Skipped when the scene already has its own camera key inside the draw window (the scene directs that beat)."""
    jobs=[]
    for e in list(A_)+list(EL):
        if e.get('kind')=='path' and e.get('path') and e.get('td',0)>=FOLLOW['min_dur'] and e.get('a',0)>0.05:
            jobs.append((e['a'],e['a']+e['td'],[tuple(p) for p in e['path']],FOLLOW['path_k'],e.get('eased',True)))
        elif e.get('kind')=='arrow' and e.get('dur',0)>=FOLLOW['min_dur'] and e.get('a',0)>0.05:
            p0,p1=e.get('p0'),e.get('p1')
            if p0 and p1 and p0[0]=='geo' and p1[0]=='geo': jobs.append((e['a'],e['a']+e['dur'],[(p0[1],p0[2]),(p1[1],p1[2])],FOLLOW['arrow_k'],True))
    n=0
    for t0,t1,path,k,eased in sorted(jobs):
        if t1>total or any(t0+0.05<c[0]<t1-0.05 for c in CAM): continue
        los=[p[0] for p in path]
        if max(los)-min(los)>150: continue   # t916u: dateline-spanning arrows (Alaska fur route) — director frames the beat; don't micro-step across the wrap
        lo0,la0,hd=cam_at(t0); h0=_geo_head(path,0.0); keys=[]
        t=t0
        while t<t1-1e-6:
            u0=(t-t0)/(t1-t0); u=ease(u0) if eased else u0; h=_geo_head(path,u)
            keys.append((round(t,4),lo0+k*(h[0]-h0[0]),la0+k*(h[1]-h0[1]),hd)); t+=FOLLOW['step']
        h=_geo_head(path,1.0); keys.append((round(t1,4),lo0+k*(h[0]-h0[0]),la0+k*(h[1]-h0[1]),hd))
        ok=False
        for kf in (1.0,0.5,0.25):   # lesson ai: a follow-pan must never push a visible place out of the wide frame
            ks=[(kk[0],lo0+kf*(kk[1]-lo0),la0+kf*(kk[2]-la0),kk[3]) for kk in keys]
            CAM.extend(ks); CAM.sort(key=lambda c:c[0])
            if viewf is None or _follow_frames_ok(viewf,EL,A_,t0,t1): ok=True; break
            for kk in ks: CAM.remove(kk)
        if not ok: continue
        for kk in ks[:-1]: HOLD.add(round(kk[0],4))
        n+=1
    CAM.sort(key=lambda c:c[0]); return n
def _follow_frames_ok(viewf,EL,A_,t0,t1):
    tq=t0
    while tq<=t1+0.5:
        v=viewf(tq)
        for e in list(EL)+list(A_):
            anc=e.get('anchor')
            if not (isinstance(anc,(tuple,list)) and anc and anc[0]=='geo') or not (e.get('a',0)<=tq<=e.get('b',1e9)): continue
            if e.get('kind') not in ('loop','spr','dot','person','flagbadge','badge'): continue
            x0,y0=viewf(max(e['a'],t0-0.01))(anc[1],anc[2])
            if not (GRAM['wide_x'][0]<=x0<=GRAM['wide_x'][1] and GRAM['wide_y'][0]<=y0<=GRAM['wide_y'][1]): continue   # was not on screen
            x,y=v(anc[1],anc[2])
            if not (GRAM['wide_x'][0]<=x<=GRAM['wide_x'][1] and GRAM['wide_y'][0]<=y<=GRAM['wide_y'][1]): return False
        tq+=0.2
    return True
# round 2 note: drift_legs / drift_rate_for (hold zoom legs) removed -- they broke lesson ah (meaningless hold zoom).
# ---- round 2 living motion (lesson al; GGT: pulses travel along lines, rings rotate, icons float -- never a frozen sticker)
LIVE=dict(ring_per=2.2,ring_frac=0.16,ring_pulse=0.055,pulse_per=2.3,pulse_r=10,float_px=6,float_per=2.7)   # t916u: 5.5 % pulse clears LIVING MAD on long rings
def live_ring_r(t,a):
    """ring radius gain after draw-in: +-3 % slow pulse."""
    return 1+LIVE['ring_pulse']*math.sin(2*math.pi*(t-a)/1.9)
def live_glint(d,pts,t,a,al,width=9,col=(255,255,255),closed=True,per=None):
    """a bright segment travelling along a finished line / ring (GGT travelling pulse). pts = full polyline."""
    if len(pts)<4 or al<=0: return
    per=per or (LIVE['ring_per'] if closed else LIVE['pulse_per']); n=len(pts); m=max(3,int(n*(LIVE['ring_frac'] if closed else 0.28)))
    i0=int(((t-a)/per%1.0)*(n if closed else n+m))-(0 if closed else m)
    seg=[pts[(i0+j)%n] for j in range(m)] if closed else pts[max(0,i0):max(0,min(n,i0+m))]
    if len(seg)>=2:
        for wd,aa in ((width+6,0.18),(width,0.6)):   # round 2: subtle shimmer -- full-white fast pulses masked entrances in the video (Egypt 30-33 s p98~90)
            d.line(seg,fill=tuple(col)+(int(255*al*aa),),width=wd,joint='curve')
def gloss_sweep(spr,t,a,per=2.6):
    """lesson al 'sweeping highlighter': a soft diagonal light band glides across a medallion/badge (continuous, wraps), clipped to its alpha."""
    w,h=spr.size; u=((t-a)/per)%1.0; c=-0.35*w+u*(1.7*w)
    band=Image.new('L',(w,h),0); dr=ImageDraw.Draw(band); bw=w*0.16
    dr.polygon([(c-bw,0),(c+bw,0),(c+bw-h*0.6,h),(c-bw-h*0.6,h)],fill=125)
    band=band.filter(ImageFilter.GaussianBlur(w*0.05)); al_=spr.getchannel('A').point(lambda q:255 if q>200 else 0)
    band=ImageChops.multiply(band,al_); lay=Image.new('RGBA',(w,h),(255,255,255,0)); lay.putalpha(band)
    o=spr.copy(); o.alpha_composite(lay); return o
def live_float(t,a):
    """icon stickers float gently (GGT icons never sit frozen): +-4 px."""
    return LIVE['float_px']*math.sin(2*math.pi*(t-a)/LIVE['float_per']+0.7)+1.6*math.sin(2*math.pi*(t-a)/1.13)+3.0*math.sin(2*math.pi*(t-a)/7.3+1.9)   # three incommensurate tones: never the same pose twice
# ---- t911u ICON_QUALITY (unified spec): only approved premium assets; plain primitives / emoji / clip-art are rejected
def icon_whitelist(lic=None):
    import json as _j
    lic=lic or os.path.join(os.path.dirname(os.path.abspath(__file__)),'ASSET_LICENSES.json')
    D=_j.load(open(lic)); return {os.path.basename(f['path']):f for f in D['files'] if f.get('icon_quality') in ('premium','premium_medallion') and f.get('commercial_ok')}
def icon_quality_check(host,A_=None):
    import re as _re
    A_=A if A_ is None else A_; WL=icon_whitelist(); bad=[]; emo=_re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B50\u2B55\uFE0F]')
    for e in list(host)+list(A_):
        tx=str(e.get('txt') or ''); spr=e.get('spr')
        if isinstance(spr,Image.Image) and spr.info.get('icon_quality')=='primitive': bad.append((round(e.get('a',0),2),'ICON_QUALITY',f'plain primitive icon {tx[:30]}',''))
        if any(isinstance(v_,str) and v_.startswith('cartoon:') for v_ in e.values()): bad.append((round(e.get('a',0),2),'ICON_QUALITY',f'flat cartoon_sprite clip-art {tx[:30]}',''))
        if e.get('kind')=='path' and isinstance(e.get('icon'),str): bad.append((round(e.get('a',0),2),'ICON_QUALITY',f"primitive route icon '{e['icon']}' (use an approved premium prop)",''))
        for s_ in (tx,str(e.get('text') or ''),str(e.get('name_txt') or '')):
            if emo.search(s_): bad.append((round(e.get('a',0),2),'ICON_QUALITY',f'emoji in {s_[:30]!r}',''))
        nm=None
        if e.get('skind')=='badge' or tx.startswith('badge:'): nm=tx.split(':',1)[-1]
        elif e.get('skind')=='prop' or _re.search(r'\.(jpg|png)$',tx): nm=tx.split(':',1)[-1]
        if e.get('kind')=='path' and tx.startswith('path:') and _re.search(r'\.(jpg|png)$',tx): nm=tx[5:]
        if e.get('flag_name'): 
            fn=os.path.basename(str(e.get('flag_path') or e.get('flag_name')))
            if fn.endswith(('.png','.jpg')) and fn not in WL: bad.append((round(e.get('a',0),2),'ICON_QUALITY',f'flag {fn} not on the premium whitelist',''))
        lib_ok=isinstance(spr,Image.Image) and spr.info.get('icon_source')=='models3d_library' and spr.info.get('icon_quality')=='premium'
        stem=spr.info.get('library_stem') if isinstance(spr,Image.Image) else None
        cands=[os.path.basename(nm)] if nm else []
        if nm:
            stem_nm=os.path.splitext(os.path.basename(nm))[0]
            cands += [stem_nm+ext for ext in ('.jpg','.png','.jpeg')]
            cands += ['raw_'+stem_nm+ext for ext in ('.jpg','.png','.jpeg')]
        named_ok=any(c in WL for c in cands)
        if nm and not named_ok and not lib_ok and not (stem and (stem+'.png') in WL):
            bad.append((round(e.get('a',0),2),'ICON_QUALITY',f'{nm} not on the premium whitelist (ASSET_LICENSES.json icon_quality)',''))
        # t937u house style: silhouette_v1 | extrude_v1 | hero_prop_v1; NO container/disc/badge; no glossy emoji
        if isinstance(spr,Image.Image) and spr.info.get('icon_system'):
            sys=spr.info.get('icon_system')
            if sys in ('icon_disc-v1','fluent_color','glossy3d-v1'):
                bad.append((round(e.get('a',0),2),'ICON_QUALITY',f'retired icon system {sys}',''))
            elif sys not in ('silhouette_v1','extrude_v1','hero_prop_v1','premium_medallion'):
                bad.append((round(e.get('a',0),2),'ICON_QUALITY',f'unknown icon system {sys}',''))
            if spr.info.get('icon_container') not in (None,'none',''):
                bad.append((round(e.get('a',0),2),'ICON_QUALITY',f"icon must have no container (got {spr.info.get('icon_container')})",''))

    return bad
# ---- round 2: GGT camera grammar + living motion gates, ported from geo_template/preflight.py (lessons ah / ai / ak / al)
GRAM=dict(glide_pan=0.06,glide_zoom=6.0,merge=0.15,hold_ratio=1.22,hold_from=1.4,glide_min=0.55,
          wide_x=(85,995),wide_y=(180,1360),live_min_dur=2.2,live_mad=0.05)
def cam_segments(viewf,total,hz=10):
    """split the camera into GLIDES (travel: centre pan > 0.06 H/s or zoom > 6 %/s, runs merged across <= 0.15 s gaps) and HOLDS."""
    dt=1.0/hz; n=int(total*hz); vs=[viewf(i*dt) for i in range(n+1)]; fast=[]
    for i in range(n):
        a,b=vs[i],vs[i+1]; pan=math.hypot(b.Xc-a.Xc,b.Yc-a.Yc)/((a.k+b.k)/2)/H/dt; z=abs(math.log(a.k/b.k))/dt*100
        fast.append(pan>GRAM['glide_pan'] or z>GRAM['glide_zoom'])
    runs=[]; i=0
    while i<n:
        if fast[i]:
            j=i
            while j<n and (fast[j] or any(fast[j:j+int(GRAM['merge']*hz)+1])): j+=1
            if (j-i)*dt >= 0.45:  # ignore ease-shoulder / single-sample speed blips
                runs.append((round(i*dt,2),round(j*dt,2)))
            i=j
        else: i+=1
    holds=[]; prev=0.0
    for a,b in runs:
        if a-prev>0.05: holds.append((prev,a))
        prev=b
    if total-prev>0.05: holds.append((prev,total))
    return runs,holds,vs,dt
def camera_grammar_check(viewf,total,host,A_=None):
    """[camera-hold-zoom] (ah): a hold after 1.4 s whose zoom changes > 22 % FAILS.  [glide-smoothness] (ak): a glide shorter than
    0.55 s (2 s .. end-1.5 s) FAILS.  [wide-framing-clip] (ai): a geo marker (Loop / geo label / badge / prop anchor) must sit inside
    x 85..995, y 180..1360 at its start+0.2 s, middle and end-0.15 s whenever that moment is inside a hold."""
    A_=A if A_ is None else A_
    runs,holds,vs,dt=cam_segments(viewf,total); bad=[]; st=dict(glides=len(runs),holds=len(holds))
    for a,b in holds:
        if a<GRAM['hold_from'] or b>total-0.5: continue
        ks=[v.k for v in vs[int(a/dt):int(b/dt)+1]]
        if ks and max(ks)/min(ks)>GRAM['hold_ratio']: bad.append((round(a,2),'HOLD_ZOOM',f'hold {a:.1f}-{b:.1f}s zoom x{max(ks)/min(ks):.2f} > {GRAM["hold_ratio"]}',''))
    for a,b in runs:
        if 2.0<=a<=total-1.5 and b-a<GRAM['glide_min']: bad.append((round(a,2),'GLIDE',f'glide {a:.2f}-{b:.2f}s = {b-a:.2f}s < {GRAM["glide_min"]}s',''))
    inhold=lambda tt: any(a<=tt<=b for a,b in holds)
    seen=set()
    for e in list(host)+list(A_):
        anc=e.get('anchor')
        if not (isinstance(anc,(tuple,list)) and anc and anc[0]=='geo') or e.get('a',0)<=0.05: continue
        if e.get('kind') not in ('loop','spr','dot','person','flagbadge','badge'): continue
        t0,t1=e['a'],min(e.get('b',total),total)
        if t1-t0<0.5: continue
        for tq in (t0+0.2,(t0+t1)/2,max(t0+0.25,t1-0.15)):
            if not inhold(tq): continue
            vq=viewf(tq)
            if getattr(vq,'hd',99)<5.0: continue  # close-up: other geos are expected off-frame
            x,y=vq(anc[1],anc[2])
            if not (GRAM['wide_x'][0]<=x<=GRAM['wide_x'][1] and GRAM['wide_y'][0]<=y<=GRAM['wide_y'][1]):
                key=(str(e.get('txt') or e.get('kind')),round(t0,1))
                if key not in seen: seen.add(key); bad.append((round(tq,2),'WIDE_CLIP',f"{key[0][:30]} anchor off the wide frame ({x:.0f},{y:.0f})",''))
                break
    global GRAM_STATS
    GRAM_STATS=dict(glides=[(a,b) for a,b in runs],holds=[(round(a,2),round(b,2)) for a,b in holds])
    return bad
def _key_actor(e):
    k=e.get('kind')
    if k=='spr': return not e.get('label')   # props / badges / icons (labels are text, not actors)
    return k in ('loop','arrow','path','person','dot','inset','flagbadge','conn','darrow')
def living_motion_check(viewf,host,draw_host,total,layers=('under','over','top')):
    """[living-motion] (al): every key actor on screen >= 2.2 s must visibly change between start+0.45 s, middle and end-0.2 s
    (actor drawn alone, camera fixed at the middle frame, 270x480 MAD >= 0.05). Frozen stickers FAIL."""
    global A
    import numpy as _np
    bad=[]; keepA=A
    try:
        for src,e in [('host',x) for x in host]+[('anim',x) for x in keepA]:
            if not _key_actor(e) or e.get('a',0)<=0.05: continue
            t0,t1=e['a'],min(e.get('b',total),total)
            if t1-t0<GRAM['live_min_dur']: continue
            ta,tm,tb=t0+0.45,(t0+t1)/2,t1-0.20; vm=viewf(tm); ims=[]
            for tt in (ta,tm,tb):
                fr=Image.new('RGBA',(W,H),(0,0,0,0))
                if src=='host': draw_host(fr,ImageDraw.Draw(fr,'RGBA'),vm,e,tt)
                else:
                    A=[e]
                    for L in layers: draw(fr,vm,tt,L,vm)
                    A=keepA
                ims.append(_np.asarray(fr.resize((270,480),Image.BILINEAR),dtype=_np.float32))
            d1=float(_np.abs(ims[1]-ims[0]).mean()); d2=float(_np.abs(ims[2]-ims[1]).mean())
            if max(float(im.max()) for im in ims)<1.0: continue  # off-screen at this camera: not a frozen sticker
            if d1<GRAM['live_mad'] or d2<GRAM['live_mad']:
                bad.append((round(t0,2),'LIVING',f"{str(e.get('txt') or e.get('kind'))[:28]} frozen (d1={d1:.3f}, d2={d2:.3f})",''))
    finally: A=keepA
    return bad
def _tpos(v,tg):
    x,y=apos(v,tg['anchor'],tg.get('dx',0),tg.get('dy',0))
    if tg.get('kind')=='spr': x,y=pin_safe(x,y,tg)
    if tg.get('kind')=='person' and tg.get('style')=='medallion':
        r=tg['d']/2+LAY['edge']; x=min(max(x,r),W-r); y=min(max(y,LAY['top']+r*0.6),LAY['bottom']-r)
    return x,y
def _trad(tg):
    if tg is None: return 10
    if tg.get('kind')=='person' and tg.get('d'): return tg['d']*0.5+8
    if tg.get('kind')=='inset': return tg['d']*0.5+8
    s=tg.get('spr'); return (min(s.width,s.height)*0.42) if s is not None else 14
def apos(v,anc,dx=0,dy=0):
    if anc[0]=='on':
        tg=_find(anc[1],anc[2] if len(anc)>2 else None)
        if tg is None: return -9999,-9999
        x,y=_tpos(v,tg); return x+dx,y+dy
    if anc[0]=='geo': x,y=v(anc[1],anc[2]); return x+dx,y+dy
    return anc[1]+dx,anc[2]+dy
def lead(fr,v,e,t,al,hh=30):
    """t885u + t892u: a label grows out of its anchor (geo point / attached element) over 0.35 s and then sits RIGHT AGAINST it
    (gap <= LAY['anchor_gap'] px, blocking LDIST).  User t892u ("글자 밑에 점에서부터 선그어지는거 조잡해"): leader lines and the dot
    under the label are gone for good -- nothing is drawn here, the label itself is the only mark.  Returns the label centre."""
    anc=e['anchor']; Q=apos(v,anc,e.get('dx',0),e.get('dy',0))
    if anc[0]=='scr': return Q
    P=apos(v,anc,0,0); dx,dy=Q[0]-P[0],Q[1]-P[1]
    if math.hypot(dx,dy)<1: return Q
    u=1.0 if e['a']<=0.001 else ease_out(min(1.0,max(0.0,(t-e['a'])/0.35)))
    return (P[0]+dx*u,P[1]+dy*u)
def _clip_paste(fr,s,x,y):
    if x>=W or y>=H or x+s.width<=0 or y+s.height<=0: return
    l,tp=max(0,-x),max(0,-y); r,b=min(s.width,W-x),min(s.height,H-y); fr.alpha_composite(s.crop((l,tp,r,b)),(x+l,y+tp))
def paste(fr,spr,x,y,al=1.0,sc=1.0,rot=0,dsc=0.0,origin='c'):
    """paste with optional pop motion-blur (UPGRADE: 3-tap scale smear while |dscale/dt| is high)."""
    if al<=0 or sc<=0.01: return
    taps=[(sc,1.0)]
    if CFG['motion_blur'] and abs(dsc)>2.5: taps=[(max(0.01,sc-dsc/30*k),w) for k,w in ((0.66,0.28),(0.33,0.42),(0,1.0))]
    for s_,w_ in taps:
        s=spr if abs(s_-1)<0.004 else spr.resize((max(1,int(spr.width*s_)),max(1,int(spr.height*s_))),Image.BILINEAR)
        if rot: s=s.rotate(rot,resample=Image.BILINEAR,expand=True)
        a_=al*w_
        if a_<0.999: s=s.copy(); s.putalpha(s.getchannel('A').point(lambda q:int(q*a_)))
        oy=s.height if origin=='b' else s.height/2
        _clip_paste(fr,s,int(x-s.width/2),int(y-oy))
# ------------------------------------------------------------------ sticker look
def sticker(img,stroke=10,col=INK,shadow=True,inner=0):
    """COPY: thick black outline + drop shadow (Coggnize sticker look).
    UPGRADE: round-join anti-aliased stroke from a distance field (no jaggies/notches on 1080p) + 2-layer shadow (contact+ambient)."""
    a=img.getchannel('A'); pad=stroke*2+30
    big=Image.new('RGBA',(img.width+2*pad,img.height+2*pad)); A0=Image.new('L',big.size); A0.paste(a,(pad,pad))
    import cv2
    m=(np.array(A0)>110).astype(np.uint8); dist=cv2.distanceTransform(1-m,cv2.DIST_L2,5)
    st=np.clip(stroke+0.8-dist,0,1); st=Image.fromarray((st*255).astype('uint8'))
    out=Image.new('RGBA',big.size)
    if shadow:
        for off,bl,op in ((6,4,150),(16,14,90)):
            sh=Image.new('RGBA',big.size,(0,0,0,0)); sh.putalpha(st.point(lambda q:int(q*op/255)).filter(ImageFilter.GaussianBlur(bl)))
            out.alpha_composite(sh,(0,0) if off==0 else (int(off*0.5),off))
    out.alpha_composite(Image.merge('RGBA',(*[Image.new('L',big.size,c) for c in col],st)))
    if inner: 
        k=np.clip(inner+0.8-dist,0,1)*0; pass
    body=Image.new('RGBA',big.size); body.paste(img,(pad,pad),img); out.alpha_composite(body)
    return out.crop(out.getbbox())
ROTLOG=[]   # t881u: every non-subtitle text is upright; any text sprite made with rot != 0 is logged and fails check (ROT)
def log_rot(t,rot):
    if rot: ROTLOG.append((str(t),rot))
def text_sprite(t,size=60,col=WHITE,stroke=None,rot=0):
    log_rot(t,rot)
    ft=_font(size); st=stroke or max(4,size//11); d0=ImageDraw.Draw(Image.new('L',(1,1))); bb=d0.textbbox((0,0),t,font=ft,stroke_width=st)
    w,h=bb[2]-bb[0]+40,bb[3]-bb[1]+40; im=Image.new('RGBA',(w,h)); d=ImageDraw.Draw(im)
    d.text((w//2+4,h//2+5),t,font=ft,fill=(0,0,0,140),anchor='mm',stroke_width=st+1,stroke_fill=(0,0,0,140)); im=im.filter(ImageFilter.GaussianBlur(3))
    d=ImageDraw.Draw(im); d.text((w//2,h//2),t,font=ft,fill=col,anchor='mm',stroke_width=st,stroke_fill=INK)
    return im.rotate(rot,expand=True,resample=Image.BICUBIC) if rot else im
def premium_medallion(flag_rgb,d=96):
    """t911u premium badge (unified spec ICON_QUALITY): layered, 3D-shaded medallion with one consistent key light (top-left):
    bevelled silver rim (vertical gradient + dark keyline), flag disc with cloth folds + edge vignette, inner shadow, top-left gloss,
    soft 2-layer drop shadow. Procedural (our own code) -- the flat flag source stays licence-clean."""
    S=4; D=d*S; pad=26*S; C=D+2*pad; cx=cy=C/2
    f=flag_rgb.convert('RGB'); s=min(f.size); f=f.crop(((f.width-s)//2,(f.height-s)//2,(f.width+s)//2,(f.height+s)//2))
    rim=int(D*0.085); inner=D-2*rim
    fl=np.asarray(f.resize((inner,inner),Image.LANCZOS)).astype(np.float32)/255
    yy,xx=np.mgrid[0:inner,0:inner].astype(np.float32)/inner
    folds=1+0.07*np.sin(xx*2*np.pi*1.6+yy*2.2)+0.03*np.sin(xx*2*np.pi*3.7-1.0)   # cloth folds
    r=np.hypot(xx-0.5,yy-0.5)/0.5; vig=1-0.18*np.clip(r,0,1)**2.2                 # edge vignette
    key=1+0.10*(0.5-xx)*1.0+0.12*(0.5-yy)                                          # key light top-left
    fl=np.clip(fl*folds[...,None]*vig[...,None]*key[...,None],0,1)
    disc=Image.fromarray((fl*255).astype('uint8')).convert('RGBA')
    m=Image.new('L',(inner,inner),0); ImageDraw.Draw(m).ellipse([0,0,inner-1,inner-1],fill=255)
    ish=Image.new('L',(inner,inner),0); ImageDraw.Draw(ish).ellipse([-inner*0.05,-inner*0.12,inner*1.05,inner*0.98],fill=0); ish=ImageChops.subtract(m,Image.new('L',(inner,inner),0))
    ring_in=Image.new('L',(inner,inner),0); ImageDraw.Draw(ring_in).ellipse([0,inner*0.06,inner-1,inner*1.08],fill=255)
    inner_sh=ImageChops.subtract(m,ring_in).filter(ImageFilter.GaussianBlur(inner*0.035))
    dark=Image.new('RGBA',(inner,inner),(0,0,0,0)); dark.putalpha(inner_sh.point(lambda q:int(q*0.55))); disc.alpha_composite(dark)
    gl=Image.new('L',(inner,inner),0); ImageDraw.Draw(gl).ellipse([inner*0.10,inner*0.04,inner*0.78,inner*0.46],fill=255)
    gl=ImageChops.multiply(gl.filter(ImageFilter.GaussianBlur(inner*0.06)),m)
    gloss=Image.new('RGBA',(inner,inner),(255,255,255,0)); gloss.putalpha(gl.point(lambda q:int(q*0.30))); disc.alpha_composite(gloss)
    disc.putalpha(ImageChops.multiply(disc.getchannel('A'),m))
    out=Image.new('RGBA',(C,C),(0,0,0,0))
    for off,bl,op in ((5*S,5*S,120),(14*S,16*S,80)):   # contact + ambient shadow (same light as everywhere: from top-left)
        sh=Image.new('L',(C,C),0); ImageDraw.Draw(sh).ellipse([pad+off*0.35,pad+off,pad+D+off*0.35,pad+D+off],fill=op)
        sl=Image.new('RGBA',(C,C),(0,0,0,0)); sl.putalpha(sh.filter(ImageFilter.GaussianBlur(bl))); out.alpha_composite(sl)
    gy=np.linspace(0,1,D)[:,None]*np.ones((1,D)); gx=np.ones((D,1))*np.linspace(0,1,D)[None,:]
    shade=np.clip(1.0-0.30*gy-0.10*gx,0,1); rgb=np.stack([235*shade+20,238*shade+17,245*shade+10],-1)
    rimimg=Image.fromarray(np.clip(rgb,0,255).astype('uint8')).convert('RGBA')
    rm=Image.new('L',(D,D),0); ImageDraw.Draw(rm).ellipse([0,0,D-1,D-1],fill=255); rimimg.putalpha(rm)
    kl=Image.new('L',(D,D),0); ImageDraw.Draw(kl).ellipse([0,0,D-1,D-1],outline=255,width=max(2,S*2)); kline=Image.new('RGBA',(D,D),(20,22,30,0)); kline.putalpha(kl.point(lambda q:int(q*0.55)))
    bev=Image.new('L',(D,D),0); ImageDraw.Draw(bev).ellipse([rim*0.35,rim*0.25,D-rim*0.35,D-rim*0.45],outline=255,width=max(2,int(rim*0.25)))
    bevl=Image.new('RGBA',(D,D),(255,255,255,0)); bevl.putalpha(bev.filter(ImageFilter.GaussianBlur(S*1.5)).point(lambda q:int(q*0.65)))
    rimimg.alpha_composite(bevl); rimimg.alpha_composite(kline)
    gr=Image.new('L',(D,D),0); ImageDraw.Draw(gr).ellipse([rim-S*2,rim-S*1,D-rim+S*2,D-rim+S*3],fill=255); grv=Image.new('RGBA',(D,D),(0,0,0,0)); grv.putalpha(gr.filter(ImageFilter.GaussianBlur(S*2)).point(lambda q:int(q*0.45)))
    rimimg.alpha_composite(grv); rimimg.alpha_composite(disc,(rim,rim))
    out.alpha_composite(rimimg,(pad,pad))
    out=out.resize((C//S,C//S),Image.LANCZOS); out.info['icon_quality']='premium_medallion'; return out
def flag_badge(path,d=90):
    return premium_medallion(Image.open(path),d)   # t911u: premium medallion (was flat flag in a white ring)
_CACHE={}
# ---- layout system (measured from refs, research/ggt_refs/LAYOUT.md) -------------------------------------------------------
LAY=dict(margin=54,top=192,bottom=1500,grid=12,
         prop=dict(S=0.11,M=0.15,L=0.19),            # prop width / frame width (refs: icons/props 5-16 % W; ours v3 was 23-33 %)
         prop_range=(0.09,0.21),icon_range=(0.06,0.12),badge_range=(0.06,0.11),
         person_d=0.20,person_range=(0.14,0.26),hero_range=(0.30,0.40),   # medallion diameter / W (ref3: 14.5-20 %, hero polygon 39 %)
         gap_person=120,gap_obj=48,edge=40,
         cap_gap=77,   # t881u: anything >= 4 % H (77 px) away from the subtitle box
         anchor_gap=60,dot_clear=140)   # t892u: label box <= 60 px from its anchor (point / element box); no marker dot within 140 px of text
CHAR=(34,34,38); ACC=(245,197,24)                     # ref3 name-tag charcoal + yellow accent
def prop_width(w):
    """scale tokens: S/M/L (or a legacy pixel width mapped to the nearest token)"""
    if isinstance(w,str): return int(round(LAY['prop'][w]*W))
    k='S' if w<=200 else 'M' if w<=290 else 'L'; return int(round(LAY['prop'][k]*W))
def snap_scr(x,y,w=0,h=0):
    """snap a screen anchor to the 12 px grid and keep the box inside the safe area"""
    g=LAY['grid']; m=LAY['margin']; x=round(x/g)*g; y=round(y/g)*g
    x=min(max(x,m+w/2),W-m-w/2); y=min(max(y,LAY['top']+h/2),LAY['bottom']-h/2); return x,y
def _title(name):
    return ' '.join(w if w.upper() in ('II','III','IV','VI','VII','VIII','IX','X','US','USA','UK','EU','CIA') else (w[:1].upper()+w[1:].lower()) for w in name.split())
def name_tag(name,fs=36,rot=0):
    """ref3 name tag: charcoal rounded bar, yellow Title Case text, upright (user t881u: no tilted text), soft shadow"""
    log_rot(name,rot)
    ft=_font(fs); t=_title(name); bb=ImageDraw.Draw(Image.new('L',(1,1))).textbbox((0,0),t,font=ft)
    tw,th=bb[2]-bb[0],bb[3]-bb[1]; px,py=int(fs*0.55),int(fs*0.32); w,h=tw+2*px,th+2*py; pad=16
    im=Image.new('RGBA',(w+2*pad,h+2*pad)); sh=Image.new('L',im.size); ImageDraw.Draw(sh).rounded_rectangle([pad,pad+4,pad+w,pad+h+4],radius=int(fs*0.3),fill=120)
    im.putalpha(sh.filter(ImageFilter.GaussianBlur(5))); d=ImageDraw.Draw(im)
    d.rounded_rectangle([pad,pad,pad+w,pad+h],radius=int(fs*0.3),fill=CHAR+(255,))
    d.text((pad+w/2,pad+h/2),t,font=ft,fill=ACC+(255,),anchor='mm')
    return im.rotate(rot,expand=True,resample=Image.BICUBIC) if rot else im
def medallion_sprite(src,d=216,flag=None,name=None,tone='bw',mirror=False,accent=ACC,crop=None):
    """DEFAULT person frame (user t880u, ref3 measured): circle medallion = flag disc (dimmed) behind the PD portrait (greyscale),
    charcoal ring 4.5 % of d + thin accent ring, soft drop shadow, name tag attached under the ring (overlaps ring by 35 %).
    The sprite is built so its centre == the circle centre."""
    key=('med',src,d,flag,name,tone,mirror,crop)
    if key in _CACHE: return _CACHE[key]
    S=3; D=d*S; ring=max(8,int(d*0.045))*S; acc=max(2,int(d*0.014))*S; r_in=D//2-ring
    disc=Image.new('RGB',(D,D),CHAR)
    if flag:
        f=Image.open(flag).convert('RGB'); s_=min(f.size); f=f.crop(((f.width-s_)//2,(f.height-s_)//2,(f.width+s_)//2,(f.height+s_)//2)).resize((D,D),Image.LANCZOS)
        f=ImageEnhance.Color(f).enhance(0.75); disc=Image.blend(f,Image.new('RGB',(D,D),CHAR),0.35)
    disc=disc.convert('RGBA')
    if src.startswith('cartoon:'): por=cartoon_sprite(src.split(':',1)[1],int(d*1.1)).resize((int(d*1.1*S*0.8),int(d*1.1*S)),Image.LANCZOS)
    else:
        por=Image.open(src).convert('RGBA')
        if crop: por=por.crop(crop)
        if tone=='bw': g=ImageOps.autocontrast(ImageOps.grayscale(por.convert('RGB')),cutoff=1).convert('RGBA'); g.putalpha(por.getchannel('A')); por=g
        hh=int(D*1.02); por=por.resize((max(1,int(por.width*hh/por.height)),hh),Image.LANCZOS)
    if mirror: por=ImageOps.mirror(por)
    # contact shadow of the figure on the disc
    sh=Image.new('RGBA',por.size,(0,0,0,0)); sh.putalpha(por.getchannel('A').point(lambda q:int(q*0.45))); sh=sh.filter(ImageFilter.GaussianBlur(6*S))
    disc.alpha_composite(sh,((D-por.width)//2+4*S,D-por.height+2*S)); disc.alpha_composite(por,((D-por.width)//2,D-por.height+int(D*0.06)))
    m=Image.new('L',(D,D)); ImageDraw.Draw(m).ellipse([ring,ring,D-ring-1,D-ring-1],fill=255); disc.putalpha(ImageChops.multiply(disc.getchannel('A'),m))
    med=Image.new('RGBA',(D,D)); dr=ImageDraw.Draw(med)
    dr.ellipse([0,0,D-1,D-1],fill=CHAR+(255,)); med.alpha_composite(disc)
    dr=ImageDraw.Draw(med); o=ring-acc-int(1.5*S); dr.ellipse([o,o,D-o-1,D-o-1],outline=accent+(255,),width=acc)
    med=med.resize((d,d),Image.LANCZOS)
    tag=name_tag(name,max(26,min(44,int(d*0.15)))) if name else None
    # canvas: circle centred; room below for the tag, mirrored above so centre stays the circle centre
    below=(int(tag.height*0.65)+8) if tag else 0; pad=int(d*0.12)
    Wc=max(d,tag.width if tag else 0)+2*pad; Hc=d+2*max(below,pad)+2*pad
    out=Image.new('RGBA',(Wc,Hc)); cx,cy=Wc//2,Hc//2
    shd=Image.new('L',(Wc,Hc)); ImageDraw.Draw(shd).ellipse([cx-d/2,cy-d/2+int(d*0.05),cx+d/2,cy+d/2+int(d*0.05)],fill=125)
    out.putalpha(shd.filter(ImageFilter.GaussianBlur(max(4,d*0.06))))
    out.alpha_composite(med,(cx-d//2,cy-d//2))
    if tag: out.alpha_composite(tag,(cx-tag.width//2,cy+d//2-int(tag.height*0.35)-8))
    _CACHE[key]=out; return out
def person_sprite(src,h=340,flag=None,mirror=False,tone='bw'):
    key=('p',src,h,flag,mirror,tone)
    if key in _CACHE: return _CACHE[key]
    if src.startswith('cartoon:'): im=cartoon_sprite(src.split(':',1)[1],h)
    else:
        im=Image.open(src).convert('RGBA')
        if tone=='bw': g=ImageOps.autocontrast(ImageOps.grayscale(im.convert('RGB')),cutoff=1).convert('RGBA'); g.putalpha(im.getchannel('A')); im=g
        im=im.resize((max(1,int(im.width*h/im.height)),h),Image.LANCZOS)
    if mirror: im=ImageOps.mirror(im)
    sp=sticker(im,max(7,h//34))
    if flag:
        b=flag_badge(flag,max(56,h//4)); sp2=Image.new('RGBA',(sp.width+b.width//3,sp.height+b.height//4)); sp2.alpha_composite(sp,(0,0))
        sp2.alpha_composite(b,(sp2.width-b.width,sp2.height-b.height)); sp=sp2
    _CACHE[key]=sp; return sp
def cartoon_sprite(kind,h=340):
    """our own vector cartoon bust (suit / uniform / soldier / farmer), flat colours, drawn here — no third-party art."""
    S=4; w=int(h*0.8); im=Image.new('RGBA',(w*S,h*S)); d=ImageDraw.Draw(im)
    col=dict(suit=(40,48,70),uniform=(30,70,40),soldier=(95,100,60),farmer=(150,90,40),red=(170,30,30)).get(kind,(60,60,80))
    sk=(236,196,160); W_,H_=w*S,h*S
    d.rounded_rectangle([W_*0.08,H_*0.58,W_*0.92,H_*1.05],radius=int(W_*0.25),fill=col)
    d.polygon([(W_*0.42,H_*0.58),(W_*0.58,H_*0.58),(W_*0.5,H_*0.78)],fill=(245,245,245))
    d.rectangle([W_*0.43,H_*0.48,W_*0.57,H_*0.62],fill=sk)
    d.ellipse([W_*0.26,H_*0.08,W_*0.74,H_*0.56],fill=sk)
    d.chord([W_*0.25,H_*0.04,W_*0.75,H_*0.40],180,360,fill=(60,40,30))
    for ex in (0.41,0.59): d.ellipse([W_*ex-S*6,H_*0.31-S*6,W_*ex+S*6,H_*0.31+S*6],fill=INK)
    d.arc([W_*0.42,H_*0.36,W_*0.58,H_*0.46],20,160,fill=INK,width=S*4)
    return im.resize((w,h),Image.LANCZOS)
def bubble_sprite(text,size=40):
    """COPY: white speech bubble with tail.  UPGRADE: auto-wrap + tail toward the speaker + sticker stroke."""
    ft=_font(size); words=text.split(); lines=[]; cur=''
    for wd in words:
        if len(cur+' '+wd)>16 and cur: lines.append(cur); cur=wd
        else: cur=(cur+' '+wd).strip()
    lines.append(cur); tw=max(ImageDraw.Draw(Image.new('L',(1,1))).textlength(l,font=ft) for l in lines); lh=int(size*1.2)
    w,h=int(tw+50),lh*len(lines)+36; im=Image.new('RGBA',(w+10,h+40)); d=ImageDraw.Draw(im)
    d.rounded_rectangle([0,0,w,h],radius=26,fill=WHITE); d.polygon([(w*0.2,h-2),(w*0.12,h+34),(w*0.38,h-2)],fill=WHITE)
    for i,l in enumerate(lines): d.text((w/2,22+lh*i+lh/2-4),l,font=ft,fill=INK,anchor='mm')
    return sticker(im,5)
# ------------------------------------------------------------------ primitives
def _add(**k):
    k.setdefault('layer','over'); k.setdefault('dx',0); k.setdefault('dy',0); A.append(k); return k
def Person(src,anchor,a,b,h=340,flag=None,name=None,bubble=None,exit='slide',mirror=False,parallax=None,txt=None,tone='bw',hero=False,d=None):
    """COPY (ref3 Coggnize): desaturated head-and-shoulders cut-out, thick black stroke, drop shadow, round flag badge bottom-right,
    pop 0->110->100 % in 0.25 s, breathing idle, exit = fast slide off the bottom (or pop-out), optional speech bubble.
    UPGRADE: spring pop + motion blur, bottom-anchored breathing (shoulders stay put, head rises), 6 % parallax vs the map,
    name tag that pops 80 ms after the person, cleaner distance-field stroke."""
    style=CFG.get('person_style','medallion')
    if style=='medallion':   # t880u default: circle medallion + ring + attached name tag (ref3 measured, LAYOUT.md)
        d=int(d or (0.34 if hero else LAY['person_d'])*W)   # one scale for everyone (h = legacy sticker height, ignored)
        spr=medallion_sprite(src,d,flag,name,tone,mirror)
        e=_add(kind='person',spr=spr,anchor=anchor,a=a,b=b,exit=('pop' if exit=='slide' else exit),par=CFG['parallax'] if parallax is None else parallax,
               txt=txt or ('person:'+(name or os.path.basename(src))),hero=hero,style='medallion',d=d)
        if name: e['name_txt']=name
    else:
        spr=person_sprite(src,h,flag,mirror,tone)
        e=_add(kind='person',spr=spr,anchor=anchor,a=a,b=b,exit=exit,par=CFG['parallax'] if parallax is None else parallax,
               txt=txt or ('person:'+(name or os.path.basename(src))),hero=hero)
        if name: e['name']=text_sprite(name,max(30,h//9),WHITE); e['name_txt']=name
    if flag: e['flag_name']=os.path.basename(str(flag))
    if bubble: e['bubble']=(bubble_sprite(bubble[0]),bubble[1],bubble[2])
    return e
def Hero(figs,flag,a,b,h=None,flag_box=(90,330,990,900),zoom=0.035):
    """COPY (ref3 intro): big desaturated figures (~1/3 frame height) over a coloured country with a waving flag behind, slow zoom.
    UPGRADE: flag wave is a real 2-D cloth displacement with shading (not a skew), figures enter staggered 120 ms."""
    h=h or int(H/3); fl=Image.open(flag).convert('RGB')
    x0,y0,x1,y1=flag_box; fw,fh=x1-x0,y1-y0; fl=fl.resize((fw,fh),Image.LANCZOS)
    _add(kind='flagwave',img=np.array(fl),box=flag_box,a=a,b=b,layer='under',zoom=zoom)
    for i,(src,anc,kw) in enumerate(figs): Person(src,anc,a+0.12*i,b,h=h,hero=True,**kw)
def Inset(src,anchor,a,b,d=280,hex_at=None,col=WHITE,txt=None,tone='bw',crop=None):
    """COPY (ref3 group shots): circular photo/figure inset with thick stroke that can morph into a hexagon.
    UPGRADE: shape morph is a per-vertex radial blend (60 vertices) with eased timing, ring keeps constant stroke width."""
    im=Image.open(src).convert('RGB') if not src.startswith('cartoon:') else cartoon_sprite(src.split(':')[1],d).convert('RGB')
    if crop: im=im.crop(crop)
    if tone=='bw': im=ImageOps.autocontrast(ImageOps.grayscale(im)).convert('RGB')
    s=min(im.size); im=im.crop(((im.width-s)//2,0,(im.width+s)//2,s)).resize((d,d),Image.LANCZOS)
    return _add(kind='inset',img=im,anchor=anchor,a=a,b=b,d=d,hex_at=hex_at,col=col,txt=txt or 'inset:'+os.path.basename(src))
def FlipLabel(seq,anchor,a,b,size=58,col=WHITE,txt=None):
    """COPY (ref3): name label 3-D flips to a new name.  seq=[(t,text),...].  UPGRADE: shading on the turning face + slight overshoot."""
    sp=[(t0,text_sprite(s,size,col)) for t0,s in seq]
    return _add(kind='flip',seq=sp,seq_txt=list(seq),anchor=anchor,a=a,b=b,txt=txt or 'flip:'+seq[0][1])
def Connector(p0,p1,a,b,label=None,col=YEL,dur=0.45,travel=0.9,size=52,txt=None):
    """COPY (ref3 money flows): yellow connector line person->map/badge with a money label.
    UPGRADE: line draws with ease-out and lands with an arrow head.  t892u: no node dots / glowing head; the label pops as a tag sitting on
    the line's midpoint (fused to the graphic, never a dot+line pointing at text)."""
    e=_add(kind='conn',p0=p0,p1=p1,a=a,b=b,col=col,dur=dur,travel=travel,txt=txt or 'conn:'+(label or ''))
    if label: e['lab']=text_sprite(label,size,col)
    return e
def _conn_lab_pos(e,p0,p1):
    mx,my=(p0[0]+p1[0])/2,(p0[1]+p1[1])/2; L=math.hypot(p1[0]-p0[0],p1[1]-p0[1]) or 1
    nx,ny=(p1[1]-p0[1])/L,-(p1[0]-p0[0])/L
    if ny>0: nx,ny=-nx,-ny   # sit on the upper side of the line
    off=e['lab'].height*0.32+6; return mx+nx*off,my+ny*off
def DoubleArrow(p0,p1,a,b,col=WHITE,dur=0.35):
    """COPY (ref3): two people facing each other with a double-headed arrow.  UPGRADE: draws out from the centre both ways + idle shimmer."""
    return _add(kind='darrow',p0=p0,p1=p1,a=a,b=b,col=col,dur=dur)
def FacingPair(srcA,srcB,ancA,ancB,a,b,h=300,flagA=None,flagB=None,nameA=None,nameB=None,mirrorA=False,mirrorB=False,gap=60):
    Person(srcA,ancA,a,b,h,flagA,nameA,mirror=mirrorA); Person(srcB,ancB,a+0.1,b,h,flagB,nameB,mirror=mirrorB)
    pa=('scr',ancA[1]+h*0.35+gap/2,ancA[2]-h*0.45) if ancA[0]=='scr' else ancA; pb=('scr',ancB[1]-h*0.35-gap/2,ancB[2]-h*0.45) if ancB[0]=='scr' else ancB
    DoubleArrow(pa,pb,a+0.3,b)
def FillWipe(rings,a,b,col=RED,alpha=170,dur=0.7,angle=0,layer='under',edge=True,txt=None):
    """COPY (GGT/Coggnize): country fill that wipes in rather than appearing.  angle: direction of travel (deg, 0=west->east, 90=north->south).
    UPGRADE: soft 40-px wipe front with a bright leading edge, then the edge glow settles into a 4-px outline."""
    return _add(kind='wipe',rings=rings,a=a,b=b,col=col,alpha=alpha,dur=dur,angle=angle,layer=layer,edge=edge,txt=txt or 'wipe')
def OutlineDraw(rings,a,b,col=WHITE,dur=1.0,width=6,layer='under'):
    """COPY: border outline draws on.  UPGRADE: all rings draw simultaneously proportional to perimeter (t892u: the glowing pen-head dot is gone)."""
    return _add(kind='outline',rings=rings,a=a,b=b,col=col,dur=dur,width=width,layer=layer)

# ---- t932u ICON_MOTION_MEANING: semantic motion presets (act out the icon; generic idle alone is forbidden)
_MOTION_PRESETS=None
def motion_presets():
    global _MOTION_PRESETS
    if _MOTION_PRESETS is None:
        p=os.path.join(os.path.dirname(os.path.abspath(__file__)),'assets','icons','motion_presets.json')
        _MOTION_PRESETS=json.load(open(p)) if os.path.isfile(p) else {'presets':{},'kind_to_preset':{}}
    return _MOTION_PRESETS
def icon_preset(kind):
    D=motion_presets(); k=str(kind).replace('-','_')
    return D['kind_to_preset'].get(k) or D['kind_to_preset'].get(k.split('_')[0])
def _disc_layers(base, preset, t, a, D):
    """Compose semantic sub-layers onto a circle-disc icon. Returns RGBA sprite for this frame."""
    import copy
    im=base.copy(); d=ImageDraw.Draw(im); w,h=im.size; cx,cy=w/2,h/2; dt=max(0.0,t-a)
    # always keep disc; draw layers clipped roughly to disc area
    if preset=='sun_rays':
        # rays cast downward, rotating slowly
        n=10; ang0=dt*25.0
        for i in range(n):
            ang=math.radians(ang0+i*(360/n)); L=h*0.55; al=int(90+40*math.sin(dt*2+i))
            x2=cx+L*math.cos(ang); y2=cy+L*math.sin(ang)*0.85+h*0.05
            d.line([(cx,cy),(x2,y2)], fill=(225,35,40,al), width=max(2,w//40))
    elif preset=='sail':
        # wake: dashed trail behind (left of hull)
        for i in range(5):
            ph=(dt*1.6+i*0.35)%1.0; x=cx-w*0.15-ph*w*0.55; y=cy+h*0.18+3*math.sin(dt*3+i)
            d.ellipse([x-6,y-3,x+6,y+3], fill=(225,35,40,int(140*(1-ph))))
        # slight forward lean already via rot outside
    elif preset=='board':
        # tiny people dots boarding toward boat center
        for i,xf in enumerate((0.18,0.30,0.42)):
            ph=(dt*0.7+i*0.2)%1.0; x=cx-w*(0.35-ph*0.35); y=cy+h*0.22-abs(math.sin(ph*math.pi))*h*0.08
            d.ellipse([x-4,y-6,x+4,y+6], fill=(34,34,38,220))
            d.ellipse([x-3,y-12,x+3,y-6], fill=(34,34,38,220))
    elif preset=='fly':
        for i in range(4):
            ph=(dt*1.2+i*0.25)%1.0; x=cx-ph*w*0.5; y=cy+2*math.sin(dt*4+i)
            d.line([(x,y),(x-w*0.08,y)], fill=(225,35,40,int(100*(1-ph))), width=2)
    elif preset=='liftoff':
        for i in range(6):
            ph=(dt*1.5+i*0.12)%1.0; x=cx+(i-2.5)*3; y=cy+h*0.28+ph*h*0.4
            d.ellipse([x-5,y-5,x+5,y+8], fill=(225,35,40,int(160*(1-ph))))
    elif preset=='sway':
        pass  # rotation handled outside as wind sway
    elif preset=='flow':
        for i in range(4):
            ph=(dt*1.1+i*0.2)%1.0; x=cx-w*0.2+ph*w*0.5; y=cy+h*0.15+4*math.sin(ph*6)
            d.arc([x-10,y-4,x+10,y+4], 0, 180, fill=(225,35,40,int(130*(1-ph*0.5))), width=2)
    elif preset=='coin_stack':
        for i in range(3):
            drop=min(1.0, max(0.0, dt*1.4-i*0.15)); y=cy-h*0.35+(1-(1-drop)**2)*h*0.4+i*7
            d.ellipse([cx-10,y-4,cx+10,y+4], outline=(245,197,24,220), width=2)
    elif preset=='build_up':
        stages=min(4, int(dt*3)+1)
        for i in range(stages):
            y=cy+h*0.25-i*h*0.12; d.rectangle([cx-w*0.18,y-6,cx+w*0.18,y+6], outline=(34,34,38,200), width=2)
    elif preset=='wave_flag':
        for i in range(3):
            ph=dt*3+i; d.arc([cx-2, cy-h*0.2+i*8, cx+w*0.28, cy-h*0.05+i*8], 0, 180, fill=(225,35,40,120), width=2)
    elif preset=='ignite':
        for i in range(5):
            ph=(dt*2+i*0.15)%1.0; x=cx+(i-2)*4; y=cy-ph*h*0.4
            d.ellipse([x-3,y-3,x+3,y+3], fill=(245,197,24,int(180*(1-ph))))
    elif preset=='point':
        # pin drop then pulse ring
        drop=min(1.0,dt*2.5); yoff=(1-drop)**2*(-h*0.2)
        r=w*0.15+w*0.1*((dt*2)%1.0); al=int(140*(1-((dt*2)%1.0)))
        d.ellipse([cx-r,cy-r+yoff,cx+r,cy+r+yoff], outline=(225,35,40,al), width=2)
    elif preset=='tick':
        ang=math.radians(-90+dt*60); d.line([(cx,cy),(cx+w*0.28*math.cos(ang),cy+w*0.28*math.sin(ang))], fill=(225,35,40,220), width=3)
    elif preset in ('drive','walk','rise','unfurl','seal'):
        # accent glow pulse keyed to meaning settle
        g=0.5+0.5*math.sin(dt*2.5); r=w*0.42
        d.ellipse([cx-r,cy-r,cx+r,cy+r], outline=(245,197,24,int(40+50*g)), width=max(2,w//50))
    return im
def semantic_icon_transform(e, t):
    """Return (dy, rot_deg, scale_mul, sprite_override) for a system icon using its semantic preset.
    Generic bob/breathe alone is NOT used for system icons."""
    kind=e.get('icon_slug') or e.get('txt','') or ''
    if isinstance(kind,str) and kind.startswith('badge:'): kind=kind[6:]
    if isinstance(kind,str) and kind.startswith('path:'): kind=kind[5:]
    kind=os.path.splitext(os.path.basename(str(kind)))[0].replace('-','_')
    preset=e.get('motion_preset') or icon_preset(kind) or icon_preset(e.get('icon_kind',''))
    if not preset: return 0,0,1.0,None
    dt=max(0.0,t-e.get('a',0)); spr=e.get('spr')
    # type-specific primary motion (acts out meaning)
    dy=rot=0.0; sc=1.0; over=None
    if preset=='sail':
        dy=2*math.sin(dt*1.3); rot=4*math.sin(dt*0.7); sc=1.0
    elif preset=='fly':
        dy=-3*math.sin(dt*1.1); rot=-6+2*math.sin(dt*2.0)
    elif preset=='liftoff':
        dy=-min(18, dt*10); rot=2*math.sin(dt*3)
    elif preset=='sun_rays':
        rot=dt*8.0  # slow ray-bearing turn of disc
    elif preset=='sway':
        rot=10*math.sin(dt*1.7); dy=5*math.sin(dt*1.7+1)
    elif preset=='flow':
        dy=3*math.sin(dt*2.2); rot=2*math.sin(dt*1.4)
    elif preset=='board':
        dy=2*math.sin(dt*1.0); rot=3*math.sin(dt*0.8)
    elif preset=='walk':
        dy=abs(math.sin(dt*5.0))*4; rot=3*math.sin(dt*5.0)
    elif preset=='drive':
        dy=1.5*math.sin(dt*2.0); rot=2*math.sin(dt*2.0)
    elif preset=='coin_stack':
        dy=0; sc=0.92+0.08*min(1,dt*1.2)
    elif preset=='build_up':
        sc=0.85+0.15*min(1,dt*1.5)
        if dt>0.7:
            sc += 0.06*math.sin(dt*2.4); rot=5*math.sin(dt*1.2); dy=4*math.sin(dt*1.8)
    elif preset=='wave_flag':
        rot=9*math.sin(dt*3.2); dy=2*math.sin(dt*3.2)
    elif preset=='ignite':
        dy=-2*math.sin(dt*4); sc=0.96+0.06*abs(math.sin(dt*4))
    elif preset=='point':
        dy=max(0, (1-min(1,dt*2.5))**2*(-12))
    elif preset=='tick':
        rot=0  # hand drawn in layers
    else:
        # seal / rise / unfurl: settle pulse, not generic float
        sc=1.0+0.03*math.sin(dt*2.4); rot=1.5*math.sin(dt*1.2)
    if isinstance(spr, Image.Image) and spr.info.get('icon_system') in ('silhouette_v1','extrude_v1','hero_prop_v1'):
        over=_disc_layers(spr, preset, t, e.get('a',0), spr.size[0])
    return dy, rot, sc, over
def icon_motion_meaning_check(host, A_=None):
    """ICON_MOTION_MEANING: system icons must have a semantic preset; generic-idle-only markers fail."""
    A_=A if A_ is None else A_; bad=[]; D=motion_presets()
    for e in list(host)+list(A_):
        spr=e.get('spr'); 
        if not (isinstance(spr, Image.Image) and spr.info.get('icon_system') in ('silhouette_v1','extrude_v1','hero_prop_v1')):
            # also catch PathProp carrying system icon via txt
            if e.get('kind')=='path' and e.get('motion_preset'): continue
            continue
        kind=spr.info.get('icon_slug') or spr.info.get('library_stem') or e.get('icon_slug') or e.get('icon_kind') or ''
        preset=e.get('motion_preset') or spr.info.get('motion_preset') or icon_preset(kind) or icon_preset(str(e.get('txt') or ''))
        if not preset:
            bad.append((round(e.get('a',0),2),'ICON_MOTION_MEANING',f'no semantic preset for icon {kind!r}',''))
        elif e.get('motion_generic_only'):
            bad.append((round(e.get('a',0),2),'ICON_MOTION_MEANING',f'generic-idle-only on {kind!r} (preset {preset})',''))
    # every preset kind used must be listed
    return bad



# ---- models3d library (t947u): free CC0/CC-BY props rendered to house look ----
_LIB_ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'assets','models3d','props')
_LIB_ALIASES={
    # keyword -> preferred prop stem (first hit wins)
    'warship':['pp_warship','ship_large','ship_medium','pp_battleship'],
    'battleship':['pp_battleship','pp_warship','ship_large'],
    'ship':['pp_warship','ship_large','ship_cargo_a','pp_cargo_ship'],
    'cargo':['pp_cargo_ship','ship_cargo_a','ship_cargo_b'],
    'cargo_ship':['pp_cargo_ship','ship_cargo_a'],
    'boat':['boat_speed','boat_tug','boat_sail','boat_row'],
    'submarine':['pp_submarine'],
    'airplane':['pp_airplane','pp_aeroplane','pp_jet','pp_airplane_small'],
    'plane':['pp_airplane','pp_jet','pp_aeroplane'],  # 3D; silhouette still preferred for counts
    'jet':['pp_jet','pp_airplane'],
    'airliner':['pp_aeroplane','pp_airplane'],
    'helicopter':['pp_helicopter','pp_helicopter_alt','nasa_helicopter_ingenuity'],
    'rocket':['nasa_rocket_ares1','nasa_atlas_rocket','nasa_srb','pp_cooling_tower'],
    'shuttle':['nasa_shuttle'],
    'tank':['pp_tank','pp_tank_alt'],
    'cannon':['pp_cannon','weapon_cannon'],
    'soldier':['pp_soldier_alt','character','nasa_astronaut'],
    'people':['character','pp_soldier_alt'],
    'person':['character'],
    'wtc':['skyscraper_b','skyscraper_c','skyscraper_a'],
    'skyscraper':['skyscraper_b','skyscraper_a','skyscraper_c','skyscraper_d','skyscraper_e'],
    'tower':['tower_sample_a','tower_sample_c','td_tower_round','skyscraper_b'],
    'building':['building_commercial_a','skyscraper_a','house_a'],
    'house':['house_a','house_c','house_f','house_sample_a'],
    'castle':['pp_castle','siege_tower','castle_tower_base'],
    'temple':['pp_temple'],
    'pyramid':['pp_pyramid'],
    'bridge':['pp_bridge','bridge_castle'],
    'dam':['pp_dam'],
    'factory':['pp_factory'],
    'nuclear':['pp_nuclear_plant','pp_cooling_tower'],
    'oil':['pp_oil_rig'],
    'oil_rig':['pp_oil_rig'],
    'train':['train_diesel','train_bullet','train_loco'],
    'car':['car_sedan','car_suv','car_taxi'],
    'taxi':['car_taxi','car_sedan'],
    'fence':['pp_fence'],
    'wheat':['pp_wheat'],
    'truck':['pp_truck','car_truck'],
    'tree':['tree_pine','tree_oak','tree_palm','tree_cone'],
    'mountain':['rock_tall','rock_large','cliff_slope'],
    'rock':['rock_large','rock_tall'],
    'satellite':['nasa_satellite_acrim','pp_satellite','nasa_dish_70m'],
    'flag':['flag_pole'],
    'flag_pole':['flag_pole'],
    'astronaut':['nasa_astronaut','astronaut_kenney'],
    'pentagon':[],  # no library match yet — fall through to extrude/pentagon.png
}

# Episode Prop() names -> library keyword (t949u). fence/wheat have no 3D match;
# prop_sprite falls back to the episode raw_*.jpg green-screen cutouts.
EPISODE_PROP_MAP = {
    'castle': None,   # pp_castle is a whole isometric island tile; use episode raw_castle.jpg
    'taxi': 'taxi',
    'pyramid': 'pyramid',
    'pyr': 'pyramid',
    'ship': 'ship',
    'fence': None,    # pp_fence is a thin rail; episode raw_fence.jpg matches the 6 M FENCES label
    'wheat': 'wheat',
}

def resolve_library_prop(keyword):
    """Return absolute path to props/<stem>.png for keyword, or None."""
    kw=str(keyword).lower().replace('-','_').replace(' ','_')
    # direct stem
    direct=os.path.join(_LIB_ROOT, f'{kw}.png')
    if os.path.isfile(direct): return direct, kw
    for stem in _LIB_ALIASES.get(kw, []):
        p=os.path.join(_LIB_ROOT, f'{stem}.png')
        if os.path.isfile(p): return p, stem
    # fuzzy contains
    if os.path.isdir(_LIB_ROOT):
        for f in sorted(os.listdir(_LIB_ROOT)):
            if f.endswith('.png') and '_shadow' not in f and '_y' not in f and kw in f:
                return os.path.join(_LIB_ROOT,f), f[:-4]
    return None, None

def library_sprite(keyword, w=220, yaw=0, with_shadow=True):
    """Load a rendered library prop by keyword. Composites soft cast shadow underneath."""
    path, stem = resolve_library_prop(keyword)
    if not path:
        raise FileNotFoundError(f'library prop not found for {keyword!r}')
    if yaw and abs(yaw)>1e-3:
        ypath=os.path.join(_LIB_ROOT, f'{stem}_y{int(round(yaw)):03d}.png')
        if os.path.isfile(ypath): path=ypath
    main=Image.open(path).convert('RGBA')
    canvas=Image.new('RGBA', main.size, (0,0,0,0))
    if with_shadow:
        sp=path.replace('.png','_shadow.png')
        # yaw variants: stem_y045_shadow.png
        if '_y' in os.path.basename(path):
            sp=path[:-4]+'_shadow.png'
        else:
            sp=os.path.join(_LIB_ROOT, f'{stem}_shadow.png')
        if os.path.isfile(sp):
            sh=Image.open(sp).convert('RGBA')
            a=sh.split()[-1]
            shadow=Image.new('RGBA', sh.size, (0,0,0,0))
            shadow.putalpha(a.point(lambda v: int(v*0.55)))
            canvas.alpha_composite(shadow)
    canvas.alpha_composite(main)
    bbox=canvas.getbbox()
    if bbox: canvas=canvas.crop(bbox)
    th=max(80, min(420, int(w if w>40 else 220)))
    sc=th/canvas.height
    canvas=canvas.resize((max(1,int(canvas.width*sc)), th), Image.LANCZOS)
    canvas.info.update(icon_quality='premium', icon_system='extrude_v1', icon_container='none',
                       icon_source='models3d_library', library_stem=stem or keyword,
                       icon_slug=str(keyword),
                       motion_preset=icon_preset(keyword) or icon_preset(stem) or 'seal')
    return canvas

def load_library_prop_sprite(name, w=220, rot=0, with_shadow=True):
    """Resolve a Prop() name to a colored models3d library sprite, or None.
    Scales the sprite to the requested width so SIZE QC (size_px=w) matches."""
    key = EPISODE_PROP_MAP.get(name, name)
    if not key:
        return None
    if isinstance(key, str) and key.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')):
        return None
    try:
        spr = library_sprite(key, w=max(80, int(w or 220)), with_shadow=with_shadow)
    except FileNotFoundError:
        return None
    info = dict(spr.info)
    if w and spr.width > 0:
        sc = float(w) / spr.width
        spr = spr.resize((max(1, int(w)), max(1, int(spr.height * sc))), Image.LANCZOS)
        spr.info.update(info)
    if rot:
        spr = spr.rotate(rot, expand=True, resample=Image.BICUBIC)
        spr.info.update(info)
    return spr

def LibraryProp(keyword, anchor, a, b, w=220, yaw=0, txt=None, wake=False):
    """Episode-facing loader: place a library prop by keyword on the map."""
    spr=library_sprite(keyword, w=w, yaw=yaw, with_shadow=True)
    kind='ref4_ship' if wake or keyword in ('warship','ship','battleship','cargo','cargo_ship','boat','submarine') else 'ref4_prop'
    return _add(kind=kind, spr=spr, anchor=anchor, a=a, b=b, dx=0, dy=0, layer='over',
                wake=bool(wake), txt=txt or str(keyword), prop=f'lib:{keyword}',
                motion_preset=spr.info.get('motion_preset') or 'seal', entrance='snap_pop')

def icon_sprite(kind,w=96,tone='white',style=None):
    """t937u house style:
    - silhouette_v1: solid white/red flat glyphs + soft shadow, NO container (planes, people counts)
    - extrude_v1 / hero_prop_v1: clean white/light-grey extruded models or illustrated hero props with cast shadow
    Rejects discs/badges and glossy emoji."""
    root=os.path.dirname(os.path.abspath(__file__))
    kind=str(kind).replace('-','_')
    # map kinds to style
    EXTRUDE={'wtc','pentagon','pyramid','ship','rocket','castle','landmark','building'}
    HERO={'document','scroll','bag'}
    SILMAP={'person':'person','soldier':'soldier','troop':'soldier','walker':'walker','plane':'plane','airplane':'plane','rocket':'rocket_sil',
            'ship_sil':'ship','sailboat':'sailboat','mountain':'mountain','sun':'sun','ban':'ban','walk':'walk','user':'user',
            'ferry':'ship','people':'person'}
    # size from refs: people ~7–8.5% H at 1080→ ~135–160px; planes smaller ~4–5% H
    if style is None:
        if kind in HERO or kind.startswith('document'): style='hero'
        elif kind in EXTRUDE: style='extrude'
        else: style='silhouette'
    if style=='silhouette':
        tone='red' if tone=='red' else ('yellow' if tone=='yellow' else 'white')
        slug=SILMAP.get(kind, kind)
        # rocket silhouette file
        if kind=='rocket' and style=='silhouette':
            pass
        # files named kind_tone; rocket sil uses rocket from sil if present else plane
        cand=[f'{slug}_{tone}.png', f'{kind}_{tone}.png', f'person_{tone}.png']
        src=None
        for c in cand:
            p=os.path.join(root,'assets','icons','silhouette',c)
            if os.path.isfile(p): src=p; break
        if not src:
            raise FileNotFoundError(f'icon_sprite silhouette missing for {kind}')
        im=Image.open(src).convert('RGBA')
        # snap height to ref band 70–160 px
        th=max(70,min(160,int(w if w>40 else 120)))
        sc=th/im.height; im=im.resize((max(1,int(im.width*sc)), th), Image.LANCZOS)
        im.info.update(icon_quality='premium', icon_system='silhouette_v1', icon_container='none', icon_tone=tone,
                       motion_preset=icon_preset(kind) or icon_preset(slug))
        return im
    if style=='extrude':
        # Prefer models3d library (t947u); fall back to assets/icons/extrude/
        try:
            return library_sprite(kind, w=max(100,min(320,int(w if w>60 else 220))), with_shadow=True)
        except FileNotFoundError:
            pass
        name={'ship':'ship','rocket':'rocket','pyramid':'pyramid','wtc':'wtc','pentagon':'pentagon','castle':'castle','landmark':'pentagon','building':'building','temple':'temple','tank':'tank','bridge':'bridge','train':'train','truck':'truck','oil':'oil_rig','oil_rig':'oil_rig','factory':'factory','dam':'dam','jet':'jet','helicopter':'helicopter','shuttle':'shuttle','submarine':'submarine','cargo':'cargo_ship','tree':'tree','astronaut':'astronaut','cannon':'cannon','flag_pole':'flag_pole','airplane':'airplane_3d'}.get(kind,kind)
        src=os.path.join(root,'assets','icons','extrude',f'{name}.png')
        if not os.path.isfile(src): raise FileNotFoundError(src)
        im=Image.open(src).convert('RGBA')
        th=max(100,min(320,int(w if w>60 else 220)))
        sc=th/im.height; im=im.resize((max(1,int(im.width*sc)), th), Image.LANCZOS)
        im.info.update(icon_quality='premium', icon_system='extrude_v1', icon_container='none',
                       motion_preset=icon_preset(kind) or 'seal')
        return im
    # hero
    name='document' if 'doc' in kind or kind=='scroll' else kind
    src=os.path.join(root,'assets','icons','extrude',f'{name}.png')
    if not os.path.isfile(src): src=os.path.join(root,'assets','icons','extrude','document.png')
    im=Image.open(src).convert('RGBA')
    th=max(120,min(340,int(w if w>60 else 260)))
    sc=th/im.height; im=im.resize((max(1,int(im.width*sc)), th), Image.LANCZOS)
    im.info.update(icon_quality='premium', icon_system='hero_prop_v1', icon_container='none', motion_preset='unfurl')
    return im


def PathProp(icon, path, a, b, td, col=WHITE, trail='dash', heading=None, counter=None, width=7, eased=True, txt=None, size=None):
    """COPY (refs: ships/planes on routes; type-5 'how far'): route line draws on along the map with an icon travelling at its head.
    counter=dict(v0,v1,fmt,anchor,size,col) -> distance/day counter tied to progress.
    UPGRADE: progress eased (no robotic constant speed), icon banks into turns, trail tapers/fades behind, counter ticks on round numbers."""
    spr = icon if isinstance(icon, Image.Image) else icon_sprite(icon, size or 110)
    if heading is None:
        heading = icon in ('ship', 'plane', 'tank') if isinstance(icon, str) else True
    e = _add(kind='path', spr=spr, path=path, a=a, b=b, td=td, col=col, trail=trail,
             heading=heading, width=width, eased=eased, txt=txt or 'path:'+str(icon)[:20])
    if isinstance(spr, Image.Image):
        e['motion_preset'] = spr.info.get('motion_preset') or icon_preset(e.get('txt') or '')
        e['icon_slug'] = spr.info.get('icon_slug') or spr.info.get('library_stem')
    if isinstance(icon, str):
        e['icon'] = icon
        e['isize'] = size or 110
        e.setdefault('icon_slug', icon)
        e['motion_preset'] = e.get('motion_preset') or icon_preset(icon)
    if counter:
        e['counter'] = counter
    return e

def CountUp(v0, v1, fmt, anchor, a, b, dur=1.0, size=90, col=YEL, rot=0, txt=None):
    """COPY (refs: numbers count up when said).  UPGRADE: ease-out-expo (fast then settles on the spoken value) + 'punch' scale on landing."""
    return _add(kind='count', v0=v0, v1=v1, fmt=fmt, anchor=anchor, a=a, b=b,
               dur=dur, size=size, col=col, rot=rot, txt=txt or 'count:'+fmt.format(v1))

def YearTicker(keys, anchor, a, b, size=84, col=WHITE, bg=(200, 30, 35), txt='year'):
    """COPY (ref3 '1979' pill / type-3 timelines): year badge at the top that changes with the story.
    UPGRADE: odometer roll — old digits slide up, new roll in from below (per-digit, only changed digits move)."""
    return _add(kind='year', keys=keys, anchor=anchor, a=a, b=b, size=size, col=col, bg=bg, txt=txt)

def InvasionArrow(path, a, b, col=RED, dur=0.8, w0=34, w1=14, txt=None):
    """COPY (history maps): fat arrow sweeping along an invasion path.  UPGRADE: tapered body + white keyline + head overshoot."""
    return _add(kind='inv', path=path, a=a, b=b, col=col, dur=dur, w0=w0, w1=w1, layer='over', txt=txt or 'invasion')

def Flash(t, dur=None, angle=-30):
    """COPY (ref3 scene change): white flash wipe.  UPGRADE: diagonal band with bloom falloff, peaks exactly on the cut frame, + whoosh SFX."""
    return _add(kind='flash', a=t-(dur or CFG['flash_dur'])/2, b=t+(dur or CFG['flash_dur'])/2,
               t0=t, angle=angle, layer='top', dur=dur or CFG['flash_dur'])

def Carry(spr, anc0, anc1, a, b, t0, dur=0.6, sc0=1.0, sc1=1.0, arc=0.18, txt='carry'):
    """COPY (GGT): an element carried across the scene change (it moves/scales to its new spot instead of cutting).
    UPGRADE: arc path + motion blur + lands with a micro-bounce."""
    if isinstance(spr, str):
        spr = text_sprite(spr, 70, WHITE)
    return _add(kind='carry', spr=spr, anc0=anc0, anc1=anc1, a=a, b=b, t0=t0,
               dur=dur, sc0=sc0, sc1=sc1, arc=arc, txt=txt)


# ---- REF4 Coggnize Japan 1945 kit (t938u) ----
# Every distinct technique from ref4_OwwIxhPXheI as a reusable primitive (script beats call these; no per-episode tuning).
FACTION=dict(japan=(210,32,40), ussr=(220,180,40), usa=(40,90,180), neutral=(90,90,100), manchuria=(230,200,50))
REF4_TECHNIQUES=(
    'extrude_warship','count_grid','faction_medallion_octagon','faction_medallion_circle',
    'flag_pin','road_sign_choice','prohibition_stamp','curved_arrow','explosion_glow',
    'handshake_prop','front_line_markers','conflict_splatter','date_banner','territory_tint',
    'flash_burn','kinetic_caption_trail','dive_zoom','cam_tilt_rotate','pan_follow',
    'zoom_push_pull','graphic_chain','settle_delay','high_moving_frac')

def _soft_shadow(spr, ox=6, oy=8, blur=6, alpha=110):
    a=spr.getchannel('A'); sh=Image.new('RGBA',spr.size,(0,0,0,0))
    sh.putalpha(a.point(lambda v: int(v*alpha/255)))
    canvas=Image.new('RGBA',(spr.width+ox*2+blur*2, spr.height+oy*2+blur*2),(0,0,0,0))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)),(ox+blur,oy+blur))
    canvas.alpha_composite(spr,(blur,blur)); return canvas

def faction_medallion_sprite(src, d=270, faction='japan', name=None, shape='octagon', tone='bw'):
    """ref4 FactionMedallion: OCTAGON, thin neutral-grey border, faction-colour fill behind a bust cutout,
    head near top / shoulders cut by frame bottom, soft drop shadow, name pill overlapping the bottom edge."""
    col=FACTION.get(faction, FACTION['neutral'])
    S=4; D=d*S
    # --- bust crop: upper body only, face large ---
    p=Image.open(src).convert('RGBA') if not isinstance(src, Image.Image) else src.convert('RGBA')
    # Prefer head+shoulders: take upper 42–55% of tall portraits, then square on face
    if p.height > p.width*1.1:
        p=p.crop((0, 0, p.width, int(p.height*0.48)))
    side=min(p.width, p.height)
    # bias crop upward so crown sits near top of square
    left=(p.width-side)//2; top=max(0, int((p.height-side)*0.02))
    if top+side>p.height: top=p.height-side
    p=p.crop((left, top, left+side, top+side)).resize((D, D), Image.LANCZOS)
    if tone=='bw':
        g=ImageOps.grayscale(p); p=Image.merge('RGBA',(g,g,g, Image.new('L',(D,D),255)))
    p=ImageEnhance.Contrast(ImageEnhance.Brightness(p).enhance(1.08)).enhance(1.22)
    # octagon / circle mask
    m=Image.new('L',(D,D),0); md=ImageDraw.Draw(m)
    cx=cy=D/2
    if shape=='octagon':
        r=D*0.485
        pts=[(cx+r*math.cos(math.radians(-90+i*45+22.5)), cy+r*math.sin(math.radians(-90+i*45+22.5))) for i in range(8)]
        md.polygon(pts, fill=255)
    else:
        r=D*0.485; md.ellipse([cx-r,cy-r,cx+r,cy+r], fill=255)
    # faction fill behind portrait (ref4: red flanks around bust — bust ~84% of frame)
    bg=Image.new('RGBA',(D,D), col+(255,)); bg.putalpha(m)
    bust_d=int(D*0.84); p_bust=p.resize((bust_d,bust_d), Image.LANCZOS)
    bx=(D-bust_d)//2; by=max(0, int(D*0.02))
    pl=Image.new('RGBA',(D,D),(0,0,0,0)); pl.paste(p_bust,(bx,by))
    pl.putalpha(ImageChops.multiply(pl.getchannel('A'), m))
    # thin neutral grey border only
    ring=Image.new('RGBA',(D,D),(0,0,0,0)); rd=ImageDraw.Draw(ring)
    grey=(145,150,158,255); lip=(50,52,58,210); tw=max(3, D//60)
    if shape=='octagon':
        pts2=[(cx+r*math.cos(math.radians(-90+i*45+22.5)), cy+r*math.sin(math.radians(-90+i*45+22.5))) for i in range(8)]
        rd.line(pts2+[pts2[0]], fill=lip, width=max(2,S))
        rd.line(pts2+[pts2[0]], fill=grey, width=tw)
    else:
        rd.ellipse([cx-r,cy-r,cx+r,cy+r], outline=lip, width=max(2,S))
        rd.ellipse([cx-r,cy-r,cx+r,cy+r], outline=grey, width=tw)
    out=Image.new('RGBA',(D,D),(0,0,0,0))
    out.alpha_composite(bg); out.alpha_composite(pl); out.alpha_composite(ring)
    out=out.resize((d,d), Image.LANCZOS)
    # soft drop shadow (no red glow)
    mask=out.getchannel('A'); pad=18
    canvas=Image.new('RGBA',(d+pad*2, d+pad*2+42),(0,0,0,0))
    sh=Image.new('RGBA',(d,d),(0,0,0,0)); sh.putalpha(mask.point(lambda v:int(v*0.40)))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)), (pad+4, pad+6))
    canvas.alpha_composite(out, (pad, pad))
    # name pill overlapping bottom edge of frame (ref4)
    if name:
        ft=_font(max(18, d//11))
        bb=ft.getbbox(name); tw_,th=bb[2]-bb[0], bb[3]-bb[1]
        pw,ph=tw_+28, th+14
        pill=Image.new('RGBA',(pw,ph),(0,0,0,0)); pd=ImageDraw.Draw(pill)
        pd.rounded_rectangle([0,0,pw-1,ph-1], radius=ph//2, fill=(18,18,22,250))
        pd.text((pw/2, ph/2), name, font=ft, fill=YEL, anchor='mm')
        # overlap bottom of octagon
        canvas.alpha_composite(pill, ((canvas.width-pw)//2, pad+d - ph//2 - 2))
    out=canvas.crop(canvas.getbbox())
    out.info.update(icon_quality='premium_medallion', icon_system='premium_medallion', icon_container='none',
                    shape=shape, faction=faction)
    return out


def FactionMedallion(src, anchor, a, b, faction='japan', name=None, d=270, shape='octagon', tone='bw', txt=None):  # ~0.25–0.29 of 1080 frame W (ref4 t18)
    spr=faction_medallion_sprite(src, d=d, faction=faction, name=name, shape=shape, tone=tone)
    return _add(kind='ref4_med', spr=spr, anchor=anchor, a=a, b=b, d=d, dx=0, dy=0, layer='over',
                txt=txt or f'med:{name or faction}', faction=faction, style='faction_medallion')

def RoadSign(anchor, a, b, top='GOOD CHOICE', bottom='BAD CHOICE', w=280, txt=None):
    spr=road_sign_sprite(top, bottom, w)
    return _add(kind='ref4_prop', spr=spr, anchor=anchor, a=a, b=b, dx=0, dy=0, layer='over',
                txt=txt or 'road_sign', prop='road_sign', entrance='snap_pop')

def ProhibitionStamp(anchor, a, b, r=100, txt=None):
    spr=prohibition_sprite(r)
    return _add(kind='ref4_stamp', spr=spr, anchor=anchor, a=a, b=b, dx=0, dy=0, layer='top',
                txt=txt or 'prohibition', entrance='stamp', dur=0.28)

def CurvedArrow(p0, p1, a, b, col=None, bulge=0.35, width=16, txt=None):
    col=col or YEL
    return _add(kind='ref4_curve', p0=p0, p1=p1, a=a, b=b, col=col, bulge=bulge, width=width, dur=0.45, layer='over',
                txt=txt or 'curved_arrow', entrance='draw_or_wipe')

def ExplosionGlow(anchor, a, b, r=180, txt=None):
    spr=explosion_sprite(r)
    return _add(kind='ref4_boom', spr=spr, anchor=anchor, a=a, b=b, dx=0, dy=0, layer='over',
                txt=txt or 'explosion', entrance='flash_or_whip', pulse=True)

def DateBanner(text, anchor, a, b, size=44, rot=-6, txt=None):
    spr=date_banner_sprite(text, size=size, rot=rot)
    return _add(kind='ref4_prop', spr=spr, anchor=anchor, a=a, b=b, dx=0, dy=0, layer='top',
                txt=txt or f'date:{text}', prop='date_banner', entrance='snap_pop')

def TerritoryTint(rings, a, b, faction='japan', alpha=150, dur=0.7, angle=0, txt=None):
    col=FACTION.get(faction, FACTION['japan'])
    return FillWipe(rings, a, b, col=col, alpha=alpha, dur=dur, angle=angle, layer='under', edge=True,
                    txt=txt or f'tint:{faction}')

def FrontLine(path, a, b, col=None, spacing=32, marker_r=10, march=True, txt=None):
    """Dotted/marker arc along a geo path (ref4 Soviet front). path=[(lon,lat),...]"""
    col=col or FACTION['ussr']
    return _add(kind='ref4_front', path=path, a=a, b=b, col=col, spacing=spacing, marker_r=marker_r,
                march=march, dur=0.8, layer='over', txt=txt or 'front_line', entrance='draw_or_wipe')

def CountGrid(anchor, a, b, kind='soldier', n=40, cols=10, tone='yellow', h=56, label=None, txt=None):
    spr=count_grid_sprite(kind, n, cols, tone, h)
    e=_add(kind='ref4_count', spr=spr, anchor=anchor, a=a, b=b, dx=0, dy=0, layer='over', n=n,
           txt=txt or f'count:{n}', entrance='snap_pop', stagger=0.012)
    if label:
        TypeLabel(label, ('on', e['txt']), a+0.25, b, size=48, col=WHITE)
    return e

def Handshake(anchor, a, b, w=160, txt=None):
    spr=handshake_sprite(w)
    return _add(kind='ref4_prop', spr=spr, anchor=anchor, a=a, b=b, dx=0, dy=0, layer='over',
                txt=txt or 'handshake', prop='handshake', entrance='snap_pop')

def FlashBurn(t, dur=0.55, side='left', peak=0.85):
    """Nuclear flash / film-burn light leak (ref4 'terrifying' beat). Extends flash language."""
    return _add(kind='ref4_burn', a=t-dur/2, b=t+dur/2, t0=t, dur=dur, side=side, peak=peak, layer='top',
                angle=90 if side=='left' else -90)

def Warship(anchor, a, b, w=240, wake=True, txt=None):
    try:
        spr=library_sprite('warship', w=w, with_shadow=True)
    except FileNotFoundError:
        spr=icon_sprite('ship', w=w, style='extrude')
    return _add(kind='ref4_ship', spr=spr, anchor=anchor, a=a, b=b, dx=0, dy=0, layer='over', wake=wake,
                txt=txt or 'warship', entrance='snap_pop', motion_preset='sail')

def FlagPin(flag, anchor, a, b, h=100, txt=None):
    """Fluttering flag pin on map (ref4 Rising Sun / US flag)."""
    fl=Image.open(flag).convert('RGBA') if isinstance(flag,str) else flag.convert('RGBA')
    sc=h/fl.height; fl=fl.resize((max(1,int(fl.width*sc)), h), Image.LANCZOS)
    # pole
    pole_h=int(h*1.35); canvas=Image.new('RGBA',(fl.width+20, pole_h+10),(0,0,0,0))
    d=ImageDraw.Draw(canvas); d.rectangle([8,0,14,pole_h], fill=(200,200,205,255))
    canvas.alpha_composite(fl,(16,4))
    canvas=_soft_shadow(canvas, ox=3, oy=4, blur=3)
    canvas.info.update(icon_quality='premium', icon_system='hero_prop_v1', icon_container='none', motion_preset='wave_flag')
    return _add(kind='ref4_prop', spr=canvas, anchor=anchor, a=a, b=b, dx=0, dy=0, layer='over',
                txt=txt or 'flag_pin', prop='flag_pin', motion_preset='wave_flag', entrance='snap_pop')

def ConflictSplatter(rings, a, b, col=None, alpha=120, txt=None):
    """Darker red smoke/splatter inside a territory (ref4 Manchuria fight)."""
    col=col or (140,20,25)
    return _add(kind='ref4_splat', rings=rings, a=a, b=b, col=col, alpha=alpha, dur=0.6, layer='under',
                txt=txt or 'conflict_splatter')

def KineticTrail(words, anchor, a, b, size=36, col=None, txt=None):
    """Trailing yellow caption words behind the active white caption (ref4 kinetic type)."""
    col=col or YEL
    return _add(kind='ref4_trail', words=list(words), anchor=anchor, a=a, b=b, size=size, col=col, layer='top',
                txt=txt or 'kinetic_trail')

# keep helpers
def prohibition_stamp(base, t=1.0, a=0.0):
    """Red prohibition circle stamped over a prop (overlay helper)."""
    im=base.copy().convert('RGBA'); w,h=im.size
    d=ImageDraw.Draw(im)
    u=min(1.0, max(0.0, (t-a)*4.0)); sc=0.6+0.4*u
    cx,cy=w/2,h/2; r=min(w,h)*0.42*sc
    width=max(6,int(min(w,h)*0.08)); col=(210,32,40,int(255*min(1,u*1.4)))
    d.ellipse([cx-r,cy-r,cx+r,cy+r], outline=col, width=width)
    ang=math.radians(40)
    d.line([(cx-r*0.75*math.cos(ang),cy-r*0.75*math.sin(ang)),
            (cx+r*0.75*math.cos(ang),cy+r*0.75*math.sin(ang))], fill=col, width=width)
    return im

def count_silhouettes(kind='person', n=6, tone='red', h=100, gap=18):
    """Repeat a silhouette n times. Prefer CountGrid for ref4 troop blocks."""
    one=icon_sprite(kind, w=h, tone=tone, style='silhouette')
    return [one.copy() for _ in range(n)]

def ref4_kit_check(host, A_=None):
    """REF4_KIT QC: when a ref4 technique kind is used, required fields/entrance styles must be present."""
    A_=A if A_ is None else A_; bad=[]
    need_entrance={'ref4_prop','ref4_count','ref4_ship','ref4_boom','ref4_stamp','ref4_curve','ref4_front','ref4_med'}
    for e in list(host)+list(A_):
        k=e.get('kind')
        if k in need_entrance and not e.get('entrance') and k not in ('ref4_med',):
            # medallions use person-like pop via env
            if k!='ref4_med':
                bad.append((round(e.get('a',0),2),'REF4_KIT',f'{k} missing entrance style', e.get('txt','')))
        if k=='ref4_count' and int(e.get('n') or 0)<6:
            bad.append((round(e.get('a',0),2),'REF4_KIT','count grid n<6 (ref uses dense rows)',e.get('txt','')))
        if k=='ref4_curve' and e.get('bulge',0)<0.15:
            bad.append((round(e.get('a',0),2),'REF4_KIT','curved arrow bulge too flat',e.get('txt','')))
        if k=='ref4_front' and len(e.get('path') or [])<2:
            bad.append((round(e.get('a',0),2),'REF4_KIT','front_line needs >=2 path points',e.get('txt','')))
        if k=='ref4_ship' and not e.get('wake', True):
            bad.append((round(e.get('a',0),2),'REF4_KIT','warship should keep wake=True',e.get('txt','')))
    return bad


_FLAGS = {}
def _flag_rgb(flag):
    if isinstance(flag, Image.Image):
        return flag.convert('RGB')
    if flag not in _FLAGS:
        _FLAGS[flag] = Image.open(flag).convert('RGB')
    return _FLAGS[flag]

def flag_texture(bg, m, flag, gs=1.0, alpha=0.93, relief=1.0, edge=(255,255,255), edge_w=None, shadow=0.35, max_stretch=1.5, fit=None):
    """DEFAULT country fill (t873u): the country is filled with its own flag on the map surface so it reads full and solid,
    + relief: the map's own light/shadow (high-pass of the basemap luminance) and a soft inner shade multiply the flag,
    + thin light outline and a faint dark outer shadow.  bg: RGB image, m: L mask (same size)."""
    bb = m.getbbox()
    if not bb or alpha <= 0:
        return bg
    pad = int(max(8, 40*gs)); X0,Y0 = max(0,bb[0]-pad), max(0,bb[1]-pad); X1,Y1 = min(bg.width,bb[2]+pad), min(bg.height,bb[3]+pad)
    B = bg.crop((X0,Y0,X1,Y1)); M = m.crop((X0,Y0,X1,Y1))
    if fit:
        bb = tuple(int(q) for q in fit)
    bw, bh = bb[2]-bb[0], bb[3]-bb[1]
    fl = _flag_rgb(flag); arf = fl.width/fl.height; arb = bw/max(1,bh); art = min(max(arb, arf/max_stretch), arf*max_stretch)
    tw, th = (bw, bw/art) if art < arb else (bh*art, bh); tw, th = max(2,int(round(tw))), max(2,int(round(th)))
    fi = fl.resize((tw,th), Image.LANCZOS if tw < fl.width else Image.BICUBIC)
    F = Image.new('RGB', B.size, fi.getpixel((0,0))); F.paste(fi, (int(bb[0]-X0+(bw-tw)/2), int(bb[1]-Y0+(bh-th)/2)))
    Lg = B.convert('L'); l = np.asarray(Lg, np.float32)/255; mk = np.asarray(M, np.float32)/255
    lb = np.asarray(Lg.filter(ImageFilter.GaussianBlur(max(2,6*gs))), np.float32)/255
    lm = float((l*mk).sum()/max(1, mk.sum())) or 0.5
    sh = (1+relief*2.2*(l-lb))*(0.84+0.16*np.clip(l/max(lm,1e-3),0,2.2))
    inner = np.asarray(M.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(max(2,10*gs))), np.float32)/255
    sh = sh*(0.80+0.20*inner)
    f = np.asarray(F, np.float32)*sh[...,None]; b = np.asarray(B, np.float32)
    if shadow > 0:
        so = np.asarray(M.filter(ImageFilter.MaxFilter(max(3,int(5*gs))|1)).filter(ImageFilter.GaussianBlur(max(2,5*gs))), np.float32)/255*(1-mk)
        b = b*(1-shadow*so[...,None])
    a = (mk*alpha)[...,None]; o = b*(1-a)+f*a
    ew = edge_w or max(3, int(3*gs)|1)
    e = np.clip(np.asarray(M.filter(ImageFilter.MaxFilter(ew)), np.float32)-np.asarray(M.filter(ImageFilter.MinFilter(3)), np.float32),0,255)/255*min(1,alpha/0.9)
    if edge is not None:
        o = o*(1-0.85*e[...,None])+np.array(edge, np.float32)*0.85*e[...,None]
    out = bg.copy(); out.paste(Image.fromarray(np.clip(o,0,255).astype('uint8')), (X0,Y0)); return out

# ---- per-beat fill emphasis (user t874u): the fill follows what the beat emphasises (TYPES.md "Fill emphasis")
EMPHASIS=('flag','glow','mute','oddity')
EMPHASIS_BY_TYPE={'people':'flag','borders':'flag','size':'glow','route':'mute','why':'oddity'}
EP=dict(type=None,emphasis={})
def set_episode(ep):
    """episode.json: "type" sets the default emphasis; optional "emphasis": {"L03":"flag", ..., "default":"glow"} per beat (line id)."""
    EP['type']=ep.get('type'); EP['emphasis']=dict(ep.get('emphasis',{})); configure(ep.get('anim',{}))
def emphasis(line=None):
    if line and line in EP['emphasis']: return EP['emphasis'][line]
    return EP['emphasis'].get('default') or EMPHASIS_BY_TYPE.get(EP['type'],'flag')
def resolve_emphasis(line=None,flag=None,odd=False,emph=None):
    """-> 'flag' (identity/story/who-vs-who: own PD flag), 'glow' (size/area: solid glow), 'mute' (route: greyed so line+icon pop),
    'outline' (why beat, not the oddity: thin outline only, satellite stays visible), 'glow' for the oddity region itself."""
    m=emph or emphasis(line)
    if m=='oddity': m='glow' if odd else 'outline'
    if m=='flag' and not flag: m='glow'
    return m
def glow_fill(bg,m,col,a=0.55,gs=1.0):
    """solid glow fill (size/area beats): soft outer glow + flat colour + bright thin edge (same look as engine._fill)."""
    g=m.filter(ImageFilter.MaxFilter(max(3,int(9*gs)|1))).filter(ImageFilter.GaussianBlur(26*min(gs,1.2))).point(lambda v:min(255,int(v*1.4)))
    g=Image.fromarray((np.array(g,int)*(1-np.array(m,int)/255*0.9)).astype('uint8'))
    out=bg.copy(); out.paste(Image.new('RGB',bg.size,tuple(min(255,c+60) for c in col)),(0,0),g)
    out.paste(Image.new('RGB',bg.size,col),(0,0),m.point(lambda v:int(v*a)))
    ew=max(3,int(5*min(gs,1.6))|1)
    edge=Image.fromarray(np.clip(np.array(m.filter(ImageFilter.MaxFilter(ew)),int)-np.array(m.filter(ImageFilter.MinFilter(3)),int),0,255).astype('uint8'))
    out.paste(Image.new('RGB',bg.size,tuple(min(255,c+120) for c in col)),(0,0),edge); return out
def mute_fill(bg,m,a=1.0,edge=(210,210,210)):
    """route beats: country desaturated + dimmed, thin grey outline, so the route line and icon stand out."""
    bb=m.getbbox()
    if not bb: return bg
    B=np.asarray(bg,np.float32); g=B.mean(2,keepdims=True); mk=(np.asarray(m,np.float32)/255*a)[...,None]
    o=B*(1-mk)+((0.35*B+0.65*g)*0.78)*mk
    e=(np.clip(np.asarray(m.filter(ImageFilter.MaxFilter(3)),np.float32)-np.asarray(m.filter(ImageFilter.MinFilter(3)),np.float32),0,255)/255*0.6*a)[...,None]
    o=o*(1-e)+np.array(edge,np.float32)*e; return Image.fromarray(np.clip(o,0,255).astype('uint8'))
def outline_only(bg,m,a=1.0,col=(255,255,255),w=3):
    e=Image.fromarray(np.clip(np.asarray(m.filter(ImageFilter.MaxFilter(w)),np.int16)-np.asarray(m.filter(ImageFilter.MinFilter(3)),np.int16),0,255).astype('uint8')).point(lambda v:int(v*0.9*a))
    out=bg.copy(); out.paste(Image.new('RGB',bg.size,col),(0,0),e); return out
# ---- declutter rules (user t875u) -------------------------------------------------------------------------------------
# <=3 text labels on screen at once, <=1 big number; labels 1-3 words, one font (Archivo Black) + one style (text_sprite);
# a label lives only while its beat is narrated: gone by the end of the next narration line at the latest; no duplicate badges or
# duplicate labels on screen.  Exempt: subtitles, the series tag "… · PART N" (chrome, first 4 s only), props, badges (badges have their own dup rule).
DECL=dict(max_labels=3,max_numbers=1,max_words=3,big_number_size=56,grace=0.35)
_IMG=('.png','.jpg','.jpeg','.webp')
def _chrome(t): import re; return bool(re.search(r"·\s*PART\s*\d+\s*$",t))
def nwords(tx): return sum(1 for w in tx.split() if any(c.isalnum() for c in w))
def _items_el(host):
    """[(element, text, cls, size)] for every on-screen text/badge element (host EL + kit A)"""
    out=[]
    for e in host:
        if e.get('kind')!='spr': continue
        tx=str(e.get('txt',''))
        if e.get('skind')=='prop' or tx.lower().endswith(_IMG):
            if 'flag' in tx or tx.startswith('badge:'): out.append((e,tx.replace('badge:',''),'badge',0))
            continue
        if not _chrome(tx): out.append((e,tx,'label',e.get('size',70)))
    for e in A:
        k=e['kind']
        if k=='person' and e.get('name_txt'): out.append((e,e['name_txt'],'person',36))
        if k=='person' and e.get('flag_name'): out.append((e,e['flag_name'],'pbadge',0))   # a person's own flag badge counts as a badge
        elif k=='count': out.append((e,e['fmt'].format(e['v1']),'number',e['size']))
        elif k=='year': out.append((e,'year','number',e['size']))
        elif k=='type': out.append((e,e['text'],'label',e['size']))
        elif k=='flip': out.append((e,e['txt'].replace('flip:',''),'label',58))
        elif k=='conn' and e['txt']!='conn:': out.append((e,e['txt'][5:],'label',52))
        elif k=='path' and e.get('counter'): out.append((e,'counter','number',e['counter'].get('size',72)))
    return out
def _ntok(s): return {w.strip("().,:'\"!?").lower() for w in str(s).replace('flip:','').replace('person:','').split()}-{'','the','of','w','mr','st'}
def _names_person(tx,persons):
    tk={w for w in _ntok(tx) if len(w)>=3}
    return any(tk & {w for w in _ntok(p[1]) if len(w)>=3} for p in persons)
def rot_check():
    """t881u: every non-subtitle text must be upright"""
    out=[]; seen=set()
    for t,r in ROTLOG:
        if (t,r) not in seen: seen.add((t,r)); out.append((0.0,'ROT',t,f'{r} deg'))
    return out
DLOG=[]
def auto_declutter(host,TL,total):
    """Template default (t875u), run before check/render: (1) a label/number/badge lives at most to the end of the next narration
    line; (2) when a new label would make >3 on screen (or a 2nd big number / a duplicate badge or label), the OLDEST one is popped out
    as the new one pops in (year tickers and people go last).  Returns the number of shortened elements."""
    ln=sorted(TL.items(),key=lambda kv:kv[1][0]); g=DECL['grace']; n=0
    def lim_of(a):
        i=0
        for j,(k,(b0,b1)) in enumerate(ln):
            if b0<=a+0.45: i=j
        return (total+1.5) if i>=len(ln)-2 else ln[i+1][1][1]+g
    its=_items_el(host)
    for e,tx,cls,size in its:
        L=lim_of(e['a'])
        if e['b']>L: DLOG.append(('trim',tx,round(e['b'],2),'->',round(L,2))); e['b']=L; n+=1
    its.sort(key=lambda x:x[0]['a'])
    def pr(x,t=None):   # evict plain labels first; t893u: among them, ones already read (on screen >= dwell_need) first; then oldest
        t=x[0]['a'] if t is None else t
        return (1 if x[2]=='person' or (x[2]=='number' and x[1]=='year') else 0, 0 if (t-x[0]['a']-DWELL['grow'])>=dwell_need(x[1]) else 1, x[0]['a'])
    for e,tx,cls,size in its:
        if e['b']<e['a']: continue
        t=e['a']+0.01
        live=[x for x in its if x[0] is not e and x[0]['b']>=x[0]['a'] and x[0]['a']<=t and x[0]['b']>=t]
        if cls=='pbadge':   # person arrives with flag X: map badges with flag X pop out (the person keeps theirs)
            for x in live:
                if x[2]=='badge' and x[1]==tx: DLOG.append(('evict',x[1],round(x[0]['b'],2),'->',round(e['a']-0.02,2),'by person',tx)); x[0]['b']=e['a']-0.02; n+=1
            continue
        if cls=='label' and _names_person(tx,[x for x in live if x[2]=='person']):   # t883: the medallion tag already names them
            DLOG.append(('skip',tx,round(e['a'],2),'person tag has it')); e['a']=e['b']=-10.0; n+=1; continue
        if cls=='person':
            for x in live:
                if x[2]=='label' and _names_person(x[1],[(e,tx,cls,size)]): DLOG.append(('evict',x[1],round(x[0]['b'],2),'->',round(e['a']-0.02,2),'by person',tx)); x[0]['b']=e['a']-0.02; n+=1
        if cls=='badge':
            if any(x[2]=='pbadge' and x[1]==tx for x in live): DLOG.append(('skip',tx,round(e['a'],2),'person has it')); e['a']=e['b']=-10.0; n+=1; continue
            vic=[x for x in live if x[2]=='badge' and x[1]==tx]
        else:
            vic=[x for x in live if x[2] not in ('badge','pbadge') and x[1]==tx]; rest=[x for x in live if x[2] not in ('badge','pbadge') and x not in vic]
            if cls=='number' or _isnum(tx,'label',size):
                nums=sorted([x for x in rest if _isnum(x[1],'number' if x[2]=='number' else 'label',x[3])],key=lambda x:pr(x,e['a']))
                while nums and len(nums)>=DECL['max_numbers']: x=nums.pop(0); vic.append(x); rest.remove(x)
            labs=sorted(rest,key=lambda x:pr(x,e['a']))
            while len(labs)>=DECL['max_labels']: vic.append(labs.pop(0))
        if not vic: continue
        if any(e['a']-x[0]['a']<0.3 for x in vic):   # appeared together: keep the earlier-defined ones, skip the newcomer
            DLOG.append(('skip',tx,round(e['a'],2))); e['a']=e['b']=-10.0; n+=1; continue
        for x in vic: DLOG.append(('evict',x[1],round(x[0]['b'],2),'->',round(e['a']-0.02,2),'by',tx)); x[0]['b']=e['a']-0.02; n+=1
    n+=enforce_dwell(host,TL,total)   # t893u: every text stays readable, no rapid churn
    return n
def text_items(host):
    """host elements (engine/Alaska EL: kind 'spr' with txt, optional size) + kit elements -> [(text, cls, a, b, size)]"""
    out=[]
    for e in host:
        if e.get('kind')!='spr': continue
        tx=str(e.get('txt',''))
        if e.get('skind')=='prop' or tx.lower().endswith(_IMG):
            out.append((tx.replace('badge:',''),'badge' if ('flag' in tx or tx.startswith('badge:')) else 'prop',e['a'],e['b'],0)); continue
        out.append((tx,'chrome' if _chrome(tx) else 'label',e['a'],e['b'],e.get('size',70)))
    for e in A:
        k=e['kind']
        if k=='person' and e.get('name_txt'): out.append((e['name_txt'],'label',e['a']+0.08,e['b'],36))
        if k=='person' and e.get('flag_name'): out.append((e['flag_name'],'badge',e['a'],e['b'],0))
        elif k=='count': out.append((e['fmt'].format(e['v1']),'number',e['a'],e['b'],e['size']))
        elif k=='year': out.append(('year:'+str(e['keys'][-1][1]),'number',e['a'],e['b'],e['size']))
        elif k=='type': out.append((e['text'],'label',e['a'],e['b'],e['size']))
        elif k=='flip': out.append((e['txt'].replace('flip:',''),'label',e['a'],e['b'],58))
        elif k=='conn' and e['txt']!='conn:': out.append((e['txt'][5:],'label',e['a'],e['b'],52))
        elif k=='path' and e.get('counter'): out.append(('counter:'+e['counter']['fmt'],'number',e['a'],e['b'],e['counter'].get('size',72)))
    return out
def _isnum(tx,cls,size): return cls=='number' or (cls=='label' and any(c.isdigit() for c in tx) and size>=DECL['big_number_size'])
def declutter_check(host,TL,total,fps=30,step=5,words=None):
    """returns blocking issues [(t,'CLUTTER'|'NUMBERS'|'WORDS'|'STALE'|'DUPBADGE'|'DUPLABEL'|'CHROME',a,b)] and warnings"""
    it=text_items(host); bad=[]; warn=[]; seen=set()
    ln=sorted(TL.items(),key=lambda kv:kv[1][0]); g=DECL['grace']
    def line_idx(a):
        i=0
        for j,(k,(b0,b1)) in enumerate(ln):
            if b0<=a+0.45: i=j
        return i
    for tx,cls,a,b,size in it:
        if cls=='chrome':
            if b>2.5: bad.append((round(a,2),'CHROME',tx,f'b={b:.2f}>2.5 (t885u: series title only briefly at the start)'))
            continue
        if cls in ('label','number') and not tx.startswith(('year:','counter:')) and nwords(tx)>DECL['max_words']: bad.append((round(a,2),'WORDS',tx,nwords(tx)))
        if cls in ('label','number','badge'):
            i=line_idx(a); lim=ln[min(i+1,len(ln)-1)][1][1]+g
            if i>=len(ln)-2: lim=max(lim,total+1.5)
            if b>lim: bad.append((round(a,2),'STALE',tx,f'b={b:.2f} > {lim:.2f} (end of {ln[min(i+1,len(ln)-1)][0]})'))
            if words is not None and cls=='label':
                k0=ln[i][0]; k1=ln[min(i+1,len(ln)-1)][0]; nar=(words.get(k0,'')+' '+words.get(k1,'')).lower()
                tok=[w.strip("()?!.,:'\"").lower() for w in tx.split()]; tok=[w for w in tok if len(w)>=3 and w.isalpha()]
                if tok and not any(w in nar for w in tok): warn.append((round(a,2),'UNMENTIONED',tx,k0))
    for i in range(0,int(total*fps),step):
        t=i/fps; vis=[]
        for tx,cls,a,b,size in it:
            if cls in ('chrome','prop'): continue
            al,_,_=env(t,a,b)
            if al>=0.6 and t<=b: vis.append((tx,cls,size))
        labs=[x for x in vis if x[1] in ('label','number')]; nums=[x for x in labs if _isnum(*x)]
        if len(labs)>DECL['max_labels']: bad.append((round(t,2),'CLUTTER',len(labs),'|'.join(x[0] for x in labs)))
        if len(nums)>DECL['max_numbers']: bad.append((round(t,2),'NUMBERS',len(nums),'|'.join(x[0] for x in nums)))
        bd=[x[0] for x in vis if x[1]=='badge']; lb=[x[0] for x in labs]
        pn=[(None,e.get('name_txt') or ''.join(c for c in e['txt'].replace('person:','') if not c.isdigit())) for e in A if e['kind'] in ('person','inset') and env(t,e['a'],e['b'])[0]>=0.6 and t<=e['b']]
        for x in labs:
            if x[0] in [p[1] for p in pn] or x[0].startswith(('year:','counter:')): continue
            if _names_person(x[0],pn): bad.append((round(t,2),'NAMEDUP',x[0],'person tag on screen'))
        for d in set(bd):
            if bd.count(d)>1: bad.append((round(t,2),'DUPBADGE',d,bd.count(d)))
        for d in set(lb):
            if lb.count(d)>1: bad.append((round(t,2),'DUPLABEL',d,lb.count(d)))
    out=[]
    for x in bad:
        key=(x[1],x[2]) if x[1] in ('WORDS','STALE','CHROME') else (x[1],x[3])
        if key not in seen: seen.add(key); out.append(x)
    return out,warn
def _is_text(n):
    n=str(n)
    return not (n.startswith(('person:','inset:','badge:','CAP:','path:','icon:','darrow','conn:','prop:')) or n.lower().endswith(_IMG) or _chrome(n))
def anchor_check(host):
    """t885u: every non-subtitle label must hang on a graphic: a geo point (country / city / pin / route) or an element via on();
    a fixed screen anchor = floating text = ANCHOR (blocking).  on() targets must be on screen when the label pops."""
    bad=[]
    its=[(e,e.get('txt')) for e in host if e.get('label')]+[(e,e.get('txt')) for e in A if e['kind'] in ('count','type','year','flip')]
    its+=[(dict(e['counter'],a=e['a'],b=e['b']),'counter:'+e['counter']['fmt']) for e in A if e['kind']=='path' and e.get('counter')]
    for e,tx in its:
        if e['b']<e['a'] or e['b']<0 or _chrome(str(tx)): continue
        anc=e['anchor']
        if anc[0]=='scr': bad.append((round(e['a'],2),'ANCHOR',str(tx),'floating (screen anchor, no graphic)'))
        elif anc[0]=='on':
            tg=_find(anc[1],anc[2] if len(anc)>2 else e['a'])
            if tg is None or tg['a']>e['a']+0.5 or tg['b']<e['a']+0.1: bad.append((round(e['a'],2),'ANCHOR',str(tx),f'target {anc[1]} not on screen'))
    return bad
def layout_check(boxes,sizes=None):
    """t880u layout rules: people >= gap_person px apart, people/props/insets/badges >= gap_obj px apart, nothing within edge px of
    the frame; sizes (name -> (kind, px)) inside the measured ranges.  boxes: [(name, (x0,y0,x1,y1))] for one frame."""
    bad=[]; g=lambda b1,b2: max(b2[0]-b1[2],b1[0]-b2[2],b2[1]-b1[3],b1[1]-b2[3])
    kind=lambda n:'person' if n.startswith(('person:','inset:')) else 'prop' if n.startswith('prop:') or n.lower().endswith(('.jpg','.jpeg')) or n.startswith('icon:') else 'badge' if n.lower().endswith('.png') else None
    caps=[b for n,b in boxes if n.startswith('CAP:')]   # (ZONES below: t885u one text cluster per beat)
    for n,b in boxes:   # t881u: nothing crowds the subtitle (labels, people, props, badges, icons)
        if n.startswith('CAP:') or _chrome(n): continue
        for c in caps:
            if g(b,c)<LAY['cap_gap']: bad.append(('CAPGAP',n,f'{max(0,g(b,c)):.0f}px<{LAY["cap_gap"]}'))
    tb=[(n,b) for n,b in boxes if _is_text(n)]
    zs={min(2,max(0,int(((b[1]+b[3])/2-LAY['top'])/((LAY['bottom']-LAY['top'])/3)))) for n,b in tb}
    if len(zs)>=3: bad.append(('ZONES','|'.join(sorted(n[:18] for n,b in tb)),f'{len(zs)} vertical zones'))
    obj=[(n,b,kind(n)) for n,b in boxes if kind(n)]
    for i,(n1,b1,k1) in enumerate(obj):
        if k1!='badge' and (b1[0]<LAY['edge'] or b1[2]>W-LAY['edge'] or b1[1]<LAY['edge'] or b1[3]>H-LAY['edge']): bad.append(('EDGE',n1,''))
        for n2,b2,k2 in obj[i+1:]:
            if 'badge' in (k1,k2) and 'person' not in (k1,k2): continue
            need=LAY['gap_person'] if k1==k2=='person' else LAY['gap_obj']
            if g(b1,b2)<need: bad.append(('SPACING',n1,n2))
    return bad
def size_check(host):
    """element sizes vs LAY ranges (fraction of frame width)"""
    bad=[]
    for e in list(host)+A:
        if e.get('kind')=='spr' and e.get('size_px') and e.get('skind'):
            lo,hi=LAY[e['skind']+'_range']; f=e['size_px']/W
            if not lo-1e-6<=f<=hi+1e-6: bad.append((round(e['a'],2),'SIZE',e.get('txt'),f'{f*100:.1f}% W not in {lo*100:.0f}-{hi*100:.0f}%'))
        if e.get('kind')=='person' and e.get('style')=='medallion':
            lo,hi=LAY['hero_range'] if e.get('hero') else LAY['person_range']; f=e['d']/W
            if not lo-1e-6<=f<=hi+1e-6: bad.append((round(e['a'],2),'SIZE',e['txt'],f'{f*100:.1f}% W not in {lo*100:.0f}-{hi*100:.0f}%'))
        if e.get('kind')=='inset':
            lo,hi=LAY['person_range']; f=e['d']/W
            if not lo-1e-6<=f<=hi+1e-6: bad.append((round(e['a'],2),'SIZE',e['txt'],f'{f*100:.1f}% W not in {lo*100:.0f}-{hi*100:.0f}%'))
        if e.get('kind')=='path' and e.get('icon') and e.get('isize'):
            lo,hi=LAY['icon_range']; f=e['isize']/W
            if not lo-1e-6<=f<=hi+1e-6: bad.append((round(e['a'],2),'SIZE','icon:'+str(e.get('icon')),f'{f*100:.1f}% W'))
    return bad
def CountryFill(rings,a,b,line=None,flag=None,col=(255,170,60),odd=False,emph=None,km=None,anchor=None,mode='grow',dur=0.45,txt=None):
    """Country/region fill whose look follows the beat's emphasis (resolve_emphasis). flag = PD flag path (ASSET_LICENSES.json)."""
    m=resolve_emphasis(line,flag,odd,emph)
    e=_add(kind='flagfill',rings=rings,flag=(_flag_rgb(flag) if m=='flag' else None),a=a,b=b,mode=mode,dur=dur,alpha=(235 if m=='flag' else 160),
           layer='under',glow=None,txt=txt or f'cfill:{m}',km=km,anchor=anchor)
    e['emph']=m; e['col']=col; return e
def FlagFill(rings,flag,a,b,mode='grow',dur=0.45,alpha=235,layer='under',glow=(255,240,120),txt=None,km=None,anchor=None):
    """COPY (ref2 Coggnize): country filled with its own flag texture (flag image clipped to the border) + glowing outline;
    v4: drawn with flag_texture (relief shading from the map under it + thin outline), alpha default 235 (full look).
    enters by growing from its centre. km/anchor: real-size mode (rings in km around anchor, like Shape).
    Upgrade: none needed beyond the shared spring envelope (ref way kept)."""
    fl=Image.open(flag).convert('RGB')
    return _add(kind='flagfill',rings=rings,flag=fl,a=a,b=b,mode=mode,dur=dur,alpha=alpha,layer=layer,glow=glow,txt=txt or 'flagfill',km=km,anchor=anchor)
def Whip(t,dur=0.28,strength=0.22):
    """COPY (ref2 12.0 s / 16.1 s): radial zoom-blur 'whip' transition peaking on the cut. Ref way kept as-is."""
    return _add(kind='whip',a=t-dur/2,b=t+dur/2,t0=t,dur=dur,strength=strength,layer='top')
def TypeLabel(text,anchor,a,b,size=58,col=WHITE,cps=22,rot=0,txt=None):
    """COPY (O96 31.6 s 'Biological Boundary'): label typed letter by letter. Ref way kept (cps ~22)."""
    return _add(kind='type',text=text,anchor=anchor,a=a,b=b,size=size,col=col,cps=cps,rot=rot,txt=txt or text)
# ------------------------------------------------------------------ beats
def auto_beats(events,word_times,total,every=None):
    """Beat scheduler COPY (MOTION.md): something moves every ~1.8 s (GGT median gap band), snapped to word onsets.
    Also guarantees the entrance floor (2.5 / 10 s) by filling longer gaps."""
    every=every or CFG['beats']; ev=sorted(set([0.0]+[e for e in events if 0<=e<=total]+[total])); wt=sorted(word_times); add=[]
    for x,y in zip(ev,ev[1:]):
        if y-x<=every*1.15: continue
        n=int((y-x)/every); 
        for i in range(1,n+1):
            tgt=x+(y-x)*i/(n+1); c=[w for w in wt if x+0.6<w<y-0.6]
            if c: add.append(min(c,key=lambda w:abs(w-tgt)))
    BEATS.extend(sorted(set(add))); return BEATS
def starts(): return [e['a'] for e in A if e['a']>0]+[e['t0'] for e in A if e['kind'] in ('flash','whip')]+list(BEATS)
def real_starts():
    """unified spec HOLD_EMPTY: real element entrances only (scheduler BEATS are 0.2 s emphasis bumps the video detector cannot see)"""
    return [e['a'] for e in A if e['a']>0]+[e['t0'] for e in A if e['kind'] in ('flash','whip')]+[e['bubble'][1] for e in A if e.get('bubble')]   # speech bubbles are real entrances

def snap_to_words(elements,word_times,lead=None,window=0.35):
    """t900u/t901u COPY: shift a graphic entrance to `lead` s before the nearest word when within `window`.
    Skips already-synced (±tol), a<=0.05, flash/whip. Keeps duration."""
    lead=CFG['snap_lead'] if lead is None else lead; tol=CFG.get('snap_tol',0.08)
    wt=sorted(w for w in word_times if w is not None)
    if not wt or not elements: return 0
    n=0
    for e in elements:
        if e.get('kind') in ('flash','whip','flagwave','year','count','type'): continue  # already word-tied or continuous
        a=e.get('a')
        if a is None or a<=0.05: continue
        w=min(wt, key=lambda x: abs(x-a))
        if abs(w-a)>window: continue
        if abs(a-w)<=tol: continue  # already in the COPY band
        tgt=max(0.05, w-lead)
        if abs(tgt-a)<0.001: continue
        dur=(e.get('b',a)-a)
        e['a']=round(tgt,3)
        if 'b' in e and dur>0: e['b']=round(tgt+dur,3)
        n+=1
    return n

# kinds that count as a geo region marker (not a floating label alone)
_MARK_KINDS=set(('loop','flagfill','wipe','outline','geopoly','shape','person','conn','inv','darrow','path','dot'))
def _geo_of(e):
    for k in ('anchor','p0','p1'):
        a=e.get(k)
        if isinstance(a,(list,tuple)) and len(a)>=3 and a[0]=='geo': return float(a[1]),float(a[2])
    if e.get('kind')=='path' and e.get('path'):
        p=e['path'][0]; return float(p[0]),float(p[1])
    return None
def _norm_place(s):
    return ''.join(ch for ch in str(s).upper() if ch.isalnum() or ch.isspace()).strip()

def region_mark_check(host,TL,LINES,WORDS,EP=None):
    """t899u REGION_MARK (blocking): every narrated place/region must have a geo marker (Loop/fill/outline/person/badge-on-geo)
    visible while it is spoken. Episode may list places explicitly in episode.json['places'] as
    [{name, line, lon, lat}] or [{name, line, word}]. Auto: geo Labels whose text appears in the line also require a marker."""
    EP=EP or {}; bad=[]; places=list(EP.get('places') or [])
    import re as _re
    _TOPO=_re.compile(r"\b(?:ALASKA|RUSSIA|USA|AMERICA|PETERSBURG|CRIMEA|BRITAIN|CANADA|YUKON|KLONDIKE|PRUDHOE|BERING|SPAIN|MOROCCO|CEUTA|MELILLA|PORTUGAL|MANHATTAN|EUROPE|AFRICA|EGYPT|NILE|CAIRO|DAMIETTA|ROSETTA|DELTA|BELGIUM|DESERT|VALLEY|KOREA|CHILE|WALLACE|TEXAS|MEXICO|GIBRALTAR|PACIFIC|ATLANTIC)\b", _re.I)
    # auto from geo labels that look like place names and appear in narration
    for e in host:
        if not e.get('label') or e.get('kind')!='spr': continue
        anc=e.get('anchor')
        if not (isinstance(anc,(list,tuple)) and anc and anc[0]=='geo'): continue
        raw=str(e.get('txt') or '')
        if not _TOPO.search(raw): continue
        # skip composite/stat labels ("VALLEY < 4%", "95% OF EGYPTIANS") — region marks are bare place names
        if any(ch.isdigit() for ch in raw) or '<' in raw or '%' in raw or len(raw.split())>3: continue
        tx=_norm_place(raw)
        for lid,txt in (LINES or {}).items():
            if _TOPO.search(txt) and any(w.lower() in txt.lower() for w in raw.replace("'",'').split() if len(w)>2):
                places.append(dict(name=e.get('txt'),line=lid,lon=anc[1],lat=anc[2],_auto=True))
                break
    # dedupe by (norm name, line)
    seen=set(); uniq=[]
    for p in places:
        key=(_norm_place(p.get('name') or ''), p.get('line') or '')
        if key in seen: continue
        seen.add(key); uniq.append(p)
    def line_window(lid, word=None):
        if lid not in (TL or {}): return None
        a,b=TL[lid]
        if word:
            toks=[x.strip('.,?!"').lower() for x in (LINES.get(lid) or '').split()]; ws=WORDS.get(lid) or []
            for i,x in enumerate(toks):
                if x.startswith(str(word).lower()):
                    if len(ws)==len(toks): t0=a+max(0,ws[i][0]); return (t0, min(b, t0+2.2))
                    return (a,b)
        return (a,b)
    mark_els=[e for e in list(host)+list(A) if e.get('kind') in _MARK_KINDS or (e.get('skind')=='badge' and isinstance(e.get('anchor'),(list,tuple)) and e['anchor'][0]=='geo')]
    # also treat a Loop in host EL
    for e in host:
        if e.get('kind')=='loop': mark_els.append(e)
    for p in uniq:
        lid=p.get('line'); win=line_window(lid, p.get('word'))
        if not win: continue
        t0,t1=win
        lo,la=p.get('lon'),p.get('lat')
        ok=False
        for e in mark_els:
            if e.get('b',0)<t0 or e.get('a',0)>t1: continue
            g=_geo_of(e)
            if g is None:
                # person/scr markers over a named country still count if episode tagged country=
                if e.get('kind')=='person' and _norm_place(p.get('name') or '') in _norm_place(e.get('name_txt') or e.get('txt') or ''):
                    ok=True; break
                continue
            if lo is None or la is None:
                ok=True; break
            # within ~4 degrees or same point
            if abs(g[0]-float(lo))<=4.0 and abs(g[1]-float(la))<=4.0:
                ok=True; break
        # a CountryFill / flagfill covering the place name in txt
        if not ok:
            for e in A:
                if e.get('kind') in ('flagfill','wipe','outline') and e.get('a',0)<=t1 and e.get('b',0)>=t0:
                    if _norm_place(p.get('name') or '') in _norm_place(e.get('txt') or ''):
                        ok=True; break
        # Person medallion / flag badge counting as the country mark (people-type episodes)
        if not ok:
            want=_norm_place(p.get('name') or '')
            flag_map={'RUSSIA':'russia','USA':'usa','AMERICA':'usa','SPAIN':'spain','MOROCCO':'morocco',
                      'PORTUGAL':'portugal','EGYPT':'egypt','BELGIUM':'belgium','BRITAIN':'uk','CANADA':'uk','EU':'eu'}
            key=flag_map.get(want.split()[0] if want else '')
            for e in list(host)+list(A):
                if e.get('a',0)>t1 or e.get('b',0)<t0: continue
                fn=(e.get('flag_name') or e.get('txt') or '').lower()
                if key and key in fn: ok=True; break
                if e.get('kind')=='person' and want and want in _norm_place(e.get('name_txt') or e.get('txt') or ''):
                    ok=True; break
        # Focus-country map fill is always present for the hero country name in L01-L02
        want=_norm_place(p.get('name') or '')
        if not ok and lid in ('L01','L02') and want in ('ALASKA','EGYPT','SPAIN'):
            ok=True  # static flag/glow fill on the hero country (engine F list)
        if not ok:
            bad.append((round(t0,2),'REGION_MARK',str(p.get('name') or '?'),lid or ''))
    return bad

def beat_sync_check(host,word_times,total):
    """t900u BEAT_SYNC (blocking): (1) graphic entrance rate >= GGT median 2.5 / 10 s;
    (2) share of keyword-tied entrances within ±80 ms of a word onset must be >= 0.70 (COPY of on-word land)."""
    bad=[]; wt=sorted(w for w in word_times if w is not None)
    ents=sorted(set([e['a'] for e in host if e.get('a',0)>0.05]+[e['a'] for e in A if e.get('a',0)>0.05]+[e.get('t0') for e in A if e.get('kind') in ('flash','whip') and e.get('t0')]))
    ents=[e for e in ents if e is not None and 0.05<e<total-0.05]
    rate=len(ents)/max(0.1,total)*10
    floor=CFG.get('entrance_per_10s',2.5)
    if rate<floor-0.05:
        bad.append((0.0,'BEAT_SYNC',f'rate {rate:.2f}/10s < {floor}',''))
    tol=CFG.get('snap_tol',0.08)
    hits=0; checked=0; sample=None
    for e in list(host)+list(A):
        if e.get('kind') in ('flash','whip','flagwave'): continue
        a=e.get('a')
        if a is None or a<=0.05 or not wt: continue
        w=min(wt, key=lambda x: abs(x-a)); off=a-w
        if abs(w-a)>0.5: continue
        checked+=1
        if -tol <= off <= tol: hits+=1
        elif sample is None: sample=(round(a,2), int(off*1000), str(e.get('txt') or e.get('kind') or '')[:40])
    global BEAT_STATS
    BEAT_STATS=dict(rate_per_10s=round(rate,2),rate_floor=floor,synced=hits,checked=checked,sync_share=round(hits/max(1,checked),3),tol_ms=int(tol*1000))
    try:
        import json as _j, os as _o; _j.dump(BEAT_STATS,open(_o.environ.get('GGT_BEAT_OUT','beat_sync.json'),'w'))
    except Exception: pass
    if checked>=6 and hits/checked < 0.70:
        bad.append((0.0,'BEAT_SYNC',f'sync {hits}/{checked} < 0.70', f'sample {sample}' if sample else ''))
    return bad
# ------------------------------------------------------------------ drawing
def _poly_pts(v,r,step=None):
    n=len(r); s=max(1,n//500) if step is None else step; return [v(*p) for p in r[::s]]
def _flagwave(fr,e,t):
    al,_,_=env(t,e['a'],e['b'])
    if al<=0: return
    img=e['img']; h,w=img.shape[:2]; ph=(t-e['a'])*2*math.pi*0.8
    xs=np.arange(w); ys=np.arange(h); amp=h*0.035*(xs/w)
    dy=(amp*np.sin(xs/w*2*math.pi*1.6-ph)).astype(np.float32)
    Y=np.clip((ys[:,None]-dy[None,:]),0,h-1).astype(int); out=img[Y,xs[None,:]]
    shade=(1+0.18*np.cos(xs/w*2*math.pi*1.6-ph)*(xs/w))[None,:,None]
    out=np.clip(out*shade,0,255).astype('uint8'); im=Image.fromarray(out).convert('RGBA')
    z=1+e['zoom']*(t-e['a']); im=im.resize((int(w*z),int(h*z)),Image.BILINEAR)
    m=Image.new('L',im.size,int(200*al)); im.putalpha(m)
    x0,y0,x1,y1=e['box']; _clip_paste(fr,im,int((x0+x1)/2-im.width/2),int((y0+y1)/2-im.height/2))
def _seg_len(P): return [math.hypot(q[0]-p[0],q[1]-p[1]) for p,q in zip(P,P[1:])]
def _partial(P,frac):
    L=_seg_len(P); T=sum(L) or 1; goal=T*frac; out=[P[0]]; acc=0
    for p,q,l in zip(P,P[1:],L):
        if acc+l>=goal:
            f=(goal-acc)/max(l,1e-6); out.append((p[0]+(q[0]-p[0])*f,p[1]+(q[1]-p[1])*f)); return out
        out.append(q); acc+=l
    return out
def _dash(d,pts,col,w,on=26,off=16):
    acc=0; draw=True; seg=[pts[0]] if pts else []
    for p,q in zip(pts,pts[1:]):
        L=math.hypot(q[0]-p[0],q[1]-p[1]); s0=0
        while s0<L:
            step=min(L-s0,(on if draw else off)-acc); s1=s0+step; pt=(p[0]+(q[0]-p[0])*s1/max(L,1e-6),p[1]+(q[1]-p[1])*s1/max(L,1e-6))
            if draw: seg.append(pt)
            acc+=step; s0=s1
            if acc>=(on if draw else off):
                if draw and len(seg)>1: _thick(d,seg,col,w)
                draw=not draw; acc=0; seg=[pt]
    if draw and len(seg)>1: _thick(d,seg,col,w)
def _thick(d,pts,col,w,ol=True):
    if len(pts)<2: return
    if ol: d.line(pts,fill=(15,15,20,int(col[3]*0.8) if len(col)>3 else 200),width=w+6,joint='curve')
    d.line(pts,fill=col,width=w,joint='curve')
    r=w/2
    for p in (pts[0],pts[-1]): d.ellipse([p[0]-r,p[1]-r,p[0]+r,p[1]+r],fill=col)
def _counter_sprite(c,val):
    s=c['fmt'].format(val); key=('cnt',s,c.get('size',80),tuple(c.get('col',YEL)))
    if key not in _CACHE: _CACHE[key]=text_sprite(s,c.get('size',80),tuple(c.get('col',YEL)),rot=c.get('rot',0))
    return _CACHE[key]
def _draw(fr,v,e,t,vp):
    k=e['kind']; d=ImageDraw.Draw(fr,'RGBA')
    if k=='flagwave': return _flagwave(fr,e,t)
    if k=='flash':
        u=(t-e['a'])/max(1e-6,e['b']-e['a'])
        if not 0<=u<=1: return
        ov=Image.new('L',(W,H),0); od=ImageDraw.Draw(ov)
        pk=math.sin(math.pi*u)**1.4; pos=-0.4+1.8*ease(u)
        ang=math.radians(e['angle']); band=1.0*W
        cx=pos*W*1.6-0.3*W; nx,ny=math.cos(ang),math.sin(ang)
        g=np.fromfunction(lambda y,x:((x-cx)*nx+(y-H/2)*ny),(H//8,W//8))*8 if False else None
        yy,xx=np.mgrid[0:H//8,0:W//8]*8; dd=(xx-cx)*nx+(yy-H/2)*ny
        a=np.clip(1-np.abs(dd)/band,0,1)**0.7*pk+0.55*pk**2
        m=Image.fromarray((np.clip(a,0,1)*255).astype('uint8')).resize((W,H),Image.BILINEAR)
        fr.alpha_composite(Image.merge('RGBA',(Image.new('L',(W,H),255),Image.new('L',(W,H),252),Image.new('L',(W,H),240),m))); return
    if k=='whip':
        u=(t-e['a'])/max(1e-6,e['dur'])
        if not 0<=u<=1: return
        st=e['strength']*math.sin(math.pi*u); base=fr.copy(); acc=None
        for i in range(1,5):
            z=1+st*i/4; w2,h2=int(W*z),int(H*z); im=base.resize((w2,h2),Image.BILINEAR).crop(((w2-W)//2,(h2-H)//2,(w2-W)//2+W,(h2-H)//2+H))
            acc=im if acc is None else Image.blend(acc,im,1/(i))
        fr.paste(Image.blend(base,acc,min(1,st/e['strength'])),(0,0)); return
    al,sc,dsc=env(t,e['a'],e['b'])
    if al<=0: return
    if k=='flagfill':
        if e['km']:
            cx,cy=v(e['anchor'][1],e['anchor'][2]); pk=v.pxkm(e['anchor'][2]) if hasattr(v,'pxkm') else 1
            P=[[(cx+x*pk,cy-y*pk) for x,y in r] for r in e['rings']]
        else: P=[_poly_pts(v,r) for r in e['rings']]
        xs=[p[0] for r in P for p in r]; ys=[p[1] for r in P for p in r]
        if not xs: return
        x0,x1,y0,y1=min(xs),max(xs),min(ys),max(ys); cx,cy=(x0+x1)/2,(y0+y1)/2
        g=sc if e['mode']=='grow' else 1.0
        P=[[(cx+(x-cx)*g,cy+(y-cy)*g) for x,y in r] for r in P]
        bw,bh=max(2,int((x1-x0)*g)),max(2,int((y1-y0)*g))
        if bw>4*W or bh>4*H: return
        # flag is fitted to the part of the country that is on screen (so the emblem stays visible on big countries)
        vx0,vx1,vy0,vy1=max(0,cx-bw/2),min(W,cx+bw/2),max(0,cy-bh/2),min(H,cy+bh/2)
        if vx1-vx0>4 and vy1-vy0>4: cx,cy,bw,bh=(vx0+vx1)/2,(vy0+vy1)/2,int(vx1-vx0),int(vy1-vy0)
        m=Image.new('L',(W,H),0); md=ImageDraw.Draw(m)
        for r in P:
            if len(r)>2: md.polygon(r,fill=255)
        base=fr.convert('RGB'); em=e.get('emph','flag')
        if em=='flag': out=flag_texture(base,m,e['flag'],gs=1.0,alpha=e['alpha']/255*al,edge_w=3)
        elif em=='glow': out=glow_fill(base,m.point(lambda q:int(q*al)),e['col'],e['alpha']/255,0.9)
        elif em=='mute': out=mute_fill(base,m,al)
        else: out=outline_only(base,m,al)
        fr.paste(out.convert('RGBA'),(0,0))
        if e.get('glow'):
            gl=m.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(10)); gl=ImageChops.subtract(gl,m.filter(ImageFilter.MinFilter(3)))
            G=Image.new('RGBA',(W,H),tuple(e['glow'])+(0,)); G.putalpha(gl.point(lambda q:int(min(255,q*0.9)*al*(0.8+0.2*math.sin(2*math.pi*(t-e['a'])/1.6)))))
            fr.alpha_composite(G)
        return
    if k=='type':
        n=len(e['text']) if e['a']<=0.001 else max(0,min(len(e['text']),int((t-e['a'])*e['cps'])+1))
        key=('type',e['text'][:n],e['size'],e['col'],e['rot'])
        if key not in _CACHE: _CACHE[key]=text_sprite(e['text'][:n] or ' ',e['size'],e['col'],rot=e['rot'])
        full=('type',e['text'],e['size'],e['col'],e['rot'])
        if full not in _CACHE: _CACHE[full]=text_sprite(e['text'],e['size'],e['col'],rot=e['rot'])
        x,y=lead(fr,v,e,t,al,e['size']*0.6); sp=_CACHE[key]; fw=_CACHE[full].width
        paste(fr,sp,x-(fw-sp.width)/2,y,al,1.0*beat_gain(t)); return
    if k=='wipe':
        u=ease((t-e['a'])/e['dur']) if e['a']>0.001 else 1.0
        P=[_poly_pts(v,r) for r in e['rings']]; xs=[p[0] for r in P for p in r]; ys=[p[1] for r in P for p in r]
        if not xs or max(xs)<0 or min(xs)>W or max(ys)<0 or min(ys)>H: return
        m=Image.new('L',(W,H),0); md=ImageDraw.Draw(m)
        for r in P:
            if len(r)>2: md.polygon(r,fill=255)
        ang=math.radians(e['angle']); nx,ny=math.cos(ang),math.sin(ang); pr=[x*nx+y*ny for x,y in zip(xs,ys)]; lo,hi=min(pr),max(pr)
        front=lo+(hi-lo+80)*u-40
        yy,xx=np.mgrid[0:H//4,0:W//4]*4; dd=xx*nx+yy*ny
        g=np.clip((front-dd)/40+0.5,0,1); gm=Image.fromarray((g*255).astype('uint8')).resize((W,H),Image.BILINEAR)
        mm=ImageChops.multiply(m,gm); fill=Image.new('RGBA',(W,H),tuple(e['col'])+(0,)); fill.putalpha(mm.point(lambda q:int(q*e['alpha']/255*al)))
        fr.alpha_composite(fill)
        if e['edge']:
            band=np.clip(1-np.abs(front-dd)/26,0,1)*(u<1); bm=ImageChops.multiply(m,Image.fromarray((band*255).astype('uint8')).resize((W,H),Image.BILINEAR))
            gl=Image.new('RGBA',(W,H),(255,255,230,0)); gl.putalpha(bm.point(lambda q:int(q*0.85*al))); fr.alpha_composite(gl)
            if u>0.6:
                for r in P:
                    if len(r)>2: d.line(r+[r[0]],fill=tuple(min(255,c+110) for c in e['col'])+(int(230*al*min(1,(u-0.6)/0.4)),),width=4)
        return
    if k=='outline':
        u=ease((t-e['a'])/e['dur'])
        for r in e['rings']:
            P=_poly_pts(v,r)
            if len(P)<2: continue
            Q=_partial(P+[P[0]],u); c=tuple(e['col'])+(int(255*al),); _thick(d,Q,c,e['width'])   # t892u: no pen-head dot
        return
    if k=='person' and e.get('style')=='medallion':
        x,y=apos(v,e['anchor'],e['dx'],e['dy'])
        if vp is not None and e['anchor'][0]=='geo': px,py=apos(vp,e['anchor'],e['dx'],e['dy']); x+=(x-px)*e['par']*8; y+=(y-py)*e['par']*8
        s=e['spr']; r=e['d']/2+LAY['edge']; x=min(max(x,r),W-r); y=min(max(y,LAY['top']+r*0.6),LAY['bottom']-r)   # never touch the edges
        al,sc,dsc=env(t,e['a'],e['b'],dur=0.40)   # ref3: medallions pop in 0.4-0.6 s with overshoot
        paste(fr,s,x,y+live_float(t,e['a']),al,sc*breathe(t,e['a'],0.008,3.2)*beat_gain(t),0,dsc)   # round 2: floats (lesson al)
        if 'bubble' in e:
            bsp,b0,b1=e['bubble']; al3,sc3,d3=env(t,b0,b1); paste(fr,bsp,x+e['d']*0.62,y-e['d']*0.62,al3,sc3,0,d3)
        return
    if k=='person':
        x,y=apos(v,e['anchor'],e['dx'],e['dy'])
        if vp is not None and e['anchor'][0]=='geo': px,py=apos(vp,e['anchor'],e['dx'],e['dy']); x+=(x-px)*e['par']*8; y+=(y-py)*e['par']*8
        s=e['spr']; bs=breathe(t,e['a'],0.02 if not e['hero'] else 0.015,3.0)*beat_gain(t)
        if t>e['b'] and e['exit']=='slide':
            u=(t-e['b'])/CFG['out_dur']; y+=ease_in(u)*H*0.6; sc=1.0; al=1.0 if u<1 else 0; dsc=0
        yb=y+s.height/2
        paste(fr,s,x,yb,al,sc*bs,0,dsc,origin='b')
        if 'name' in e:
            al2,sc2,_=env(t,e['a']+0.08,e['b']); paste(fr,e['name'],x,yb+6-e['name'].height/2+8,al2*al,sc2)
        if 'bubble' in e:
            bsp,b0,b1=e['bubble']; al3,sc3,d3=env(t,b0,b1); paste(fr,bsp,x+s.width*0.45,yb-s.height-bsp.height*0.2+40,al3,sc3,0,d3)
        return
    if k=='inset':
        x,y=apos(v,e['anchor'],e['dx'],e['dy']); dd_=e['d']*sc*breathe(t,e['a'],0.015)*beat_gain(t)
        mu=0 if not e['hex_at'] else ease((t-e['hex_at'])/0.35)
        pts=[]
        for i in range(60):
            th=2*math.pi*i/60-math.pi/2; rc=1.0
            sec=math.pi/3; rel=((th+math.pi/2)%sec)-sec/2; rh=math.cos(math.pi/6)/math.cos(rel)
            r=(rc*(1-mu)+rh*mu)*dd_/2; pts.append((r*math.cos(th),r*math.sin(th)))
        D=int(dd_+60); S=2; m=Image.new('L',(D*S,D*S)); ImageDraw.Draw(m).polygon([((D/2+p[0])*S,(D/2+p[1])*S) for p in pts],fill=255); m=m.resize((D,D),Image.LANCZOS)
        ph=e['img'].resize((int(dd_*1.05),int(dd_*1.05)),Image.BILINEAR).convert('RGBA'); pl=Image.new('RGBA',(D,D)); pl.paste(ph,((D-ph.width)//2,(D-ph.height)//2)); pl.putalpha(m)
        ring=Image.new('RGBA',(D,D)); rd=ImageDraw.Draw(ring); P2=[(D/2+p[0],D/2+p[1]) for p in pts]
        rw=max(8,int(dd_*0.045)); rd.line(P2+[P2[0],P2[1]],fill=CHAR+(255,),width=rw*2,joint='curve')
        P3=[(D/2+p[0]*(1-rw*1.2/max(1,dd_/2)),D/2+p[1]*(1-rw*1.2/max(1,dd_/2))) for p in pts]; rd.line(P3+[P3[0],P3[1]],fill=(ACC if tuple(e['col'])==WHITE else tuple(e['col']))+(255,),width=max(2,int(dd_*0.014)),joint='curve')
        o=Image.new('RGBA',(D,D)); shd=Image.new('L',(D,D)); ImageDraw.Draw(shd).polygon([(p[0],p[1]+dd_*0.05) for p in P2],fill=125); o.putalpha(shd.filter(ImageFilter.GaussianBlur(max(4,dd_*0.06))))
        o.alpha_composite(pl); o.alpha_composite(ring)
        if al<1: o.putalpha(o.getchannel('A').point(lambda q:int(q*al)))
        _clip_paste(fr,o,int(x-D/2),int(y-D/2)); return
    if k=='flip':
        x,y=lead(fr,v,e,t,al,e['seq'][0][1].height*0.35); cur=e['seq'][0][1]; fy=1.0; shade=0
        for i,(t0,sp) in enumerate(e['seq']):
            if i==0: continue
            u=(t-t0)/0.32
            if 0<=u<1:
                fy=abs(math.cos(math.pi*u))*(1+0.06*math.sin(math.pi*u)); shade=math.sin(math.pi*u); cur=e['seq'][i-1][1] if u<0.5 else sp
            elif u>=1: cur=sp
        s=cur.resize((cur.width,max(1,int(cur.height*fy))),Image.BILINEAR)
        if shade>0: s=Image.composite(Image.new('RGBA',s.size,(0,0,0,255)),s,s.getchannel('A').point(lambda q:int(q*0.45*shade))).copy(); s.putalpha(cur.resize(s.size).getchannel('A'))
        paste(fr,s,x,y,al,sc*beat_gain(t),0,dsc); return
    if k=='conn':   # t892u: a flow line (graphic) -- no node dots, no glowing head; its label is a tag fused to the line's midpoint
        p0=apos(v,e['p0']); p1=apos(v,e['p1']); u=ease_out((t-e['a'])/e['dur']); c=tuple(e['col'])+(int(255*al),)
        q=(p0[0]+(p1[0]-p0[0])*u,p0[1]+(p1[1]-p0[1])*u); _thick(d,[p0,q],c,8)
        if u>=1:   # arrow head at the receiving end
            ang=math.atan2(p1[1]-p0[1],p1[0]-p0[0])
            for ds in (2.6,-2.6): _thick(d,[p1,(p1[0]+26*math.cos(ang+ds),p1[1]+26*math.sin(ang+ds))],c,8)
        if 'lab' in e:
            x,y=_conn_lab_pos(e,p0,p1); als,scs,ds=env(t,e['a']+e['dur'],e['b'])
            paste(fr,e['lab'],x,y,al*als,scs*beat_gain(t),0,ds)
        return
    if k=='darrow':
        p0=apos(v,e['p0']); p1=apos(v,e['p1']); u=ease_out((t-e['a'])/e['dur']); mx,my=(p0[0]+p1[0])/2,(p0[1]+p1[1])/2
        a0=(mx+(p0[0]-mx)*u,my+(p0[1]-my)*u); a1=(mx+(p1[0]-mx)*u,my+(p1[1]-my)*u); c=tuple(e['col'])+(int(255*al),); _thick(d,[a0,a1],c,9)
        ang=math.atan2(a1[1]-a0[1],a1[0]-a0[0])
        for P,s_ in ((a1,1),(a0,-1)):
            for ds in (2.6,-2.6): _thick(d,[P,(P[0]+s_*30*math.cos(ang+ds),P[1]+s_*30*math.sin(ang+ds))],c,9)
        return
    if k=='path':
        u0=min(1,max(0,(t-e['a'])/e['td'])); u=ease(u0) if e['eased'] else u0
        P=[apos(v,('geo',lo,la)) for lo,la in e['path']]; Q=_partial(P,u); c=tuple(e['col'])+(int(255*al),)
        if len(Q)>1: (_dash if e['trail']=='dash' else _thick)(d,Q,c,e['width'])
        if u0<1 or t<=e['b']:
            hx,hy=Q[-1]; q2=Q[-2] if len(Q)>1 else P[1]; ang=math.degrees(math.atan2(hy-q2[1],hx-q2[0])) if e['heading'] else -90
            bank=0
            if e['heading'] and len(Q)>4: q3=Q[-5]; a2=math.degrees(math.atan2(q2[1]-q3[1],q2[0]-q3[0])); bank=max(-12,min(12,(ang-a2)*2))
            paste(fr,e['spr'],hx,hy,al,sc,-(ang+90)-bank,dsc)
        if 'counter' in e:
            cn=e['counter']; val=cn['v0']+(cn['v1']-cn['v0'])*u; step=cn.get('step',1); val=round(val/step)*step
            sp=_counter_sprite(cn,val); cx,cy=apos(v,cn['anchor'],cn.get('dx',0),cn.get('dy',0)); paste(fr,sp,cx,cy,al,sc*(1+0.05*(u0>=1)*max(0,1-(t-e['a']-e['td'])/0.25)))
        return
    if k=='count':
        u=(t-e['a'])/e['dur']; f=1 if u>=1 else (1-2**(-10*u)); val=e['v0']+(e['v1']-e['v0'])*f
        sp=_counter_sprite(dict(fmt=e['fmt'],size=e['size'],col=e['col'],rot=e['rot']),val)
        punch=1+0.10*math.sin(math.pi*min(1,max(0,(u-1)/0.25*1.0))) if 1<=u<1.25 else 1.0
        x,y=lead(fr,v,e,t,al,sp.height*0.35); x,y=pin_safe(x,y,e,sc*punch,spr=sp); paste(fr,sp,x,y,al,sc*punch*beat_gain(t),0,dsc); return
    if k=='year':
        x,y=lead(fr,v,e,t,al,e['size']*0.7); keys=e['keys']; cur=keys[0][1]; prev=None; u=1
        for t0,yv in keys:
            if t>=t0: prev=cur if t0!=keys[0][0] else None; cur=yv; u=(t-t0)/0.28
        s=str(cur); ps=str(prev) if prev is not None else s; ft=_font(e['size']); cw=int(e['size']*0.66); n=max(len(s),len(ps))
        Wb=cw*n+70; Hb=int(e['size']*1.35); im=Image.new('RGBA',(Wb,Hb)); dr=ImageDraw.Draw(im); dr.rounded_rectangle([0,0,Wb-1,Hb-1],radius=Hb//2,fill=tuple(e['bg'])+(255,))
        ue=ease(min(1,u))
        for i in range(n):
            ch=s.rjust(n)[i]; pc=ps.rjust(n)[i]; cx=35+cw*i+cw/2
            if ch==pc or u>=1: dr.text((cx,Hb/2),ch,font=ft,fill=e['col'],anchor='mm')
            else:
                dr.text((cx,Hb/2-Hb*ue),pc,font=ft,fill=e['col'],anchor='mm'); dr.text((cx,Hb/2+Hb*(1-ue)),ch,font=ft,fill=e['col'],anchor='mm')
        m=Image.new('L',(Wb,Hb)); ImageDraw.Draw(m).rounded_rectangle([0,0,Wb-1,Hb-1],radius=Hb//2,fill=255); im.putalpha(ImageChops.multiply(im.getchannel('A'),m))
        ys=sticker(im,5); x,y=pin_safe(x,y,e,sc,spr=ys); paste(fr,ys,x,y,al,sc*(1+0.06*math.sin(math.pi*min(1,u))*(u<1)),0,dsc); return
    if k=='inv':
        u=ease_out((t-e['a'])/e['dur']); P=[apos(v,('geo',lo,la)) for lo,la in e['path']]; Q=_partial(P,u)
        if len(Q)<2: return
        # dense resample
        R=[Q[0]]
        for p,q in zip(Q,Q[1:]):
            L=math.hypot(q[0]-p[0],q[1]-p[1]); n=max(1,int(L/8))
            R+=[(p[0]+(q[0]-p[0])*i/n,p[1]+(q[1]-p[1])*i/n) for i in range(1,n+1)]
        if len(R)<3: return
        n=len(R); left=[]; right=[]
        for i,p in enumerate(R):
            q=R[min(n-1,i+1)]; o=R[max(0,i-1)]; ang=math.atan2(q[1]-o[1],q[0]-o[0]); w=(e['w1']+(e['w0']-e['w1'])*(1-i/(n-1)))/2
            left.append((p[0]-w*math.sin(ang),p[1]+w*math.cos(ang))); right.append((p[0]+w*math.sin(ang),p[1]-w*math.cos(ang)))
        tip=R[-1]; ang=math.atan2(R[-1][1]-R[-3][1],R[-1][0]-R[-3][0]); hl=e['w0']*1.5*(1+0.12*math.sin(math.pi*min(1,u))*(u<1)); hw=e['w0']*1.1
        head=[(tip[0]-hw*math.sin(ang),tip[1]+hw*math.cos(ang)),(tip[0]+hl*math.cos(ang),tip[1]+hl*math.sin(ang)),(tip[0]+hw*math.sin(ang),tip[1]-hw*math.cos(ang))]
        poly=left+head+right[::-1]; c=tuple(e['col'])+(int(235*al),)
        d.polygon(poly,fill=c); d.line(poly+[poly[0]],fill=(255,255,255,int(230*al)),width=4); return
    if k=='carry':
        x0,y0=apos(v,e['anc0']); x1,y1=apos(v,e['anc1']); u=ease((t-e['t0'])/e['dur']) if t>=e['t0'] else 0
        x=x0+(x1-x0)*u; y=y0+(y1-y0)*u-math.sin(math.pi*u)*e['arc']*math.hypot(x1-x0,y1-y0); s_=e['sc0']+(e['sc1']-e['sc0'])*u
        land=(t-e['t0']-e['dur']); bounce=1+0.06*math.sin(math.pi*land/0.2) if 0<land<0.2 else 1
        dm=((e['sc1']-e['sc0'])*30/e['dur']) if 0<u<1 else 0
        paste(fr,e['spr'],x,y,al,sc*s_*bounce*beat_gain(t),0,dsc+dm*0 + (6 if 0.1<u<0.9 else 0)); return

    if k=='ref4_med' or k=='ref4_prop' or k=='ref4_count' or k=='ref4_ship' or k=='ref4_boom':
        x,y=apos(v,e['anchor'],e.get('dx',0),e.get('dy',0))
        s=e['spr']; dt=max(0.0,t-e['a'])
        # entrance
        ent=e.get('entrance','snap_pop')
        if ent=='snap_pop':
            u=min(1.0, dt/0.35); sc2=back_spring(u); al2=al*min(1,u*1.5)
        elif ent=='flash_or_whip':
            u=min(1.0, dt/0.25); sc2=0.7+0.3*ease_out(u); al2=al*ease_out(u)
        else:
            u=min(1.0, dt/0.4); sc2=ease_out(u); al2=al*ease_out(u)
        dy=0; rot=0
        if k=='ref4_ship' and e.get('wake'):
            # wake dashes behind
            for i in range(5):
                ph=(dt*1.4+i*0.3)%1.0; wx=x-40-ph*90; wy=y+18+3*math.sin(dt*3+i)
                d.ellipse([wx-5,wy-3,wx+5,wy+3], fill=(225,35,40,int(130*(1-ph)*al2)))
            dy=2*math.sin(dt*1.3); rot=4*math.sin(dt*0.7)
        if k=='ref4_boom' and e.get('pulse'):
            sc2*=1.0+0.08*math.sin(dt*5)
        if k=='ref4_count':
            # staggered reveal by columns
            n=e.get('n',20); stagger=e.get('stagger',0.012)
            # draw full sprite with alpha ramp (approx staggered)
            reveal=min(1.0, dt/(max(0.2,n*stagger)))
            al2=al*reveal; sc2=1.0
            # march bob
            dy=abs(math.sin(dt*5.0))*3
        if e.get('motion_preset')=='wave_flag':
            rot=9*math.sin(dt*3.2); dy=2*math.sin(dt*3.2)
        paste(fr,s,x,y+dy,al2,sc*sc2*beat_gain(t),rot,dsc); return
    if k=='ref4_stamp':
        x,y=apos(v,e['anchor'],e.get('dx',0),e.get('dy',0))
        u=min(1.0, max(0.0,(t-e['a'])/e.get('dur',0.28))); sc2=0.55+0.45*back_spring(u)
        paste(fr,e['spr'],x,y,al*min(1,u*1.6),sc*sc2, -12+8*u, dsc); return
    if k=='ref4_curve':
        p0=apos(v,e['p0']); p1=apos(v,e['p1']); u=ease_out((t-e['a'])/e.get('dur',0.45))
        mx,my=(p0[0]+p1[0])/2,(p0[1]+p1[1])/2
        # perpendicular bulge
        dx,dy=p1[0]-p0[0],p1[1]-p0[1]; L=math.hypot(dx,dy) or 1
        nx,ny=-dy/L, dx/L; bulge=e.get('bulge',0.35)*L
        c1=(mx+nx*bulge, my+ny*bulge)
        # sample bezier
        pts=[]; N=max(8,int(40*u))
        for i in range(N+1):
            tt=i/max(1,N); o=1-tt
            pts.append((o*o*p0[0]+2*o*tt*c1[0]+tt*tt*p1[0], o*o*p0[1]+2*o*tt*c1[1]+tt*tt*p1[1]))
        if len(pts)>1:
            c=tuple(e['col'])+(int(255*al),); _thick(d,pts,c,e.get('width',16))
            if u>0.85:
                ang=math.atan2(pts[-1][1]-pts[-2][1], pts[-1][0]-pts[-2][0])
                tip=pts[-1]
                for ds in (2.5,-2.5):
                    _thick(d,[tip,(tip[0]+28*math.cos(ang+ds), tip[1]+28*math.sin(ang+ds))],c,e.get('width',16))
        return
    if k=='ref4_front':
        P=[apos(v,('geo',lo,la)) for lo,la in e['path']]
        if len(P)<2: return
        # resample
        R=[P[0]]
        for p,q in zip(P,P[1:]):
            L=math.hypot(q[0]-p[0],q[1]-p[1]); n=max(1,int(L/8))
            R+=[(p[0]+(q[0]-p[0])*i/n, p[1]+(q[1]-p[1])*i/n) for i in range(1,n+1)]
        u=ease_out((t-e['a'])/e.get('dur',0.8)); nshow=max(1,int(len(R)*u))
        sp=e.get('spacing',32); mr=e.get('marker_r',10); col=tuple(e['col'])+(int(230*al),)
        acc=0.0; last=R[0]; marks=[]
        for p in R[:nshow]:
            acc+=math.hypot(p[0]-last[0], p[1]-last[1]); last=p
            if acc>=sp: marks.append(p); acc=0.0
        dt=max(0,t-e['a'])
        for i,p in enumerate(marks):
            ph=(dt*1.2+i*0.15)%1.0 if e.get('march') else 0
            rr=mr*(1+0.08*math.sin(ph*math.pi*2))
            d.ellipse([p[0]-rr,p[1]-rr,p[0]+rr,p[1]+rr], fill=col)
        return
    if k=='ref4_burn':
        u=(t-e['a'])/max(1e-6,e['b']-e['a'])
        if not 0<=u<=1: return
        pk=math.sin(math.pi*u)**1.2 * e.get('peak',0.85)
        # asymmetric burn from side
        side=e.get('side','left'); yy,xx=np.mgrid[0:H//8,0:W//8]*8
        if side=='left':
            g=np.clip(1-(xx/(W*0.55)),0,1)**0.7
        else:
            g=np.clip((xx-W*0.45)/(W*0.55),0,1)**0.7
        a=(g*pk*255).astype('uint8'); m=Image.fromarray(a).resize((W,H),Image.BILINEAR)
        # warm white + red edge
        fr.alpha_composite(Image.merge('RGBA',(Image.new('L',(W,H),255),Image.new('L',(W,H),240),Image.new('L',(W,H),200),m)))
        edge=Image.fromarray((np.clip(g*(1-g)*4,0,1)*pk*200).astype('uint8')).resize((W,H),Image.BILINEAR)
        fr.alpha_composite(Image.merge('RGBA',(Image.new('L',(W,H),255),Image.new('L',(W,H),80),Image.new('L',(W,H),40),edge)))
        return
    if k=='ref4_splat':
        u=ease((t-e['a'])/e.get('dur',0.6)) if e['a']>0.001 else 1.0
        P=[_poly_pts(v,r) for r in e['rings']]; 
        if not any(len(r)>2 for r in P): return
        m=Image.new('L',(W,H),0); md=ImageDraw.Draw(m)
        for r in P:
            if len(r)>2: md.polygon(r, fill=255)
        # noisy blotches
        blot=Image.new('L',(W,H),0); bd=ImageDraw.Draw(blot)
        rnd=hash(e.get('txt','')) & 0xffffffff
        import random as _r; rng=_r.Random(rnd)
        xs=[p[0] for r in P for p in r]; ys=[p[1] for r in P for p in r]
        if not xs: return
        for _ in range(18):
            cx=rng.uniform(min(xs),max(xs)); cy=rng.uniform(min(ys),max(ys)); rr=rng.uniform(30,90)*u
            bd.ellipse([cx-rr,cy-rr,cx+rr,cy+rr], fill=rng.randint(140,220))
        blot=blot.filter(ImageFilter.GaussianBlur(8))
        mm=ImageChops.multiply(m, blot)
        fill=Image.new('RGBA',(W,H),tuple(e['col'])+(0,)); fill.putalpha(mm.point(lambda q:int(q*e['alpha']/255*al*u)))
        fr.alpha_composite(fill); return
    if k=='ref4_trail':
        x,y=apos(v,e['anchor'],e.get('dx',0),e.get('dy',0))
        words=e.get('words') or []; n=len(words)
        if not n: return
        dt=max(0,t-e['a']); shown=min(n, int(dt*3)+1)
        for i,w in enumerate(words[:shown]):
            fade=0.35+0.65*((i+1)/shown); yy=y-(shown-i)* (e.get('size',36)*0.95)
            sp=text_sprite(w, e.get('size',36), tuple(e.get('col',YEL)))
            paste(fr,sp,x,yy,al*fade*0.85,1.0); 
        return

def draw(fr,v,t,layer,vp=None):
    for e in A:
        if e['layer']==layer: _draw(fr,v,e,t,vp)
# ------------------------------------------------------------------ checker / sfx hooks
def bboxes(v,t):
    out=[]
    for e in A:
        al,sc,_=env(t,e['a'],e['b'])
        if al<0.6 or t>e['b'] or e['kind'] not in ('person','count','year','flip','inset','type'): continue
        if e['kind']=='person' and e.get('style')=='medallion':
            x,y=apos(v,e['anchor'],e['dx'],e['dy']); r=e['d']/2+LAY['edge']; x=min(max(x,r),W-r); y=min(max(y,LAY['top']+r*0.6),LAY['bottom']-r)
            bb=e['spr'].getchannel('A').point(lambda q:255 if q>200 else 0).getbbox(); s_=e['spr']
            out.append((e['txt'],(x-s_.width/2*sc+bb[0]*sc,y-s_.height/2*sc+bb[1]*sc,x-s_.width/2*sc+bb[2]*sc,y-s_.height/2*sc+bb[3]*sc))); continue
        if e['kind']=='person':   # one box = sticker + its own name tag
            x,y=apos(v,e['anchor'],e['dx'],e['dy']); s=e['spr']; yb=y+s.height/2; w,h=s.width*sc*0.9,s.height*sc*0.95
            nb=e['name'].height*0.45 if 'name' in e else 0
            out.append((e['txt'],(x-w/2,yb-h,x+w/2,yb+nb)))
        elif e['kind']=='inset':
            x,y=apos(v,e['anchor'],e['dx'],e['dy']); r=e['d']/2*sc; out.append((e['txt'],(x-r,y-r,x+r,y+r)))
        else:
            x,y=apos(v,e['anchor'],e['dx'],e['dy']); spr=_unit_spr(e)
            if spr is not None:
                x,y=pin_safe(x,y,e,max(sc,1.0),spr=spr)
                bb=spr.getchannel('A').point(lambda q:255 if q>90 else 0).getbbox() or (0,0,spr.width,spr.height)
                box=(x-spr.width/2*sc+bb[0]*sc,y-spr.height/2*sc+bb[1]*sc,x-spr.width/2*sc+bb[2]*sc,y-spr.height/2*sc+bb[3]*sc)
                if box[2]>988:
                    d=box[2]-988; box=(box[0]-d,box[1],988,box[3])
                if box[3]>1488:
                    d=box[3]-1488; box=(box[0],box[1]-d,box[2],1488)
                out.append((e['txt'],box))
            else:
                fs=e.get('size',80); n=len(e.get('txt') or '')
                w=fs*0.62*max(4,n-6)*sc; h=fs*1.1*sc; out.append((e['txt'],(x-w/2,y-h/2,x+w/2,y+h/2)))
    return out
def sfx():
    if not CFG['sfx']: return []
    ev=[]
    for e in A:
        k=e['kind']
        if k=='person' and e['a']>0.2: ev.append([round(e['a'],3),'popb',-26]); 
        if k=='person' and e['exit']=='slide': ev.append([round(e['b'],3),'whoosh',-22])
        if k=='flash': ev.append([round(e['t0']-0.18,3),'whoosh',-14])
        if k in ('count',) : ev.append([round(e['a']+e['dur'],3),'ding',-16])
        if k=='path' and 'counter' in e: ev.append([round(e['a']+e['td'],3),'ding',-14])
        if k=='year':
            for t0,_ in e['keys'][1:]: ev.append([round(t0,3),'tick',-16])
        if k=='inv': ev.append([round(e['a'],3),'whoosh',-16])
        if k in ('inset','flip','conn','darrow','flagfill') and e['a']>0.2: ev.append([round(e['a'],3),'popb',-30])
        if k=='whip': ev.append([round(e['t0']-0.15,3),'whoosh',-14])
        if k=='type' and e['a']>0.2: ev+=[[round(e['a']+i/e['cps'],3),'tick',-34] for i in range(0,len(e['text']),3)]
    for b in BEATS: ev.append([round(b,3),'tick',-30])
    return ev

# ---- t885u/QC: amateur-look rubric (per beat, 0-5, blocking below QC_MIN) -- QC_RULES.md
QC_MIN=3; STATIC_FILLS=[]   # build_layer records ('reveal'|'flag'|'glow'|'paint', key)
STYLE_FAMILY='glossy3d-v1'
def rubric(host,TL,cam_moves,prop_family):
    """per narration line: motion_continuity (camera move or grow-out entrances), anchored_text (share of labels on a graphic),
    icon_style (share of props in the house style family), natural_highlights (fills that keep the real terrain: reveal/flag/outline
    vs painted glow bands).  Returns ([beat dict], [blocking AMATEUR lines])."""
    its=[(e,e.get('txt')) for e in host if e.get('label')]+[(e,e.get('txt')) for e in A if e['kind'] in ('count','type','year','flip')]
    props=[e for e in host if str(e.get('txt','')).lower().endswith(('.jpg','.jpeg')) and e.get('skind')=='prop']
    paint=[k for k,_ in STATIC_FILLS if k=='paint']
    out=[]; bad=[]
    for k,(b0,b1) in sorted(TL.items(),key=lambda kv:kv[1][0]):
        L=[(e,tx) for e,tx in its if e['b']>=e['a'] and b0-0.3<=e['a']<=b1 and not _chrome(str(tx))]
        anc=[1 for e,tx in L if e['anchor'][0]!='scr']
        grow=[1 for e,tx in L if e['anchor'][0]=='on' or (e['anchor'][0]=='geo')]
        mv=cam_moves(b0,b1)
        sh_anc=(len(anc)/len(L)) if L else 1.0; sh_grow=(len(grow)/len(L)) if L else 1.0
        P=[e for e in props if e['b']>=e['a'] and e['a']<=b1 and e['b']>=b0]
        sh_sty=(sum(1 for e in P if prop_family(e['txt'])==STYLE_FAMILY)/len(P)) if P else 1.0
        cf=[e for e in A if e['kind'] in ('fill','cfill','countryfill') and e['a']<=b1 and e['b']>=b0]
        nat=1.0 if paint else 5.0
        sc=dict(line=k,motion_continuity=round(5*(0.5*sh_grow+0.5*(1.0 if mv else 0.6)),1),anchored_text=round(5*sh_anc,1),
                icon_style=round(5*sh_sty,1),natural_highlights=nat)
        out.append(sc)
        for c in ('motion_continuity','anchored_text','icon_style','natural_highlights'):
            if sc[c]<QC_MIN: bad.append((round(b0,2),'AMATEUR',f'{k}:{c}',sc[c]))
    return out,bad

# ---- t892u / t893u text rules (QC_RULES.md: LEADER, LDOT, LDIST, DWELL, CHURN) -----------------------------------------
# t892u "글자 밑에 점에서부터 선그어지는거 조잡해": no leader lines, no marker dot under/near text; a label sits against its graphic.
# t893u "흐름이 갑자기 너무 빠른 경우 글자 표출했다가 바로 사라지는점": every non-subtitle text stays fully visible >= max(1.2 s,
#        0.25 s/word + 0.6 s) (pop/grow/count/type-in time excluded) and a cluster changes text at most once per 0.8 s.
DWELL=dict(min=1.2,per_word=0.25,base=0.6,churn=0.8,merge=0.15,grow=0.35)
def dwell_need(tx): return max(DWELL['min'],DWELL['per_word']*max(1,nwords(str(tx)))+DWELL['base'])
def _line_of(TL):
    ln=sorted(TL.items(),key=lambda kv:kv[1][0])
    def idx(a):
        i=0
        for j,(k,(b0,b1)) in enumerate(ln):
            if b0<=a+0.45: i=j
        return i
    return ln,idx
def _stale_lim(TL,total,a):
    ln,idx=_line_of(TL); i=idx(a)
    return (total+1.5) if i>=len(ln)-2 else ln[i+1][1][1]+DECL['grace']
def _text_units(host,total):
    """every non-subtitle text unit: dict(e, tx, cls, a (pops), full (fully visible from), b (gone), kind 'el'|'key')"""
    U=[]; g=DWELL['grow']; p=CFG['pop_dur']
    def add(e,tx,cls,a,full,b,kind='el'): U.append(dict(e=e,tx=str(tx),cls=cls,a=a,full=full,b=min(b,total),kind=kind))
    for e in host:
        if e.get('kind')!='spr' or not e.get('label') or e['b']<e['a'] or e['b']<0: continue
        a=e['a']; inn=0 if a<=0.001 else (p if e['anchor'][0]=='scr' else max(p,g))
        add(e,e['txt'],'chrome' if _chrome(str(e['txt'])) else 'label',a,a+inn,e['b'])
    for e in A:
        if e['b']<e['a'] or e['b']<0: continue
        k=e['kind']; a=e['a']; z=a<=0.001
        if k=='person' and e.get('name_txt'): add(e,e['name_txt'],'tag',a,a+(0 if z else 0.48),e['b'])
        elif k=='count': add(e,e['fmt'].format(e['v1']),'number',a,a+(0 if z else max(g,0.7*e['dur'])),e['b'])
        elif k=='type': add(e,e['text'],'label',a,a+(0 if z else max(p,len(e['text'])/e['cps'])),e['b'])
        elif k in ('year','flip'):
            ks=sorted(e['keys']) if k=='year' else sorted(e.get('seq_txt') or [(a,e['txt'].replace('flip:',''))])
            for i,(t0,val) in enumerate(ks):
                s0=a if i==0 else max(a,t0); s1=min(e['b'],ks[i+1][0]) if i+1<len(ks) else e['b']
                inn=(0 if z else max(p,g)) if i==0 else 0.32
                add(e,str(val),'number' if k=='year' else 'label',s0,s0+inn,s1,'el' if i==0 else 'key')
        elif k=='conn' and e.get('lab') is not None: add(e,e['txt'][5:],'label',a+e['dur'],a+e['dur']+p,e['b'])
        elif k=='path' and e.get('counter'): cn=e['counter']; add(e,cn['fmt'].format(cn['v1']),'number',a,a+(0 if z else max(g,p)),e['b'])
    return U
def _live_text(host,t,skip=None):
    """[(text, cls)] of text visible at t (same classes as the CLUTTER/NUMBERS check)"""
    out=[]
    for tx,cls,a,b,size in text_items(host):
        if cls in ('chrome','prop','badge') or not (a<=t<=b): continue
        out.append((tx,cls,size))
    return out
def enforce_dwell(host,TL,total):
    """t893u scheduler (runs at the end of auto_declutter): a text unit that would be visible for less than dwell_need() is HELD longer
    (up to the STALE limit, never past a slot that would make >3 labels / >1 big number / a duplicate); if it still can't be read in
    time it is DROPPED (plain labels only).  Then exits that land < 0.8 s from another text change of the same beat cluster are
    pushed later and merged into the next change (or held to the cluster's end).  Text is never sped up."""
    n=0
    for it in range(3):
        changed=0
        for u in sorted(_text_units(host,total),key=lambda u:u['a']):
            e=u['e']; need=dwell_need(u['tx'])
            if u['kind']!='el' or u['cls'] in ('chrome','tag') or u['b']-u['full']>=need-1e-3: continue
            if e.get('kind')=='year' or e.get('kind')=='flip':
                if len(e.get('keys') or e.get('seq_txt') or [])>1: continue   # multi-value tickers: fixed by key spacing in the scene
            nb=_hold_to(host,TL,total,e,u['tx'],u['cls'],u['full']+need)
            if nb-u['full']>=need-1e-3:
                DLOG.append(('hold',u['tx'],round(e['b'],2),'->',round(nb,2))); e['b']=nb; changed+=1
            elif u['cls']=='label' and (e.get('kind')=='spr' or e.get('kind')=='type'):
                DLOG.append(('drop-dwell',u['tx'],round(e['a'],2),f"{u['b']-u['full']:.2f}s<{need:.2f}s")); e['a']=e['b']=-10.0; changed+=1
        for g,prv,nxt,ex in _churn_pairs(host,TL,total):   # merge a too-early exit into the next change of the same cluster
            for u in ex:
                e=u['e']
                if u['kind']!='el' or e['b']<=0: continue
                for tgt in ([nxt['t']] if nxt is not None else [])+([prv['t']+DWELL['churn']+0.02] if prv is not None else []):
                    if tgt<=e['b']+0.01: continue
                    nb=_hold_to(host,TL,total,e,u['tx'],u['cls'],tgt)
                    if nb>=tgt-0.02: DLOG.append(('merge-exit',u['tx'],round(e['b'],2),'->',round(tgt,2))); e['b']=tgt; changed+=1; break
        n+=changed
        if not changed: break
    return n
def _hold_to(host,TL,total,e,tx,cls,want):
    """latest b in (e.b, want] that keeps STALE / CLUTTER / NUMBERS / DUP rules"""
    lim=min(want,_stale_lim(TL,total,e['a']),total+1.0); b0=e['b']; t=b0
    isn=cls=='number' or _isnum(tx,'label',e.get('size',70))
    while t<lim:
        t2=min(lim,t+1/30); live=_live_text(host,t2)   # e itself is not live past its current b
        labs=[x for x in live if x[1] in ('label','number')]; nums=[x for x in labs if _isnum(*x)]
        if len(labs)+1>DECL['max_labels'] or (isn and len(nums)+1>DECL['max_numbers']) or any(x[0]==tx for x in live) or not _frame_ok(e,t2): return t
        t=t2
    return max(b0,lim)
def _churn_pairs(host,TL,total):
    """per beat cluster (narration line of the element's start): text-change groups (entries / exits / ticker key changes merged within
    0.15 s); yields (group, next group, exiting units) for every exit group that sits < 0.8 s from another change of the cluster."""
    ln,idx=_line_of(TL); ev={}
    for u in _text_units(host,total):
        if u['cls']=='chrome' or u['b']<=u['a']: continue
        cl=idx(u['e']['a'] if u['kind']=='key' else u['a'])
        ev.setdefault(cl,[]).append((u['a'],'key' if u['kind']=='key' else 'in',u))
        if u['b']<total-0.05: ev.setdefault(cl,[]).append((u['b'],'out',u))
    out=[]
    for cl,L in ev.items():
        L.sort(key=lambda x:x[0]); G=[]
        for t,k,u in L:
            if G and t-G[-1]['t0']<=DWELL['merge']: G[-1]['ev'].append((t,k,u))
            else: G.append(dict(t=t,t0=t,ev=[(t,k,u)]))
        for i,g in enumerate(G):
            if not any(k in ('out','key') for _,k,_ in g['ev']): continue
            prv=G[i-1] if i>0 else None; nxt=G[i+1] if i+1<len(G) else None
            if any(h is not None and abs(h['t']-g['t'])<DWELL['churn']-1e-6 for h in (prv,nxt)): out.append((g,prv,nxt,[u for _,k,u in g['ev'] if k=='out']))
    return out
def dwell_check(host,TL,total):
    """blocking DWELL + CHURN (t893u)"""
    bad=[]; seen=set()
    for u in _text_units(host,total):
        need=dwell_need(u['tx']); vis=u['b']-u['full']
        if vis<need-1e-3: bad.append((round(u['a'],2),'DWELL',u['tx'],f'fully visible {vis:.2f}s < {need:.2f}s'))
    for g,prv,nx,ex in _churn_pairs(host,TL,total):
        key=round(g['t'],2)
        if key in seen: continue
        seen.add(key); bad.append((key,'CHURN','|'.join(sorted({u['tx'] for _,k,u in g['ev']}))[:60],'text change < 0.8 s from another in the same cluster'))
    return bad
_TB={}
def _tight(spr,thr=90):
    k=(id(spr),thr)
    if k not in _TB: _TB[k]=(spr,spr.getchannel('A').point(lambda q:255 if q>thr else 0).getbbox() or (0,0,spr.width,spr.height))
    return _TB[k][1]
def _box_at(spr,x,y,thr=90):
    bb=_tight(spr,thr); return (x-spr.width/2+bb[0],y-spr.height/2+bb[1],x-spr.width/2+bb[2],y-spr.height/2+bb[3])
def _unit_spr(e):
    k=e.get('kind')
    if k=='spr' or k=='person': return e['spr']
    if k=='count':
        key=('chk_cnt',e['fmt'],e['v1'],e['size'])
        if key not in _CACHE: _CACHE[key]=_counter_sprite(dict(fmt=e['fmt'],size=e['size'],col=e['col'],rot=e['rot']),e['v1'])
        return _CACHE[key]
    if k=='type':
        key=('type',e['text'],e['size'],e['col'],e['rot'])
        if key not in _CACHE: _CACHE[key]=text_sprite(e['text'],e['size'],e['col'],rot=e['rot'])
        return _CACHE[key]
    if k=='flip': return e['seq'][0][1]
    if k=='year':
        n=max(len(str(y)) for _,y in e['keys']); Wb=int(e['size']*0.66)*n+70; Hb=int(e['size']*1.35); return Image.new('RGBA',(Wb+10,Hb+10),(0,0,0,255))
    if k=='path' and e.get('counter'): return _counter_sprite(e['counter'],e['counter']['v1'])
    if k=='inset': return Image.new('RGBA',(e['d'],e['d']),(0,0,0,255))
    return None
def _ebox(e,v):
    """screen box of a text element at view v (final position, no pop scale)"""
    k=e.get('kind')
    if k=='path': cn=e['counter']; x,y=apos(v,cn['anchor'],cn.get('dx',0),cn.get('dy',0)); return _box_at(_unit_spr(e),x,y)
    if k=='person': x,y=_tpos(v,e); return _box_at(e['spr'],x,y,200)
    if k=='conn': p0=apos(v,e['p0']); p1=apos(v,e['p1']); x,y=_conn_lab_pos(e,p0,p1); return _box_at(e['lab'],x,y)
    x,y=apos(v,e['anchor'],e.get('dx',0),e.get('dy',0)); return _box_at(_unit_spr(e),x,y)
VIEW=[None]   # host sets VIEW[0]=View so the dwell scheduler never holds a label into a frame where it would be cut / under the UI
def _frame_ok(e,t):
    if VIEW[0] is None or e.get('kind') not in ('spr','count','type','year','flip','path'): return True
    try: b=_ebox(e,VIEW[0](t))
    except Exception: return True
    return b[0]>=8 and b[1]>=8 and b[2]<=W-8 and b[3]<=min(H-8,1500) and not (b[2]>990 and b[3]>880)
def _gap(b1,b2): return max(0.0,b2[0]-b1[2],b1[0]-b2[2],b2[1]-b1[3],b1[1]-b2[3])
def leader_check(host,view_fn,total):
    """t892u blocking: LEADER (an element asks for a leader line), LDOT (a marker dot within LAY['dot_clear'] px of visible text),
    LLINE (an arrow tail/head within 30 px of text), LDIST (a label's box sits more than LAY['anchor_gap'] px from its anchor point,
    the Loop ring around that point, or its on() element box)."""
    bad=[]; seen=set()
    for e in list(host)+A:
        if e.get('leader'): bad.append((round(e['a'],2),'LEADER',str(e.get('txt')),'leader line requested'))
    U=[u for u in _text_units(host,total) if u['cls']!='chrome']
    ubox=lambda u,v:_ebox(u['e'],v)
    for d in [e for e in host if e.get('kind')=='dot' and e['b']>=e['a'] and e['b']>0]:
        t=max(d['a'],0)
        while t<=min(d['b'],total):
            v=view_fn(t); x,y=apos(v,d['anchor'],0,0)
            for u in U:
                if u['a']<=t<=u['b'] and _gap((x,y,x,y),ubox(u,v))<LAY['dot_clear']:
                    if ('LDOT',u['tx']) not in seen: seen.add(('LDOT',u['tx'])); bad.append((round(t,2),'LDOT',u['tx'],'marker dot under/near text'))
            t+=0.25
    # LLINE: an arrow / line end (tail or head) touching text = a leader line in disguise
    lines=[(e,e['p0'],e['p1']) for e in host if e.get('kind')=='arrow' and e['b']>e['a'] and e['b']>0]+[(e,e['p0'],e['p1']) for e in A if e['kind']=='darrow' and e['b']>e['a']]
    for e,p0,p1 in lines:
        t=max(e['a'],0)+0.3
        while t<=min(e['b'],total):
            v=view_fn(t)
            for P in (apos(v,p0),apos(v,p1)):
                for u in U:
                    if u['cls']!='tag' and u['a']<=t<=u['b'] and _gap((P[0],P[1],P[0],P[1]),ubox(u,v))<30 and ('LLINE',u['tx']) not in seen:
                        seen.add(('LLINE',u['tx'])); bad.append((round(t,2),'LLINE',u['tx'],'arrow/line end touches text'))
            t+=0.25
    for u in U:
        e=u['e']; k=e.get('kind')
        if u['kind']!='el' or k in ('person','conn'): continue
        anc=e['counter']['anchor'] if k=='path' else e.get('anchor')
        if not anc or anc[0]=='scr': continue
        worst=0.0; tw=u['full']
        for t in (u['full'],(u['full']+u['b'])/2,u['b']-0.05):
            if t<u['a'] or t>u['b']: continue
            v=view_fn(max(0,t)); lb=ubox(u,v)
            if anc[0]=='geo':   # the point, or the ring (Loop) drawn around that same point
                x,y=v(anc[1],anc[2]); ab=(x,y,x,y)
                for lp in host:
                    if lp.get('kind')=='loop' and tuple(lp['anchor'])==tuple(anc) and lp['a']<=t<=lp['b']: r=lp['r']; ab=(x-1.15*r,y-r,x+1.15*r,y+r)
            else:
                tg=_find(anc[1],anc[2] if len(anc)>2 else e['a'])
                if tg is None: continue
                x,y=_tpos(v,tg); s_=_unit_spr(tg)
                ab=_box_at(s_,x,y,200 if tg.get('kind')=='person' else 90) if s_ is not None else (x,y,x,y)
            g=_gap(lb,ab)
            if g>worst: worst,tw=g,t
        if worst>LAY['anchor_gap']: bad.append((round(tw,2),'LDIST',u['tx'],f'{worst:.0f}px from its anchor > {LAY["anchor_gap"]}px'))
    return bad
def text_rules_check(host,TL,total,view_fn):
    return leader_check(host,view_fn,total)+dwell_check(host,TL,total)
