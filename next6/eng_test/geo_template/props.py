"""props — crisp, shaded '2D-3D-ish' prop icons drawn with skia (no faces, no logos, no text except stamps).
Every prop: fn(cv, x, y, r, t=0.0, a=1.0, **kw). (x,y) = ground contact point (bottom centre) unless noted; r = size in px (~half-width).
Shared look: dark ink outline, top-lit gradient body, soft contact shadow, small specular highlight, thin 'thickness' side."""
import math,skia,numpy as np
INK=(24,30,44)
def C(c,a=1.0): return skia.Color4f(c[0]/255,c[1]/255,c[2]/255,a).toColor()
def P(col=(255,255,255),a=1.0,stroke=0,blur=0,shader=None,join=True):
    p=skia.Paint(AntiAlias=True,Color=C(col,a))
    if stroke: p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke); p.setStrokeJoin(skia.Paint.kRound_Join); p.setStrokeCap(skia.Paint.kRound_Cap)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,blur))
    if shader is not None: p.setShader(shader); p.setAlphaf(a)
    return p
def vgrad(y0,y1,c0,c1): return skia.GradientShader.MakeLinear([(0,y0),(0,y1)],[C(c0),C(c1)])
def shade(c,k): return tuple(max(0,min(255,int(v*k))) for v in c)
def body(cv,path,col,a=1.0,y0=None,y1=None,ow=None,r=40,hi=True):
    """fill path with top-lit gradient + side thickness + ink outline"""
    b=path.computeTightBounds(); y0=b.top() if y0 is None else y0; y1=b.bottom() if y1 is None else y1
    ow=ow or max(2.0,r*0.07)
    side=skia.Path(path); side.offset(0,ow*1.1); cv.drawPath(side,P(shade(col,0.55),a))
    cv.drawPath(path,P(a=a,shader=vgrad(y0,y1,shade(col,1.18),shade(col,0.82))))
    if hi:
        cv.save(); cv.clipPath(path,doAntiAlias=True)
        cv.drawOval(skia.Rect(b.left()+b.width()*0.08,b.top()-b.height()*0.35,b.right()-b.width()*0.25,b.top()+b.height()*0.35),P((255,255,255),0.16*a)); cv.restore()
    cv.drawPath(path,P(INK,0.92*a,stroke=ow))
def contact(cv,x,y,w,a=1.0,h=None): cv.drawOval(skia.Rect(x-w,y-(h or w*0.22),x+w,y+(h or w*0.22)),P((0,0,0),0.32*a,blur=max(2,w*0.18)))
def rrect(x0,y0,x1,y1,rad): p=skia.Path(); p.addRRect(skia.RRect.MakeRectXY(skia.Rect(x0,y0,x1,y1),rad,rad)); return p
def circ(x,y,r): p=skia.Path(); p.addCircle(x,y,r); return p
def poly(pts,close=True):
    p=skia.Path(); p.moveTo(*pts[0]); [p.lineTo(*q) for q in pts[1:]]
    if close: p.close()
    return p
# ------------------------------------------------------------------ transport
def ship(cv,x,y,r,t=0.0,a=1.0,hull=(70,80,100),flag=None,sail=False):
    """cargo/naval ship side view, bobbing on water; flag: (top,mid,bot) colours of a small stern flag"""
    bob=math.sin(t*2.2)*r*0.05; rot=math.sin(t*1.7)*2.5
    cv.save(); cv.translate(x,y+bob); cv.rotate(rot)
    for i in range(3):   # wake
        u=((t*0.6+i/3)%1); cv.drawOval(skia.Rect(-r*1.2-u*r*1.2,-r*0.05,-r*0.6-u*r*0.8,r*0.12),P((255,255,255),0.5*(1-u)*a))
    contact(cv,0,r*0.05,r*1.1,a)
    h=poly([(-r*1.05,-r*0.32),(r*1.15,-r*0.32),(r*0.85,r*0.08),(-r*0.8,r*0.08)]); body(cv,h,hull,a,r=r)
    cv.drawRect(skia.Rect(-r*0.95,-r*0.33,r*1.08,-r*0.25),P((200,50,50),a))
    cab=rrect(-r*0.75,-r*0.75,-r*0.25,-r*0.32,r*0.06); body(cv,cab,(236,238,242),a,r=r*0.6)
    for i in range(3): cv.drawRect(skia.Rect(-r*0.7+i*r*0.15,-r*0.66,-r*0.6+i*r*0.15,-r*0.56),P((60,110,170),a))
    cols=[(220,90,60),(60,140,200),(240,190,60),(90,170,110)]
    for i in range(4):
        c_=rrect(-r*0.15+i*r*0.3,-r*0.58,r*0.12+i*r*0.3,-r*0.32,r*0.03); body(cv,c_,cols[i],a,r=r*0.4,hi=False)
    cv.drawRect(skia.Rect(-r*0.55,-r*1.0,-r*0.47,-r*0.75),P(INK,a))
    if flag:
        for j,c_ in enumerate(flag): cv.drawRect(skia.Rect(-r*0.47,-r*1.0+j*r*0.06,-r*0.2,-r*0.94+j*r*0.06),P(c_,a))
    cv.restore()
def train(cv,x,y,r,t=0.0,a=1.0,col=(232,236,242),stripe=(40,160,90),cars=2):
    """subway train side view; (x,y)=rail point under the front car"""
    cv.save(); cv.translate(x,y)
    L=r*2.2
    contact(cv,-L*(cars-1)/2,r*0.02,L*cars*0.5,a,h=r*0.08)
    cv.drawRect(skia.Rect(-L*cars+L*0.5,r*0.02,L*0.6,r*0.08),P((90,90,95),a))
    for c in range(cars):
        ox=-c*L*1.02
        if c==0: p=poly([(ox-L*0.5,-r*0.9),(ox+L*0.32,-r*0.9),(ox+L*0.5,-r*0.45),(ox+L*0.5,0),(ox-L*0.5,0)])
        else: p=rrect(ox-L*0.5,-r*0.9,ox+L*0.5,0,r*0.1)
        body(cv,p,col,a,r=r)
        cv.drawRect(skia.Rect(ox-L*0.5+2,-r*0.28,ox+L*0.49,-r*0.18),P(stripe,a))
        for i in range(4):
            cv.drawPath(rrect(ox-L*0.42+i*L*0.2,-r*0.74,ox-L*0.3+i*L*0.2,-r*0.42,r*0.04),P((70,110,160),a))
        for wx in (-L*0.3,L*0.3): cv.drawCircle(ox+wx,r*0.02,r*0.09,P(INK,a))
    cv.drawCircle(L*0.46,-r*0.14,r*0.05,P((255,240,170),a)); cv.drawCircle(L*0.46,-r*0.14,r*0.16,P((255,240,170),0.35*a,blur=r*0.1))
    cv.restore()
# ------------------------------------------------------------------ safety / civic
def siren(cv,x,y,r,t=0.0,a=1.0,on=1.0):
    """rotating red warning light on a base, with light beams"""
    cv.save(); cv.translate(x,y)
    if on>0:
        for i in range(2):
            an=t*7+i*math.pi; ex=math.cos(an)
            beam=poly([(0,-r*0.9),(ex*r*2.6-r*0.5,-r*1.6-abs(ex)*r*0.4),(ex*r*2.6+r*0.5,-r*0.6+abs(ex)*r*0.4)])
            cv.drawPath(beam,P((255,70,60),0.22*on*a*(0.4+0.6*abs(ex)),blur=r*0.12))
        cv.drawCircle(0,-r*0.85,r*1.3,P((255,60,50),0.25*on*a*(0.7+0.3*math.sin(t*14)),blur=r*0.5))
    contact(cv,0,0,r*0.95,a)
    body(cv,rrect(-r*0.85,-r*0.32,r*0.85,0,r*0.08),(70,76,90),a,r=r)
    dome=skia.Path(); dome.moveTo(-r*0.62,-r*0.32); dome.arcTo(skia.Rect(-r*0.62,-r*1.55,r*0.62,-r*0.32+r*0.7),180,180,False); dome.close()
    body(cv,dome,(235,45,45) if on>0 else (150,60,60),a,r=r)
    cv.drawOval(skia.Rect(-r*0.32,-r*1.25,-r*0.05,-r*0.78),P((255,220,220),0.6*a))
    cv.restore()
def shelter(cv,x,y,r,t=0.0,a=1.0,post=True):
    """green civil-defence shelter sign (generic: house outline + down arrow), on a post"""
    cv.save(); cv.translate(x,y)
    if post: contact(cv,0,0,r*0.5,a); body(cv,rrect(-r*0.08,-r*1.4,r*0.08,0,r*0.03),(150,155,165),a,r=r*0.5,hi=False)
    cy=-r*1.4 if post else -r*0.8
    plate=rrect(-r*0.8,cy-r*0.8,r*0.8,cy+r*0.8,r*0.22); body(cv,plate,(24,160,85),a,r=r)
    w=P((255,255,255),a,stroke=r*0.13)
    cv.drawPath(poly([(-r*0.48,cy-r*0.05),(0,cy-r*0.5),(r*0.48,cy-r*0.05)],False),w)
    cv.drawLine(0,cy-r*0.22,0,cy+r*0.42,w); cv.drawPath(poly([(-r*0.22,cy+r*0.18),(0,cy+r*0.44),(r*0.22,cy+r*0.18)],False),w)
    cv.drawLine(-r*0.55,cy+r*0.6,r*0.55,cy+r*0.6,P((255,255,255),a,stroke=r*0.1))
    cv.restore()
def phone(cv,x,y,r,t=0.0,a=1.0,screen=None,rot=0.0,col=(52,58,74)):
    """smartphone (centre-anchored), shaded 3D-ish: side thickness, metal rim, buttons, glass glare; screen(cv,w,h) draws UI (no logos)"""
    cv.save(); cv.translate(x,y); cv.rotate(rot)
    w,h,rad=r*0.56,r,r*0.17; d=r*0.07
    cv.drawPath(rrect(-w+r*0.12,-h+r*0.16,w+r*0.12,h+r*0.18,rad),P((0,0,0),0.42*a,blur=r*0.14))
    # side thickness (extruded toward bottom-right)
    for i in range(int(max(2,d)),0,-1):
        q=rrect(-w+i*0.6,-h+i,w+i*0.6,h+i,rad); cv.drawPath(q,P(shade(col,0.45+0.25*i/max(2,d)),a))
    # side buttons
    cv.drawPath(rrect(w-r*0.02,-h*0.55,w+r*0.05,-h*0.3,r*0.02),P(shade(col,0.8),a)); cv.drawPath(rrect(-w-r*0.05,-h*0.6,-w+r*0.02,-h*0.45,r*0.02),P(shade(col,0.8),a))
    shell=rrect(-w,-h,w,h,rad)
    cv.drawPath(shell,P(a=a,shader=skia.GradientShader.MakeLinear([(-w,-h),(w,h)],[C(shade(col,1.55)),C(shade(col,0.95)),C(shade(col,0.7))],[0,0.5,1])))
    cv.drawPath(rrect(-w+r*0.025,-h+r*0.025,w-r*0.025,h-r*0.025,rad*0.9),P((255,255,255),0.35*a,stroke=r*0.012))   # metal rim highlight
    scr=rrect(-w+r*0.065,-h+r*0.07,w-r*0.065,h-r*0.07,rad*0.7); cv.drawPath(scr,P((246,248,251),a))
    sw,sh=2*(w-r*0.065),2*(h-r*0.07)
    if screen: cv.save(); cv.clipPath(scr,doAntiAlias=True); cv.translate(-w+r*0.065,-h+r*0.07); screen(cv,sw,sh); cv.restore()
    # status bar + camera pill
    cv.save(); cv.clipPath(scr,doAntiAlias=True)
    cv.drawRect(skia.Rect(-w,-h,w,-h+r*0.15),P((255,255,255),0.85*a))
    cv.drawPath(rrect(-r*0.14,-h+r*0.1,r*0.14,-h+r*0.17,r*0.035),P((20,22,28),a))
    for i in range(3): cv.drawRect(skia.Rect(w-r*0.27+i*r*0.05,-h+r*0.15-r*0.02*(i+1),w-r*0.24+i*r*0.05,-h+r*0.15),P((40,44,56),a))
    # glass glare
    g=skia.Path(); g.moveTo(-w,-h*0.2); g.lineTo(-w*0.1,-h); g.lineTo(w*0.45,-h); g.lineTo(-w,h*0.55); g.close()
    cv.drawPath(g,P((255,255,255),0.13*a)); cv.restore()
    cv.drawPath(shell,P(INK,0.95*a,stroke=max(2,r*0.022)))
    cv.restore()
def lock(cv,x,y,r,t=0.0,a=1.0,open_=0.0):
    cv.save(); cv.translate(x,y)
    sh=skia.Path(); sh.addArc(skia.Rect(-r*0.45,-r*1.05-open_*r*0.3,r*0.45,-r*0.15-open_*r*0.3),180,180)
    cv.drawPath(sh,P((200,205,215),a,stroke=r*0.18)); cv.drawLine(-r*0.45,-r*0.6-open_*r*0.3,-r*0.45,-r*0.2,P((200,205,215),a,stroke=r*0.18))
    cv.drawLine(r*0.45,-r*0.6-open_*r*0.3,r*0.45,-r*0.2-open_*r*0.3,P((200,205,215),a,stroke=r*0.18))
    body(cv,rrect(-r*0.7,-r*0.3,r*0.7,r*0.75,r*0.16),(242,190,50),a,r=r)
    cv.drawCircle(0,r*0.18,r*0.13,P(INK,a)); cv.drawRect(skia.Rect(-r*0.05,r*0.2,r*0.05,r*0.45),P(INK,a))
    cv.restore()
# ------------------------------------------------------------------ water / weather
def cloud(cv,x,y,r,t=0.0,a=1.0,rain=1.0,dark=0.35):
    """rain cloud (centre-anchored) with falling drops"""
    cv.save(); cv.translate(x+math.sin(t*0.9)*r*0.06,y)
    if rain>0:
        for i in range(9):
            u=((t*1.6+i*0.37)%1); dx=(-0.6+i*0.15)*r
            cv.drawLine(dx-u*r*0.15,r*0.3+u*r*1.4,dx-u*r*0.15-r*0.06,r*0.3+u*r*1.4+r*0.22,P((120,180,255),a*rain*(1-u),stroke=max(2,r*0.06)))
    p=skia.Path()
    for cx,cy,cr in ((-r*0.55,r*0.05,r*0.42),(-r*0.1,-r*0.25,r*0.55),(r*0.45,-r*0.05,r*0.45),(r*0.05,r*0.1,r*0.45)): p.addCircle(cx,cy,cr)
    p=skia.Op(p,poly([(-r*1.2,r*0.4),(r*1.2,r*0.4),(r*1.2,r*1),(-r*1.2,r*1)]),skia.PathOp.kDifference_PathOp) or p
    c=tuple(int(250-(250-110)*dark) for _ in range(3)); c=(c[0],c[1]+4,c[2]+14)
    body(cv,p,c,a,r=r)
    cv.restore()
def drop(cv,x,y,r,t=0.0,a=1.0):
    """water drop (centre-anchored)"""
    cv.save(); cv.translate(x,y)
    p=skia.Path(); p.moveTo(0,-r); p.cubicTo(r*0.2,-r*0.55,r*0.75,-r*0.1,r*0.75,r*0.3); p.cubicTo(r*0.75,r*0.75,r*0.38,r*1.0,0,r*1.0)
    p.cubicTo(-r*0.38,r*1.0,-r*0.75,r*0.75,-r*0.75,r*0.3); p.cubicTo(-r*0.75,-r*0.1,-r*0.2,-r*0.55,0,-r); p.close()
    body(cv,p,(60,150,240),a,r=r)
    cv.drawOval(skia.Rect(-r*0.45,r*0.0,-r*0.2,r*0.5),P((255,255,255),0.55*a))
    cv.restore()
def wave(cv,x,y,r,t=0.0,a=1.0,h=1.0):
    """curling storm wave (bottom-anchored); h scales height"""
    cv.save(); cv.translate(x,y); s=math.sin(t*2.4)*0.06
    p=skia.Path(); p.moveTo(-r*1.3,0); p.cubicTo(-r*0.8,-r*0.2*h,-r*0.4,-r*1.2*h,r*0.25,-r*1.25*h*(1+s))
    p.cubicTo(r*0.8,-r*1.25*h,r*0.95,-r*0.8*h,r*0.6,-r*0.65*h); p.cubicTo(r*0.35,-r*0.55*h,r*0.25,-r*0.85*h,r*0.45,-r*0.95*h)
    p.cubicTo(r*0.1,-r*0.95*h,-r*0.2,-r*0.5*h,r*0.2,0); p.close()
    body(cv,p,(40,120,190),a,r=r)
    foam=skia.Path(); foam.moveTo(-r*0.35,-r*1.0*h); foam.cubicTo(-r*0.1,-r*1.22*h,r*0.5,-r*1.32*h,r*0.85,-r*0.9*h)
    cv.drawPath(foam,P((240,250,255),a,stroke=r*0.12))
    for i in range(4): cv.drawCircle(r*(0.7+0.12*math.sin(t*3+i)),-r*(0.95-0.12*i)*h,r*0.05,P((240,250,255),0.8*a))
    cv.restore()
def pump(cv,x,y,r,t=0.0,a=1.0,on=1.0):
    """big centrifugal pump with spinning impeller and outflow pipe (bottom-anchored)"""
    cv.save(); cv.translate(x,y); contact(cv,0,0,r*1.0,a)
    body(cv,rrect(-r*0.9,-r*0.25,r*0.9,0,r*0.06),(90,96,110),a,r=r)
    body(cv,rrect(r*0.35,-r*1.35,r*1.25,-r*0.95,r*0.08),(210,215,225),a,r=r)
    body(cv,circ(0,-r*0.85,r*0.68),(220,226,236),a,r=r)
    cv.save(); cv.translate(0,-r*0.85); cv.rotate(t*360*on*0.9)
    for i in range(6):
        cv.rotate(60); bl=skia.Path(); bl.moveTo(0,0); bl.cubicTo(r*0.15,-r*0.1,r*0.4,-r*0.1,r*0.5,-r*0.02); bl.lineTo(r*0.42,r*0.06); bl.close()
        cv.drawPath(bl,P((60,130,220),a)); cv.drawPath(bl,P(INK,0.8*a,stroke=r*0.04))
    cv.restore(); cv.drawCircle(0,-r*0.85,r*0.12,P(INK,a))
    if on>0:
        for i in range(5):
            u=((t*1.8+i/5)%1); cv.drawCircle(r*1.25+u*r*0.9,-r*1.15+u*u*r*0.8,r*0.1*(1-u*0.4),P((90,170,255),0.85*a*on*(1-u)))
    cv.restore()
def gate(cv,x,y,r,t=0.0,a=1.0,swing=0.0,sink=0.0,flip=False):
    """Maeslant-style floating sector gate, top view icon: curved wall on a triangular truss arm, pivot ball (centre=pivot)"""
    cv.save(); cv.translate(x,y)
    if flip: cv.scale(-1,1)
    cv.rotate(-swing*55)
    cv.drawPath(poly([(0,0),(r*2.0,-r*0.9),(r*2.0,r*0.9)]),P((0,0,0),0.25*a,blur=r*0.1))
    tr=P((235,238,245),a,stroke=r*0.09)
    for yy in (-0.85,0.85): cv.drawLine(0,0,r*1.95,r*yy,tr)
    for k in (0.4,0.7,1.0): cv.drawLine(r*1.95*k,-r*0.85*k,r*1.95*k,r*0.85*k,tr)
    for k in (0.4,0.7): cv.drawLine(r*1.95*k,-r*0.85*k,r*1.95*(k+0.3),r*0.85*(k+0.3),tr)
    wall=skia.Path(); wall.addArc(skia.Rect(-r*2.1,-r*2.1,r*2.1,r*2.1),-26,52)
    cv.drawPath(wall,P(shade((90,170,240) if sink>0 else (210,214,222),1.0-0.35*sink),a,stroke=r*0.32))
    cv.drawPath(wall,P(INK,0.8*a,stroke=r*0.06))
    cv.drawCircle(0,0,r*0.28,P(a=a,shader=skia.GradientShader.MakeRadial((-r*0.08,-r*0.08),r*0.32,[C((255,230,160)),C((180,140,60))]))); cv.drawCircle(0,0,r*0.28,P(INK,a,stroke=r*0.05))
    cv.restore()
def football(cv,x,y,r,t=0.0,a=1.0,spin=True):
    cv.save(); cv.translate(x,y); contact(cv,0,r*1.05,r*0.8,a); cv.translate(0,0); cv.rotate(t*120 if spin else 0)
    cv.drawCircle(0,0,r,P(a=a,shader=skia.GradientShader.MakeRadial((-r*0.3,-r*0.35),r*1.4,[C((255,255,255)),C((190,195,205))])))
    pent=lambda cx,cy,s: poly([(cx+s*math.cos(math.radians(90+72*i)),cy-s*math.sin(math.radians(90+72*i))) for i in range(5)])
    cv.save(); cv.clipPath(circ(0,0,r),doAntiAlias=True)
    cv.drawPath(pent(0,0,r*0.32),P(INK,a))
    for i in range(5):
        an=math.radians(90+72*i+36); cv.drawPath(pent(r*0.82*math.cos(an),-r*0.82*math.sin(an),r*0.3),P(INK,a))
        cv.drawLine(r*0.3*math.cos(math.radians(90+72*i)),-r*0.3*math.sin(math.radians(90+72*i)),r*0.62*math.cos(math.radians(90+72*i)),-r*0.62*math.sin(math.radians(90+72*i)),P(INK,a,stroke=r*0.05))
    cv.restore(); cv.drawCircle(0,0,r,P(INK,a,stroke=max(2,r*0.07))); cv.restore()
# ------------------------------------------------------------------ money / docs / time
def coin(cv,x,y,r,t=0.0,a=1.0):
    cv.save(); cv.translate(x,y); sq=abs(math.cos(t*3)); sq=0.25+0.75*sq
    cv.scale(sq,1)
    cv.drawCircle(r*0.08,r*0.1,r,P((150,100,20),a)); cv.drawCircle(0,0,r,P(a=a,shader=skia.GradientShader.MakeRadial((-r*0.3,-r*0.3),r*1.3,[C((255,236,140)),C((215,160,40))])))
    cv.drawCircle(0,0,r*0.74,P((170,120,30),0.8*a,stroke=r*0.07)); cv.drawCircle(0,0,r,P(INK,0.9*a,stroke=r*0.07)); cv.restore()
def calendar(cv,x,y,r,t=0.0,a=1.0,month="JUN",day="30",year="2023",col=(30,140,90)):
    """tear-off calendar card (centre-anchored); text is allowed here (dates)"""
    import mapr3 as M
    cv.save(); cv.translate(x,y)
    cv.drawPath(rrect(-r+r*0.06,-r*1.1+r*0.1,r+r*0.06,r*1.1+r*0.1,r*0.16),P((0,0,0),0.35*a,blur=r*0.1))
    body(cv,rrect(-r,-r*1.1,r,r*1.1,r*0.16),(250,250,252),a,r=r)
    top=rrect(-r,-r*1.1,r,-r*0.45,r*0.16); cv.save(); cv.clipPath(top,doAntiAlias=True); cv.drawRect(skia.Rect(-r,-r*1.1,r,-r*0.45),P(col,a)); cv.restore()
    for xx in (-r*0.5,r*0.5): cv.drawPath(rrect(xx-r*0.07,-r*1.28,xx+r*0.07,-r*0.95,r*0.05),P((90,96,110),a))
    def txt(s,yy,sz,c,tf):
        f=skia.Font(tf,sz); w=f.measureText(s); cv.drawString(s,-w/2,yy,f,P(c,a))
    txt(month,-r*0.6,r*0.38,(255,255,255),M.TF_NUM); txt(day,r*0.48,r*0.95,(28,32,44),M.TF_NUM); txt(year,r*0.88,r*0.28,(110,116,130),M.TF_LAB)
    cv.restore()
def clockp(cv,x,y,r,t=0.0,a=1.0,turns=0.0):
    cv.save(); cv.translate(x,y)
    body(cv,circ(0,0,r),(250,250,252),a,r=r); cv.drawCircle(0,0,r*0.86,P((28,32,44),0.15*a,stroke=r*0.05))
    for i in range(12): an=math.radians(i*30); cv.drawLine(r*0.72*math.sin(an),-r*0.72*math.cos(an),r*0.82*math.sin(an),-r*0.82*math.cos(an),P(INK,a,stroke=r*0.06))
    an=turns*2*math.pi; cv.drawLine(0,0,r*0.62*math.sin(an),-r*0.62*math.cos(an),P(INK,a,stroke=r*0.09))
    an2=turns*2*math.pi/12; cv.drawLine(0,0,r*0.42*math.sin(an2),-r*0.42*math.cos(an2),P((220,50,50),a,stroke=r*0.11))
    cv.drawCircle(0,0,r*0.08,P(INK,a)); cv.restore()
# ------------------------------------------------------------------ marks
def arrow(cv,p0,p1,k=1.0,a=1.0,col=(255,211,77),w=12,bend=0.25,head=1.0,dash=False):
    """curved arrow p0->p1 drawn on to fraction k (screen px), with white ink edge and glow"""
    if k<=0: return
    (x0,y0),(x1,y1)=p0,p1; mx,my=(x0+x1)/2,(y0+y1)/2; dx,dy=x1-x0,y1-y0; cx,cy=mx-dy*bend,my+dx*bend
    pts=[((1-u)**2*x0+2*(1-u)*u*cx+u*u*x1,(1-u)**2*y0+2*(1-u)*u*cy+u*u*y1) for u in np.linspace(0,k,40)]
    p=poly(pts,False)
    cv.drawPath(p,P(col,0.45*a,stroke=w*2.2,blur=w*0.9)); cv.drawPath(p,P(INK,0.7*a,stroke=w+5)); 
    q=P(col,a,stroke=w)
    if dash: q.setPathEffect(skia.DashPathEffect.Make([w*2.2,w*1.4],0))
    cv.drawPath(p,q)
    if head>0 and k>0.15:
        (ax,ay),(bx,by)=pts[-2],pts[-1]; an=math.atan2(by-ay,bx-ax); s=w*2.4*head
        hp=poly([(bx+math.cos(an)*s*0.6,by+math.sin(an)*s*0.6),(bx+math.cos(an+2.4)*s,by+math.sin(an+2.4)*s),(bx+math.cos(an-2.4)*s,by+math.sin(an-2.4)*s)])
        cv.drawPath(hp,P(col,a)); cv.drawPath(hp,P(INK,0.8*a,stroke=4))
def xmark(cv,x,y,r,t=0.0,a=1.0,k=1.0):
    cv.save(); cv.translate(x,y); s=min(k,1)
    cv.drawCircle(r*0.08,r*0.14,r*1.04,P((0,0,0),0.4*a,blur=r*0.12)); cv.drawCircle(0,0,r*1.1,P((255,255,255),a))
    body(cv,circ(0,0,r),(232,50,60),a,r=r)
    for sg in (1,-1):
        cv.drawLine(-r*0.45*s,-r*0.45*sg*s+r*0.05,r*0.45*s,r*0.45*sg*s+r*0.05,P((120,10,20),0.5*a,stroke=r*0.24))
        cv.drawLine(-r*0.45*s,-r*0.45*sg*s,r*0.45*s,r*0.45*sg*s,P((255,255,255),a,stroke=r*0.22))
    cv.restore()
def check(cv,x,y,r,t=0.0,a=1.0,k=1.0):
    cv.save(); cv.translate(x,y)
    cv.drawCircle(r*0.08,r*0.14,r*1.04,P((0,0,0),0.4*a,blur=r*0.12)); cv.drawCircle(0,0,r*1.1,P((255,255,255),a))
    body(cv,circ(0,0,r),(40,175,95),a,r=r)
    pts=[(-r*0.45,0),(-r*0.12,r*0.32),(r*0.5,-r*0.36)]; L=min(1,k*1.5)
    p=poly(pts[:2] if L<0.5 else pts,False); cv.drawPath(p,P((255,255,255),a,stroke=r*0.2))
    cv.restore()
def stamp(cv,x,y,txt,k,a=1.0,col=(214,40,52),size=70,rot=-8,seed=1,box=True,tf=None):
    """rubber stamp: slams in (k 0..1, overshoot), crisp distressed ink on a faint white under-glow, rotated"""
    import mapr3 as M
    if k<=0: return
    s=1.0+1.4*(1-min(1,k*1.6))**2; al=min(1,k*3)*a
    f=skia.Font(tf or M.TF_NUM,size); f.setEdging(skia.Font.Edging.kSubpixelAntiAlias); w=f.measureText(txt); hh=size*1.05; pad=size*0.45
    cv.save(); cv.translate(x,y); cv.rotate(rot); cv.scale(s,s)
    bx=rrect(-w/2-pad,-hh/2-pad*0.6,w/2+pad,hh/2+pad*0.6,size*0.16)
    # under-glow / paper patch for contrast
    if box: cv.drawPath(bx,P((255,255,255),0.55*al,blur=size*0.12))
    else:
        tb=skia.TextBlob.MakeFromString(txt,f); cv.drawTextBlob(tb,-w/2,size*0.36,P((255,255,255),0.9*al,stroke=size*0.14,blur=size*0.03))
    cv.saveLayer()
    if box:
        cv.drawPath(bx,P(col,al,stroke=size*0.12))
        cv.drawPath(rrect(-w/2-pad*0.72,-hh/2-pad*0.32,w/2+pad*0.72,hh/2+pad*0.32,size*0.1),P(col,al*0.9,stroke=size*0.04))
    cv.drawString(txt,-w/2,size*0.36,f,P(col,al))
    rg=np.random.default_rng(seed); nn=(rg.random((160,320))>0.90).astype(np.uint8)*255
    img=skia.Image.fromarray(np.dstack([nn,nn,nn,nn]),colorType=skia.kRGBA_8888_ColorType)
    cv.drawImageRect(img,skia.Rect(-w/2-pad*1.2,-hh/2-pad,w/2+pad*1.2,hh/2+pad),skia.SamplingOptions(skia.FilterMode.kNearest),skia.Paint(BlendMode=skia.BlendMode.kDstOut,Alpha=150))
    cv.restore(); cv.restore()
PROPS=dict(ship=ship,train=train,siren=siren,shelter=shelter,phone=phone,lock=lock,cloud=cloud,drop=drop,wave=wave,pump=pump,gate=gate,
           football=football,coin=coin,calendar=calendar,clock=clockp,xmark=xmark,check=check)
# ------------------------------------------------------------------ extra props
def tree(cv,x,y,r,t=0.0,a=1.0,col=(60,150,70)):
    cv.save(); cv.translate(x,y); sw=math.sin(t*1.5)*2; cv.rotate(sw); contact(cv,0,0,r*0.6,a)
    body(cv,rrect(-r*0.1,-r*0.7,r*0.1,0,r*0.04),(120,80,50),a,r=r*0.4,hi=False)
    for i,(yy,ww) in enumerate(((-0.55,0.62),(-0.95,0.5),(-1.3,0.36))):
        p=poly([(-r*ww,r*yy),(r*ww,r*yy),(0,r*(yy-0.62))]); body(cv,p,R_shade(col,1+0.08*i),a,r=r*0.6)
    cv.restore()
def R_shade(c,k): return shade(c,k)
def bunker(cv,x,y,r,t=0.0,a=1.0):
    cv.save(); cv.translate(x,y); contact(cv,0,0,r*1.2,a)
    p=skia.Path(); p.moveTo(-r*1.1,0); p.cubicTo(-r*1.0,-r*0.9,r*1.0,-r*0.9,r*1.1,0); p.close(); body(cv,p,(130,135,120),a,r=r)
    cv.drawPath(rrect(-r*0.5,-r*0.42,r*0.5,-r*0.3,r*0.04),P((20,22,26),a))
    for i in range(5): cv.drawCircle(-r*0.8+i*r*0.4,-r*0.1,r*0.05,P((90,95,85),a))
    cv.restore()
def tower(cv,x,y,r,t=0.0,a=1.0,floors=12,col=(236,232,222),lit=0.6):
    """apartment tower (bottom-anchored), lit windows, thin side face"""
    cv.save(); cv.translate(x,y); w=r*0.9; h=r*2.6; contact(cv,0,0,w*0.9,a)
    side=poly([(w/2,-h),(w/2+r*0.25,-h+r*0.12),(w/2+r*0.25,r*0.06),(w/2,0)]); cv.drawPath(side,P(shade(col,0.62),a)); cv.drawPath(side,P(INK,0.8*a,stroke=r*0.05))
    body(cv,rrect(-w/2,-h,w/2,0,r*0.05),col,a,r=r)
    rg=np.random.default_rng(int(x*7+y*3)%1000)
    for f in range(floors):
        for c in range(3):
            on=rg.random()<lit; yy=-h+r*0.18+f*(h-r*0.3)/floors
            cv.drawRect(skia.Rect(-w/2+w*(0.12+0.3*c),yy,-w/2+w*(0.3+0.3*c),yy+(h-r*0.3)/floors*0.55),P((255,214,120) if on else (90,110,140),a))
    cv.restore()
def window(cv,x,y,r,t=0.0,a=1.0,grey=0.0,seed=0):
    """generic browser window (centre-anchored, no text)"""
    w=r*2.2; h=r*1.5; cv.save(); cv.translate(x,y)
    cv.drawPath(rrect(-w/2+10,-h/2+16,w/2+10,h/2+16,r*0.12),P((0,0,0),0.35*a,blur=r*0.12))
    body(cv,rrect(-w/2,-h/2,w/2,h/2,r*0.12),(246,247,250),a,r=r,hi=False)
    cv.save(); cv.clipPath(rrect(-w/2,-h/2,w/2,h/2,r*0.12),doAntiAlias=True); cv.drawRect(skia.Rect(-w/2,-h/2,w/2,-h/2+r*0.28),P((222,225,232),a)); cv.restore()
    for j,c in enumerate(((255,95,86),(255,189,46),(39,201,63))): cv.drawCircle(-w/2+r*0.18+j*r*0.16,-h/2+r*0.14,r*0.05,P(c,a*(1-0.7*grey)))
    rg=np.random.default_rng(seed)
    for i in range(4):
        yy=-h/2+r*0.45+i*r*0.25
        cv.drawPath(rrect(-w/2+r*0.15,yy,-w/2+r*0.33,yy+r*0.16,r*0.04),P((int(24+150*grey),int(160+10*grey),int(85+100*grey)),a))
        cv.drawPath(rrect(-w/2+r*0.42,yy+r*0.02,-w/2+r*0.42+w*(0.3+0.35*rg.random()),yy+r*0.1,r*0.04),P((150,156,170),a))
    if grey>0: cv.drawPath(rrect(-w/2,-h/2,w/2,h/2,r*0.12),P((40,44,56),0.4*grey*a))
    cv.restore()
def mappin(cv,x,y,r,t=0.0,a=1.0,col=(232,50,60),icon=None):
    """map pin (tip at x,y); icon: 'shelter' draws a tiny shelter glyph in the head"""
    cv.save(); cv.translate(x,y); contact(cv,0,0,r*0.45,a)
    p=skia.Path(); p.moveTo(0,0); p.cubicTo(-r*0.4,-r*0.85,-r,-r*1.3,-r,-r*2.0); p.arcTo(skia.Rect(-r,-r*3.0,r,-r*1.0),180,180,False); p.cubicTo(r,-r*1.3,r*0.4,-r*0.85,0,0); p.close()
    body(cv,p,col,a,r=r)
    cv.drawCircle(0,-r*2.0,r*0.48,P((255,255,255),a))
    if icon=="shelter":
        w=P((24,160,85),a,stroke=r*0.12); cv.drawPath(poly([(-r*0.3,-r*1.95),(0,-r*2.25),(r*0.3,-r*1.95)],False),w); cv.drawLine(0,-r*2.12,0,-r*1.72,w)
    cv.restore()
def magnifier(cv,x,y,r,t=0.0,a=1.0):
    cv.save(); cv.translate(x,y); cv.rotate(math.sin(t*2)*8)
    cv.drawLine(r*0.45,r*0.45,r*1.05,r*1.05,P(INK,a,stroke=r*0.34)); cv.drawLine(r*0.5,r*0.5,r*1.0,r*1.0,P((150,100,60),a,stroke=r*0.22))
    cv.drawCircle(0,0,r*0.62,P((200,230,255),0.35*a)); cv.drawCircle(0,0,r*0.62,P((70,76,90),a,stroke=r*0.16)); cv.drawCircle(0,0,r*0.62,P(INK,a,stroke=r*0.05))
    cv.drawArc(skia.Rect(-r*0.42,-r*0.42,r*0.42,r*0.42),200,60,False,P((255,255,255),0.8*a,stroke=r*0.07)); cv.restore()
def pool(cv,x,y,r,t=0.0,a=1.0):
    """25 m school pool, slight 3/4 view (centre-anchored)"""
    cv.save(); cv.translate(x,y); w=r*2.0; h=r*0.9
    top=poly([(-w/2+r*0.2,-h/2),(w/2+r*0.2,-h/2),(w/2-r*0.2,h/2),(-w/2-r*0.2,h/2)])
    sd=poly([(-w/2-r*0.2,h/2),(w/2-r*0.2,h/2),(w/2-r*0.2,h/2+r*0.22),(-w/2-r*0.2,h/2+r*0.22)])
    cv.drawPath(sd,P((150,160,175),a)); cv.drawPath(sd,P(INK,0.8*a,stroke=r*0.05))
    cv.drawPath(top,P((236,240,246),a)); cv.drawPath(top,P(INK,0.9*a,stroke=r*0.06))
    inn=poly([(-w/2+r*0.34,-h/2+r*0.12),(w/2+r*0.06,-h/2+r*0.12),(w/2-r*0.34,h/2-r*0.12),(-w/2-r*0.06,h/2-r*0.12)])
    cv.drawPath(inn,P(a=a,shader=vgrad(-h/2,h/2,(90,200,250),(30,120,210))))
    for i in range(1,5):
        u=i/5; cv.drawLine(-w/2+r*0.34+u*(w-r*0.4)-r*0.1,-h/2+r*0.14,-w/2-r*0.06+u*(w-r*0.4)+r*0.1,h/2-r*0.14,P((255,255,255),0.55*a,stroke=r*0.03))
    cv.save(); cv.clipPath(inn,doAntiAlias=True)
    for i in range(3): yy=-h/2+(i+0.5)*h/3+math.sin(t*3+i)*r*0.04; cv.drawLine(-w,yy,w,yy+r*0.05,P((255,255,255),0.25*a,stroke=r*0.04))
    cv.restore(); cv.restore()
def weight(cv,x,y,r,t=0.0,a=1.0,txt="500 t"):
    """iron weight block with a label (bottom-anchored)"""
    import mapr3 as M
    cv.save(); cv.translate(x,y); contact(cv,0,0,r,a)
    p=poly([(-r*0.75,-r*0.0),(r*0.75,0),(r*0.55,-r*1.05),(-r*0.55,-r*1.05)]); body(cv,p,(80,86,100),a,r=r)
    cv.drawPath(rrect(-r*0.25,-r*1.35,r*0.25,-r*1.0,r*0.12),P(INK,a,stroke=r*0.12))
    f=skia.Font(M.TF_NUM,r*0.42); w=f.measureText(txt); cv.drawString(txt,-w/2,-r*0.36,f,P((255,255,255),a)); cv.restore()
def pitch(cv,x,y,r,t=0.0,a=1.0,rot=0.0):
    """football pitch top view (centre-anchored), r = half length"""
    cv.save(); cv.translate(x,y); cv.rotate(rot); w=r; h=r*0.64
    cv.drawRect(skia.Rect(-w,-h,w,h),P((60,150,70),a))
    for i in range(8): 
        if i%2==0: cv.drawRect(skia.Rect(-w+i*w/4,-h,-w+(i+1)*w/4,h),P((75,165,82),a))
    wl=P((255,255,255),0.95*a,stroke=max(2,r*0.025)); cv.drawRect(skia.Rect(-w*0.95,-h*0.93,w*0.95,h*0.93),wl); cv.drawLine(0,-h*0.93,0,h*0.93,wl); cv.drawCircle(0,0,h*0.28,wl)
    for sg in (1,-1): cv.drawRect(skia.Rect(sg*w*0.95-(sg>0)*w*0.25,-h*0.45,sg*w*0.95+(sg<0)*w*0.25,h*0.45),wl)
    cv.restore()
PROPS.update(tree=tree,bunker=bunker,tower=tower,window=window,mappin=mappin,magnifier=magnifier,pool=pool,weight=weight,pitch=pitch)
