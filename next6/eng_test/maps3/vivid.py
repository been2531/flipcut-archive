"""vivid.py name k green -> <name>_v.jpg/json : GGT-like vivid grade for GSI aerial layers (2026-10-22, Tokyo t5).
Chroma (YCbCr Cb/Cr about neutral) x k, plus a small hue push toward green on vegetation-ish pixels (Cr lowered by `green`
where Cb<128 & Cr>=128 i.e. olive/brown), and a mild S-curve on Y. GGT measured map sat 0.34-0.67 (median ~0.47); ours was 0.19."""
import sys,json,shutil,numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
n,k,g=sys.argv[1],float(sys.argv[2]),float(sys.argv[3])
im=np.asarray(Image.open(f"{n}.jpg").convert("YCbCr")).astype(np.float32)
Y,Cb,Cr=im[...,0],im[...,1]-128,im[...,2]-128
olive=(Cb<0)&(Cr>-4)
Cr=np.where(olive,Cr-g*np.clip(-Cb/12,0,1),Cr)
Cb*=k; Cr*=k
Y=128+(Y-128)*1.08
out=np.stack([np.clip(Y,0,255),np.clip(Cb+128,0,255),np.clip(Cr+128,0,255)],-1).astype(np.uint8)
Image.fromarray(out,"YCbCr").convert("RGB").save(f"{n}_v.jpg",quality=93)
shutil.copy(f"{n}.json",f"{n}_v.json"); print(n,"ok")
