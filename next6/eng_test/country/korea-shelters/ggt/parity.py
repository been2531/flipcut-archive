"""parity.py korea.mp4 -> qc/parity_korea_vs_replica_beats.jpg : one row per Korea beat, the replica frame using the same reference technique beside it."""
import sys,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont
R="/workspace/next6/eng_test/research1021/replica/replica_DO_NOT_UPLOAD.mp4"; K=sys.argv[1]
P=[("open: sat wide, rolled map, flag cut-out",1.2,1.0),("flag character w/ eyes + prop",36.5,2.6),("flag fill zoom (lifted/edge/shadow)",2.2,5.0),
   ("prop + label w/ leader",69.5,6.3),("big number",19.7,8.5),("stamp",18.5,12.3),("city props",70.5,15.6),("page/hard cut -> parchment, serif labels",51.0,19.5),
   ("big perspective year",19.9,24.0),("flag fill wipe + prop",23.2,26.5),("open ring marker",14.1,31.6),("distance line w/ label",15.8,35.2),("prop recap",63.0,39.5),("ending sat",72.5,43.6)]
def fr(p,t,w=240,h=427):
    raw=subprocess.run(["ffmpeg","-v","error","-ss",str(t),"-i",p,"-frames:v","1","-vf",f"scale={w}:{h}","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
    return Image.frombuffer("RGB",(w,h),raw)
f=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",14)
cols=7; rows=(len(P)+cols-1)//cols; cw=2*240+10; S=Image.new("RGB",(cols*cw,rows*(427+40)),(15,15,15)); d=ImageDraw.Draw(S)
for i,(n,rt,kt) in enumerate(P):
    x=(i%cols)*cw; y=(i//cols)*(467)
    S.paste(fr(R,rt),(x,y+40)); S.paste(fr(K,kt),(x+240,y+40))
    d.text((x+3,y+3),f"{i+1}. {n}",fill=(255,230,80),font=f); d.text((x+3,y+21),f"replica {rt}s | Korea {kt}s",fill=(200,200,200),font=f)
S.save("qc/parity_korea_vs_replica_beats.jpg",quality=82); print(S.size)
