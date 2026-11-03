from mapr import *
import sys, os
T=[0,4.03,8.76,11.72,15.02,20.27,22.70,24.48,30.07,33.40,35.00]
fr=lambda s:round(s*FPS)
which=set(sys.argv[1:]) or {f"s{i}" for i in range(1,11)}
KC=mview(127.8,36.0,6600)
G0=(108.0,24.0,0.42*W); G1=(127.8,36.2,3.4*W)
S_MATCH=G1[2]*math.cos(rad(G1[1]))
WORLD0=mview(150,22,172); WORLD1=mview(150,24,182)
def kfill(col):
    return lambda c: col if c["iso"]=="KOR" else LAND
def blink(i,f):
    return 0.55+0.45*math.sin(f*0.35+i*1.7)
def frames(si): return fr(T[si])-fr(T[si-1])
anchors={}
def save_anchor(k,view,lon,lat):
    x,y=to_screen(view,lon,lat); anchors[k]=[round(float(x)/W,4),round(float(y)/H,4)]
def mix(a,b,t):
    """crossfade two surfaces"""
    out=skia.Surface(W,H); cv=out.getCanvas(); cv.drawImage(a.makeImageSnapshot(),0,0)
    p=skia.Paint(); p.setAlpha(int(255*max(0,min(1,t)))); cv.drawImage(b.makeImageSnapshot(),0,0,skia.SamplingOptions(),p); return out
def globe_at(u,f,kor):
    lon=G0[0]+(G1[0]-G0[0])*u; lat=G0[1]+(G1[1]-G0[1])*u; R=math.exp(math.log(G0[2])+(math.log(G1[2])-math.log(G0[2]))*u)
    return globe(lon,lat,R,f=f,kor=kor)
def merc_korea(view,f,kcol,dot_fn=None,glow=0.6):
    s=skia.Surface(W,H); cv=s.getCanvas(); draw_map(cv,f,view,kfill(kcol),kor_glow=glow)
    if dot_fn: draw_dots(cv,view,f,dot_fn)
    return s
# ---------------------------------------------------------------- S1 hook globe → Korea houses
if "s1" in which:
    e=Enc("s1"); N=frames(1)
    for f in range(N):
        t=f/FPS; u=min(1,0.12*t/2.1+0.88*eio(t/2.1))
        kor=0 if t<0.45 else (ease((t-0.45)/0.35))*(0.85+0.15*math.sin(t*9))
        surf=None
        if t<2.25: surf=globe_at(u,f,kor)
        if t>=1.85:
            v=lerpview(mview(127.8,36.2,S_MATCH),KC,eo((t-1.85)/2.1))
            pulse=0.5+0.5*math.sin(t*8)
            kc=lerpc(HI,skia.Color(255,190,90),pulse*0.5)
            def dfn(i,f=f,t=t):
                k=spring(t-2.3-rank[i]*1.0,16,0.5); return (0xFFFFF0B8, min(1,k)*blink(i,f), k)
            m=merc_korea(v,f,kc,dfn,glow=0.8)
            surf=m if surf is None else mix(surf,m,(t-1.85)/0.4)
        cv=surf.getCanvas()
        k1=spring(t-0.3,13,0.5); 
        if t>=0.3: text(cv,"17 MILLION+ HOMES",W/2,TY+230,84,scale=0.6+0.4*min(1.2,k1),alpha=min(1,(t-0.3)*6))
        k2=spring(t-2.85,13,0.5)
        if t>=2.85: text(cv,"32 YEARS",W/2,TY+350,118,fill=0xFFFFD84A,scale=0.6+0.4*min(1.2,k2),alpha=min(1,(t-2.85)*6))
        e.put(surf)
    e.close()
# ---------------------------------------------------------------- S2 world split
if "s2" in which:
    e=Enc("s2"); N=frames(2); t_lo=7.00-T[1]
    for f in range(N):
        t=f/FPS; v=lerpview(WORLD0,WORLD1,eio(t/(N/FPS)))
        sweep=-60+(W+200)*eo((t-0.15)/1.1)
        def fill(c,t=t,v=v):
            x,_=to_screen(v,((c["cx"]-150+180)%360)-180+150,0)
            if c["cls"]=="hi" and x<sweep: return HI
            if c["cls"]=="lo" and t>=t_lo: 
                k=min(1,(t-t_lo)/0.25); return lerpc(LAND,LO,k)
            return LAND if c["cls"] else GREY
        s=skia.Surface(W,H); cv=s.getCanvas(); draw_map(cv,f,v,fill,kor_glow=0.5+0.5*math.sin(t*6))
        if f==0: save_anchor("s2_korea",v,127.8,36.0)
        chip(cv,W/2-205,TY+170,HI,"220-240V",alpha=min(1,(t-0.35)*5),k=0.7+0.3*min(1.1,spring(t-0.35)))
        chip(cv,W/2+205,TY+170,LO,"100-127V",alpha=min(1,(t-t_lo)*5),k=0.7+0.3*min(1.1,spring(t-t_lo)))
        ux,uy=to_screen(v,-98,39); jx,jy=to_screen(v,138.5,36.5)
        if t>=t_lo+0.1: text(cv,"USA",ux,uy+20,64,scale=0.5+0.5*min(1.2,spring(t-t_lo-0.1)))
        if t>=t_lo+0.5:
            ring(cv,jx,jy,((t-t_lo-0.5)*0.9)%1,col=0xFFBFD6FF,maxr=70)
            text(cv,"JAPAN",jx+30,jy+95,60,scale=0.5+0.5*min(1.2,spring(t-t_lo-0.5)))
        kx,ky=to_screen(v,127.8,36.0); text(cv,"KOREA",kx-120,ky-34,46,fill=0xFFFFE2B0,alpha=min(1,(t-0.9)*4))
        e.put(s)
    e.close()
# ---------------------------------------------------------------- S3 zoom into 1970s Korea (110V)
if "s3" in which:
    e=Enc("s3"); N=frames(3)
    for f in range(N):
        t=f/FPS; v=lerpview(WORLD1,KC,eio(t/1.5))
        fade=min(1,t/0.6)
        def fill(c,fade=fade):
            if c["iso"]=="KOR": return LO
            base=HI if c["cls"]=="hi" else LO if c["cls"]=="lo" else GREY
            return lerpc(base,LAND,fade)
        s=skia.Surface(W,H); cv=s.getCanvas(); draw_map(cv,f,v,fill,kor_glow=0.7)
        s=grade(s,sep=0.85*ease((t-0.7)/0.6),f=f)
        cv=s.getCanvas()
        if t>=1.35: text(cv,"KOREA, 1970s",W/2,TY+215,92,fill=0xFFFFF1D6,scale=0.6+0.4*min(1.2,spring(t-1.35)))
        if t>=1.6: chip(cv,W/2,TY+315,LO,"110V",k=0.7+0.3*min(1.1,spring(t-1.6)))
        e.put(s)
    save_anchor("korea_c",KC,127.8,36.0)
    e.close()
# ---------------------------------------------------------------- S4 overload
if "s4" in which:
    e=Enc("s4"); N=frames(4); tf=14.05-T[3]   # 'fuses'
    rg=np.random.default_rng(4)
    fl=rg.random(N)
    for f in range(N):
        t=f/FPS; v=lerpview(KC,mview(127.8,36.0,7100),t/(N/FPS))
        s=merc_korea(v,f,LO,glow=0.6)
        br=1.0
        if 1.2<=t<tf: br=0.62+0.5*fl[f] if fl[f]<0.55 else 1.0
        if tf<=t<tf+0.35: br=0.22
        if t>=tf+0.35: br=0.82
        cv=s.getCanvas()
        # hanging bulb (top-right), swinging
        ang=6*math.sin(t*2.4); bx,by=W*0.84,TY+40
        cv.save(); cv.translate(bx,by); cv.rotate(ang)
        cv.drawLine(0,0,0,150,skia.Paint(AntiAlias=True,Color=0xFF2A2420,StrokeWidth=5))
        cv.drawRect(skia.Rect(-20,150,20,186),skia.Paint(AntiAlias=True,Color=0xFF6B6157))
        on = br>0.9 and t<tf
        glow=skia.Paint(AntiAlias=True,Color=skia.Color4f(1,0.9,0.45,0.55 if on else 0.0),MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,40))
        cv.drawCircle(0,230,90,glow)
        cv.drawCircle(0,230,52,skia.Paint(AntiAlias=True,Color=0xFFFFF4C2 if on else (0xFFBFB8A8 if t<tf else 0xFF8C867C)))
        cv.drawCircle(0,230,52,skia.Paint(AntiAlias=True,Color=0xFF4A4038,Style=skia.Paint.kStroke_Style,StrokeWidth=5))
        if t>=tf:
            crk=skia.Path(); crk.moveTo(-20,200); crk.lineTo(-4,226); crk.lineTo(-16,240); crk.lineTo(8,262)
            cv.drawPath(crk,skia.Paint(AntiAlias=True,Color=0xFF2A2420,Style=skia.Paint.kStroke_Style,StrokeWidth=5,StrokeJoin=skia.Paint.kRound_Join))
        cv.restore()
        s=grade(s,sep=0.85,f=f,bright=br)
        e.put(s)
    e.close()
# ---------------------------------------------------------------- S5 Samcheok 1973
if "s5" in which:
    e=Enc("s5"); N=frames(5); SV=mview(129.0,37.25,15500)
    tpin=16.69-T[4]; tsw=18.37-T[4]
    for f in range(N):
        t=f/FPS; v=lerpview(KC,SV,eio(t/1.4))
        def dfn(i,t=t):
            d=math.hypot(dots[i,0]-SAM[0],dots[i,1]-SAM[1])
            if d>0.42: return (0,0,0)
            k=spring(t-tsw-d*4,16,0.5); return (0xFFFF9A3C,min(1,k),k)
        s=merc_korea(v,f,LO,dfn,glow=0.5)
        cv=s.getCanvas()
        px,py=to_screen(v,*SAM)
        if t>=tsw-0.2: ring(cv,px,py,((t-tsw+0.2)*0.8)%1,col=0xFFFFB347,maxr=150)
        pin(cv,px,py-(1-min(1,spring(t-tpin,14,0.45)))*-0,min(1.15,spring(t-tpin,14,0.4))*1.15)
        if t>=tpin+0.35: text(cv,"SAMCHEOK",px,py+70,62,scale=0.5+0.5*min(1.2,spring(t-tpin-0.35)))
        if t>=0.25: chip(cv,W/2,TY+190,0xFFE8323C,"OCT 1973",k=0.7+0.3*min(1.1,spring(t-0.25)))
        if t>=tsw+0.5: text(cv,"FIRST 3,000 HOMES",W/2,TY+315,70,fill=0xFFFFD84A,scale=0.6+0.4*min(1.2,spring(t-tsw-0.5)))
        # utility pole (worker cut-out is a HostShort widget on top)
        kp=min(1.1,spring(t-(17.67-T[4]),14,0.5))
        if kp>0:
            cv.save(); cv.translate(392,TY+1010); cv.scale(1,kp)
            cv.drawRect(skia.Rect(-22,-640,22,0),skia.Paint(AntiAlias=True,Color=0xFF8A5A33))
            cv.drawRect(skia.Rect(-22,-640,-8,0),skia.Paint(AntiAlias=True,Color=0xFF6E4526))
            cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-130,-600,130,-574),8,8),skia.Paint(AntiAlias=True,Color=0xFF6E4526))
            for xx in (-110,-40,40,110):
                cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(xx-11,-640,xx+11,-600),6,6),skia.Paint(AntiAlias=True,Color=0xFFEDE6D8))
            cv.restore()
        sep=0.85*(1-ease((t-(tsw-0.3))/0.8))
        s=grade(s,sep=sep,f=f)
        e.put(s)
    save_anchor("sam_s5end",SV,*SAM)
    e.close()
# ---------------------------------------------------------------- S6 house by house → 2005
if "s6" in which:
    e=Enc("s6"); N=frames(6); SV=mview(129.0,37.25,15500)
    for f in range(N):
        t=f/FPS; v=lerpview(SV,KC,eio(t/0.9))
        def dfn(i,t=t):
            d=math.hypot(dots[i,0]-SAM[0],dots[i,1]-SAM[1])
            if d<=0.42: return (0xFFFF9A3C,1,1)
            k=spring(t-0.2-rank[i]*1.7,16,0.5); return (0xFFFF9A3C,min(1,k),k)
        frac=ease((t-0.2)/1.8)
        s=merc_korea(v,f,lerpc(LO,skia.Color(255,196,120),frac),dfn,glow=0.5)
        cv=s.getCanvas()
        yr=1973+round(32*frac)
        text(cv,str(yr),W/2,TY+215,120,fill=0xFFFFD84A,scale=1.0+0.06*max(0,1-abs(t-2.0)*4))
        if t>=1.95: text(cv,"17,530,000 HOMES",W/2,TY+330,74,scale=0.6+0.4*min(1.2,spring(t-1.95)))
        e.put(s)
    e.close()
# ---------------------------------------------------------------- S7/S8 dim orange Korea background
def korea_done(view,f,dim=0.55,blur=6):
    def dfn(i): return (0xFFFF9A3C,1,1)
    s=merc_korea(view,f,skia.Color(255,196,120),dfn,glow=0.4)
    img=s.makeImageSnapshot(); out=skia.Surface(W,H); cv=out.getCanvas()
    p=skia.Paint(ImageFilter=skia.ImageFilters.Blur(blur,blur)); cv.drawImage(img,0,0,skia.SamplingOptions(),p)
    cv.drawRect(skia.Rect(0,0,W,H),skia.Paint(Color=skia.Color4f(0.03,0.06,0.16,1-dim)))
    return out
if "s7" in which:
    e=Enc("s7"); N=frames(7)
    for f in range(N):
        t=f/FPS; v=lerpview(KC,mview(127.8,36.0,6900),t/(N/FPS))
        s=korea_done(v,f); cv=s.getCanvas()
        k=min(1.2,spring(t-0.1))
        if t>=0.1:
            text(cv,"FLAT",W*0.27,TY+230,92,scale=0.6+0.4*k); text(cv,"ROUND",W*0.72,TY+230,92,fill=0xFFFFD84A,scale=0.6+0.4*min(1.2,spring(t-0.85)) if t>=0.85 else 0.01,alpha=1 if t>=0.85 else 0)
            # arrow
            a=eo((t-0.35)/0.4); x0,x1=W*0.42,W*0.42+(W*0.15)*a
            if a>0:
                pa=skia.Paint(AntiAlias=True,Color=0xFFFFFFFF,StrokeWidth=16,StrokeCap=skia.Paint.kRound_Cap,Style=skia.Paint.kStroke_Style)
                cv.drawLine(x0,TY+200,x1,TY+200,pa); pth=skia.Path(); pth.moveTo(x1-30,TY+172); pth.lineTo(x1+6,TY+200); pth.lineTo(x1-30,TY+228); pa.setStrokeJoin(skia.Paint.kRound_Join); cv.drawPath(pth,pa)
        e.put(s)
    e.close()
if "s8" in which:
    e=Enc("s8"); N=frames(8)
    for f in range(N):
        t=f/FPS; v=lerpview(mview(127.8,36.0,6900),mview(127.8,36.0,7600),t/(N/FPS))
        s=korea_done(v,f,dim=0.5); cv=s.getCanvas()
        if t>=0.12: text(cv,"THE PAYOFF",W/2,TY+215,104,fill=0xFFFFD84A,scale=0.6+0.4*min(1.2,spring(t-0.12)))
        e.put(s)
    e.close()
# ---------------------------------------------------------------- S9 a few refused
if "s9" in which:
    e=Enc("s9"); N=frames(9); RV=mview(REF[0]+0.25,REF[1]+0.05,15000); tref=32.08-T[8]
    for f in range(N):
        t=f/FPS; v=lerpview(KC,RV,eio((t-0.2)/2.2))
        ri=int(np.argmin((dots[:,0]-REF[0])**2+(dots[:,1]-REF[1])**2))
        def dfn(i,t=t,f=f):
            if i==ri:
                return (0xFF6E6E6E,1.0,2.0+ (0.5*abs(math.sin(f*0.25)) if t>tref else 0))
            return (0xFFFF9A3C,1,1)
        s=merc_korea(v,f,skia.Color(255,196,120),dfn,glow=0.4); cv=s.getCanvas()
        if t>=0.25: chip(cv,W/2,TY+190,0xFFFF9A3C,"17.52M OF 17.53M",k=0.7+0.3*min(1.1,spring(t-0.25)))
        rx,ry=to_screen(v,*REF)
        if t>=tref-0.1:
            ring(cv,rx,ry,((t-tref+0.1)*0.9)%1,col=0xFFDDDDDD,maxr=90)
            text(cv,"A FEW SAID NO",W/2,TY+330,84,fill=0xFFE6E6E6,scale=0.6+0.4*min(1.2,spring(t-tref)))
        if f==N-1: save_anchor("ref_s9end",v,*REF)
        e.put(s)
    e.close()
# ---------------------------------------------------------------- S10 back out to the globe (loop)
if "s10" in which:
    e=Enc("s10"); N0=frames(10); N=N0+int(round(float(os.environ.get("S10EXT","0"))*FPS)); RV=mview(REF[0]+0.25,REF[1]+0.05,15000)
    for f in range(N):
        t=f/FPS
        surf=None
        if t<0.85:
            v=lerpview(RV,mview(127.8,36.2,S_MATCH),eio(t/0.8))
            surf=merc_korea(v,f,skia.Color(255,196,120),lambda i:(0xFFFF9A3C,1,1),glow=0.4)
        if t>=0.6:
            u=1-eio(min(1,(t-0.6)/(N0/FPS-0.6-1/FPS)))
            g=globe_at(u,f,kor=max(0,1-(t-0.6)/0.6)*0.9)
            surf=g if surf is None else mix(surf,g,(t-0.6)/0.25)
        e.put(surf)
    e.close()
json.dump(anchors,open(f"/workspace/lean_main/next6/eng_test/remake/b1fb/build/anchors_{'_'.join(sorted(which))}.json","w"))
print(anchors)
