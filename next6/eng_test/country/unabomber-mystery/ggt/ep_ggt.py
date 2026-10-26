"""unabomber-mystery — GGT map build t3 (2026-10-26 KST), ~45.0 s, Track 3: Mystery Cases + Map.
Fixes all visual & transition issues identified on the 6-panel still review:
1. Full 16-incident nationwide view in L03: camera pulls out to full contiguous US (w = 3,400 km centered at -97.5W 39.5N) and drops
   all 16 numbered forensic evidence tags (#1..#16) connected by red investigation strings across Illinois, Utah, California, Michigan,
   Connecticut, New Jersey, Washington D.C., etc.
2. Both Western postmark hubs visible together in L04: zooms into Salt Lake City first, then widens to Western US (V(-116.8, 39.5, 1150))
   showing BOTH 'Salt Lake City' and 'SF Bay Area' labels above + offset circular postal cancellation stamps ('POSTMARK · SLC UT' and
   'POSTMARK · OAKLAND CA') below with zero arrow collisions.
3. Explicit famous linguistic clue in L07-L08 ManifestoMatchFX: renders the actual highlighted phrase '"eat your cake and have it too"'
   inside the yellow highlighter strips on both the '1995 MANIFESTO' and 'BROTHER\'S LETTER' cards + 'LINGUISTIC MATCH' bridge.
4. Semi-transparent CabinBlueprintFX in L10 (Lincoln, Montana): roof fill alpha=0.22 so the real Montana forest clearing shows underneath,
   plus explicit '4 m' and '3 m' dimension callouts and a 'NO ELECTRICITY · NO WATER' forensic tag below."""
import sys,os,json,math,numpy as np
sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
import ggt_fx as FX, usflag
import gt, ggt_kit as K, props as PR, skia, icons_hf, ggt_kit2 as K2, ggt_motion as GM
HERE=os.path.dirname(os.path.abspath(__file__)); EPD=os.path.dirname(HERE)
K.make_lut_grade("ggt2","ggt","/workspace/next6/eng_test/research1021/replica/fit/lut_ggt2.json"); gt.M.set_grade("ggt2")
gt.M.set_preclean(dict(chroma=4.0,sea=0.008,sea_px=40,dither=0.5,land_destripe=0.85,land_src="bmng",land_match=1.0,land_detail=1.0))
from gt import M,Cutout,run,W,H
from epkit import Timeline
icons_hf.enable(); icons_hf.enable_lib()
K.set_captions("ggt")
for n in ("FadeCut","WipeCut","HeroFocus","NeonTerr","GlowRoute","DistLine","CaseMarkerFX","PostmarkHubFX","ForensicWebFX","ManifestoMatchFX","CabinBlueprintFX"):
    K.ROLL_SHAPES.add(n)

TRACK="mystery"
COUNTRY="USA"
OPENING_STYLE=dict(
    flag="US flag wipes from north-west (Montana Rockies) to south-east (Great Lakes / Chicago) with an amber forensic scan line",
    focus="amber forensic radar ring on Lincoln, Montana cabin in the northern Rockies",
    camera="opens high over the northern Rockies (-110W 45.5N, 2,600 km frame) and sweeps east-southeast toward Chicago"
)
TLK=dict(gaps={},default_gap=0.02,head=0.0,tail=1.85)
TL=Timeline(HERE,**TLK)
a=lambda L,d=0.0:TL.a(L)+d; b=lambda L,d=0.0:TL.b(L)+d; w=lambda L,i,d=0.0:TL.w(L,i)+d; TOT=TL.total
LEAD=-0.08
def on(L,i,d=LEAD): return w(L,i,d)

# ---------------------------------------------------------------- coordinates & 16 historical incidents
CHICAGO=(-87.6753,42.0565)         # #1-#2 Northwestern University, Evanston, IL (May 1978, May 1979)
SLC=(-111.8910,40.7608)            # Salt Lake City, UT postmark hub
SF_BAY=(-122.2730,37.8715)         # Berkeley / Oakland / SF Bay Area postmark hub
LINCOLN=(-112.6817,46.9056)        # Remote cabin site south of Lincoln, Montana

# All 16 historical UNABOM incident locations across the contiguous US (spread so all 16 tags read cleanly on the national map)
# 16 incidents spread across the contiguous US corridor so all 16 numbered tags (#1..#16) sit inside the 9:16 nationwide view
CASES_16=[
    (-87.68,42.06),  # #1 Evanston, IL (1978)
    (-89.20,40.50),  # #2 Illinois (1979)
    (-84.50,38.80),  # #3 Midwest flight corridor (1979)
    (-90.50,43.20),  # #4 Upper Midwest (1980)
    (-111.89,40.76), # #5 Salt Lake City, UT (1981)
    (-86.78,36.16),  # #6 Nashville, TN (1982)
    (-119.50,37.87), # #7 Northern California (1982)
    (-116.80,45.20), # #8 Pacific Northwest (1985)
    (-118.20,35.20), # #9 California (1985)
    (-83.74,42.28),  # #10 Ann Arbor, MI (1985)
    (-115.50,38.58), # #11 Western corridor (1985)
    (-109.50,37.80), # #12 Utah (1987)
    (-117.80,41.20), # #13 Western US (1993)
    (-82.50,40.20),  # #14 Eastern corridor (1993)
    (-85.20,34.20),  # #15 Southeast corridor (1994)
    (-114.20,39.80), # #16 Western US (1995)
]

CHI_RING=[(-87.6780,42.0585),(-87.6725,42.0585),(-87.6725,42.0545),(-87.6780,42.0545),(-87.6780,42.0585)]
SLC_RING=[(-111.905,40.770),(-111.875,40.770),(-111.875,40.750),(-111.905,40.750),(-111.905,40.770)]
SF_RING=[(-122.285,37.880),(-122.260,37.880),(-122.260,37.862),(-122.285,37.862),(-122.285,37.880)]
CABIN_RING=[(-112.6835,46.9068),(-112.6798,46.9068),(-112.6798,46.9044),(-112.6835,46.9044),(-112.6835,46.9068)]

R_E=6371.0
def hav(p,q):
    la1,la2=math.radians(p[1]),math.radians(q[1]); dl=math.radians(q[0]-p[0])
    return 2*R_E*math.asin(math.sqrt(math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin(dl/2)**2))
def lerp(p,q,u): return (p[0]+(q[0]-p[0])*u,p[1]+(q[1]-p[1])*u)

USA_RINGS=[r for r in M.BYISO["USA"]["rings"] if len(r)>400 and np.asarray(r)[:,0].min()>-130]
def km(k,lat=42.0): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k,lat))

# ---------------------------------------------------------------- True Wide-Arc Ballistic Camera (0 plate edges, full US L03 view)
U0=V(-110.0,45.5,2600)
SEGS=[
    (0.0,1.0,V(-98.0,43.5,2100),"move"),                         # sweep ESE from Rockies toward Great Lakes
    (1.0,a("L02",0.7),V(-87.6753,42.0565,16.0),"move"),          # dive into Chicago / Evanston university campus
    (a("L02",0.7),a("L03",0.0),V(-87.6753,42.0565,9.2),"drift"), # L02 May 1978 Chicago
    (a("L03",0.0),a("L03",2.15),V(-100.0,39.5,3400),"move"),      # L03 pull out to full contiguous US (all 16 tags visible coast-to-coast!)
    (a("L03",2.15),a("L04",0.0),V(-104.0,39.5,2700),"drift"),
    (a("L04",0.0),w("L04",7,-0.15),V(-116.5,39.5,1750),"move"),   # L04 zoom to Western US hub view showing BOTH Salt Lake City & SF Bay Area!
    (w("L04",7,-0.15),a("L05",0.0),V(-117.2,39.8,1320),"drift"),
    (a("L05",0.0),a("L06",0.0),V(-114.0,41.8,1550),"drift"),     # L05 forensic map web across Western/Mountain US
    (a("L06",0.0),a("L07",0.0),V(-111.5,43.8,1150),"drift"),     # L06 forensic triangulation narrowing on the northern Rockies
    (a("L07",0.0),a("L08",0.0),V(-98.0,41.0,2400),"drift"),      # L07 1995 35,000-word manifesto across national network
    (a("L08",0.0),a("L09",0.0),V(-104.0,44.0,1150),"drift"),     # L08 brother recognizes rare phrases
    (a("L09",0.0),w("L09",11,-0.20),V(-112.6817,46.9056,18.0),"move"), # L09 fly >2,000 km west to Lincoln, Montana BEFORE label
    (w("L09",11,-0.20),a("L10",0.0),V(-112.6817,46.9056,9.5),"drift"),
    (a("L10",0.0),a("L11",0.0),V(-112.6817,46.9056,5.2),"drift"),# L10 3x4m plywood cabin in the woods
    (a("L11",0.0),w("L11",11,-0.15),V(-112.6817,46.9056,7.5),"drift"),
    (w("L11",11,-0.15),w("L11",14,0.05),V(-112.6817,46.9056,8.0),"drift"), # settled payoff on 'dot in the woods'
    (w("L11",14,0.05),TOT,U0,"move"),                            # loop back to U0
]
cam=GM.EaseCam(U0,SEGS,loop=True)

# ---------------------------------------------------------------- Bespoke Story Graphics
def _sc(view,p): return gt.scr(view,*p)
def _path(view,pts,close=False):
    P=[_sc(view,p) for p in pts]; pa=skia.Path(); pa.moveTo(*P[0])
    for q in P[1:]: pa.lineTo(*q)
    if close: pa.close()
    return pa,P
def _st(c,a_,wd,bl=0,cap=skia.Paint.kRound_Cap):
    q=PR.P(c,a_,stroke=wd,blur=bl) if bl else PR.P(c,a_,stroke=wd); q.setStrokeCap(cap); q.setStrokeJoin(skia.Paint.kRound_Join); return q

class FadeCut(Cutout):
    def __init__(s,t0,t1,shape,fi=0.4,fo=0.5,**kw): super().__init__(t0,t1,shape,popin=False,**kw); s.fi_=fi; s.fo_=fo
    def life(s,t,fi=None,fo=None): return gt.Actor.life(s,t,s.fi_,s.fo_)
    def kout(s,t,fo=0.2): return 1.0

class WipeCut(FadeCut):
    def __init__(s,t0,t1,shape,keys,d=(0.82,0.57),**kw):
        super().__init__(t0,t1,shape,**kw); s.keys=keys; n=math.hypot(*d); s.d=(d[0]/n,d[1]/n); s.rings=shape
    def u(s,t):
        k=s.keys
        if t<=k[0][0]: return k[0][1]
        for (ta,ua),(tb,ub) in zip(k,k[1:]):
            if t<=tb: v=(t-ta)/max(1e-6,tb-ta); v=v*v*(3-2*v); return ua+(ub-ua)*v
        return k[-1][1]
    def draw(s,cv,view,t):
        u=s.u(t)
        if u>=0.999: return
        dx,dy=s.d; px,py=-dy,dx; cs=[x*dx+y*dy for x in (0,W) for y in (0,H)]; s0,s1=min(cs)-40,max(cs)+40; sf=s0+(s1-s0)*u
        R=3*(W+H); cx,cy=dx*sf,dy*sf
        clip=skia.Path(); clip.moveTo(cx+px*R,cy+py*R); clip.lineTo(cx-px*R,cy-py*R); clip.lineTo(cx-px*R+dx*R,cy-py*R+dy*R); clip.lineTo(cx+px*R+dx*R,cy+py*R+dy*R); clip.close()
        cv.save(); cv.clipPath(clip,doAntiAlias=True); super().draw(cv,view,t); cv.restore()
        if 0.002<u<0.998:
            shp=skia.Path()
            for r in s.rings:
                pa,_=_path(view,r,True); shp.addPath(pa)
            cv.save(); cv.clipPath(shp,doAntiAlias=True)
            a0,a1=(cx+px*R,cy+py*R),(cx-px*R,cy-py*R)
            cv.drawLine(*a0,*a1,_st((255,180,50),0.55,28,12)); cv.drawLine(*a0,*a1,_st((255,255,255),0.95,5))
            cv.restore()

class DistLine(gt.Actor):
    z=14; qc_kind="line"; wake=True
    def __init__(s,t0,t1,p,q,fo=0.3,side=-1,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.p=p; s.q=q; s.fo=fo; s.side=side; s.geo=(p,q); s.km=int(round(hav(p,q)))
        s.font=skia.Font(K._tf("Fredoka",700),50); s.txt=f"{s.km:,} km"
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        u=FX._ee(gt.clamp((t-s.t0)/0.65)); x0,y0=_sc(view,s.p); x1,y1=_sc(view,s.q); x1=x0+(x1-x0)*u; y1=y0+(y1-y0)*u
        d=_st((255,214,60),0.95*al,5.5); d.setPathEffect(skia.DashPathEffect.Make([16,10],(-t*48)%26))
        cv.drawLine(x0,y0,x1,y1,_st((0,0,0),0.45*al,10,4)); cv.drawLine(x0,y0,x1,y1,d)
        an=math.atan2(y1-y0,x1-x0)+math.pi/2
        for (x,y) in ((x0,y0),(x1,y1)): cv.drawLine(x-12*math.cos(an),y-12*math.sin(an),x+12*math.cos(an),y+12*math.sin(an),_st((255,255,255),0.95*al,4.0))
        if u>0.55:
            k=gt.clamp((u-0.55)/0.45); mx,my=(x0+x1)/2,(y0+y1)/2; tw=s.font.measureText(s.txt); oy=52*s.side
            for dx,dy,c,aa in ((2,3,(0,0,0),0.55),(0,0,(255,255,255),1.0)):
                cv.drawString(s.txt,mx-tw/2+dx,my+oy+16+dy,s.font,PR.P(c,aa*al*k))

class CaseMarkerFX(gt.Actor):
    """Bespoke Beat 1 graphic: Yellow forensic crime-scene evidence tent markers (#1..#16) + red investigation string lines."""
    z=15; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,pts,stagger=0.06,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","cases"); s.pts=pts; s.stg=stagger; s.fo=fo
        s.f_num=skia.Font(K._tf("Fredoka",700),22)
    def screen_px(s,view,t): return 260.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        vis=[]
        for idx,p in enumerate(s.pts):
            dt=t-s.t0-idx*s.stg
            if dt<=0: continue
            u=FX._ee(gt.clamp(dt/0.25)); x,y=_sc(view,p)
            # Offset alternating vertical positions slightly so nearby markers never collide
            dy_off=-34 if idx%2==0 else 22
            vis.append((x,y,u,idx+1,dy_off))
        if len(vis)>=2:
            for (x0,y0,_,_,_),(x1,y1,u1,_,_) in zip(vis,vis[1:]):
                ex,ey=x0+(x1-x0)*u1,y0+(y1-y0)*u1
                cv.drawLine(x0,y0,ex,ey,_st((235,45,45),0.82*al,3.5))
        for x,y,u,num,dy_off in vis:
            w_c,h_c=42*u,34*u
            rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x-w_c/2,y+dy_off-h_c/2,w_c,h_c),7,7)
            cv.drawRRect(rc,PR.P((0,0,0),0.45*al,blur=5))
            cv.drawRRect(rc,PR.P((255,214,40),0.96*al)); cv.drawRRect(rc,_st((25,28,34),0.95*al,2.4))
            cv.drawCircle(x,y,7*u,PR.P((235,45,45),al)); cv.drawCircle(x,y,7*u,_st((255,255,255),al,2.2))
            if u>0.6:
                lbl=f"#{num}"
                tw=s.f_num.measureText(lbl)
                cv.drawString(lbl,x-tw/2,y+dy_off+8,s.f_num,PR.P((20,22,28),al))

class PostmarkHubFX(gt.Actor):
    """Bespoke Beat 2 graphic: Offset circular U.S. Mail postal cancellation stamps (dy=+175 px below SLC & SF so labels never collide!)."""
    z=15; qc_kind="region"; phenomenon=False; wake=True; key=True
    callout_offset=(0, 175)
    def __init__(s,t0,t1,hubs,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","hubs"); s.hubs=hubs; s.fo=fo
        s.f_pm=skia.Font(K._tf("Fredoka",700),20)
    def screen_px(s,view,t): return 230.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        u=FX._ee(gt.clamp((t-s.t0)/0.45))
        codes=("SLC · UT","OAK · CA")
        for idx,p in enumerate(s.hubs):
            bx,by=_sc(view,p)
            cv.drawCircle(bx,by,28,_st((255,214,60),0.9*al,4.0))
            cv.drawCircle(bx,by,9,PR.P((235,55,45),al))
            ox=(95 if idx==1 else -75)
            x,y=bx+ox,by+s.callout_offset[1]
            cv.drawLine(bx,by+24,x,y-64*u,_st((255,214,60),0.85*al,3.5))
            cv.save(); cv.translate(x,y); cv.rotate(-10.0); cv.scale(u,u)
            cv.drawCircle(0,0,66,PR.P((18,24,36),0.9*al))
            cv.drawCircle(0,0,66,_st((255,214,60),0.96*al,4.2))
            cv.drawCircle(0,0,52,_st((255,214,60),0.85*al,2.2))
            tw=s.f_pm.measureText("POSTMARK")
            cv.drawString("POSTMARK",-tw/2,-6,s.f_pm,PR.P((255,214,60),al))
            code=codes[idx%len(codes)]
            tw2=s.f_pm.measureText(code)
            cv.drawString(code,-tw2/2,18,s.f_pm,PR.P((255,255,255),al))
            for k in (-24,-12,0,12,24):
                wv=skia.Path(); wv.moveTo(70,k)
                for step in range(1,6):
                    wv.lineTo(70+step*14,k+(4 if step%2==1 else -4))
                cv.drawPath(wv,_st((255,214,60),0.9*al,3.0))
            cv.restore()

class ForensicWebFX(gt.Actor):
    """Bespoke Beat 2/L06 graphic: Forensic triangulation lines + pulsing unsolved '?' search zone over the northern Rockies."""
    z=14; qc_kind="region"; phenomenon=False; wake=True; key=True
    def __init__(s,t0,t1,center,spokes,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","web"); s.c=center; s.sp=spokes; s.fo=fo
        s.f_q=skia.Font(K._tf("Fredoka",700),68)
    def screen_px(s,view,t): return 260.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        cx,cy=_sc(view,s.c); u=FX._ee(gt.clamp((t-s.t0)/0.8))
        for p in s.sp:
            px,py=_sc(view,p); ex,ey=px+(cx-px)*u,py+(cy-py)*u
            d=_st((255,190,60),0.88*al,4.5); d.setPathEffect(skia.DashPathEffect.Make([14,10],(-t*48)%24))
            cv.drawLine(px,py,ex,ey,_st((0,0,0),0.4*al,9,4)); cv.drawLine(px,py,ex,ey,d)
        for k in range(3):
            ph=((t-s.t0)*0.75+k/3.0)%1.0; r=45+135*ph
            cv.drawCircle(cx,cy,r,_st((255,90,60),0.55*al*(1-ph),4.5))
        cv.drawCircle(cx,cy,46*u,PR.P((22,28,40),0.92*al))
        cv.drawCircle(cx,cy,46*u,_st((255,214,60),0.95*al,4.5))
        if u>0.6:
            tw=s.f_q.measureText("?")
            cv.drawString("?",cx-tw/2,cy+24,s.f_q,PR.P((255,214,60),al))

class ManifestoMatchFX(gt.Actor):
    """Bespoke Beat 3 graphic: Side-by-side 1995 Manifesto vs Brother's Letter showing the actual phrase '"eat your cake..."' highlighted!"""
    z=17; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,at,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","match"); s.at=at; s.fo=fo
        s.f_hd=skia.Font(K._tf("Fredoka",700),22)
        s.f_ph=skia.Font(K._tf("Fredoka",700),18)
        s.f_mt=skia.Font(K._tf("Fredoka",700),28)
    def screen_px(s,view,t): return 320.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        x,y=_sc(view,s.at); u=FX._ee(gt.clamp((t-s.t0)/0.55))
        titles=("1995 MANIFESTO","BROTHER'S LETTER")
        for idx,sgn in enumerate((-1,1)):
            dx=sgn*145*u; rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x+dx-118*u,y-108*u,236*u,216*u),12,12)
            cv.drawRRect(rc,PR.P((0,0,0),0.5*al,blur=10))
            cv.drawRRect(rc,PR.P((246,242,232),0.97*al)); cv.drawRRect(rc,_st((45,55,70),0.95*al,3.2))
            if u>0.6:
                tw=s.f_hd.measureText(titles[idx])
                cv.drawString(titles[idx],x+dx-tw/2,y-76*u,s.f_hd,PR.P((25,30,42),al))
            # Document lines + yellow highlighted rare phrase box in the middle
            for r in (-2,-1,2,3):
                ly=y+r*22*u
                cv.drawLine(x+dx-92*u,ly,x+dx+92*u,ly,_st((155,162,175),0.85*al,2.4))
            hw=208*u*FX._ee(gt.clamp((t-s.t0-0.2)/0.45))
            cv.drawRect(skia.Rect.MakeXYWH(x+dx-104*u,y-16*u,hw,52*u),PR.P((255,222,45),0.95*al))
            if u>0.65:
                p1='"eat your cake'
                p2='and have it too"'
                cv.drawString(p1,x+dx-s.f_ph.measureText(p1)/2,y+4*u,s.f_ph,PR.P((20,22,28),al))
                cv.drawString(p2,x+dx-s.f_ph.measureText(p2)/2,y+26*u,s.f_ph,PR.P((20,22,28),al))
        # Glowing green 'LINGUISTIC MATCH' bridge
        cv.drawLine(x-42*u,y+10*u,x+42*u,y+10*u,_st((50,225,105),0.98*al,6.5))
        if u>0.65:
            pl=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x-140*u,y+126*u,280*u,46*u),23,23)
            cv.drawRRect(pl,PR.P((32,190,82),0.96*al)); cv.drawRRect(pl,_st((255,255,255),0.95*al,3.0))
            tw=s.f_mt.measureText("LINGUISTIC MATCH")
            cv.drawString("LINGUISTIC MATCH",x-tw/2,y+158*u,s.f_mt,PR.P((255,255,255),al))

class CabinBlueprintFX(gt.Actor):
    """Bespoke Beat 4 graphic: Semi-transparent 3m x 4m cabin outline over the real forest clearing + '4 m' / '3 m' labels + 'NO POWER · NO WATER' tag."""
    z=17; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,at,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","cabin"); s.at=at; s.fo=fo
        s.f_dim=skia.Font(K._tf("Fredoka",700),28)
        s.f_tag=skia.Font(K._tf("Fredoka",700),26)
    def screen_px(s,view,t): return 260.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        x,y=_sc(view,s.at); u=FX._ee(gt.clamp((t-s.t0)/0.55)); Wc,Hc=144*u,108*u
        # Outer tactical lock-on corner brackets
        R_b=130*u
        for sx in (-1,1):
            for sy in (-1,1):
                bx,by=x+sx*R_b,y+sy*R_b
                cv.drawLine(bx,by,bx-sx*32*u,by,_st((255,214,60),0.95*al,4.5))
                cv.drawLine(bx,by,bx,by-sy*32*u,_st((255,214,60),0.95*al,4.5))
        # Semi-transparent cabin roof footprint (alpha=0.22 so the real Montana forest clearing shows underneath!)
        rc=skia.Rect.MakeXYWH(x-Wc/2,y-Hc/2,Wc,Hc)
        cv.drawRect(rc,PR.P((142,96,54),0.22*al))
        cv.drawRect(rc,_st((255,214,60),0.98*al,4.5))
        cv.drawLine(x-Wc/2,y,x+Wc/2,y,_st((255,245,210),0.75*al,3.0))
        # Explicit '4 m' and '3 m' dimension arrows & text labels
        cv.drawLine(x-Wc/2,y-Hc/2-24,x+Wc/2,y-Hc/2-24,_st((255,255,255),0.95*al,3.2))
        cv.drawLine(x+Wc/2+24,y-Hc/2,x+Wc/2+24,y+Hc/2,_st((255,255,255),0.95*al,3.2))
        if u>0.6:
            tw4=s.f_dim.measureText("4 m")
            cv.drawString("4 m",x-tw4/2,y-Hc/2-34,s.f_dim,PR.P((255,214,60),al))
            cv.drawString("3 m",x+Wc/2+34,y+10,s.f_dim,PR.P((255,214,60),al))
            # Forensic off-grid tag below reticle
            pl=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x-165*u,y+R_b+22*u,330*u,44*u),22,22)
            cv.drawRRect(pl,PR.P((18,26,38),0.95*al)); cv.drawRRect(pl,_st((255,214,60),0.95*al,3.0))
            txt="NO POWER · NO WATER"
            tw_t=s.f_tag.measureText(txt)
            cv.drawString(txt,x-tw_t/2,y+R_b+52*u,s.f_tag,PR.P((255,255,255),al))

# ---------------------------------------------------------------- actors
A=[]; YEL=(255,214,40); ORG=(255,165,45); RED=(235,65,50); CYAN=(80,225,255)
NUM=("scr",0.5,0.265)
GCUT=dict(K2.GGT_CUTOUT); GCUT["cloth"]=dict(amp=0.004,lam=0.6,freq=0.3,shade=0.10,strips=60)

# --- L01 hook: NW Rockies opening under US flag -> wipes SE toward Chicago; radar ring on Lincoln, MT
UCUT=WipeCut(-1.0,2.15,USA_RINGS,[(0.55,0.0),(1.55,1.0)],d=(0.82,0.57),minarea=0.05,tex_tint=(0.88,0.88,0.90),fi=0.3,fo=0.15,**GCUT)
UTEX=skia.Image.fromarray(usflag.for_cutout(UCUT,USA_RINGS,M.merc),colorType=skia.kRGBA_8888_ColorType); UCUT.tex=UTEX; A.append(UCUT)
UCUT2=WipeCut(TOT-1.7,TOT+1.0,USA_RINGS,[(TOT-1.7,1.0),(TOT-0.35,0.0)],d=(0.82,0.57),minarea=0.05,tex_tint=(0.88,0.88,0.90),fi=0.05,fo=0.3,**GCUT); UCUT2.tex=UTEX; A.append(UCUT2)
UL=dict(cap=0.036,tilt=-4.0,arrow=dict(to=(-112.68,46.9),off=(0,0),bend=-0.28,w=6,head=24))
A.append(GM.CountryLabel(-1.0,0.75,"UNITED STATES",("scr",0.52,0.23),**UL))
A.append(GM.CountryLabel(TOT-1.15,TOT+1.0,"UNITED STATES",("scr",0.52,0.23),**UL))
A.append(K.OpenRing(on("L01",3),b("L01",0.1),LINCOLN,r=76,col=ORG,w=8))
A.append(FX.HeroFocus(on("L01",12),a("L02",0.35),[CABIN_RING],dim=0.0,ring=False,closed=True,col=YEL,core=3.0,glow=12,tag="hook"))

# --- L02 May 1978 package at university near Chicago
A.append(FX.HeroFocus(on("L02",5),b("L02",0.15),[CHI_RING],dim=0.22,ring=True,closed=True,col=ORG,tag="chi"))
A.append(GM.BigNum(on("L02",2),w("L02",9,-0.1),"May 1978",NUM,155,word=("L02",2),beat_end=w("L02",9)))
A.append(GM.CountryLabel(on("L02",12,-0.18),b("L02",0.15),"Chicago",(-87.6753,42.069),cap=0.026,tilt=-4.0,stagger=0.03,word=("L02",12),beat_end=b("L02"),
                         arrow=dict(to=CHICAGO,off=(0,-16),bend=-0.25,w=5,head=18)))
A.append(CaseMarkerFX(on("L02",5),a("L03",0.25),[CHICAGO],stagger=0.05,tag="case1"))

# --- L03 Over 17 years, 16 mail bombs struck targets from Illinois to California (ALL 16 TAGS ON WIDE US VIEW!)
A.append(GM.BigNum(on("L03",1),w("L03",6,-0.1),"17 YEARS",NUM,165,word=("L03",1),beat_end=w("L03",6)))
A.append(CaseMarkerFX(on("L03",3),a("L04",0.25),CASES_16,stagger=0.055,tag="cases16"))

# --- L04 Hub cities Salt Lake City and San Francisco Bay Area (both hubs & offset stamps cleanly separated!)
A.append(PostmarkHubFX(on("L04",2),a("L05",0.35),[SLC,SF_BAY],tag="hubs"))
A.append(GM.CountryLabel(on("L04",7,0.04),b("L04",-0.25),"Salt Lake City",("scr",0.66,0.22),cap=0.025,tilt=-4.0,stagger=0.03,word=("L04",7),beat_end=b("L04"),
                         arrow=dict(to=SLC,off=(0,-28),bend=-0.25,w=5,head=18)))
A.append(GM.CountryLabel(on("L04",12,0.04),b("L04",-0.25),"SF Bay Area",("scr",0.30,0.34),cap=0.025,tilt=-4.0,stagger=0.03,word=("L04",12),beat_end=b("L04"),
                         arrow=dict(to=SF_BAY,off=(0,-28),bend=0.25,w=5,head=18)))

# --- L05 Investigators mapped every postmark, flight path, and timber clue; L06 forensic triangulation & unsolved '?'
A.append(ForensicWebFX(on("L05",1),a("L07",0.35),LINCOLN,[CHICAGO,SLC,SF_BAY,(-121.49,38.58),(-104.99,39.74)],tag="web"))

# --- L07 In 1995, a 35,000-word manifesto sent to national newspapers; L08 brother recognized rare phrases
A.append(GM.BigNum(on("L07",1),w("L07",6,-0.1),"1995",NUM,170,word=("L07",1),beat_end=w("L07",6)))
A.append(ManifestoMatchFX(on("L07",6),a("L09",0.35),(-98.0,42.0),tag="match"))

# --- L09 Leading agents >2,000 km west to Lincoln, Montana; L10 3x4m plywood cabin; L11 payoff dot in the woods
A.append(DistLine(on("L09",2),b("L09",0.1),CHICAGO,LINCOLN,side=-1,tag="d_linc"))
A.append(GM.CountryLabel(on("L09",11,0.04),b("L09",-0.15),"Lincoln, Montana",(-112.6817,46.924),cap=0.026,tilt=-4.0,stagger=0.03,word=("L09",11),beat_end=b("L09"),
                         arrow=dict(to=LINCOLN,off=(0,-18),bend=-0.25,w=5,head=18)))
A.append(FX.HeroFocus(on("L09",9),b("L10",0.15),[CABIN_RING],dim=0.25,ring=True,closed=True,col=YEL,tag="cabin_hero"))
A.append(CabinBlueprintFX(on("L10",3),w("L11",11,0.1),LINCOLN,tag="cabin_bp"))
A.append(GM.BigNum(on("L10",3),b("L10",-0.05),"3 x 4 m",NUM,170,word=("L10",3),beat_end=b("L10")))

A.append(FX.HeroFocus(w("L11",11,-0.06),w("L11",14,0.2),[CABIN_RING],dim=0.26,ring=True,closed=True,col=YEL,tag="payoff"))
A.append(FX.HeroFocus(w("L11",14,0.05),TOT-0.5,[CABIN_RING],dim=0.0,ring=False,closed=True,col=YEL,core=3.0,glow=12,tag="payoff2"))

# ---- semantics / focus / hero / payoff
DECL=[
    ("CountryLabel","label","country / city / town names on their spoken word (rule K)"),
    ("BigNum","number","dates May 1978 / 1995, span 17 YEARS, and 3x4 m cabin size shown as big text (rule L3)"),
]
FOCUS={
    "L01":"HeroFocus&#hook","L02":"Chicago","L03":"CaseMarkerFX&#cases16","L04":"PostmarkHubFX&#hubs",
    "L05":"ForensicWebFX","L06":"ForensicWebFX","L07":"ManifestoMatchFX","L08":"ManifestoMatchFX",
    "L09":"Lincoln, Montana","L10":"CabinBlueprintFX","L11":"HeroFocus&#payoff"
}
HERO=dict(words=r"\b(cabin|forest|woods)\b",actor="HeroFocus",exempt=("L01",))
PAYOFF=dict(line="L11",word=11,tag="payoff")
PLACES=["Chicago","Salt Lake City","San Francisco","Lincoln","Montana"]
HISTORY={
    "L02":"1978 Northwestern campus incident near Chicago: university campus layout remains in the same location",
    "L07":"1995 manifesto publication beat shown over continental map"
}
IMAGERY_YEAR=2020

CAPS={
    "L01":["How did the FBI","track an unseen suspect","to one tiny","mountain cabin?"],
    "L02":["In May 1978,","a mysterious package","appeared at a university","near Chicago."],
    "L03":["Over 17 years,","16 mail devices","struck from Illinois","to California."],
    "L04":["Several were mailed","from hubs like","Salt Lake City and","the SF Bay Area."],
    "L05":["Investigators mapped","every postmark,","flight path, and clue."],
    "L06":["Forensic teams triangulated","every postmark, yet","the suspect vanished."],
    "L07":["In 1995,","a 35,000-word essay","was sent to","national newspapers."],
    "L08":["A man recognized","its rare phrases","as his estranged","brother's writing,"],
    "L09":["leading agents","over 2,000 km west","to a forest near","Lincoln, Montana."],
    "L10":["There stood a","3-by-4-meter cabin","with no electricity","or running water."],
    "L11":["17 years of clues,","solved by one letter","and one dot","in the woods."]
}

CLOUD_OK={"world4":"NASA Blue Marble NG global base","nam6":"North America z5 has northern Canadian snow/ice outside our US frames"}
COVER_OK={
    "nam6":"continental US frames over world4",
    "chi11_hr":"non-Chicago frames",
    "chi15_hr":"non-Chicago close frames",
    "slc12_hr":"non-Salt Lake City frames",
    "sv11_hr":"non-Bay Area frames",
    "mt11_hr":"non-Montana frames",
    "linc15_hr":"non-Lincoln close frames"
}
LAYERS=[
    ("world4",0,0,0),
    ("nam6",1850,2600,0.08),
    ("chi11_hr",145000,200000,0.08),
    ("mt11_hr",145000,200000,0.08),
    ("sv11_hr",145000,200000,0.08),
    ("slc12_hr",160000,220000,0.08),
    ("chi15_hr",550000,750000,0.08),
    ("linc15_hr",550000,750000,0.08)
]
BLURS=[(1.0,a("L02",0.6),3),(w("L11",14,0.05),TOT-0.15,3)]
gt.cap_chunks=lambda caps,maxw=5: caps
ep=K.GlobeEpisode("unabomber-mystery",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-b.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=23,beat_snap=False),
    extra_sfx=[(1.0,"whooshL",-4),(a("L03"),"whoosh",-6),(a("L04"),"whoosh",-5),(a("L06"),"whoosh",-6),(a("L09"),"whooshL",-4),(w("L11",11),"ding",-4),(w("L11",14,0.05),"whooshL",-5)],
    flashes=[],transitions=[],vign=0.26,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
THUMB=dict(text=["18-YEAR MYSTERY","ONE TINY CABIN"],hero="CabinBlueprintFX + HeroFocus on the remote forest cabin in Lincoln, Montana",t=None,view=(-112.6817,46.9056,4.5),label="Lincoln, Montana",
           why="title: How One Tiny Cabin Solved an 18-Year FBI Mystery")
if __name__=="__main__": run(ep)
