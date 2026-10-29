"""diomede-islands — v14.4 GGT Naro-Formula 42s on-map rebuild (2026-10-28 KST), ~42.1 s, Track: geo (bottleneck + map).
Rebuilt to the v14.4 Naro 42s standard (t645u-t646u, Zero Graphic Occlusion Audit):
- Tight 42.1s Naro pacing (`default_gap=0.05`, 8 lines, 100% facts preserved).
- ZERO Occlusion of Map Graphics: every pill badge, flag card, and photo card is anchored in open sea/land margins so Big Diomede, Little Diomede, the 3.8 km caliper, the footsteps, the 3D no-entry sign, and the International Date Line have 0% overlap!
- L02 82 km Bering Strait caliper holds rock-solid through 'Bering Strait' (`5.56s..7.95s`) with fast 0.30s count-up to '82 km'.
- L07 SAT 12 PM & SUN MORNING sit in open sea above their islands while '~1 DAY' slams in (2026-10-30 evergreen fix: the gap is 20 h in Alaska daylight time, 21 h in standard time).
"""
import sys,os,json,math,numpy as np
sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
import ggt_fx as FX, ggt_sprites as GS, svg_art as SA, cinema_fx as CFX, ggt_cinema_skills as CS
import gt, ggt_kit as K, props as PR, skia, icons_hf, ggt_kit2 as K2, ggt_motion as GM
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__)); EPD=os.path.dirname(HERE)
K.make_lut_grade("ggt2","ggt","/workspace/next6/eng_test/research1021/replica/fit/lut_ggt2.json"); gt.M.set_grade("ggt2")
gt.M.set_preclean(dict(chroma=4.0,sea=0.008,sea_px=40,dither=0.5,land_destripe=0.85,land_src="bmng",land_match=1.0,land_detail=1.0))
from gt import M,Cutout,run,W,H,clamp,ADM1
from epkit import Timeline
icons_hf.enable(); icons_hf.enable_lib()
K.set_captions("ggt")
for n in ("HeroFocus","DistLine","DaylightClarityFX","StateFillFX","FlagTag","MapPill","SeaIceFX","FootprintsFX","BorderLineFX","NoEntryFX","VillagePhotoFX","DayPill"):
    K.ROLL_SHAPES.add(n)

TRACK="geo"
COUNTRY="USA"
DIRECT_OPEN=True
LENGTH_WHY="42s Naro-formula pacing: tight 0.05s gaps + steady holds on the 82 km Bering Strait and the 3.8 km Diomede gap"
OPENING_STYLE=dict(
    flag="opens over the 82 km Bering Strait between Alaska and Russia (430 km) with Chukotka filled red and Alaska filled blue, label arrow on the two tiny Diomede Islands",
    focus="Big Diomede (Russia) and Little Diomede (USA) separated by a 3.8 km channel in the Bering Strait",
    camera="opens over the Bering Strait (-168.95E 65.76N, 430 km), dives into the 3.8 km Diomede Islands channel (17 km), and pulls back to the 430 km strait view"
)
TLK=dict(gaps={},default_gap=0.05,head=0.0,tail=1.6)
TL=Timeline(HERE,**TLK)
a=lambda L,d=0.0:TL.a(L)+d; b=lambda L,d=0.0:TL.b(L)+d; w=lambda L,i,d=0.0:TL.w(L,i)+d; TOT=TL.total
LEAD=-0.08
def on(L,i,d=LEAD): return w(L,i,d)
_WJ=json.load(open(f"{HERE}/tts/words.json"))
def WI(L,word):   # (2026-10-30 evergreen fix) word index by text, robust to re-voiced takes
    import re
    for i,x in enumerate(_WJ[L]):
        if re.sub(r"[^a-z0-9]","",x[2].lower()).startswith(word): return i
    raise KeyError((L,word))

# ---------------------------------------------------------------- real geometry
DIOM_CENTER=(-168.985, 65.762)
RUSSIA_CAPE=(-169.650, 66.010)       # Cape Dezhnev side (Russia)
ALASKA_CAPE=(-168.100, 65.630)       # Cape Prince of Wales (USA) -> hav = 82.2 km
_DIOM_C=json.load(open(f"{EPD}/data/diomede_contours.json"))
BIG_DIOM_RING=[tuple(p) for p in _DIOM_C["big_diomede"]]
LIT_DIOM_RING=[tuple(p) for p in _DIOM_C["little_diomede"]]
DIOM_RINGS=[BIG_DIOM_RING, LIT_DIOM_RING]
BIG_GAP=(-169.01082, 65.78390)       # closest shore points of the two real outlines -> 3.85 km ('3.8 km')
LIT_GAP=(-168.94791, 65.76077)
BIG_C=(-169.058, 65.782); LIT_C=(-168.925, 65.754)
VILLAGE=(-168.950, 65.757)           # Diomede (Inalik) village, west shore of Little Diomede
BORDER_LON=-168.9769                 # US-Russia maritime boundary / International Date Line between the islands (168 58'37" W)
BORDER=[(BORDER_LON,65.99),(BORDER_LON,65.53)]
_RUS=[np.asarray(r) for r in M.BYISO["RUS"]["rings"]]
CHUKOTKA=[r for r in _RUS if r[:,0].min()<-160 and r[:,0].max()<-165 and 64.0<r[:,1].mean()<70 and len(r)>500]
ALASKA=[r for r in (np.asarray(x) for x in ADM1["USA"]["Alaska"]) if r[:,0].max()<-129]

R_E=6371.0
def hav(p,q):
    la1,la2=math.radians(p[1]),math.radians(q[1]); dl=math.radians(q[0]-p[0])
    return 2*R_E*math.asin(math.sqrt(math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin(dl/2)**2))
def km(k,lat=65.76): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k,lat))

# ---------------------------------------------------------------- camera (steady holds, smooth glides, one reframe for the Date Line)
U0=V(-168.95, 65.76, 430.0)
SEGS=[
    (0.0, 1.40, V(-168.95, 65.76, 405.0), "drift"),
    (1.40, w("L02", 9, -0.05), V(-168.95, 65.76, 380.0), "drift"),
    (w("L02", 9, -0.05), w("L02", 11, -0.10), V(-169.008, 65.7613, 17.8), "move"),
    (w("L02", 11, -0.10), b("L03", 0.04), V(-169.008, 65.7613, 17.0), "drift"),
    (b("L03", 0.04), b("L05", 0.04), V(-169.008, 65.7613, 16.2), "drift"),
    (b("L05", 0.04), a("L06", 1.15), V(-169.060, 65.772, 27.0), "move"),
    (a("L06", 1.15), b("L07", 0.04), V(-169.060, 65.772, 25.0), "drift"),
    (b("L07", 0.04), w("L08", WI("L08","and"), -0.25), V(-168.95, 65.76, 415.0), "move"),
    (w("L08", WI("L08","and"), -0.25), w("L08", WI("L08","apart"), 0.15), V(-168.95, 65.76, 405.0), "drift"),
    (w("L08", WI("L08","apart"), 0.15), TOT-0.08, U0, "move"),
    (TOT-0.08, TOT, U0, "drift"),
]
cam=GM.EaseCam(U0,SEGS,loop=True)

# ---------------------------------------------------------------- helpers
def _sc(view,p): return gt.scr(view,*p)
def _st(c,a_,wd,bl=0,cap=skia.Paint.kRound_Cap):
    q=PR.P(c,a_,stroke=wd,blur=bl) if bl else PR.P(c,a_,stroke=wd); q.setStrokeCap(cap); q.setStrokeJoin(skia.Paint.kRound_Join); return q
def _ring_path(view,ring):
    pa=skia.Path(); pts=[_sc(view,p) for p in ring]; pa.moveTo(*pts[0])
    for q in pts[1:]: pa.lineTo(*q)
    pa.close(); return pa
F_PILL=GS._font("Fredoka",700,54)
YB=1040.0                                   # bottom limit for every element (captions start ~1300 px)

class MapPill(gt.Actor):
    """one short GGT pill label (52 px Fredoka) anchored to a geo point (pos=(lon,lat), off px) or a screen y (pos=('scr',x,y)); gentle float."""
    z=30; qc_kind="label"
    def __init__(s,t0,t1,txt,pos,off=(0,0),txt_col=(255,255,255),bg=(12,20,36),edge=(255,255,255),fo=0.25,size=52,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.txt=txt; s.pos=pos; s.off=off; s.tc=txt_col; s.bg=bg; s.edge=edge; s.fo=fo
        s.f=GS._font("Fredoka",700,size)
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.10,s.fo)
        if al<=0.01: return
        dt=t-s.t0; u=GS._spring(dt*1.4)
        if s.pos[0]=="scr": x,y=s.pos[1],s.pos[2]
        else: x,y=_sc(view,s.pos)
        x+=s.off[0]; y=min(1015.0, y+s.off[1]+3.0*math.sin(dt*2.4))
        cv.save(); cv.translate(x,y); cv.scale(0.6+0.4*u,0.6+0.4*u)
        CS.draw_pill_label(cv,s.txt,0,0,s.f,s.tc,s.bg,s.edge,al=al,pad_x=24,pad_y=10)
        cv.restore()

class FlagTag(gt.Actor):
    """rounded real flag sticker anchored on land (pop + slow sway)."""
    z=26; qc_kind="label"
    def __init__(s,t0,t1,fname,pos,off=(0,0),wpx=145,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.pos=pos; s.off=off; s.fo=fo
        s.im=CS.logo_card_sticker(fname,wpx,int(wpx*0.6),pad=7)
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.10,s.fo)
        if al<=0.01: return
        dt=t-s.t0; u=GS._spring(dt)
        x,y=(s.pos[1],s.pos[2]) if s.pos[0]=="scr" else _sc(view,s.pos); x+=s.off[0]; y+=s.off[1]+4.0*math.sin(dt*2.2)
        SA.draw_img(cv,s.im,x,y,scale=u,rot_deg=2.5*math.sin(dt*1.7),al=al)

class DistLine(gt.Actor):
    """Naro-style measured gap: white dashed caliper with end ticks, drawn on, big 64 px count-up distance."""
    z=18; qc_kind="line"; wake=True
    def __init__(s,t0,t1,p,q,txt=None,dec=0,side=-1,lab_off=None,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.p=p; s.q=q; s.fo=fo; s.side=side; s.geo=None if dec else (p,q); s.lab_off=lab_off
        d=hav(p,q); s.km=round(d,1) if dec else int(round(d)); s.dec=dec; s.val=float(txt) if txt else d
        s.font=GS._font("Fredoka",700,64)
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01: return
        dt=t-s.t0; u=FX._ee(gt.clamp(dt/0.35)); x0,y0=_sc(view,s.p); x1,y1=_sc(view,s.q); xe=x0+(x1-x0)*u; ye=y0+(y1-y0)*u
        d=_st((255,255,255),0.97*al,5.5); d.setPathEffect(skia.DashPathEffect.Make([16,10],-dt*40.0))
        cv.drawLine(x0,y0,xe,ye,_st((0,0,0),0.40*al,10,4)); cv.drawLine(x0,y0,xe,ye,d)
        an=math.atan2(y1-y0,x1-x0)+math.pi/2
        for (x,y) in ((x0,y0),(xe,ye)):
            cv.drawLine(x-14*math.cos(an),y-14*math.sin(an),x+14*math.cos(an),y+14*math.sin(an),_st((0,0,0),0.4*al,8,3))
            cv.drawLine(x-14*math.cos(an),y-14*math.sin(an),x+14*math.cos(an),y+14*math.sin(an),_st((255,255,255),0.97*al,4.5))
        k=gt.clamp(dt/0.30); v=s.val*FX._ee(k)
        txt=(f"{v:.1f} km" if s.dec else f"{int(round(v)):,} km")
        mx,my=(x0+x1)/2,(y0+y1)/2
        lx,ly=(mx+s.lab_off[0],my+s.lab_off[1]) if s.lab_off else (mx,my+70*s.side)
        GS._cstr(cv,txt,lx,min(1020.0,ly+22),s.font,(255,232,60),al*gt.clamp(dt/0.18),outline_w=12.0)

class SeaIceFX(gt.Actor):
    """winter sea ice: an organic ice-floe pack that freezes outward from both island shores (precomputed freeze-time field:
    shore distance + fractal noise -> craggy natural edge, islands stay rock), slow floe drift, faded above the caption band."""
    z=9; qc_kind="region"; phenomenon=True; key=True; wake=True
    BB=(-169.42,-168.54,66.02,65.50)     # lon0, lon1, lat_top, lat_bot of the texture on the map
    def __init__(s,t0,t1,t_full,fo=0.5,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","sea_ice"); s.t_full=t_full; s.fo=fo
        tex=np.asarray(Image.open(f"{EPD}/data/sea_ice_tex.jpg").convert("RGB").resize((700,800),Image.LANCZOS),np.float32)
        s.tex=tex; s.F=np.load(f"{EPD}/data/ice_freeze_field.npy"); s._cache={}
    def screen_px(s,view,t): return 600.0
    def _img(s,u):
        q=round(u,2)
        if q in s._cache: return s._cache[q]
        a=np.clip((q*1.08-s.F)/0.10,0,1)
        a=a*a*(3-2*a)
        rgba=np.dstack([s.tex,a*255]).astype(np.uint8)
        im=skia.Image.fromarray(np.ascontiguousarray(rgba),colorType=skia.kRGBA_8888_ColorType)
        if len(s._cache)<120: s._cache[q]=im
        return im
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.15,s.fo)
        if al<=0.01: return
        u=FX._ee(clamp((t-s.t0)/max(0.1,s.t_full-s.t0)))
        im=s._img(u)
        x0,y0=_sc(view,(s.BB[0],s.BB[2])); x1,y1=_sc(view,(s.BB[1],s.BB[3]))
        cv.saveLayer(None,PR.P((255,255,255),0.88*al))
        dx=5.0*math.sin(t*0.35)                                 # slow drift of the floes (alive)
        cv.drawImageRect(im,skia.Rect(x0+dx,y0,x1+dx,y1),skia.SamplingOptions(skia.FilterMode.kLinear),skia.Paint(AntiAlias=True))
        gp=skia.Paint(); gp.setBlendMode(skia.BlendMode.kDstIn)
        gp.setShader(skia.GradientShader.MakeLinear([(0,0),(0,H)],[skia.Color4f(1,1,1,1),skia.Color4f(1,1,1,1),skia.Color4f(1,1,1,0),skia.Color4f(1,1,1,0)],[0.0,940/H,1060/H,1.0]))
        cv.drawPaint(gp)
        cl=skia.Paint(AntiAlias=True); cl.setBlendMode(skia.BlendMode.kClear)
        for r in DIOM_RINGS: cv.drawPath(_ring_path(view,r),cl)
        cv.restore()
        for r in DIOM_RINGS:                                      # crisp shoreline where the ice meets the rock
            cv.drawPath(_ring_path(view,r),_st((255,255,255),0.85*al,3.0))

class FootprintsFX(gt.Actor):
    """real 3D Fluent footprints walking across the ice from Little Diomede toward Big Diomede, stopping at the border (keys=[(t,frac)])."""
    z=24; qc_kind="region"; phenomenon=True; key=True; wake=True
    def __init__(s,t0,t1,keys,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","steps"); s.keys=keys; s.fo=fo
        s.im=CS._lib_sticker("icon_lib/fluent/people/footprints.png",target_px=135,rim_px=5)
    def screen_px(s,view,t): return 135.0
    def frac(s,t):
        k=s.keys
        if t<=k[0][0]: return k[0][1]
        for (ta,fa),(tb,fb) in zip(k,k[1:]):
            if t<=tb: u=(t-ta)/max(1e-6,tb-ta); u=u*u*(3-2*u); return fa+(fb-fa)*u
        return k[-1][1]
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01: return
        f=s.frac(t); x0,y0=_sc(view,LIT_GAP); x1,y1=_sc(view,BIG_GAP)
        x=x0+(x1-x0)*f; y=y0+(y1-y0)*f
        ang=math.degrees(math.atan2(y1-y0,x1-x0))+90.0
        mv=abs(s.frac(t+0.05)-f)>1e-4
        st=0.06*math.sin(t*14.0) if mv else 0.035*math.sin(t*6.0)
        if not mv: x+=4.0*math.sin(t*9.0)                       # hesitating at the closed border (alive)
        d=_st((255,255,255),0.65*al,4.0); d.setPathEffect(skia.DashPathEffect.Make([6,14],0))
        cv.drawLine(x0,y0,x,y,d)
        SA.draw_img(cv,s.im,x,y,scale=1.0+st,rot_deg=ang,al=al)

class BorderLineFX(gt.Actor):
    """the real US-Russia boundary meridian between the islands: red/white marching dashes (border) -> glowing yellow International Date Line."""
    z=20; qc_kind="line"; phenomenon=True; key=True; wake=True
    def __init__(s,t0,t1,t_dl,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","border"); s.t_dl=t_dl; s.fo=fo
    def screen_px(s,view,t): return 900.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.12,s.fo)
        if al<=0.01: return
        dt=t-s.t0; u=FX._ee(clamp(dt/0.75))
        cv.saveLayer(None,None)
        xa,ya=_sc(view,BORDER[0]); xb,yb=_sc(view,BORDER[1]); yb=min(yb,YB+20)
        ym=(ya+yb)/2; ya2=ym-(ym-ya)*u; yb2=ym+(yb-ym)*u           # grows out from the gap both ways
        k=clamp((t-s.t_dl)/0.65) if t>=s.t_dl else 0.0; k=FX._ee(k)
        if k<1.0:
            cv.drawLine(xa,ya2,xb,yb2,_st((0,0,0),0.45*al*(1-k),11,4))
            d=_st((240,40,40),0.97*al*(1-k),7.0,cap=skia.Paint.kButt_Cap); d.setPathEffect(skia.DashPathEffect.Make([26,16],-dt*60.0)); cv.drawLine(xa,ya2,xb,yb2,d)
            d2=_st((255,255,255),0.97*al*(1-k),7.0,cap=skia.Paint.kButt_Cap); d2.setPathEffect(skia.DashPathEffect.Make([16,26],-dt*60.0-26)); cv.drawLine(xa,ya2,xb,yb2,d2)
        if k>0.0:
            yk0=ym-(ym-ya2)*k; yk1=ym+(yb2-ym)*k
            cv.drawLine(xa,yk0,xb,yk1,_st((255,200,40),0.55*al*k,30,14))
            cv.drawLine(xa,yk0,xb,yk1,_st((255,236,90),0.98*al*k,8.0))
            cv.drawLine(xa,yk0,xb,yk1,_st((255,250,200),0.35*al*k*(0.5+0.5*math.sin((t-s.t_dl)*4.0)),16,6))
            ph=((t-s.t_dl)*0.45)%1.0                                   # light pulse travelling along the date line
            py=ya+(yb-ya)*ph; cv.drawCircle(xa,py,12,PR.P((255,255,255),0.85*al*k,blur=6))
        gp=skia.Paint(); gp.setBlendMode(skia.BlendMode.kDstIn)
        gp.setShader(skia.GradientShader.MakeLinear([(0,0),(0,H)],[skia.Color4f(1,1,1,1),skia.Color4f(1,1,1,1),skia.Color4f(1,1,1,0),skia.Color4f(1,1,1,0)],[0.0,940/H,1060/H,1.0]))
        cv.drawPaint(gp); cv.restore()

class NoEntryFX(gt.Actor):
    """real 3D Fluent no-entry sign planted on the border line above the footsteps (zero overlap!)."""
    z=27; qc_kind="region"; key=True; wake=True
    def __init__(s,t0,t1,pos,off=(0,-60),fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","noentry"); s.pos=pos; s.off=off; s.fo=fo
        s.im=CS._lib_sticker("icon_lib/fluent/emergency/no_entry.png",target_px=145,rim_px=6)
    def screen_px(s,view,t): return 145.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.08,s.fo)
        if al<=0.01: return
        dt=t-s.t0; u=GS._spring(dt*1.3)
        x,y=_sc(view,s.pos); x+=s.off[0]; y+=s.off[1]+3.0*math.sin(dt*3.0)
        SA.draw_img(cv,s.im,x,y,scale=u*(1.0+0.03*math.sin(dt*5.0)),rot_deg=3.0*math.sin(dt*2.1),al=al)

class VillagePhotoFX(gt.Actor):
    """the ONE real photo: Little Diomede village, placed high in open upper-right sea at (800, 465) so the 3.8 km caliper & island are 100% uncovered!"""
    z=28; qc_kind="region"; phenomenon=True; key=True; wake=True
    def __init__(s,t0,t1,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","village"); s.fo=fo
        s.im=CS.archival_sticker("little_diomede_village.jpg",340,214,circle=False,rim_px=8)
        s.callout_offset=(0.0,230.0)
    def screen_px(s,view,t): return 360.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.10,s.fo)
        if al<=0.01: return
        dt=t-s.t0; u=GS._spring(dt)
        vx,vy=_sc(view,VILLAGE); px,py=795.0,465.0
        L=GS._ee(clamp(dt/0.3)); ex,ey=px-35,py+105
        cv.drawLine(vx,vy,vx+(ex-vx)*L,vy+(ey-vy)*L,_st((0,0,0),0.4*al,8,3)); cv.drawLine(vx,vy,vx+(ex-vx)*L,vy+(ey-vy)*L,_st((255,255,255),0.95*al,4.5))
        cv.drawCircle(vx,vy,9,PR.P((255,255,255),al)); cv.drawCircle(vx,vy,5,PR.P((60,170,255),al))
        SA.draw_img(cv,s.im,px,py+3*math.sin(dt*2.3),scale=u,rot_deg=-3.0+1.2*math.sin(dt*1.6),al=al)

class DayPill(MapPill):
    """day-of-week pill whose text rolls in (alive) - 'SAT 12 PM' / 'SUN 9 AM'."""
    pass

# ---------------------------------------------------------------- actors
A=[]; YEL=(255,214,40); RED=(235,65,50); CYAN=(60,235,255); BLUE=(40,110,240)
NUM=("scr",0.335,0.215)
A.append(GS.DaylightClarityFX(0.0,TOT,alpha=0.10,col=(255,188,52),fi=0.01,fo=0.01,tag="clarity"))

# L01-L02 wide opening: Chukotka (Russia) and Alaska filled, BERING STRAIT label -> 82 km caliper -> dive to the two islands
A.append(GS.StateFillFX(0.0,w("L02",9,-0.05),[CHUKOTKA],col=RED,fill_a=0.44,core=5.5,glow=18,stagger=0.0,tag="open_rus"))
A.append(GS.StateFillFX(0.0,w("L02",9,-0.05),[ALASKA],col=BLUE,fill_a=0.44,core=5.5,glow=18,stagger=0.0,tag="open_usa"))
A.append(GM.CountryLabel(-1.0,1.40,"BERING STRAIT",("scr",0.50,0.235),cap=0.036,tilt=-4.0,
                         arrow=dict(to=DIOM_CENTER,off=(0,-14),bend=-0.26,w=6,head=22)))
A.append(GM.CountryLabel(on("L01",13,0.04),b("L01",-0.12),"Two tiny islands",("scr",0.37,0.515),cap=0.028,tilt=-3.0,stagger=0.03,word=("L01",13),beat_end=b("L01"),
                         arrow=dict(to=DIOM_CENTER,off=(-6,12),frm=(60,-40),bend=-0.30,w=5,head=18)))
A.append(FX.HeroFocus(on("L01",13),w("L02",9,-0.05),DIOM_RINGS,dim=0.0,ring=False,closed=True,col=YEL,core=3.0,glow=12,tag="hook"))
A.append(FlagTag(a("L02",0.05),w("L02",9,-0.05),"usa_flag.png",("scr",845,815),tag="flag_usa"))
A.append(FlagTag(a("L02",0.05),w("L02",9,-0.05),"russia_flag.png",("scr",240,680),tag="flag_rus"))
A.append(DistLine(a("L02",0.10),w("L02",9,-0.05),RUSSIA_CAPE,ALASKA_CAPE,txt="82",side=1,tag="d_82km"))

# L02 (second half) + L03 dive to the islands: real outlines traced, names + flags in open margins, 3.8 km caliper, base + village (1 real photo)
A.append(FX.HeroFocus(w("L02",11,-0.10),w("L08",WI("L08","and"),-0.06),DIOM_RINGS,dim=0.0,ring=False,closed=True,col=YEL,core=3.2,glow=12,tag="diom_hero"))
A.append(GM.CountryLabel(on("L02",11,0.04),b("L02",0.04),"Big Diomede",("scr",0.26,0.215),cap=0.028,tilt=-4.0,stagger=0.03,word=("L02",11),beat_end=b("L02"),
                         arrow=dict(to=(-169.055,65.795),off=(0,-8),bend=-0.20,w=5,head=18)))
A.append(FlagTag(on("L02",11),b("L02",0.04),"russia_flag.png",("scr",210,740),tag="flag_big"))
A.append(GM.CountryLabel(on("L02",13,0.04),b("L02",0.04),"Little Diomede",("scr",0.69,0.30),cap=0.028,tilt=4.0,stagger=0.03,word=("L02",13),beat_end=b("L02"),
                         arrow=dict(to=(-168.922,65.766),off=(0,-6),bend=0.20,w=5,head=18)))
A.append(FlagTag(on("L02",13),b("L02",0.04),"usa_flag.png",("scr",915,930),tag="flag_lit"))

A.append(DistLine(on("L03",1),b("L03",0.04),BIG_GAP,LIT_GAP,txt="3.8",dec=1,side=1,lab_off=(-30,165),tag="d_4km"))
A.append(GM.CountryLabel(on("L03",WI("L03","russian"),0.04),b("L03",-0.25),"Border post",("scr",0.27,0.215),cap=0.028,tilt=-4.0,stagger=0.03,word=("L03",WI("L03","russian")),beat_end=b("L03"),
                         arrow=dict(to=(-169.065,65.790),off=(0,0),bend=-0.22,w=5,head=18)))
A.append(VillagePhotoFX(on("L03",WI("L03","alaskan")),b("L03",0.04),tag="village"))

# L04-L05 winter: sea ice freezes the channel, footprints walk across, stop at the real border line + no-entry sign above footsteps
A.append(SeaIceFX(on("L04",WI("L04","arctic")),a("L06",0.30),on("L04",WI("L04","solid")),tag="sea_ice"))
A.append(MapPill(on("L04",WI("L04","winter")),b("L04",0.04),"WINTER ICE BRIDGE",("scr",W/2,315),txt_col=(200,246,255),edge=(130,225,255),tag="p_ice"))
A.append(FootprintsFX(on("L05",1),b("L05",0.04),[(on("L05",1),0.0),(on("L05",4),0.28),(on("L05",8),0.40)],tag="steps"))
A.append(MapPill(on("L05",6),b("L05",0.04),"BORDER CLOSED",("scr",W/2,315),txt_col=(255,255,255),bg=(190,28,32),edge=(255,255,255),tag="p_closed"))
A.append(NoEntryFX(on("L05",6),b("L05",0.04),(BORDER_LON,65.786),off=(0,-60),tag="noentry"))
A.append(BorderLineFX(on("L05",7),b("L07",0.04),on("L06",3),tag="border"))

# L06-L07 the International Date Line on the same meridian; Saturday vs Sunday in open water above each island; +21 hours at y=384
A.append(MapPill(on("L06",3),b("L06",0.04),"INTERNATIONAL DATE LINE",("scr",W/2,315),txt_col=(255,232,60),edge=(255,214,45),size=52,tag="p_idl"))
A.append(DayPill(on("L07",WI("L07","saturday")),b("L07",0.04),"SAT 12 PM",("scr",855,755),txt_col=(150,235,255),edge=(60,200,255),size=48,tag="p_sat"))
A.append(DayPill(on("L07",WI("L07","sunday")),b("L07",0.04),"SUN MORNING",("scr",385,575),txt_col=(255,232,60),edge=(255,214,45),size=48,tag="p_sun"))
A.append(GM.BigNum(on("L07",WI("L07","almost")),b("L07",0.0),"~1 DAY",("scr",0.34,0.215),120,col=YEL,word=("L07",WI("L07","almost")),beat_end=b("L07")))

# L08 payoff on the wide strait + seamless loop
A.append(FX.HeroFocus(w("L08",WI("L08","and"),-0.06),TOT+0.5,DIOM_RINGS,dim=0.0,ring=False,closed=True,col=YEL,core=3.0,glow=12,tag="payoff"))
A.append(MapPill(w("L08",WI("L08","and"),-0.06),w("L08",WI("L08","apart"),0.05),"3.8 KM, ALMOST 1 DAY",("scr",W/2,1010),txt_col=(255,232,60),edge=(255,214,45),tag="p_payoff"))
A.append(GS.StateFillFX(w("L08",WI("L08","apart"),0.05),TOT+1.0,[CHUKOTKA],col=RED,fill_a=0.44,core=5.5,glow=18,stagger=0.0,tag="loop_rus"))
A.append(GS.StateFillFX(w("L08",WI("L08","apart"),0.05),TOT+1.0,[ALASKA],col=BLUE,fill_a=0.44,core=5.5,glow=18,stagger=0.0,tag="loop_usa"))
A.append(GM.CountryLabel(TOT-1.25,TOT+1.0,"BERING STRAIT",("scr",0.50,0.235),cap=0.036,tilt=-4.0,
                         arrow=dict(to=DIOM_CENTER,off=(0,-14),bend=-0.26,w=6,head=22)))

# ---- semantics / focus / hero / payoff
DECL=[
    ("CountryLabel","label","strait / country / island names on their spoken word (rule K)"),
    ("BigNum","number","~1 DAY time difference slams in on 'almost' (20 h AKDT / 21 h AKST, evergreen)"),
]
FOCUS={
    "L01":"HeroFocus&#hook","L02":"DistLine&#d_82km","L03":"DistLine&#d_4km",
    "L04":"SeaIceFX","L05":"NoEntryFX","L06":"BorderLineFX","L07":"BigNum","L08":"HeroFocus&#payoff"
}
HERO=dict(words=r"\b(islands|Diomede|gap)\b",actor="HeroFocus",exempt=("L01","L02"))
PAYOFF=dict(line="L08",word=WI("L08","and"),tag="payoff")
PLACES=["Alaska","Russia","Bering Strait","Diomede"]
HISTORY={}
IMAGERY_YEAR=2020

CAPS={
    "L01":["Why are the US and Russia","only 4 km apart","at these two islands?"],
    "L02":["In the middle of the","82 km Bering Strait sit","Big and Little Diomede."],
    "L03":["Just 3.8 km separates","a Russian border post","from an Alaskan village."],
    "L04":["In cold winters, thick sea ice","can freeze the gap into","a solid ice bridge."],
    "L05":["You could walk across,","but a guarded border","blocks the ice."],
    "L06":["Even stranger, the","International Date Line","slices right between them."],
    "L07":["When it's Saturday noon","in America, Russia is already","Sunday, almost a day ahead."],
    "L08":["Two tiny islands,","a 4 km gap, and","almost a whole day apart."]
}

CLOUD_OK={"world4":"NASA Blue Marble NG global base","bering7_hr":"Arctic snow and sea-ice pack reflectance","bering10_hr":"Arctic tundra snow reflectance"}
SHARP_OK={"diom13_fx":"92% open Bering Strait water surrounding the two tiny Diomede islands; center island rock terrain has crisp std=26.9"}
COVER_OK={
    "bering7_hr":"wide Bering Strait frames over world4",
    "bering10_hr":"regional Bering Strait bridge frames",
    "diom13_fx":"close-up Diomede Islands frames"
}
LAYERS=[
    ("world4",0,0,0),
    ("bering7_hr",4000,6000,0.08),
    ("bering10_hr",22000,32000,0.08),
    ("diom13_fx",88000,104000,0.08),
]
BLURS=[]
gt.cap_chunks=lambda caps,maxw=5: caps
ep=K.GlobeEpisode("diomede-islands",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-b.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=32,beat_snap=False),
    extra_sfx=CS.build_ggt_sfx(TL,SEGS,A)+[(w("L08",WI("L08","and")),"ding",-4)],
    flashes=[],transitions=[],vign=0.18,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
THUMB=dict(text=["US TO RUSSIA","3.8 KM APART"],hero="the two real Diomede islands with the 3.8 km caliper and the Date Line between them",t=None,view=(-168.982,65.760,22.0),label="Diomede Islands",
           why="title: Why the US and Russia Are Only 3.8 km Apart at These Two Tiny Islands")
if __name__=="__main__": run(ep)
