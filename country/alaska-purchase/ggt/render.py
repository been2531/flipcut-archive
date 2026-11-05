# GlobeFlip GGT-formula renderer: world canvas camera + glow fills + sprites (labels/props/badges) + progressive loops/arrows + word captions.
import math, json, os, sys, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
Image.MAX_IMAGE_PIXELS=None
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canvas as CV
HERE=os.path.dirname(os.path.abspath(__file__)); WK=HERE+'/work'; PR=HERE+'/props'
W,H,FPS=1080,1920,30
FONT='/usr/share/fonts/truetype/sand-box/google/Archivo Black/ArchivoBlack-Regular.ttf'
S,C=CV.S,CV.C
# ------------------------------------------------------------------ timeline from TTS
LINES=json.load(open(HERE+'/lines.json')); WORDS=json.load(open(HERE+'/tts/words.json'))
import soundfile as sf
LEAD,GAP=0.30,0.28
EXTRA={'L02':0.15,'L06':0.35,'L08':0.2,'L10':0.15,'L12':0.25}   # breathing room before scene changes
TL={}; t=LEAD
for k in LINES:
    t+=EXTRA.get(k,0); d=sf.info(f'{HERE}/tts/{k}_c.wav').duration; TL[k]=(t,t+d); t+=d+GAP
TOTAL=round(t-GAP+0.6,3)
def wt(k,i):
    """absolute start time of token i (python index; negative ok) of line k"""
    toks=LINES[k].split(); i=i%len(toks); a,b=TL[k]; ws=WORDS.get(k) or []
    if len(ws)==len(toks): return a+max(0,ws[i][0])
    pos=len(' '.join(toks[:i]))/max(1,len(LINES[k])); return a+pos*(b-a)
def wi(k,word,occ=0):
    toks=[x.strip('.,?!').lower() for x in LINES[k].split()]; n=-1
    for i,x in enumerate(toks):
        if x.startswith(word.lower()):
            n+=1
            if n==occ: return wt(k,i)
    raise KeyError((k,word))
# ------------------------------------------------------------------ sprites
def _font(sz): return ImageFont.truetype(FONT,sz)
def text_sprite(t,size=70,col='white',rot=0,stroke=None):
    AN.log_rot(t,rot)
    ft=_font(size); st=stroke or max(4,size//12); bb=ImageDraw.Draw(Image.new('L',(1,1))).textbbox((0,0),t,font=ft,stroke_width=st)
    w,h=bb[2]-bb[0]+60,bb[3]-bb[1]+60; im=Image.new('RGBA',(w,h)); d=ImageDraw.Draw(im)
    d.text((w//2+5,h//2+6),t,font=ft,fill=(0,0,0,150),anchor='mm',stroke_width=st+2,stroke_fill=(0,0,0,150)); im=im.filter(ImageFilter.GaussianBlur(4))
    d=ImageDraw.Draw(im); d.text((w//2,h//2),t,font=ft,fill=col,anchor='mm',stroke_width=st,stroke_fill=(20,20,30))
    return im.rotate(rot,expand=True,resample=Image.BICUBIC) if rot else im
def prop_sprite(name,w,rot=0):
    im=np.array(Image.open(f'{PR}/{name}').convert('RGB')).astype(int); r,g,b=im[...,0],im[...,1],im[...,2]
    key=(g>140)&(g>r+50)&(g>b+50); a=np.where(key,0,255).astype('uint8')
    im[...,1]=np.where(~key&(g>r+10)&(g>b+10),np.maximum(r,b)+10,g)
    p=Image.fromarray(np.clip(im,0,255).astype('uint8')); p.putalpha(Image.fromarray(a).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1)))
    p=p.crop(p.getbbox()); p=p.resize((w,int(p.height*w/p.width)),Image.LANCZOS)
    if rot: p=p.rotate(rot,expand=True,resample=Image.BICUBIC)
    pad=40; o=Image.new('RGBA',(p.width+2*pad,p.height+2*pad)); sh=Image.new('RGBA',p.size,(0,0,0,0)); sh.putalpha(p.getchannel('A').point(lambda v:int(v*0.5)))
    o.paste(sh,(pad+14,pad+22),sh); o=o.filter(ImageFilter.GaussianBlur(10))
    # t902u COPY (GGT O96/mB1U stickers): white die-cut outline ~2.2 % of width around the prop, under the art, over the shadow
    st=max(4,int(round(w*0.022))); A=Image.new('L',o.size,0); A.paste(p.getchannel('A'),(pad,pad)); ring=A.filter(ImageFilter.MaxFilter(2*st+1)).filter(ImageFilter.GaussianBlur(1.2))
    wl=Image.new('RGBA',o.size,(255,255,255,0)); wl.putalpha(ring); o.alpha_composite(wl)
    o.alpha_composite(p,(pad,pad)); return o
def badge_sprite(name,d=96):
    return AN.premium_medallion(Image.open(f'{PR}/{name}'),d)   # t911u: layered 3D-shaded medallion (unified spec ICON_QUALITY)
# ------------------------------------------------------------------ camera
def ease(u): u=min(1,max(0,u)); return u*u*u*(u*(6*u-15)+10)
CAM=[]   # (t, lon, lat, hdeg)
HOLD=set(); G={}
# COPY (MOTION.md): match ggt_template/engine.py drift + ensure_cam_motion
DRIFT=dict(rate=0.01,cap=0.06,min_dt=0.50,sign=-1,pan_frac=0.0)   # GGT destination hold <= 1.12x (lesson ah gate 1.22)
import json as _j
import os as _os, sys as _sys
_sys.path.insert(0,'/workspace/next6/eng_test/ggt_template'); import anim as _AN
_TH=_AN.ref_thresholds(_os.path.dirname(_os.path.abspath(__file__)))   # round 2: per-type thresholds (episode.json type)
CAM_STILL_LIM=float(_TH.get('cam_still_max_s',3.5)); GFX_STILL_LIM=float(_TH.get('gfx_still_max_s',3.5))
def apply_drift(rate=None,cap=None,min_dt=None,sign=None):
    rate=DRIFT['rate'] if rate is None else rate; cap=DRIFT['cap'] if cap is None else cap
    min_dt=DRIFT['min_dt'] if min_dt is None else min_dt; sign=DRIFT['sign'] if sign is None else sign
    CAM.sort(key=lambda k:k[0]); orig=[tuple(k) for k in CAM]
    for i in range(1,len(CAM)):
        a,b=orig[i-1],orig[i]; dt=b[0]-a[0]
        if dt>=min_dt and abs(a[1]-b[1])<1e-6 and abs(a[2]-b[2])<1e-6 and abs(a[3]-b[3])<1e-6:
            rate_eff=rate
            z=1-sign*min(cap,rate_eff*dt)
            dlon=DRIFT['pan_frac']*a[3]*sign*((-1)**i); dlat=DRIFT['pan_frac']*a[3]*0.35*((-1)**(i+1))
            CAM[i]=(b[0],a[1]+dlon,a[2]+dlat,a[3]*z); HOLD.add(round(a[0],4))
def _of_moving(c0,c1,dt,margin=1.0):
    if dt<=1e-9: return False
    zoom=abs(math.log(max(1e-9,c1[2])/max(1e-9,c0[2])))/dt*100
    pan=math.hypot((c1[0]-c0[0])*math.cos(math.radians((c0[1]+c1[1])/2)), c1[1]-c0[1])/max(c1[2],1e-9)/dt
    return zoom>1.0*margin or pan>0.02*margin
def ensure_cam_motion(total=None):
    CAM.sort(key=lambda k:k[0]); total=total or (CAM[-1][0] if CAM else 0)
    if len(CAM)<2 or total<=0: return
    step=0.25; prev=cam_at(0); last_move=0.0; inserts=[]; t=step
    while t<=total+1e-6:
        c=cam_at(t)
        if _of_moving(prev,c,step,margin=2.0): last_move=t   # 2x safety margin: eased drift tails read as still in the video OF
        elif t-last_move>CAM_STILL_LIM*0.75:
            mid=last_move+CAM_STILL_LIM*0.4; lo,la,hd=cam_at(mid)
            if hd<5.0: last_move=t
            else:   # alternate push-in (x0.90) / base curve so consecutive inserts never sit at the same zoom (t902u)
                inserts.append((mid, lo, la, hd*(0.90 if len(inserts)%2==0 else 1.0))); last_move=mid
        prev=c; t=round(t+step,4)
    for k in inserts:
        near=[j for j,c in enumerate(CAM) if abs(k[0]-c[0])<0.2]
        if near:   # retarget the nearby drift key instead of dropping the push (t902u: hook stayed still)
            j=near[0]; c=CAM[j]; CAM[j]=(c[0],c[1],c[2],min(c[3],k[3])); continue
        CAM.append(k)
    CAM.sort(key=lambda k:k[0])
def cam_at(t):
    """interpolate raw CAM lons (director stores (-180,180]); View normalizes for the 0..265 canvas.
    Unwrap each segment so follow_heads and the director share one continuous lon space (t916u)."""
    if t<=CAM[0][0]: k=CAM[0]; return k[1],k[2],k[3]
    for a,b in zip(CAM,CAM[1:]):
        if a[0]<=t<=b[0]:
            u0=(t-a[0])/max(1e-6,b[0]-a[0]); u=u0 if round(a[0],4) in HOLD else ease(u0)
            lo0=a[1]; lo1=lo0+((b[1]-lo0+180)%360)-180   # shortest-arc unwrap of b near a
            lo=lo0+(lo1-lo0)*u; la=a[2]+(b[2]-a[2])*u; hd=math.exp(math.log(a[3])+(math.log(b[3])-math.log(a[3]))*u)
            far=abs(lo1-lo0)*C+abs(b[2]-a[2])
            if far>25: hd*=1+min(0.45,far/120)*math.sin(math.pi*u)
            return lo,la,hd
    k=CAM[-1]; return k[1],k[2],k[3]
class View:
    NOCLAMP=False   # t916u: ggt_template/director.py fits framings through an unclamped projection
    def __init__(s,t):
        s.lon,s.lat,s.hd=cam_at(t)
        while s.lon<0: s.lon+=360
        while s.lon>=360: s.lon-=360
        s.k=s.hd*S/H
        s.Xc,s.Yc=CV.XY(s.lon,s.lat)
        if View.NOCLAMP: return
        s.k=min(s.k,CV.CW/W*0.999,CV.CH/H*0.999); s.Xc,s.Yc=CV.XY(s.lon,s.lat)
        # clamp inside canvas
        hw,hh=W/2*s.k,H/2*s.k; s.Xc=min(max(s.Xc,hw),CV.CW-hw); s.Yc=min(max(s.Yc,hh),CV.CH-hh)
    def box(s): return (s.Xc-W/2*s.k,s.Yc-H/2*s.k,s.Xc+W/2*s.k,s.Yc+H/2*s.k)
    def __call__(s,lo,la): X,Y=CV.XY(lo,la); return ((X-s.Xc)/s.k+W/2,(Y-s.Yc)/s.k+H/2)
# ------------------------------------------------------------------ elements
EL=[]
import sys as _sys; _sys.dont_write_bytecode=True; _sys.path.insert(0,'/workspace/next6/eng_test/ggt_template'); import anim as AN
from anim import Person,Hero,Inset,FlipLabel,Connector,DoubleArrow,FacingPair,FillWipe,OutlineDraw,PathProp,CountUp,YearTicker,InvasionArrow,Flash,Carry
_EP=json.load(open(HERE+'/episode.json')); AN.set_episode(_EP); AN.HOST=EL; on=AN.on; AN.VIEW[0]=lambda t: View(t)   # t893u dwell scheduler frame guard
def pop_env(t,a,b,dur=None):
    """v3 envelope shared with ggt_template (anim.env): 0->110->100 % in 0.25 s, pop-out 0.18 s"""
    al,sc,_=AN.env(t,a,b,dur); return al,sc
def Label(text,anchor,a,b,size=70,col='white',rot=0,dx=0,dy=0):
    EL.append(dict(kind='spr',spr=text_sprite(text,size,col,rot),anchor=anchor,a=a,b=b,dx=dx,dy=dy,txt=text,size=size,label=True))
def Prop(name,anchor,a,b,w='M',rot=0,dx=0,dy=0,bob=True):   # S/M/L scale + 12 px grid (ggt_template anim.LAY)
    w=AN.prop_width(w); spr=prop_sprite(name,w,rot)
    if anchor[0]=='scr': anchor=('scr',)+AN.snap_scr(anchor[1],anchor[2],w,spr.height-80)
    EL.append(dict(kind='spr',spr=spr,anchor=anchor,a=a,b=b,dx=dx,dy=dy,bob=bob,txt=name,size_px=w,skind='prop'))
def Badge(name,anchor,a,b,d=96,dx=0,dy=0):
    EL.append(dict(kind='spr',spr=badge_sprite(name,d),anchor=anchor,a=a,b=b,dx=dx,dy=dy,txt=name,size_px=d,skind='badge'))
def Loop(anchor,a,b,r=60,col=(255,220,0)): EL.append(dict(kind='loop',anchor=anchor,a=a,b=b,r=r,col=col))
def Arrow(p0,p1,a,b,col=(255,255,255),bend=0.25,dur=0.6): EL.append(dict(kind='arrow',p0=p0,p1=p1,a=a,b=b,col=col,bend=bend,dur=dur))
def Route(path,a,b,t_draw,col=(255,255,255)): EL.append(dict(kind='route',path=path,a=a,b=b,td=t_draw,col=col))
def Shape(rings_km,anchor,a,b,col): EL.append(dict(kind='shape',rk=rings_km,anchor=anchor,a=a,b=b,col=col))
def Dot(anchor,a,b,r=13,col=(230,30,40)): EL.append(dict(kind='dot',anchor=anchor,a=a,b=b,r=r,col=col))
def apos(v,anc,dx,dy):
    if anc[0]=='on': return AN.apos(v,anc,dx,dy)
    if anc[0]=='geo': x,y=v(anc[1],anc[2]); return x+dx,y+dy
    return anc[1]+dx,anc[2]+dy
def paste_spr(fr,spr,x,y,al,sc,rot=0):
    if sc<=0 or al<=0: return
    s=spr
    if abs(sc-1)>0.005: s=spr.resize((max(1,int(spr.width*sc)),max(1,int(spr.height*sc))),Image.BILINEAR)
    if rot: s=s.rotate(rot,resample=Image.BILINEAR,expand=True)
    if al<1: s=s.copy(); s.putalpha(s.getchannel('A').point(lambda v:int(v*al)))
    fr.alpha_composite(s,(int(x-s.width/2),int(y-s.height/2))) if -s.width<x<W+s.width and -s.height<y<H+s.height and x-s.width/2>=0 and y-s.height/2>=0 and x+s.width/2<=W and y+s.height/2<=H else _paste_clip(fr,s,int(x-s.width/2),int(y-s.height/2))
def _paste_clip(fr,s,x,y):
    if x>=W or y>=H or x+s.width<=0 or y+s.height<=0: return
    l,t=max(0,-x),max(0,-y); r,b=min(s.width,W-x),min(s.height,H-y); fr.alpha_composite(s.crop((l,t,r,b)),(x+l,y+t))
def loop_pts(x,y,r,frac):
    pts=[]
    for i in range(0,int(400*frac)+1,6):
        a=math.radians(i-90); rr=r*(1+0.08*math.sin(3*a))+i*0.03; pts.append((x+rr*math.cos(a)*1.15,y+rr*math.sin(a)))
    return pts
def thick(d,pts,col,w,outline=True):
    if len(pts)<2: return
    if outline: d.line(pts,fill=(20,20,30,200),width=w+6,joint='curve')
    d.line(pts,fill=col,width=w,joint='curve')
def draw_el(fr,d,v,e,t):
    al,sc,dsc=AN.env(t,e['a'],e['b'])
    if al<=0: return
    if e['kind']=='spr':
        x,y=AN.lead(fr,v,e,t,al,e['spr'].height*0.3) if e.get('label') else apos(v,e['anchor'],e['dx'],e['dy']); rot=0
        x,y=AN.pin_safe(x,y,e,sc)   # round 2: screen-safe pin
        if e.get('bob'): y+=6*math.sin(2*math.pi*(t-e['a'])/2.4); rot=1.5*math.sin(2*math.pi*(t-e['a'])/3.1)
        elif not e.get('label'): y+=AN.live_float(t,e['a']); rot=2.0*math.sin(2*math.pi*(t-e['a'])/2.9)   # round 2: icons/flags float + sway (lesson al)
        AN.paste(fr,AN.gloss_sweep(e['spr'],t,e['a']) if e.get('skind')=='badge' else e['spr'],x,y,al,sc*AN.breathe(t,e['a'])*AN.beat_gain(t),rot,dsc)   # t911u/lesson al: gloss sweeps badges
    elif e['kind']=='loop':
        x,y=apos(v,e['anchor'],0,0); frac=1 if e['a']<=0.001 else min(1,(t-e['a'])/0.55)
        rr=e['r']*(AN.live_ring_r(t,e['a']) if frac>=1 else 1); P=loop_pts(x,y,rr,frac)
        c=tuple(e['col'])+(int(255*al),); thick(d,P,c,9)
        if frac>=1: AN.live_glint(d,P,t,e['a']+0.55,al,9)   # round 2: rotating highlight (lesson al)
    elif e['kind']=='dot':
        x,y=apos(v,e['anchor'],0,0); r=e['r']*sc; d.ellipse([x-r,y-r,x+r,y+r],fill=tuple(e['col'])+(int(255*al),),outline=(255,255,255,int(255*al)),width=4)
    elif e['kind']=='arrow':
        p0=apos(v,e['p0'],0,0); p1=apos(v,e['p1'],0,0); frac=min(1,(t-e['a'])/e['dur'])
        mx,my=(p0[0]+p1[0])/2,(p0[1]+p1[1])/2; nx,ny=-(p1[1]-p0[1]),p1[0]-p0[0]; mx+=nx*e['bend']; my+=ny*e['bend']
        pts=[((1-u)**2*p0[0]+2*(1-u)*u*mx+u*u*p1[0],(1-u)**2*p0[1]+2*(1-u)*u*my+u*u*p1[1]) for u in np.linspace(0,frac,max(2,int(40*frac)))]
        c=tuple(e['col'])+(int(255*al),); thick(d,pts,c,7)
        if frac>=1:
            q=pts[-4]; ang=math.atan2(p1[1]-q[1],p1[0]-q[0])
            for s2 in (2.55,-2.55): thick(d,[p1,(p1[0]+34*math.cos(ang+s2),p1[1]+34*math.sin(ang+s2))],c,7)
            AN.live_glint(d,pts,t,e['a']+e['dur'],al,7,closed=False)   # round 2: pulse travels along the arrow (lesson al)
    elif e['kind']=='route':
        u=1 if t>=e['a']+e['td'] else (t-e['a'])/e['td']; P=[apos(v,('geo',lo,la),0,0) for lo,la in e['path']]
        n=len(P)-1; m=u*n; full=P[:int(m)+1]
        if int(m)<n: f=m-int(m); a2,b2=P[int(m)],P[int(m)+1]; full=full+[(a2[0]+(b2[0]-a2[0])*f,a2[1]+(b2[1]-a2[1])*f)]
        c=tuple(e['col'])+(int(255*al),)
        # dashed
        acc=0; on=True; seg=[full[0]] if full else []
        for p,q in zip(full,full[1:]):
            L=math.hypot(q[0]-p[0],q[1]-p[1]); s0=0
            while s0<L:
                step=min(L-s0,(26 if on else 16)-acc); s1=s0+step; pt=(p[0]+(q[0]-p[0])*s1/L,p[1]+(q[1]-p[1])*s1/L)
                if on: seg.append(pt)
                acc+=step; s0=s1
                if acc>=(26 if on else 16):
                    if on and len(seg)>1: thick(d,seg,c,7)
                    on=not on; acc=0; seg=[pt]
        if on and len(seg)>1: thick(d,seg,c,7)
    elif e['kind']=='shape':
        lo,la=e['anchor'][1],e['anchor'][2]; cx,cy=v(lo,la); pxk_y=S/(v.k*110.57); pxk_x=S*C/(v.k*111.32*math.cos(math.radians(la)))
        ov=Image.new('RGBA',(W,H)); od=ImageDraw.Draw(ov)
        for r in e['rk']:
            pts=[(cx+x*pxk_x*sc,cy-y*pxk_y*sc) for x,y in r]; od.polygon(pts,fill=tuple(e['col'])+(int(120*al),)); od.line(pts+[pts[0]],fill=(255,255,255,int(255*al)),width=5)
        fr.alpha_composite(ov)
# ------------------------------------------------------------------ captions
DISP={'seven point two million dollars.':['$7.2','million!'],'two cents':['2','cents'],'four hundred':['400'],'thirtieth,':['30th,'],'four kilometers':['4','km'],'ten billion':['10','billion']}
CAPS=[]
def build_caps():
    for k,txt in LINES.items():
        toks=txt.split(); i=0; items=[]
        while i<len(toks):
            hit=None
            for ph,rep in DISP.items():
                n=len(ph.split())
                if ' '.join(toks[i:i+n]).lower()==ph.lower(): hit=(n,rep)
            if hit: items.append((wt(k,i),' '.join(hit[1]),True)); i+=hit[0]
            else: items.append((wt(k,i),toks[i],False)); i+=1
        chunk=[]
        def flush(nt):
            if chunk: CAPS.append([chunk[0][0],nt,' '.join(c[1] for c in chunk)])
        for j,(st,w,_) in enumerate(items):
            chunk.append((st,w)); cl=len(' '.join(c[1] for c in chunk))
            nxt=items[j+1][0] if j+1<len(items) else TL[k][1]+0.15
            if len(chunk)>=3 or cl>=14 or w[-1] in '.,?!' or j==len(items)-1: flush(nxt); chunk=[]
    for c in CAPS: c.append(text_sprite(c[2],56,'white',0,6))
CAP_Y=1400   # out of the Shorts title/channel overlay (same as ggt_template/engine.py)
def draw_cap(fr,t):
    for a,b,txt,spr in CAPS:
        if a<=t<b:
            u=min(1,(t-a)/0.12); sc=0.9+0.1*ease(u); paste_spr(fr,spr,W/2,CAP_Y,1,sc); return txt
    return None
# ------------------------------------------------------------------ frame
LAYERS={}
def ensure_layers():
    """(re)build the world canvas variants when missing or when canvas.py / the PD flags changed"""
    import hashlib
    h=hashlib.md5(open(HERE+'/canvas.py','rb').read())
    for fl in ('russia_flag.png','usa_flag.png','uk_flag.png'): h.update(open(f'{PR}/{fl}','rb').read())
    key=h.hexdigest(); kf=f'{WK}/canvas_key.txt'
    if all(os.path.exists(f'{WK}/{n}.jpg') for n in ('ra','rau','rac','racu')) and os.path.exists(kf) and open(kf).read()==key: return
    subprocess.run([sys.executable,HERE+'/canvas.py'],check=True); open(kf,'w').write(key)
def load_layers():
    ensure_layers()
    for n in ('ra','rau','rac','racu'): LAYERS[n]=Image.open(f'{WK}/{n}.jpg'); LAYERS[n].load()
CANW=[]  # (t_in,t_out) windows when Canada fill is on
US_T=[1e9]  # time Alaska's fill switches from the Russian to the US flag (set in scenes.py)
def us_alpha(t): return min(1,max(0,(t-US_T[0])/0.4))
def can_alpha(t):
    for a,b in CANW:
        if a-0.4<=t<=b+0.4: return min(1,(t-a+0.4)/0.4,(b+0.4-t)/0.4)
    return 0
def frame(t,captions=True):
    v=View(t); bx=v.box(); ca=can_alpha(t)
    fr=LAYERS['ra'].resize((W,H),Image.BILINEAR,box=bx,reducing_gap=None if v.k<1.6 else 2.0)
    if ca>0:
        f2=LAYERS['rac'].resize((W,H),Image.BILINEAR,box=bx,reducing_gap=None if v.k<1.6 else 2.0); fr=Image.blend(fr,f2,ca)
    fr=fr.convert('RGBA'); d=ImageDraw.Draw(fr,'RGBA')
    for e in EL: draw_el(fr,d,v,e,t)
    if captions: draw_cap(fr,t)
    return fr.convert('RGB')
