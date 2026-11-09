"""GGT auto camera director + layout resolver (t916u; unified spec GGT_UNIFIED_SPEC.md C1-C11).

Scenes declare BEATS (elements on spoken words) and ANCHORS only.  Every camera key is derived here:
  1. framing: per narration line, frame the geo anchors of the elements that enter on that line (optionally a declared
     Focus(line, anchor, km=extent) = what the beat is about); a later entrance that does not fit the frame gets a
     follow move that settles before it pops ("labels after the move settles").
  2. hook: L01 flies in from a 1.7x wider view onto the hero framing (frame 0 == cover after COVER_T).
  3. auto-glide planner: every hold longer than the GGT bar (hold_no_entrance_max_s) gets a mid-glide on a spoken noun
     (words.json), aimed part-way toward the next destination (or a push/pull when there is none); glides 0.55-1.85 s.
     Holds never zoom (lesson ah); drift is applied afterwards by the engine.
  4. resolver: run the episode's own check(), nudge glide targets / zoom / glide length / label offsets for the
     camera-solvable rules (WIDE_CLIP, CUT, EDGE, UI, CAPGAP, ANCHOR, OVERLAP, SPACING, GLIDE, SPEED, HOLD_EMPTY) and
     re-check until 0 blocking; otherwise it fails loudly with a blocking SOLVER issue.
Blocking HAND_CAM: a scene that adds camera keys itself (CAM non-empty before solve()).
"""
import math, json, os, sys, io, hashlib, contextlib
STOP=set('the a an and or of to in on at for from by with as is are was were be been it its this that these those there their they he she his her we our you your not no but so than then into over under about just very more most less only also still what why how who which when where did does do have has had would could should can will one two'.split())
CFG=dict(safe=(150,250,930,1160),pad=50,fill=0.85,ctx_k=6.0,hd_min=0.35,hd_max=70.0,hero_k=1.7,hero_settle=1.0,settle=0.50,dur_min=0.75,dur_max=1.85,
         glide_min=0.55,glide_max=2.10,mid_dur=1.35,mid_frac=0.35,mid_zoom=0.18,hold_margin=0.45,skip_zoom=0.08,skip_pan=0.06,max_iter=12)
SOLVABLE=('WIDE_CLIP','CUT','EDGE','UI','CAPGAP','ANCHOR','OVERLAP','SPACING','GLIDE','SPEED','HOLD_EMPTY','LDIST','LLINE','ZONES','CHURN')
FOCUS={}   # line -> list of (anchor, km)

# ---- REF4 camera behaviours (t938u) — script beats call these; no per-episode tuning ----
# Measured on coggnize_japan1945 (h264): moving_frac=0.87, cam_moves/10s=4.43, pan_follow/min=15.5,
# glide_dur_med=1.67, settle_delay_ms≈500, dive_zoom_through=1, zoom_push/pull present, hard_cut rare.
CAM_REF4=dict(moving_frac_min=0.70, cam_moves_per_10s_min=3.0, pan_follow_per_min_min=8.0,
              settle_s=0.50, glide_dur_med=1.67, dive_zoom_factor=2.4, tilt_deg=7.0,
              react_window=0.35, pan_cap_h_s=0.35, zoom_cap_pct_s=40.0)

def DiveZoom(line, anchor, km=None, factor=None):
    """Declare a dive-into-city beat: Focus with tighter km so the planner pushes in (ref4 Nagasaki dive)."""
    factor=factor or CAM_REF4['dive_zoom_factor']
    # tighter focus → director keys a zoom push-in
    Focus(line, anchor, km=(km/factor if km else None))
    FOCUS.setdefault('_dive',[]).append(line)
    return line

def CamTilt(line, deg=None):
    """Mark a beat for bearing tilt during its glide (ref4 tilted map rotations). Applied in build()."""
    deg=CAM_REF4['tilt_deg'] if deg is None else deg
    FOCUS.setdefault('_tilt',[]).append((line, deg))
    return line

def GraphicChain(steps):
    """Declare ordered graphic entrances that must chain (each starts after previous settle_delay).
    steps: list of element dicts or callables already added to A/EL with .get('a').
    Adjusts 'a' so gaps ≈ CAM_REF4['settle_s'] (ref4 graphic chaining)."""
    settle=CAM_REF4['settle_s']; prev_b=None
    for e in steps:
        if e is None: continue
        if prev_b is not None:
            # ensure entrance after settle
            if e.get('a',0) < prev_b + settle*0.5:
                dur=e.get('b',e['a'])-e['a']
                e['a']=round(prev_b+settle*0.55, 3)
                if 'b' in e: e['b']=round(e['a']+max(0.2,dur),3)
        prev_b=e.get('b', e.get('a',0)+0.4)
    return steps

def Focus(line,anchor,km=None):
    """declare what a beat is about (an anchor + optional real-world extent in km) -- an anchor, not a camera key"""
    FOCUS.setdefault(line,[]).append((anchor,km))
def _pts(e,ext=True):
    """geo points of an element (anchors, arrow ends, rings bbox, paths); ext=False: anchor points only (context)"""
    out=[]
    def geo(v): return isinstance(v,tuple) and len(v)==3 and v[0]=='geo'
    for k,v in e.items():
        if k in ('spr','img','frames'): continue
        if geo(v) and isinstance(v[1],(int,float)) and isinstance(v[2],(int,float)): out.append((float(v[1]),float(v[2])))
        elif k in ('lo',) and 'la' in e: out.append((e['lo'],e['la']))
        elif ext and isinstance(v,(list,tuple)) and v and k in ('rings','rs','path','pts'):
            flat=[]
            def walk(x,d=0):
                if d>3: return
                if isinstance(x,(list,tuple)) and len(x)==2 and all(isinstance(q,(int,float)) for q in x): flat.append((float(x[0]),float(x[1])))
                elif isinstance(x,(list,tuple)):
                    for y in x[:4000]: walk(y,d+1)
                elif geo(x): flat.append((x[1],x[2]))
            walk(v)
            if flat:
                los=[p[0] for p in flat]; las=[p[1] for p in flat]
                if max(los)-min(los)<40 and max(las)-min(las)<30:   # outlines/fills: ~80 % of the bbox must be in frame
                    cl,ca=(max(los)+min(los))/2,(max(las)+min(las))/2; f=0.8
                    out+= [(cl+(min(los)-cl)*f,ca+(min(las)-ca)*f),(cl+(max(los)-cl)*f,ca+(max(las)-ca)*f)]
    an=e.get('anchor')
    if ext and isinstance(e.get('rk'),(list,tuple)) and isinstance(an,tuple) and an and an[0]=='geo':   # km rings around a geo anchor
        try:
            r=max(math.hypot(x,y) for ring in e['rk'] for x,y in ring)/111.0; c=max(0.2,math.cos(math.radians(an[2])))
            out+=[(an[1]-r/c,an[2]-r),(an[1]+r/c,an[2]+r)]
        except (TypeError,ValueError): pass
    return [(lo,la) for lo,la in out if -360<=lo<=360 and -84<=la<=84 and not (math.isnan(lo) or math.isnan(la))]
def _unwrap(pts,ref):
    return [(lo+360*round((ref-lo)/360),la) for lo,la in pts]
class Director:
    def __init__(s,cam,hold,View,TL,words,total,EL,A,check,finalize,ignore=(),bar=2.665,here=None,log=print,bboxes=None):
        s.bboxes=bboxes; s.cam,s.hold,s.View,s.TL,s.words,s.total,s.EL,s.A,s.check,s.finalize,s.ignore,s.bar,s.here,s.log=cam,hold,View,TL,words,total,EL,A,check,finalize,set(ignore),bar,here,log
        s.hand=len(cam)>0; s.nudge={}; s.report=[]
    def pts(s,e,depth=0,ext=True):
        """geo points of an element; on(txt) anchors resolve to the target element's points"""
        P=_pts(e,ext)
        if P or depth>2: return P
        an=e.get('anchor')
        if isinstance(an,tuple) and an and an[0]=='on':
            for x in list(s.EL)+list(s.A):
                if x is not e and x.get('txt')==an[1]: return s.pts(x,depth+1,ext)
        return []
    # ---- projection helpers (through the pipeline's own View)
    def proj(s,state,pts):
        saved=list(s.cam); s.cam[:]=[(0.0,)+tuple(state),(1.0,)+tuple(state)]; nc=getattr(s.View,'NOCLAMP',None)
        try:
            if nc is not None: s.View.NOCLAMP=True
            v=s.View(0.0); return [v(lo,la) for lo,la in pts]
        finally:
            s.cam[:]=saved
            if nc is not None: s.View.NOCLAMP=nc
    def proj_c(s,state,pts):
        saved=list(s.cam); s.cam[:]=[(0.0,)+tuple(state),(1.0,)+tuple(state)]
        try: v=s.View(0.0); return [v(lo,la) for lo,la in pts]
        finally: s.cam[:]=saved
    def _k(s,state,free):
        saved=list(s.cam); s.cam[:]=[(0.0,)+tuple(state),(1.0,)+tuple(state)]; nc=getattr(s.View,'NOCLAMP',None)
        try:
            if nc is not None: s.View.NOCLAMP=free
            return s.View(0.0).k
        finally:
            s.cam[:]=saved
            if nc is not None: s.View.NOCLAMP=nc
    def cap(s,st):
        """largest zoom-out the basemap layer can show (View.k clamp); centre clamping is handled by the clamped re-fit"""
        lo,la,hd=st
        if getattr(s.View,'NOCLAMP',None) is None: return st
        kf=s._k((lo,la,hd),True); kc=s._k((lo,la,hd),False)
        if kc<kf*0.999: hd=hd*kc/kf*0.999
        return (lo,la,max(CFG['hd_min'],hd))
    def fit(s,pts,hd0,lat_hint=None,km=None):
        f0=s._fit(pts,hd0,lat_hint,km); st=s.cap(f0); x0,y0,x1,y1=CFG['safe']
        if st[2]<f0[2]*0.98:   # the layer capped the zoom: re-centre at that zoom through the real (clamped) view
            st=s.cap(s._fit(pts,hd0,(st[0],st[1]),km,hd_fixed=st[2],clamped=True))
        if os.environ.get('GGT_DIR_DEBUG')=='2': print('FIT free',[round(q,2) for q in f0],'cap',[round(q,2) for q in st],'freeP',[tuple(round(c) for c in q) for q in s.proj(f0,pts)][:4],'clampP',[tuple(round(c) for c in q) for q in s.proj_c(st,pts)][:4],file=sys.stderr)
        for i in range(10):   # verify through the real (clamped) view: content near the layer edge needs a wider frame
            P=s.proj_c(st,_unwrap(pts,pts[0][0]))
            if all(x0-30<=x<=x1+30 and y0-30<=y<=y1+30 for x,y in P): break
            st=s.cap((st[0],st[1],st[2]*1.1))
        return st
    def _fit(s,pts,hd0,lat_hint=None,km=None,hd_fixed=None,clamped=False):
        """camera state framing pts inside the safe box (Newton steps through View)"""
        x0,y0,x1,y1=CFG['safe']; pad=CFG['pad']; cx,cy=(x0+x1)/2,(y0+y1)/2; sw,sh=(x1-x0-2*pad)*CFG['fill'],(y1-y0-2*pad)*CFG['fill']
        pts=_unwrap(pts,pts[0][0]); lo=sum(p[0] for p in pts)/len(pts); la=sum(p[1] for p in pts)/len(pts)
        if km:   # declared extent: add a box of +-km/2 around the anchor
            d=km/2/111.0; dl=d/max(0.2,math.cos(math.radians(la))); pts=pts+[(lo-dl,la-d),(lo+dl,la+d)]
        hd=hd_fixed or hd0; PR=s.proj_c if clamped else s.proj
        for it in range(7):
            P=PR((lo,la,hd),pts); xs=[p[0] for p in P]; ys=[p[1] for p in P]
            bw,bh=max(xs)-min(xs),max(ys)-min(ys)
            if len(pts)>1 and (bw>1 or bh>1) and not hd_fixed: hd=min(CFG['hd_max'],max(CFG['hd_min'],hd*max(bw/sw,bh/sh)))
            mx,my=(max(xs)+min(xs))/2,(max(ys)+min(ys))/2
            # numeric jacobian of the screen position wrt camera lon/lat (j = screen shift of a fixed point per degree of camera move)
            q=PR((lo,la,hd),[(lo,la)])[0]; e=max(1e-4,hd*0.01)
            qx=PR((lo+e,la,hd),[(lo,la)])[0]; qy=PR((lo,la+e,hd),[(lo,la)])[0]
            jx=(qx[0]-q[0])/e; jy=(qy[1]-q[1])/e; lim=hd*0.6
            if abs(jx)>1e-6: lo+=max(-lim,min(lim,(cx-mx)/jx))
            if abs(jy)>1e-6: la+=max(-lim,min(lim,(cy-my)/jy))
            la=max(-75.0,min(75.0,la)); hd=max(CFG['hd_min'],min(CFG['hd_max'],hd))
        return (lo,max(-80,min(80,la)),hd)
    # ---- plan
    def entrances(s):
        ev=[]
        for e in list(s.EL)+list(s.A):
            if e.get('kind') in ('flash','whip','beat') or e.get('a') is None: continue
            P=s.pts(e)
            if P: ev.append((float(e['a']),P,e))
        return sorted(ev,key=lambda x:x[0])
    def line_of(s,t):
        best=None
        for k,(a,b) in sorted(s.TL.items(),key=lambda kv:kv[1][0]):
            if a-0.45<=t: best=k
        return best
    def plan(s):
        ev=s.entrances(); lines=sorted(s.TL.items(),key=lambda kv:kv[1][0]); M=[]
        first=lines[0][0]; fp=[p for t,P,e in ev if s.line_of(t)==first for p in P]+[(a[1],a[2]) for a,km in FOCUS.get(first,[]) if a[0]=='geo']
        if not fp: fp=[p for t,P,e in ev[:6] for p in P]
        hero=s.fit(fp,20.0,km=max([km or 0 for a,km in FOCUS.get(first,[])]+[0]) or None)
        s.hero=hero; M.append(dict(kind='hero',t1=CFG['hero_settle'],dur=CFG['hero_settle'],target=hero,kz=1.0,line=first))
        cur=hero; starts={}
        for k,(a,b) in lines:
            fe=[t for t,P,e in ev if s.line_of(t)==k and t>0.15]; starts[k]=min(fe) if fe else a+0.6
        keys_=[k for k,_ in lines]
        for li,(k,(a,b)) in enumerate(lines):
            fe=[(t,P) for t,P,e in ev if s.line_of(t)==k and t>0.15]
            fo=[(a_,km) for a_,km in FOCUS.get(k,[]) if a_[0]=='geo']
            if k==first: continue
            if not fe and not fo: continue
            km=max([km or 0 for a_,km in fo]+[0]) or None
            t_first=starts[k]; t_next=starts[keys_[li+1]] if li+1<len(keys_) else s.total
            # frame the early entrance cluster of this beat (GGT "frame the beat"); later entrances get follow-pans
            # t916u: do NOT pull in elements that only appear mid-line (e.g. Alaska settlers -> St. Petersburg whip)
            vis_e=[e for e in list(s.EL)+list(s.A) if e.get('a') is not None and e['a']>0.15 and e['a']<=t_first+0.55 and e.get('b',1e9)>t_first+0.3]
            npt=len({(round(x,2),round(y,2)) for e in vis_e for x,y in s.pts(e,ext=False)})
            # fills/outlines are colour, not the subject: with >= 2 point anchors in the beat they do not drive the framing
            vis=[p for e in vis_e for p in s.pts(e,ext=(s.line_of(e['a'])==k and (npt<2 or not s.pts(e,ext=False))) and not (npt>=2 and not s.pts(e,ext=False)))]
            exits=[e['b'] for e in list(s.EL)+list(s.A) if e.get('a') is not None and 0.15<e['a']<t_first-0.3 and t_first-CFG['dur_max']-0.6<e.get('b',-1)<=t_first+0.3 and s.pts(e,ext=False)]
            core=[p for t,P,e in ev if s.line_of(t)==k and t>0.15 and t<=t_first+0.55 for p in (P if npt<2 else s.pts(e,ext=False))]+[(a_[1],a_[2]) for a_,km_ in fo]
            ctx_e=[e for e in list(s.EL)+list(s.A) if e.get('a') is not None and 0.15<e['a'] and s.line_of(e['a'])!=k and e['a']<t_first and e.get('b',1e9)>t_first+0.3 and s.pts(e,ext=False)]
            pts=vis+[(a_[1],a_[2]) for a_,km_ in fo]
            if core and ctx_e:
                tc=s.fit(core,cur[2],km=km) if (len(core)>1 or km) else s.fit(core,cur[2]); ta=s.fit(pts,cur[2],km=km)
                if ta[2]>tc[2]*CFG['ctx_k']:   # context would zoom out too far: frame the beat, glide once the old elements have left
                    pts=core; exits=exits+[e['b'] for e in ctx_e]
            if os.environ.get('GGT_DIR_DEBUG'): print('DIRDBG',k,round(t_first,2),round(t_next,2),[(round(x,1),round(y,1)) for x,y in pts],file=sys.stderr)
            tgt=s.fit(pts,cur[2],km=km) if (len(pts)>1 or km) else s.fit(pts,cur[2])
            if tgt[2]>s.hero[2]*3.0 and fe:   # unreasonable spread: frame the first entrance cluster of the beat
                t0_=min(t for t,P in fe); sub=[p for t,P in fe if t<=t0_+0.6 for p in P]+[(a_[1],a_[2]) for a_,km_ in fo]
                tgt=s.fit(sub,cur[2],km=km) if (len(sub)>1 or km) else s.fit(sub,cur[2])
            M.append(dict(kind='line',t1=max(a+0.3,t_first-CFG['settle']),target=tgt,kz=1.0,line=k,dur=None,after=max(exits) if exits else None))   # glide starts once outgoing elements have left
            cur=tgt
            # follow moves: later entrances on this line that do not fit the framing
            for t,P in fe:
                if t<=t_first+0.3: continue
                Q=s.proj(cur,P); x0,y0,x1,y1=CFG['safe']
                if all(x0-40<=x<=x1+40 and y0-40<=y<=y1+40 for x,y in Q): continue
                tg=s.fit(P,cur[2]) if len(P)>1 else s.fit(P,cur[2])   # follow frames the new entrance only
                if tg[2]<0.5 or tg[2]>max(cur[2]*5,80): continue   # t916u: reject only extreme micro/explosive follows
                M.append(dict(kind='follow',t1=t-CFG['settle'],target=tg,kz=1.0,line=k,dur=None)); cur=tg
        s.M=M; s.mid=[]
    def _dur(s,a,b):
        z=abs(math.log(b[2]/a[2])); P=s.proj(a,[(b[0],b[1]),(a[0],a[1])]); pan=math.hypot(P[0][0]-P[1][0],P[0][1]-P[1][1])/1920
        d=0.7+0.35*z+0.45*min(2.0,pan)
        d=min(d,max(z,pan)/0.075)   # a small move over a long time reads as a hold in the video (glide = > 6 %/s or > 0.06 H/s)
        return max(CFG['dur_min'],min(CFG['dur_max'],d))
    def _small(s,a,b):
        z=abs(math.log(b[2]/a[2])); P=s.proj(a,[(b[0],b[1]),(a[0],a[1])]); pan=math.hypot(P[0][0]-P[1][0],P[0][1]-P[1][1])/1920
        return z<CFG['skip_zoom'] and pan<CFG['skip_pan']
    def keys(s):
        """plan -> camera keys (t, lon, lat, hd); mid-glides inserted into long holds"""
        s.mid=[]
        M=sorted(s.M,key=lambda m:m['t1']); K=[]; h=M[0]; T0=h['target']; T0=s.cap((T0[0],T0[1],T0[2]*h['kz']))
        K.append((0.0,)+s.cap((T0[0],T0[1],T0[2]*CFG['hero_k']))); K.append((h['t1'],)+T0); cur=T0; end=h['t1']; moves=[(0.0,h['t1'])]
        for m in M[1:]:
            tg=s.cap((m['target'][0],m['target'][1],m['target'][2]*m['kz']))
            tg=(tg[0]+360*round((cur[0]-tg[0])/360),tg[1],tg[2])
            if s._small(cur,tg) and m['kind']!='mid': m['skipped']=True; continue
            d=m.get('dur') or s._dur(cur,tg); d=max(1.15,min(CFG['glide_max'],d))   # +0.40: ease shoulders so measured glide stays >= 0.55 s
            t1=m['t1']; t0=max(end+0.25,t1-d)
            if m.get('after') and m['after']+0.02>t0:   # wait for outgoing elements; the glide may end up to 0.45 s after the beat's first pop
                t0=m['after']+0.02; t1=max(t1,min(t0+max(0.85,min(d,1.2)),m['t1']+0.45)); t0=min(t0,t1-0.85)
            if t1-t0<1.15: t1=t0+1.15
            if t1>s.total-0.3: continue
            K.append((t0,)+cur); K.append((t1,)+tg); moves.append((t0,t1)); cur=tg; end=t1; m['t0'],m['t1e']=t0,t1
        K.append((s.total,)+cur)
        # auto-glide planner: split holds longer than the bar on spoken nouns
        lim=s.bar-CFG['hold_margin']; changed=True; guard=0; sign=1
        while changed and guard<40:
            changed=False; guard+=1; K.sort(key=lambda k:k[0])
            for i in range(len(K)-1):
                a,b=K[i],K[i+1]
                if tuple(a[1:])!=tuple(b[1:]) or b[0]-a[0]<=lim+0.05: continue
                n=int((b[0]-a[0])//lim); tm=a[0]+(b[0]-a[0])/(n+1)
                w=s.pick_word(max(a[0]+0.7,tm-0.7),min(b[0]-CFG['mid_dur']-0.3,tm+0.7),tm)
                if w is None: continue
                nxt=next((k for k in K[i+2:] if tuple(k[1:])!=tuple(a[1:])),None)
                st=tuple(a[1:]); d=CFG['mid_dur']
                vis=[p_ for e in list(s.EL)+list(s.A) if e.get('a') is not None and e['a']<=b[0] and e.get('b',1e9)>=w for p_ in s.pts(e,ext=False)]   # anchors only (fills are colour)
                def ok(tg_):
                    if not vis: return True
                    x0,y0,x1,y1=CFG['safe']; return all(x0-30<=x<=x1+30 and y0-30<=y<=y1+30 for x,y in s.proj(tg_,vis))
                tg=None
                if nxt is not None:
                    n_=(nxt[1]+360*round((st[0]-nxt[1])/360),nxt[2],nxt[3])
                    for f in (CFG['mid_frac'],0.25,0.15):
                        c=(st[0]+(n_[0]-st[0])*f,st[1]+(n_[1]-st[1])*f,math.exp(math.log(st[2])+(math.log(n_[2])-math.log(st[2]))*f))
                        if abs(math.log(c[2]/st[2]))<CFG['mid_zoom']: c=(c[0],c[1],st[2]*math.exp((1 if n_[2]>st[2] else -1)*CFG['mid_zoom']))
                        if ok(c): tg=c; break
                if tg is None:
                    for sg in (sign,-sign):
                        c=(st[0],st[1],st[2]*math.exp(-sg*CFG['mid_zoom']))
                        if ok(c): tg=c; sign=-sg; break
                if tg is None:   # last resort: pull out until the visible anchors fit
                    c=st
                    for _ in range(6):
                        c=s.cap((c[0],c[1],c[2]*math.exp(CFG['mid_zoom'])))
                        if ok(c): break
                    tg=c
                kz=s.nudge.get(('mid',round(w,2)),1.0); tg=s.cap((tg[0],tg[1],tg[2]*kz))
                if abs(math.log(tg[2]/st[2]))<0.1 and math.hypot(tg[0]-st[0],tg[1]-st[1])<st[2]*0.08:   # capped by the layer: push in instead, if the visible anchors stay in frame
                    c=s.cap((st[0],st[1],st[2]*math.exp(-CFG['mid_zoom'])))
                    if ok(c): tg=c
                # framing carries until the next move: rewrite the following identical keys
                for j in range(i+1,len(K)):
                    if tuple(K[j][1:])==st: K[j]=(K[j][0],)+tg
                    else: break
                K.append((w,)+st); K.append((w+d,)+tg); changed=True; s.mid.append((w,d)); break
        K.sort(key=lambda k:k[0]); out=[]
        for k in K:
            t,lo,la,hd=k[0],k[1],k[2],k[3]
            lo=((lo+180)%360)-180   # canonical lon; cam_at / canvas.uw re-expand for continuous pans
            k=(t,lo,la,hd)
            if out and abs(out[-1][0]-k[0])<1e-4: out[-1]=k
            else: out.append(k)
        return s._stretch_glides(out)
    def pick_word(s,lo,hi,mid):
        cand=[(t,w) for t,w in s.words if lo<=t<=hi]
        if not cand: return None
        def score(tw):
            t,w=tw; c=w.strip('.,?!"\'').lower(); noun=(len(c)>=4 and c not in STOP) or c[:1].isdigit() or w[:1].isupper()
            return (0 if noun else 1, abs(t-mid))
        return min(cand,key=score)[0]-0.05
    # ---- build + resolve

    def _stretch_glides(s, keys=None):
        """t950u: every moving keyframe gap >= glide_min+0.25 so MEASURED glide (ease shoulders) stays >= 0.55 s.
        Call after keys(), react_entrances(), and _apply_tilt() — those can reintroduce short moves."""
        out=list(keys if keys is not None else s.cam)
        min_key=CFG['glide_min']+0.65  # 1.20 s keys → measured >= 0.55 s (ease shoulders eat ~half)
        i=0
        while i<len(out)-1:
            a,b=out[i],out[i+1]
            if tuple(a[1:])!=tuple(b[1:]) and 0<b[0]-a[0]<min_key-1e-6:
                need=min_key-(b[0]-a[0]); out[i+1]=(round(b[0]+need,3),)+tuple(b[1:])
                for j in range(i+2,len(out)):
                    if out[j][0]<out[i+1][0]+1e-6: out[j]=(round(out[i+1][0]+0.01*(j-i),3),)+tuple(out[j][1:])
                    else: break
            i+=1
        out.sort(key=lambda k:k[0])
        # collapse near-duplicate times after cascading pushes
        cleaned=[]
        for k in out:
            if cleaned and abs(cleaned[-1][0]-k[0])<1e-3: cleaned[-1]=k
            else: cleaned.append(k)
        if keys is None: s.cam[:]=cleaned
        # Flatten leftover sub-0.35 s moves (too short to measure as a legal glide).
        flat=[]
        for k in (cleaned if keys is None else cleaned):
            if flat and tuple(flat[-1][1:])!=tuple(k[1:]) and 0<k[0]-flat[-1][0]<0.35:
                flat.append((k[0],)+tuple(flat[-1][1:]))
            else:
                flat.append(k)
        if keys is None: s.cam[:]=flat
        return flat if keys is None else cleaned

    def react_entrances(s):
        """CAM_REACT: after each graphic entrance, ease a small pan/bearing nudge toward it (no zoom), within 0.35 s.
        Velocity capped (CAM_SMOOTH). Combines with HOLD_DRIFT; never meaningless hold zoom; never clips wide (uses ok())."""
        K=list(s.cam); 
        if len(K)<2: return
        # entrances = spr/person/loop/path starts (non-label)
        ents=[]
        for e in list(s.EL)+list(s.A):
            if e.get('label') or e.get('kind') in ('cap','flash'): continue
            a=e.get('a'); 
            if a is None or a<=0.05: continue
            P=s.pts(e,ext=False) or s.pts(e,ext=True)
            if not P: continue
            ents.append((a, P[0], e))
        ents.sort(key=lambda x:x[0])
        # insert nudge keys
        add=[]
        for a,(lo,la),e in ents:
            # camera state at pop
            # find surrounding keys
            prev=[k for k in K if k[0]<=a]; nxt=[k for k in K if k[0]>a]
            if not prev: continue
            cur=prev[-1]
            # already moving fast toward it? skip tiny react
            hd=cur[3]; 
            # target: nudge lon/lat toward entrance by CAM_REACT_NUDGE * hd
            clo,cla=cur[1],cur[2]
            # shortest lon delta
            dlo=((lo-clo+180)%360)-180; dla=la-cla
            dist=math.hypot(dlo,dla) or 1e-9
            step=min(hd*0.04, dist*0.35)  # small eased nudge
            nlo=clo+(dlo/dist)*step; nla=cla+(dla/dist)*step
            t0=a+0.04; t1=a+0.32  # within 0.35 s window, smooth ease via two keys
            # duration >= 0.28 s so velocity stays under cap: pan_h ≈ (step/hd)/dt
            dt=max(0.28, t1-t0); t1=t0+dt
            pan_h=(step/max(hd,1e-9))/dt
            if pan_h>0.35:  # stretch
                dt=step/max(hd,1e-9)/0.30; t1=t0+dt
            tg=s.cap((nlo,nla,hd))  # SAME zoom (lesson ah on holds; react is pan/bearing only)
            # wide-safe: visible entrances stay in frame
            vis=[p for ee in list(s.EL)+list(s.A) if ee.get('a') is not None and ee['a']<=t1 and ee.get('b',1e9)>=t0 for p in s.pts(ee,ext=False)]
            x0,y0,x1,y1=CFG['safe']
            if vis and not all(x0-40<=x<=x1+40 and y0-40<=y<=y1+40 for x,y in s.proj(tg,vis)):
                continue  # would clip — skip react rather than violate WIDE_CLIP
            add.append((t0,)+tuple(cur[1:])); add.append((t1,)+tg)
        if not add: return
        K=sorted(K+add, key=lambda k:k[0]); out=[]
        for k in K:
            if out and abs(out[-1][0]-k[0])<1e-3: out[-1]=k
            else: out.append(k)
        s.cam[:]=out

    def _apply_tilt(s):
        """CAM_TILT: during glides on marked lines, ease a small bearing oscillation (ref4 map rotations)."""
        marks=FOCUS.get('_tilt') or []
        if not marks or not s.cam: return
        # bearing channel: if keys are (t,lo,la,hd) we append rot as 5th when present; engine ignores unknown extras safely if we keep 4-tuples
        # Instead: nudge lon/lat perpendicular slightly mid-glide to fake a tilt feel without new camera schema.
        K=list(s.cam)
        for i in range(len(K)-1):
            t0,lo0,la0,hd0=K[i][:4]; t1,lo1,la1,hd1=K[i+1][:4]
            # A mid-key splits one glide into two. Only add it when each half can stay >= min_key (0.80 s).
            if t1-t0 < 2*(CFG['glide_min']+0.65): continue
            # mid key with slight lateral offset
            mid=0.5*(t0+t1)
            dlo=((lo1-lo0+180)%360)-180; dla=la1-la0
            # perpendicular
            nlo,nla=-dla,dlo; nL=math.hypot(nlo,nla) or 1
            amp=hd0*0.012  # subtle
            tg=s.cap(( (lo0+lo1)/2 + (nlo/nL)*amp, (la0+la1)/2 + (nla/nL)*amp, (hd0+hd1)/2 ))
            K.append((mid,)+tg)
        s.cam[:]=sorted(K, key=lambda k:k[0])
    def build(s):
        s.cam[:]=s.keys(); s.react_entrances(); s._apply_tilt(); s._stretch_glides(); s.hold.clear()
        with contextlib.redirect_stdout(io.StringIO()): s.finalize()
    def run_check(s):
        with contextlib.redirect_stdout(io.StringIO()): r=s.check()
        out=[]
        for b in r:
            if b[1]=='OVERLAP' and ((b[2],b[3]) in s.ignore or (b[3],b[2]) in s.ignore): continue
            out.append(b)
        return out
    def governing(s,t):
        M=[m for m in s.M if not m.get('skipped') and m.get('t0') is not None and m['t0']<=t+0.05]
        return M[-1] if M else s.M[0]
    def label(s,name,t):
        for e in s.EL:
            if e.get('txt')==name and e.get('label') and e['a']-0.3<=t<=e['b']+0.3: return e
        return None
    PROFILES=[dict(),dict(fill=0.75),dict(ctx_k=2.5),dict(fill=0.75,ctx_k=2.5),dict(fill=0.95,mid_zoom=0.22),dict(fill=0.75,mid_frac=0.2),
              dict(fill=0.85,ctx_k=2.5,mid_frac=0.2,mid_zoom=0.22),dict(fill=0.65),dict(fill=0.65,ctx_k=2.5,mid_zoom=0.22)]
    def solve(s):
        if s.hand:
            s.log('HAND_CAM: scene added camera keys; the director owns the camera'); return [(0.0,'HAND_CAM','scene.py adds camera keys (t916u: scenes declare beats + anchors only)','')]
        base=dict(CFG); snapdy=[(e,e.get('dx',0),e.get('dy',0)) for e in s.EL]; best=None
        for pi,prof in enumerate(s.PROFILES):
            CFG.clear(); CFG.update(base); CFG.update(prof); s.nudge={}
            for e,dx,dy in snapdy:
                e['dx']=dx; e['dy']=dy
                for k_ in ('_nudged','_ndx','_ndy'): e.pop(k_,None)
            bad=s._solve_once(); sol=[b for b in bad if b[1] in SOLVABLE]
            s.report.append(dict(profile=pi,cfg=prof,blocking=len(bad),solvable=len(sol)))
            if best is None or (len(sol),len(bad))<best[0]: best=((len(sol),len(bad)),pi,dict(CFG),list(s.M),dict(s.nudge),[(e,e.get('dx',0),e.get('dy',0),e.get('_nudged')) for e in s.EL])
            if not sol: break
        n_,pi,cfg,M,nd,lab=best; CFG.clear(); CFG.update(cfg); s.M=M; s.nudge=nd
        for e,dx,dy,nu in lab:
            e['dx']=dx; e['dy']=dy
            if nu: e['_nudged']=nu
        s.build(); bad=s.run_check(); sol=[b for b in bad if b[1] in SOLVABLE]; s.profile=pi
        if sol: bad=bad+[(0.0,'SOLVER',f'unresolved after {len(s.PROFILES)} profiles: '+'; '.join(str(b)[:80] for b in sol[:4]),'')]
        return bad
    def _solve_once(s):
        s.plan(); hist=[]
        for it in range(CFG['max_iter']):
            s.build(); bad=s.run_check(); sol=[b for b in bad if b[1] in SOLVABLE]
            if not sol: return bad
            sig=str(sorted(str(b) for b in sol)); hist.append(sig)
            if hist.count(sig)>=3: break
            for b in sol[:6]: s.fix(b)
        s.build(); return s.run_check()
    def elem(s,name,t):
        for e in list(s.EL)+list(s.A):
            nm=str(e.get('txt') or '')
            if (nm==name or 'badge:'+nm==name or name.endswith(nm) and nm) and e.get('a',0)-0.4<=t<=e.get('b',1e9)+0.4: return e
        return None
    def _kz(s,m,f): m['kz']=max(0.55,min(1.8,m['kz']*f))
    def fix(s,b):
        t,kind=float(b[0]),b[1]; m=s.governing(t); key=(kind,id(m))
        n=s.nudge.get(key,0); s.nudge[key]=n+1
        inmid=[w for w,d in s.mid if w-0.1<=t<=w+d+2.6]
        nm=str(b[2]).split(' anchor')[0] if b[2] is not None else ''
        if kind in ('WIDE_CLIP','CUT','EDGE','UI','CAPGAP','ANCHOR','LDIST'):
            e=s.elem(nm,t); P=s.pts(e) if e is not None else []
            if P:   # pan the governing framing toward the element, plus a small zoom-out
                tg=m['target']; st=(tg[0],tg[1],tg[2]*m['kz']); q=s.proj(st,P[:1])[0]; x0,y0,x1,y1=CFG['safe']; cx,cy=(x0+x1)/2,(y0+y1)/2
                e_=max(1e-4,st[2]*0.01); qx=s.proj((st[0]+e_,st[1],st[2]),P[:1])[0]; qy=s.proj((st[0],st[1]+e_,st[2]),P[:1])[0]
                jx=(qx[0]-q[0])/e_; jy=(qy[1]-q[1])/e_
                dl=0.3*(cx-q[0])/jx if abs(jx)>1e-6 else 0; da=0.3*(cy-q[1])/jy if abs(jy)>1e-6 else 0
                m['target']=(tg[0]+max(-st[2],min(st[2],dl)),tg[1]+max(-st[2],min(st[2],da)),tg[2]); self_k=1.04
                if inmid: w=inmid[-1]; s.nudge[('mid',round(w,2))]=max(0.8,min(1.25,s.nudge.get(('mid',round(w,2)),1.0)*1.05))
                s._kz(m,self_k)
            elif kind=='WIDE_CLIP': s._kz(m,1.06)
        elif kind in ('OVERLAP','SPACING','LLINE') and any(mm.get('t0') is not None and not mm.get('skipped') and mm['t0']-0.05<=t<=mm.get('t1e',mm['t1']) and mm['kind']!='hero' for mm in s.M) and s.nudge.get(('transit',round(t,1)),0)<2:
            # collision while the camera is gliding: let one of the two elements leave first
            s.nudge[('transit',round(t,1))]=s.nudge.get(('transit',round(t,1)),0)+1
            mm=[mm for mm in s.M if mm.get('t0') is not None and not mm.get('skipped') and mm['t0']-0.05<=t<=mm.get('t1e',mm['t1'])][0]
            ends=[x.get('b') for x in (s.elem(str(b[2]),t),s.elem(str(b[3]),t)) if x is not None and x.get('b') is not None]
            if ends and min(ends)+0.05<=mm['t1']-0.7: mm['after']=max(mm.get('after') or 0,min(ends)+0.05)
            else: s._kz(mm,0.92)
        elif kind in ('OVERLAP','SPACING','LLINE'):
            done=False; B={}
            if s.bboxes is not None:
                try: B={n_:bx for n_,bx in s.bboxes(t)}
                except Exception: B={}
            eg=[x for x in (s.elem(str(b[2]),t),s.elem(str(b[3]),t))]
            geo_=[bool(x is not None and s.pts(x)) for x in eg]
            if kind=='OVERLAP' and B and geo_[0]!=geo_[1] and s.nudge.get(('pan',id(m)),0)<8:   # geo content vs a screen-fixed prop: pan the map away
                gname,sname=(b[2],b[3]) if geo_[0] else (b[3],b[2]); g,f=B.get(str(gname)),B.get(str(sname))
                if g and f:
                    vx=(g[0]+g[2]-f[0]-f[2])/2; vy=(g[1]+g[3]-f[1]-f[3])/2; L_=math.hypot(vx,vy) or 1
                    ov=min(g[2],f[2])-max(g[0],f[0]); ov=max(ov,min(g[3],f[3])-max(g[1],f[1])); dpx=min(160,ov+24)
                    tg=m['target']; st=(tg[0],tg[1],tg[2]*m['kz']); e_=max(1e-4,st[2]*0.01); P0=(st[0],st[1])
                    q=s.proj(st,[P0])[0]; qx=s.proj((st[0]+e_,st[1],st[2]),[P0])[0]; qy=s.proj((st[0],st[1]+e_,st[2]),[P0])[0]
                    jx=(qx[0]-q[0])/e_; jy=(qy[1]-q[1])/e_
                    dl=(vx/L_*dpx)/jx if abs(jx)>1e-6 else 0; da=(vy/L_*dpx)/jy if abs(jy)>1e-6 else 0
                    m['target']=(tg[0]+dl,tg[1]+da,tg[2]); s.nudge[('pan',id(m))]=s.nudge.get(('pan',id(m)),0)+1; return
            for nm2,other in ((b[2],b[3]),(b[3],b[2])):
                e=s.label(str(nm2),t)
                if e is None or abs(e.get('_ndx',0))+abs(e.get('_ndy',0))>=40: continue
                b1,b2=B.get(str(nm2)),B.get(str(other))
                if b1 and b2:   # push away from the other box along the axis of least overlap (+12 px), net <= 44 px
                    ox=min(b1[2],b2[2])-max(b1[0],b2[0]); oy=min(b1[3],b2[3])-max(b1[1],b2[1])
                    if ox<oy: d=(ox+12)*(1 if (b1[0]+b1[2])>(b2[0]+b2[2]) else -1); d=max(-40,min(40,d)); e['dx']=e.get('dx',0)+d; e['_ndx']=e.get('_ndx',0)+d
                    else: d=(oy+12)*(1 if (b1[1]+b1[3])>(b2[1]+b2[3]) else -1); d=max(-40,min(40,d)); e['dy']=e.get('dy',0)+d; e['_ndy']=e.get('_ndy',0)+d
                else:
                    e['dy']=e.get('dy',0)-20; e['_ndy']=e.get('_ndy',0)-20
                e['_nudged']=e.get('_nudged',0)+1; done=True; break
            if not done: s._kz(m,0.9 if n<5 else 1.05)   # zoom in separates geo-anchored text (labels keep their pixel size)
        elif kind=='ZONES': s._kz(m,0.92)
        elif kind=='CHURN':   # labels cut short by the next glide: start that glide later, or keep them in its frame
            nx=[mm for mm in s.M if not mm.get('skipped') and mm.get('t0') is not None and t-0.6<=mm['t0']<=t+2.5]
            if nx:
                mm=nx[0]
                k_=s.nudge.get(('churn',id(mm)),0); s.nudge[('churn',id(mm))]=k_+1
                if k_==0: mm['after']=t   # glide starts on that exit: the cluster leaves together as the camera moves (GGT)
                elif k_==1: mm['after']=t+0.85
                else: s._kz(mm,1.08)
        elif kind=='GLIDE':
            hit=False
            for mm in s.M:
                if mm.get('t0') is not None and mm['t0']-0.2<=t<=mm.get('t1e',mm['t1'])+0.2: mm['dur']=min(CFG['glide_max'],(mm.get('dur') or 0.9)+0.25); hit=True
            if not hit: CFG['mid_zoom']=min(0.26,CFG['mid_zoom']+0.03); CFG['mid_dur']=min(1.2,CFG['mid_dur']+0.05)
        elif kind=='SPEED':
            for mm in s.M: mm['dur']=max(CFG['glide_min']+0.15,(mm.get('dur') or 1.0)*0.88)
        elif kind=='HOLD_EMPTY':
            CFG['hold_margin']=min(1.2,CFG['hold_margin']+0.15)
def solve(**kw):
    """entry point used by engine.main / alaska scenes: returns (issues, director)"""
    D=Director(**kw); bad=D.solve(); return bad,D

def run(cam,hold,View,TL,words,total,EL,A,check,finalize,ignore=(),bar=2.665,here='.',G=None,files=(),beats=None,bboxes=None):
    """cached solve: the solved camera keys + label nudges are stored in ggt/cam_solved.json, keyed by a hash of the scene,
    narration timing and template files, so check / render / layout all see the same camera."""
    G=G if G is not None else {}
    h=hashlib.sha1()
    for f in list(files)+[os.path.abspath(__file__)]:
        try: h.update(open(f,'rb').read())
        except OSError: h.update(f.encode())
    FOCUS.clear()   # t916u: per-build Focus declarations only (no cross-episode leak)
    key=h.hexdigest(); path=os.path.join(here,'cam_solved.json'); hand=len(cam)>0
    base_beats=list(beats) if beats is not None else None
    def fin():
        if beats is not None: beats[:]=base_beats
        finalize()
    if not hand and os.path.exists(path):
        try:
            C=json.load(open(path))
            if C.get('key')==key:
                cam[:]=[tuple(k) for k in C['keys']]; hold.clear()
                for x in C.get('nudges',[]): EL[x[0]]['dy']=x[1]; EL[x[0]]['dx']=x[2] if len(x)>2 else EL[x[0]].get('dx',0)
                with contextlib.redirect_stdout(io.StringIO()): fin()
                G['SOLVER']=C.get('solver_issues',[]); G['COVER_T']=C.get('cover_t',1.15); return C
        except Exception as ex: print('WARN cam_solved.json unreadable',ex)
    D=Director(cam,hold,View,TL,words,total,EL,A,check,fin,ignore,bar,here,log=lambda *a:None,bboxes=bboxes)
    bad=D.solve(); keys=D.keys() if not hand else [tuple(k) for k in cam]
    if not hand:
        D.build()
    sv=[list(map(lambda x:x if isinstance(x,(int,float,str)) else str(x),b)) for b in bad if b[1] in ('SOLVER','HAND_CAM')]
    G['SOLVER']=sv; G['COVER_T']=round(CFG['hero_settle']+0.15,2)
    C=dict(key=key,generated_by='ggt_template/director.py (t916u auto camera)',hand_keys=hand,keys=[[round(x,5) for x in k] for k in (cam if not hand else keys)],
           nudges=[[i,e.get('dy',0),e.get('dx',0)] for i,e in enumerate(EL) if e.get('_nudged')],mid_glides=[[round(w,3),round(d,3)] for w,d in getattr(D,'mid',[])],
           moves=[dict(kind=m['kind'],line=m['line'],t0=round(m.get('t0',0) or 0,3),t1=round(m.get('t1e',m['t1']),3),kz=round(m['kz'],3)) for m in getattr(D,'M',[]) if not m.get('skipped')],
           iterations=D.report,solver_issues=sv,cover_t=G['COVER_T'])
    json.dump(C,open(path,'w'),indent=1); return C
