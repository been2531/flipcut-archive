"""crops.py -> qc/fixes_before_after.jpg : orig | pass 4 (before) | pass 6 (after) at the QC-fixed spots (+ region crops)"""
import subprocess,os
from PIL import Image,ImageDraw
SP=[(8.15,"Monaco label vs pulse",(0.3,0.15,0.9,0.55)),(15.45,"French Guiana label crossfade",(0.0,0.15,0.7,0.6)),(18.4,"stamp vs label/measure/caption",(0.0,0.2,1.0,0.7)),
    (42.5,"Guianas unclaimed + fills",(0.0,0.0,1.0,0.7)),(47.35,"PORTUGAL vs caption",(0.0,0.35,1.0,0.85)),(53.7,"battle flag vs caption",(0.2,0.3,1.0,0.75)),
    (57.65,"PORTUGAL vs caption",(0.0,0.35,1.0,0.85)),(16.5,"globe curvature",(0.0,0.0,1.0,1.0)),(9.0,"shot A framing/label sizes",(0.0,0.1,1.0,0.7))]
SRC=[("orig","orig.mp4"),("before p4","cmp/replica_pass4_DO_NOT_UPLOAD.mp4"),("after p6","cmp/replica_pass6d_DO_NOT_UPLOAD.mp4")]
cw=300; rows=[]
for t,lab,(x0,y0,x1,y1) in SP:
    ims=[]
    for nm,p in SRC:
        tmp=f"/tmp/cr_{os.getpid()}.png"; subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',p,'-frames:v','1',tmp])
        im=Image.open(tmp).convert('RGB').resize((1080,1920)); c=im.crop((int(x0*1080),int(y0*1920),int(x1*1080),int(y1*1920)))
        ims.append(c.resize((cw,int(cw*c.height/c.width))))
    h=max(i.height for i in ims)+22; r=Image.new('RGB',(cw*3+12,h),'black'); d=ImageDraw.Draw(r)
    for k,i in enumerate(ims): r.paste(i,(k*(cw+6),22)); d.text((k*(cw+6)+3,4),f"{t}s {SRC[k][0]}",fill='yellow')
    d.text((cw*2+15,12),lab,fill='white'); rows.append(r)
H=sum(r.height for r in rows); sh=Image.new('RGB',(cw*3+12,H),'black'); y=0
for r in rows: sh.paste(r,(0,y)); y+=r.height
sh.save('qc/fixes_before_after.jpg',quality=85); print(sh.size)
