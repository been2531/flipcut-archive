"""fx — screen-space infographic glyphs (no faces, no logos)."""
import math, os, numpy as np, skia, sys
_GT = os.path.join(os.environ.get("FLIPCUT_ROOT", "/workspace/next6"), "eng_test", "geo_template")
if _GT not in sys.path:
    sys.path.insert(0, _GT)
from fc_paths import REMAKE_B1V3
sys.path.insert(0, REMAKE_B1V3)
import mapr3 as M
from mapr3 import W,H,clamp,ease,eo,spring
GOLD=(255,211,77); RED=(232,50,60); BLUE=(80,170,255); WHITE=(255,255,255)
def P(col=WHITE,a=1.0,stroke=0,blur=0,cap=True):
    p=skia.Paint(AntiAlias=True,Color=skia.Color(*col))
    if stroke: p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke); p.setStrokeCap(skia.Paint.kRound_Cap if cap else skia.Paint.kButt_Cap); p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,blur))
    p.setAlphaf(clamp(a)); return p
def glowline(cv,pts,k=1.0,col=GOLD,w=6,a=1.0,glow=16,closed=False):
    """polyline drawn on progressively (k 0..1) with glow"""
    if k<=0 or a<=0.01 or len(pts)<2: return
    path=skia.Path(); path.moveTo(*pts[0])
    for q in pts[1:]: path.lineTo(*q)
    if closed: path.close()
    eff=None
    if k<0.999:
        L=M.path_len(path); eff=skia.DashPathEffect.Make([L*k,L*2],0)
    for wd,bl,al,c in ((w*2.6,glow,0.8,col),(w,0,1.0,WHITE)):
        p=P(c,a*al,stroke=wd,blur=bl)
        if eff: p.setPathEffect(eff)
        cv.drawPath(path,p)
def dim_line(cv,p0,p1,txt,k,size=58,col=GOLD,off=60,a=1.0):
    """measurement line with end ticks + label"""
    if k<=0 or p0 is None or p1 is None: return
    x0,y0=p0[:2]; x1,y1=p1[:2]; dx,dy=x1-x0,y1-y0; L=math.hypot(dx,dy) or 1; nx,ny=-dy/L,dx/L
    if ny>0: nx,ny=-nx,-ny
    kk=ease(k/0.7); mx,my=(x0+x1)/2,(y0+y1)/2
    a0=(mx-(dx/2)*kk,my-(dy/2)*kk); a1=(mx+(dx/2)*kk,my+(dy/2)*kk)
    glowline(cv,[a0,a1],1,col,6,a)
    for q in (a0,a1): glowline(cv,[(q[0]-nx*22,q[1]-ny*22),(q[0]+nx*22,q[1]+ny*22)],1,col,6,a)
    if k>0.55: M.label(cv,txt,mx+nx*off,my+ny*off+size*0.35,size,a*clamp((k-0.55)/0.2),0.9+0.1*spring(k-0.55),tf=M.TF_NUM,glowcol=skia.Color(*col))
def num_label(cv,txt,x,y,size,k,col=0xFFFFFFFF,glow=GOLD,a=1.0):
    if k<=0: return
    M.label(cv,txt,x,y,size,a*clamp(k*4),clamp(spring(k*0.9),0,1.2),col=col,tf=M.TF_NUM,glowcol=skia.Color(*glow) if glow else None)
def gear(cv,x,y,r,rot,a=1.0,col=WHITE,teeth=10):
    if a<=0.01: return
    p=skia.Path()
    for i in range(teeth*2):
        a0=2*math.pi*i/(teeth*2); rr=r if i%2==0 else r*0.78
        for da in (-0.13,0.13):
            ang=a0+da*(2*math.pi/(teeth*2))*2.2+math.radians(rot)
            q=(x+rr*math.cos(ang),y+rr*math.sin(ang))
            (p.moveTo if (i==0 and da<0) else p.lineTo)(*q)
    p.close(); p.addCircle(x,y,r*0.34); p.setFillType(skia.PathFillType.kEvenOdd)
    cv.drawPath(p,P((0,0,0),0.45*a,blur=r*0.15)); cv.drawPath(p,P(col,a))
def clock(cv,x,y,r,turns,a=1.0):
    if a<=0.01: return
    cv.drawCircle(x,y,r*1.04,P((0,0,0),0.4*a,blur=r*0.2)); cv.drawCircle(x,y,r,P((250,250,248),a))
    cv.drawCircle(x,y,r,P((40,44,56),a,stroke=r*0.09))
    for i in range(12):
        an=2*math.pi*i/12; cv.drawLine(x+r*0.78*math.cos(an),y+r*0.78*math.sin(an),x+r*0.88*math.cos(an),y+r*0.88*math.sin(an),P((40,44,56),a,stroke=r*0.05))
    # sweep wedge for elapsed time
    sweep=min(turns,1.0)*360*(2/12) if turns>0 else 0
    if sweep>0:
        wp=skia.Path(); wp.moveTo(x,y); wp.arcTo(skia.Rect(x-r*0.7,y-r*0.7,x+r*0.7,y+r*0.7),-90,sweep,False); wp.close(); cv.drawPath(wp,P(BLUE,0.55*a))
    hm=-math.pi/2+2*math.pi*turns; hh=-math.pi/2+2*math.pi*turns/12
    cv.drawLine(x,y,x+r*0.62*math.cos(hm),y+r*0.62*math.sin(hm),P((30,34,46),a,stroke=r*0.07))
    cv.drawLine(x,y,x+r*0.42*math.cos(hh),y+r*0.42*math.sin(hh),P((30,34,46),a,stroke=r*0.1))
    cv.drawCircle(x,y,r*0.07,P(RED,a))
def star(cv,x,y,r,k,col=GOLD,rot=0):
    if k<=0: return
    s=clamp(spring(k),0,1.3); p=skia.Path()
    for i in range(10):
        an=-math.pi/2+math.pi*i/5+math.radians(rot); rr=r*s*(1 if i%2==0 else 0.45)
        (p.moveTo if i==0 else p.lineTo)(x+rr*math.cos(an),y+rr*math.sin(an))
    p.close(); cv.drawPath(p,P(col,0.9*clamp(k*5),blur=r*0.3)); cv.drawPath(p,P(col,clamp(k*5))); cv.drawPath(p,P(WHITE,clamp(k*5),stroke=max(3,r*0.06)))
def stamp_ring(cv,x,y,r,k,col=GOLD):
    """expanding ring burst"""
    if k<=0 or k>1: return
    cv.drawCircle(x,y,r*(0.6+0.8*eo(k)),P(col,(1-k)*0.9,stroke=10*(1-k)+2))
def card(cv,x,y,top,big,bottom,k,w=300,h=330,col=RED):
    """calendar card"""
    if k<=0: return
    s=clamp(spring(k),0,1.25); cv.save(); cv.translate(x,y); cv.scale(s,s); cv.rotate(-4*(1-clamp(k*3)))
    r=skia.RRect.MakeRectXY(skia.Rect(-w/2,-h/2,w/2,h/2),30,30)
    cv.drawRRect(r,P((0,0,0),0.45,blur=18)); cv.drawRRect(r,P((250,250,248)))
    cv.save(); cv.clipRRect(r,doAntiAlias=True); cv.drawRect(skia.Rect(-w/2,-h/2,w/2,-h/2+h*0.28),P(col)); cv.restore()
    for xx in (-w*0.25,w*0.25): cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(xx-9,-h/2-22,xx+9,-h/2+20),9,9),P((60,64,76)))
    M.label(cv,top,0,-h/2+h*0.2,h*0.15,1,1,tf=M.TF_NUM,shadow=False)
    M.label(cv,big,0,h*0.14,h*0.42,1,1,col=skia.Color(30,34,46),tf=M.TF_NUM,shadow=False,track=0.0)
    M.label(cv,bottom,0,h*0.4,h*0.12,1,1,col=skia.Color(90,96,110),tf=M.TF_NUM,shadow=False)
    cv.restore()
def gauge(cv,x,y0,y1,frac,mark,txt,a=1.0,w=64):
    """vertical water gauge: frac fill 0..1, red mark at `mark` (0..1)"""
    if a<=0.01: return
    r=skia.RRect.MakeRectXY(skia.Rect(x-w/2,y0,x+w/2,y1),w/2,w/2)
    cv.drawRRect(r,P((0,0,0),0.45*a,blur=14)); cv.drawRRect(r,P((20,30,48),0.75*a))
    cv.save(); cv.clipRRect(r,doAntiAlias=True)
    yf=y1-(y1-y0)*clamp(frac); hot=frac>=mark
    sh=skia.GradientShader.MakeLinear([(0,yf),(0,y1)],[skia.Color(120,200,255) if not hot else skia.Color(255,120,110),skia.Color(30,110,220) if not hot else skia.Color(200,30,40)])
    q=skia.Paint(AntiAlias=True,Shader=sh); q.setAlphaf(a); cv.drawRect(skia.Rect(x-w/2,yf,x+w/2,y1),q); cv.restore()
    cv.drawRRect(r,P(WHITE,a,stroke=5))
    for i in range(1,8): yy=y1-(y1-y0)*i/8; cv.drawLine(x+w/2-16,yy,x+w/2-2,yy,P(WHITE,0.7*a,stroke=3))
    ym=y1-(y1-y0)*mark; cv.drawLine(x-w/2-18,ym,x+w/2+18,ym,P(RED,a,stroke=7))
    M.label(cv,txt,x+w/2+26,ym+18,48,a,1,tf=M.TF_NUM,align="l",glowcol=skia.Color(*RED) if hot else None)
def nohand_auto(cv,x,y,r,k,rot):
    if k<=0: return
    a=clamp(k*4); s=clamp(spring(k),0,1.2)
    cv.save(); cv.translate(x,y); cv.scale(s,s); gear(cv,0,0,r,rot,a); cv.restore()
def flag_nl(w=900,h=600):
    surf=skia.Surface(w,h); c=surf.getCanvas()
    for i,col in enumerate([(174,28,40),(255,255,255),(33,70,139)]): c.drawRect(skia.Rect(0,h*i/3,w,h*(i+1)/3),skia.Paint(Color=skia.Color(*col)))
    return surf.makeImageSnapshot().withDefaultMipmaps()
def rings_path(rings):
    p=skia.Path()
    for r in rings: p.addPath(M.ring_path(np.asarray(r)))
    p.setFillType(skia.PathFillType.kEvenOdd); return p
def pill(cv,x,y,txt,k,size=46,col=(20,24,36),fg=0xFFFFFFFF,accent=GOLD):
    """small rounded tag (for labels in 3D scenes)"""
    if k<=0: return
    f=skia.Font(M.TF_LAB,size); tw=f.measureText(txt)+size*0.06*len(txt); s=clamp(spring(k),0,1.2)
    cv.save(); cv.translate(x,y); cv.scale(s,s)
    r=skia.RRect.MakeRectXY(skia.Rect(-tw/2-28,-size*0.95,tw/2+28,size*0.45),size*0.7,size*0.7)
    cv.drawRRect(r,P((0,0,0),0.4*clamp(k*4),blur=12)); cv.drawRRect(r,P(col,0.82*clamp(k*4))); cv.drawRRect(r,P(accent,clamp(k*4),stroke=4))
    cv.restore(); M.label(cv,txt,x,y,size*s,clamp(k*4),1,col=fg,shadow=False)
