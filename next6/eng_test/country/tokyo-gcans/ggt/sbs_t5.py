"""sbs_t5.py -> research1021/replica/cmp/tokyo_t5_*_DO_NOT_UPLOAD.jpg (research only, never uploaded):
(1) user's GGT reference frame vs our flag opening, (2) caption-size comparison at equal scale (GGT 360p refs upscaled to 1080 width),
(3) matched GGT beats (one frame each), (4) 0.5 s strips via sbs_ggt.py's layout."""
import subprocess,numpy as np,os
from PIL import Image,ImageDraw
H_=os.path.dirname(os.path.abspath(__file__)); K=H_+"/tokyo-gcans.mp4"; K4="/tmp/t4.mp4"
G="/workspace/next6/eng_test/research1021/ggt_top"; C="/workspace/next6/eng_test/research1021/replica/cmp"
U="/workspace/next6/eng_test/research1021/user_refs/ggt_sweden_finland_border.png"
def fr(v,t,w=1080,h=1920):
    raw=subprocess.run(["ffmpeg","-v","error","-ss",f"{max(0,t):.3f}","-i",v,"-frames:v","1","-vf",f"scale={w}:{h}:flags=bicubic","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
    return Image.fromarray(np.frombuffer(raw,np.uint8).reshape(h,w,3))
# (1) user ref vs our opening (both at 540 wide)
u=Image.open(U).convert("RGB"); u=u.resize((540,int(u.height*540/u.width)))
o=[fr(K,t).resize((540,960)) for t in (0.0,0.6,32.9)]
S=Image.new("RGB",(540*4+30,max(u.height,960)+30),"black"); d=ImageDraw.Draw(S)
S.paste(u,(0,30)); d.text((4,8),"GGT (user ref, phone screenshot)",fill="yellow")
for i,(im,t) in enumerate(zip(o,(0.0,0.6,32.9))): S.paste(im,(550+i*550,30)); d.text((554+i*550,8),f"ours t5 {t}s",fill="yellow")
S.save(f"{C}/tokyo_t5_flag_vs_userref_DO_NOT_UPLOAD.jpg",quality=85)
# edge close-up at equal scale (user ref x0.916)
uc=Image.open(U).convert("RGB").resize((1080,int(2556*1080/1179))).crop((450,600,850,1000)).resize((600,600),Image.LANCZOS)
oc=fr(K,0.3).crop((560,330,960,730)).resize((600,600),Image.LANCZOS)
E2=Image.new("RGB",(1210,630),"black"); E2.paste(uc,(0,30)); E2.paste(oc,(610,30)); d=ImageDraw.Draw(E2)
d.text((4,8),"edge @1080 scale x1.5: GGT user ref (Finland)",fill="yellow"); d.text((614,8),"ours t5 (Japan, 0.3 s)",fill="yellow")
E2.save(f"{C}/tokyo_t5_edge_closeup_DO_NOT_UPLOAD.jpg",quality=88)
# (2) captions at equal scale: band 0.66-0.76H of 1080x1920
band=lambda im:im.crop((0,1267,1080,1460))
rows=[("GGT ulmK 12 s",fr(f"{G}/ulmKClgP85g/ref.mp4",12)),("GGT yCNSI 12 s",fr(f"{G}/yCNSI_EUDow/ref.mp4",12)),("GGT mtXDt 12 s",fr(f"{G}/mtXDt-TJht4/ref.mp4",12)),
      ("ours t4 (38 px)",fr(K4,15.3)),("ours t5 (50 px)",fr(K,15.3))]
CS=Image.new("RGB",(1080,len(rows)*(193+24)),"black"); d=ImageDraw.Draw(CS)
for i,(lab,im) in enumerate(rows): CS.paste(band(im),(0,i*217+24)); d.text((6,i*217+5),lab+"  (crop 0.66-0.76H, 1080 wide)",fill="yellow")
CS.save(f"{C}/tokyo_t5_caption_size_DO_NOT_UPLOAD.jpg",quality=88)
# (3) matched beats
P=[(0.3,"ulmKClgP85g",1.0,"wide country hook"),(1.2,"yCNSI_EUDow",34.0,"hero prop pop"),(2.9,"mtXDt-TJht4",33.0,"landmark on map"),
   (3.7,"ulmKClgP85g",8.0,"green area fill"),(9.5,"v-LJaB8y438",69.0,"count-up + dots"),(12.3,"yCNSI_EUDow",54.0,"prohibited slash"),
   (14.3,"mtXDt-TJht4",20.0,"route + avatar"),(17.3,"ulmKClgP85g",29.0,"cloud grow"),(18.2,"ulmKClgP85g",50.0,"badge cluster"),
   (22.0,"ulmKClgP85g",50.5,"pump badges"),(30.6,"yCNSI_EUDow",34.0,"payoff props"),(32.9,"f3DnZlduEoE",94.0,"payoff pull-out")]
W,Hh=216,384; S2=Image.new("RGB",(6*(2*W+8),2*(Hh+20)),"black"); d=ImageDraw.Draw(S2)
for i,(tk,r,tr,lab) in enumerate(P):
    x=(i%6)*(2*W+8); y=(i//6)*(Hh+20)
    S2.paste(fr(K,tk,W,Hh),(x,y+18)); S2.paste(fr(f"{G}/{r}/ref.mp4",tr,W,Hh),(x+W,y+18)); d.text((x+3,y+3),f"{lab}: ours {tk}s | {r[:5]} {tr}s",fill="yellow")
S2.save(f"{C}/tokyo_t5_sbs_sheet_DO_NOT_UPLOAD.jpg",quality=85); print("ok")
