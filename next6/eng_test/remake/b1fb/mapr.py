"""B1 map base renderer (skia + numpy). Natural Earth (public domain) vectors, NASA Blue Marble globe.
Writes 1080x1200 30fps mp4 per shot into kinetic/public/host/ep/b1-plug/ and anchors.json (screen positions for HostShort widgets)."""
import math, json, pickle, subprocess, sys, os, numpy as np, skia
from PIL import Image
from shapely.geometry import Polygon, Point
from shapely.prepared import prep
Image.MAX_IMAGE_PIXELS=None
W,H,FPS=1080,1920,30
CY=806; TY=CY-600
D="/workspace/next6/eng_test/b1"; OUT="/workspace/wt-pair1/packages/kinetic/public/host/ep/b1-plug-fb"; os.makedirs(OUT,exist_ok=True)
G=pickle.load(open(f"{D}/data/geo.pkl","rb"))
rad=math.radians
def merc(lon,lat):
    lat=np.clip(lat,-85,85); return np.radians(lon), np.log(np.tan(np.pi/4+np.radians(lat)/2))
# ---------------- colour classes
volt=json.load(open(f"{D}/data/eca_volt.json"))
ALIAS={"China, Peoples Republic of":"China","Congo, Republic of":"Republic of the Congo","Czech Republic a.c.":"Czechia","Djibouti, Republic of":"Djibouti",
 "Germany, Federal Republic of":"Germany","Korea, Republic of":"South Korea","Kazakstan":"Kazakhstan","Macedonia":"North Macedonia","Mali, Republic of":"Mali",
 "Serbia-Montenegro":"Serbia","Slovak Republic":"Slovakia","Swaziland":"eSwatini","Tanzania":"United Republic of Tanzania","Yemen, Republic of":"Yemen",
 "Burma":"Myanmar","Cape Verde":"Cabo Verde","Guinea-Bissau a.c.":"Guinea-Bissau","Western Samoa a.c.":"Samoa","Bahamas":"The Bahamas","Hong Kong":"Hong Kong S.A.R."}
import re
norm=lambda s:re.sub(r"[^a-z]","",s.lower())
cls={}
for k,v in volt.items():
    n=norm(ALIAS.get(k,k))
    if v and min(v)>=200: cls[n]="hi"
for n in ("unitedstatesofamerica","japan"): cls[n]="lo"   # US: DOE Electricity 101 (110-120V); Japan: ECA 2002 (100/200)
for n in ("canada","mexico","taiwan"): cls[n]="lo"        # ECA 2002: 120/240, 127/220, 110/220
cls["serbia"]="hi"; cls["montenegro"]="hi"; cls["southkorea"]="hi"
# ---------------- paths in mercator space
def ring_path(r):
    x,y=merc(r[:,0],r[:,1]); p=skia.Path(); p.moveTo(float(x[0]),float(y[0]))
    for a,b in zip(x[1:],y[1:]): p.lineTo(float(a),float(b))
    p.close(); return p
countries=[]
hi6={c["iso"] for c in G["w10"]}
for c in G["w50"]:
    if c["iso"] in hi6 or c["iso"]=="ATA": continue
    countries.append(c)
countries+=G["w10"]
for c in countries:
    p=skia.Path()
    for r in c["rings"]: p.addPath(ring_path(r))
    p.setFillType(skia.PathFillType.kEvenOdd); c["path"]=p; c["cls"]=cls.get(norm(c["name"] or ""),None)
    c["cx"]=float(np.mean(np.concatenate([r for r in c["rings"]])[:,0]))
KOR=[c for c in countries if c["iso"]=="KOR"][0]
print("classes",sum(1 for c in countries if c["cls"]=="hi"),"hi",sum(1 for c in countries if c["cls"]=="lo"),"lo",file=sys.stderr)
# Korea dots (hex grid inside mainland+big islands), in lon/lat
kpoly=[Polygon(r) for r in KOR["rings"] if len(r)>30]
kpoly=[p for p in kpoly if p.area>0.002]
from shapely.ops import unary_union
kp=prep(unary_union(kpoly))
dots=[]; step=0.15
for j,lat in enumerate(np.arange(33.0,38.7,step*0.866)):
    for lon in np.arange(124.5,131.0,step):
        lo=lon+(step/2 if j%2 else 0)
        if kp.contains(Point(lo,lat)): dots.append((lo,lat))
dots=np.array(dots); rng=np.random.default_rng(7); order=rng.permutation(len(dots))
rank=np.empty(len(dots)); rank[order]=np.arange(len(dots))/len(dots)
print("dots",len(dots),file=sys.stderr)
SAM=(129.165,37.449)   # Samcheok
REF=dots[np.argmin((dots[:,0]-126.95)**2+(dots[:,1]-35.05)**2)]  # one 'refuser' dot (illustrative, rural south-west)
# ---------------- fonts / paints
TF=skia.Typeface.MakeFromFile("/usr/share/fonts/truetype/sand-box/google/Black Han Sans/BlackHanSans-Regular.ttf")
def text(cv,s,x,y,size,fill=0xFFFFFFFF,stroke=0xFF141A2E,sw=None,align="c",alpha=1.0,scale=1.0):
    if alpha<=0.01: return
    f=skia.Font(TF,size*scale); w=f.measureText(s)
    ox={"c":-w/2,"l":0,"r":-w}[align]
    blob=skia.TextBlob.MakeFromString(s,f)
    a=int(255*min(1,alpha))
    sh=skia.Paint(AntiAlias=True,Color=skia.Color4f(0,0,0,0.35*alpha),MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,6))
    cv.drawTextBlob(blob,x+ox+3,y+6,sh)
    st=skia.Paint(AntiAlias=True,Style=skia.Paint.kStroke_Style,StrokeWidth=sw or size*0.16,StrokeJoin=skia.Paint.kRound_Join,Color=stroke); st.setAlpha(a)
    cv.drawTextBlob(blob,x+ox,y,st)
    fp=skia.Paint(AntiAlias=True,Color=fill); fp.setAlpha(a); cv.drawTextBlob(blob,x+ox,y,fp)
    return w
def chip(cv,x,y,col,label,alpha=1,k=1):
    if alpha<=0.01: return
    cv.save(); cv.translate(x,y); cv.scale(k,k)
    f=skia.Font(TF,44); w=f.measureText(label)+96
    r=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-w/2,-38,w,76),38,38)
    p=skia.Paint(AntiAlias=True,Color=0xFF141A2E); p.setAlpha(int(230*alpha)); cv.drawRRect(r,p)
    p=skia.Paint(AntiAlias=True,Color=col); p.setAlpha(int(255*alpha)); cv.drawCircle(-w/2+40,0,17,p)
    t=skia.Paint(AntiAlias=True,Color=0xFFFFFFFF); t.setAlpha(int(255*alpha))
    cv.drawString(label,-w/2+70,16,f,t); cv.restore()
ease=lambda t:(lambda u:u*u*(3-2*u))(min(1,max(0,t)))
eio=lambda t:(lambda u:4*u**3 if u<.5 else 1-(-2*u+2)**3/2)(min(1,max(0,t)))
eo=lambda t:1-(1-min(1,max(0,t)))**3
def spring(t,k=14,z=0.45):
    if t<=0: return 0.0
    return 1-math.exp(-z*k*t)*math.cos(k*math.sqrt(1-z*z)*t)
OCEAN_TOP,OCEAN_BOT=skia.Color(126,200,228),skia.Color(84,160,206)
LAND=skia.Color(244,234,212); GREY=skia.Color(214,209,199); HI=skia.Color(255,150,58); LO=skia.Color(80,140,246); LINE=skia.Color(102,88,70)
def lerpc(a,b,t):
    A=skia.Color4f(a); B=skia.Color4f(b); return skia.Color4f(A.fR+(B.fR-A.fR)*t,A.fG+(B.fG-A.fG)*t,A.fB+(B.fB-A.fB)*t,1).toColor()
def ocean(cv,f,view):
    p=skia.Paint(Shader=skia.GradientShader.MakeLinear([(0,0),(0,H)],[OCEAN_TOP,OCEAN_BOT])); cv.drawRect(skia.Rect(0,0,W,H),p)
    # soft wave dashes tied to the map (parallax-free): grid in merc space
    cx,cy,s=view; pw=skia.Paint(AntiAlias=True,Color=0x30FFFFFF,StrokeWidth=4,Style=skia.Paint.kStroke_Style,StrokeCap=skia.Paint.kRound_Cap)
    sp=110
    ox=(-cx*s)%sp; oy=(cy*s)%sp
    for j in range(-1,H//sp+2):
        for i in range(-1,W//sp+2):
            x=i*sp+ox+(sp/2 if j%2 else 0); y=j*sp+oy+8*math.sin(f*0.08+i)
            pth=skia.Path(); pth.moveTo(x-16,y); pth.quadTo(x-8,y-7,x,y); pth.quadTo(x+8,y+7,x+16,y); cv.drawPath(pth,pw)
def to_screen(view,lon,lat):
    cx,cy,s=view; x,y=merc(np.asarray(lon,float),np.asarray(lat,float)); return W/2+(x-cx)*s, CY-(y-cy)*s
def draw_map(cv,f,view,fill_fn,line_alpha=1.0,kor_glow=0.0):
    cx,cy,s=view
    ocean(cv,f,view)
    cv.save(); cv.translate(W/2,CY); cv.scale(s,-s); cv.translate(-cx,-cy)
    lw=max(1.2,min(3.2,s/2600))/s
    st=skia.Paint(AntiAlias=True,Style=skia.Paint.kStroke_Style,StrokeWidth=lw*1.0,Color=LINE,StrokeJoin=skia.Paint.kRound_Join); st.setAlpha(int(200*line_alpha))
    sh=skia.Paint(AntiAlias=True,Color=skia.Color4f(0.05,0.2,0.35,0.22))
    # visible lon window
    half=(W/2)/s
    for off in (-2*math.pi,0,2*math.pi):
        if cx+half < -math.pi+off-0.3 or cx-half > math.pi+off+0.3: continue
        cv.save(); cv.translate(off,0)
        for c in countries:
            b=c["path"].getBounds()
            if b.right()+off < cx-half or b.left()+off > cx+half: continue
            cv.save(); cv.translate(3/s,-5/s); cv.drawPath(c["path"],sh); cv.restore()
        for c in countries:
            b=c["path"].getBounds()
            if b.right()+off < cx-half or b.left()+off > cx+half: continue
            col=fill_fn(c)
            cv.drawPath(c["path"],skia.Paint(AntiAlias=True,Color=col))
            cv.drawPath(c["path"],st)
        cv.restore()
    if kor_glow>0:
        g=skia.Paint(AntiAlias=True,Style=skia.Paint.kStroke_Style,StrokeWidth=14/s,Color=skia.Color(255,214,90),MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,6/s)); g.setAlpha(int(255*kor_glow))
        cv.drawPath(KOR["path"],g)
        w2=skia.Paint(AntiAlias=True,Style=skia.Paint.kStroke_Style,StrokeWidth=3.5/s,Color=0xFFFFFFFF); w2.setAlpha(int(255*kor_glow)); cv.drawPath(KOR["path"],w2)
    cv.restore()
# ---------------- globe
TEX=np.asarray(Image.open(f"{D}/data/bm_5400.jpg").convert("RGB")).astype(np.float32)   # 15 px/deg
ASIA=np.asarray(Image.open(f"{D}/data/bm_asia_120ppd.jpg").convert("RGB")).astype(np.float32)  # lon100-150, lat55-15, 120 px/deg
def sample(img,u,v):
    h,w,_=img.shape; u=np.clip(u,0,w-1.001); v=np.clip(v,0,h-1.001); x0=u.astype(int); y0=v.astype(int); fx=(u-x0)[:,None]; fy=(v-y0)[:,None]
    return (img[y0,x0]*(1-fx)*(1-fy)+img[y0,x0+1]*fx*(1-fy)+img[y0+1,x0]*(1-fx)*fy+img[y0+1,x0+1]*fx*fy)
YY,XX=np.mgrid[0:H,0:W].astype(np.float32)
STARS=np.random.default_rng(3).random((140,3))
def globe(lon0,lat0,R,cxs=W/2,cys=CY,f=0,kor=0.0,dots_a=0.0):
    X=(XX-cxs)/R; Y=(cys-YY)/R; r2=X*X+Y*Y; m=r2<1
    out=np.zeros((H,W,3),np.float32)
    # space bg
    g=np.clip(1-np.hypot(XX-W/2,YY-H*0.45)/(H*0.9),0,1)[...,None]; out[:]=np.array([10,18,48])*(0.6+0.6*g)
    Xm,Ym=X[m],Y[m]; Z=np.sqrt(1-Xm*Xm-Ym*Ym); p0=rad(lat0)
    lat=np.degrees(np.arcsin(np.clip(Ym*math.cos(p0)+Z*math.sin(p0),-1,1)))
    lon=lon0+np.degrees(np.arctan2(Xm,Z*math.cos(p0)-Ym*math.sin(p0))); lon=(lon+180)%360-180
    col=sample(TEX,(lon+180)*15,(90-lat)*15)
    ina=(lon>100.5)&(lon<149.5)&(lat>15.5)&(lat<54.5)
    if ina.any(): col[ina]=sample(ASIA,(lon[ina]-100)*120,(55-lat[ina])*120)
    shade=(0.55+0.45*np.clip(Z*0.9+Xm*-0.2+Ym*0.25,0,1))[:,None]
    col=np.clip(col*1.12*shade+np.array([12,20,40])*(1-Z[:,None])*0.6,0,255)
    out[m]=col
    # atmosphere rim
    rr=np.sqrt(r2); rim=np.clip(1-np.abs(rr-1.0)/0.045,0,1)*(rr>0.97)
    out+=rim[...,None]*np.array([90,170,255])*0.8
    img=np.clip(out,0,255).astype(np.uint8)
    rgba=np.dstack([img,np.full((H,W),255,np.uint8)])
    surf=skia.Surface(W,H); cv=surf.getCanvas()
    cv.drawImage(skia.Image.fromarray(rgba,colorType=skia.kRGBA_8888_ColorType),0,0)
    # stars
    for sx,sy,sz in STARS:
        x,y=sx*W,sy*H
        if (x-cxs)**2+(y-cys)**2>(R*1.04)**2:
            a=0.4+0.6*abs(math.sin(f*0.07+sz*9)); cv.drawCircle(x,y,1.2+2.2*sz,skia.Paint(AntiAlias=True,Color=skia.Color4f(1,1,1,0.5*a)))
    if kor>0:
        def proj(lon,lat):
            l=np.radians(lon-lon0); ph=np.radians(lat)
            x=R*np.cos(ph)*np.sin(l); y=R*(math.cos(p0)*np.sin(ph)-math.sin(p0)*np.cos(ph)*np.cos(l)); return cxs+x,cys-y
        p=skia.Path()
        for r in KOR["rings"]:
            if len(r)<8: continue
            x,y=proj(r[:,0],r[:,1]); p.moveTo(x[0],y[0])
            for a,b in zip(x[1:],y[1:]): p.lineTo(a,b)
            p.close()
        fp=skia.Paint(AntiAlias=True,Color=HI); fp.setAlpha(int(235*kor)); cv.drawPath(p,fp)
        gl=skia.Paint(AntiAlias=True,Style=skia.Paint.kStroke_Style,StrokeWidth=10,Color=skia.Color(255,220,110),MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,8)); gl.setAlpha(int(255*kor)); cv.drawPath(p,gl)
        wl=skia.Paint(AntiAlias=True,Style=skia.Paint.kStroke_Style,StrokeWidth=3,Color=0xFFFFFFFF); wl.setAlpha(int(255*kor)); cv.drawPath(p,wl)
    return surf
# ---------------- overlays
def draw_dots(cv,view,f,lit_fn,r=7.5,pop=None):
    xs,ys=to_screen(view,dots[:,0],dots[:,1])
    for i,(x,y) in enumerate(zip(xs,ys)):
        if x<-20 or x>W+20 or y<-20 or y>H+20: continue
        c,a,k=lit_fn(i)
        if a<=0.01: continue
        p=skia.Paint(AntiAlias=True,Color=c); p.setAlpha(int(255*a))
        cv.drawCircle(x,y,r*k,p)
        if k>0.2:
            q=skia.Paint(AntiAlias=True,Color=0xFFFFFFFF,Style=skia.Paint.kStroke_Style,StrokeWidth=1.6); q.setAlpha(int(160*a)); cv.drawCircle(x,y,r*k,q)
def house(cv,x,y,s,col,a=1.0):
    p=skia.Path(); p.moveTo(x-s,y+s*0.1); p.lineTo(x,y-s*0.9); p.lineTo(x+s,y+s*0.1); p.lineTo(x+s*0.72,y+s*0.1); p.lineTo(x+s*0.72,y+s*0.85); p.lineTo(x-s*0.72,y+s*0.85); p.lineTo(x-s*0.72,y+s*0.1); p.close()
    pp=skia.Paint(AntiAlias=True,Color=col); pp.setAlpha(int(255*a)); cv.drawPath(p,pp)
    o=skia.Paint(AntiAlias=True,Color=0xFF3A2A1A,Style=skia.Paint.kStroke_Style,StrokeWidth=max(1.5,s*0.14),StrokeJoin=skia.Paint.kRound_Join); o.setAlpha(int(255*a)); cv.drawPath(p,o)
    w=skia.Paint(AntiAlias=True,Color=0xFFFFF2B0); w.setAlpha(int(255*a)); cv.drawRect(skia.Rect(x-s*0.2,y+s*0.3,x+s*0.2,y+s*0.65),w)
def pin(cv,x,y,k,col=0xFFE8323C):
    if k<=0: return
    cv.save(); cv.translate(x,y); cv.scale(k,k)
    sh=skia.Paint(AntiAlias=True,Color=0x55000000,MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,4)); cv.drawOval(skia.Rect(-18,-6,18,6),sh)
    p=skia.Path(); p.moveTo(0,0); p.cubicTo(-14,-30,-34,-46,-34,-70); p.arcTo(skia.Rect(-34,-104,34,-36),180,180,False); p.cubicTo(34,-46,14,-30,0,0); p.close()
    cv.drawPath(p,skia.Paint(AntiAlias=True,Color=col)); cv.drawPath(p,skia.Paint(AntiAlias=True,Color=0xFF7A1015,Style=skia.Paint.kStroke_Style,StrokeWidth=4))
    cv.drawCircle(0,-70,13,skia.Paint(AntiAlias=True,Color=0xFFFFFFFF)); cv.restore()
def ring(cv,x,y,t,col=0xFFFFD34D,maxr=120):
    for j in range(3):
        u=(t-j*0.33)%1.0 if t>=j*0.33 else None
        if u is None: continue
        p=skia.Paint(AntiAlias=True,Style=skia.Paint.kStroke_Style,StrokeWidth=6*(1-u)+1,Color=col); p.setAlpha(int(230*(1-u))); cv.drawCircle(x,y,20+maxr*u,p)
SEPIA=skia.ColorFilters.Matrix([0.393*0.9,0.769*0.9,0.189*0.9,0,0.04, 0.349*0.9,0.686*0.9,0.168*0.9,0,0.02, 0.272*0.85,0.534*0.85,0.131*0.85,0,0, 0,0,0,1,0])
def grade(surf,sep=0.0,f=0,bright=1.0):
    """sepia mix + grain + vignette, brightness"""
    img=surf.makeImageSnapshot(); out=skia.Surface(W,H); cv=out.getCanvas()
    cv.drawImage(img,0,0)
    if sep>0:
        p=skia.Paint(ColorFilter=SEPIA); p.setAlpha(int(255*sep)); cv.drawImage(img,0,0,skia.SamplingOptions(),p)
        rg=np.random.default_rng(f); n=(rg.random((H//4,W//4))*255).astype(np.uint8)
        nimg=skia.Image.fromarray(np.dstack([n,n,n,np.full_like(n,int(40*sep))]),colorType=skia.kRGBA_8888_ColorType)
        cv.drawImageRect(nimg,skia.Rect(0,0,W,H),skia.SamplingOptions(),skia.Paint(BlendMode=skia.BlendMode.kOverlay))
        v=skia.Paint(Shader=skia.GradientShader.MakeRadial((W/2,CY),H*0.6,[0x00000000,skia.Color4f(0.15,0.08,0,0.55*sep).toColor()]))
        cv.drawRect(skia.Rect(0,0,W,H),v)
    if bright!=1.0:
        if bright<1: cv.drawRect(skia.Rect(0,0,W,H),skia.Paint(Color=skia.Color4f(0,0,0,1-bright)))
        else: cv.drawRect(skia.Rect(0,0,W,H),skia.Paint(Color=skia.Color4f(1,1,0.85,(bright-1)),BlendMode=skia.BlendMode.kScreen))
    return out
class Enc:
    def __init__(s,name):
        s.p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgba","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-preset","medium","-crf","14","-pix_fmt","yuv420p",f"{OUT}/{name}.mp4"],stdin=subprocess.PIPE); s.n=0; s.name=name
    def put(s,surf):
        s.p.stdin.write(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType).tobytes()); s.n+=1
        if s.n==1: Image.fromarray(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)[...,:3]).save(f"{OUT}/{s.name}_f0.png")
    def close(s): s.p.stdin.close(); s.p.wait(); print(s.name,s.n,"frames",file=sys.stderr)
def lerpview(a,b,t):
    """zoom a→b keeping motion smooth: log-scale zoom, centre follows so target drifts in proportionally"""
    s=math.exp(math.log(a[2])+(math.log(b[2])-math.log(a[2]))*t)
    if abs(1/a[2]-1/b[2])<1e-12: w=t
    else: w=(1/a[2]-1/s)/(1/a[2]-1/b[2])
    return (a[0]+(b[0]-a[0])*w, a[1]+(b[1]-a[1])*w, s)
def mview(lon,lat,s):
    x,y=merc(lon,lat); return (float(x),float(y),s)
