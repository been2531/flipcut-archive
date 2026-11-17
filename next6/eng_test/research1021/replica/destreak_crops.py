"""destreak_crops.py -> qc/destreak_before_after.jpg: original | before (pass 7) | after (destreak) crops, normal and 4x-contrast"""
import sys,os,subprocess,numpy as np
sys.path.insert(0,'/workspace/next6/eng_test/geo_template'); import streak_qc as S
from PIL import Image,ImageDraw
SP=[(0.3,(0,1100,540,1640),"Atlantic + Brazil (S2 swath stripes, ridges)"),(12.5,(540,0,1080,540),"open Atlantic (JPEG chroma blocks)"),
    (67.5,(0,200,540,740),"Caribbean sea"),(16.5,(0,0,540,540),"N Atlantic")]
SRC=[("orig","orig.mp4"),("before p7","cmp/replica_pass7_DO_NOT_UPLOAD.mp4"),("after p9",sys.argv[1] if len(sys.argv)>1 else "cmp/replica_pass8_DO_NOT_UPLOAD.mp4")]
cw=300; rows=[]
for t,(x0,y0,x1,y1),lab in SP:
    ims=[]; sc=[]
    for nm,p in SRC:
        tmp=f"/tmp/dc_{os.getpid()}.png"
        if p.endswith(".jpg"): im=Image.open(p.replace("%",str(t))).convert("RGB").resize((1080,1920))
        else: subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',p,'-frames:v','1',tmp]); im=Image.open(tmp).convert('RGB').resize((1080,1920))
        s_=S.streak_score(np.asarray(im)); sc.append(s_)
        c=np.asarray(im.crop((x0,y0,x1,y1))).astype(np.float32); e=np.clip((c-c.mean((0,1)))*4+128,0,255).astype(np.uint8)
        ims.append((Image.fromarray(c.astype(np.uint8)).resize((cw,cw)),Image.fromarray(e).resize((cw,cw))))
    r=Image.new('RGB',(3*(cw+6),2*cw+40),'black'); d=ImageDraw.Draw(r)
    for k,(a,e) in enumerate(ims):
        r.paste(a,(k*(cw+6),40)); r.paste(e,(k*(cw+6),40+cw)); s_=sc[k]
        d.text((k*(cw+6)+3,4),f"{t}s {SRC[k][0]}",fill='yellow'); d.text((k*(cw+6)+3,20),f"sea v {s_['v']}  land v {s_['vl']}",fill='white')
    rows.append(r)
H=sum(r.height for r in rows); sh=Image.new('RGB',(rows[0].width,H)); y=0
for r in rows: sh.paste(r,(0,y)); y+=r.height
sh.save('qc/destreak_before_after.jpg',quality=88); print(sh.size)
