"""Key, trim and style-normalise generated icons -> assets/icons_hf/<name>.png ; sheets. Run with /workspace/.venv-rembg/bin/python"""
import os,sys,json,numpy as np
from PIL import Image,ImageFilter,ImageDraw,ImageFont
from rembg import remove,new_session
D=os.path.dirname(os.path.abspath(__file__))+'/assets/icons_hf'
sess=new_session('isnet-general-use')
TARGET_L=0.56; TARGET_S=1.0
UNION={'underground_parking','bunker'}
def process(n):
    im=Image.open(f'{D}/raw/{n}.jpg').convert('RGB')
    rgba=remove(im,session=sess,post_process_mask=True)
    a=np.array(rgba).astype(np.float32)
    al=a[...,3]/255
    al[al<0.04]=0                                   # kill haze
    src=np.array(im).astype(np.float32)
    bg=np.median(np.concatenate([src[:20,:20].reshape(-1,3),src[-20:,-20:].reshape(-1,3),src[:20,-20:].reshape(-1,3),src[-20:,:20].reshape(-1,3)]),0)
    # union with a colour-difference key vs the flat bg (rembg drops dirt mounds / grass bases), then fill interior holes
    from scipy import ndimage as ndi
    dist=np.sqrt(((src-bg)**2).sum(-1)); ck=np.clip((dist-14)/16,0,1)
    ck=ndi.binary_opening(ck>0.5,iterations=2)*ck
    lab,nl=ndi.label(ck>0.5)
    if nl:
        core=ndi.binary_dilation(al>0.5,iterations=3); keep=np.unique(lab[core&(lab>0)]); ck=ck*np.isin(lab,keep)  # only blobs touching the rembg object
    if n in UNION: al=np.maximum(al,ck)   # only where rembg is known to drop real parts (mounds, bases)
    solid=ndi.binary_fill_holes(al>0.5); al=np.where(solid&(al<=0.5),1.0,al)
    a[...,:3]=np.where((al>0)[...,None]&(a[...,3:4]<8),src,a[...,:3])  # pixels newly added: take original colour
    rgb=a[...,:3]; m=(al>0)&(al<0.98)
    rgb[m]=np.clip((rgb[m]-bg*(1-al[m,None]))/np.maximum(al[m,None],0.15),0,255)
    # style pass: match object luminance median to TARGET_L (gentle gamma, clamp) -> consistent exposure
    lum=(0.299*rgb[...,0]+0.587*rgb[...,1]+0.114*rgb[...,2])/255
    med=np.median(lum[al>0.5]) if (al>0.5).any() else 0.5
    g=np.clip(np.log(TARGET_L)/np.log(max(min(med,0.95),0.05)),0.92,1.08)
    rgb=255*np.power(rgb/255,g)
    # mild saturation lift (GGT props are slightly punchy)
    l=(0.299*rgb[...,0]+0.587*rgb[...,1]+0.114*rgb[...,2])[...,None]; rgb=np.clip(l+(rgb-l)*1.08,0,255)
    out=np.dstack([rgb,al*255]).astype(np.uint8)
    o=Image.fromarray(out,'RGBA'); bb=o.getchannel('A').point(lambda v:255 if v>8 else 0).getbbox(); o=o.crop(bb)
    s=760/max(o.size); o=o.resize((max(1,round(o.width*s)),max(1,round(o.height*s))),Image.LANCZOS)
    pad=24; c=Image.new('RGBA',(o.width+2*pad,o.height+2*pad)); c.paste(o,(pad,pad)); c.save(f'{D}/{n}.png',optimize=True)
    return dict(gamma=round(float(g),3),src_median_lum=round(float(med),3),size=c.size)
def sheet(names,bg,out,cell=230):
    cols=6; rows=(len(names)+cols-1)//cols; S=bg.resize((cols*cell,rows*(cell+26))).convert('RGB') if isinstance(bg,Image.Image) else Image.new('RGB',(cols*cell,rows*(cell+26)),bg)
    d=ImageDraw.Draw(S)
    try: f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
    except: f=None
    for k,n in enumerate(names):
        ic=Image.open(f'{D}/{n}.png'); s=(cell-30)/max(ic.size); ic=ic.resize((round(ic.width*s),round(ic.height*s)),Image.LANCZOS)
        x=(k%cols)*cell+(cell-ic.width)//2; y=(k//cols)*(cell+26)+(cell-ic.height)//2
        sh=Image.new('RGBA',ic.size,(0,0,0,0)); sh.putalpha(ic.getchannel('A').point(lambda v:int(v*0.45)).filter(ImageFilter.GaussianBlur(6)))
        S.paste(sh,(x+5,y+8),sh); S.paste(ic,(x,y),ic)
        d.text(((k%cols)*cell+6,(k//cols)*(cell+26)+cell+3),n,fill=(255,255,255),font=f,stroke_width=2,stroke_fill=(0,0,0))
    S.save(out,quality=90)
if __name__=='__main__':
    names=[l.split('\t')[0] for l in open(f'{D}/src.tsv').read().split('\n') if l.strip()]
    st={}
    for n in names: st[n]=process(n); print(n,st[n],flush=True)
    json.dump(st,open(f'{D}/_style_pass.json','w'),indent=1)
    main=[n for n in names if not n.endswith('_v1')]
    sheet(main,(128,128,128),f'{D}/icons_hf_sheet.jpg')
    sat=Image.open('/workspace/next6/eng_test/maps3/asia6_bmng.jpg'); w,h=sat.size; sat=sat.crop((int(w*0.55),int(h*0.25),int(w*0.75),int(h*0.45)))
    sheet(main,sat,f'{D}/icons_hf_sheet_sat.jpg')
    a=Image.open(f'{D}/icons_hf_sheet.jpg'); b=Image.open(f'{D}/icons_hf_sheet_sat.jpg'); c=Image.new('RGB',(a.width,a.height+b.height)); c.paste(a,(0,0)); c.paste(b,(0,a.height)); c.save(f'{D}/icons_hf_sheet.jpg',quality=88)
