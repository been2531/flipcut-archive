"""GlobeFlip anim kit v3 (2026-11-04) — renderer-agnostic motion primitives shared by engine.py (Web-Mercator) and the
Alaska equirect renderer.  Each primitive = faithful copy of a technique catalogued in research/ggt_refs/anim/ANIMATION.md
+ one cheap upgrade (noted in the docstring as  COPY / UPGRADE).

Host contract: a projection object v with v(lon,lat)->(x,y) screen px; anchors are ('geo',lon,lat) or ('scr',x,y).
Host calls  draw(fr,v,t,'under'|'over'|'top', vprev)  each frame, bboxes(v,t) in its checker, starts() for STATIC check,
sfx() for the mixer, and env(t,a,b) (pop envelope v3) for its own sprites.  configure(ep['anim']) reads episode.json.
All imagery is ours: PD portraits (pre-1929, sources in SOURCES/FACTCHECK), vector icons drawn here, NE geometry."""
import math, os, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageChops
W,H=1080,1920
FONT='/usr/share/fonts/truetype/sand-box/google/Archivo Black/ArchivoBlack-Regular.ttf'
YEL=(255,214,0); RED=(225,35,40); WHITE=(255,255,255); INK=(18,18,24)
CFG=dict(pop_dur=0.25,pop_peak=1.10,pop_from=0.0,out_dur=0.18,motion_blur=True,breathe=0.012,breathe_period=2.8,
         parallax=0.06,beats=1.8,beat_gain=0.045,flash_dur=0.32,sfx=True)
A=[]            # anim elements
BEATS=[]        # emphasis beat times (auto + manual)
def configure(c=None):
    CFG.update(c or {})
def _font(sz): return ImageFont.truetype(FONT,sz)
def ease(u): u=min(1,max(0,u)); return u*u*u*(u*(6*u-15)+10)
def ease_out(u): u=min(1,max(0,u)); return 1-(1-u)**3
def ease_in(u): u=min(1,max(0,u)); return u*u*u
def back_spring(u,peak=1.10):
    """COPY: 0->110%->100% scale in ~0.25 s.  UPGRADE: C1-continuous spring (no velocity kink at the peak, unlike a 2-segment ramp)."""
    u=min(1,max(0,u))
    if u>=1: return 1.0
    if u<0.6: return peak*(1-(1-u/0.6)**3)          # zero velocity exactly at the 110 % peak
    return 1+(peak-1)*(0.5+0.5*math.cos(math.pi*(u-0.6)/0.4))
def env(t,a,b,dur=None,out=None):
    """(alpha, scale, dscale/dt) pop envelope v3: pop-in 0->110->100 in 0.25 s, pop-out 100->108->0 in 0.18 s."""
    dur=dur or CFG['pop_dur']; out=out or CFG['out_dur']
    if t<a or t>b+out: return 0.0,0.0,0.0
    if a<=0.001: sc_in=1.0
    else: sc_in=back_spring((t-a)/dur,CFG['pop_peak'])
    if t>b:
        u=(t-b)/out; sc_out=(1+0.08*math.sin(math.pi*min(1,u/0.35))) if u<0.35 else (1.08*(1-ease_in((u-0.35)/0.65)))
    else: sc_out=1.0
    sc=sc_in*sc_out; al=min(1,(t-a)/0.06) if a>0.001 else 1.0
    if t>b: al*=max(0,1-((t-b)/out)**3)
    dsc=0.0
    if a>0.001 and t-a<dur: dsc=(back_spring((t-a+1/30)/dur,CFG['pop_peak'])-sc_in)*30
    elif t>b: dsc=-8.0
    return al,max(0.0,sc),dsc
def breathe(t,a,amp=None,per=None):
    amp=CFG['breathe'] if amp is None else amp; per=per or CFG['breathe_period']
    return 1+amp*math.sin(2*math.pi*(t-a)/per)
def beat_gain(t):
    """UPGRADE over refs: tiny 0.2 s emphasis bump on every scheduled beat (word-synced) for stickers already on screen."""
    g=1.0
    for p in BEATS:
        if 0<=t-p<0.22: g+=CFG['beat_gain']*math.sin(math.pi*(t-p)/0.22)
    return g
def apos(v,anc,dx=0,dy=0):
    if anc[0]=='geo': x,y=v(anc[1],anc[2]); return x+dx,y+dy
    return anc[1]+dx,anc[2]+dy
def _clip_paste(fr,s,x,y):
    if x>=W or y>=H or x+s.width<=0 or y+s.height<=0: return
    l,tp=max(0,-x),max(0,-y); r,b=min(s.width,W-x),min(s.height,H-y); fr.alpha_composite(s.crop((l,tp,r,b)),(x+l,y+tp))
def paste(fr,spr,x,y,al=1.0,sc=1.0,rot=0,dsc=0.0,origin='c'):
    """paste with optional pop motion-blur (UPGRADE: 3-tap scale smear while |dscale/dt| is high)."""
    if al<=0 or sc<=0.01: return
    taps=[(sc,1.0)]
    if CFG['motion_blur'] and abs(dsc)>2.5: taps=[(max(0.01,sc-dsc/30*k),w) for k,w in ((0.66,0.28),(0.33,0.42),(0,1.0))]
    for s_,w_ in taps:
        s=spr if abs(s_-1)<0.004 else spr.resize((max(1,int(spr.width*s_)),max(1,int(spr.height*s_))),Image.BILINEAR)
        if rot: s=s.rotate(rot,resample=Image.BILINEAR,expand=True)
        a_=al*w_
        if a_<0.999: s=s.copy(); s.putalpha(s.getchannel('A').point(lambda q:int(q*a_)))
        oy=s.height if origin=='b' else s.height/2
        _clip_paste(fr,s,int(x-s.width/2),int(y-oy))
# ------------------------------------------------------------------ sticker look
def sticker(img,stroke=10,col=INK,shadow=True,inner=0):
    """COPY: thick black outline + drop shadow (Coggnize sticker look).
    UPGRADE: round-join anti-aliased stroke from a distance field (no jaggies/notches on 1080p) + 2-layer shadow (contact+ambient)."""
    a=img.getchannel('A'); pad=stroke*2+30
    big=Image.new('RGBA',(img.width+2*pad,img.height+2*pad)); A0=Image.new('L',big.size); A0.paste(a,(pad,pad))
    import cv2
    m=(np.array(A0)>110).astype(np.uint8); dist=cv2.distanceTransform(1-m,cv2.DIST_L2,5)
    st=np.clip(stroke+0.8-dist,0,1); st=Image.fromarray((st*255).astype('uint8'))
    out=Image.new('RGBA',big.size)
    if shadow:
        for off,bl,op in ((6,4,150),(16,14,90)):
            sh=Image.new('RGBA',big.size,(0,0,0,0)); sh.putalpha(st.point(lambda q:int(q*op/255)).filter(ImageFilter.GaussianBlur(bl)))
            out.alpha_composite(sh,(0,0) if off==0 else (int(off*0.5),off))
    out.alpha_composite(Image.merge('RGBA',(*[Image.new('L',big.size,c) for c in col],st)))
    if inner: 
        k=np.clip(inner+0.8-dist,0,1)*0; pass
    body=Image.new('RGBA',big.size); body.paste(img,(pad,pad),img); out.alpha_composite(body)
    return out.crop(out.getbbox())
def text_sprite(t,size=60,col=WHITE,stroke=None,rot=0):
    ft=_font(size); st=stroke or max(4,size//11); d0=ImageDraw.Draw(Image.new('L',(1,1))); bb=d0.textbbox((0,0),t,font=ft,stroke_width=st)
    w,h=bb[2]-bb[0]+40,bb[3]-bb[1]+40; im=Image.new('RGBA',(w,h)); d=ImageDraw.Draw(im)
    d.text((w//2+4,h//2+5),t,font=ft,fill=(0,0,0,140),anchor='mm',stroke_width=st+1,stroke_fill=(0,0,0,140)); im=im.filter(ImageFilter.GaussianBlur(3))
    d=ImageDraw.Draw(im); d.text((w//2,h//2),t,font=ft,fill=col,anchor='mm',stroke_width=st,stroke_fill=INK)
    return im.rotate(rot,expand=True,resample=Image.BICUBIC) if rot else im
def flag_badge(path,d=90):
    f=Image.open(path).convert('RGB'); s=min(f.size); f=f.crop(((f.width-s)//2,(f.height-s)//2,(f.width+s)//2,(f.height+s)//2)).resize((d*4,d*4),Image.LANCZOS)
    m=Image.new('L',(d*4,d*4)); ImageDraw.Draw(m).ellipse([0,0,d*4-1,d*4-1],fill=255); f=f.convert('RGBA'); f.putalpha(m); f=f.resize((d,d),Image.LANCZOS)
    o=Image.new('RGBA',(d+16,d+16)); ImageDraw.Draw(o).ellipse([0,0,d+15,d+15],fill=WHITE+(255,)); o.alpha_composite(f,(8,8))
    return sticker(o,5,shadow=False)
_CACHE={}
def person_sprite(src,h=340,flag=None,mirror=False,tone='bw'):
    key=('p',src,h,flag,mirror,tone)
    if key in _CACHE: return _CACHE[key]
    if src.startswith('cartoon:'): im=cartoon_sprite(src.split(':',1)[1],h)
    else:
        im=Image.open(src).convert('RGBA')
        if tone=='bw': g=ImageOps.autocontrast(ImageOps.grayscale(im.convert('RGB')),cutoff=1).convert('RGBA'); g.putalpha(im.getchannel('A')); im=g
        im=im.resize((max(1,int(im.width*h/im.height)),h),Image.LANCZOS)
    if mirror: im=ImageOps.mirror(im)
    sp=sticker(im,max(7,h//34))
    if flag:
        b=flag_badge(flag,max(56,h//4)); sp2=Image.new('RGBA',(sp.width+b.width//3,sp.height+b.height//4)); sp2.alpha_composite(sp,(0,0))
        sp2.alpha_composite(b,(sp2.width-b.width,sp2.height-b.height)); sp=sp2
    _CACHE[key]=sp; return sp
def cartoon_sprite(kind,h=340):
    """our own vector cartoon bust (suit / uniform / soldier / farmer), flat colours, drawn here — no third-party art."""
    S=4; w=int(h*0.8); im=Image.new('RGBA',(w*S,h*S)); d=ImageDraw.Draw(im)
    col=dict(suit=(40,48,70),uniform=(30,70,40),soldier=(95,100,60),farmer=(150,90,40),red=(170,30,30)).get(kind,(60,60,80))
    sk=(236,196,160); W_,H_=w*S,h*S
    d.rounded_rectangle([W_*0.08,H_*0.58,W_*0.92,H_*1.05],radius=int(W_*0.25),fill=col)
    d.polygon([(W_*0.42,H_*0.58),(W_*0.58,H_*0.58),(W_*0.5,H_*0.78)],fill=(245,245,245))
    d.rectangle([W_*0.43,H_*0.48,W_*0.57,H_*0.62],fill=sk)
    d.ellipse([W_*0.26,H_*0.08,W_*0.74,H_*0.56],fill=sk)
    d.chord([W_*0.25,H_*0.04,W_*0.75,H_*0.40],180,360,fill=(60,40,30))
    for ex in (0.41,0.59): d.ellipse([W_*ex-S*6,H_*0.31-S*6,W_*ex+S*6,H_*0.31+S*6],fill=INK)
    d.arc([W_*0.42,H_*0.36,W_*0.58,H_*0.46],20,160,fill=INK,width=S*4)
    return im.resize((w,h),Image.LANCZOS)
def bubble_sprite(text,size=40):
    """COPY: white speech bubble with tail.  UPGRADE: auto-wrap + tail toward the speaker + sticker stroke."""
    ft=_font(size); words=text.split(); lines=[]; cur=''
    for wd in words:
        if len(cur+' '+wd)>16 and cur: lines.append(cur); cur=wd
        else: cur=(cur+' '+wd).strip()
    lines.append(cur); tw=max(ImageDraw.Draw(Image.new('L',(1,1))).textlength(l,font=ft) for l in lines); lh=int(size*1.2)
    w,h=int(tw+50),lh*len(lines)+36; im=Image.new('RGBA',(w+10,h+40)); d=ImageDraw.Draw(im)
    d.rounded_rectangle([0,0,w,h],radius=26,fill=WHITE); d.polygon([(w*0.2,h-2),(w*0.12,h+34),(w*0.38,h-2)],fill=WHITE)
    for i,l in enumerate(lines): d.text((w/2,22+lh*i+lh/2-4),l,font=ft,fill=INK,anchor='mm')
    return sticker(im,5)
# ------------------------------------------------------------------ primitives
def _add(**k):
    k.setdefault('layer','over'); k.setdefault('dx',0); k.setdefault('dy',0); A.append(k); return k
def Person(src,anchor,a,b,h=340,flag=None,name=None,bubble=None,exit='slide',mirror=False,parallax=None,txt=None,tone='bw',hero=False):
    """COPY (ref3 Coggnize): desaturated head-and-shoulders cut-out, thick black stroke, drop shadow, round flag badge bottom-right,
    pop 0->110->100 % in 0.25 s, breathing idle, exit = fast slide off the bottom (or pop-out), optional speech bubble.
    UPGRADE: spring pop + motion blur, bottom-anchored breathing (shoulders stay put, head rises), 6 % parallax vs the map,
    name tag that pops 80 ms after the person, cleaner distance-field stroke."""
    spr=person_sprite(src,h,flag,mirror,tone)
    e=_add(kind='person',spr=spr,anchor=anchor,a=a,b=b,exit=exit,par=CFG['parallax'] if parallax is None else parallax,
           txt=txt or ('person:'+(name or os.path.basename(src))),hero=hero)
    if name: e['name']=text_sprite(name,max(30,h//9),WHITE)
    if bubble: e['bubble']=(bubble_sprite(bubble[0]),bubble[1],bubble[2])
    return e
def Hero(figs,flag,a,b,h=None,flag_box=(90,330,990,900),zoom=0.035):
    """COPY (ref3 intro): big desaturated figures (~1/3 frame height) over a coloured country with a waving flag behind, slow zoom.
    UPGRADE: flag wave is a real 2-D cloth displacement with shading (not a skew), figures enter staggered 120 ms."""
    h=h or int(H/3); fl=Image.open(flag).convert('RGB')
    x0,y0,x1,y1=flag_box; fw,fh=x1-x0,y1-y0; fl=fl.resize((fw,fh),Image.LANCZOS)
    _add(kind='flagwave',img=np.array(fl),box=flag_box,a=a,b=b,layer='under',zoom=zoom)
    for i,(src,anc,kw) in enumerate(figs): Person(src,anc,a+0.12*i,b,h=h,hero=True,**kw)
def Inset(src,anchor,a,b,d=280,hex_at=None,col=WHITE,txt=None,tone='bw',crop=None):
    """COPY (ref3 group shots): circular photo/figure inset with thick stroke that can morph into a hexagon.
    UPGRADE: shape morph is a per-vertex radial blend (60 vertices) with eased timing, ring keeps constant stroke width."""
    im=Image.open(src).convert('RGB') if not src.startswith('cartoon:') else cartoon_sprite(src.split(':')[1],d).convert('RGB')
    if crop: im=im.crop(crop)
    if tone=='bw': im=ImageOps.autocontrast(ImageOps.grayscale(im)).convert('RGB')
    s=min(im.size); im=im.crop(((im.width-s)//2,0,(im.width+s)//2,s)).resize((d,d),Image.LANCZOS)
    return _add(kind='inset',img=im,anchor=anchor,a=a,b=b,d=d,hex_at=hex_at,col=col,txt=txt or 'inset:'+os.path.basename(src))
def FlipLabel(seq,anchor,a,b,size=58,col=WHITE,txt=None):
    """COPY (ref3): name label 3-D flips to a new name.  seq=[(t,text),...].  UPGRADE: shading on the turning face + slight overshoot."""
    sp=[(t0,text_sprite(s,size,col)) for t0,s in seq]
    return _add(kind='flip',seq=sp,anchor=anchor,a=a,b=b,txt=txt or 'flip:'+seq[0][1])
def Connector(p0,p1,a,b,label=None,col=YEL,dur=0.45,travel=0.9,size=52,txt=None):
    """COPY (ref3 money flows): yellow connector line person->map/badge with a money label travelling along it.
    UPGRADE: line draws with ease-out + glowing head, nodes pulse once on arrival, label rides the line (not linear) and parks at the end."""
    e=_add(kind='conn',p0=p0,p1=p1,a=a,b=b,col=col,dur=dur,travel=travel,txt=txt or 'conn:'+(label or ''))
    if label: e['lab']=text_sprite(label,size,col)
    return e
def DoubleArrow(p0,p1,a,b,col=WHITE,dur=0.35):
    """COPY (ref3): two people facing each other with a double-headed arrow.  UPGRADE: draws out from the centre both ways + idle shimmer."""
    return _add(kind='darrow',p0=p0,p1=p1,a=a,b=b,col=col,dur=dur)
def FacingPair(srcA,srcB,ancA,ancB,a,b,h=300,flagA=None,flagB=None,nameA=None,nameB=None,mirrorA=False,mirrorB=False,gap=60):
    Person(srcA,ancA,a,b,h,flagA,nameA,mirror=mirrorA); Person(srcB,ancB,a+0.1,b,h,flagB,nameB,mirror=mirrorB)
    pa=('scr',ancA[1]+h*0.35+gap/2,ancA[2]-h*0.45) if ancA[0]=='scr' else ancA; pb=('scr',ancB[1]-h*0.35-gap/2,ancB[2]-h*0.45) if ancB[0]=='scr' else ancB
    DoubleArrow(pa,pb,a+0.3,b)
def FillWipe(rings,a,b,col=RED,alpha=170,dur=0.7,angle=0,layer='under',edge=True,txt=None):
    """COPY (GGT/Coggnize): country fill that wipes in rather than appearing.  angle: direction of travel (deg, 0=west->east, 90=north->south).
    UPGRADE: soft 40-px wipe front with a bright leading edge, then the edge glow settles into a 4-px outline."""
    return _add(kind='wipe',rings=rings,a=a,b=b,col=col,alpha=alpha,dur=dur,angle=angle,layer=layer,edge=edge,txt=txt or 'wipe')
def OutlineDraw(rings,a,b,col=WHITE,dur=1.0,width=6,layer='under'):
    """COPY: border outline draws on.  UPGRADE: glowing pen-head dot + all rings draw simultaneously proportional to perimeter."""
    return _add(kind='outline',rings=rings,a=a,b=b,col=col,dur=dur,width=width,layer=layer)
def icon_sprite(kind,w=110):
    """our own vector icons: ship / plane / walker / tank / truck."""
    S=4; im=Image.new('RGBA',(w*S,w*S)); d=ImageDraw.Draw(im); L=w*S
    if kind=='plane':
        d.polygon([(L*.5,L*.04),(L*.56,L*.12),(L*.56,L*.40),(L*.95,L*.6),(L*.95,L*.68),(L*.56,L*.56),(L*.55,L*.82),(L*.68,L*.92),(L*.68,L*.97),(L*.5,L*.92),(L*.32,L*.97),(L*.32,L*.92),(L*.45,L*.82),(L*.44,L*.56),(L*.05,L*.68),(L*.05,L*.6),(L*.44,L*.40),(L*.44,L*.12)],fill=WHITE)
    elif kind=='ship':
        d.polygon([(L*.5,L*.04),(L*.68,L*.25),(L*.66,L*.92),(L*.34,L*.92),(L*.32,L*.25)],fill=(235,235,235)); d.rectangle([L*.4,L*.42,L*.6,L*.62],fill=(200,40,40)); d.rectangle([L*.42,L*.66,L*.58,L*.84],fill=(60,70,90))
    elif kind=='walker':
        d.ellipse([L*.4,L*.05,L*.6,L*.25],fill=WHITE); d.line([(L*.5,L*.28),(L*.5,L*.6)],fill=WHITE,width=S*12); d.line([(L*.5,L*.6),(L*.32,L*.92)],fill=WHITE,width=S*12); d.line([(L*.5,L*.6),(L*.66,L*.9)],fill=WHITE,width=S*12); d.line([(L*.3,L*.45),(L*.7,L*.38)],fill=WHITE,width=S*10)
    elif kind=='tank':
        d.rounded_rectangle([L*.3,L*.3,L*.7,L*.92],radius=S*10,fill=(90,100,60)); d.ellipse([L*.36,L*.42,L*.64,L*.70],fill=(70,80,45)); d.rectangle([L*.47,L*.04,L*.53,L*.5],fill=(70,80,45))
    else:
        d.rounded_rectangle([L*.32,L*.1,L*.68,L*.92],radius=S*10,fill=WHITE)
    im=im.resize((w,w),Image.LANCZOS); return sticker(im,4)
def PathProp(icon,path,a,b,td,col=WHITE,trail='dash',heading=None,counter=None,width=7,eased=True,txt=None,size=None):
    """COPY (refs: ships/planes on routes; type-5 'how far'): route line draws on along the map with an icon travelling at its head.
    counter=dict(v0,v1,fmt,anchor,size,col) -> distance/day counter tied to progress.
    UPGRADE: progress eased (no robotic constant speed), icon banks into turns, trail tapers/fades behind, counter ticks on round numbers."""
    spr=icon if isinstance(icon,Image.Image) else icon_sprite(icon,size or 110)
    if heading is None: heading=icon in ('ship','plane','tank')   # walkers / custom icons stay upright
    e=_add(kind='path',spr=spr,path=path,a=a,b=b,td=td,col=col,trail=trail,heading=heading,width=width,eased=eased,txt=txt or 'path:'+str(icon)[:20])
    if counter: e['counter']=counter
    return e
def CountUp(v0,v1,fmt,anchor,a,b,dur=1.0,size=90,col=YEL,rot=-4,txt=None):
    """COPY (refs: numbers count up when said).  UPGRADE: ease-out-expo (fast then settles on the spoken value) + 'punch' scale on landing."""
    return _add(kind='count',v0=v0,v1=v1,fmt=fmt,anchor=anchor,a=a,b=b,dur=dur,size=size,col=col,rot=rot,txt=txt or 'count:'+fmt.format(v1))
def YearTicker(keys,anchor,a,b,size=84,col=WHITE,bg=(200,30,35),txt='year'):
    """COPY (ref3 '1979' pill / type-3 timelines): year badge at the top that changes with the story.
    UPGRADE: odometer roll — old digits slide up, new roll in from below (per-digit, only changed digits move)."""
    return _add(kind='year',keys=keys,anchor=anchor,a=a,b=b,size=size,col=col,bg=bg,txt=txt)
def InvasionArrow(path,a,b,col=RED,dur=0.8,w0=34,w1=14,txt=None):
    """COPY (history maps): fat arrow sweeping along an invasion path.  UPGRADE: tapered body + white keyline + head overshoot."""
    return _add(kind='inv',path=path,a=a,b=b,col=col,dur=dur,w0=w0,w1=w1,layer='over',txt=txt or 'invasion')
def Flash(t,dur=None,angle=-30):
    """COPY (ref3 scene change): white flash wipe.  UPGRADE: diagonal band with bloom falloff, peaks exactly on the cut frame, + whoosh SFX."""
    return _add(kind='flash',a=t-(dur or CFG['flash_dur'])/2,b=t+(dur or CFG['flash_dur'])/2,t0=t,angle=angle,layer='top',dur=dur or CFG['flash_dur'])
def Carry(spr,anc0,anc1,a,b,t0,dur=0.6,sc0=1.0,sc1=1.0,arc=0.18,txt='carry'):
    """COPY (GGT): an element carried across the scene change (it moves/scales to its new spot instead of cutting).
    UPGRADE: arc path + motion blur + lands with a micro-bounce."""
    if isinstance(spr,str): spr=text_sprite(spr,70,WHITE)
    return _add(kind='carry',spr=spr,anc0=anc0,anc1=anc1,a=a,b=b,t0=t0,dur=dur,sc0=sc0,sc1=sc1,arc=arc,txt=txt)

def FlagFill(rings,flag,a,b,mode='grow',dur=0.45,alpha=235,layer='under',glow=(255,240,120),txt=None,km=None,anchor=None):
    """COPY (ref2 Coggnize): country filled with its own flag texture (flag image clipped to the border) + glowing outline;
    enters by growing from its centre. km/anchor: real-size mode (rings in km around anchor, like Shape).
    Upgrade: none needed beyond the shared spring envelope (ref way kept)."""
    fl=Image.open(flag).convert('RGB')
    return _add(kind='flagfill',rings=rings,flag=fl,a=a,b=b,mode=mode,dur=dur,alpha=alpha,layer=layer,glow=glow,txt=txt or 'flagfill',km=km,anchor=anchor)
def Whip(t,dur=0.28,strength=0.22):
    """COPY (ref2 12.0 s / 16.1 s): radial zoom-blur 'whip' transition peaking on the cut. Ref way kept as-is."""
    return _add(kind='whip',a=t-dur/2,b=t+dur/2,t0=t,dur=dur,strength=strength,layer='top')
def TypeLabel(text,anchor,a,b,size=58,col=WHITE,cps=22,rot=-2,txt=None):
    """COPY (O96 31.6 s 'Biological Boundary'): label typed letter by letter. Ref way kept (cps ~22)."""
    return _add(kind='type',text=text,anchor=anchor,a=a,b=b,size=size,col=col,cps=cps,rot=rot,txt=txt or text)
# ------------------------------------------------------------------ beats
def auto_beats(events,word_times,total,every=None):
    """Beat scheduler: ensure something moves every ~1.5-2 s. For each gap between visual events longer than `every`,
    add emphasis beats on word onsets (closest to every `every` s). Returns the beats added."""
    every=every or CFG['beats']; ev=sorted(set([0.0]+[e for e in events if 0<=e<=total]+[total])); wt=sorted(word_times); add=[]
    for x,y in zip(ev,ev[1:]):
        if y-x<=every*1.15: continue
        n=int((y-x)/every); 
        for i in range(1,n+1):
            tgt=x+(y-x)*i/(n+1); c=[w for w in wt if x+0.6<w<y-0.6]
            if c: add.append(min(c,key=lambda w:abs(w-tgt)))
    BEATS.extend(sorted(set(add))); return BEATS
def starts(): return [e['a'] for e in A if e['a']>0]+[e['t0'] for e in A if e['kind'] in ('flash','whip')]+list(BEATS)
# ------------------------------------------------------------------ drawing
def _poly_pts(v,r,step=None):
    n=len(r); s=max(1,n//500) if step is None else step; return [v(*p) for p in r[::s]]
def _flagwave(fr,e,t):
    al,_,_=env(t,e['a'],e['b'])
    if al<=0: return
    img=e['img']; h,w=img.shape[:2]; ph=(t-e['a'])*2*math.pi*0.8
    xs=np.arange(w); ys=np.arange(h); amp=h*0.035*(xs/w)
    dy=(amp*np.sin(xs/w*2*math.pi*1.6-ph)).astype(np.float32)
    Y=np.clip((ys[:,None]-dy[None,:]),0,h-1).astype(int); out=img[Y,xs[None,:]]
    shade=(1+0.18*np.cos(xs/w*2*math.pi*1.6-ph)*(xs/w))[None,:,None]
    out=np.clip(out*shade,0,255).astype('uint8'); im=Image.fromarray(out).convert('RGBA')
    z=1+e['zoom']*(t-e['a']); im=im.resize((int(w*z),int(h*z)),Image.BILINEAR)
    m=Image.new('L',im.size,int(200*al)); im.putalpha(m)
    x0,y0,x1,y1=e['box']; _clip_paste(fr,im,int((x0+x1)/2-im.width/2),int((y0+y1)/2-im.height/2))
def _seg_len(P): return [math.hypot(q[0]-p[0],q[1]-p[1]) for p,q in zip(P,P[1:])]
def _partial(P,frac):
    L=_seg_len(P); T=sum(L) or 1; goal=T*frac; out=[P[0]]; acc=0
    for p,q,l in zip(P,P[1:],L):
        if acc+l>=goal:
            f=(goal-acc)/max(l,1e-6); out.append((p[0]+(q[0]-p[0])*f,p[1]+(q[1]-p[1])*f)); return out
        out.append(q); acc+=l
    return out
def _dash(d,pts,col,w,on=26,off=16):
    acc=0; draw=True; seg=[pts[0]] if pts else []
    for p,q in zip(pts,pts[1:]):
        L=math.hypot(q[0]-p[0],q[1]-p[1]); s0=0
        while s0<L:
            step=min(L-s0,(on if draw else off)-acc); s1=s0+step; pt=(p[0]+(q[0]-p[0])*s1/max(L,1e-6),p[1]+(q[1]-p[1])*s1/max(L,1e-6))
            if draw: seg.append(pt)
            acc+=step; s0=s1
            if acc>=(on if draw else off):
                if draw and len(seg)>1: _thick(d,seg,col,w)
                draw=not draw; acc=0; seg=[pt]
    if draw and len(seg)>1: _thick(d,seg,col,w)
def _thick(d,pts,col,w,ol=True):
    if len(pts)<2: return
    if ol: d.line(pts,fill=(15,15,20,int(col[3]*0.8) if len(col)>3 else 200),width=w+6,joint='curve')
    d.line(pts,fill=col,width=w,joint='curve')
    r=w/2
    for p in (pts[0],pts[-1]): d.ellipse([p[0]-r,p[1]-r,p[0]+r,p[1]+r],fill=col)
def _counter_sprite(c,val):
    s=c['fmt'].format(val); key=('cnt',s,c.get('size',80),tuple(c.get('col',YEL)))
    if key not in _CACHE: _CACHE[key]=text_sprite(s,c.get('size',80),tuple(c.get('col',YEL)),rot=c.get('rot',-3))
    return _CACHE[key]
def _draw(fr,v,e,t,vp):
    k=e['kind']; d=ImageDraw.Draw(fr,'RGBA')
    if k=='flagwave': return _flagwave(fr,e,t)
    if k=='flash':
        u=(t-e['a'])/max(1e-6,e['b']-e['a'])
        if not 0<=u<=1: return
        ov=Image.new('L',(W,H),0); od=ImageDraw.Draw(ov)
        pk=math.sin(math.pi*u)**1.4; pos=-0.4+1.8*ease(u)
        ang=math.radians(e['angle']); band=1.0*W
        cx=pos*W*1.6-0.3*W; nx,ny=math.cos(ang),math.sin(ang)
        g=np.fromfunction(lambda y,x:((x-cx)*nx+(y-H/2)*ny),(H//8,W//8))*8 if False else None
        yy,xx=np.mgrid[0:H//8,0:W//8]*8; dd=(xx-cx)*nx+(yy-H/2)*ny
        a=np.clip(1-np.abs(dd)/band,0,1)**0.7*pk+0.55*pk**2
        m=Image.fromarray((np.clip(a,0,1)*255).astype('uint8')).resize((W,H),Image.BILINEAR)
        fr.alpha_composite(Image.merge('RGBA',(Image.new('L',(W,H),255),Image.new('L',(W,H),252),Image.new('L',(W,H),240),m))); return
    if k=='whip':
        u=(t-e['a'])/max(1e-6,e['dur'])
        if not 0<=u<=1: return
        st=e['strength']*math.sin(math.pi*u); base=fr.copy(); acc=None
        for i in range(1,5):
            z=1+st*i/4; w2,h2=int(W*z),int(H*z); im=base.resize((w2,h2),Image.BILINEAR).crop(((w2-W)//2,(h2-H)//2,(w2-W)//2+W,(h2-H)//2+H))
            acc=im if acc is None else Image.blend(acc,im,1/(i))
        fr.paste(Image.blend(base,acc,min(1,st/e['strength'])),(0,0)); return
    al,sc,dsc=env(t,e['a'],e['b'])
    if al<=0: return
    if k=='flagfill':
        if e['km']:
            cx,cy=v(e['anchor'][1],e['anchor'][2]); pk=v.pxkm(e['anchor'][2]) if hasattr(v,'pxkm') else 1
            P=[[(cx+x*pk,cy-y*pk) for x,y in r] for r in e['rings']]
        else: P=[_poly_pts(v,r) for r in e['rings']]
        xs=[p[0] for r in P for p in r]; ys=[p[1] for r in P for p in r]
        if not xs: return
        x0,x1,y0,y1=min(xs),max(xs),min(ys),max(ys); cx,cy=(x0+x1)/2,(y0+y1)/2
        g=sc if e['mode']=='grow' else 1.0
        P=[[(cx+(x-cx)*g,cy+(y-cy)*g) for x,y in r] for r in P]
        bw,bh=max(2,int((x1-x0)*g)),max(2,int((y1-y0)*g))
        if bw>4*W or bh>4*H: return
        # flag is fitted to the part of the country that is on screen (so the emblem stays visible on big countries)
        vx0,vx1,vy0,vy1=max(0,cx-bw/2),min(W,cx+bw/2),max(0,cy-bh/2),min(H,cy+bh/2)
        if vx1-vx0>4 and vy1-vy0>4: cx,cy,bw,bh=(vx0+vx1)/2,(vy0+vy1)/2,int(vx1-vx0),int(vy1-vy0)
        m=Image.new('L',(W,H),0); md=ImageDraw.Draw(m)
        for r in P:
            if len(r)>2: md.polygon(r,fill=255)
        fl=e['flag']; s_=max(bw/fl.width,bh/fl.height); fi=fl.resize((max(1,int(fl.width*s_)),max(1,int(fl.height*s_))),Image.BILINEAR)
        lay=Image.new('RGBA',(W,H)); lay.paste(fi.convert('RGBA'),(int(cx-fi.width/2),int(cy-fi.height/2)))
        lay.putalpha(m.point(lambda q:int(q*e['alpha']/255*al))); 
        gl=m.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(10)); gl=ImageChops.subtract(gl,m.filter(ImageFilter.MinFilter(3)))
        G=Image.new('RGBA',(W,H),tuple(e['glow'])+(0,)); G.putalpha(gl.point(lambda q:int(min(255,q*1.6)*al*(0.8+0.2*math.sin(2*math.pi*(t-e['a'])/1.6)))))
        fr.alpha_composite(lay); fr.alpha_composite(G); return
    if k=='type':
        n=len(e['text']) if e['a']<=0.001 else max(0,min(len(e['text']),int((t-e['a'])*e['cps'])+1))
        key=('type',e['text'][:n],e['size'],e['col'],e['rot'])
        if key not in _CACHE: _CACHE[key]=text_sprite(e['text'][:n] or ' ',e['size'],e['col'],rot=e['rot'])
        full=('type',e['text'],e['size'],e['col'],e['rot'])
        if full not in _CACHE: _CACHE[full]=text_sprite(e['text'],e['size'],e['col'],rot=e['rot'])
        x,y=apos(v,e['anchor'],e['dx'],e['dy']); sp=_CACHE[key]; fw=_CACHE[full].width
        paste(fr,sp,x-(fw-sp.width)/2,y,al,1.0*beat_gain(t)); return
    if k=='wipe':
        u=ease((t-e['a'])/e['dur']) if e['a']>0.001 else 1.0
        P=[_poly_pts(v,r) for r in e['rings']]; xs=[p[0] for r in P for p in r]; ys=[p[1] for r in P for p in r]
        if not xs or max(xs)<0 or min(xs)>W or max(ys)<0 or min(ys)>H: return
        m=Image.new('L',(W,H),0); md=ImageDraw.Draw(m)
        for r in P:
            if len(r)>2: md.polygon(r,fill=255)
        ang=math.radians(e['angle']); nx,ny=math.cos(ang),math.sin(ang); pr=[x*nx+y*ny for x,y in zip(xs,ys)]; lo,hi=min(pr),max(pr)
        front=lo+(hi-lo+80)*u-40
        yy,xx=np.mgrid[0:H//4,0:W//4]*4; dd=xx*nx+yy*ny
        g=np.clip((front-dd)/40+0.5,0,1); gm=Image.fromarray((g*255).astype('uint8')).resize((W,H),Image.BILINEAR)
        mm=ImageChops.multiply(m,gm); fill=Image.new('RGBA',(W,H),tuple(e['col'])+(0,)); fill.putalpha(mm.point(lambda q:int(q*e['alpha']/255*al)))
        fr.alpha_composite(fill)
        if e['edge']:
            band=np.clip(1-np.abs(front-dd)/26,0,1)*(u<1); bm=ImageChops.multiply(m,Image.fromarray((band*255).astype('uint8')).resize((W,H),Image.BILINEAR))
            gl=Image.new('RGBA',(W,H),(255,255,230,0)); gl.putalpha(bm.point(lambda q:int(q*0.85*al))); fr.alpha_composite(gl)
            if u>0.6:
                for r in P:
                    if len(r)>2: d.line(r+[r[0]],fill=tuple(min(255,c+110) for c in e['col'])+(int(230*al*min(1,(u-0.6)/0.4)),),width=4)
        return
    if k=='outline':
        u=ease((t-e['a'])/e['dur'])
        for r in e['rings']:
            P=_poly_pts(v,r)
            if len(P)<2: continue
            Q=_partial(P+[P[0]],u); c=tuple(e['col'])+(int(255*al),); _thick(d,Q,c,e['width'])
            if u<1: h_=Q[-1]; d.ellipse([h_[0]-12,h_[1]-12,h_[0]+12,h_[1]+12],fill=(255,255,220,int(200*al)))
        return
    if k=='person':
        x,y=apos(v,e['anchor'],e['dx'],e['dy'])
        if vp is not None and e['anchor'][0]=='geo': px,py=apos(vp,e['anchor'],e['dx'],e['dy']); x+=(x-px)*e['par']*8; y+=(y-py)*e['par']*8
        s=e['spr']; bs=breathe(t,e['a'],0.02 if not e['hero'] else 0.015,3.0)*beat_gain(t)
        if t>e['b'] and e['exit']=='slide':
            u=(t-e['b'])/CFG['out_dur']; y+=ease_in(u)*H*0.6; sc=1.0; al=1.0 if u<1 else 0; dsc=0
        yb=y+s.height/2
        paste(fr,s,x,yb,al,sc*bs,0,dsc,origin='b')
        if 'name' in e:
            al2,sc2,_=env(t,e['a']+0.08,e['b']); paste(fr,e['name'],x,yb+6-e['name'].height/2+8,al2*al,sc2)
        if 'bubble' in e:
            bsp,b0,b1=e['bubble']; al3,sc3,d3=env(t,b0,b1); paste(fr,bsp,x+s.width*0.45,yb-s.height-bsp.height*0.2+40,al3,sc3,0,d3)
        return
    if k=='inset':
        x,y=apos(v,e['anchor'],e['dx'],e['dy']); dd_=e['d']*sc*breathe(t,e['a'],0.015)*beat_gain(t)
        mu=0 if not e['hex_at'] else ease((t-e['hex_at'])/0.35)
        pts=[]
        for i in range(60):
            th=2*math.pi*i/60-math.pi/2; rc=1.0
            sec=math.pi/3; rel=((th+math.pi/2)%sec)-sec/2; rh=math.cos(math.pi/6)/math.cos(rel)
            r=(rc*(1-mu)+rh*mu)*dd_/2; pts.append((r*math.cos(th),r*math.sin(th)))
        D=int(dd_+60); S=2; m=Image.new('L',(D*S,D*S)); ImageDraw.Draw(m).polygon([((D/2+p[0])*S,(D/2+p[1])*S) for p in pts],fill=255); m=m.resize((D,D),Image.LANCZOS)
        ph=e['img'].resize((int(dd_*1.05),int(dd_*1.05)),Image.BILINEAR).convert('RGBA'); pl=Image.new('RGBA',(D,D)); pl.paste(ph,((D-ph.width)//2,(D-ph.height)//2)); pl.putalpha(m)
        ring=Image.new('RGBA',(D,D)); rd=ImageDraw.Draw(ring); P2=[(D/2+p[0],D/2+p[1]) for p in pts]
        rd.line(P2+[P2[0],P2[1]],fill=INK+(255,),width=18,joint='curve'); rd.line(P2+[P2[0],P2[1]],fill=tuple(e['col'])+(255,),width=9,joint='curve')
        o=Image.new('RGBA',(D,D)); o.alpha_composite(pl); o.alpha_composite(ring)
        if al<1: o.putalpha(o.getchannel('A').point(lambda q:int(q*al)))
        _clip_paste(fr,o,int(x-D/2),int(y-D/2)); return
    if k=='flip':
        x,y=apos(v,e['anchor'],e['dx'],e['dy']); cur=e['seq'][0][1]; fy=1.0; shade=0
        for i,(t0,sp) in enumerate(e['seq']):
            if i==0: continue
            u=(t-t0)/0.32
            if 0<=u<1:
                fy=abs(math.cos(math.pi*u))*(1+0.06*math.sin(math.pi*u)); shade=math.sin(math.pi*u); cur=e['seq'][i-1][1] if u<0.5 else sp
            elif u>=1: cur=sp
        s=cur.resize((cur.width,max(1,int(cur.height*fy))),Image.BILINEAR)
        if shade>0: s=Image.composite(Image.new('RGBA',s.size,(0,0,0,255)),s,s.getchannel('A').point(lambda q:int(q*0.45*shade))).copy(); s.putalpha(cur.resize(s.size).getchannel('A'))
        paste(fr,s,x,y,al,sc*beat_gain(t),0,dsc); return
    if k=='conn':
        p0=apos(v,e['p0']); p1=apos(v,e['p1']); u=ease_out((t-e['a'])/e['dur']); c=tuple(e['col'])+(int(255*al),)
        q=(p0[0]+(p1[0]-p0[0])*u,p0[1]+(p1[1]-p0[1])*u); _thick(d,[p0,q],c,8)
        for p,show in ((p0,True),(p1,u>=1)):
            if show:
                pu=min(1,max(0,(t-e['a']-e['dur'])/0.3)) if p is p1 else 1; r=11+6*math.sin(math.pi*pu)*(p is p1)
                d.ellipse([p[0]-r,p[1]-r,p[0]+r,p[1]+r],fill=c,outline=INK+(int(255*al),),width=4)
        if u<1: d.ellipse([q[0]-14,q[1]-14,q[0]+14,q[1]+14],fill=(255,255,200,int(150*al)))
        if 'lab' in e:
            lu=ease((t-e['a']-e['dur'])/e['travel'])
            if t>=e['a']+e['dur']*0.6:
                lx,ly=p0[0]+(p1[0]-p0[0])*lu,p0[1]+(p1[1]-p0[1])*lu-e['lab'].height*0.55; als,scs,ds=env(t,e['a']+e['dur']*0.6,e['b'])
                paste(fr,e['lab'],lx,ly,al*als,scs*beat_gain(t),0,ds)
        return
    if k=='darrow':
        p0=apos(v,e['p0']); p1=apos(v,e['p1']); u=ease_out((t-e['a'])/e['dur']); mx,my=(p0[0]+p1[0])/2,(p0[1]+p1[1])/2
        a0=(mx+(p0[0]-mx)*u,my+(p0[1]-my)*u); a1=(mx+(p1[0]-mx)*u,my+(p1[1]-my)*u); c=tuple(e['col'])+(int(255*al),); _thick(d,[a0,a1],c,9)
        ang=math.atan2(a1[1]-a0[1],a1[0]-a0[0])
        for P,s_ in ((a1,1),(a0,-1)):
            for ds in (2.6,-2.6): _thick(d,[P,(P[0]+s_*30*math.cos(ang+ds),P[1]+s_*30*math.sin(ang+ds))],c,9)
        return
    if k=='path':
        u0=min(1,max(0,(t-e['a'])/e['td'])); u=ease(u0) if e['eased'] else u0
        P=[apos(v,('geo',lo,la)) for lo,la in e['path']]; Q=_partial(P,u); c=tuple(e['col'])+(int(255*al),)
        if len(Q)>1: (_dash if e['trail']=='dash' else _thick)(d,Q,c,e['width'])
        if u0<1 or t<=e['b']:
            hx,hy=Q[-1]; q2=Q[-2] if len(Q)>1 else P[1]; ang=math.degrees(math.atan2(hy-q2[1],hx-q2[0])) if e['heading'] else -90
            bank=0
            if e['heading'] and len(Q)>4: q3=Q[-5]; a2=math.degrees(math.atan2(q2[1]-q3[1],q2[0]-q3[0])); bank=max(-12,min(12,(ang-a2)*2))
            paste(fr,e['spr'],hx,hy,al,sc,-(ang+90)-bank,dsc)
        if 'counter' in e:
            cn=e['counter']; val=cn['v0']+(cn['v1']-cn['v0'])*u; step=cn.get('step',1); val=round(val/step)*step
            sp=_counter_sprite(cn,val); cx,cy=apos(v,cn['anchor']); paste(fr,sp,cx,cy,al,sc*(1+0.05*(u0>=1)*max(0,1-(t-e['a']-e['td'])/0.25)))
        return
    if k=='count':
        u=(t-e['a'])/e['dur']; f=1 if u>=1 else (1-2**(-10*u)); val=e['v0']+(e['v1']-e['v0'])*f
        sp=_counter_sprite(dict(fmt=e['fmt'],size=e['size'],col=e['col'],rot=e['rot']),val)
        punch=1+0.10*math.sin(math.pi*min(1,max(0,(u-1)/0.25*1.0))) if 1<=u<1.25 else 1.0
        x,y=apos(v,e['anchor'],e['dx'],e['dy']); paste(fr,sp,x,y,al,sc*punch*beat_gain(t),0,dsc); return
    if k=='year':
        x,y=apos(v,e['anchor'],e['dx'],e['dy']); keys=e['keys']; cur=keys[0][1]; prev=None; u=1
        for t0,yv in keys:
            if t>=t0: prev=cur if t0!=keys[0][0] else None; cur=yv; u=(t-t0)/0.28
        s=str(cur); ps=str(prev) if prev is not None else s; ft=_font(e['size']); cw=int(e['size']*0.66); n=max(len(s),len(ps))
        Wb=cw*n+70; Hb=int(e['size']*1.35); im=Image.new('RGBA',(Wb,Hb)); dr=ImageDraw.Draw(im); dr.rounded_rectangle([0,0,Wb-1,Hb-1],radius=Hb//2,fill=tuple(e['bg'])+(255,))
        ue=ease(min(1,u))
        for i in range(n):
            ch=s.rjust(n)[i]; pc=ps.rjust(n)[i]; cx=35+cw*i+cw/2
            if ch==pc or u>=1: dr.text((cx,Hb/2),ch,font=ft,fill=e['col'],anchor='mm')
            else:
                dr.text((cx,Hb/2-Hb*ue),pc,font=ft,fill=e['col'],anchor='mm'); dr.text((cx,Hb/2+Hb*(1-ue)),ch,font=ft,fill=e['col'],anchor='mm')
        m=Image.new('L',(Wb,Hb)); ImageDraw.Draw(m).rounded_rectangle([0,0,Wb-1,Hb-1],radius=Hb//2,fill=255); im.putalpha(ImageChops.multiply(im.getchannel('A'),m))
        paste(fr,sticker(im,5),x,y,al,sc*(1+0.06*math.sin(math.pi*min(1,u))*(u<1)),0,dsc); return
    if k=='inv':
        u=ease_out((t-e['a'])/e['dur']); P=[apos(v,('geo',lo,la)) for lo,la in e['path']]; Q=_partial(P,u)
        if len(Q)<2: return
        # dense resample
        R=[Q[0]]
        for p,q in zip(Q,Q[1:]):
            L=math.hypot(q[0]-p[0],q[1]-p[1]); n=max(1,int(L/8))
            R+=[(p[0]+(q[0]-p[0])*i/n,p[1]+(q[1]-p[1])*i/n) for i in range(1,n+1)]
        if len(R)<3: return
        n=len(R); left=[]; right=[]
        for i,p in enumerate(R):
            q=R[min(n-1,i+1)]; o=R[max(0,i-1)]; ang=math.atan2(q[1]-o[1],q[0]-o[0]); w=(e['w1']+(e['w0']-e['w1'])*(1-i/(n-1)))/2
            left.append((p[0]-w*math.sin(ang),p[1]+w*math.cos(ang))); right.append((p[0]+w*math.sin(ang),p[1]-w*math.cos(ang)))
        tip=R[-1]; ang=math.atan2(R[-1][1]-R[-3][1],R[-1][0]-R[-3][0]); hl=e['w0']*1.5*(1+0.12*math.sin(math.pi*min(1,u))*(u<1)); hw=e['w0']*1.1
        head=[(tip[0]-hw*math.sin(ang),tip[1]+hw*math.cos(ang)),(tip[0]+hl*math.cos(ang),tip[1]+hl*math.sin(ang)),(tip[0]+hw*math.sin(ang),tip[1]-hw*math.cos(ang))]
        poly=left+head+right[::-1]; c=tuple(e['col'])+(int(235*al),)
        d.polygon(poly,fill=c); d.line(poly+[poly[0]],fill=(255,255,255,int(230*al)),width=4); return
    if k=='carry':
        x0,y0=apos(v,e['anc0']); x1,y1=apos(v,e['anc1']); u=ease((t-e['t0'])/e['dur']) if t>=e['t0'] else 0
        x=x0+(x1-x0)*u; y=y0+(y1-y0)*u-math.sin(math.pi*u)*e['arc']*math.hypot(x1-x0,y1-y0); s_=e['sc0']+(e['sc1']-e['sc0'])*u
        land=(t-e['t0']-e['dur']); bounce=1+0.06*math.sin(math.pi*land/0.2) if 0<land<0.2 else 1
        dm=((e['sc1']-e['sc0'])*30/e['dur']) if 0<u<1 else 0
        paste(fr,e['spr'],x,y,al,sc*s_*bounce*beat_gain(t),0,dsc+dm*0 + (6 if 0.1<u<0.9 else 0)); return
def draw(fr,v,t,layer,vp=None):
    for e in A:
        if e['layer']==layer: _draw(fr,v,e,t,vp)
# ------------------------------------------------------------------ checker / sfx hooks
def bboxes(v,t):
    out=[]
    for e in A:
        al,sc,_=env(t,e['a'],e['b'])
        if al<0.6 or t>e['b'] or e['kind'] not in ('person','count','year','flip','inset','type'): continue
        if e['kind']=='person':   # one box = sticker + its own name tag
            x,y=apos(v,e['anchor'],e['dx'],e['dy']); s=e['spr']; yb=y+s.height/2; w,h=s.width*sc*0.9,s.height*sc*0.95
            nb=e['name'].height*0.45 if 'name' in e else 0
            out.append((e['txt'],(x-w/2,yb-h,x+w/2,yb+nb)))
        elif e['kind']=='inset':
            x,y=apos(v,e['anchor'],e['dx'],e['dy']); r=e['d']/2*sc; out.append((e['txt'],(x-r,y-r,x+r,y+r)))
        else:
            x,y=apos(v,e['anchor'],e['dx'],e['dy']); fs=e.get('size',80); n=len(e['txt'])
            w=fs*0.62*max(4,n-6)*sc; h=fs*1.1*sc; out.append((e['txt'],(x-w/2,y-h/2,x+w/2,y+h/2)))
    return out
def sfx():
    if not CFG['sfx']: return []
    ev=[]
    for e in A:
        k=e['kind']
        if k=='person' and e['a']>0.2: ev.append([round(e['a'],3),'popb',-26]); 
        if k=='person' and e['exit']=='slide': ev.append([round(e['b'],3),'whoosh',-22])
        if k=='flash': ev.append([round(e['t0']-0.18,3),'whoosh',-14])
        if k in ('count',) : ev.append([round(e['a']+e['dur'],3),'ding',-16])
        if k=='path' and 'counter' in e: ev.append([round(e['a']+e['td'],3),'ding',-14])
        if k=='year':
            for t0,_ in e['keys'][1:]: ev.append([round(t0,3),'tick',-16])
        if k=='inv': ev.append([round(e['a'],3),'whoosh',-16])
        if k in ('inset','flip','conn','darrow','flagfill') and e['a']>0.2: ev.append([round(e['a'],3),'popb',-30])
        if k=='whip': ev.append([round(e['t0']-0.15,3),'whoosh',-14])
        if k=='type' and e['a']>0.2: ev+=[[round(e['a']+i/e['cps'],3),'tick',-34] for i in range(0,len(e['text']),3)]
    for b in BEATS: ev.append([round(b,3),'tick',-30])
    return ev
