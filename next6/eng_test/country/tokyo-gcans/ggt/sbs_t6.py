"""sbs_t6.py -> research1021/replica/cmp/tokyo_t6_*_DO_NOT_UPLOAD.jpg (research only, never uploaded):
(1) user's GGT ref frame (SWEDEN/FINLAND) vs our label beats, (2) label close-up at equal 1080 scale,
(3) entrance / exit strips: GGT TIP_4 'Country' (6.80-7.20 s in, 7.90-8.25 s out) vs ours (JAPAN in 32.85-33.30 s, out 0.80-1.15 s)."""
import subprocess,numpy as np,os
from PIL import Image,ImageDraw
H_=os.path.dirname(os.path.abspath(__file__)); K=H_+"/tokyo-gcans.mp4"
G="/workspace/next6/eng_test/research1021/ggt_top"; C="/workspace/next6/eng_test/research1021/replica/cmp"
U="/workspace/next6/eng_test/research1021/user_refs/ggt_sweden_finland_border.png"
def fr(v,t,w=1080,h=1920):
    raw=subprocess.run(["ffmpeg","-v","error","-ss",f"{max(0,t):.3f}","-i",v,"-frames:v","1","-vf",f"scale={w}:{h}:flags=bicubic","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
    return Image.fromarray(np.frombuffer(raw,np.uint8).reshape(h,w,3))
u=Image.open(U).convert("RGB"); us=u.resize((540,int(u.height*540/u.width)))
TS=(0.0,0.45,3.3,4.0,33.3)
S=Image.new("RGB",(540+550*len(TS)+10,max(us.height,960)+30),"black"); d=ImageDraw.Draw(S)
S.paste(us,(0,30)); d.text((4,8),"GGT (user ref, phone screenshot)",fill="yellow")
for i,t in enumerate(TS): S.paste(fr(K,t).resize((540,960)),(550+i*550,30)); d.text((554+i*550,8),f"ours t6 {t}s",fill="yellow")
S.save(f"{C}/tokyo_t6_labels_vs_userref_DO_NOT_UPLOAD.jpg",quality=85)
# close-up at equal 1080 scale (user ref x0.916)
u1=u.resize((1080,int(2556*1080/1179)),Image.LANCZOS).crop((0,480,1080,900))
o1=fr(K,0.3).crop((0,560,1080,980))
g1=fr(f"{G}/TIP_4hrzLTk/ref.mp4",7.4).crop((0,300,1080,720))
E2=Image.new("RGB",(1080,3*444),"black"); d=ImageDraw.Draw(E2)
for i,(lab,im) in enumerate([("GGT user ref (SWEDEN/FINLAND), scaled to 1080 wide",u1),("ours t6 JAPAN 0.3 s (1080)",o1),("GGT TIP_4 7.4 s 'Country' + arrow (360p upscaled)",g1)]):
    E2.paste(im,(0,i*444+24)); d.text((6,i*444+5),lab,fill="yellow")
E2.save(f"{C}/tokyo_t6_label_closeup_DO_NOT_UPLOAD.jpg",quality=88)
# entrance / exit strips (7 frames each)
def strip(v,ts,box):
    return [fr(v,t).crop(box).resize((300,200)) for t in ts]
gi=np.linspace(6.80,7.20,7); go=np.linspace(7.90,8.25,7); oi=np.linspace(32.85,33.30,7); oo=np.linspace(0.80,1.15,7)
gb=(250,250,1050,780); ob=(60,500,860,1030)
rows=[("GGT in",strip(f"{G}/TIP_4hrzLTk/ref.mp4",gi,gb),gi),("ours in",strip(K,oi,ob),oi),("GGT out",strip(f"{G}/TIP_4hrzLTk/ref.mp4",go,gb),go),("ours out",strip(K,oo,ob),oo)]
ST=Image.new("RGB",(7*304,4*224),"black"); d=ImageDraw.Draw(ST)
for r,(lab,ims,ts) in enumerate(rows):
    for j,(im,t) in enumerate(zip(ims,ts)): ST.paste(im,(j*304,r*224+22)); d.text((j*304+4,r*224+5),f"{lab} {t:.2f}s",fill="yellow")
ST.save(f"{C}/tokyo_t6_label_anim_DO_NOT_UPLOAD.jpg",quality=85)
print("ok")
