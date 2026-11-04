# Builds the episode world canvas (NASA Blue Marble land + Natural Earth bathymetry ocean) and glow-fill variants.
import math, numpy as np, shapefile, os
from PIL import Image, ImageFilter, ImageEnhance, ImageDraw
Image.MAX_IMAGE_PIXELS=None
OUT=os.path.dirname(os.path.abspath(__file__))+'/work'
LON0,LON1,LAT1,LAT0=0.0,265.0,84.0,22.0
BM=Image.open('/workspace/research/basemap/bm12000.jpg'); PPD=BM.width/360; S=PPD; C=math.cos(math.radians(62))
BA=Image.open('/workspace/research/basemap/ne_bathy_8192.png').convert('RGB'); PPB=BA.width/360
CW=int(round((LON1-LON0)*S*C)); CH=int(round((LAT1-LAT0)*S))
def uw(lo): return lo+360 if lo<0 else lo
def XY(lo,la): return ((uw(lo)-LON0)*S*C,(LAT1-la)*S)
def crop(im,ppd):
    y0,y1=int((90-LAT1)*ppd),int((90-LAT0)*ppd)
    a=im.crop((int(180*ppd),y0,im.width,y1)); b=im.crop((0,y0,int((LON1-180)*ppd),y1))
    o=Image.new('RGB',(a.width+b.width,y1-y0)); o.paste(a,(0,0)); o.paste(b,(a.width,0)); return o.resize((CW,CH),Image.LANCZOS if ppd>40 else Image.BICUBIC)
def rings(iso,keep=lambda r:True,admin='/tmp/ne/ne_10m_admin_0_countries',key='ADM0_A3'):
    sf=shapefile.Reader(admin); fl=[f[0] for f in sf.fields[1:]]
    for sr in sf.iterShapeRecords():
        if dict(zip(fl,sr.record))[key]==iso:
            p=sr.shape.points; pa=list(sr.shape.parts)+[len(p)]
            return [p[pa[i]:pa[i+1]] for i in range(len(pa)-1) if keep(p[pa[i]:pa[i+1]])]
def ak_keep(r): return min(p[1] for p in r)>50 and (min(p[0] for p in r)<-129 or min(p[0] for p in r)>165)
def mask(rs):
    m=Image.new('L',(CW,CH),0); d=ImageDraw.Draw(m)
    for r in rs:
        pts=[XY(*p) for p in r]
        if max(x for x,_ in pts)-min(x for x,_ in pts)>CW*0.8: continue
        d.polygon(pts,fill=255)
    return m
def fill(bg,m,col,a):
    g=m.filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(34)).point(lambda v:min(255,int(v*1.4)))
    g=Image.fromarray((np.array(g,int)*(1-np.array(m,int)/255*0.9)).astype('uint8'))
    out=bg.copy(); out.paste(Image.new('RGB',bg.size,tuple(min(255,c+60) for c in col)),(0,0),g)
    out.paste(Image.new('RGB',bg.size,col),(0,0),m.point(lambda v:int(v*a)))
    edge=Image.fromarray(np.clip(np.array(m.filter(ImageFilter.MaxFilter(7)),int)-np.array(m.filter(ImageFilter.MinFilter(3)),int),0,255).astype('uint8'))
    out.paste(Image.new('RGB',bg.size,tuple(min(255,c+120) for c in col)),(0,0),edge); return out
if __name__=='__main__':
    land=crop(BM,PPD); oc=crop(BA,PPB)
    a=np.array(land).astype(np.int16); r,g,b=a[...,0],a[...,1],a[...,2]
    om=Image.fromarray(((b>r+18)&(b>g+12)&(r<70)).astype('uint8')*255).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(2))
    del a,r,g,b
    land=land.filter(ImageFilter.UnsharpMask(2,150,2)); bg=land; bg.paste(oc,(0,0),om)
    bg=ImageEnhance.Color(bg).enhance(1.1); bg=ImageEnhance.Brightness(bg).enhance(0.95); bg=ImageEnhance.Contrast(bg).enhance(1.1)
    bg.save(f'{OUT}/base.jpg',quality=94)
    ra=fill(bg,mask(rings('RUS')),(220,30,45),0.42); ra=fill(ra,mask(rings('USA',ak_keep)),(255,150,20),0.55); ra.save(f'{OUT}/ra.jpg',quality=94)
    rac=fill(ra,mask(rings('CAN')),(40,110,255),0.40); rac.save(f'{OUT}/rac.jpg',quality=94)
    print(CW,CH)
