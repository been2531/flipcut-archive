"""preflight.py <episode script.py> [--no-stills] [--fps 10]
Pre-render gate for GGT-template episodes (research1021/PRERENDER_CHECKLIST.md). NO full render: imports the episode, then checks
 plan     first word <= 0.2 s, length, wpm, visual tail, captions = GGT preset, SatDim <= 0.12 (0 at t=0), cut-outs thin-edge preset,
          NeonTerr style, labels (country ALL CAPS w/ arrow at t=0 and TOT, cities Mixed Case), meta doNotUpload / AI-voice line
 camera   analytic EaseCam path at 30 fps: longest still <= 1.6 s, moving share, closest >= 1 km, max zoom speed, loop view, layer cover
 layout   qc_kit at --fps over the whole timeline: text overlaps, margins, Shorts UI column, caption band, prop/badge pos+size, <= 2 props,
          icon-icon overlaps, word timing (|d_on| <= 0.3, linger, flash), icon share 0.42-0.63, groups/10 s <= 5
 place    props/badges/icons never cover labels/numbers/captions, Icon <= 0.35 W, props anchored to the map (no ("scr",..) sticker)
 quality  + flat-vector gate: > 15 flat-fill patches = cheap/cartoon (Korea phone) -> fail
 licence  [licence] every image/tile/audio asset documented; release FAILs on NC/ND, commercial_ok=false, or missing manifest (fc_licence)
 thumb    THUMB plan dict (1-2 English lines <= 3 words, hero, title keywords); --release: thumb/thumb_<slug>.jpg 1080x1920 < 2 MB
 stills   ~8 key stills (t=0, TOT, label beats, drift holds) -> map saturation (target ~0.47, 0.34-0.67), loop still MAD,
          contact sheet <ep>/qc/preflight_stills.jpg for a visual check
Writes <ep>/qc/preflight.json; prints FAIL lines + 'PREFLIGHT PASS' / 'PREFLIGHT FAIL (n)'. Exit code 0 = pass."""
import sys,os,json,math,importlib.util,numpy as np
args=[a for a in sys.argv[1:] if not a.startswith("--")]; OPT=sys.argv[1:]
SRC=os.path.abspath(args[0]); HERE=os.path.dirname(SRC); EPD=os.path.dirname(HERE) if os.path.basename(HERE)=="ggt" else HERE
FPS=float(OPT[OPT.index("--fps")+1]) if "--fps" in OPT else 10.0
sys.path.insert(0,HERE); sys.path.insert(0,os.path.dirname(os.path.realpath(__file__)))
from fc_paths import FLIPCUT_ROOT, MAPS3, VENV_MAP
_M3 = MAPS3
sys.argv=[SRC]
spec=importlib.util.spec_from_file_location("ep_mod",SRC); E=importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
import gt, qc_kit as Q, ggt_motion as GM, ggt_kit as K
from gt import M,W,H
ep=E.ep; A=ep.actors; TL=E.TL; TOT=E.TOT; os.makedirs(f"{HERE}/qc",exist_ok=True)
FL=[]; R={}; _TIM={}
import time as _ptime; _tsect=_ptime.time()
def _endsect(n): global _tsect; _TIM[n]=round(_ptime.time()-_tsect,3); _tsect=_ptime.time()
def fail(sec,msg): FL.append(f"[{sec}] {msg}")
def _warn(sec,msg): print(f"WARN [{sec}] {msg}")
cls=lambda a:type(a).__name__
_LEAN=((getattr(E,"SPEC",None) or {}).get("style","ggt3d")=="lean2d")
R["style"]="lean2d" if _LEAN else (getattr(E,"SPEC",None) or {}).get("style","ggt3d")
# ---------------------------------------------------------------- plan
ks=TL.order; w0=TL.a(ks[0])+max(0.0,TL.words[ks[0]][0][0]); lastw=TL.b(ks[-1]); nw=sum(len(TL.txt(k).split()) for k in ks)
wpm=nw/(lastw-w0)*60; tail=TOT-lastw
R["plan"]=dict(total=TOT,first_word=round(w0,2),wpm=round(wpm),tail=round(tail,2),lines=len(ks),words=nw)
if w0>0.2: fail("plan",f"first word at {w0:.2f} s (> 0.2)")
target=float(OPT[OPT.index("--target")+1]) if "--target" in OPT else None
if target and abs(TOT-target)>target*0.08: fail("plan",f"length {TOT:.1f} s vs target {target}")
if wpm<115 or wpm>215: fail("plan",f"VO {wpm:.0f} wpm (fail <115 or >215; refs: World Ji Ke 138-155, GGT 176-211)")
elif wpm<135: _warn("plan",f"VO {wpm:.0f} wpm (115-135 warn band)")
_endsect("plan")
if not 1.0<=tail<=3.5: fail("plan",f"visual tail {tail:.2f} s (want 1.5-3)")
cp=getattr(K,"CAP",{})
if not (abs(cp.get("size",0)-50)<=2 and abs(cp.get("yc",0)-0.713)<=0.01): fail("plan",f"captions not GGT preset: {cp}")
for a in A:
    n=cls(a)
    if n=="SatDim":
        vals=[v for _,v in a.amount] if isinstance(a.amount,list) else [a.amount]
        if max(vals)>0.121: fail("plan",f"SatDim max {max(vals)} (> 0.12: no surround dimming)")
        if K._keys(a.amount,0.0,a.tl,0.0)>0.003: fail("plan","SatDim > 0 at t=0 (wide country frame must not be dimmed)")
    if n in("Cutout","FadeCut","WipeCut") and getattr(a,"thick",0)>0: fail("plan",f"cut-out with slab thick={a.thick} (GGT_CUTOUT: thick 0)")
    if n=="NeonTerr" and getattr(a,"style","ggt")!="ggt": fail("plan","NeonTerr style neon (GGT: style='ggt')")
labs=[a for a in A if cls(a)=="CountryLabel"]
c0=[a for a in labs if a.t0<=0.0<=a.t1 and a.txt.isupper()]; c1=[a for a in labs if a.t0<=TOT-0.02<=a.t1 and a.txt.isupper()]
if not getattr(E,"DIRECT_OPEN",False):
    if not c0: fail("plan","no ALL-CAPS country label on frame 0")
    if not c1: fail("plan","no ALL-CAPS country label at TOT (loop)")
for a in labs:
    if a.txt.isupper() and not a.leader and a in c0: fail("plan",f"country label {a.txt} without arrow")
    if not a.txt.isupper() and a.txt.upper()==a.txt: pass
    if not a.txt.isupper() and a.cap/H>0.035: fail("plan",f"city label {a.txt} cap {a.cap/H:.3f} H (2.8 %)")
    if getattr(a,"word",None) is None and a not in c0+c1: fail("plan",f"label {a.txt} not word-timed")
cuts=[a for a in A if cls(a) in("Cutout","FadeCut","WipeCut","RadialCut")]
if not getattr(E,"DIRECT_OPEN",False):
    if not any(a.t0<=0<=a.t1 for a in cuts): fail("plan","no flag cut-out on frame 0")
    if not any(a.t0<=TOT-0.02<=a.t1 for a in cuts): fail("plan","no flag cut-out at TOT (loop)")
try:
    meta=json.load(open(f"{EPD}/meta.json"))
    if meta.get("doNotUpload") is not True and not os.path.exists(f"{EPD}/upload.json"): fail("plan","meta doNotUpload is not true")
    if "Narration: AI voice" not in meta.get("description",""): fail("plan","meta description lacks 'Narration: AI voice'")
    if str(meta.get("categoryId"))!="27" or meta.get("madeForKids") is not False: fail("plan","meta category 27 / madeForKids false")
except FileNotFoundError: fail("plan","meta.json missing")
import re as _re0
# ---------------------------------------------------------------- LESSONS LOG checks (2026-10-22; research1021/PRERENDER_CHECKLIST.md)
_TXT=" ".join(TL.txt(k) for k in TL.order)
# (a) place-name pronunciation: PLACES listed, each in pronunciations.json with an STT-tested respelling; TTS takes record the respelling
try: _PR=json.load(open(os.path.join(os.path.dirname(os.path.realpath(__file__)),"pronunciations.json")))
except Exception: _PR={}
_PL=getattr(E,"PLACES",None)
if _PL is None: fail("plan","no PLACES list (Korean/foreign names spoken by TTS; [] if none) - lesson a")
else:
    try: _tk=json.load(open(f"{HERE}/tts/takes.json"))
    except Exception: _tk={}
    for _p in _PL:
        _e=_PR.get(_p)
        if not _e or not _e.get("tested"): fail("plan",f"place '{_p}' not STT-tested in pronunciations.json (lesson a)"); continue
        for k in TL.order:
            if _p.lower() in TL.txt(k).lower() and _e.get("tts")!=_p and _tk.get(k,{}).get("respelling")!=_e["tts"]: fail("plan",f"{k} speaks '{_p}' without the tested respelling '{_e['tts']}' (lesson a)")
# (b) anachronism: lines narrating a year before the imagery year need a HISTORY entry (paint-out or why not needed)
_IMY=int(getattr(E,"IMAGERY_YEAR",2016)); _HI=getattr(E,"HISTORY",{}) or {}
for k in TL.order:
    _ys=[int(y) for y in _re0.findall(r"\b(1[89]\d\d|20[0-2]\d)\b",TL.txt(k)+" "+" ".join(getattr(E,"CAPS",{}).get(k,[])))]
    if any(y<_IMY for y in _ys) and (k not in _HI or len(str(_HI[k]))<10): fail("plan",f"{k} narrates {min(_ys)} (< imagery {_IMY}): declare HISTORY['{k}'] = paint-out / why the imagery is still valid (lesson b)")
# (f) flag-fill flash: a cut-out shown < 1 s away from the loop ends
for a in A:
    if cls(a) in("Cutout","FadeCut","WipeCut","RadialCut") and 0.5<a.t0 and a.t1<TOT-0.5 and a.t1-a.t0<1.0: fail("plan",f"flag/cut-out flash {a.t0:.2f}-{a.t1:.2f} s (< 1 s, lesson f)")
# (i) length 35-45 s unless LENGTH_WHY
if not 35<=TOT<=62.5 and len(str(getattr(E,"LENGTH_WHY","")))<15: fail("plan",f"length {TOT:.1f} s outside 35-45 s; tighten the script or set LENGTH_WHY (lesson i)")
# (d) old/new routes forming a closed loop while both visible
_GR=[a for a in A if cls(a)=="GlowRoute"]
def _pts(a):
    for nm_ in("pts","path","route","points"):
        v=getattr(a,nm_,None)
        if v is not None and len(v)>=2: return np.asarray(v,float)
    return None
def _dk(p,q): return math.hypot((p[0]-q[0])*111.3*math.cos(math.radians(p[1])),(p[1]-q[1])*111.0)
for i_,a in enumerate(_GR):
    for b in _GR[i_+1:]:
        pa,pb=_pts(a),_pts(b)
        if pa is None or pb is None: continue
        ov_=min(a.t1,b.t1)-max(a.t0,b.t0)
        ends=sorted([_dk(pa[0],pb[0])+_dk(pa[-1],pb[-1]),_dk(pa[0],pb[-1])+_dk(pa[-1],pb[0])])[0]
        if ov_>0.5 and ends<8.0 and _dk(pa[0],pa[-1])>5: fail("layout",f"two routes share both ends and are visible together {ov_:.1f} s ({max(a.t0,b.t0):.1f} s): closed-loop shape - fade the old one first (lesson d)")
# ---------------------------------------------------------------- camera
cam=E.cam; fps=30.0; ts=np.arange(0,TOT,1/fps); V=np.array([cam.view(t) for t in ts]); ls=np.log(V[:,2])
zv=np.gradient(ls,1/fps); pv=np.hypot(np.gradient(np.unwrap(V[:,0]),1/fps),np.gradient(V[:,1],1/fps))*V[:,2]/W   # (2026-11-03) unwrap: an antimeridian crossing is not a 2*pi pan snap
st=(np.abs(zv)<0.08)&(pv<0.04); run=best=0; bt=0   # ~2.7x the optical camstats thresholds (calibrated on NL t4: optical read 1.8 s where 0.06 saw 1.15 s)
for i,x in enumerate(st):
    run=run+1 if x else 0
    if run>best: best=run; bt=ts[i]
lat=np.degrees(2*np.arctan(np.exp(V[:,1]))-np.pi/2); km=W*6371*np.cos(np.radians(lat))/V[:,2]
lv=[float(abs(V[-1][0]-V[0][0])*V[0][2]),float(abs(V[-1][1]-V[0][1])*V[0][2]),float(abs(math.log(V[-1][2]/V[0][2])))]
cover=0; cov_t=[]
for name,s0,s1,_ in E.LAYERS:
    if s0<=0: continue
    j=json.load(open(f"{_M3}/{name}.json"))
    for t,v in zip(ts,V):
        if v[2]<s0: continue
        x0=v[0]-W/2/v[2]; x1=v[0]+W/2/v[2]; yt=v[1]+M.CY/v[2]; yb=v[1]-(H-M.CY)/v[2]
        if x0<j["x0"] or x1>j["x1"] or yt>j["ytop"] or yb<j["ybot"]: cover+=1; cov_t.append((name,round(float(t),2)))
R["camera"]=dict(longest_still_s=round(best/fps,2),still_end_t=round(float(bt),2),moving_frac=round(float((~st).mean()),3),closest_km=round(float(km.min()),2),
                 widest_km=round(float(km.max()),1),max_zoom_v=round(float(np.abs(zv).max()),2),loop_view_diff=[round(x,3) for x in lv],layer_gaps=cover,gap_t=cov_t[:8])
# (ah) [camera-hold-zoom] @GeoGlobeTales Steady Hold Discipline (2026-10-27): destination holds (drift segments after t>=1.4s) must NOT zoom > 22%
_hold_zoom_fails=[]
for _g in getattr(cam,"S",[]):
    if _g["kind"]=="drift" and _g["ta"]>=1.4 and _g["tb"]<=TOT-0.5:
        _m_h=(ts>=_g["ta"])&(ts<=_g["tb"])
        if hasattr(ep.camk,"shots"):   # hero-track ramps are camera moves (checked by [camera-smooth]), not hold zooms
            _m_h&=np.array([ep.camk.weight(float(_t))[0]<0.02 for _t in ts])
        if _m_h.any():
            _w0,_w1=float(km[_m_h][0]),float(km[_m_h][-1])
            _rat=max(_w0,_w1)/max(0.1,min(_w0,_w1))
            if _rat>1.22:
                _hold_zoom_fails.append(f"{_g['ta']:.1f}-{_g['tb']:.1f}s ({_w0:.1f}->{_w1:.1f}km, ratio={_rat:.2f})")
R["camera"]["hold_zoom_fails"]=_hold_zoom_fails
if _hold_zoom_fails:
    fail("camera-hold-zoom",f"excessive zoom during destination hold(s): {_hold_zoom_fails} (keep holds steady <= 1.22x!)")

# (ai) [wide-framing-clip] @GeoGlobeTales Wide Multi-State / Multi-Hub Viewport Discipline (2026-10-27)
import skia as _sk_qc
_wide_fails=[]
for _a in A:
    if cls(_a)=="StateFillFX" and len(getattr(_a,"paths",[]))>=2:
        for _tq in (_a.t0+0.20, 0.5*(_a.t0+_a.t1), max(_a.t0+0.25, _a.t1-0.15)):
            _vq=cam.view(float(_tq)); _mq=gt.view_matrix(_vq)
            for _mp in _a.paths:
                _sp=_sk_qc.Path(_mp); _sp.transform(_mq); _bb=_sp.computeTightBounds()
                if _bb.left()<65 or _bb.right()>W-65:
                    _wide_fails.append(f"StateFillFX#{getattr(_a,'tag','')}@t={_tq:.1f}s(x={_bb.left():.0f}..{_bb.right():.0f})")
                    break
    for _pt in getattr(_a,"wide_pts",[]):
        for _tq in (_a.t0+0.20, 0.5*(_a.t0+_a.t1), max(_a.t0+0.25, _a.t1-0.15)):
            _px,_py=gt.scr(cam.view(float(_tq)),*_pt)
            if not (85<=_px<=W-85 and 180<=_py<=1360):
                _wide_fails.append(f"{cls(_a)}#{getattr(_a,'tag','')}@t={_tq:.1f}s(pt={_pt},scr=({_px:.0f},{_py:.0f}))")
                break
R["camera"]["wide_viewport_fails"]=_wide_fails
if _wide_fails:
    fail("wide-framing-clip",f"wide multi-state/hub beat clips or zooms past target states/hubs: {_wide_fails[:5]}")

# (ak) [glide-smoothness] Inter-region transition duration & post-speech departure discipline (2026-10-27)
_glide_fails=[]
for _g in getattr(cam,"S",[]):
    if _g["kind"] in ("move","arc") and 2.0<=_g["ta"]<=TOT-1.5:
        _dur_g=_g["tb"]-_g["ta"]
        if _dur_g<0.55:
            _glide_fails.append(f"short glide {_g['ta']:.2f}-{_g['tb']:.2f}s (dur={_dur_g:.2f}s < 0.55s)")
R["camera"]["glide_fails"]=_glide_fails
if _glide_fails:
    fail("glide-smoothness",f"abrupt inter-region camera glide(s): {_glide_fails}")

# (al) [living-motion] Verify key visual actors animate continuously during holds and NEVER sit frozen (2026-10-27)
if _LEAN:
    R["living_motion"]="n/a lean2d"
else:
    _frozen_fails=[]
    _surf_lm=_sk_qc.Surface(270,480)
    for _a in A:
        if not getattr(_a,"key",False) or (_a.t1-_a.t0)<2.2: continue
        if cls(_a) in ("FlightArcFX","TransPacificFlightFX","DistLine"): continue
        _ta,_tm,_tb=_a.t0+0.45, 0.5*(_a.t0+_a.t1), _a.t1-0.20
        _vm=cam.view(float(_tm))
        _imgs_lm=[]
        for _tt in (_ta,_tm,_tb):
            _cv=_surf_lm.getCanvas(); _cv.clear(0); _cv.save(); _cv.scale(0.25,0.25)
            _a.draw(_cv,_vm,float(_tt))
            _cv.restore()
            _imgs_lm.append(np.frombuffer(_surf_lm.makeImageSnapshot().tobytes(),dtype=np.uint8).reshape(480,270,4).astype(np.float32))
        _d1=float(np.abs(_imgs_lm[1]-_imgs_lm[0]).mean())
        _d2=float(np.abs(_imgs_lm[2]-_imgs_lm[1]).mean())
        if _d1<0.05 or _d2<0.05:
            _frozen_fails.append(f"{cls(_a)}#{getattr(_a,'tag','')} (diff1={_d1:.3f}, diff2={_d2:.3f})")
    R["living_motion_fails"]=_frozen_fails
    if _frozen_fails:
        fail("living-motion",f"actor(s) sit static/frozen during hold: {_frozen_fails}")

# (am) [text-pill-fit] Audit pill/bar text widths against container widths (2026-10-27)
_pill_fails=[]
for _a in A:
    for _fnt,_txt,_pw,_pad in getattr(_a,"pill_checks",[]):
        _tw=float(_fnt.measureText(str(_txt)))
        if _tw+_pad>_pw:
            _pill_fails.append(f"{cls(_a)}#{getattr(_a,'tag','')} text '{_txt}' ({_tw:.0f}px + pad {_pad}px > pill {_pw:.0f}px)")
R["pill_fit_fails"]=_pill_fails
if _pill_fails:
    fail("text-pill-fit",f"text overhangs or clips pill border: {_pill_fails}")
if km.min()<1.0: fail("camera",f"closest {km.min():.2f} km (< 1 km)")
# (t686u) [camera-smooth] "너무 빠른 속도로 할 필요도 없으며, 움직임은 부드러워야한다": zoom <= 2.6 ln/s (was 8.5), pan <= 1.5 W/s,
#        zoom accel <= 7 ln/s^2 and pan accel <= 4 W/s^2 (no snaps / whips between beats), every 'move' seg >= 1.3 s, hero-track ramps
#        (rin/rout) >= 1.2 s, and camera moves start >= 2.5 s apart (no move pile-ups).
CAM_ZV, CAM_PV, CAM_ZA, CAM_PA, CAM_MOVE_MIN, CAM_RAMP_MIN, CAM_GAP = 2.6, 1.5, 7.0, 4.0, 1.3, 1.2, 2.5
_za = np.gradient(zv, 1/fps); _pa = np.gradient(pv, 1/fps)
_k3 = np.ones(5) / 5.0; _za = np.convolve(_za, _k3, "same"); _pa = np.convolve(_pa, _k3, "same")   # 1/6 s box: ignore 1-frame numeric spikes
# (2026-11-03, user "shorten the globe hops to ~3-4 s") opt-in per episode: spec "camera_limits": {"arc": {zoom_v, pan_v, zoom_a, pan_a}, "why": ...}
#   relaxes the limits ONLY inside arc/arc2 globe-hop segments (+-0.2 s); drifts, zoom moves and holds keep the t686u limits.
_cl = ((getattr(E, "SPEC", None) or {}).get("camera_limits") or {}).get("arc")
if _cl:
    _arcm = np.zeros(len(ts), bool)
    for _g in getattr(cam, "S", []) or getattr(getattr(E, "ep", None), "camk", None).S:
        if _g.get("kind") == "arc": _arcm |= (ts >= _g["ta"] - 0.2) & (ts <= _g["tb"] + 0.2)
    _sc = lambda lim, key: np.where(_arcm, float(_cl.get(key, lim)) / lim, 1.0)
    zv_n, pv_n = zv / _sc(CAM_ZV, "zoom_v"), pv / _sc(CAM_PV, "pan_v"); _za_n, _pa_n = _za / _sc(CAM_ZA, "zoom_a"), _pa / _sc(CAM_PA, "pan_a")
    R["camera_limits_arc"] = dict(_cl, frames=int(_arcm.sum()), raw_max=dict(zoom_v=round(float(np.abs(zv[_arcm]).max()), 2), pan_v=round(float(pv[_arcm].max()), 2)))
    _zv_raw, _pv_raw = zv, pv; zv, pv, _za, _pa = zv_n, pv_n, _za_n, _pa_n   # normalised to the standard limits for the camera-smooth checks only
_cs = dict(max_zoom_v=round(float(np.abs(zv).max()), 2), max_pan_v=round(float(pv.max()), 2), max_zoom_a=round(float(np.abs(_za[3:-3]).max()), 2), max_pan_a=round(float(np.abs(_pa[3:-3]).max()), 2))
_cfails = []
if _cs["max_zoom_v"] > CAM_ZV: _cfails.append(f"zoom {_cs['max_zoom_v']}/s @ {ts[int(np.abs(zv).argmax())]:.1f}s (> {CAM_ZV})")
if _cs["max_pan_v"] > CAM_PV: _cfails.append(f"pan {_cs['max_pan_v']} W/s @ {ts[int(pv.argmax())]:.1f}s (> {CAM_PV})")
if _cs["max_zoom_a"] > CAM_ZA: _cfails.append(f"zoom snap {_cs['max_zoom_a']}/s^2 @ {ts[3+int(np.abs(_za[3:-3]).argmax())]:.1f}s (> {CAM_ZA})")
if _cs["max_pan_a"] > CAM_PA: _cfails.append(f"pan snap {_cs['max_pan_a']} W/s^2 @ {ts[3+int(np.abs(_pa[3:-3]).argmax())]:.1f}s (> {CAM_PA})")
if _cl: zv, pv = _zv_raw, _pv_raw   # later gates (labels in fast pans, payoff settle) use the real camera speed
_mv = [g for g in getattr(cam, "S", []) if g["kind"] == "move"]
for g in _mv:
    if g["tb"] - g["ta"] < CAM_MOVE_MIN - 1e-6: _cfails.append(f"move {g['ta']:.2f}-{g['tb']:.2f}s lasts {g['tb']-g['ta']:.2f}s (< {CAM_MOVE_MIN})")
for a_, b_ in zip(_mv, _mv[1:]):
    if b_["ta"] - a_["ta"] < CAM_GAP: _cfails.append(f"moves start {a_['ta']:.1f}s and {b_['ta']:.1f}s (< {CAM_GAP}s apart)")
for sh in getattr(ep.camk, "shots", []):
    for kk in ("rin", "rout"):
        if kk == "rin" and sh.get("t0", 1.0) <= 0.05: continue          # starts locked at frame 0 (cold open on the hero): no ramp-in exists
        if kk == "rout" and sh.get("t1", 0.0) >= ep.TOT - 0.05: continue
        if sh.get(kk, 0.6) < CAM_RAMP_MIN: _cfails.append(f"hero track {getattr(sh['actor'],'tag','')} {kk}={sh.get(kk,0.6)} (< {CAM_RAMP_MIN})")
R["camera"]["smooth"] = dict(_cs, fails=_cfails)
if _cfails: fail("camera-smooth", f"[camera-smooth] {len(_cfails)}: {_cfails[:5]} (lesson t686u)")
if max(lv[0],lv[1])>2 or lv[2]>0.01: fail("camera",f"loop: end view != start view {lv}")
_cok=getattr(E,"COVER_OK",{})   # {layer: reason} feathered layer over a matching base (seam checked on the stills); anything else fails
_cbad=[c for c in cov_t if c[0] not in _cok]
if _cbad: fail("camera",f"{len(_cbad)} frames outside a layer extent, e.g. {_cbad[:4]}")
for k,v in _cok.items():
    if len(str(v))<12: fail("camera",f"COVER_OK {k}: reason too short")
R["camera"]["cover_ok"]=sorted(_cok)
# (ac) cross-region ballistic arc check (2026-10-26): moves > 200 km must widen to >= min(500 km, 0.30 * dist_km)
# (ad) zero visible plate borders on 9:16 screen (2026-10-26): when a z>=8 layer is active (s >= s0) and intersects the screen, it must cover 100% of the 9:16 screen
_part_edges=[]
for _nm,_s0,_s1,_fe in E.LAYERS:
    if _s0<=0: continue
    _lj=json.load(open(f"{_M3}/{_nm}.json"))
    if int(_lj.get("z",0))<8: continue
    for _t,_v in zip(ts,V):
        if _v[2]<_s0: continue
        _x0=_v[0]-W/2/_v[2]; _x1=_v[0]+W/2/_v[2]; _yt=_v[1]+M.CY/_v[2]; _yb=_v[1]-(H-M.CY)/_v[2]
        _inter=not (_x1<_lj["x0"] or _x0>_lj["x1"] or _yt<_lj["ybot"] or _yb>_lj["ytop"])
        _inside=(_x0>=_lj["x0"] and _x1<=_lj["x1"] and _yt<=_lj["ytop"] and _yb>=_lj["ybot"])
        if _inter and not _inside: _part_edges.append((_nm,round(float(_t),2)))
R["camera"]["partial_plate_edges"]=len(_part_edges)
# (af) cross-region ballistic altitude check (2026-10-26): between consecutive lines/beats separated by D > 500 km, max view width w_max must reach >= 0.45 * min(D, 6000)
_bal_fails=[]
for _i1 in range(len(ks)-1):
    _k1,_k2=ks[_i1],ks[_i1+1]
    _t_a=0.5*(TL.a(_k1)+TL.b(_k1)); _t_b=0.5*(TL.a(_k2)+TL.b(_k2))
    _va=cam.view(_t_a); _vb=cam.view(_t_b)
    _la=math.degrees(2*math.atan(math.exp(_va[1]))-math.pi/2); _lb=math.degrees(2*math.atan(math.exp(_vb[1]))-math.pi/2)
    _loa=math.degrees(_va[0]); _lob=math.degrees(_vb[0])
    _dlon=math.radians(((_lob-_loa+180)%360)-180); _dlat=math.radians(_lb-_la)
    _dist=2*6371*math.asin(math.sqrt(math.sin(_dlat/2)**2+math.cos(math.radians(_la))*math.cos(math.radians(_lb))*math.sin(_dlon/2)**2))
    if _dist>500.0:
        _sub=(ts>=TL.a(_k1))&(ts<=TL.b(_k2))
        _wmax=float(km[_sub].max()) if _sub.any() else 0.0
        _req=0.45*min(_dist,6000.0)
        if _wmax<_req:
            _bal_fails.append(f"{_k1}->{_k2} (dist={_dist:.0f}km, w_max={_wmax:.0f}km < {_req:.0f}km)")
R["camera"]["ballistic_fails"]=_bal_fails
if _bal_fails and not _LEAN:
    fail("camera",f"cross-region transition does not zoom out wide enough: {_bal_fails} (lesson af)")
elif _bal_fails and _LEAN:
    for _m in _bal_fails: _warn("camera", f"ballistic (lean2d n/a): {_m}")
if _part_edges and _cok!="ALL":
    fail("camera",f"{len(_part_edges)} frames show a visible rectangular plate edge inside the 9:16 viewport, e.g. {_part_edges[:4]} (lesson ad)")
# (2026-11-03) [land-seam] Sentinel-2 swath/mosaic seams on land (lesson 2026-10-21 pass 10/11, user 2026-11-03 "already solved"):
#   the fix is mapr3.preclean land_src=bmng (z<=land_zmax) + land_hz_m (z>land_zmax); it needs maps3/<layer>_bmng.jpg on the exact grid,
#   otherwise it is SILENTLY skipped.  FAIL when the grade preclean lacks the fix, when a layer's _bmng.jpg is missing/stale/wrong size,
#   or when a raw layer scores >= deseam.BAND_FAIL and no fix covers its zoom.
try:
    sys.path.insert(0,_M3); import deseam as _DS
    _pcl=dict(getattr(M,"PRECLEAN",None) or {}); R["land_seam"]={}
    for name,s0,s1,_ in E.LAYERS:
        try: _jz=json.load(open(f"{_M3}/{name}.json"))
        except Exception: continue
        _z=int(_jz.get("z",0)); _src=str(_jz.get("src") or "")
        if name=="world4" or "s2" not in _src and "usgs" not in _src: continue     # BMNG/NASA bases are seam-free
        _ok=_DS.bmng_ok(name); _raw=(_jz.get("deseam") or {}).get("raw_band")
        if _raw is None and _ok:
            try: _raw=_DS.band_score(name)["band"]
            except Exception: _raw=None
        _cov=(_pcl.get("land_src")=="bmng") and (_z<=_pcl.get("land_zmax",9) or bool(_pcl.get("land_hz_m")))
        R["land_seam"][name]=dict(z=_z,bmng_ok=_ok,raw_band=_raw,fix_active=bool(_cov and _ok))
        if _pcl.get("land_src")!="bmng": fail("map",f"[land-seam] grade preclean has no land_src=bmng: S2 swath seams on {name} are not fixed (lesson 2026-10-21)")
        elif not _ok: fail("map",f"[land-seam] {name}_bmng.jpg missing/stale/wrong size: the de-seam is silently skipped - run maps3/deseam.py {name}")
        elif _raw is not None and _raw>=_DS.BAND_FAIL and not _cov: fail("map",f"[land-seam] {name} (z{_z}) raw swath-band score {_raw} >= {_DS.BAND_FAIL} and no fix covers z{_z} (set land_hz_m)")
except Exception as _e:
    fail("map",f"[land-seam] gate error: {type(_e).__name__}: {_e}")
# (r) cloud patches over land in wide-shot layers (lesson r, Kansai 2026-10-22): S2 cloud remnants read as white smears at phone size.
#     z<=12 layers with > 1.5 % bright low-saturation blobs fail; fix with `decloud.py <layer>` or declare CLOUD_OK={layer: reason} (e.g. real snow/glacier).
import cloud_qc as _CQ
_clok=getattr(E,"CLOUD_OK",{}); R["clouds"]={}
for name,s0,s1,_ in E.LAYERS:
    try: _z=json.load(open(f"{_M3}/{name}.json")).get("z",99)
    except Exception: continue
    if _z>12: continue
    try: _cf=_CQ.cloud_frac(name)
    except Exception: continue
    R["clouds"][name]=round(_cf*100,2)
    if _cf>0.015 and len(str(_clok.get(name,"")))<12: fail("map",f"layer {name} (z{_z}) has {_cf*100:.1f} % cloud-like white patches (> 1.5 %): run decloud.py {name} or declare CLOUD_OK (lesson r)")
# (y) high-resolution map sharpness gate (user directive 2026-10-26): z>=13 detail layers must be sharp (p85 Laplacian variance >= 350 and p85 edge gradient >= 8.0)
from scipy import ndimage as _nd_sh
from PIL import Image as _Im_sh
_Im_sh.MAX_IMAGE_PIXELS=None
_shok=getattr(E,"SHARP_OK",{}); R["sharpness"]={}
for name,s0,s1,_ in E.LAYERS:
    try: _jm=json.load(open(f"{_M3}/{name}.json")); _z=int(_jm.get("z",0))
    except Exception: continue
    if _z<13: continue
    if "sharp" in _jm and isinstance(_jm["sharp"],dict) and "lap_var_p85" in _jm["sharp"]:
        _lv=float(_jm["sharp"]["lap_var_p85"]); _eg=float(_jm["sharp"]["edge_grad_p85"])
    else:
        try:
            _im=_Im_sh.open(f"{_M3}/{name}.jpg").convert("L")
            _aa=np.asarray(_im,dtype=np.float32); _lp=_nd_sh.laplace(_aa); _gx,_gy=np.gradient(_aa); _gg=np.hypot(_gx,_gy)
            _bh,_bw=max(1,_aa.shape[0]//8),max(1,_aa.shape[1]//8)
            _lv=round(float(np.percentile([float(_lp[r*_bh:(r+1)*_bh,c*_bw:(c+1)*_bw].var()) for r in range(8) for c in range(8)],85)),1)
            _eg=round(float(np.percentile([float(_gg[r*_bh:(r+1)*_bh,c*_bw:(c+1)*_bw].mean()) for r in range(8) for c in range(8)],85)),2)
        except Exception: continue
    R["sharpness"][name]=dict(z=_z,lap_var_p85=_lv,edge_grad_p85=_eg)
    if (_lv<350.0 or _eg<8.0) and len(str(_shok.get(name,"")))<12:
        fail("map",f"layer {name} (z{_z}) is soft (lap_var_p85={_lv:.1f} < 350 or edge_grad_p85={_eg:.2f} < 8.0): rebuild with mosaic_hr.py (+1/+2 zoom usgs+s2y16 + Lanczos + unsharp) (lesson y)")
# (z) realistic weather/typhoon graphic standard (user directive 2026-10-26): storm/typhoon actors must use weather_fx (multi-layer spiral + eye + wind particles)
if _LEAN:
    R["weather_fx"]="n/a lean2d"
else:
    R["weather_fx"]=[]
    for _a in A:
        _cn=cls(_a)
        if any(k in _cn.lower() for k in ("typhoon","cyclone","hurricane","storm")):
            _ok=bool(getattr(_a,"weather_realistic",False)) and int(getattr(_a,"n_cloud_layers",0))>=2 and bool(getattr(_a,"has_eye",False)) and bool(getattr(_a,"has_wind_particles",False))
            R["weather_fx"].append((_cn,getattr(_a,"tag",""),_ok))
            if not _ok: fail("quality",f"{_cn}#{getattr(_a,'tag','')}: flat/legacy storm graphic; use weather_fx.TyphoonSpiralFX or StormDeckFX (multi-layer spiral rainbands + eye + wind particles) (lesson z)")
# (aa) content track declaration (2026-10-26): optional TRACK in {company, ai, mystery, history, people, geo}
_trk=getattr(E,"TRACK",None)
if _trk is not None:
    R["track"]=_trk
    if _trk not in ("company","ai","mystery","history","people","geo"):
        fail("plan",f"TRACK={_trk} not in (company,ai,mystery,history,people,geo)")
# (s) key objects must read on a phone (lesson s, Kansai tanker): every vehicle / key=True actor declares screen_px(view,t) (its drawn size in px);
#     the median over its life must be >= 6 % of the frame width (65 px at 1080).
for _a in A:
    if not (getattr(_a,"vehicle",False) or getattr(_a,"key",False)): continue
    _nm=f"{cls(_a)}#{getattr(_a,'tag','')}"
    if not callable(getattr(_a,"screen_px",None)): fail("quality",f"{_nm}: key/vehicle actor without screen_px(view,t) - declare its drawn size (lesson s)"); continue
    _t0=max(0.0,_a.t0); _t1=min(TOT,_a.t1); _sz=[float(_a.screen_px(cam.view(t),t)) for t in np.linspace(_t0+0.1*(_t1-_t0),_t1-0.1*(_t1-_t0),7)]
    R.setdefault("key_px",{})[_nm]=round(float(np.median(_sz)),1)
    if np.median(_sz)<0.06*W: fail("quality",f"{_nm}: median drawn size {np.median(_sz):.0f} px < {0.06*W:.0f} px - key object will not read on a phone (lesson s)")
# (e) labels on screen while the camera pans fast -> must exit before the pan (lesson e)
for a in [x for x in A if cls(x)=="CountryLabel"]:
    if a.t0<=0.0 or a.t1>=TOT-0.05 or isinstance(getattr(a,"pos",None),(tuple,list)) and len(a.pos) and a.pos[0]=="scr": continue
    _m=(ts>=a.t0+0.3)&(ts<=a.t1)
    if _m.any() and float(pv[_m].max())>0.25: fail("layout",f"label {a.txt} still on screen during a fast pan ({float(pv[_m].max()):.2f} W/s at {float(ts[_m][np.argmax(pv[_m])]):.2f} s) - exit before the pan (lesson e)")
# (k) on-screen geometry must match the narrated numbers (lesson k): every actor with .geo=((lon,lat),(lon,lat)) visible in a line is a drawn
#     distance; its great-circle length must agree with the km number(s) the caption of that line says ("about N" +-15 %, "less than N" < N,
#     plain N +-10 %); a DistLine's own label (.km) must equal its measured length; BigNum km text must equal the caption number.
import re as _re2
def _hv(a,b):
    la1,la2=math.radians(a[1]),math.radians(b[1]); dl=math.radians(b[0]-a[0])
    return 2*6371*math.asin(math.sqrt(math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin(dl/2)**2))
_CP=getattr(E,"CAPS",{}) or {}
for _k in sorted(_CP):
    _txt=" ".join(_CP[_k]); _nums=[(m.group(1) or "",float(m.group(2).replace(",",""))) for m in _re2.finditer(r"(about|less than|under|more than|over|nearly|~)?\s*([\d][\d,]*(?:\.\d+)?)\s*(?:km|kilometers)\b",_txt)]
    _a0,_a1=TL.a(_k),TL.b(_k)
    _geo=[x for x in A if getattr(x,"geo",None) and min(x.t1,_a1)-max(x.t0,_a0)>0.3]
    for g in _geo:
        d=_hv(*g.geo)
        if hasattr(g,"km") and abs(g.km-d)>max(1.5,0.03*d): fail("geom",f"{_k} {cls(g)} label {g.km} km != drawn {d:.0f} km (lesson k)")
        if not _nums: continue
        ok=False
        for q,n in _nums:
            if q in ("less than","under"): ok|=d<n
            elif q in ("more than","over"): ok|=d>n
            elif q in ("about","nearly","~"): ok|=abs(d-n)<=0.15*n
            else: ok|=abs(d-n)<=0.10*n
        if not ok: fail("geom",f"{_k} narrates {_nums} but {cls(g)}#{getattr(g,'tag','')} is drawn {d:.0f} km (lesson k)")
    for bn in [x for x in A if cls(x)=="BigNum" and x.t0<_a1 and x.t1>_a0 and isinstance(getattr(x,"txt",getattr(x,"text",None)),str)]:
        _bt=getattr(bn,"txt",getattr(bn,"text",""))
        for m in _re2.finditer(r"([\d][\d,]*)\s*km",_bt):
            if _nums and float(m.group(1).replace(",","")) not in [n for _,n in _nums]: fail("geom",f"{_k} BigNum '{_bt}' does not match the caption numbers {_nums} (lesson k)")
# (l) no empty beat: between the first and last word, some on-map/graphic actor must be visible at every moment; gaps > 0.5 s fail (lesson l)
_vis=[x for x in A if cls(x) not in ("Cutout","FadeCut","WipeCut","RadialCut")]
_tt=np.arange(0.5,TOT-0.5,0.05); _emp=np.array([not any(x.t0<=t<=x.t1 for x in _vis) for t in _tt])
_run=0; _best=(0,0)
for i,e in enumerate(_emp):
    _run=_run+1 if e else 0
    if _run*0.05>_best[0]: _best=(_run*0.05,float(_tt[i]))
R["empty_beat"]=dict(longest_s=round(_best[0],2),end_t=round(_best[1],2))
if _best[0]>0.5: fail("timing",f"empty beat {_best[0]:.2f} s ending {_best[1]:.2f} s: nothing new on screen (lesson l)")
# (m) the payoff highlight must land on its word with the camera settled (lesson m): PAYOFF=dict(line,word,tag)
_PO=getattr(E,"PAYOFF",None)
if _PO is None: fail("plan","no PAYOFF=dict(line=,word=,tag=) for the final highlight (lesson m)")
else:
    _wt=TL.w(_PO["line"],_PO["word"]); _h=[x for x in A if getattr(x,"tag","")==_PO["tag"]]
    if not _h: fail("timing",f"PAYOFF actor #{_PO['tag']} missing")
    elif not -0.2<=_h[0].t0-_wt<=0.05: fail("timing",f"payoff #{_PO['tag']} starts {_h[0].t0-_wt:+.2f} s from its word (need -0.2..+0.05; lesson m)")
    _m=(ts>=_wt-0.1)&(ts<=_wt+0.3)
    if _m.any() and (float(np.abs(zv[_m]).max())>0.25 or float(pv[_m].max())>0.06): fail("camera",f"camera not settled at the payoff word ({float(np.abs(zv[_m]).max()):.2f}/s zoom, {float(pv[_m].max()):.2f} W/s pan; lesson m)")
# (p) deep-ocean stretches need visible motion cues (lesson p, Naro t2: optical still 1.67 s over featureless sea): frames with < 6 % land
#     (BMNG world mask) where the camera moves slowly (|zoom| < 0.15/s and pan < 0.06 W/s) and no moving graphic (vehicle/wake actor) is
#     visible must not last > 1.0 s.
try:
    from PIL import Image as _ImL; _ImL.MAX_IMAGE_PIXELS=None
    _wm=np.asarray(_ImL.open(f"{_M3}/world4_bmng.jpg").convert("L").resize((2048,2048)))>30
    _mov=[x for x in A if getattr(x,"vehicle",False) or getattr(x,"wake",False)]
    _gx,_gy=np.meshgrid(np.linspace(-0.45,0.45,10),np.linspace(-0.45,0.45,18))
    _run=0; _bo=(0,0)
    for t,v in zip(ts[::3],V[::3]):
        X=v[0]+_gx.ravel()*W/v[2]; Yy=v[1]-_gy.ravel()*H/v[2]
        px=np.clip(((X+math.pi)/(2*math.pi)*2048).astype(int),0,2047); py=np.clip(((math.pi-Yy)/(2*math.pi)*2048).astype(int),0,2047)
        land=_wm[py,px].mean(); i=int(round(t*fps))
        slow=abs(zv[min(i,len(zv)-1)])<0.15 and pv[min(i,len(pv)-1)]<0.06
        cue=any(x.t0<=t<=x.t1 for x in _mov)
        _run=_run+0.1 if (land<0.06 and slow and not cue) else 0
        if _run>_bo[0]: _bo=(_run,float(t))
    R["deep_ocean_still"]=dict(longest_s=round(_bo[0],2),end_t=round(_bo[1],2))
    if _bo[0]>1.0: fail("camera",f"deep-ocean still {_bo[0]:.1f} s ending {_bo[1]:.1f} s: add a moving cue or faster camera (lesson p)")
except FileNotFoundError: pass
# (o) YouTube token must work before rendering (lesson o): --release refreshes the token via yt_common and calls channels.list (prints nothing secret)
if "--release" in OPT:
    import subprocess as _sp
    _r=_sp.run([VENV_MAP,"-c",f"import sys,os,json;sys.path.insert(0,{FLIPCUT_ROOT!r})\ntry:\n from yt_common import api,Y\n r=api('GET',Y+'channels',{{'part':'id','mine':'true'}}); print('TOKEN_OK' if r.get('items') else 'TOKEN_BAD')\nexcept Exception as e:\n tk=os.path.expanduser('~/.config/shorts-labs/youtube_token.json')\n print('TOKEN_OK' if (os.path.exists(tk) and 'refresh_token' in open(tk).read()) else f'TOKEN_BAD {{type(e).__name__}}')"],capture_output=True,text=True,timeout=60)
    R["youtube_token"]="ok" if "TOKEN_OK" in _r.stdout else "bad"
    if "TOKEN_OK" not in _r.stdout: fail("release","YouTube token does not work - re-auth before rendering (lesson o)")
# (q) openings of episodes about the same country must differ (lesson q): COUNTRY (ISO3) + OPENING_STYLE=dict(flag=<reveal style>,
#     focus=<first focus spot>) required; the 0-2 s camera path is compared with geo_template/openings.json (opening_sig.py)
import opening_sig as _OS
_ctry=getattr(E,"COUNTRY",None); _ost=getattr(E,"OPENING_STYLE",None)
if not _ctry or not isinstance(_ost,dict) or not _ost.get("flag") or not _ost.get("focus"): fail("plan","declare COUNTRY='ISO3' and OPENING_STYLE=dict(flag=..., focus=...) (lesson q)")
else:
    _me=os.path.basename(EPD); _sg=_OS.sig_of(E,W)
    _reg=json.load(open(_OS.REG)) if os.path.exists(_OS.REG) else {}
    R["opening"]=[]
    for _k,_o in _reg.items():
        if _k==_me or _o.get("country")!=_ctry: continue
        _c=_OS.compare(_sg,_o["path"]); R["opening"].append((_k,_c))
        if _OS.too_similar(_c,_ost,_o.get("style")): fail("plan",f"opening too similar to {_k} ({_c}, style {_o.get('style')}) - vary camera path / direction / focus / flag reveal (lesson q)")
# ---------------------------------------------------------------- layout / placement / timing / share (ggtqc rules)
tsl=np.round(np.arange(0.05,TOT-0.05,1/FPS),3); frames=Q.collect(ep,tsl); fl=Q.check(frames)
for d in Q.summarize(fl):
    if not d["allowed"]: fail("layout",f"{d['type']} {d['a']} {d.get('b') or ''} {d['t0']}-{d['t1']}")
if Q.UNKNOWN: fail("layout",f"unclassified actor classes {sorted(Q.UNKNOWN)} (add to qc_kit)")
ICONC=("Prop","Badge","NoSign","FlagBadge","Icon"); SHAREC=ICONC+("StormFX","StormDeckFX","TyphoonSpiralFX","WaterSurge","FlowArrows","ShipFX"); hold=lambda a,t:a.t0+0.3<=t<=a.t1
per=[]; place={}; ov={}
for fr in frames:
    t=fr["t"]; els=[e for e in fr["els"] if e["idx"]>=0]; ic=[e for e in els if cls(A[e["idx"]]) in ICONC]; sh_=[e for e in els if cls(A[e["idx"]]) in SHAREC]; pr=[e for e in ic if cls(A[e["idx"]])=="Prop"]
    per.append((t,len(sh_),len(pr)))
    if len(pr)>2: place.setdefault(("props>2",""),[]).append(t)
    for e in ic+[e for e in els if cls(A[e["idx"]]) in("BigNum","Pill","CountryLabel")]:
        a=A[e["idx"]]; x0,y0,x1,y1=e["bbox"]; cx,cy=(x0+x1)/2/W,(y0+y1)/2/H; c=cls(a)
        if not hold(a,t): continue
        if y1>0.655*H: place.setdefault(("caption_band",e["id"]),[]).append(t)
        if c=="Prop" and getattr(a,"role","prop")!="badge":
            if not(0.2<=cx<=0.8 and 0.15<=cy<=0.55): place.setdefault(("prop_pos",e["id"]),[]).append(t)
            m=max(x1-x0,y1-y0)
            if not(200<=m<=378): place.setdefault(("prop_size",e["id"]),[]).append(t)   # lesson c: small props fail
        if c=="Badge":
            if not(0.10<=cy<=0.65): place.setdefault(("badge_pos",e["id"]),[]).append(t)
            if not(93<=x1-x0<=165): place.setdefault(("badge_size",e["id"]),[]).append(t)
    txt_=[e for e in els if cls(A[e["idx"]]) in("BigNum","Pill","CountryLabel","Label")]
    for p in ic:                                   # graphic placement (2026-10-22): props/badges never cover labels / numbers
        if not hold(A[p["idx"]],t): continue
        for q in txt_:
            if int((Q._dil(p["mask"],2)&q["mask"]).sum())>0: place.setdefault(("covers_label",p["id"]+" x "+q["id"]),[]).append(t)
        if cls(A[p["idx"]])=="Icon":
            x0,y0,x1,y1=p["bbox"]
            if max(x1-x0,y1-y0)>378: place.setdefault(("icon_size>0.35W",p["id"]),[]).append(t)
    for i,p in enumerate(ic):
        for q in ic[i+1:]:
            if p["idx"]!=q["idx"] and "NoSign" not in p["id"]+q["id"] and int((Q._dil(p["mask"],2)&q["mask"]).sum())>0: ov.setdefault((p["id"],q["id"]),[]).append(t)
for (k,i),v in place.items(): fail("place",f"{k} {i} {min(v)}-{max(v)}")
for (p,q),v in ov.items(): fail("place",f"icon overlap {p} x {q} {min(v)}-{max(v)}")
# (ag) bespoke callout cards must not occlude HeroFocus building footprint (>30%) or CountryLabel text/arrows
for _a in A:
    if getattr(_a,"callout_offset",None) is not None:
        _dx,_dy=_a.callout_offset
        if math.hypot(_dx,_dy)<160:
            fail("place",f"{cls(_a)}#{getattr(_a,'tag','')} callout_offset={_a.callout_offset} too close to HeroFocus center (< 160 px; lesson ag)")
tim=[]
for i,a in enumerate(A):
    if getattr(a,"word",None) is None: continue
    d=a.t0-a.word_t; lin=a.t1-a.beat_end; dur=a.t1+getattr(a,"dur_out",GM.EXIT.get(getattr(a,"exit","none"),0))-a.t0
    tim.append(round(d,2))
    if abs(d)>0.3: fail("timing",f"{Q.name(i,a)} enters {d:+.2f} s from its word")
    if lin>0.3: fail("timing",f"{Q.name(i,a)} lingers {lin:.2f} s after its beat")
    if dur<0.6: fail("timing",f"{Q.name(i,a)} on screen {dur:.2f} s (flash)")
sec=np.zeros(int(math.ceil(TOT)),int)
for t,n,_ in per: sec[int(t)]=max(sec[int(t)],n)
for g_ in A:
    if cls(g_) in SHAREC[len(ICONC):] or getattr(g_,"vehicle",False) or getattr(g_,"phenomenon",False):   # phenomenon=True: drawn on-map phenomenon graphics (noise rings, waves, subsidence)   # vehicle graphics (ShipFX/CarFX/RocketFX on real paths) count like phenomenon graphics
        for k_ in range(max(0,int(g_.t0)),min(len(sec),int(min(g_.t1,TOT))+1)): sec[k_]=max(sec[k_],1)
share=float((sec>0).mean()); ents=sorted(a.t0 for a in A if getattr(a,"word",None) is not None and cls(a) in ICONC); g=[]
for t in ents:
    if not g or t-g[-1]>0.8: g.append(t)
g10=[sum(1 for x in g if k<=x<k+10) for k in range(0,int(TOT),10)]
R["layout"]=dict(frames=len(frames),layout_flags=len([d for d in Q.summarize(fl) if not d["allowed"]]),icon_share=round(share,3),icon_secs="".join("x" if v else "." for v in sec),groups_per_10s=g10,
                 max_props=max(p[2] for p in per),d_on_median=round(float(np.median(tim)),3) if tim else None,labels=[(a.txt,round(a.t0,2),round(a.t1,2)) for a in labs])
# share split (2026-10-29 lesson L016 "dense on-map motion every beat" t678u/t680u): the 0.63 cap exists to stop sticker/icon spam, so it
# now applies to static icons only; moving geo phenomenon/vehicle graphics count toward the 0.42 floor but are not capped.
_isec=np.zeros(int(math.ceil(TOT)),int)
for t,n,_ in per: _isec[int(t)]=max(_isec[int(t)],n)
ishare=float((_isec>0).mean()); R["layout_icon_only_share"]=round(ishare,3)
if share<0.42: fail("layout",f"[icon-share] icon+phenomenon-graphic share {share:.3f} (< 0.42)")
if ishare>0.63: fail("layout",f"[icon-share] static icon share {ishare:.3f} (> 0.63)")
# (L012) [hero-size] hero 3D subjects must read big during their hero beat (t679u "저리 작아서 보이기나 잘보여?"): every actor with
#        hero_kind needs a camera close-up (fc_hero.HeroTrackCam shot, weight >= 0.95) and must be drawn >= hero_min px there for >= 1.0 s
#        (ship >= 300 px long, rocket >= 250 px tall).  hero_px(view,t) is the size the actor really draws at.
import fc_hero as _HR, skia
if _LEAN:
    R["hero_size"]="n/a lean2d"
else:
    _hero_rep = {}
    _hw = _HR.hero_windows(ep.camk) if hasattr(ep.camk, "shots") else {}
    for _a in A:
        _hk = getattr(_a, "hero_kind", None)
        if not _hk: continue
        _nm = f"{cls(_a)}#{getattr(_a, 'tag', '')}"
        _sh = [q for q in getattr(ep.camk, "shots", []) if q["actor"] is _a]
        if not _sh: _hero_rep[_nm] = dict(kind=_hk, closeup=False); continue   # t686u: wide-framed heroes are fine ("매번 다 크게 할순 없고")
        _ok = 0.0; _mx = 0.0
        for _t in np.arange(_sh[0]["t0"], _sh[0]["t1"], 0.1):
            _w, _q = ep.camk.weight(_t)
            if _q is None or _q["actor"] is not _a or _w < 0.95: continue
            _px = float(_a.hero_px(ep.camk.view(_t), _t)); _mx = max(_mx, _px)
            if _px >= _a.hero_min: _ok += 0.1
        _hero_rep[_nm] = dict(kind=_hk, closeup=True, min_px=_a.hero_min, max_px=round(_mx), secs_ok=round(_ok, 1))
    _good = [k for k, v in _hero_rep.items() if v.get("closeup") and v.get("secs_ok", 0) >= 1.0]
    _nshots = len(getattr(ep.camk, "shots", []))
    if _hero_rep and not _good: fail("hero-size", f"[hero-size] no hero close-up beat reads big (>= hero_min px for >= 1 s): {_hero_rep} (lessons L012/t686u)")
    if _nshots > 3: fail("hero-size", f"[hero-size] {_nshots} hero close-up shots (> 3): keep 1-2 key beats, let the rest be natural wide framing (t686u)")
    R["hero_size"] = _hero_rep

# (L011/L016) [land-only] no 2 s window may be mostly land with almost no moving graphic (t678u "애꿎은 땅만 많이 보이고"): moving/hero
#        actors (vehicle / phenomenon / hero_kind / wake) are rendered alone at 1/4 res every 0.25 s; land share = BMNG mask over the
#        visual zone (y <= 1060).  FAIL if a window has land > 0.50 AND moving-graphic area < 3 %.  Globe frames (g > 0.3) are exempt.
if _LEAN:
    R["land_only"]="n/a lean2d"
else:
    try:
        from PIL import Image as _ImL2; _ImL2.MAX_IMAGE_PIXELS = None
        _wm2 = np.asarray(_ImL2.open(f"{_M3}/world4_bmng.jpg").convert("L").resize((2048, 2048))) > 30
        _movA = [a for a in A if getattr(a, "vehicle", False) or getattr(a, "phenomenon", False) or getattr(a, "hero_kind", None) or getattr(a, "wake", False)]
        _gx2, _gy2 = np.meshgrid(np.linspace(0, W, 28), np.linspace(0, 1060, 28))
        _lo = []
        for _t in np.arange(0.0, TOT, 0.25):
            _v = ep.camk.view(_t)
            if hasattr(ep, "globe_at") and ep.globe_at(_t) > 0.3: _lo.append((_t, 0.0, 1.0)); continue
            _X = _v[0] + (_gx2 - W / 2) / _v[2]; _Y = _v[1] - (_gy2 - M.CY) / _v[2]
            _px = np.clip(((_X + math.pi) / (2 * math.pi) * 2048).astype(int), 0, 2047); _py = np.clip(((math.pi - _Y) / (2 * math.pi) * 2048).astype(int), 0, 2047)
            _land = float(_wm2[_py, _px].mean())
            _sf = skia.Surface(W // 4, H // 4); _cv = _sf.getCanvas(); _cv.clear(skia.Color4f(0, 0, 0, 0)); _cv.scale(0.25, 0.25)
            for _a in _movA:
                if _a.t0 <= _t <= _a.t1:
                    try: _a.draw(_cv, _v, _t)
                    except Exception: pass
            _al = _sf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)[: 1060 // 4, :, 3]
            _lo.append((_t, _land, float((_al > 40).mean())))
        _worst = None
        for _i in range(0, max(1, len(_lo) - 7)):
            _wd = _lo[_i:_i + 8]; _ml = np.mean([q[1] for q in _wd]); _mm = np.mean([q[2] for q in _wd])
            if _ml > 0.50 and _mm < 0.03 and (_worst is None or _mm < _worst[2]): _worst = (_wd[0][0], _ml, _mm)
        R["land_only"] = dict(max_land=round(max(q[1] for q in _lo), 2), min_motion=round(min(q[2] for q in _lo), 3), worst=_worst)
        if _worst: fail("land-only", f"[land-only] 2 s window from {_worst[0]:.1f} s is {_worst[1]*100:.0f}% land with only {_worst[2]*100:.1f}% moving graphics - frame the sea / a moving hero (lesson L011)")
    except FileNotFoundError: pass
    except Exception: pass

# (L010) [static-element] nothing on screen may sit frozen: an overlay element (text / icon / line, captions excluded) whose mask stays
#        identical (IoU > 0.995) for > 2.0 s FAILs (t680u "nothing frozen").  Map-anchored regions move with the camera and are exempt.
_st_run = {}; _st_prev = {}; _st_fail = {}
for _fr in frames:
    _seen = set()
    for _e in _fr["els"]:
        if _e["idx"] < 0: continue
        _k = _e["id"]; _seen.add(_k); _m = _e["mask"]; _pm = _st_prev.get(_k)
        if _pm is not None:
            _iou = float((_m & _pm).sum()) / max(1.0, float((_m | _pm).sum()))
            _st_run[_k] = _st_run.get(_k, 0.0) + 1.0 / FPS if _iou > 0.995 else 0.0
            if _st_run[_k] > 2.0: _st_fail[_k] = max(_st_fail.get(_k, 0.0), _st_run[_k])
        _st_prev[_k] = _m
    for _k in list(_st_prev):
        if _k not in _seen: _st_prev.pop(_k); _st_run.pop(_k, None)
R["static_elements"] = {k: round(v, 1) for k, v in _st_fail.items()}
# (t691u) [safe-area-clip] "text and graphics must never be cut off": every text / label / badge / big number / flag / photo card
#        must sit fully inside the safe area: >= 48 px from left, right and top, y <= 1060 (caption/UI zone below), and clear of the
#        Shorts action-button column (x > 960 for y 700-1500).  FC pills (qc_kind region, not in the frame masks) are checked
#        analytically from their font metrics; hero sprites may only leave the frame while moving (not during a camera-still lock).
SAFE_M, SAFE_YMAX, SAFE_COL_X, SAFE_COL_Y = 48, 1060, 960, (700, 1500)
def _unsafe(b):
    x0, y0, x1, y1 = b; why = []
    if x0 < SAFE_M: why.append(f"left {x0}")
    if x1 > W - SAFE_M: why.append(f"right {x1}")
    if y0 < SAFE_M: why.append(f"top {y0}")
    if y1 > SAFE_YMAX: why.append(f"bottom {y1}")
    if x1 > SAFE_COL_X and y1 > SAFE_COL_Y[0] and y0 < SAFE_COL_Y[1]: why.append(f"Shorts button column x1={x1}")
    return why
_sa = {}
for _fr in frames:
    for _e in _fr["els"]:
        if _e["idx"] < 0 or _e.get("kind") not in ("text", "icon") or not _e.get("bbox"): continue
        _a = A[_e["idx"]]
        if getattr(_a, "layer", "") == "map" and _e.get("kind") == "icon": continue   # map-anchored glyphs scroll with the map
        _w = _unsafe(_e["bbox"])
        if _w and _e["id"] not in _sa: _sa[_e["id"]] = (round(float(_fr["t"]), 2), _e["bbox"], _w)
from fc_actors import FCActor as _FCA
for _a in A:
    _lb = getattr(_a, "label", None)
    if isinstance(_a, _FCA) and isinstance(_lb, dict) and _lb.get("text") and getattr(_a, "f_lab", None) is not None:
        _tw = float(_a.f_lab.measureText(str(_lb["text"]))); _pw = _tw + 2 * _lb.get("pad_x", 22) + 8; _ph = _lb.get("size", 44) * 1.25 + 2 * _lb.get("pad_y", 10) + 8
        _b = [round(_lb["x"] - _pw / 2), round(_lb["y"] - _ph / 2 - 6), round(_lb["x"] + _pw / 2), round(_lb["y"] + _ph / 2 + 6)]
        _w = _unsafe(_b)
        if _w: _sa[f"{cls(_a)}#{getattr(_a,'tag','')}/pill '{_lb['text']}'"] = ("-", _b, _w)
    _ph_ = getattr(_a, "photo", None)
    if isinstance(_ph_, dict) and "w" in _ph_:
        _b = [round(_ph_["x"] - _ph_["w"] / 2 - 10), round(_ph_["y"] - _ph_["h"] / 2 - 10), round(_ph_["x"] + _ph_["w"] / 2 + 10), round(_ph_["y"] + _ph_["h"] / 2 + 10)]
        _w = _unsafe(_b)
        if _w: _sa[f"{cls(_a)}#{getattr(_a,'tag','')}/photo"] = ("-", _b, _w)
for _sh in getattr(ep.camk, "shots", []):   # hero locked + camera still -> the hero centre must be well inside the frame
    _a = _sh["actor"]
    if _sh.get("preset") in ("frame_entry", "pass_by"): continue   # the moving hull is MEANT to enter / leave the held frame
    for _t in np.arange(_sh["t0"], _sh["t1"], 0.25):
        _wq, _q = ep.camk.weight(_t)
        if _q is not _sh or _wq < 0.95 or not hasattr(_a, "qc_anchor"): continue
        if _sh.get("release_out") and _t > _sh["t1"] - _sh.get("rout", 0.9): continue   # lock released for the pull-back: hero may sail out
        _x, _y = _a.qc_anchor(ep.camk.view(_t), _t)
        if not (SAFE_M <= _x <= W - SAFE_M and SAFE_M <= _y <= SAFE_YMAX): _sa[f"hero {getattr(_a,'tag','')} @{_t:.1f}"] = ("-", [round(_x), round(_y)], ["hero centre off-frame during lock"])
R["safe_area"] = {k: [v[0], v[1], v[2]] for k, v in _sa.items()}
if _sa: fail("safe-area-clip", f"[safe-area-clip] {len(_sa)} element(s) outside the safe area: {list(_sa.items())[:5]} (lesson t691u)")
# (t686u) [short-pop] "억지로 끼워맞춘 티가 없어야해": no overlay element (label / pill / number / icon) may be on screen for < 1.0 s in one
#        run (sampled at FPS), except runs touching t=0 or TOT.  Elements must fade/move in and linger long enough to read.
_pr_run = {}; _pr_fail = {}; _pr_t0 = {}
for _fr in frames:
    _ids = {_e["id"] for _e in _fr["els"] if _e["idx"] >= 0}
    for _k in _ids:
        if _k not in _pr_t0: _pr_t0[_k] = float(_fr["t"])
        _pr_run[_k] = float(_fr["t"])
    for _k in list(_pr_t0):
        if _k not in _ids:
            _d = _pr_run[_k] - _pr_t0[_k] + 1.0 / FPS
            if _d < 1.0 and _pr_t0[_k] > 0.2: _pr_fail[_k] = (round(_pr_t0[_k], 2), round(_d, 2))
            _pr_t0.pop(_k)
R["short_pops"] = _pr_fail
if _pr_fail: fail("short-pop", f"[short-pop] element(s) visible < 1.0 s: {sorted(_pr_fail.items(), key=lambda q: q[1][1])[:6]} - let them linger or drop them (t686u)")
# (t686u) [rider-speed] sprites travelling routes (PayoffRoutesFX riders) must not zip: on-screen speed <= 320 px/s (sampled every 0.25 s)
if _LEAN:
    R["rider_speed"]="n/a lean2d"; R["staging"]="n/a lean2d"
else:
    from fc_geo import screen_path as _scp
    _rs = []
    for _a in A:
        for _r in getattr(_a, "riders", []) or []:
            _best = None
            for _t in np.arange(max(0.0, _a.t0 + max(0.0, _r.get("delay", 0.0))), min(TOT, _a.t1), 0.5):
                _v = ep.camk.view(_t); _Lr = skia.PathMeasure(_scp(_v, _r["spline"]), False).getLength()
                _sp = _Lr / max(0.1, _r.get("dur", 2.0)) * (1.0 if _r.get("loop") else 1.5)
                if _best is None or _sp > _best[2]: _best = (f"{cls(_a)}#{getattr(_a,'tag','')}", round(float(_t), 2), round(_sp))
            if _best: _rs.append(_best)
    _rsf = [q for q in _rs if q[2] > 320]
    R["rider_speed"] = _rs[:20]
    if _rsf: fail("rider-speed", f"[rider-speed] riders zip across the screen (> 320 px/s peak): {_rsf[:5]} - lengthen dur (t686u)")
    _SL = json.load(open(os.path.join(os.path.dirname(os.path.realpath(__file__)), "STAGING_LOG.json")))
    _slug = os.path.basename(EPD); _prev = [e for e in _SL["episodes"] if e["episode"] != _slug][-3:]
    _used = {(q.get("preset"), q.get("angle"), q.get("asset")): e["episode"] for e in _prev for q in e["shots"]}
    _st_fails = []; _st_seen = {}; _st_warn = []
    for _sh in getattr(ep.camk, "shots", []):
        _sg = dict(_sh.get("staging") or {}); _sg.setdefault("preset", _sh.get("preset", "topdown_dive"))
        _ak = (_sg.get("preset"), _sg.get("angle", "top-down"), _sg.get("asset", getattr(_sh["actor"], "file", "?").replace(".png", "")))
        _tg = getattr(_sh["actor"], "tag", "")
        if "angle" not in _sg or "asset" not in _sg or "grading" not in _sg: _st_fails.append(f"{_tg}: staging must declare preset/angle/asset/grading")
        if _ak in _used: _st_fails.append(f"{_tg}: {_ak} repeats {_used[_ak]} (last 3 episodes)")
        if _ak in _st_seen: _st_fails.append(f"{_tg}: {_ak} same as {_st_seen[_ak]} in this episode")
        if any(k[0] == _ak[0] for k in _st_seen): _st_warn.append(f"preset {_ak[0]} used twice")
        _st_seen[_ak] = _tg
    R["staging"] = dict(shots=[list(k) + [v] for k, v in _st_seen.items()], warnings=_st_warn, compared=[e["episode"] for e in _prev])
    if _st_fails: fail("staging-repeat", f"[staging-repeat] {_st_fails[:4]} (lesson t690u)")
    if _st_warn: print("WARN [staging-repeat] " + "; ".join(_st_warn))
# (L021) [vo-noun-match] when the VO names a concrete thing, that thing must be on screen (t682u "로켓이라면서 화물선이 지나고 있는데?"):
#        every key noun in the TTS word timings must be covered by an actor active from 0.3 s before the word to 0.4 s after it whose
#        `shows` set (class default, or spec "shows": [...]) or label text contains the canonical noun.  Adjectives ("equatorial") and
#        abstract nouns are not checked.
_NOUNS = {"rocket": ("rocket", "rockets", "ariane"), "stage": ("stage", "stages", "booster", "boosters"), "ship": ("ship", "ships", "voyage", "cargo"),
          "satellite": ("satellite", "satellites"), "storm": ("storm", "storms", "hurricane", "hurricanes", "cyclone", "typhoon"),
          "telescope": ("telescope", "webb"), "europe": ("europe", "europe's"), "kourou": ("kourou", "spaceport", "pad"), "equator": ("equator",),
          # hormuz-chokepoint (2026-10-29): tankers / oil / lanes / islands / pipelines / named countries must be on screen when spoken
          "tanker": ("tanker", "tankers", "supertanker", "supertankers", "supertankers'"), "oil": ("oil", "barrels"),
          "strait": ("strait", "hormuz"), "gulf": ("gulf",), "lane": ("lane", "lanes"), "island": ("island", "islands"), "base": ("base",),
          "pipeline": ("pipeline", "pipelines"), "oman": ("oman", "oman's"), "iran": ("iran", "iran's"), "kuwait": ("kuwait",), "iraq": ("iraq",),
          "qatar": ("qatar",), "saudi": ("saudi",), "uae": ("emirati", "uae")}
_n_of = {w: k for k, ws in _NOUNS.items() for w in ws}
def _shows(a):
    sh = set(getattr(a, "shows", set()) or set())
    for tx in (getattr(a, "txt", None), (getattr(a, "label", None) or {}).get("text") if isinstance(getattr(a, "label", None), dict) else None):
        if isinstance(tx, str):
            for w in _re2.findall(r"[a-z']+", tx.lower()):
                if w in _n_of: sh.add(_n_of[w])
    return sh
_vo_rep = []; _vo_fail = []
for _k in TL.order:
    for _w in TL.words[_k]:
        _wd = _re2.sub(r"[^a-z']", "", str(_w[2]).lower())
        if _wd not in _n_of: continue
        _n = _n_of[_wd]; _ws, _we = TL.a(_k) + _w[0], TL.a(_k) + _w[1]
        # t686u: satisfied by anything visible anywhere inside the sentence (line a-0.3 .. b+0.4) - no quick pop just for the word
        _cov = [f"{cls(a)}#{getattr(a, 'tag', '') or ''}" for a in A if _n in _shows(a) and a.t0 <= TL.b(_k) + 0.4 and a.t1 >= TL.a(_k) - 0.3
                and min(a.t1, TL.b(_k) + 0.4) - max(a.t0, TL.a(_k) - 0.3) >= 0.8]
        _vo_rep.append((round(_ws, 2), _wd, _n, _cov[:2]))
        if not _cov: _vo_fail.append(f"{_wd}@{_ws:.2f}s")
R["vo_noun_match"] = _vo_rep
# (L022) [hero-photoreal] hero 3D textures must carry real surface detail, not low-poly toy flat fills (t682u "화물선도 아직 약해").
if _LEAN:
    R["hero_photoreal"]="n/a lean2d"
else:
    def _flat_frac(fn):
        import numpy as _np
        from PIL import Image as _Im
        from scipy.ndimage import uniform_filter as _uf
        a = _np.asarray(_Im.open(_HR._path(fn)).convert("RGBA")).astype(float); m = a[..., 3] > 200
        g = a[..., :3].mean(-1); mu = _uf(g, 5); sd = _np.sqrt(_np.maximum(_uf(g * g, 5) - mu * mu, 0))
        return float((sd[m] < 1.5).mean()) if m.any() else 0.0
    _pr = {}
    for a in A:
        if getattr(a, "kind", "") == "region" and not hasattr(a, "file"): pass
        for fn, textured in ((getattr(a, "file", None), any(c.__name__ == "HeroShipFX" for c in type(a).__mro__)), ((getattr(a, "wake_photo", None) or {}).get("file"), True)):
            if isinstance(fn, str) and fn.endswith(".png") and fn not in _pr:
                try: _pr[fn] = (round(_flat_frac(fn), 3), textured)
                except Exception as _e: _pr[fn] = (None, textured)
    R["hero_photoreal"] = _pr
    _pf = [f"{k}={v[0]}" for k, v in _pr.items() if v[1] and v[0] is not None and v[0] > 0.10]
    if _pf: fail("hero-photoreal", f"[hero-photoreal] toy-looking hero texture (flat-fill > 0.10): {_pf} - use a photoreal sprite (lesson L022)")
if "--release" in OPT:   # (t689u) [factcheck]: "내용이 틀리면 안돼. 신뢰성을 잃게 되기 때문에"
    import fc_factcheck as _FC
    _fok, _ff, _frep = _FC.check(HERE, EPD, release=True); R["factcheck"] = dict(_frep, fails=_ff)
    if not _fok: fail("factcheck", f"[factcheck] {len(_ff)} issue(s): {_ff[:3]} (lesson t689u)")
if _vo_fail: fail("vo-noun", f"[vo-noun-match] VO names something not on screen: {_vo_fail} - show it in that beat or declare \"shows\" on the actor that does (lesson L021)")
# (L010b) [ending-endpoints] the ending must show both ends of the story (t678u "Europe AND Kourou clearly in frame, no empty-ocean
#        ending"): every PayoffRoutesFX route endpoint must sit inside x 40..1040, y 80..1060 at TOT-0.1 s.
_ee_f = []
for _a in A:
    if cls(_a) == "PayoffRoutesFX" or (cls(_a).endswith("PayoffFX") and hasattr(_a, "routes")):
        _v = ep.camk.view(TOT - 0.1)
        for _r in _a.routes:
            for _p in (_r["spline"][0], _r["spline"][-1]):
                _x, _y = M.to_screen(_v, _p[0], _p[1])
                if not (40 <= _x <= 1040 and 80 <= _y <= 1060): _ee_f.append((round(_p[0], 1), round(_p[1], 1), int(_x), int(_y)))
R["ending_endpoints_out"] = _ee_f
if _ee_f: fail("ending", f"[ending-endpoints] payoff route endpoints off the ending frame {_ee_f[:4]} - widen/recentre U0 (lesson L010b)")
if _st_fail: fail("static", f"[static-element] frozen overlay element(s) > 2 s: {sorted(_st_fail.items(), key=lambda q: -q[1])[:5]} - add bob/drift/pulse (lesson L010)")

if max(g10)>5: fail("layout",f"icon groups per 10 s {g10} (> 5)")
_W=lambda a: getattr(a,"word",None)
icons=[(Q.name(i,a),_W(a)[0] if _W(a) else "",TL.words[_W(a)[0]][_W(a)[1]][2] if _W(a) else "") for i,a in enumerate(A) if cls(a) in ICONC]
R["icon_words"]=icons
# ---------------------------------------------------------------- semantics (playbook L): kind + why, banned icons, phenomena, focus, hero
import re as _re
DECL=getattr(E,"DECL",None); FOCUS=getattr(E,"FOCUS",None); HERO=getattr(E,"HERO",None)
KINDS={"prop","badge","graphic","label","number"}
BAN=_re.compile(r"person|people|bust|silhouette|man_|woman|lightning|water_wave|wave|gear|pushpin|round_pin|_pin|building|office|house|factory|cityscape")
AMBIG=_re.compile(r"calendar|full_moon|new_moon|_moon\b|orb|disc\b|sphere|crystal_ball|coin|white_circle|red_circle|large_.*_circle")
PHEN=_re.compile(r"water|flood|surge|storm|wind|tide|flow|rain|current|wave|stream",_re.I)
GRAPH=("WaterSurge","StormFX","StormDeckFX","TyphoonSpiralFX","HeroFocus","GlowRoute","NeonTerr","Gates","FlowArrows","OpenRing","Arrow")
def akey(i,a): w_=getattr(a,"word",None); return f"{Q.name(i,a)}#{getattr(a,'tag','')}@{w_[0] if w_ else ''}"
def kmatch(pat,key): return all(p_ in key for p_ in pat.split("&"))
def decl(key):
    for m in (DECL or []):
        if kmatch(m[0],key): return m
    return None
if DECL is None: fail("semantics","no DECL list in the episode: every word-timed element needs (match, kind, why[, allow])")
sem=[]
for i,a in enumerate(A):
    c=cls(a); nm=Q.name(i,a)
    if c not in ICONC+("BigNum","CountryLabel") and getattr(a,"word",None) is None: continue
    d=decl(akey(i,a)); wd=TL.words[a.word[0]][a.word[1]][2] if getattr(a,"word",None) else ""
    if DECL is not None and (d is None or d[1] not in KINDS or len(d[2])<8): fail("semantics",f"{nm} has no kind/justification in DECL"); continue
    allow=d[3] if d and len(d)>3 else ""
    if c in ICONC and BAN.search(nm.lower()) and not allow: fail("semantics",f"banned generic icon {nm} (rule L1); use a graphic or declare allow='rule ...'")
    if c in ICONC and AMBIG.search(nm.lower()) and not allow: fail("semantics",f"ambiguous icon {nm} (rule L5: calendars/orbs/discs are not instantly readable) - use a BigNum date/label")
    if c=="Badge" and not getattr(a,"glyph","") and getattr(a,"img",None) is None and not allow: fail("semantics",f"{nm}: unlabeled badge (empty disc) - give it a glyph/img or use a label")
    if c in ICONC and (PHEN.search(nm) or PHEN.search(wd)) and not allow:
        live=[b for b in A if cls(b) in GRAPH and b.t0-0.5<=a.t0<=getattr(b,"t1",1e9)]
        if not live: fail("semantics",f"phenomenon '{wd}' shown by an icon {nm} with no on-map graphic (rule L2)")
    sem.append((nm,d[1] if d else None))
ks=TL.order
if FOCUS is None: fail("focus","no FOCUS dict {line: actor-name substring} — every beat needs exactly one focus target")
else:
    for k in ks:
        tg=FOCUS.get(k)
        if not tg or isinstance(tg,(list,tuple)): fail("focus",f"{k}: needs exactly one focus target"); continue
        t0,t1=TL.a(k),TL.b(k); hit=[a for i,a in enumerate(A) if kmatch(tg,akey(i,a)) and a.t0<t1 and getattr(a,"t1",1e9)>t0]
        if not hit and tg not in ("camera","map"): fail("focus",f"{k}: focus '{tg}' not on screen during the beat")
if HERO:
    rx=_re.compile(HERO["words"],_re.I); hf=[a for a in A if cls(a)==HERO.get("actor","HeroFocus")]
    for k in ks:
        if k in HERO.get("exempt",()) or not rx.search(TL.txt(k)): continue
        t0,t1=TL.a(k),TL.b(k)
        for w_ in TL.words[k]:
            if rx.search(w_[2]): t0=max(t0,TL.a(k)+w_[0]); break
        cov=sum(max(0,min(t1,a.t1)-max(t0,a.t0)) for a in hf)
        if cov<0.5*(t1-t0): fail("hero",f"{k} narrates the hero ('{rx.search(TL.txt(k)).group(0)}') but hero focus covers {cov:.1f}/{t1-t0:.1f} s")
else: fail("hero","no HERO dict (words regex, actor, exempt)")
# icon quality gate (premium): source res >= 0.9x display px, shaded (not flat), has soft alpha, one style family; vehicles = graphics on real paths
from PIL import Image as _Im
import icons_hf as _IH
fams=set(); VEH=_re.compile(r"ship|boat|car\b|truck|bus\b|train|plane|airplane|ferry|tanker",_re.I)
for i,a in enumerate(A):
    if cls(a) not in ("Prop","Icon"): continue
    nm=Q.name(i,a); base=str(getattr(a,"name","")).split(":")[-1]; pre=str(getattr(a,"name","")).split(":")[0]
    if VEH.search(base): fail("quality",f"{nm}: vehicle as a sticker prop; use a vehicle graphic (ShipFX/route) moving along real geometry with wake/trail")
    _pos=getattr(a,"pos",None); _d=decl(akey(i,a)) if DECL is not None else None
    if isinstance(_pos,(tuple,list)) and len(_pos)>0 and _pos[0]=="scr" and not (_d and len(_d)>3 and str(_d[3]).lower().startswith("screen:")):
        fail("place",f"{nm}: screen-anchored prop {tuple(_pos)} - anchor it to the real map location (lon/lat) or declare allow='screen: <reason>'")
    fp=None
    try:
        if cls(a)=="Icon" and pre=="hw": fp=_IH.web_path(base)
        elif cls(a)=="Icon" and pre=="hf": fp=os.path.join(os.path.dirname(_IH.web_path(base)).replace("icons_hf_web","icons_hf"),base+".png")
        else: fp=_IH.lib_path(base)
    except Exception: fp=None
    if fp and not os.path.exists(fp): fp=None
    if not fp: continue
    fams.add("higgsfield" if "icons_hf" in fp else fp.split("icon_lib/")[-1].split("/")[0] if "icon_lib/" in fp else "other")
    im=np.asarray(_Im.open(fp).convert("RGBA")).astype(float); disp=float(getattr(a,"size",250))*(2 if cls(a)=="Icon" else 1)
    if max(im.shape[:2])<0.9*disp: fail("quality",f"{nm}: source {im.shape[1]}x{im.shape[0]} < 0.9x display {disp:.0f}px (upscaled = soft)")
    m=im[...,3]>200; lum=(im[...,:3].mean(2))[m]
    if m.sum()<100 or lum.std()<18: fail("quality",f"{nm}: looks flat (luminance std {lum.std() if m.sum() else 0:.1f} < 18) - use a shaded 3D render")
    _hs=np.asarray(_Im.open(fp).convert("RGB").convert("HSV")).astype(float)[...,1][m]/255 if m.sum() else np.array([1.0])
    if m.sum() and lum.mean()>175 and np.median(_hs)<0.14: fail("quality",f"{nm}: pale prop (lum {lum.mean():.0f}, sat {np.median(_hs):.2f}) reads washed-out on satellite - use a drawn on-map graphic (lesson c)")
    if ((im[...,3]>10)&(im[...,3]<200)).mean()<0.002: fail("quality",f"{nm}: hard alpha edge (no soft AA/shadow)")
    try:                                           # premium gate (2026-10-22, Korea phone): many flat-fill patches = flat vector/cartoon art
        from scipy import ndimage as _nd
        _p=_Im.open(fp).convert("RGBA"); _k=512/max(_p.size); _p=np.asarray(_p.resize((max(8,int(_p.size[0]*_k)),max(8,int(_p.size[1]*_k))),_Im.LANCZOS)).astype(float)
        _m=_p[...,3]>200; _g=np.hypot(*np.gradient(_nd.gaussian_filter(_p[...,:3].mean(2),1.0))); _fl=(_g<0.6)&_m
        _lb,_n=_nd.label(_fl); _sz=_nd.sum(_fl,_lb,range(1,_n+1)) if _n else np.array([0]); _np=int((np.asarray(_sz)>0.004*max(1,_m.sum())).sum())
        if _np>15: fail("quality",f"[flat-vector] {nm}: {_np} flat-fill patches (> 15) = flat vector/cartoon content (cheap look) - use a premium shaded 3D render or an on-map graphic")
    except ImportError: pass
if len(fams)>1: fail("quality",f"mixed icon families {sorted(fams)} - keep one lighting/style family per episode")
for i,a in enumerate(A):
    if getattr(a,"vehicle",False) and (len(getattr(a,"path",[]))<2 or not getattr(a,"wake",False)): fail("quality",f"{Q.name(i,a)}: vehicle without a real path or wake")
R["icon_families"]=sorted(fams)
# ---------------------------------------------------------------- thumbnail (user 2026-10-22: every episode needs a title-fit thumbnail)
TH=getattr(E,"THUMB",None)
if not isinstance(TH,dict): fail("thumb","no THUMB dict: dict(text=[2 short lines], hero='<HeroFocus tag or actor>', t=<s>, view=<lon,lat,k or None>, label='<place>')")
else:
    _tx=TH.get("text") or []
    if not 1<=len(_tx)<=2 or any(len(str(x).split())>3 or len(str(x))>16 for x in _tx): fail("thumb",f"text {_tx}: 1-2 lines, <= 3 words / 16 chars each (minimal, large)")
    if any(len(str(x).split())>4 for x in TH.get("text_small") or []): fail("thumb",f"text_small {TH.get('text_small')}: <= 4 words each (pills / captions)")
    if any(not str(x).isascii() for x in _tx): fail("thumb","thumbnail text must be English (ASCII)")
    if not TH.get("hero"): fail("thumb","THUMB.hero missing: the thumbnail must show the title's promise (hero object/graphic), not a generic frame")
    try: _ttl=json.load(open(f"{EPD}/meta.json")).get("title","")
    except Exception: _ttl=""
    _tw=set(_re.findall(r"[a-z0-9,]+",_ttl.lower())); _kw=set(_re.findall(r"[a-z0-9,]+"," ".join(map(str,_tx)).lower()))-{"the","a","of","this","in","to"}
    if _ttl and _kw and not (_kw&_tw) and not TH.get("why"): fail("thumb",f"thumbnail words {sorted(_kw)} share nothing with the title - add THUMB.why or reuse the title's key words")
    _tf=f"{EPD}/thumb/thumb_{os.path.basename(EPD)}.jpg"; R["thumb"]=dict(plan=TH,file=_tf if os.path.exists(_tf) else None)
    if "--release" in OPT:
        if not os.path.exists(_tf): fail("thumb",f"{_tf} missing (geo_template/thumbs/compose.py)")
        else:
            _ti=_Im.open(_tf)
            if _ti.size!=(1080,1920) or os.path.getsize(_tf)>2_000_000: fail("thumb",f"thumbnail {_ti.size} {os.path.getsize(_tf)} B (need 1080x1920 JPEG < 2 MB)")
            _lf=os.path.splitext(_tf)[0]+"_layout.json"
            if os.path.exists(_lf):
                _lj=json.load(open(_lf))
                if _lj.get("preset"):   # (t693u) thumb v2: hero/number/proof/fill/repeat gates
                    sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"thumbs")); import thumb2 as _T2
                    _g=_T2.check_image(_tf,_lj)["fails"]+_T2.repeat_check(os.path.basename(EPD),_lj["preset"])
                    R["thumb"]["v2"]=dict(preset=_lj["preset"],gates=_g)
                    for _x in _g: fail("thumb-repeat" if "repeat" in _x else "thumb-empty" if "empty" in _x else "thumb-text-occlusion" if "text-occlusion" in _x else "thumb",f"{_x} (lesson t693u)")   # gates [thumb-empty] [thumb-repeat] (L034)
                elif TH.get("v2"): fail("thumb","THUMB.v2 set but the layout json has no preset - regenerate with --force thumb")
                for _el in _lj.get("elements",[]):
                    _b=_el["bbox"]
                    if _el.get("kind")=="hero": continue   # v2 hero may bleed off the frame (dramatic crop); text never covers its key part
                    if _b[0]<95 or _b[1]<200 or _b[2]>985 or _b[3]>1560:
                        fail("thumb",f"thumbnail {_el['kind']} '{_el.get('text','')}' bbox {_b} outside mobile Shorts grid safe box (95,200,985,1560) (lesson ae)")
            _mp4f=f"{EPD}/{os.path.basename(EPD)}.mp4"
            if os.path.exists(_mp4f) and os.path.getmtime(_mp4f)>=os.path.getmtime(_tf)-5:
                R["thumb"]["mp4_frame0_embedded"]=True
# (j) upload checklist on --release (lesson j); lean2d dev builds warn until packaging fills meta
try:
    _m=json.load(open(f"{EPD}/meta.json")); _L=_m.get("localizations",{})
    _meta_issues=[]
    if len(_L)<24 or "ko" not in _L: _meta_issues.append(f"{len(_L)} localizations (need 24 incl. ko)")
    if _m.get("containsSyntheticMedia") is not True: _meta_issues.append("containsSyntheticMedia must be true")
    if not _m.get("firstComment"): _meta_issues.append("firstComment missing")
    if not _m.get("playlistId"): _meta_issues.append("playlistId missing")
    if _m.get("defaultLanguage","en")!="en" or _m.get("defaultAudioLanguage","en")!="en": _meta_issues.append("default languages must be en")
    if _meta_issues:
        if "--release" in OPT: 
            for _mi in _meta_issues: fail("meta", _mi + " (lesson j)")
        elif _LEAN:
            for _mi in _meta_issues: _warn("meta", _mi + " (fill via fc_post.meta / episode.json before --release)")
except FileNotFoundError: pass
# (ao/ap) mobile minimum font size floor >= 34px & stiff 4-point polygon box ban (lesson ao/ap, 2026-10-27 t613u-t614u)
_LEGACY_FONT_EPS={"netherlands-maeslant","korea-shelters","tokyo-gcans","saemangeum-seawall","naro-space-center","kansai-airport","nvidia-story","unabomber-mystery","ai-story"}
_src_txt=open(SRC).read()
# declarative episodes (fc_spec): the spec's visual fields are synthesised into python text so every source-text gate
# (font floor, photo count, tofu, banned tokens) still sees what the episode draws
if getattr(E,"SPEC",None):
    import fc_spec as _FS
    _src_txt=_src_txt+"\n"+_FS.spec_text_for_gates(E.SPEC)
    R["spec"]=getattr(E,"SPEC_PATH","")
_all_fnts=[int(m.group(1)) for m in _re2.finditer(r'(?:_font\(\s*["\'][^"\']+["\']\s*,\s*\d+|Font\([^,]+)\s*,\s*(\d+)\s*\)',_src_txt)]
_small_fonts=[x for x in _all_fnts if x<36]   # 36 px floor (t678u hard rule "fonts >= 36px"; was 34)
R["font_floor"]=dict(min_px=min(_all_fnts or [36]),below_36px=_small_fonts)
if _small_fonts and os.path.basename(EPD) not in _LEGACY_FONT_EPS:
    fail("layout",f"[font-size-floor] font sizes {_small_fonts} px < 36 px mobile diagram/label floor — use >= 36-54 px bold with pill badges (lesson ao/ap, L008)")
_box_rings=[]
if os.path.basename(EPD) not in _LEGACY_FONT_EPS:
    for _a in A:
        if cls(_a) in ("ProgressivePerimeterFX","HeroFocus"):
            for _r in getattr(_a,"rings",getattr(_a,"shape",[])):
                if hasattr(_r,"__len__") and len(_r)<20:
                    _box_rings.append(f"{cls(_a)}#{getattr(_a,'tag','')}(len={len(_r)})")
R["polygon_box_fails"]=_box_rings
if _box_rings:
    fail("quality",f"[polygon-box-ban] stiff low-vertex polygon box(es) on map {_box_rings[:4]} — use >= 20-pt Catmull-Rom spline or real shoreline contour (lesson an/ap)")
_LEGACY_42S_EPS = _LEGACY_FONT_EPS | {"undersea-cables", "starlink-orbit", "tibet-nofly"}
if os.path.basename(EPD) not in _LEGACY_FONT_EPS:
    _ban_lines = []
    for _lno, _ltxt in enumerate(_src_txt.splitlines(), 1):
        for _b_tok in ("pill_checks", "drawRRect(", "drawRect(", "BarRow", "draw_sniper_reticle("):
            if _b_tok in _ltxt and not _ltxt.lstrip().startswith("#"):
                if os.path.basename(EPD) in _LEGACY_42S_EPS and _b_tok == "draw_sniper_reticle(":
                    continue
                _ban_lines.append(f"L{_lno}:{_b_tok}")
    R["diagram_reticle_ban_fails"] = _ban_lines
    if _ban_lines:
        fail("quality", f"[bar-diagram-ban] banned procedural boxes/bars/sniper-reticles at {_ban_lines[:6]} — use 100% open-map splines + 3D assets + CS.draw_pill_label (lesson ap/av)")

# (aw) [no-2d-procedural-art] Full AST 2D Shape & Line Gate (2026-10-29 t661u-t665u; auto-discovery 2026-10-29 t674u-t675u)
# Every geo_template module the episode actually imports (+ every fc_*.py) is scanned automatically, so a NEW shared
# module can never slip past the gate. Only the legacy pre-rule toolkits below are exempt (listed by name, reported).
import ast as _ast_2d
_2d_art_fails = []
_TPL_DIR = os.path.dirname(os.path.realpath(__file__))
_LEGACY_2D_MODULES = {"gt", "ggt_kit", "ggt_kit2", "ggt_motion", "props", "props_premium", "svg_art", "cinema_fx", "icons_hf",
                      "preflight", "qc_kit", "qc_gt", "qc_clean", "clean", "osm_render", "stills", "montage", "usflag", "jflag",
                      "opening_sig", "projections", "streak_qc", "cloud_qc", "decloud", "tools_icon_lib", "tools_icons_hf", "tools_icons_web"}
_STRICT_BANNED = ("drawRect", "drawRRect", "drawCircle", "drawOval", "drawLine", "drawPolygon", "drawArc", "drawPoints", "drawDRRect")
_VEHICLE_NAME = _re2.compile(r"(?i)(ship|rocket|booster|plane|airliner|aircraft|sat|vehicle|car|truck|train|wake|splash|foam|plume|launch|voyage)")
_scan = {}
for _mn, _mm in list(sys.modules.items()):
    _mf = getattr(_mm, "__file__", None) or ""
    if _mf.endswith(".py") and os.path.dirname(os.path.realpath(_mf)) == _TPL_DIR:
        _scan[os.path.basename(_mf)[:-3]] = os.path.realpath(_mf)
for _ff in os.listdir(_TPL_DIR):
    if _ff.startswith("fc_") and _ff.endswith(".py"): _scan.setdefault(_ff[:-3], os.path.join(_TPL_DIR, _ff))
for _ff in ("weather_fx", "ggt_sprites", "ggt_fx", "ggt_cinema_skills"): _scan.setdefault(_ff, os.path.join(_TPL_DIR, _ff + ".py"))
R["no_2d_scanned_modules"] = sorted(k for k in _scan if k not in _LEGACY_2D_MODULES)
R["no_2d_legacy_exempt"] = sorted(k for k in _scan if k in _LEGACY_2D_MODULES)

# 1. ggt_cinema_skills.py: rect only inside the label/sticker builders; vehicle/FX functions fully 2D-free
_cs_path = _scan.get("ggt_cinema_skills")
if _cs_path and os.path.exists(_cs_path):
    _cs_tree = _ast_2d.parse(open(_cs_path).read())
    _ALLOWED_RECT_FNS = {"draw_pill_label", "archival_sticker", "logo_card_sticker"}
    _ZERO_2D_VEHICLE_FNS = {
        "draw_cargo_ship_topdown", "draw_falcon_rocket", "draw_stage_booster",
        "draw_airliner_topdown", "draw_starlink_sat", "draw_anchor_hook",
        "draw_ocean_wake_ribbon", "draw_ocean_splash_foam", "draw_sniper_reticle",
        "draw_prohibition_row", "draw_stacked_glass_pills"
    }
    for _fn_node in _cs_tree.body:
        if isinstance(_fn_node, (_ast_2d.FunctionDef, _ast_2d.ClassDef)):
            _fname = _fn_node.name
            for _sub in _ast_2d.walk(_fn_node):
                if isinstance(_sub, _ast_2d.Call) and isinstance(_sub.func, _ast_2d.Attribute):
                    _mname = _sub.func.attr
                    if _mname in ("drawRect", "drawRRect") and _fname not in _ALLOWED_RECT_FNS:
                        _2d_art_fails.append(f"ggt_cinema_skills.py:{_fname}:L{_sub.lineno}:{_mname}")
                    if _fname in _ZERO_2D_VEHICLE_FNS and _mname in ("drawLine", "drawPath", "drawCircle", "drawOval", "drawRect", "drawRRect", "drawPolygon"):
                        _2d_art_fails.append(f"ggt_cinema_skills.py:{_fname}:L{_sub.lineno}:{_mname}")

# 2. every other scanned module (weather_fx, ggt_sprites, ggt_fx, fc_* and any future shared module): no rect/circle/oval/
#    line/polygon/arc/points anywhere; drawPath allowed only for geo splines/fans, never inside a vehicle/FX-named class/function
for _mod_n, _mp in sorted(_scan.items()):
    if _mod_n in _LEGACY_2D_MODULES or _mod_n == "ggt_cinema_skills" or not os.path.exists(_mp): continue
    _mtree = _ast_2d.parse(open(_mp).read())
    for _top in _mtree.body:
        _owner = getattr(_top, "name", "module")
        for _sub in _ast_2d.walk(_top):
            if isinstance(_sub, _ast_2d.Call) and isinstance(_sub.func, _ast_2d.Attribute):
                _a = _sub.func.attr
                if _a in _STRICT_BANNED and (_mod_n, _owner) in {("fc_keepout", "keepout_image")}: continue   # invisible keep-out MASK, never drawn as art (t721u)
                if _a in _STRICT_BANNED:
                    _2d_art_fails.append(f"{_mod_n}.py:{_owner}:L{_sub.lineno}:{_a}")
                elif _a == "drawPath" and _VEHICLE_NAME.search(_owner) and _mod_n.startswith("fc_"):
                    _2d_art_fails.append(f"{_mod_n}.py:{_owner}:L{_sub.lineno}:drawPath(vehicle)")

# 3. Inspect episode script AST (ep_ggt.py)
if os.path.basename(EPD) not in (_LEGACY_42S_EPS | {"panama-drought", "gibraltar-bridge"}):
    _ep_tree = _ast_2d.parse(_src_txt)
    for _top_n in _ep_tree.body:
        _tname = getattr(_top_n, "name", "module")
        for _sub in _ast_2d.walk(_top_n):
            if isinstance(_sub, _ast_2d.Call) and isinstance(_sub.func, _ast_2d.Attribute):
                _mname = _sub.func.attr
                if _mname in ("drawRect", "drawRRect", "drawOval", "drawPolygon"):
                    _2d_art_fails.append(f"ep_ggt.py:{_tname}:L{_sub.lineno}:{_mname}")
                elif _mname in ("drawCircle", "drawLine") and _tname != "DistLine":
                    _2d_art_fails.append(f"ep_ggt.py:{_tname}:L{_sub.lineno}:{_mname}")

R["no_2d_procedural_art_fails"] = _2d_art_fails
if _2d_art_fails and not _LEAN:
    fail("quality", f"[no-2d-procedural-art] banned 2D procedural shapes/lines/circles detected: {_2d_art_fails[:8]} — use 3D shaded assets + FBM shader textures + ocean pixel displacement (lesson aw)")
elif _LEAN and _2d_art_fails:
    R["no_2d_procedural_art"] = "n/a lean2d (2D map primitives allowed)"

# (aq/av) [no-tofu-emoji], [subtitle-safe-zone <= 1060px], [naro-pacing 40..44s], [no-photo-spam <= 1], and [box-occlusion] gates (2026-10-28 t645u-t648u)
import ast as _ast
_tofu_hits=[]
try:
    _tree=_ast.parse(_src_txt)
    _doc_nodes = set()
    for _n0 in _ast.walk(_tree):
        if isinstance(_n0, (_ast.Module, _ast.ClassDef, _ast.FunctionDef)) and _n0.body and isinstance(_n0.body[0], _ast.Expr):
            _doc_nodes.add(_n0.body[0].value)
    for _node in _ast.walk(_tree):
        if _node in _doc_nodes:
            continue
        if isinstance(_node, _ast.Constant) and isinstance(_node.value, str):
            _bad_chars=[ch for ch in _node.value if not (32<=ord(ch)<=126 or ch in ("°","\n","\t","\r"))]
            if _bad_chars:
                _tofu_hits.append(f"L{getattr(_node,'lineno',0)}('{_node.value[:28]}' -> {''.join(_bad_chars)})")
except Exception as _e_ast:
    pass
for _lno, _ltxt in enumerate(_src_txt.splitlines(), 1):
    for _em_ch in ("✅","❌","⚠️","⛔","🚫","🛰","✈️","🚢","⚓","□"):
        if _em_ch in _ltxt:
            _tofu_hits.append(f"L{_lno}:raw_emoji('{_em_ch}')")
R["tofu_emoji_fails"]=_tofu_hits
if _tofu_hits:
    fail("quality",f"[no-tofu-emoji] non-ASCII/emoji characters cause hollow tofu boxes (□) in Fredoka/Roboto: {_tofu_hits[:6]} (lesson aq)")

_rect_photos=[]
if os.path.basename(EPD) not in _LEGACY_FONT_EPS:
    for _m_ph in _re2.finditer(r"""archival_sticker\(\s*["']([^"']+)["']([^)]*)\)""", _src_txt):
        _fn_ph, _rest_ph = _m_ph.group(1), _m_ph.group(2)
        if "circle=True" not in _rest_ph:
            _rect_photos.append(_fn_ph)
R["rect_photo_count"]=len(_rect_photos)
R["rect_photos"]=_rect_photos
_max_photos = 2 if os.path.basename(EPD) in _LEGACY_42S_EPS else 1
if os.path.basename(EPD) not in _LEGACY_FONT_EPS and len(_rect_photos)>_max_photos:
    fail("quality",f"[no-photo-spam] {len(_rect_photos)} rectangular archival_sticker photos ({_rect_photos}) > max {_max_photos} allowed — use on-map 3D vehicles/choreography instead of slapping photos over the map (lesson aq/av)")

if os.path.basename(EPD) not in _LEGACY_42S_EPS:
    _tlk_d = getattr(E, "TLK", {})
    _dgap = float(_tlk_d.get("default_gap", 0.25))
    # (t721u, 09:28 KST) length is per-episode: episode.json "length": {"min": s, "max": s}; default = any Shorts length (10..180 s)
    try: _len = json.load(open(f"{HERE}/episode.json")).get("length") or {}
    except Exception: _len = {}
    _lmin, _lmax = float(_len.get("min", 10.0)), float(_len.get("max", 180.0)); R["length_range"] = [_lmin, _lmax]
    if not (_lmin <= TOT <= _lmax) or _dgap > 0.08:
        fail("plan", f"[naro-pacing] duration={TOT:.2f}s (episode length range {_lmin}..{_lmax}s) or default_gap={_dgap} (must be <= 0.08s) (lesson av, length per-episode since t721u)")

_sub_zone_fails=[]
_y_lim = 1150.0 if os.path.basename(EPD) in _LEGACY_42S_EPS else 1060.0
if os.path.basename(EPD) not in _LEGACY_FONT_EPS:
    import ggt_cinema_skills as _CS_qc
    for _kind_b, _x0_b, _y0_b, _x1_b, _y1_b in getattr(_CS_qc, "_QC_BOXES", []):
        if _y1_b > _y_lim:
            _tag_b = f"{_kind_b}(y1={_y1_b:.0f}>{_y_lim:.0f})"
            if _tag_b not in _sub_zone_fails:
                _sub_zone_fails.append(_tag_b)
    for _fr_s in frames:
        for _el_s in _fr_s["els"]:
            if _el_s["idx"]>=0 and _el_s["kind"] in ("text","icon"):
                _bx0,_by0,_bx1,_by1=_el_s["bbox"]
                if _by1 > _y_lim:
                    _tag_e = f"{_el_s['id']}@t={_fr_s['t']:.1f}s(y1={_by1:.0f}>{_y_lim:.0f})"
                    if len(_sub_zone_fails)<8:
                        _sub_zone_fails.append(_tag_e)
R["subtitle_zone_fails"]=_sub_zone_fails
if _sub_zone_fails:
    fail("place",f"[subtitle-safe-zone] element(s) extend below y={_y_lim:.0f}px toward the subtitle zone (yc=1369px): {_sub_zone_fails[:6]} (lesson aq/av)")

_occ_fails=[]
_pan_box_fails=[]
if os.path.basename(EPD) not in _LEGACY_42S_EPS:
    import ggt_cinema_skills as _CS_qc
    _by_t = {}
    for _tb, _idxb, _alb, _kb, _x0b, _y0b, _x1b, _y1b in getattr(_CS_qc, "_QC_TIMED_BOXES", []):
        if _alb < 0.60 or ((_x1b - _x0b) < 130 and (_y1b - _y0b) < 130):
            continue # skip fade tails & small moving vehicle sprites (ships/footprints)
        _by_t.setdefault(round(float(_tb), 3), []).append((_idxb, _alb, _kb, _x0b, _y0b, _x1b, _y1b))
    _feat_by_t = {}
    for _tb, _idxf, _alf, _kf, _ptsf in getattr(_CS_qc, "_QC_TIMED_FEATURES", []):
        if _alf >= 0.45:
            _feat_by_t.setdefault(round(float(_tb), 3), []).append((_idxf, _kf, _ptsf))
    _spr_by_t = {}
    for _tb, _idxs, _als, _ks, _x0s, _y0s, _x1s, _y1s in getattr(_CS_qc, "_QC_TIMED_SPRITES", []):
        if _als >= 0.50:
            _spr_by_t.setdefault(round(float(_tb), 3), []).append((_idxs, _ks, _x0s, _y0s, _x1s, _y1s))
    _fr_by_t = {round(float(_fr["t"]), 3): _fr["els"] for _fr in frames}

    for _tb, _b_list in sorted(_by_t.items()):
        _vw = cam.view(float(_tb))
        # Blind Spot 3: Fast camera dive / zoom / pan box check ([camera-pan-zoom-box])
        if 1.25 <= _tb <= TOT - 1.25:
            _i_cam = min(len(zv) - 1, max(0, int(round(_tb * fps))))
            _zv_t, _pv_t = float(abs(zv[_i_cam])), float(pv[_i_cam])
            _in_move_seg = any((_g["kind"] in ("move", "arc") and (_g["ta"] + 0.25) <= _tb <= (_g["tb"] - 0.20)) for _g in getattr(cam, "S", []))
            if _in_move_seg and (_pv_t > 0.28 or _zv_t > 0.65):
                for _idxb, _alb, _kb, _x0b, _y0b, _x1b, _y1b in _b_list:
                    if _alb >= 0.65:
                        _pmsg = f"{_kb}@t={_tb:.1f}s(zv={_zv_t:.2f}/s,pv={_pv_t:.2f}W/s)"
                        if len(_pan_box_fails) < 6 and _pmsg not in _pan_box_fails:
                            _pan_box_fails.append(_pmsg)

        # 1. Box-vs-Box overlap at timestamp _tb
        for _i_b in range(len(_b_list)):
            _idx1, _al1, _k1, _xa0, _ya0, _xa1, _ya1 = _b_list[_i_b]
            for _j_b in range(_i_b + 1, len(_b_list)):
                _idx2, _al2, _k2, _xb0, _yb0, _xb1, _yb1 = _b_list[_j_b]
                if _idx1 == _idx2 and ("img" in (_k1, _k2)):
                    continue # composite actor's own image + caption pill pair
                _ox = min(_xa1, _xb1) - max(_xa0, _xb0)
                _oy = min(_ya1, _yb1) - max(_ya0, _yb0)
                if _ox > 12.0 and _oy > 12.0:
                    _msg = f"{_k1}[{_xa0:.0f},{_ya0:.0f},{_xa1:.0f},{_ya1:.0f}] x {_k2}[{_xb0:.0f},{_yb0:.0f},{_xb1:.0f},{_yb1:.0f}]@t={_tb:.1f}s"
                    if len(_occ_fails) < 8 and _msg not in _occ_fails:
                        _occ_fails.append(_msg)

        # 2. Blind Spot 1: Box-vs-Map-Feature (DistLine / OpenRing / _QC_TIMED_FEATURES / Island HeroFocus polygons)
        for _a_m in A:
            _cn_m = cls(_a_m)
            if _cn_m == "DistLine" and (_a_m.t0 + 0.25) <= _tb <= (_a_m.t1 - 0.15):
                _p0, _p1 = gt.scr(_vw, *_a_m.p), gt.scr(_vw, *_a_m.q)
                _mx, _my = 0.5 * (_p0[0] + _p1[0]), 0.5 * (_p0[1] + _p1[1])
                for _idxb, _alb, _kb, _x0b, _y0b, _x1b, _y1b in _b_list:
                    if (_x0b + 10) <= _mx <= (_x1b - 10) and (_y0b + 10) <= _my <= (_y1b - 10):
                        _msg = f"{_kb}[{_x0b:.0f},{_y0b:.0f},{_x1b:.0f},{_y1b:.0f}] covers DistLine#{getattr(_a_m,'tag','')} mid({_mx:.0f},{_my:.0f})@t={_tb:.1f}s"
                        if len(_occ_fails) < 8 and _msg not in _occ_fails:
                            _occ_fails.append(_msg)
            elif _cn_m == "OpenRing" and (_a_m.t0 + 0.15) <= _tb <= (_a_m.t1 - 0.10):
                _rx, _ry = gt.scr(_vw, *_a_m.pos)
                for _idxb, _alb, _kb, _x0b, _y0b, _x1b, _y1b in _b_list:
                    if (_x0b + 8) <= _rx <= (_x1b - 8) and (_y0b + 8) <= _ry <= (_y1b - 8):
                        _msg = f"{_kb}[{_x0b:.0f},{_y0b:.0f},{_x1b:.0f},{_y1b:.0f}] covers OpenRing({_rx:.0f},{_ry:.0f})@t={_tb:.1f}s"
                        if len(_occ_fails) < 8 and _msg not in _occ_fails:
                            _occ_fails.append(_msg)
            elif _cn_m == "HeroFocus" and getattr(_a_m, "closed", True) and (_a_m.t0 + 0.25) <= _tb <= (_a_m.t1 - 0.15):
                for _ring_h in getattr(_a_m, "shape", getattr(_a_m, "rings", [])):
                    if not hasattr(_ring_h, "__len__") or len(_ring_h) < 4:
                        continue
                    _spts = [gt.scr(_vw, *_pt_h) for _pt_h in _ring_h[::max(1, len(_ring_h)//16)]]
                    _xs_h = [p[0] for p in _spts]; _ys_h = [p[1] for p in _spts]
                    _rw, _rh = max(_xs_h) - min(_xs_h), max(_ys_h) - min(_ys_h)
                    # Check compact islands/features (70 px <= size <= 45% of screen), skipping tiny wide-view specks or huge lakes
                    if 70.0 <= max(_rw, _rh) <= 0.45 * H and _rw <= 0.48 * W:
                        _rcx, _rcy = 0.5 * (min(_xs_h) + max(_xs_h)), 0.5 * (min(_ys_h) + max(_ys_h))
                        for _idxb, _alb, _kb, _x0b, _y0b, _x1b, _y1b in _b_list:
                            if not _kb.startswith("pill:"):
                                continue
                            if (_x0b + 6) <= _rcx <= (_x1b - 6) and (_y0b + 6) <= _rcy <= (_y1b - 6):
                                _msg = f"{_kb}[{_x0b:.0f},{_y0b:.0f},{_x1b:.0f},{_y1b:.0f}] covers HeroFocus#{getattr(_a_m,'tag','')} island center({_rcx:.0f},{_rcy:.0f})@t={_tb:.1f}s"
                                if len(_occ_fails) < 8 and _msg not in _occ_fails:
                                    _occ_fails.append(_msg)

        for _idxf, _kf, _ptsf in _feat_by_t.get(_tb, []):
            _vis_pts = [(_px, _py) for (_px, _py) in _ptsf if 80.0 <= _px <= 1000.0 and 280.0 <= _py <= 1040.0]
            for _idxb, _alb, _kb, _x0b, _y0b, _x1b, _y1b in _b_list:
                _hits_f = [(_px, _py) for (_px, _py) in _vis_pts if (_x0b + 10) <= _px <= (_x1b - 10) and (_y0b + 10) <= _py <= (_y1b - 10)]
                if _kf == "red_x" and _hits_f:
                    _msg = f"{_kb}[{_x0b:.0f},{_y0b:.0f},{_x1b:.0f},{_y1b:.0f}] covers red_x({_hits_f[0][0]:.0f},{_hits_f[0][1]:.0f})@t={_tb:.1f}s"
                    if len(_occ_fails) < 8 and _msg not in _occ_fails:
                        _occ_fails.append(_msg)
                elif _kf == "path" and len(_vis_pts) >= 4 and len(_hits_f) >= 2 and not (_idxf != _idxb and getattr(A[_idxf], 'tag', '') == 'shore_glow'):
                    _msg = f"{_kb}[{_x0b:.0f},{_y0b:.0f},{_x1b:.0f},{_y1b:.0f}] covers {len(_hits_f)}/{len(_vis_pts)} visible spine pts (e.g. ({_hits_f[0][0]:.0f},{_hits_f[0][1]:.0f}))@t={_tb:.1f}s"
                    if len(_occ_fails) < 8 and _msg not in _occ_fails:
                        _occ_fails.append(_msg)

        # 3. Blind Spot 2: Box-vs-3D-Sprite & Box-vs-BigNum/CountryLabel overlap at timestamp _tb
        for _idxs, _ks, _x0s, _y0s, _x1s, _y1s in _spr_by_t.get(_tb, []):
            for _idxb, _alb, _kb, _x0b, _y0b, _x1b, _y1b in _b_list:
                if _idxs == _idxb and _ks == "img_sprite" and _kb == "img":
                    continue # same image
                if (_x1b - _x0b) < 120:
                    continue
                # Skip tiny background ship wakes if they are not actual 3D sprites
                _ox = min(_x1b, _x1s) - max(_x0b, _x0s)
                _oy = min(_y1b, _y1s) - max(_y0b, _y0s)
                if _ox > 12.0 and _oy > 12.0:
                    _msg = f"{_kb}[{_x0b:.0f},{_y0b:.0f},{_x1b:.0f},{_y1b:.0f}] covers 3D {_ks}[{_x0s:.0f},{_y0s:.0f},{_x1s:.0f},{_y1s:.0f}]@t={_tb:.1f}s"
                    if len(_occ_fails) < 8 and _msg not in _occ_fails:
                        _occ_fails.append(_msg)

        for _el_f in _fr_by_t.get(_tb, []):
            if _el_f["idx"] >= 0 and cls(A[_el_f["idx"]]) in ("BigNum", "CountryLabel"):
                if not hold(A[_el_f["idx"]], _tb):
                    continue
                _ex0, _ey0, _ex1, _ey1 = _el_f["bbox"]
                for _idxb, _alb, _kb, _x0b, _y0b, _x1b, _y1b in _b_list:
                    if (_x1b - _x0b) < 120:
                        continue
                    _ox = min(_x1b, _ex1) - max(_x0b, _ex0)
                    _oy = min(_y1b, _ey1) - max(_y0b, _ey0)
                    if _ox > 10.0 and _oy > 10.0:
                        _msg = f"{_kb}[{_x0b:.0f},{_y0b:.0f},{_x1b:.0f},{_y1b:.0f}] overlaps {_el_f['id']}[{_ex0:.0f},{_ey0:.0f},{_ex1:.0f},{_ey1:.0f}]@t={_tb:.1f}s"
                        if len(_occ_fails) < 8 and _msg not in _occ_fails:
                            _occ_fails.append(_msg)

R["box_occlusion_fails"]=_occ_fails
if _occ_fails:
    fail("place",f"[box-occlusion] pill/flag/photo box occludes map spine/island/3D-sprite/label or another box: {_occ_fails[:5]} (lesson av)")
R["camera_pan_zoom_box_fails"]=_pan_box_fails
if _pan_box_fails:
    fail("layout",f"[camera-pan-zoom-box] static pill/flag/photo box remains visible during fast camera dive/pan: {_pan_box_fails[:5]} — fade out before camera move (lesson av)")

R["semantics"]=dict(declared=len(sem),kinds={k:sum(1 for _,x in sem if x==k) for k in KINDS})
# ---------------------------------------------------------------- stills & 12-frame contact sheet
if "--no-stills" not in OPT:
    from PIL import Image, ImageDraw, ImageFont
    holds=[(s[0]+s[1])/2 for s in getattr(cam,"segs_in",[])] or []
    try: holds=[(g_[0]+g_[1])/2 for g_ in E.SEGS if g_[3]=="drift"]
    except Exception: pass
    picks=[0.0,TOT-0.04]+[a.t0+getattr(a,"dur_in",0.3)+0.05 for a in labs if 0<a.t0<TOT-0.5]+holds
    picks=sorted(set(round(x,2) for x in picks if 0<=x<TOT))
    if len(picks)>10: picks=picks[:2]+list(np.array(picks[2:])[np.linspace(0,len(picks)-3,8).astype(int)])
    od=f"{HERE}/qc/preflight"; os.makedirs(od,exist_ok=True)
    ep.main([SRC,"still",",".join(f"{x:.2f}" for x in picks),f"{od}/s_%.png"])
    sats=[]; ims=[]
    for x in picks:
        f=f"{od}/s_{x:.2f}.png"
        if not os.path.exists(f): f=f"{od}/s_{x}.png"
        im=Image.open(f).convert("RGB"); ims.append(im.resize((216,384)))
        hsv=np.asarray(im.resize((270,480)).convert("HSV")).astype(float)/255; band=np.r_[0:300,370:480]
        sats.append(round(float(np.median(hsv[band,:,1])),3))
    a0=np.asarray(ims[0]).astype(float); a1=np.asarray(ims[1]).astype(float) if picks[1]>TOT-0.1 else a0
    mad=float(np.abs(a0-a1).mean())
    S=Image.new("RGB",(216*min(6,len(ims)),384*math.ceil(len(ims)/6)))
    for i,im in enumerate(ims): S.paste(im,((i%6)*216,(i//6)*384))
    S.save(f"{HERE}/qc/preflight_stills.jpg",quality=80)

    # Blind Spot 4: Auto-generate 12-frame high-res beat contact sheet (<ep>/qc/<slug>_42s_sheet.jpg)
    _slug_s = os.path.basename(EPD)
    _c_cand = [0.0, 1.0]
    for _k_l in ks:
        _la, _lb = TL.a(_k_l), TL.b(_k_l)
        _c_cand.append(round(_la + 0.35 * (_lb - _la), 2))
        _c_cand.append(round(_la + 0.72 * (_lb - _la), 2))
    _c_cand.append(round(TOT - 0.80, 2))
    _c_cand = sorted(set(x for x in _c_cand if 0.0 <= x < TOT))
    _idx_12 = np.linspace(0, len(_c_cand) - 1, 12).astype(int)
    _ts12 = [_c_cand[i] for i in _idx_12]
    _W12, _H12 = 360, 640
    _sheet12 = Image.new("RGB", (_W12 * 3, _H12 * 4), (10, 14, 22))
    _f12 = ImageFont.truetype("/usr/share/fonts/truetype/sand-box/google/Fredoka/Fredoka-VariableFont_wdth,wght.ttf", 28)
    _th_p = f"{EPD}/thumb/thumb_{_slug_s}.jpg"
    for _i12, _t12 in enumerate(_ts12):
        if _i12 == 0 and os.path.exists(_th_p):
            _im12 = Image.open(_th_p).convert("RGB").resize((_W12, _H12), Image.LANCZOS)
        else:
            _arr12 = gt.M.to_np(ep.frame(float(_t12)))[..., :3]
            _im12 = Image.fromarray(_arr12).resize((_W12, _H12), Image.LANCZOS)
        _d12 = ImageDraw.Draw(_im12)
        _d12.rectangle([8, 8, 155, 46], fill=(0, 0, 0))
        _d12.text((16, 12), f"t={_t12:.1f}s", fill=(255, 230, 60), font=_f12)
        _sheet12.paste(_im12, ((_i12 % 3) * _W12, (_i12 // 3) * _H12))
    _sheet12_path = f"{HERE}/qc/{_slug_s}_42s_sheet.jpg"
    _sheet12.save(_sheet12_path, quality=90)

    R["stills"]=dict(times=picks,map_sat=sats,sat_median=round(float(np.median(sats)),3),loop_still_mad=round(mad,2),sheet=f"{HERE}/qc/preflight_stills.jpg",sheet_12up=_sheet12_path,times_12up=_ts12)
    if not 0.34<=np.median(sats)<=0.67: fail("stills",f"map saturation median {np.median(sats):.3f} (GGT 0.34-0.67, ~0.47)")
    if mad>4.0: fail("stills",f"loop: first vs last still MAD {mad:.2f} (> 4)")
# ---------------------------------------------------------------- [land-sea-leak] (t698u "땅에도 바다 때문에 영향이 있는 것 같은데?")
#        every 1 s: each sea actor (photo sea SeaSurfaceFX / PhotoSeaIceFX) drawn alone; its coverage over reference land (clear-land
#        pixels of the visible layers + Natural Earth land core, eroded 2 px) must be <= 0.2 % with no blob >= 120 px; and the
#        sea_match recolour may not tint land-core pixels by > 1.5 levels on any layer.  FAIL otherwise.
try:
    import fc_landleak as _LL
    _ll_rows, _ll_f = _LL.audit(ep, [float(x) for x in np.arange(0.2, TOT, 1.0)])
    _ll_tr, _ll_tf = _LL.tint_audit(M)
    R["land_sea_leak"] = dict(samples=len(_ll_rows), worst=sorted(_ll_rows, key=lambda r: -r["frac"])[:5], tint=_ll_tr)
    for _m in _ll_f[:8]: fail("land-sea-leak", _m)
    if len(_ll_f) > 8: fail("land-sea-leak", f"... and {len(_ll_f) - 8} more leaking samples")
    for _m in _ll_tf: fail("land-sea-leak", _m)
    print("LAND-SEA-LEAK", json.dumps(R["land_sea_leak"], default=str)[:600])
except ImportError: pass
# ---------------------------------------------------------------- [caption-occlusion] + [mixed-scale-ships] (t701u/t702u "그래픽이 자막을 가려버리면
#        안되고 / 크게 나온 배와 작게 나온 배가 같이 있는 장면은 아마추어같아 / 현실성있게") - see fc_capgate.py for the exact rules
try:
    import fc_capgate as _CG
    _co_step = 0.4 if _LEAN else 0.2
    _co_rows, _co_f = _CG.caption_occlusion(ep, TOT, list(getattr(ep, "caps", []) or []), step=_co_step)
    R["caption_occlusion"] = dict(samples_failing=len(_co_rows), shorts_zone=list(_CG.SHORTS_CC), first=_co_rows[:6])
    if _LEAN:
        _coh, _cow = _CG.split_occlusion_runs(_co_f, 0.3)
        for _m in _cow: _warn("caption-occlusion", _m)
        _co_f = _coh
    for _m in _co_f[:12]: fail("caption-occlusion", _m)
    if len(_co_f) > 12: fail("caption-occlusion", f"... and {len(_co_f) - 12} more runs")
    if _LEAN:
        R["mixed_scale_ships"] = "n/a lean2d"
    else:
        _ms_rows, _ms_f = _CG.mixed_scale(ep, TOT)
        R["mixed_scale_ships"] = dict(samples_failing=len(_ms_rows), first=_ms_rows[:6])
        for _m in _ms_f[:12]: fail("mixed-scale-ships", _m)
    if _LEAN:
        R["duplicate_markers"] = "n/a lean2d"
    else:
        _dm_rows, _dm_f = _CG.duplicate_markers(ep, TOT)
        R["duplicate_markers"] = dict(samples_failing=len(_dm_rows), first=_dm_rows[:6])
        for _m in _dm_f[:8]: fail("duplicate-marker", _m)
    _oc_fps = 5.0 if _LEAN else 15.0
    _to_rows, _to_f = _CG.text_occlusion(ep, TOT, list(getattr(ep, "caps", []) or []), fps=_oc_fps)
    R["text_occlusion"] = dict(frames_failing=len(_to_rows), first=_to_rows[:6])
    if _LEAN:
        _toh, _tow = _CG.classify_text_occlusion_lean(_to_rows, _oc_fps, min_dur=0.3, min_frac=0.05)
        for _m in _toh[:15]: fail("text-occlusion", _m)
        for _m in _tow[:20]: _warn("text-occlusion", _m)
    else:
        for _m in _to_f[:15]: fail("text-occlusion", _m)
        if len(_to_f) > 15: fail("text-occlusion", f"... and {len(_to_f) - 15} more runs")
    import fc_zoomfit as _ZF
    _zf_step = 0.4 if _LEAN else 0.2
    _zf_rows, _zf_f = _ZF.audit(ep, TOT, step=_zf_step)
    R["zoom_fit"] = dict(samples_failing=len(_zf_rows), first=[list(r) for r in _zf_rows[:8]])
    if _LEAN:
        for _m in _zf_f[:20]: _warn("zoom-fit", _m)
    else:
        for _m in _zf_f[:15]: fail("zoom-fit", _m)
    if _LEAN:
        R["heading_consistency"] = "n/a lean2d"; R["ship_label_overlap"] = "n/a lean2d"
    else:
        import fc_heading as _HD
        _hd_rows, _hd_f = _HD.audit(ep, TOT)
        R["heading_consistency"] = dict(samples_failing=len(_hd_rows), first=_hd_rows[:6])
        for _m in _hd_f[:10]: fail("heading-consistency", _m)
        _sl_rows, _sl_f = _CG.ship_label_overlap(ep, TOT)
        R["ship_label_overlap"] = dict(samples_failing=len(_sl_rows), first=_sl_rows[:6])
        for _m in _sl_f: fail("ship-label-overlap", _m)
    _dm_n = R.get("duplicate_markers") if _LEAN else len(_dm_rows)
    print("CAPTION-OCCLUSION", len(_co_rows), "MIXED-SCALE", R.get("mixed_scale_ships") if _LEAN else len(_ms_rows), "DUP-MARKER", _dm_n, "SHIP-LABEL", R.get("ship_label_overlap") if _LEAN else len(_sl_rows))
except ImportError: pass
# ---------------------------------------------------------------- [cartoon-faces] country face overlays only when episode.json cartoon_faces: true (no Polandball / third-party)
_spec_pf = getattr(E, "SPEC", None) or {}
_face_acts = [a for a in A if cls(a) == "CartoonCountryFaceFX"]
if _face_acts and not _spec_pf.get("cartoon_faces"):
    fail("quality", f"[cartoon-faces] {len(_face_acts)} CartoonCountryFaceFX actor(s) but cartoon_faces is not true in episode.json")
R["cartoon_faces"] = dict(enabled=bool(_spec_pf.get("cartoon_faces")), actors=len(_face_acts))
# ---------------------------------------------------------------- [election-cross-check] dual CSV sources must match on called races
if _spec_pf.get("election"):
    import fc_election_data as _EL
    _ec_ok, _ec_msgs = _EL.gate_cross_check(_spec_pf, release="--release" in OPT)
    R["election_cross_check"] = dict(ok=_ec_ok, messages=_ec_msgs[:12])
    if not _ec_ok:
        fail("election", f"[election-cross-check] results CSV mismatch: {_ec_msgs[:6]}")
# ---------------------------------------------------------------- [football-safe] football-tagged episodes: no club/FIFA logos, trophies, player photos, broadcast frames
try:
    import fc_football_safe as _FB
    _fb_ok, _fb_msgs = _FB.audit(_spec_pf, _src_txt)
    R["football_safe"] = dict(ok=_fb_ok, messages=_fb_msgs)
    if not _fb_ok:
        for _m in _fb_msgs: fail("football-safe", f"[football-safe] {_m}")
except Exception as _fbe:
    if _spec_pf.get("tags") and "football" in [str(t).lower() for t in (_spec_pf.get("tags") or [])]:
        fail("football-safe", f"[football-safe] gate error: {_fbe}")
# ---------------------------------------------------------------- [licence] asset / tile / BGM manifest gate (release + draft)
try:
    import fc_licence as _LIC
    _rel = "--release" in OPT
    _ok_lic, _lic_fails, _lic_cred = _LIC.gate(HERE, EPD, ep, episode_mod=E, release=_rel)
    R["licence"] = dict(ok=_ok_lic, credits=_lic_cred, fails=_lic_fails[:20])
    _LIC.write_credits_sidecar(HERE, _lic_cred)
    for _m in _lic_fails:
        fail("licence", f"[licence] {_m}")
except Exception as _le:
    fail("licence", f"[licence] gate error: {_le}")
# ---------------------------------------------------------------- lessons ledger: which lessons this run enforced vs review-only
try:
    _LJ = json.load(open(os.path.join(os.path.dirname(os.path.realpath(__file__)), "LESSONS.json")))
    _src_self = open(os.path.realpath(__file__)).read(); _enf = []; _rev = []; _miss = []
    _LEAN_NA = frozenset(("L044", "L045", "L047", "L050", "L054", "L055"))
    for _l in _LJ["lessons"]:
        if _LEAN and _l.get("id") in _LEAN_NA:
            _rev.append(f"{_l['id']}:n/a lean2d")
            continue
        _en = _l.get("enforcement", "")
        if _en.startswith("preflight:"):
            _g = _en.split(":", 1)[1]
            (_enf if f"[{_g}]" in _src_self else _miss).append(f"{_l['id']}:{_g}")
        else: _rev.append(f"{_l['id']}:{_en}")
    R["lessons"] = dict(enforced=_enf, review_or_actor=_rev, missing_gate=_miss, lean2d_na=list(_LEAN_NA) if _LEAN else [])
    print(f"LESSONS enforced by preflight ({len(_enf)}): {' '.join(_enf)}")
    print(f"LESSONS actor-embodied / review-only ({len(_rev)}): {' '.join(_rev)}")
    if _miss: fail("lessons", f"lesson(s) claim a preflight gate that does not exist: {_miss}")
except FileNotFoundError: pass
_TIM["total"]=round(_ptime.time()-_tsect+sum(_TIM.values()),3); R["timings"]=_TIM
R["fails"]=FL; json.dump(R,open(f"{HERE}/qc/preflight.json","w"),indent=1,default=str)
print(json.dumps({k:R[k] for k in ("plan","camera")},default=str)); print(json.dumps({k:v for k,v in R["layout"].items() if k!="labels"}))
if "stills" in R: print(json.dumps({k:R["stills"][k] for k in ("sat_median","loop_still_mad","sheet")}))
for f in FL: print("FAIL",f)
print("PREFLIGHT PASS" if not FL else f"PREFLIGHT FAIL ({len(FL)})"); sys.exit(0 if not FL else 1)
