"""widecrops.py -> qc/wide_before_after.jpg : orig | pass 6 | pass 7 full frames at the wide/establishing shots, gap2 per second in the header"""
import subprocess,os,json
from PIL import Image,ImageDraw
TS=[0.3,7.7,8.5,10.0,15.5,16.5,17.5,67.5,71.0]
SRC=[("orig","orig.mp4"),("pass 6","cmp/replica_pass6_final_DO_NOT_UPLOAD.mp4"),("pass 7","cmp/replica_pass7_DO_NOT_UPLOAD.mp4")]
G={"pass 6":{x["sec"]:x["gap2"] for x in json.load(open("cmp/p6e_gap2.json"))},"pass 7":{x["sec"]:x["gap2"] for x in json.load(open("cmp/p7_gap2.json"))}}
cw,chh=240,427; rows=[]
for t in TS:
    r=Image.new('RGB',(3*(cw+6)+6,chh+24),'black'); d=ImageDraw.Draw(r)
    for k,(nm,p) in enumerate(SRC):
        tmp=f"/tmp/wc_{os.getpid()}.png"; subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',p,'-frames:v','1',tmp])
        r.paste(Image.open(tmp).convert('RGB').resize((cw,chh)),(6+k*(cw+6),24))
        g=f"  gap2[{int(t)}s]={G[nm][int(t)]:.3f}" if nm in G else ""
        d.text((8+k*(cw+6),6),f"{t}s {nm}{g}",fill='yellow')
    rows.append(r)
cols=3; W=cols*rows[0].width; H=((len(rows)+cols-1)//cols)*rows[0].height; sh=Image.new('RGB',(W,H),'black')
for i,r in enumerate(rows): sh.paste(r,((i%cols)*r.width,(i//cols)*r.height))
sh.save('qc/wide_before_after.jpg',quality=85); print(sh.size, os.path.getsize('qc/wide_before_after.jpg'))
