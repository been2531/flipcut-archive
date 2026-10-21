#!/workspace/venv-rembg/bin/python
"""Batch background removal for FlipCut host poses / props.
Usage: cutout.py IN.png [IN2.png ...] --out DIR [--max 2048] [--erode 2] [--feather 1.5] [--model isnet-general-use]
Writes DIR/<name>.png (RGBA, trimmed to alpha bbox + 2% pad) and DIR/<name>_qc.jpg (on magenta and on dark navy).
Model: isnet-general-use (default, keeps thin arms/legs). u2net drops limbs. birefnet-general-lite OOM'd on the box (15.6 GB) — do not use.
"""
import argparse, os
from PIL import Image, ImageFilter
from rembg import remove, new_session
ap=argparse.ArgumentParser(); ap.add_argument("inp",nargs="+"); ap.add_argument("--out",required=True)
ap.add_argument("--max",type=int,default=2048); ap.add_argument("--erode",type=int,default=2)
ap.add_argument("--feather",type=float,default=1.5); ap.add_argument("--model",default="isnet-general-use")
a=ap.parse_args(); os.makedirs(a.out,exist_ok=True); s=new_session(a.model)
for p in a.inp:
    im=Image.open(p).convert("RGB"); im.thumbnail((a.max,a.max))
    m=remove(im,session=s,only_mask=True,post_process_mask=True)
    if a.erode: m=m.filter(ImageFilter.MinFilter(a.erode*2+1))
    if a.feather: m=m.filter(ImageFilter.GaussianBlur(a.feather))
    rgba=im.convert("RGBA"); rgba.putalpha(m)
    bb=m.point(lambda v:255 if v>16 else 0).getbbox()
    if bb:
        pad=int(0.02*max(im.size)); bb=(max(bb[0]-pad,0),max(bb[1]-pad,0),min(bb[2]+pad,im.width),min(bb[3]+pad,im.height)); rgba=rgba.crop(bb)
    n=os.path.splitext(os.path.basename(p))[0]; rgba.save(f"{a.out}/{n}.png")
    qc=Image.new("RGB",(rgba.width*2,rgba.height))
    for k,c in enumerate([(255,0,255),(8,14,34)]):
        bg=Image.new("RGBA",rgba.size,c+(255,)); bg.alpha_composite(rgba); qc.paste(bg.convert("RGB"),(k*rgba.width,0))
    qc.thumbnail((900,900)); qc.save(f"{a.out}/{n}_qc.jpg",quality=88)
    print(n, rgba.size, "bbox", bb)
