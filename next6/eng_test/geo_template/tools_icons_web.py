"""Key Higgsfield (Seedream 4.5) 4096 px icons on light-grey gradient bg -> assets/icons_hf_web/<name>.png (transparent, trimmed, longest side 760 + 24 px pad).
rembg isnet-general-use mask at 1024 px -> upsampled to 1536 working res; edge colour decontaminated against a fitted quadratic bg plane (no grey halo);
the soft contact shadow is re-extracted as pure black alpha from the darkening vs the bg plane (only below the object's centre), optional (--no-shadow).
Run: /workspace/.venv-rembg/bin/python tools_icons_web.py [names...]"""
import os,sys,json,numpy as np
from PIL import Image
from scipy import ndimage as ndi
from rembg import remove,new_session
D=os.path.dirname(os.path.abspath(__file__))+'/assets/icons_hf_web'
SH=("--no-shadow" not in sys.argv); args=[a for a in sys.argv[1:] if not a.startswith("--")]
sess=new_session('isnet-general-use'); WR=1536
def bgplane(src,keep):
    h,w=keep.shape; yy,xx=np.mgrid[0:h,0:w]/max(h,w); ys,xs=yy[keep],xx[keep]
    A=np.stack([np.ones_like(xs),xs,ys,xs*xs,ys*ys,xs*ys],1); idx=np.random.default_rng(0).choice(len(xs),min(len(xs),40000),replace=False)
    out=np.zeros_like(src)
    Af=np.stack([np.ones_like(xx),xx,yy,xx*xx,yy*yy,xx*yy],-1)
    for c in range(3):
        co,*_=np.linalg.lstsq(A[idx],src[...,c][keep][idx],rcond=None); out[...,c]=Af@co
    return out
def process(n):
    im=Image.open(f'{D}/raw/{n}.png').convert('RGB'); src=np.array(im.resize((WR,WR),Image.LANCZOS)).astype(np.float32)
    m=np.array(remove(im.resize((1024,1024),Image.LANCZOS),session=sess,post_process_mask=True,only_mask=True).resize((WR,WR),Image.BILINEAR)).astype(np.float32)/255
    m[m<0.05]=0; m=np.where(ndi.binary_fill_holes(m>0.5)&(m<=0.5),1.0,m)
    obj=m>0.5; far=~ndi.binary_dilation(obj,iterations=40)
    bg=bgplane(src,far)
    # decontaminate semi-transparent edge pixels: C = (I - bg(1-a))/a
    rgb=src.copy(); e=(m>0)&(m<0.98); a_=np.maximum(m[e,None],0.2); rgb[e]=np.clip((src[e]-bg[e]*(1-m[e,None]))/a_,0,255)
    # erode alpha 1 px of fringe that still matches the bg colour
    dist=np.sqrt(((src-bg)**2).sum(-1)); fr=e&(dist<10)&(m<0.7); m[fr]*=0.3
    out=np.zeros((WR,WR,4),np.float32); out[...,:3]=rgb; out[...,3]=m*255
    if SH:
        L=lambda x:0.299*x[...,0]+0.587*x[...,1]+0.114*x[...,2]
        s=np.clip(1-L(src)/np.maximum(L(bg),1),0,1); s=ndi.gaussian_filter(s,2)
        ys=np.where(obj.any(1))[0]; cy=(ys[0]+ys[-1])/2; reg=ndi.binary_dilation(obj,iterations=int(WR*0.12))
        reg[:int(cy)]=False; s=np.where(reg&(m<0.5),np.clip((s-0.03)/0.6,0,0.6),0)
        s=ndi.gaussian_filter(s,3)*(1-m)
        sa=s*255; tot=out[...,3]+sa*(1-out[...,3]/255)
        out[...,:3]=np.where(tot[...,None]>0,out[...,:3]*(out[...,3:4]/np.maximum(tot[...,None],1e-3)),0)
        out[...,3]=tot
    a=out[...,3]>3; ys,xs=np.where(a); y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1
    crop=Image.fromarray(np.clip(out[y0:y1,x0:x1],0,255).astype(np.uint8),'RGBA')
    k=760/max(crop.size); crop=crop.resize((max(1,round(crop.size[0]*k)),max(1,round(crop.size[1]*k))),Image.LANCZOS)
    fin=Image.new('RGBA',(crop.size[0]+48,crop.size[1]+48),(0,0,0,0)); fin.paste(crop,(24,24)); fin.save(f'{D}/{n}.png')
    return dict(status="ok",size=fin.size,shadow=SH)
names=args or sorted(f[:-4] for f in os.listdir(f'{D}/raw') if f.endswith('.png'))
mf=f'{D}/manifest.json'; M=json.load(open(mf)) if os.path.exists(mf) else dict(generator="Higgsfield Seedream 4.5 (unlimited plan, commercial use OK)",raw_size=[4096,4096],
   post="tools_icons_web.py: rembg isnet mask, quadratic bg-plane edge decontamination, contact shadow re-extracted as black alpha, trim, longest 760 + 24 px pad",icons={})
for n in names:
    try: M["icons"][n]=process(n); print(n,M["icons"][n])
    except Exception as ex: M["icons"][n]=dict(status="fail",err=str(ex)); print(n,"FAIL",ex)
json.dump(M,open(mf,"w"),indent=1)
