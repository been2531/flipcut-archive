"""landseam_crops.py: French Guiana land-seam before/after at the user's screenshot time ('known as French Guiana').
Rows: frame | land crop (autocontrast, so swath seams show); columns: original | pass 9 (before) | pass 10 (after). Seam score = streak_qc.land_steps v2."""
import sys,subprocess,numpy as np
sys.path.insert(0,"/workspace/next6/eng_test/geo_template"); import streak_qc as S
from PIL import Image,ImageDraw,ImageOps,ImageFont
V=[("original","orig.mp4"),("before: pass 9","cmp/replica_pass9_DO_NOT_UPLOAD.mp4"),("after: pass 11","cmp/replica_pass11_DO_NOT_UPLOAD.mp4")]
T=[float(x) for x in (sys.argv[1] if len(sys.argv)>1 else "13.9,14.2").split(",")]
def fr(p,t):
    raw=subprocess.run(['ffmpeg','-v','error','-ss',str(t),'-i',p,'-frames:v','1','-vf','scale=1080:1920','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    return np.frombuffer(raw,np.uint8).reshape(1920,1080,3)
f=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",17)
cw=432; S_=Image.new("RGB",(3*cw,len(T)*(768+432+40)),(10,10,10)); d=ImageDraw.Draw(S_)
for i,t in enumerate(T):
    y=i*(768+432+40)
    for j,(n,p) in enumerate(V):
        a=fr(p,t); sc=S.land_steps(a)["step"]; x=j*cw
        S_.paste(Image.fromarray(a).resize((cw,768)),(x,y+40))
        cr=ImageOps.autocontrast(Image.fromarray(a[1000:1900,60:1020]),cutoff=1).resize((cw,405)); S_.paste(cr,(x,y+40+768+14))
        d.text((x+6,y+8),f"{n}  t={t}s  seam {sc:.1f}",fill=(255,230,80) if j else (200,200,200),font=f)
S_.save("qc/landseam_FG_before_after.jpg",quality=86); print(S_.size)
