"""sbs_ggt.py -> qc/sbs_vs_ggt_top_DO_NOT_UPLOAD.jpg/.mp4: Korea ggt3 vs top GGT shorts (research only, never uploaded) at matching playbook beats"""
import subprocess,numpy as np,os
from PIL import Image,ImageDraw
G="/workspace/next6/eng_test/research1021/ggt_top"; K="/workspace/next6/eng_test/country/korea-shelters/korea-shelters.mp4"; Q=os.path.dirname(os.path.abspath(__file__))+"/qc"
P=[(0.7,"ulmKClgP85g",1.0,"R1 moving wide hook"),(5.0,"ulmKClgP85g",8.0,"R8/R10 neon edge + dim"),(7.8,"v-LJaB8y438",69.0,"R20 count-up"),
   (12.2,"ulmKClgP85g",53.0,"R11 prohibited slash"),(15.2,"ulmKClgP85g",50.5,"R11 badge cluster"),(26.6,"yCNSI_EUDow",34.0,"R16 hero prop + badges"),
   (30.6,"mtXDt-TJht4",33.0,"R11 pin on map"),(34.0,"mtXDt-TJht4",20.0,"R12 route + avatar"),(36.8,"mtXDt-TJht4",21.5,"R20 big number"),(44.3,"f3DnZlduEoE",94.0,"R5 payoff drift")]
def fr(v,t,w=360,h=640):
    raw=subprocess.run(["ffmpeg","-v","error","-ss",str(t),"-i",v,"-frames:v","1","-vf",f"scale={w}:{h}","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
    return Image.fromarray(np.frombuffer(raw,np.uint8).reshape(h,w,3))
cw=2*360+10; S=Image.new("RGB",(5*cw,2*(640+26)),"black"); d=ImageDraw.Draw(S)
for i,(tk,r,tr,lab) in enumerate(P):
    x=(i%5)*cw; y=(i//5)*(640+26)
    S.paste(fr(K,tk),(x,y+26)); S.paste(fr(f"{G}/{r}/ref.mp4",tr),(x+360,y+26))
    d.text((x+4,y+6),f"{lab}: Korea {tk}s | {r} {tr}s",fill="yellow")
S.save(f"{Q}/sbs_vs_ggt_top_DO_NOT_UPLOAD.jpg",quality=85); print("jpg",S.size)
parts=[]
for i,(tk,r,tr,lab) in enumerate(P):
    o=f"/tmp/k4/sbs_{i}.mp4"; parts.append(o)
    subprocess.run(["ffmpeg","-v","error","-y","-ss",str(max(0,tk-0.6)),"-t","1.6","-i",K,"-ss",str(max(0,tr-0.6)),"-t","1.6","-i",f"{G}/{r}/ref.mp4","-filter_complex",
        "[0:v]scale=540:960,fps=30,setsar=1[a];[1:v]scale=540:960,fps=30,setsar=1[b];[a][b]hstack,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='"+lab.replace(":","\\:")+"   left Korea ggt3 / right "+r+" (ref, research only)':x=14:y=14:fontsize=22:fontcolor=yellow:box=1:boxcolor=black@0.6[v]",
        "-map","[v]","-an","-c:v","libx264","-crf","24","-pix_fmt","yuv420p",o],check=True)
open("/tmp/k4/sbs_list.txt","w").write("".join(f"file '{p}'\n" for p in parts))
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i","/tmp/k4/sbs_list.txt","-c","copy",f"{Q}/../../../../research1021/replica/cmp/korea_ggt3_sbs_vs_ggt_top_DO_NOT_UPLOAD.mp4"],check=True); print("mp4 ok")
