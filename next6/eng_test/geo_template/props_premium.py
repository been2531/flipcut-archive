"""props_premium — higher-finish props for the GGT completeness pass (Korea first).
phone2: premium smartphone (graphite/titanium frame, glass, dynamic island, status bar, home bar, real-map screens)
document: aged official paper sheet (history/parchment beats) - header band, seal, text lines, curl shadow
map_screen(): phone screen showing a real satellite crop (maps3 mosaic) with real points, search bar, route, result card"""
import math,json,skia,numpy as np
import props as R
from props import P,C,rrect,shade,INK
FONTS="/usr/share/fonts/truetype/sand-box/google"
TF_UI=skia.Typeface.MakeFromFile(f"{FONTS}/Poppins/Poppins-SemiBold.ttf")
TF_UIB=skia.Typeface.MakeFromFile(f"{FONTS}/Poppins/Poppins-Bold.ttf") or TF_UI
TF_UIR=skia.Typeface.MakeFromFile(f"{FONTS}/Poppins/Poppins-Medium.ttf") or TF_UI
def _txt(cv,s,x,y,size,col,a=1.0,tf=None,align="l"):
    f=skia.Font(tf or TF_UI,size); f.setSubpixel(True); w=f.measureText(s)
    ox={"l":0,"c":-w/2,"r":-w}[align]; cv.drawString(s,x+ox,y,f,P(col,a)); return w
def phone2(cv,x,y,r,t=0.0,a=1.0,screen=None,rot=0.0,col=(58,60,66),tilt=0.0,dark_status=False):
    """premium phone, centre-anchored; r = half-height. screen(cv,w,h) draws the display."""
    cv.save(); cv.translate(x,y); cv.rotate(rot)
    w,h=r*0.49,r; rad=r*0.16; d=r*0.045
    # soft ambient + contact shadow
    cv.drawPath(rrect(-w+r*0.10,-h+r*0.18,w+r*0.16,h+r*0.20,rad),P((0,0,0),0.30*a,blur=r*0.16))
    cv.drawPath(rrect(-w+r*0.03,-h+r*0.05,w+r*0.06,h+r*0.07,rad),P((0,0,0),0.35*a,blur=r*0.035))
    # body depth (side band, brushed metal gradient)
    side=rrect(-w+d*0.5,-h+d,w+d*0.5,h+d,rad)
    cv.drawPath(side,P(a=a,shader=skia.GradientShader.MakeLinear([(-w,0),(w,0)],[C(shade(col,0.55)),C(shade(col,0.95)),C(shade(col,0.45))],[0,0.6,1])))
    # side buttons
    for (y0,y1) in ((-0.52,-0.30),): cv.drawPath(rrect(w-r*0.01,h*y0,w+r*0.035,h*y1,r*0.015),P(shade(col,0.9),a))
    for (y0,y1) in ((-0.62,-0.52),(-0.45,-0.30),(-0.26,-0.11)): cv.drawPath(rrect(-w-r*0.035,h*y0,-w+r*0.01,h*y1,r*0.015),P(shade(col,0.9),a))
    shell=rrect(-w,-h,w,h,rad)
    cv.drawPath(shell,P(a=a,shader=skia.GradientShader.MakeLinear([(-w,-h),(w,h)],[C(shade(col,1.9)),C(shade(col,1.1)),C(shade(col,0.75)),C(shade(col,1.35))],[0,0.35,0.75,1])))
    # polished chamfer highlights
    cv.drawPath(rrect(-w+r*0.012,-h+r*0.012,w-r*0.012,h-r*0.012,rad*0.94),P((255,255,255),0.55*a,stroke=r*0.008))
    cv.drawPath(rrect(-w+r*0.026,-h+r*0.026,w-r*0.026,h-r*0.026,rad*0.88),P((0,0,0),0.55*a,stroke=r*0.006))
    # black glass + bezel
    bez=r*0.03; glass=rrect(-w+bez,-h+bez,w-bez,h-bez,rad*0.82); cv.drawPath(glass,P((8,9,12),a))
    bz=r*0.055; scr=rrect(-w+bz,-h+bz,w-bz,h-bz,rad*0.70)
    sw,sh=2*(w-bz),2*(h-bz)
    cv.save(); cv.clipPath(scr,doAntiAlias=True)
    cv.drawRect(skia.Rect(-w,-h,w,h),P((240,242,246),a))
    if screen: cv.save(); cv.translate(-w+bz,-h+bz); screen(cv,sw,sh); cv.restore()
    # status bar: time, signal, wifi-ish, battery (drawn, no logos)
    sc=(255,255,255) if dark_status else (18,20,26); sy=-h+bz+r*0.085
    _txt(cv,"9:41",-w+bz+r*0.09,sy+r*0.018,r*0.052,sc,a,TF_UIB)
    bx=w-bz-r*0.10
    cv.drawPath(rrect(bx-r*0.035,sy-r*0.022,bx+r*0.035,sy+r*0.016,r*0.01),P(sc,0.9*a,stroke=r*0.005)); cv.drawRect(skia.Rect(bx-r*0.028,sy-r*0.015,bx+r*0.02,sy+r*0.009),P(sc,a))
    for i in range(4): cv.drawRect(skia.Rect(bx-r*0.15+i*r*0.017,sy+r*0.014-r*0.009*(i+1),bx-r*0.139+i*r*0.017,sy+r*0.014),P(sc,a))
    # dynamic island
    cv.drawPath(rrect(-r*0.13,-h+bz+r*0.045,r*0.13,-h+bz+r*0.115,r*0.035),P((0,0,0),a)); cv.drawCircle(r*0.085,-h+bz+r*0.08,r*0.014,P((30,34,48),a))
    # home indicator
    cv.drawPath(rrect(-r*0.14,h-bz-r*0.035,r*0.14,h-bz-r*0.022,r*0.01),P((18,20,26),0.75*a))
    # glass reflections: broad diagonal sheen + soft top edge light
    g=skia.Path(); g.moveTo(-w,-h*0.05); g.lineTo(-w*0.05,-h); g.lineTo(w*0.55,-h); g.lineTo(-w,h*0.62); g.close()
    cv.drawPath(g,P(a=a,shader=skia.GradientShader.MakeLinear([(-w,-h),(w*0.2,0)],[C((255,255,255),0.16),C((255,255,255),0.03)])))
    cv.restore()
    cv.drawPath(glass,P((255,255,255),0.10*a,stroke=r*0.004))
    cv.restore()
# ------------------------------------------------------------------ real-map phone screens
_MOS={}
def mosaic(name="seoul14"):
    if name not in _MOS:
        from PIL import Image; Image.MAX_IMAGE_PIXELS=None
        j=json.load(open(f"/workspace/next6/eng_test/maps3/{name}.json")); im=np.asarray(Image.open(f"/workspace/next6/eng_test/maps3/{name}.jpg").convert("RGB"))
        img=skia.Image.fromarray(np.dstack([im,np.full(im.shape[:2],255,np.uint8)]),colorType=skia.kRGBA_8888_ColorType).withDefaultMipmaps()
        _MOS[name]=(img,j)
    return _MOS[name]
def _mpx(j,lon,lat):
    x=math.radians(lon); y=math.log(math.tan(math.pi/4+math.radians(lat)/2))
    return (x-j["x0"])/(j["x1"]-j["x0"])*j["w"], (j["ytop"]-y)/(j["ytop"]-j["ybot"])*j["h"]
SAMPM=skia.SamplingOptions(skia.CubicResampler.Mitchell())
_OSM={}
def osm_base(prefix):
    if prefix not in _OSM:
        from PIL import Image
        im=np.asarray(Image.open(prefix+".png").convert("RGB")); j=json.load(open(prefix+".json"))
        _OSM[prefix]=(skia.Image.fromarray(np.dstack([im,np.full(im.shape[:2],255,np.uint8)]),colorType=skia.kRGBA_8888_ColorType).withDefaultMipmaps(),j)
    return _OSM[prefix]
def map_screen(center,pts,accent=(3,199,90),span_m=2200,user=None,nearest=None,search=None,query="shelter",route=0.0,found=-1.0,card=-1.0,dist_m=None,t=0.0,bar=True,dots=1.0,mos="seoul14",dot_r=None,osm=None):
    """returns screen(cv,w,h): real satellite crop centred on center (lon,lat), span_m metres across the screen width;
    pts = (N,2) lon/lat of real shelters drawn as small accent dots; user/nearest lon/lat; search 0..1 typing; route 0..1; found/card = seconds since"""
    if osm:
        img,j=osm_base(osm); mp=lambda lon,lat:((lon-j["lon0"])*j["kx"],(j["lat1"]-lat)*j["ky"]); MPP=1/j["ppm"]
    else:
        img,j=mosaic(mos); mp=lambda lon,lat:_mpx(j,lon,lat); MPP=None
    P2=np.asarray(pts,float)
    def f(cv,w,h):
        cx,cy=mp(*center); mpp=MPP or 40075016.7*math.cos(math.radians(center[1]))/(2**j["z"]*256)   # metres per base px
        k=w/(span_m/mpp)
        def S(lon,lat): X,Y=mp(lon,lat); return w/2+(X-cx)*k, h*0.52+(Y-cy)*k
        cv.save(); cv.translate(w/2,h*0.52); cv.scale(k,k); cv.translate(-cx,-cy)
        pp=skia.Paint(); cv.drawImage(img,0,0,SAMPM,pp); cv.restore()
        if not osm:
            cv.drawRect(skia.Rect(0,0,w,h),P((255,255,255),0.06))            # map-app lift
            cv.drawRect(skia.Rect(0,0,w,h),P(a=1,shader=skia.GradientShader.MakeLinear([(0,0),(0,h*0.25)],[C((0,0,0),0.35),C((0,0,0),0)])))
        rr=dot_r or w*0.022
        if dots>0 and len(P2):
            for lo,la in P2:
                X,Y=S(lo,la)
                if -10<X<w+10 and -10<Y<h+10:
                    cv.drawCircle(X,Y+1.5,rr*1.25,P((0,0,0),0.35*dots,blur=1.5)); cv.drawCircle(X,Y,rr*1.25,P((255,255,255),dots)); cv.drawCircle(X,Y,rr*0.85,P(accent,dots))
        if user is not None and nearest is not None and route>0:
            (ux,uy),(nx,ny)=S(*user),S(*nearest); pts_=[(ux,uy),(ux,(uy+ny)/2),(nx,(uy+ny)/2),(nx,ny)]
            segs=[math.hypot(b[0]-a[0],b[1]-a[1]) for a,b in zip(pts_,pts_[1:])]; L=sum(segs)*min(1,route); path=skia.Path(); path.moveTo(*pts_[0]); acc=0
            for (a_,b_),sl in zip(zip(pts_,pts_[1:]),segs):
                if acc+sl<=L: path.lineTo(*b_); acc+=sl
                else: u=(L-acc)/max(1e-6,sl); path.lineTo(a_[0]+(b_[0]-a_[0])*u,a_[1]+(b_[1]-a_[1])*u); break
            cv.drawPath(path,P((255,255,255),1,stroke=w*0.045)); cv.drawPath(path,P((40,120,255),1,stroke=w*0.03))
        if user is not None:
            ux,uy=S(*user); ph=(t*1.2)%1
            cv.drawCircle(ux,uy,w*(0.04+0.08*ph),P((40,120,255),0.35*(1-ph))); cv.drawCircle(ux,uy,w*0.042,P((0,0,0),0.3,blur=3))
            cv.drawCircle(ux,uy,w*0.04,P((255,255,255))); cv.drawCircle(ux,uy,w*0.028,P((40,120,255)))
        if nearest is not None and found>=0:
            nx,ny=S(*nearest); kk=min(1.2,max(0,R.spring(found) if hasattr(R,"spring") else _spring(found)))
            cv.drawCircle(nx,ny,w*0.09*(1+0.6*((t*1.5)%1)),P(accent,0.4*(1-(t*1.5)%1)))
            cv.save(); cv.translate(nx,ny); cv.scale(kk,kk); R.mappin(cv,0,0,w*0.085,0,1,col=accent,icon="shelter"); cv.restore()
        if bar:   # search pill
            y0=h*0.075; y1=y0+h*0.072; br=skia.RRect.MakeRectXY(skia.Rect(w*0.05,y0,w*0.95,y1),(y1-y0)/2,(y1-y0)/2)
            cv.drawRRect(br.makeOffset(0,3) if hasattr(br,"makeOffset") else br,P((0,0,0),0.25,blur=5)); cv.drawRRect(br,P((255,255,255)))
            mx,my=w*0.115,(y0+y1)/2; cv.drawCircle(mx,my-1,h*0.013,P(accent,1,stroke=h*0.0055)); cv.drawLine(mx+h*0.01,my+h*0.009,mx+h*0.019,my+h*0.018,P(accent,1,stroke=h*0.0065))
            if search is None or search<=0: _txt(cv,"Search places",w*0.18,my+h*0.011,h*0.03,(150,154,166),1,TF_UIR)
            else:
                n=int(round(len(query)*min(1,search))); tw=_txt(cv,query[:n],w*0.18,my+h*0.011,h*0.032,(20,22,30),1,TF_UI)
                if search<1 and int(t*4)%2==0: cv.drawRect(skia.Rect(w*0.18+tw+2,my-h*0.018,w*0.18+tw+4.5,my+h*0.016),P(accent))
            cv.drawCircle(w*0.88,my,h*0.019,P(accent,0.9))
        if card>=0:    # result sheet slides up
            u=min(1,card/0.35); u=1-(1-u)**3; y0=h*(1.0-0.205*u)
            cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(0,y0-4,w,h+40),h*0.04,h*0.04),P((0,0,0),0.25,blur=8))
            cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(0,y0,w,h+40),h*0.04,h*0.04),P((255,255,255)))
            cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(w*0.42,y0+h*0.012,w*0.58,y0+h*0.019),4,4),P((200,204,212)))
            R.shelter(cv,w*0.13,y0+h*0.10,w*0.07,0,1,post=False)
            _txt(cv,"Civil-defense shelter",w*0.24,y0+h*0.068,h*0.03,(20,22,30),1,TF_UIB)
            _txt(cv,f"Nearest  ·  {dist_m} m" if dist_m else "Nearest",w*0.24,y0+h*0.112,h*0.026,(90,96,110),1,TF_UIR)
            gb=skia.RRect.MakeRectXY(skia.Rect(w*0.06,y0+h*0.135,w*0.94,y0+h*0.185),h*0.025,h*0.025); cv.drawRRect(gb,P(accent))
            _txt(cv,"Directions",w*0.5,y0+h*0.170,h*0.028,(255,255,255),1,TF_UIB,"c")
    return f
def _spring(t,k=12,z=0.45):
    if t<=0: return 0.0
    return 1-math.exp(-z*k*t)*math.cos(k*math.sqrt(1-z*z)*t)
# ------------------------------------------------------------------ paper document (history beats)
def document(cv,x,y,r,t=0.0,a=1.0,seed=0,head=(120,40,30),title=None,seal=True,rot=0.0):
    """aged paper sheet, centre-anchored, r = half-height (A4 ratio)"""
    rg=np.random.default_rng(seed); cv.save(); cv.translate(x,y); cv.rotate(rot)
    w,h=r*0.72,r
    cv.drawPath(rrect(-w+r*0.05,-h+r*0.09,w+r*0.08,h+r*0.12,r*0.02),P((40,20,5),0.40*a,blur=r*0.08))
    pg=skia.Path(); pg.moveTo(-w,-h); pg.lineTo(w,-h); pg.lineTo(w,h-r*0.12); pg.quadTo(w-r*0.02,h-r*0.02,w-r*0.14,h); pg.lineTo(-w,h); pg.close()
    cv.drawPath(pg,P(a=a,shader=skia.GradientShader.MakeRadial((-w*0.2,-h*0.3),r*1.5,[C((247,236,208)),C((233,214,174)),C((205,178,128))],[0,0.6,1])))
    cv.save(); cv.clipPath(pg,doAntiAlias=True)
    for i in range(14):   # foxing spots
        cv.drawCircle(float(rg.uniform(-w,w)),float(rg.uniform(-h,h)),float(rg.uniform(r*0.01,r*0.05)),P((150,110,60),0.10*a,blur=r*0.02))
    cv.drawRect(skia.Rect(-w,-h,w,-h+r*0.2),P(head,0.88*a))
    for i in range(3): cv.drawRect(skia.Rect(-w*0.8,-h+r*0.065+i*r*0.045,-w*0.8+w*(0.9-0.25*i),-h+r*0.088+i*r*0.045),P((245,230,200),0.85*a))
    y0=-h+r*0.34
    for i in range(int(9)):
        ww=w*(1.6-0.5*rg.random()) if i%4!=3 else w*0.8
        cv.drawRect(skia.Rect(-w*0.82,y0+i*r*0.12,-w*0.82+ww,y0+i*r*0.12+r*0.035),P((95,75,50),0.55*a))
    # curled corner
    cr=skia.Path(); cr.moveTo(w,h-r*0.12); cr.quadTo(w-r*0.05,h-r*0.07,w-r*0.14,h); cr.lineTo(w-r*0.13,h-r*0.13); cr.close()
    cv.drawPath(cr,P((190,160,110),a)); cv.restore()
    cv.drawPath(pg,P((120,85,45),0.7*a,stroke=max(1.5,r*0.012)))
    if seal:
        sx,sy=w*0.45,h*0.62; cv.drawCircle(sx,sy,r*0.17,P((170,30,30),0.85*a,stroke=r*0.03)); cv.drawCircle(sx,sy,r*0.115,P((170,30,30),0.55*a,stroke=r*0.012))
        for i in range(8):
            an=i*math.pi/4; cv.drawCircle(sx+math.cos(an)*r*0.07,sy+math.sin(an)*r*0.07,r*0.012,P((170,30,30),0.7*a))
    cv.restore()
R.PROPS.update(phone2=phone2,document=document)
# ------------------------------------------------------------------ nature / structures (higher finish)
def pine(cv,x,y,r,t=0.0,a=1.0,col=(46,128,72),seed=0):
    """layered pine (bottom-anchored), r = height/2; three shaded tiers, light from top-left, gentle sway"""
    sw=math.sin(t*1.3+seed)*r*0.02; cv.save(); cv.translate(x,y)
    R.contact(cv,0,0,r*0.5,a)
    cv.drawPath(rrect(-r*0.07,-r*0.45,r*0.07,0,r*0.03),P(a=a,shader=skia.GradientShader.MakeLinear([(-r*0.07,0),(r*0.07,0)],[C((140,96,60)),C((92,60,36))])))
    for i,(yb,wd,ht) in enumerate(((-r*0.35,0.62,0.85),(-r*0.85,0.50,0.75),(-r*1.3,0.36,0.70))):
        tip=(sw*(i+1),yb-r*ht); p=skia.Path(); p.moveTo(-r*wd,yb); p.quadTo(-r*wd*0.4,yb-r*ht*0.35,tip[0],tip[1]); p.quadTo(r*wd*0.4,yb-r*ht*0.35,r*wd,yb); p.quadTo(0,yb+r*0.08,-r*wd,yb); p.close()
        cv.drawPath(p,P(a=a,shader=skia.GradientShader.MakeLinear([(-r*wd,yb-r*ht),(r*wd,yb)],[C(shade(col,1.35)),C(col),C(shade(col,0.6))],[0,0.45,1])))
        h=skia.Path(); h.moveTo(tip[0],tip[1]); h.quadTo(-r*wd*0.3,yb-r*ht*0.3,-r*wd*0.85,yb-r*0.02); h.lineTo(-r*wd*0.5,yb-r*0.03); h.quadTo(-r*wd*0.1,yb-r*ht*0.4,tip[0],tip[1]); h.close()
        cv.drawPath(h,P((255,255,255),0.13*a)); cv.drawPath(p,P(shade(col,0.35),0.9*a,stroke=max(1.5,r*0.03)))
    cv.restore()
def bunker2(cv,x,y,r,t=0.0,a=1.0):
    """concrete half-buried bunker (bottom-anchored): shaded dome, dark doorway with steel door, vent pipe, moss and grass"""
    cv.save(); cv.translate(x,y); R.contact(cv,0,0,r*1.15,a,h=r*0.16)
    d=skia.Path(); d.moveTo(-r*1.05,0); d.cubicTo(-r*1.0,-r*1.05,r*1.0,-r*1.05,r*1.05,0); d.close()
    cv.drawPath(d,P(a=a,shader=skia.GradientShader.MakeRadial((-r*0.35,-r*0.55),r*1.6,[C((206,206,198)),C((150,152,148)),C((92,94,92))],[0,0.55,1])))
    for i in range(5): cv.drawLine(-r*0.95+i*r*0.47,-r*0.05,-r*0.8+i*r*0.42,-r*0.5+abs(i-2)*r*0.12,P((80,82,80),0.25*a,stroke=r*0.012))
    m=skia.Path(); m.moveTo(-r*1.05,0); m.cubicTo(-r*0.9,-r*0.25,-r*0.5,-r*0.18,-r*0.3,-r*0.05); m.lineTo(-r*0.3,0); m.close(); cv.drawPath(m,P((70,120,60),0.85*a))
    dr=rrect(-r*0.22,-r*0.42,r*0.22,0,r*0.06); cv.drawPath(dr,P((30,32,34),a))
    cv.drawPath(rrect(-r*0.17,-r*0.37,r*0.17,0,r*0.04),P(a=a,shader=skia.GradientShader.MakeLinear([(-r*0.17,0),(r*0.17,0)],[C((120,124,128)),C((70,74,80))])))
    cv.drawCircle(r*0.1,-r*0.18,r*0.025,P((210,210,200),a))
    cv.drawPath(rrect(r*0.45,-r*1.0,r*0.55,-r*0.55,r*0.02),P((110,112,110),a)); cv.drawPath(rrect(r*0.40,-r*1.06,r*0.60,-r*0.98,r*0.02),P((90,92,90),a))
    for i in range(14):
        gx=-r*1.1+i*r*0.17; cv.drawLine(gx,0,gx+r*0.03,-r*0.1-(i%3)*r*0.03,P((70,140,60),a,stroke=r*0.025))
    cv.drawPath(d,P((40,42,40),0.85*a,stroke=max(2,r*0.025)))
    cv.restore()
R.PROPS.update(pine=pine,bunker2=bunker2)
