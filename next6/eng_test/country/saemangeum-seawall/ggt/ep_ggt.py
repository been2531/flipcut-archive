"""saemangeum-seawall — GGT map template build t1 (2026-10-22 KST), ~59 s, ONE render after preflight --release.
Opening: whole South Korea under the waving Taegukgi + SOUTH KOREA label/arrow, the seawall already glowing on the west coast; one
continuous EaseCam dives to Saemangeum, measures the 33.9 km wall, compares it with the Dutch record, rewinds to the tidal flat (tide in/out),
rebuilds it (1991 -> gap sealed 2006 -> 2010), shows its underwater footprint, the new land vs Seoul, the road, the two sluice gates,
then pulls back to frame 0 (loop).
Facts (official): 새만금개발청 방조제 page (33.9 km, 1991-2010, avg height 36 m / max 54 m, avg base 290 m, 2 sluice gates 신시/가력);
korea.kr 2010-04-26 MAFRA briefing (started 1991-11-28, currents up to 7 m/s, 1.4 km longer than the Afsluitdijk 32.5 km, -50 km Gunsan-Buan,
40,100 ha = 2/3 of Seoul); Guinness World Records 'Longest sea dam' (33.9 km, completed 27 Apr 2010); 새만금개발공사 (409 km2).
Geometry: seawall crest = OSM 새만금로/새만금북로 (data/seawall.json); gates = OSM lock_gate ways; basin = schematic (OSM wall + approx. old coast)."""
import sys,os,json,math,numpy as np
sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
import ggt_fx as FX
import gt, ggt_kit as K, props as PR, skia, icons_hf, ggt_kit2 as K2, ggt_motion as GM
HERE=os.path.dirname(os.path.abspath(__file__)); EPD=os.path.dirname(HERE)
sys.path.insert(0,HERE); import kflag
K.make_lut_grade("ggt2","ggt","/workspace/next6/eng_test/research1021/replica/fit/lut_ggt2.json"); gt.M.set_grade("ggt2")
gt.M.set_preclean(dict(chroma=4.0,sea=0.008,sea_px=40,dither=0.5,land_destripe=0.85,land_src="bmng",land_match=1.0,land_detail=1.0))
from gt import M,Cutout,run,W,H
from epkit import Timeline
icons_hf.enable(); icons_hf.enable_lib()
K.set_captions("ggt")
for n in ("NeonTerr","GlowRoute","FlowArrows","Footprint","SeoulShape","CarFX","FadeCut","WipeCut","HeroFocus"): K.ROLL_SHAPES.add(n)
COUNTRY="KOR"
OPENING_STYLE=dict(flag="spreads from the Yellow Sea onto the land as a west->east wave (recedes back to sea at the loop)",focus="west-coast seawall line",
                   camera="low over the Yellow Sea, rolled -90 deg (east up, peninsula side-on), pushes east, unrolls into the dive")
TLK=dict(gaps={},default_gap=0.05,head=0.0,tail=2.0)
TL=Timeline(HERE,**TLK)
a=lambda L,d=0.0:TL.a(L)+d; b=lambda L,d=0.0:TL.b(L)+d; w=lambda L,i,d=0.0:TL.w(L,i)+d; TOT=TL.total
LEAD=-0.08
def on(L,i,d=LEAD): return w(L,i,d)
# ---------------------------------------------------------------- data
SW=[tuple(p) for p in json.load(open(f"{EPD}/data/seawall.json"))["path"]]          # S (Daehang-ri, Buan) -> N (Biung-do) -> E (Naecho-do)
BASIN=json.load(open(f"{EPD}/data/basin.json"))["basin"]
LAT0=35.82; CL=math.cos(math.radians(LAT0))
def dm(p,q): return math.hypot((p[0]-q[0])*111320*CL,(p[1]-q[1])*110950)
CUM=np.r_[0,np.cumsum([dm(p,q) for p,q in zip(SW,SW[1:])])]
def cut_at(f0,f1):
    """sub-polyline of the wall between path fractions f0..f1 (interpolated ends)"""
    L=CUM[-1]; m0,m1=f0*L,f1*L; out=[]
    def at(m):
        i=min(len(CUM)-2,int(np.searchsorted(CUM,m,side="right")-1)); u=(m-CUM[i])/max(1e-9,CUM[i+1]-CUM[i])
        return (SW[i][0]+(SW[i+1][0]-SW[i][0])*u,SW[i][1]+(SW[i+1][1]-SW[i][1])*u)
    out.append(at(m0)); out+= [SW[i] for i in range(len(SW)) if m0<CUM[i]<m1]; out.append(at(m1)); return out
def frac_of(p): i=int(np.argmin([dm(p,q) for q in SW])); return CUM[i]/CUM[-1]
GAPC=(126.500,35.777); GF=frac_of(GAPC); GH=1150/CUM[-1]                      # final-closure gap (dike 2, sealed Apr 2006), +-1.15 km
SINSI=(126.4790,35.8155); GARYEOK=(126.5245,35.7316)                          # OSM lock_gate ways 신시배수갑문 / 가력 (lock gates)
GUNSAN=(126.7369,35.968); BUAN=(126.733,35.7317); GIMJE=(126.885,35.803)
WALLMID=(126.515,35.83)
KOR=M.BYISO["KOR"]["rings"]
def km(k,lat=LAT0): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k,lat))
# ---------------------------------------------------------------- camera (one continuous EaseCam, loop = frame 0)
J0=V(124.3,35.9,560)                                                    # t3 opening: low over the Yellow Sea west of Korea, rolled east-up
WALL=(126.553,35.815)
SEGS=[(0.0,0.95,V(127.0,35.85,760),"move"),                                    # push east: the whole peninsula side-on by ~0.9 s (flag wave)
      (0.95,1.6,V(127.25,35.85,720),"drift"),                                   # whole Korea, label, wall glowing
      (1.6,a("L02",0.55),V(WALL[0],WALL[1],52),"move"),                         # dive to Saemangeum
      (a("L02",0.55),a("L03",0.0),V(126.552,35.82,42),"drift"),                 # callout
      (a("L03",0.0),a("L04",0.0),V(126.565,35.815,29),"drift"),                 # 33.9 km trace (zoom in)
      (a("L04",0.0),a("L05",0.0),V(126.545,35.83,43),"drift"),                  # Guinness (ease out)
      (a("L05",0.0),a("L06",0.0),V(126.565,35.885,36),"drift"),                 # Dutch line (pan north)
      (a("L06",0.0),a("L07",0.0),V(126.62,35.845,47),"drift"),                  # tidal flat (pan east, out)
      (a("L07",0.0),a("L08",0.0),V(126.60,35.83,61),"drift"),                   # tide in/out (out)
      (a("L08",0.0),a("L09",0.0),V(126.56,35.82,42),"drift"),                   # 1991: building from both ends (in)
      (a("L09",0.0),a("L09",1.6),V(GAPC[0]-0.004,GAPC[1],9.5),"move"),           # zoom to the gap
      (a("L09",1.6),a("L10",0.0),V(GAPC[0]+0.002,GAPC[1]+0.004,8.0),"drift"),
      (a("L10",0.0),a("L11",0.0),V(GAPC[0],GAPC[1]-0.002,6.2),"drift"),          # sealed
      (a("L11",0.0),a("L11",1.6),V(126.55,35.825,43),"move"),                   # whole wall
      (a("L11",1.6),a("L12",0.0),V(126.545,35.83,35),"drift"),
      (a("L12",0.0),a("L12",1.5),V(126.503,35.872,7.8),"move"),                 # crest close-up: underwater footprint
      (a("L12",1.5),a("L13",0.0),V(126.507,35.866,6.2),"drift"),
      (a("L13",0.0),a("L13",1.3),V(126.585,35.83,44),"move"),                   # new land
      (a("L13",1.3),a("L14",0.0),V(126.595,35.835,50),"drift"),
      (a("L14",0.0),a("L15",0.0),V(126.61,35.85,77),"drift"),                   # 400 km2 vs Seoul (out)
      (a("L15",0.0),a("L15",2.6),V(126.66,35.86,55),"drift"),                   # Gunsan -> Buan road (in, east)
      (a("L15",2.6),a("L16",0.0),V(126.65,35.835,70),"drift"),                  # (out, south)
      (a("L16",0.0),a("L16",1.3),V(126.502,35.774,17),"move"),                  # two sluice gates
      (a("L16",1.3),a("L17",0.0),V(126.500,35.776,13.5),"drift"),
      (a("L17",0.0),TOT-0.8,V(127.1,35.85,760),"move"),                        # pull back: whole Korea side-on
      (TOT-0.8,TOT,J0,"drift")]                                                  # glide back over the Yellow Sea = frame 0                                              # back to frame 0
cam=GM.EaseCam(J0,SEGS,loop=True)
# ---------------------------------------------------------------- local graphics (playbook L: phenomena = on-map graphics)
def _ll2s(view,p): return gt.scr(view,*p)
def _ppm(view,p):
    q=(p[0]+0.01,p[1]); x0,_=gt.scr(view,*p); x1,_=gt.scr(view,*q); return abs(x1-x0)/(0.01*111320*math.cos(math.radians(p[1])))
class FlowArrows(gt.Actor):
    """water rushing between p_from -> p_to (real points): bright chevrons + streaks inside a capsule of width_m (true scale,
    min px), clipped; envelope in/out. Used for the closing-gap currents (7 m/s) and the sluice-gate exchange."""
    z=9; qc_kind="region"
    def __init__(s,t0,t1,p_from,p_to,width_m=1500,n=4,speed=0.9,col=(225,245,255),fi=0.3,fo=0.35,minpx=70,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.p0=p_from; s.p1=p_to; s.wm=width_m; s.n=n; s.sp=speed; s.col=col; s.fi=fi; s.fo=fo; s.minpx=minpx
        r=np.random.default_rng(4); s.rx=r.random(36); s.ry=r.random(36)*2-1; s.rl=0.6+r.random(36)
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,s.fi,s.fo)
        if al<=0.01: return
        x0,y0=_ll2s(view,s.p0); x1,y1=_ll2s(view,s.p1); dx,dy=x1-x0,y1-y0; L=math.hypot(dx,dy)+1e-6; ux,uy=dx/L,dy/L; nx,ny=-uy,ux
        hw=max(s.minpx,s.wm*_ppm(view,s.p0))/2
        cap=skia.Path(); cap.moveTo(x0+nx*hw,y0+ny*hw); cap.lineTo(x1+nx*hw,y1+ny*hw); cap.lineTo(x1-nx*hw,y1-ny*hw); cap.lineTo(x0-nx*hw,y0-ny*hw); cap.close()
        cv.save(); cv.clipPath(cap,doAntiAlias=True)
        g=skia.GradientShader.MakeLinear([(x0,y0),(x1,y1)],[skia.Color4f(0.35,0.75,1.0,0.0),skia.Color4f(0.35,0.75,1.0,0.40*al),skia.Color4f(0.35,0.75,1.0,0.0)],[0,0.5,1])
        cv.drawPaint(PR.P(shader=g,a=1.0))
        st=PR.P((235,250,255),0.75*al,stroke=3.2); st.setStrokeCap(skia.Paint.kRound_Cap)
        for i in range(len(s.rx)):
            u=(s.rx[i]+(t-s.t0)*s.sp*1.6*s.rl[i])%1.0; px,py=x0+dx*u+nx*hw*s.ry[i]*0.85,y0+dy*u+ny*hw*s.ry[i]*0.85; ln=min(90,0.18*L)*s.rl[i]
            cv.drawLine(px-ux*ln,py-uy*ln,px,py,st)
        sz=min(hw*0.85,0.06*W)
        for k in range(s.n):
            u=((t-s.t0)*s.sp+k/s.n)%1.0; px,py=x0+dx*u,y0+dy*u; fa=math.sin(math.pi*u)
            ch=skia.Path(); ch.moveTo(px-ux*sz+nx*sz*1.15,py-uy*sz+ny*sz*1.15); ch.lineTo(px,py); ch.lineTo(px-ux*sz-nx*sz*1.15,py-uy*sz-ny*sz*1.15)
            q=PR.P((255,255,255),0.85*al*fa,stroke=10); q.setStrokeCap(skia.Paint.kRound_Cap); q.setStrokeJoin(skia.Paint.kRound_Join)
            sh=PR.P((0,30,60),0.35*al*fa,stroke=14,blur=6); cv.save(); cv.translate(0,4); cv.drawPath(ch,sh); cv.restore(); cv.drawPath(ch,q)
        cv.restore()
class Footprint(gt.Actor):
    """the wall's underwater body at TRUE scale: average base width 290 m (SDA) as a translucent deep band under the 30 m crest,
    edges dashed white; grows out from the crest line (0.6 s)."""
    z=7; qc_kind="region"
    def __init__(s,t0,t1,pts,base_m=290.0,fi=0.6,fo=0.4,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.pts=pts; s.bm=base_m; s.fi=fi; s.fo=fo
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        u=FX._ee((t-s.t0)/s.fi); wpx=max(6.0,s.bm*_ppm(view,s.pts[len(s.pts)//2]))*(0.12+0.88*u)
        p=FX._path(view,s.pts,close=False)
        def st(c,a_,wd,bl=0):
            q=PR.P(c,a_,stroke=wd,blur=bl) if bl else PR.P(c,a_,stroke=wd); q.setStrokeCap(skia.Paint.kButt_Cap); q.setStrokeJoin(skia.Paint.kRound_Join); return q
        cv.drawPath(p,st((10,40,70),0.55*al,wpx+8,6)); cv.drawPath(p,st((40,110,170),0.62*al,wpx))
        # dashed edges = toe of the slope
        ed=skia.Path(); s_=skia.Paint(AntiAlias=True,Style=skia.Paint.kStroke_Style,StrokeWidth=wpx+2.5); s_.getFillPath(p,ed)
        dp=PR.P((235,248,255),0.9*al,stroke=2.2); dp.setPathEffect(skia.DashPathEffect.Make([14,9],(t*30)%23)); cv.drawPath(ed,dp)
class SeoulShape(gt.Actor):
    """Seoul's real outline (Natural Earth admin-1, area-preserving shift to this latitude) slides in from the north onto the new land."""
    z=12; qc_kind="region"
    def __init__(s,t0,t1,ring,to,slide=0.8,fo=0.4,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); r=np.asarray(ring,float); c=r.mean(0)
        sc=math.cos(math.radians(c[1]))/math.cos(math.radians(to[1]))          # keep true km size at the new latitude
        s.rel=np.c_[(r[:,0]-c[0])*sc,(r[:,1]-c[1])]; s.to=to; s.sl=slide; s.fo=fo
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.25,s.fo)
        if al<=0.01: return
        u=FX._ee((t-s.t0)/s.sl); off=(1-u)*0.55
        pts=[(s.to[0]+x,s.to[1]+y+off) for x,y in s.rel]; p=FX._path(view,pts)
        cv.save(); cv.translate(0,8); cv.drawPath(p,PR.P((0,0,0),0.35*al,blur=8)); cv.restore()
        cv.drawPath(p,PR.P((255,255,255),0.22*al)); cv.drawPath(p,PR.P((255,255,255),al,stroke=3.0))
class CarFX(gt.Actor):
    """top-down car graphic (illustrative size) driving along the REAL crest road (OSM) with eased start/stop and a glowing trail."""
    z=21; qc_kind="region"; vehicle=True; wake=True
    def __init__(s,t0,t1,path,col=(250,250,250),fi=0.25,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.path=np.array(path,float); s.col=col; s.fi=fi; s.fo=fo
        d=np.diff(s.path,axis=0); s.cum=np.r_[0,np.cumsum(np.hypot(d[:,0]*CL,d[:,1]))]
    def _at(s,m):
        m=float(np.clip(m,0,s.cum[-1])); i=min(len(s.cum)-2,int(np.searchsorted(s.cum,m,side="right")-1)); u=(m-s.cum[i])/max(1e-12,s.cum[i+1]-s.cum[i])
        return s.path[i]+(s.path[i+1]-s.path[i])*u
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,s.fi,s.fo)
        if al<=0.01: return
        u=0.5-0.5*math.cos(math.pi*gt.clamp((t-s.t0)/max(1e-6,s.t1-s.t0))); m=u*s.cum[-1]
        n=24; tr=skia.Path()
        for k in range(n+1):
            x,y=gt.scr(view,*s._at(max(0,m-s.cum[-1]*0.22*(1-k/n)))); tr.moveTo(x,y) if k==0 else tr.lineTo(x,y)
        cv.drawPath(tr,PR.P((255,236,150),0.55*al,stroke=12,blur=8)); cv.drawPath(tr,PR.P((255,250,220),0.8*al,stroke=3.5))
        p=gt.scr(view,*s._at(m)); q=gt.scr(view,*s._at(m+s.cum[-1]*0.004)); ang=math.degrees(math.atan2(q[1]-p[1],q[0]-p[0]))
        cv.save(); cv.translate(*p); cv.rotate(ang); Lc,Bc=34,16
        body=skia.RRect.MakeRectXY(skia.Rect(-Lc/2,-Bc/2,Lc/2,Bc/2),5,5)
        cv.save(); cv.translate(2,4); cv.drawRRect(body,PR.P((0,0,0),0.45*al,blur=4)); cv.restore()
        cv.drawRRect(body,PR.P((200,30,40),al)); cv.drawRRect(body,PR.P((90,10,15),0.8*al,stroke=1.2))
        cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(Lc*0.06,-Bc*0.36,Lc*0.30,Bc*0.36),2,2),PR.P((40,55,70),al))     # windscreen
        cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-Lc*0.40,-Bc*0.32,-Lc*0.22,Bc*0.32),2,2),PR.P((40,55,70),al))    # rear window
        cv.drawRect(skia.Rect(-Lc*0.18,-Bc*0.40,Lc*0.04,Bc*0.40),PR.P((235,70,75),al))                                     # roof highlight
        cv.restore()
# ---------------------------------------------------------------- actors
class WallErase(gt.Actor):
    """'before the wall': paints the already-finished dyke (2016 imagery) back to sea along the REAL OSM crest corridor for the
    1991-2006 beats, so only the construction lines show progress. Inpaint = normalised blur of the surrounding sea + sea texture;
    vegetated island pixels (G>>B) are kept, so the real islands on the line stay."""
    z=-50; qc_kind="skip"
    def __init__(s,t0,t1,pts,width_m=650,fi=0.45,fo=0.45,trim=0.012,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); n=len(pts); s.pts=pts[int(n*trim):n-int(n*trim)]; s.wm=width_m; s.fi=fi; s.fo=fo
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,s.fi,s.fo)
        if al<=0.01: return
        from scipy.ndimage import gaussian_filter
        P=np.array([gt.scr(view,*p) for p in s.pts]); hw=max(7.0,s.wm*_ppm(view,s.pts[len(s.pts)//2])/2)
        m=int(hw*6+20); x0=int(max(0,P[:,0].min()-m)); x1=int(min(W,P[:,0].max()+m)); y0=int(max(0,P[:,1].min()-m)); y1=int(min(H,P[:,1].max()+m))
        if x1-x0<8 or y1-y0<8: return
        img=cv.getSurface().makeImageSnapshot(skia.IRect.MakeLTRB(x0,y0,x1,y1)).toarray(colorType=skia.kRGBA_8888_ColorType)[...,:3].astype(np.float32)
        ms=skia.Surface(x1-x0,y1-y0); mc=ms.getCanvas(); mc.clear(skia.Color(0,0,0,255)); pa=skia.Path(); pa.moveTo(P[0,0]-x0,P[0,1]-y0)
        for x,y in P[1:]: pa.lineTo(x-x0,y-y0)
        q=skia.Paint(AntiAlias=True,Style=skia.Paint.kStroke_Style,StrokeWidth=2*hw,Color=skia.Color(255,255,255,255)); q.setStrokeCap(skia.Paint.kRound_Cap); q.setStrokeJoin(skia.Paint.kRound_Join); mc.drawPath(pa,q)
        M=ms.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)[...,0].astype(np.float32)/255
        R,G,B=img[...,0],img[...,1],img[...,2]; veg=((G-B)>16)&(G>=R-4)&(G<150)
        Mk=M*(1-gaussian_filter(veg.astype(np.float32),1.2))
        keep=1-np.clip(M*1.0,0,1); sg=max(4.0,hw*1.3)
        num=np.stack([gaussian_filter(img[...,c]*keep,sg) for c in range(3)],-1); den=gaussian_filter(keep,sg)[...,None]+1e-4; fill=num/den
        sh=int(round(2.6*hw)); src=np.roll(img,sh,axis=1); tex=src-np.stack([gaussian_filter(src[...,c],3) for c in range(3)],-1)
        fill=fill+0.45*np.clip(tex,-18,18)
        a_=gaussian_filter(Mk,1.0)[...,None]*al
        out=img*(1-a_)+fill*a_
        cv.drawImage(skia.Image.fromarray(np.dstack([np.clip(out,0,255).astype(np.uint8),np.full(out.shape[:2],255,np.uint8)]),colorType=skia.kRGBA_8888_ColorType),x0,y0)
class RockFill(gt.Actor):
    """construction graphic: shaded boulders drop into the REAL final gap (dike 2) from both closure ends inward, each with a
    splash ring; the middle stays open in L09 and closes before 'sealed' (L10). Boulder size is illustrative (schematic)."""
    z=10; qc_kind="region"
    def __init__(s,t0,t1,pts,t_part,t_seal,n=150,band_m=380,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.pts=np.array(pts,float); s.fo=fo; s.bm=band_m
        d=np.diff(s.pts,axis=0); s.cum=np.r_[0,np.cumsum(np.hypot(d[:,0]*CL,d[:,1]))]
        r=np.random.default_rng(11); u=np.sort(r.random(n)); s.u=u; s.lat=(r.random(n)*2-1)*0.85; s.sz=9+r.random(n)*11
        s.shape=[0.72+0.38*r.random(7) for _ in range(n)]; s.rot=r.random(n)*6.28; s.tone=r.random(n)
        rank=np.argsort(np.argsort(np.minimum(u,1-u))); k=rank/(n-1); s.tland=np.where(k<0.72,t0+0.25+(k/0.72)*(t_part-t0-0.45),t_part+0.25+((k-0.72)/0.28)*(t_seal-t_part-0.35))
    def _at(s,u):
        m=u*s.cum[-1]; i=min(len(s.cum)-2,int(np.searchsorted(s.cum,m,side="right")-1)); f=(m-s.cum[i])/max(1e-12,s.cum[i+1]-s.cum[i])
        p=s.pts[i]+(s.pts[i+1]-s.pts[i])*f; return p,s.pts[i+1]-s.pts[i]
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.05,s.fo)
        if al<=0.01: return
        ppm=_ppm(view,tuple(s.pts[len(s.pts)//2])); band=max(10.0,s.bm*ppm/2); sc=max(0.7,min(1.6,ppm*1000/135))
        # rubble mound (the growing causeway) under the boulders: from each closure end to its current fill front
        land=s.tland<=t; fl=max([0.0]+[s.u[i] for i in range(len(s.u)) if land[i] and s.u[i]<0.5]); fr=min([1.0]+[s.u[i] for i in range(len(s.u)) if land[i] and s.u[i]>=0.5])
        for ua,ub in ((0.0,fl),(fr,1.0)):
            if ub-ua<0.005: continue
            pm=skia.Path()
            for j,uu in enumerate(np.linspace(ua,ub,24)):
                q_,_=s._at(uu); x,y=gt.scr(view,*q_); pm.moveTo(x,y) if j==0 else pm.lineTo(x,y)
            def st_(c,a_,wd,bl=0):
                q=PR.P(c,a_,stroke=wd,blur=bl) if bl else PR.P(c,a_,stroke=wd); q.setStrokeCap(skia.Paint.kRound_Cap); q.setStrokeJoin(skia.Paint.kRound_Join); return q
            cv.drawPath(pm,st_((235,245,250),0.35*al,band*2.3+10,6)); cv.drawPath(pm,st_((40,34,30),0.55*al,band*2.0+4,4))
            cv.drawPath(pm,st_((128,118,104),0.95*al,band*1.85)); cv.drawPath(pm,st_((176,166,150),0.8*al,band*0.7,3))
        for i in np.argsort(s.tland):
            dt=t-s.tland[i]
            if dt<-0.3: continue
            p,dv=s._at(s.u[i]); x,y=gt.scr(view,*p); x2,y2=gt.scr(view,p[0]+dv[0]*0.01,p[1]+dv[1]*0.01); L=math.hypot(x2-x,y2-y)+1e-6; nx,ny=-(y2-y)/L,(x2-x)/L
            x+=nx*band*s.lat[i]; y+=ny*band*s.lat[i]; r_=s.sz[i]*sc
            if dt<0: u=1+dt/0.3; yo=-70*(1-u)**2; k_=1.18-0.18*u; aa=al*u
            else: yo=0; k_=1.0; aa=al
            if 0<=dt<0.45:                                    # splash ring + foam
                e=dt/0.45; rr=r_*(1.1+1.9*e); cv.drawCircle(x,y,rr,PR.P((235,248,255),0.75*(1-e)*al,stroke=2.5))
                for j in range(5):
                    an=s.rot[i]+j*1.256; cv.drawCircle(x+math.cos(an)*rr*0.9,y+math.sin(an)*rr*0.55,2.2*(1-e)+0.6,PR.P((255,255,255),0.8*(1-e)*al))
            cv.save(); cv.translate(x,y+yo); cv.rotate(math.degrees(s.rot[i])); cv.scale(k_,k_)
            pth=skia.Path(); sh=s.shape[i]
            for j in range(7):
                an=j*2*math.pi/7; px,py=math.cos(an)*r_*sh[j],math.sin(an)*r_*sh[j]*0.82
                pth.moveTo(px,py) if j==0 else pth.lineTo(px,py)
            pth.close()
            cv.save(); cv.rotate(-math.degrees(s.rot[i])); cv.translate(3+0.4*(-yo)*0.1,5-yo*0.6); cv.rotate(math.degrees(s.rot[i])); cv.drawPath(pth,PR.P((0,15,25),0.5*aa,blur=4)); cv.restore()
            tn=s.tone[i]; hi=(int(212+20*tn),int(204+16*tn),int(188+10*tn)); mid=(int(138+18*tn),int(128+14*tn),int(116+10*tn)); lo=(62,57,52)
            c0=-math.degrees(s.rot[i]); lx,ly=math.cos(math.radians(c0-135))*r_*0.45,math.sin(math.radians(c0-135))*r_*0.45
            g=skia.GradientShader.MakeRadial((lx,ly),r_*1.5,[skia.Color(*hi,int(255*aa)),skia.Color(*mid,int(255*aa)),skia.Color(*lo,int(255*aa))],[0,0.5,1])
            cv.drawPath(pth,PR.P(shader=g,a=1.0)); cv.drawPath(pth,PR.P((40,36,32),0.7*aa,stroke=1.3))
            cv.restore()
A=[]; CYAN=(80,225,255); YEL=(255,214,40); ORG=(255,140,40); GRN=(110,215,95); SAND=(214,170,100)
NUM=("scr",0.5,0.185)
def P(t0,t1,name,pos,px,word,**kw):
    kw.setdefault("off",(0,-210)); return GM.Prop(t0,t1,"lib:"+name,pos,px,word=word,**kw)
def cnt(fmt,v0,v1,t0,d=0.7,dec=0):
    def f(t): u=GM._eoc((t-t0)/d); v=v0+(v1-v0)*u; return fmt.format(round(v,dec) if dec else int(round(v)))
    return f
class FadeCut(Cutout):
    def __init__(s,t0,t1,shape,fi=0.4,fo=0.5,**kw): super().__init__(t0,t1,shape,popin=False,**kw); s.fi_=fi; s.fo_=fo
    def life(s,t,fi=None,fo=None): return gt.Actor.life(s,t,s.fi_,s.fo_)
    def kout(s,t,fo=0.2): return 1.0
class WipeCut(FadeCut):
    """flag cut-out revealed/removed by a straight front moving along map direction d (canvas = north-up map; drawn on the rolled card).
    keys [(t,u)], u = fraction hidden (1 = no flag). Front = white foam line + cyan wash clipped to the country (a wave)."""
    def __init__(s,t0,t1,shape,keys,d=(1.0,0.0),**kw):
        super().__init__(t0,t1,shape,**kw); s.keys=keys; n=math.hypot(*d); s.d=(d[0]/n,d[1]/n); s.rings=shape
    def u(s,t):
        k=s.keys
        if t<=k[0][0]: return k[0][1]
        for (ta,ua),(tb,ub) in zip(k,k[1:]):
            if t<=tb:
                v=(t-ta)/max(1e-6,tb-ta)
                if getattr(s,"ease",True): v=v*v*(3-2*v)
                return ua+(ub-ua)*v
        return k[-1][1]
    def draw(s,cv,view,t):
        u=s.u(t)
        if u>=0.999: return
        sh=skia.Path()
        for r in s.rings:
            P=[gt.scr(view,*p) for p in r]; pa=skia.Path(); pa.moveTo(*P[0])
            for q in P[1:]: pa.lineTo(*q)
            pa.close(); sh.addPath(pa)
        b=sh.computeTightBounds(); dx,dy=s.d; px,py=-dy,dx
        cs=[x*dx+y*dy for x in (b.left(),b.right()) for y in (b.top(),b.bottom())]; s0,s1=min(cs)-30,max(cs)+30
        sf=s1-(s1-s0)*(1-u)                       # visible: dot >= sf ... grows from the far (+d) side? no: from the -d side (sea side)
        sf=s0+(s1-s0)*(1-u)                       # visible part = dot <= sf : the flag spreads along +d
        R_=8000; cx,cy=dx*sf,dy*sf
        clip=skia.Path(); clip.moveTo(cx+px*R_,cy+py*R_); clip.lineTo(cx-px*R_,cy-py*R_); clip.lineTo(cx-px*R_-dx*R_,cy-py*R_-dy*R_); clip.lineTo(cx+px*R_-dx*R_,cy+py*R_-dy*R_); clip.close()
        cv.save(); cv.clipPath(clip,doAntiAlias=True); super().draw(cv,view,t); cv.restore()
        if 0.002<u<0.998:
            cv.save(); cv.clipPath(sh,doAntiAlias=True)
            a0,a1=(cx+px*R_,cy+py*R_),(cx-px*R_,cy-py*R_)
            g=skia.GradientShader.MakeLinear([(cx,cy),(cx-dx*90,cy-dy*90)],[skia.Color4f(0.75,0.95,1.0,0.55),skia.Color4f(0.45,0.85,1.0,0.0)])
            band=skia.Path(); band.moveTo(*a0); band.lineTo(*a1); band.lineTo(a1[0]-dx*90,a1[1]-dy*90); band.lineTo(a0[0]-dx*90,a0[1]-dy*90); band.close()
            cv.drawPath(band,PR.P(shader=g,a=1.0))
            q=PR.P((255,255,255),0.55,stroke=26,blur=12); cv.drawLine(*a0,*a1,q); cv.drawLine(*a0,*a1,PR.P((255,255,255),0.95,stroke=5))
            cv.restore()
GCUT=dict(K2.GGT_CUTOUT); GCUT["cloth"]=dict(GCUT["cloth"])
# --- L01 hook: whole South Korea under the waving Taegukgi, SOUTH KOREA label + arrow; the seawall glows on the west coast; dive
KCUT=WipeCut(-1.0,2.0,KOR,[(0.0,1.0),(0.2,0.86),(1.0,0.32),(1.15,0.0)],d=(1.0,0.0),minarea=0.05,tex_tint=(0.86,0.86,0.88),fi=0.01,fo=0.45,**GCUT)   # t3: wave from the sea
KTEX=skia.Image.fromarray(kflag.for_cutout(KCUT,KOR,M.merc),colorType=skia.kRGBA_8888_ColorType); KCUT.tex=KTEX; KCUT.ease=False; A.append(KCUT)   # linear: the front crosses the mainland over ~0.8 s
KCUT2=WipeCut(a("L17",0.5),TOT+1.0,KOR,[(TOT-0.75,0.0),(TOT,1.0)],d=(1.0,0.0),minarea=0.05,tex_tint=(0.86,0.86,0.88),fi=0.45,fo=0.3,**GCUT); KCUT2.tex=KTEX; A.append(KCUT2)   # recedes to sea = frame 0
KL=dict(cap=0.036,tilt=-5.0,arrow=dict(to=(127.6,37.25),off=(0,-6),bend=0.25,w=6,head=24))
A.append(GM.CountryLabel(-1.0,1.45,"SOUTH KOREA",("scr",0.5,0.17),**KL))
A.append(GM.CountryLabel(TOT-1.9,TOT+1.0,"SOUTH KOREA",("scr",0.5,0.17),**KL))
A.append(FX.HeroFocus(-1.0,b("L01",0.1),[SW],dim=0.0,ring=False,core=3.0,glow=12,tag="hook"))
A.append(FX.HeroFocus(on("L01",6),b("L01",0.1),[SW],dim=0.0,ring=True,trace=False,tag="hookring"))
# --- L02 naming beat: callout + ring + subtle surround dim (H2/H3)
A.append(FX.HeroFocus(on("L02",3),b("L02",0.05),[SW],dim=0.25,ring=True,tag="name"))
A.append(GM.CountryLabel(on("L02",3,0.04),b("L02",-0.45),"Saemangeum Seawall",(126.53,36.02),cap=0.024,tilt=-5.0,stagger=0.03,word=("L02",3),beat_end=b("L02"),
                         arrow=dict(to=(126.512,35.905),off=(0,0),bend=0.25,w=5,head=20)))
# --- L03 33.9 km: trace draws along the real wall with the count-up; L04 Guinness record -> trophy on the wall
A.append(FX.HeroFocus(on("L03",2),b("L03",0.0),[SW],dim=0.0,ring=False,draw_on=1.3,core=3.0,glow=12,tag="measure"))
A.append(GM.BigNum(on("L03",2),b("L03",-0.1),lambda t: f"{min(33.9,33.9*GM._eoc((t-on('L03',2))/1.3)):.1f} km",NUM,175,word=("L03",2),beat_end=b("L03")))
A.append(FX.HeroFocus(a("L04",0.0),b("L04",0.0),[SW],dim=0.0,ring=False,tag="record"))
A.append(P(on("L04",4),b("L04",-0.15),"trophy",WALLMID,215,("L04",4),off=(-150,-120),beat_end=b("L04"),exit="shrink"))
# --- L05 the Dutch record (Afsluitdijk 32.5 km) drawn ALONG our wall in orange, stopping 1.4 km short; flag disc rides its head
NLF=K.flag("Flag_of_the_Netherlands")
DUT=cut_at(0.0,32.5/33.9)
A.append(K2.GlowRoute(on("L05",0),w("L05",6,0.2),DUT,dur=1.7,col=ORG,w=9,glow=26,avatar=NLF,avatar_size=72))
A.append(FX.HeroFocus(w("L05",3,-0.1),b("L05",0.1),[cut_at(32.5/33.9,1.0)],dim=0.0,ring=True,core=4.0,glow=16,col=(255,230,90),draw_on=0.4,tag="extra"))
A.append(GM.BigNum(on("L05",3),b("L05",-0.1),"+1.4 km",NUM,175,word=("L05",3),beat_end=b("L05")))
A.append(GM.FlagBadge(on("L05",6),b("L05",-0.05),DUT[-1],NLF,size=120,off=(0,95),crop=(0.5,0.5,0.95),word=("L05",6),beat_end=b("L05")))
# --- L06 'before it': the bay as a tidal flat (sand tint), low water ebbing out; L07 the Yellow Sea pours in and out (graphics)
A.append(K2.NeonTerr(on("L06",3),b("L06",0.1),[np.array(BASIN)],col=SAND,minarea=0))
A.append(FX.WaterSurge(on("L06",3),b("L06",0.0),[BASIN],front=((126.40,35.82),(126.76,35.84),[(on("L06",3),0.75),(b("L06"),0.05)]),
                       flow=((126.76,35.84),(126.40,35.82)),col=(60,150,220),a=0.40,n_streaks=30,tag="ebb"))
A.append(GM.CountryLabel(on("L07",5,0.04),b("L07",0.2),"Yellow Sea",(126.44,35.70),cap=0.026,tilt=-4.0,stagger=0.03,word=("L07",5),beat_end=b("L07")))
A.append(FX.WaterSurge(on("L07",1),w("L07",8,0.1),[BASIN],front=((126.40,35.82),(126.76,35.84),[(on("L07",1),0.0),(w("L07",8),1.0)]),
                       flow=((126.40,35.82),(126.76,35.84)),col=(40,150,255),a=0.45,chevrons=3,fo=0.15,tag="tide"))
A.append(FX.WaterSurge(w("L07",8,0.1),b("L07",0.15),[BASIN],front=((126.40,35.82),(126.76,35.84),[(w("L07",8,0.1),1.0),(b("L07",0.15),0.1)]),
                       flow=((126.76,35.84),(126.40,35.82)),col=(40,150,255),a=0.45,chevrons=3,fi=0.05,tag="tideout"))
# --- L08 1991: the wall grows from both headlands; L09 rock dumped into 7 m/s currents through the last gap; L10 sealed 2006
A.append(GM.BigNum(on("L08",1),b("L08",-0.1),"1991",NUM,190,word=("L08",1),beat_end=b("L08"),enter="slam"))
SOUTHW=cut_at(0.0,GF-GH); NORTHW=cut_at(GF+GH,1.0)[::-1]; GAPW=cut_at(GF-GH-0.002,GF+GH+0.002)
A.append(K2.GlowRoute(on("L08",2),a("L11",0.2),SOUTHW,dur=2.2,col=YEL,w=10,glow=28))
A.append(K2.GlowRoute(on("L08",2),a("L11",0.2),NORTHW,dur=2.6,col=YEL,w=10,glow=28))
A.append(FlowArrows(on("L09",3),w("L10",4,0.1),(GAPC[0]-0.03,GAPC[1]-0.012),(GAPC[0]+0.03,GAPC[1]+0.012),width_m=2300,n=4,speed=1.1,tag="current"))
A.append(WallErase(a("L08",0.05),a("L11",0.25),SW,tag="before"))
A.append(RockFill(on("L09",1),a("L11",0.2),GAPW,b("L09",-0.1),on("L10",4),tag="rockfill"))
A.append(GM.BigNum(on("L09",6),b("L09",-0.05),"7 m/s",NUM,175,word=("L09",6),beat_end=b("L09")))
A.append(K2.GlowRoute(on("L10",4),a("L11",0.2),GAPW,dur=0.5,col=YEL,w=10,glow=28))
A.append(FX.HeroFocus(on("L10",2),b("L10",0.1),[GAPW],dim=0.25,ring=True,core=3.0,glow=12,draw_on=0.3,tag="gap"))
A.append(GM.BigNum(on("L10",6),b("L10",-0.05),"2006",NUM,190,word=("L10",6),beat_end=b("L10"),enter="slam"))
# --- L11 2010, 19 years: the whole wall glows (hero trace)
A.append(FX.HeroFocus(on("L11",2),b("L11",0.1),[SW],dim=0.0,ring=False,core=3.0,glow=12,draw_on=0.8,tag="done"))
A.append(GM.BigNum(on("L11",6),w("L11",8,-0.45),"2010",NUM,190,word=("L11",6),beat_end=w("L11",8,-0.45),enter="slam"))
A.append(GM.BigNum(on("L11",8),b("L11",-0.05),"19 years",NUM,160,word=("L11",8),beat_end=b("L11")))
# --- L12 36 m tall, mostly underwater: true-scale 290 m underwater body under the crest on 'underwater'
FOOT=cut_at(frac_of((126.487,35.835)),frac_of((126.531,35.912)))
A.append(FX.HeroFocus(on("L12",1),b("L12",0.1),[FOOT],dim=0.0,ring=False,core=2.6,glow=9,draw_on=0.5,tag="crest"))
A.append(GM.BigNum(on("L12",2),w("L12",5,-0.1),"36 m",NUM,185,word=("L12",2),beat_end=w("L12",5)))
A.append(Footprint(on("L12",6),b("L12",0.15),FOOT,tag="underwater"))
# --- L13 behind it the old sea becomes new land (green fill spreading from the old coast); L14 400 km2 + Seoul outline
A.append(FX.WaterSurge(on("L13",4),b("L14",0.1),[BASIN],front=((126.78,35.84),(126.44,35.82),[(on("L13",4),0.0),(b("L13",0.1),1.0)]),
                       col=(150,232,70),a=0.55,n_streaks=0,tag="newland"))
A.append(GM.BigNum(on("L14",1),w("L14",4,-0.1),cnt("{} km²",0,400,on("L14",1),0.8),NUM,165,word=("L14",1),beat_end=w("L14",4)))
SEO=max(gt.rings_of(("KOR","Seoul")),key=len)
A.append(SeoulShape(on("L14",4),b("L14",0.15),SEO,(126.615,35.84),tag="seoul"))
A.append(GM.CountryLabel(on("L14",9,0.04),b("L14",0.3),"Seoul",(126.615,35.84),cap=0.028,tilt=-4.0,stagger=0.03,word=("L14",9),beat_end=b("L14")))
# --- L15 the road on top: Gunsan -> Buan, old inland drive (orange, schematic) vs the wall road (car on the real crest road)
OLDR=[(126.715,35.955),(126.80,35.905),(126.86,35.85),GIMJE,(126.86,35.76),(126.79,35.735),(126.745,35.728)]
A.append(GM.CountryLabel(on("L15",11,0.04),b("L15",-0.3),"Gunsan",(126.735,35.985),cap=0.028,tilt=-4.0,stagger=0.03,word=("L15",11),beat_end=b("L15",-0.3)))
A.append(GM.CountryLabel(on("L15",13,0.04),b("L15",-0.1),"Buan",(126.765,35.680),cap=0.028,tilt=-4.0,stagger=0.03,word=("L15",13),beat_end=b("L15",-0.1)))
A.append(K2.GlowRoute(on("L15",7),w("L15",12,0.05),OLDR,dur=0.9,col=ORG,w=8,glow=20))
NEWR=list(reversed(SW))+[(126.555,35.693),(126.60,35.705),(126.68,35.715),(126.745,35.728)]
NEWR=[(126.70,35.962),(126.62,35.954)]+[p for p in reversed(SW)][1:]+[(126.60,35.703),(126.68,35.716),(126.745,35.728)]
A.append(FX.HeroFocus(on("L15",4),w("L15",12,0.1),[SW],dim=0.0,ring=False,core=3.0,glow=12,draw_on=0.5,tag="road"))
A.append(K2.GlowRoute(w("L15",12,0.0),b("L15",0.15),NEWR,dur=1.3,col=YEL,w=10,glow=26))
A.append(CarFX(w("L15",12,0.0),b("L15",-0.2),NEWR,tag="car"))
A.append(GM.BigNum(on("L15",15),b("L15",-0.05),"-50 km",NUM,175,word=("L15",15),beat_end=b("L15")))
# --- L16 two sluice gates exchange seawater (rings on the real gates + water flowing in, then out)
for i,p in enumerate((SINSI,GARYEOK)): A.append(K.OpenRing(on("L16",3)+0.12*i,b("L16",-0.05),p,r=62,col=YEL,w=8))
for p,ang in ((SINSI,-0.35),(GARYEOK,0.15)):
    d=(math.cos(ang)*0.045,math.sin(ang)*0.045*CL); po=(p[0]-d[0],p[1]-d[1]); pi=(p[0]+d[0],p[1]+d[1])
    A.append(FlowArrows(on("L16",7),w("L16",9,0.05),po,pi,width_m=1300,n=3,speed=1.0,minpx=90,tag="gate_in"))
    A.append(FlowArrows(w("L16",9,0.05),b("L16",0.2),pi,po,width_m=1300,n=3,speed=1.0,minpx=90,fi=0.15,tag="gate_out"))
A.append(GM.BigNum(on("L16",2),w("L16",7,-0.1),"2 gates",NUM,160,word=("L16",2),beat_end=w("L16",7)))
# --- L17 payoff: one wall, Korea's map redrawn -> pull back to frame 0 (wall glowing, flag fill, label)
A.append(FX.HeroFocus(on("L17",1),TOT+1.0,[SW],dim=0.0,ring=False,core=3.0,glow=12,tag="payoff"))
# ---- plan semantics for preflight (playbook L): (match, kind, why[, allow])
DECL=[("CountryLabel","label","country / place names on their word (rule K)"),
      ("BigNum","number","numbers and years shown as big text (rule L3)"),
      ("trophy","prop","'Guinness calls it the longest' = a world record -> trophy on the wall"),
      ("FlagBadge","badge","Dutch flag disc marks 'the Dutch record holder' on its stopping point")]
FOCUS={"L01":"HeroFocus&#hook","L02":"Saemangeum","L03":"BigNum&@L03","L04":"trophy","L05":"GlowRoute","L06":"NeonTerr","L07":"WaterSurge&#tide",
       "L08":"BigNum:1991","L09":"FlowArrows&#current","L10":"HeroFocus&#gap","L11":"BigNum:2010","L12":"Footprint","L13":"WaterSurge&#newland",
       "L14":"SeoulShape","L15":"CarFX","L16":"OpenRing","L17":"HeroFocus&#payoff"}
HERO=dict(words=r"\b(wall|seawall)\b",actor="HeroFocus",exempt=())
CAPS={"L01":["Why did South Korea","build a wall","straight across the sea?"],"L02":["This is","the Saemangeum Seawall,","on the west coast."],
      "L03":["It runs 33.9 kilometers","between two headlands."],"L04":["Guinness calls it","the longest sea wall on Earth,"],
      "L05":["1.4 kilometers longer","than the Dutch record holder."],"L06":["Before it,","this bay was","a vast tidal flat,"],
      "L07":["and twice a day,","the Yellow Sea","poured in and out."],"L08":["In 1991,","crews started","closing it off,"],
      "L09":["dumping rock into currents","up to 7 meters per second."],"L10":["The last gap","was sealed in 2006,"],
      "L11":["and the wall was finished","in 2010,","after 19 years."],"L12":["It averages 36 meters tall,","but most of it","is underwater."],
      "L13":["Behind it,","the old sea","is becoming new land:"],"L14":["about 400 square kilometers,","two thirds","the size of Seoul."],
      "L15":["And on top runs a road","that cuts the drive","from Gunsan to Buan","by 50 kilometers."],
      "L16":["Today, just two sluice gates","still let seawater","in and out."],"L17":["One wall,","and Korea's map","was redrawn."]}
LAYERS=[("world4",0,0,0),("asia6",500,1100,0.04),("kor9",2100,4700,0.05),("sm11_v",41000,58000,0.04),("sm12_v",105000,160000,0.04),("sm13c_v",200000,290000,0.04),("sm14_v",430000,620000,0.03)]
BLURS=[(1.7,a("L02",0.4),4),(a("L09",0.05),a("L09",1.5),3),(a("L11",0.05),a("L11",1.5),3),(a("L12",0.05),a("L12",1.4),3),(a("L13",0.05),a("L13",1.2),3),
       (a("L16",0.05),a("L16",1.2),3),(a("L17",0.3),TOT-0.15,4)]
ROLL=[(0.0,-90.0),(0.55,-90.0),(2.6,0.0),(a("L17",0.2),0.0),(TOT-0.8,-90.0),(TOT,-90.0)]   # east-up side-on opening, unrolls during the dive; loop rolls back
gt.cap_chunks=lambda caps,maxw=5: caps
ep=K.GlobeEpisode("saemangeum-seawall",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-a.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=11,beat_snap=False),
    extra_sfx=[(1.65,"whooshL",-4),(a("L09"),"whoosh",-6),(on("L10",4),"thud",-5),(a("L11"),"whooshL",-5),(a("L12"),"whoosh",-6),(a("L13"),"whooshL",-5),
               (on("L07",1),"sweep",-7),(a("L16"),"whoosh",-6),(a("L17",0.3),"whooshL",-4)],
    flashes=[],transitions=[],vign=0.25,auto_flash=False,build_dir="build_ggt",blurs=BLURS,roll=ROLL,**TLK)
# thumbnail plan (preflight "thumb"; built by geo_template/thumbs, no video re-render)
THUMB=dict(text=["33 KM WALL","ACROSS THE SEA"],hero="HeroFocus#name (the glowing 33.9 km seawall cutting across the sea)",t=None,view=(126.55,35.83,40),label="Saemangeum",
           why="title: South Korea built a 33 km wall across the sea")
if __name__=="__main__": run(ep)
