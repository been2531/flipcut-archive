"""qc_gt.py <mp4> <episode_dir> [scenes.json]
Template QC: motion/static %, visual-change interval, loudness, Hangul OCR, loop seam, per-second sharpness
(Laplacian variance on the full-res luma, caption band masked) vs references, contact sheet, side-by-side vs the
benchmark (GeoGlobeTales xAiHu447QUg) + B1v3 baseline.  Writes measure.json, sharpness.json, contact.jpg, compare_vs_refs.jpg."""
import sys, os, json, subprocess, numpy as np
TPL = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TPL)
from fc_paths import REMAKE_GEO3D, ENG_TEST, REMAKE
sys.path.insert(0, REMAKE_GEO3D)
from PIL import Image, ImageDraw, ImageFont
import importlib.util
_QC_PY = os.path.join(REMAKE_GEO3D, "qc.py")
spec = importlib.util.spec_from_file_location("qcm", _QC_PY)
src = open(_QC_PY).read().split("m=dict(file=vid")[0]
src="\n".join(l for l in src.splitlines() if not l.startswith("vid,D="))
QC={}; exec(src+"\n",QC)        # reuse dur/motion/loud/grab only
vid,D=os.path.abspath(sys.argv[1]),os.path.abspath(sys.argv[2]); slug=os.path.basename(D.rstrip("/"))
BENCH = os.path.join(ENG_TEST, "research1021", "benchmark", "xAiHu447QUg.mp4")
B1 = os.path.join(REMAKE, "b1v3", "b1v3.mp4")
SC=f"{D}/_qc_scratch"; os.makedirs(SC,exist_ok=True)
FONT=ImageFont.truetype("/usr/share/fonts/truetype/sand-box/google/Poppins/Poppins-SemiBold.ttf",22)
def frame_gray(f,t,w=1080,h=1920):
    raw=subprocess.run(["ffmpeg","-v","error","-ss",f"{t:.3f}","-i",f,"-frames:v","1","-vf",f"scale={w}:{h}:flags=bicubic,format=gray","-f","rawvideo","-"],capture_output=True).stdout
    return np.frombuffer(raw,np.uint8).reshape(h,w).astype(np.float32)
def lapvar(g):
    l=(-4*g[1:-1,1:-1]+g[:-2,1:-1]+g[2:,1:-1]+g[1:-1,:-2]+g[1:-1,2:])
    m=np.ones_like(l,bool); H=l.shape[0]; m[int(H*0.62):int(H*0.73)]=False   # mask the caption band (text is always sharp)
    return float(l[m].var())
def sharp_series(f,step=1.0):
    d=QC["dur"](f); return [(round(t,2),round(lapvar(frame_gray(f,t)),1)) for t in np.arange(0.3,d-0.2,step)]
m=dict(file=vid,dur=round(QC["dur"](vid),3),motion=QC["motion"](vid),loudness=QC["loud"](vid))
r=subprocess.run(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height,bit_rate,r_frame_rate:format=bit_rate","-of","json",vid],capture_output=True,text=True)
pj=json.loads(r.stdout); m["video"]=dict(w=pj["streams"][0]["width"],h=pj["streams"][0]["height"],fps=pj["streams"][0]["r_frame_rate"],mbps=round(int(pj["format"]["bit_rate"])/1e6,2))
hs=subprocess.run(["/usr/bin/python3", os.path.join(REMAKE, "hscan", "scan.py"), vid, slug + "_gt"], capture_output=True, text=True).stdout.strip()
m["hangul_ocr"]=hs.splitlines()[0] if hs else "?"
# loop seam: first vs last frame difference relative to typical 1-frame motion
a=frame_gray(vid,0.0,270,480); b=frame_gray(vid,m["dur"]-0.04,270,480); c=frame_gray(vid,0.5,270,480)
m["loop_seam"]=dict(first_vs_last_mad=round(float(np.abs(a-b).mean()),2),first_vs_0p5s_mad=round(float(np.abs(a-c).mean()),2))
# sharpness
S=dict(episode=sharp_series(vid))
S["b1v3_baseline"]=sharp_series(B1,2.0); S["benchmark_xAiHu447QUg_upscaled_from_360p"]=sharp_series(BENCH,2.0)
ep=np.array([v for _,v in S["episode"]]); base=np.median([v for _,v in S["b1v3_baseline"]])
floor=0.5*base; med=float(np.median(ep))
soft=[(t,v) for t,v in S["episode"] if v<floor or v<0.35*med]
S["summary"]=dict(episode_median=round(med,1),episode_min=round(float(ep.min()),1),b1v3_median=round(float(base),1),
                  benchmark_median=round(float(np.median([v for _,v in S["benchmark_xAiHu447QUg_upscaled_from_360p"]])),1),
                  soft_floor=round(floor,1),soft_seconds=soft,
                  note="Laplacian variance of full-res luma (caption band masked). Benchmark is a 360x640 download, upscaled -> its value is a floor, not a target.")
json.dump(S,open(f"{D}/sharpness.json","w"),indent=1)
m["sharpness"]=S["summary"]
m["ref_benchmark_motion"]=QC["motion"](BENCH)
json.dump(m,open(f"{D}/measure.json","w"),indent=1); print(json.dumps(m,indent=1))
# contact sheet
du=m["dur"]; ts=np.arange(0.0,du-0.05,1.2); cols=7; w=216; h=384; rows=int(np.ceil(len(ts)/cols))
sheet=Image.new("RGB",(cols*w,rows*(h+28)),(16,16,20)); dr=ImageDraw.Draw(sheet)
for i,t in enumerate(ts):
    im=QC["grab"](vid,t,w); x=(i%cols)*w; y=(i//cols)*(h+28); sheet.paste(im,(x,y+28)); dr.text((x+6,y+2),f"{t:4.1f}s",font=FONT,fill=(255,210,80))
sheet.save(f"{D}/contact.jpg",quality=88)
fr=[0.0,0.06,0.14,0.22,0.30,0.38,0.46,0.54,0.62,0.70,0.78,0.86,0.94,0.995]; w=170; h=302
rowsd=[(slug+" (new)",vid,du),("GeoGlobeTales benchmark xAiHu447QUg",BENCH,QC["dur"](BENCH)),("B1v3 baseline",B1,QC["dur"](B1))]
Sx=Image.new("RGB",(len(fr)*w+250,len(rowsd)*(h+10)+10),(16,16,20)); dr=ImageDraw.Draw(Sx)
for r_,(nm,f,d) in enumerate(rowsd):
    y=10+r_*(h+10); dr.text((8,y+h/2-30),"\n".join([nm[i:i+18] for i in range(0,len(nm),18)]),font=FONT,fill=(255,255,255))
    for i,q in enumerate(fr):
        t=min(d-0.1,q*d); Sx.paste(QC["grab"](f,t,w),(250+i*w,y)); dr.text((250+i*w+4,y+4),f"{t:.1f}s",font=FONT,fill=(255,210,80))
Sx.save(f"{D}/compare_vs_refs.jpg",quality=88)
print("sheets written")
