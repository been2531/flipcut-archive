# FlipCut channel branding drafts (banner + avatar + safe-area preview). Own assets only:
# Blue Marble (NASA, PD) globe, EOX s2cloudless world mosaic (CC BY 4.0) background, Natural Earth admin-1 outlines (PD).
import numpy as np, pickle, math
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
E='/workspace/next6/eng_test'; OUT='/workspace/next6/branding'
FRED='/usr/share/fonts/truetype/sand-box/google/Fredoka/Fredoka-VariableFont_wdth,wght.ttf'
ROBO='/usr/share/fonts/truetype/sand-box/google/Roboto/Roboto-VariableFont_wdth,wght.ttf'
OFF=(246,243,236)
def font(p,sz,var):
    f=ImageFont.truetype(p,sz); f.set_variation_by_name(var); return f
MERC=np.asarray(Image.open(f'{E}/maps3/world4.jpg').convert('RGB')).astype(np.float32)  # EOX s2cloudless, web mercator z4
ADM=pickle.load(open(f'{E}/geo_template/data/adm1.pkl','rb'))
def grade(a,sat=1.15,gam=0.97,gain=1.0):
    a=a/255.0; g=a.mean(-1,keepdims=True); a=g+(a-g)*sat; a=np.clip(a*gain,0,1)**gam; return a*255
def ortho(D,lon0,lat0,ss=2):
    n=D*ss; y,x=np.mgrid[0:n,0:n]; X=(x+0.5)/n*2-1; Y=1-(y+0.5)/n*2
    r2=X*X+Y*Y; m=r2<=1; Z=np.sqrt(np.clip(1-r2,0,1))
    p0=math.radians(lat0); l0=math.radians(lon0)
    lat=np.arcsin(np.clip(Z*math.sin(p0)+Y*math.cos(p0),-1,1))
    lon=l0+np.arctan2(X,Z*math.cos(p0)-Y*math.sin(p0))
    H,W=MERC.shape[:2]; u=((np.degrees(lon)+180)%360)/360*(W-1)
    la=np.clip(lat,-1.4844,1.4844); v=(1-np.log(np.tan(np.pi/4+la/2))/np.pi)/2*(H-1)
    col=MERC[v.astype(int).clip(0,H-1),u.astype(int).clip(0,W-1)]
    col=grade(col)
    shade=(0.55+0.45*np.clip(Z*0.8+X*-0.25+Y*0.3,0,1))[...,None]   # soft terminator / sphere shading
    col=col*shade
    img=np.dstack([col,m*255.0]).clip(0,255).astype(np.uint8)
    return Image.fromarray(img,'RGBA').resize((D,D),Image.LANCZOS), (lambda lo,la: proj(lo,la,lon0,lat0,D))
def proj(lo,la,lon0,lat0,D):
    lo=np.radians(lo); la=np.radians(la); l0=math.radians(lon0); p0=math.radians(lat0)
    cosc=math.sin(p0)*np.sin(la)+math.cos(p0)*np.cos(la)*np.cos(lo-l0)
    x=np.cos(la)*np.sin(lo-l0); y=math.cos(p0)*np.sin(la)-math.sin(p0)*np.cos(la)*np.cos(lo-l0)
    return (x+1)/2*D,(1-y)/2*D,cosc
def country_mask(D,P,codes,ss=2):
    if not codes: return Image.new('L',(D,D),0)
    m=Image.new('L',(D*ss,D*ss),0); d=ImageDraw.Draw(m)
    for c in codes:
        for rings in ADM[c].values():
            for r in rings:
                x,y,cc=P(r[:,0],r[:,1])
                if (cc>0).all() and len(r)>2: d.polygon(list(zip(x*ss,y*ss)),fill=255)
    return m.resize((D,D),Image.LANCZOS)
def edge(mask,w):
    big=mask.filter(ImageFilter.MaxFilter(w|1)); return ImageChops.subtract(big,mask)
def shadow(alpha,blur,op,off=(0,6)):
    s=Image.new('RGBA',alpha.size,(0,0,0,0)); a=alpha.point(lambda v:int(v*op))
    s.putalpha(a.filter(ImageFilter.GaussianBlur(blur))); return s,off
SITES=[(4.17,51.95),(127.0,37.55),(139.8,35.98),(126.55,35.85),(127.53,34.43),(135.24,34.43)]
def globe(D,lon0,lat0,outline=2.5,dots=True,hl=('KOR','JPN','NLD')):
    g,P=ortho(D,lon0,lat0)
    m=country_mask(D,P,hl)
    # light lift of highlighted countries + thin white edge (GGT style)
    lift=Image.new('RGBA',(D,D),(255,255,255,0)); lift.putalpha(m.point(lambda v:int(v*0.18)))
    g=Image.alpha_composite(g,lift)
    e=edge(m,max(3,int(outline*2)|1)).point(lambda v:min(255,int(v*1.6)))
    es,_=shadow(e,3,0.6); g=Image.alpha_composite(g,es)
    wl=Image.new('RGBA',(D,D),(255,255,255,0)); wl.putalpha(ImageChops.multiply(e,g.getchannel('A'))); g=Image.alpha_composite(g,wl)
    if dots:
        d=ImageDraw.Draw(g); gl=Image.new('RGBA',(D,D),(0,0,0,0)); dg=ImageDraw.Draw(gl)
        r=max(3,D//110)
        for lo,la in SITES:
            x,y,c=P(lo,la)
            if c>0.1:
                dg.ellipse([x-r*3,y-r*3,x+r*3,y+r*3],fill=(255,214,90,150))
        g=Image.alpha_composite(g,gl.filter(ImageFilter.GaussianBlur(r*1.6))); d=ImageDraw.Draw(g)
        for lo,la in SITES:
            x,y,c=P(lo,la)
            if c>0.1: d.ellipse([x-r,y-r,x+r,y+r],fill=(255,226,120,255),outline=(255,255,255,255),width=max(1,r//2))
    # thin white rim
    rim=Image.new('RGBA',(D,D),(0,0,0,0)); ImageDraw.Draw(rim).ellipse([1,1,D-2,D-2],outline=(255,255,255,235),width=max(2,int(outline)))
    g=Image.alpha_composite(g,rim)
    return g
def paste_with_shadow(canvas,im,xy,blur=18,op=0.55,off=(0,10),glow=None):
    if glow:
        gw=Image.new('RGBA',canvas.size,(0,0,0,0)); a=Image.new('L',canvas.size,0); a.paste(im.getchannel('A'),xy)
        gl=Image.new('RGBA',canvas.size,glow[0]); gl.putalpha(a.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(glow[1])).point(lambda v:int(v*glow[2])))
        canvas=Image.alpha_composite(canvas,gl)
    a=Image.new('L',canvas.size,0); a.paste(im.getchannel('A'),(xy[0]+off[0],xy[1]+off[1]))
    s=Image.new('RGBA',canvas.size,(0,0,0,255)); s.putalpha(a.filter(ImageFilter.GaussianBlur(blur)).point(lambda v:int(v*op)))
    canvas=Image.alpha_composite(canvas,s); canvas.alpha_composite(im,xy); return canvas
def text_layer(size,xy,txt,f,fill=OFF,anchor='la',sh=(4,0.55,(0,4))):
    L=Image.new('RGBA',size,(0,0,0,0)); ImageDraw.Draw(L).text(xy,txt,font=f,fill=fill,anchor=anchor)
    S=Image.new('RGBA',size,(0,0,0,255)); S.putalpha(L.getchannel('A').filter(ImageFilter.GaussianBlur(sh[0])).point(lambda v:int(v*sh[1])))
    out=Image.new('RGBA',size,(0,0,0,0)); out.alpha_composite(S,sh[2]); out.alpha_composite(L); return out
def arc_arrow(size,c,R,a0,a1,w,col=(255,255,255,255),head=2.6,ss=3,squash=1.0,rot=0):
    W,H=size; L=Image.new('RGBA',(W*ss,H*ss),(0,0,0,0)); d=ImageDraw.Draw(L)
    pts=[]
    for t in np.linspace(a0,a1,240):
        x=R*math.cos(math.radians(t)); y=R*squash*math.sin(math.radians(t))
        xr=x*math.cos(math.radians(rot))-y*math.sin(math.radians(rot)); yr=x*math.sin(math.radians(rot))+y*math.cos(math.radians(rot))
        pts.append(((c[0]+xr)*ss,(c[1]+yr)*ss))
    # taper: thin at tail, full near head
    for i in range(len(pts)-1):
        k=i/(len(pts)-1); ww=w*ss*(0.35+0.65*min(1,k*1.6))
        d.line([pts[i],pts[i+1]],fill=col,width=int(ww)); d.ellipse([pts[i][0]-ww/2,pts[i][1]-ww/2,pts[i][0]+ww/2,pts[i][1]+ww/2],fill=col)
    (x1,y1),(x0,y0)=pts[-1],pts[-8]; ang=math.atan2(y1-y0,x1-x0); hs=w*ss*head
    tip=(x1+math.cos(ang)*hs*0.9,y1+math.sin(ang)*hs*0.9)
    l=(x1+math.cos(ang+2.2)*hs*0.75,y1+math.sin(ang+2.2)*hs*0.75); r=(x1+math.cos(ang-2.2)*hs*0.75,y1+math.sin(ang-2.2)*hs*0.75)
    d.polygon([tip,l,r],fill=col)
    return L.resize(size,Image.LANCZOS)

def banner(tag):
    W,H=2560,1440
    # background: EOX s2cloudless world mosaic (web mercator z4), cropped to ~±70 lat, darkened + vignette
    w4=Image.open(f'{E}/maps3/world4.jpg').convert('RGB')
    y0,y1=int(4096*0.20),int(4096*0.72)   # lat ~ +72 .. -62
    bg=w4.crop((0,y0,4096,y1)).resize((W,int(W*(y1-y0)/4096)),Image.LANCZOS)
    bg=bg.crop((0,(bg.height-H)//2,W,(bg.height-H)//2+H)) if bg.height>=H else bg.resize((W,H))
    a=np.asarray(bg).astype(np.float32); a=grade(a,sat=1.1,gam=1.0,gain=1.0)
    yy,xx=np.mgrid[0:H,0:W]; band=np.exp(-((yy-H/2)/330)**2)  # brighter centre band = desktop strip
    vig=np.clip(1-((xx-W/2)/(W*0.62))**2-((yy-H/2)/(H*0.75))**2,0,1)
    k=(0.20+0.16*band)*(0.55+0.45*vig)
    a=a*k[...,None]+np.array([6,14,30])*(1-k[...,None])*0.6
    C=Image.fromarray(a.clip(0,255).astype(np.uint8)).convert('RGBA')
    C=C.filter(ImageFilter.GaussianBlur(1.2))
    # composition inside safe area 1546x423 (x 507..2053, y 508..931)
    D=350; gx,gy=690,int(720-D/2)
    G=globe(D,lon0=70,lat0=30,outline=3,hl=())
    C=paste_with_shadow(C,G,(gx,gy),blur=22,op=0.6,off=(0,12),glow=((120,190,255,255),26,0.35))
    # GGT-style curved "flip" arrow orbiting the globe
    A=arc_arrow((W,H),(gx+D/2,gy+D/2),D*0.585,140,385,12,head=2.3)
    As=Image.new('RGBA',(W,H),(0,0,0,255)); As.putalpha(A.getchannel('A').filter(ImageFilter.GaussianBlur(5)).point(lambda v:int(v*0.5)))
    C.alpha_composite(As,(0,5)); C.alpha_composite(A)
    tx=gx+D+95
    C=Image.alpha_composite(C,text_layer((W,H),(tx,722),'FlipCut',font(FRED,205,'Bold'),fill=(255,255,255),anchor='ls',sh=(8,0.6,(0,7))))
    C=Image.alpha_composite(C,text_layer((W,H),(tx+6,800),tag,font(ROBO,54,'Medium'),fill=OFF,anchor='ls'))
    # pill: format line
    f3=font(ROBO,34,'Medium'); s3='MAP SHORTS  ·  NEW EVERY DAY'
    bb=ImageDraw.Draw(C).textbbox((0,0),s3,font=f3); pw=bb[2]-bb[0]+56; ph=58; px,py=tx+6,842
    P=Image.new('RGBA',(W,H),(0,0,0,0)); dp=ImageDraw.Draw(P)
    dp.rounded_rectangle([px,py,px+pw,py+ph],radius=29,fill=(255,200,70,255))
    dp.text((px+28,py+ph/2+1),s3,font=f3,fill=(22,30,48),anchor='lm')
    C=paste_with_shadow(C,P.crop((0,0,W,H)),(0,0),blur=8,op=0.45,off=(0,4))
    return C.convert('RGB')

def avatar():
    S=800; C=Image.new('RGBA',(S,S),(0,0,0,0))
    bgc=Image.new('RGBA',(S,S),(0,0,0,0)); y,x=np.mgrid[0:S,0:S]; r=np.hypot(x-S/2,y-S/2)/(S/2)
    grad=np.dstack([14+20*(1-r),38+40*(1-r),78+60*(1-r),np.full_like(r,255)]).clip(0,255).astype(np.uint8)
    C=Image.fromarray(grad,'RGBA')
    D=560; G=globe(D,lon0=128,lat0=30,outline=5,dots=False,hl=())
    C=paste_with_shadow(C,G,((S-D)//2,(S-D)//2+10),blur=20,op=0.6,off=(0,12),glow=((120,190,255,255),24,0.45))
    A=arc_arrow((S,S),(S/2,S/2+10),D*0.585,150,395,34,head=2.2)
    As=Image.new('RGBA',(S,S),(0,0,0,255)); As.putalpha(A.getchannel('A').filter(ImageFilter.GaussianBlur(7)).point(lambda v:int(v*0.55)))
    C.alpha_composite(As,(0,6)); C.alpha_composite(A)
    C=Image.alpha_composite(C,text_layer((S,S),(S/2,S/2+16),'F',font(FRED,400,'Bold'),fill=(255,255,255),anchor='mm',sh=(14,0.75,(0,10))))
    return C.convert('RGB')

def preview(B):
    W,H=2560,1440; sc=0.5; P=B.resize((int(W*sc),int(H*sc)),Image.LANCZOS).convert('RGBA'); d=ImageDraw.Draw(P)
    f=font(ROBO,22,'Medium')
    boxes=[('TV (full 2560x1440)',(0,0,2560,1440),(255,255,255)),('Desktop max (2560x423)',(0,508,2560,931),(90,200,255)),
           ('Tablet (1855x423)',(352,508,2207,931),(120,255,140)),('Mobile / safe (1546x423)',(507,508,2053,931),(255,90,90))]
    for i,(n,(x0,y0,x1,y1),c) in enumerate(boxes):
        d.rectangle([x0*sc+1,y0*sc+1,x1*sc-2,y1*sc-2],outline=c+(255,),width=3)
        d.text((x0*sc+10,y0*sc+8+(0 if i!=1 else -36) if i!=3 else y1*sc+6),n,font=f,fill=c+(255,))
    mob=B.crop((507,508,2053,931)).resize((773,212),Image.LANCZOS)
    desk=B.crop((0,508,2560,931)).resize((1280,212),Image.LANCZOS)
    out=Image.new('RGB',(1280,720+40+212+40+212+20),(18,20,26)); out.paste(P.convert('RGB'),(0,0)); dd=ImageDraw.Draw(out)
    dd.text((10,728),'Desktop crop (2560x423):',font=f,fill=(200,220,255)); out.paste(desk,(0,760))
    dd.text((10,980),'Mobile crop (1546x423, phone width):',font=f,fill=(255,200,200)); out.paste(mob,(253,1012))
    return out

if __name__=='__main__':
    import sys
    tag="Why the world is built the way it is"
    B=banner(tag); B.save(f'{OUT}/banner_draft.png',optimize=True)
    preview(B).save(f'{OUT}/banner_safe_area_preview.jpg',quality=86)
    A=avatar(); A.save(f'{OUT}/avatar_draft.png',optimize=True)
    # 48px circle check
    s=A.resize((48,48),Image.LANCZOS); m=Image.new('L',(48*4,48*4),0); ImageDraw.Draw(m).ellipse([0,0,191,191],fill=255)
    cir=Image.new('RGB',(48,48),(255,255,255)); cir.paste(s,(0,0),m.resize((48,48),Image.LANCZOS))
    big=Image.new('RGB',(400,120),(255,255,255)); big.paste(cir,(20,36))
    s88=A.resize((88,88),Image.LANCZOS); m2=Image.new('L',(88,88),0); ImageDraw.Draw(m2).ellipse([0,0,87,87],fill=255); big.paste(s88,(100,16),m2)
    dk=Image.new('RGB',(48,48),(15,15,15)); dk.paste(s,(0,0),m.resize((48,48),Image.LANCZOS)); big.paste(Image.new('RGB',(120,120),(15,15,15)),(260,0)); big.paste(dk,(296,36))
    big.save(f'{OUT}/avatar_48px_check.png')
