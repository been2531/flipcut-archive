"""korea_crops.py -> qc/flag_before_after.jpg, qc/land_before_after.jpg, qc/align_before_after.jpg
flag: v1 (lift 55, tinted stretched flag) vs new (Taegukgi laid out on the land mass, top face on the NE 10m coastline) at opening times.
land: v1 (Sentinel-2 mosaic, swath seams) vs new (NASA Blue Marble NG land) full frame + autocontrast crop, seam score = streak_qc.land_steps v2."""
import sys,subprocess,numpy as np
sys.path.insert(0,"/workspace/next6/eng_test/geo_template"); import streak_qc as S
from PIL import Image,ImageDraw,ImageOps,ImageFont
K="/workspace/next6/eng_test/country/korea-shelters/"; OLD=K+"korea-shelters_ggt1.mp4"; NEW=K+"korea-shelters.mp4"
f=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",20)
def fr(p,t):
    raw=subprocess.run(['ffmpeg','-v','error','-ss',str(t),'-i',p,'-frames:v','1','-vf','scale=1080:1920','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    return np.frombuffer(raw,np.uint8).reshape(1920,1080,3)
# flag crops: centre crop around the country
T=[1.0,2.6,5.0]; cw=360; ch=640
F=Image.new("RGB",(len(T)*cw,2*(ch+30)),(12,12,12)); d=ImageDraw.Draw(F)
for i,t in enumerate(T):
    for j,(n,p) in enumerate((("before v1",OLD),("after",NEW))):
        a=fr(p,t); c=Image.fromarray(a).resize((cw,int(cw*1920/1080))).crop((0,0,cw,ch))   # FULL frame width, top 81% (no crop that could hide clipping)
        F.paste(c,(i*cw,j*(ch+30)+30)); d.text((i*cw+6,j*(ch+30)+5),f"{n}  t={t}s",fill=(255,230,80) if j else (200,200,200),font=f)
F.save(K+"ggt/qc/flag_before_after.jpg",quality=88)
# land crops
T=[1.0,3.0,8.5,42.5]; cw=320
L=Image.new("RGB",(len(T)*cw,2*(569+240+30)),(12,12,12)); d=ImageDraw.Draw(L)
for i,t in enumerate(T):
    for j,(n,p) in enumerate((("before v1",OLD),("after",NEW))):
        a=fr(p,t); sc=S.land_steps(a)["step"]; y=j*(569+240+30)
        L.paste(Image.fromarray(a).resize((cw,569)),(i*cw,y+30))
        L.paste(ImageOps.autocontrast(Image.fromarray(a[300:1300,40:1040]),cutoff=1).resize((cw,240)),(i*cw,y+30+569))
        d.text((i*cw+6,y+5),f"{n} {t}s seam {sc:.1f}",fill=(255,230,80) if j else (200,200,200),font=f)
L.save(K+"ggt/qc/land_before_after.jpg",quality=86)
# alignment overlays (from align.py)
a=Image.open(K+"ggt/qc/align_before.jpg"); b=Image.open(K+"ggt/qc/align_after.jpg"); A=Image.new("RGB",(max(a.width,b.width),a.height+b.height)); A.paste(a,(0,0)); A.paste(b,(0,a.height)); A.save(K+"ggt/qc/align_before_after.jpg",quality=88)
print("ok")
