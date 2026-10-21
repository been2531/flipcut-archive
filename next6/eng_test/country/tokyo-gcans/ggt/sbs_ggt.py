"""sbs_ggt.py -> research1021/replica/cmp/tokyo_* : Tokyo G-Cans vs matched GGT beats (research only, DO NOT UPLOAD).
0.5 s strips: each beat shows 5 frames at entry-0.25 .. entry+1.75 (0.5 s step), ours (top) vs GGT (bottom)."""
import subprocess,numpy as np,os
from PIL import Image,ImageDraw
G="/workspace/next6/eng_test/research1021/ggt_top"; H=os.path.dirname(os.path.abspath(__file__))
K=H+"/tokyo-gcans.mp4"; C="/workspace/next6/eng_test/research1021/replica/cmp"
# (ours entry s, GGT id, GGT entry s (approx, from motion2 measurements), label)
P=[(0.0,"ulmKClgP85g",1.0,"moving wide hook"),(1.01,"yCNSI_EUDow",34.0,"hero prop pop"),(3.43,"mtXDt-TJht4",33.0,"pin on map"),
   (4.25,"ulmKClgP85g",8.0,"neon edge + dim"),(4.83,"ulmKClgP85g",51.0,"number slam"),(6.72,"v-LJaB8y438",69.0,"count-up"),
   (12.13,"yCNSI_EUDow",54.0,"prohibited slash"),(13.9,"mtXDt-TJht4",20.0,"route + avatar"),(16.93,"ulmKClgP85g",29.0,"cloud grow"),
   (17.55,"ulmKClgP85g",50.0,"badge cluster stagger"),(29.0,"f3DnZlduEoE",94.0,"payoff drift")]
W,Hh=216,384
def fr(v,t):
    raw=subprocess.run(["ffmpeg","-v","error","-ss",f"{max(0,t):.3f}","-i",v,"-frames:v","1","-vf",f"scale={W}:{Hh}","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
    return Image.fromarray(np.frombuffer(raw,np.uint8).reshape(Hh,W,3))
off=[-0.25,0.25,0.75,1.25,1.75]; bw=len(off)*W+12; bh=2*Hh+30
cols=2; rows=(len(P)+cols-1)//cols
S=Image.new("RGB",(cols*bw,rows*bh),"black"); d=ImageDraw.Draw(S)
for i,(tk,r,tr,lab) in enumerate(P):
    x=(i%cols)*bw; y=(i//cols)*bh
    d.text((x+4,y+4),f"{lab}: ours {tk}s (top) | GGT {r} {tr}s (bottom) | +-0.25..+1.75 step 0.5",fill="yellow")
    for j,o in enumerate(off):
        S.paste(fr(K,tk+o),(x+j*W,y+18)); S.paste(fr(f"{G}/{r}/ref.mp4",tr+o),(x+j*W,y+18+Hh))
S.save(f"{C}/tokyo_sbs_0p5s_DO_NOT_UPLOAD.jpg",quality=82); print("strip",S.size)
# single-frame overview sheet
S2=Image.new("RGB",(6*(2*W+8),2*(Hh+20)),"black"); d=ImageDraw.Draw(S2)
for i,(tk,r,tr,lab) in enumerate(P[:12]):
    x=(i%6)*(2*W+8); y=(i//6)*(Hh+20)
    S2.paste(fr(K,tk+0.4),(x,y+18)); S2.paste(fr(f"{G}/{r}/ref.mp4",tr+0.4),(x+W,y+18)); d.text((x+3,y+3),lab,fill="yellow")
S2.save(f"{C}/tokyo_sbs_sheet_DO_NOT_UPLOAD.jpg",quality=85); print("sheet",S2.size)
parts=[]
for i,(tk,r,tr,lab) in enumerate(P):
    o=f"/tmp/tk/sbs_{i}.mp4"; parts.append(o)
    subprocess.run(["ffmpeg","-v","error","-y","-ss",str(max(0,tk-0.5)),"-t","2.5","-i",K,"-ss",str(max(0,tr-0.5)),"-t","2.5","-i",f"{G}/{r}/ref.mp4","-filter_complex",
        "[0:v]scale=540:960,fps=30,setsar=1,setpts=2*PTS[a];[1:v]scale=540:960,fps=30,setsar=1,setpts=2*PTS[b];[a][b]hstack,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='"+lab+"  left Tokyo / right "+r+" (ref, research only, 0.5x)':x=14:y=14:fontsize=22:fontcolor=yellow:box=1:boxcolor=black@0.6[v]",
        "-map","[v]","-an","-r","30","-c:v","libx264","-crf","24","-pix_fmt","yuv420p",o],check=True)
open("/tmp/tk/l.txt","w").write("".join(f"file '{p}'\n" for p in parts))
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i","/tmp/tk/l.txt","-c","copy",f"{C}/tokyo_sbs_halfspeed_DO_NOT_UPLOAD.mp4"],check=True); print("mp4 ok")
