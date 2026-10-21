import numpy as np
from PIL import Image, ImageFilter, ImageDraw
OUT="/workspace/wt-pair1/packages/kinetic/public/host/ep/a1-wall"
base=np.asarray(Image.open('cut/g1_crop.png').convert('RGB')).astype(np.float32)
CX,CY,FW=952,500,236   # face centre on the partition (frame px) and face width
for i,name in enumerate(["shout","muff","grin","talkc"]):
    p=Image.open(f'cut/panel{i}.png').convert('RGB').crop((34,58,264,410))
    a=np.asarray(p).astype(np.float32)
    bgl=np.asarray(p.filter(ImageFilter.GaussianBlur(60))).astype(np.float32)
    # background estimate: bright reference (panel white) – use 95th percentile per channel instead of blur so features don't bias
    ref=np.percentile(a.reshape(-1,3),92,axis=0)
    ratio=np.clip(a/ref,0,1.12)
    s=FW/a.shape[1]; nw,nh=int(a.shape[1]*s),int(a.shape[0]*s)
    r=np.asarray(Image.fromarray((np.clip(ratio,0,2)*127.5).astype(np.uint8)).resize((nw,nh),Image.LANCZOS)).astype(np.float32)/127.5
    m=Image.new('L',(nw,nh),0); ImageDraw.Draw(m).ellipse([nw*0.04,nh*0.03,nw*0.96,nh*0.97],fill=255); m=np.asarray(m.filter(ImageFilter.GaussianBlur(14))).astype(np.float32)/255
    out=base.copy(); x0,y0=CX-nw//2,CY-nh//2
    reg=out[y0:y0+nh,x0:x0+nw]
    reg[:]=reg*(1-m[...,None])+reg*r*m[...,None]
    Image.fromarray(np.clip(out,0,255).astype(np.uint8)).save(f"{OUT}/wall_{name}.jpg",quality=93)
Image.fromarray(base.astype(np.uint8)).save(f"{OUT}/wall_blank.jpg",quality=93)
c=Image.new('RGB',(4*360,400))
for k,n in enumerate(["blank","shout","talkc","grin"]): c.paste(Image.open(f"{OUT}/wall_{n}.jpg").crop((700,150,1080,700)).resize((360,400)),(k*360,0))
c.save('/tmp/faces.jpg')
