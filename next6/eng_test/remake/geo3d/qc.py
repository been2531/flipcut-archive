"""qc.py <mp4> <slug_dir> — motion metrics, loudness, contact sheet, side-by-side vs references, OCR hangul scan.
Writes <dir>/measure.json, contact.jpg, compare_vs_refs.jpg."""
import sys,os,json,re,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont
vid,D=os.path.abspath(sys.argv[1]),os.path.abspath(sys.argv[2]); slug=os.path.basename(D.rstrip("/"))
R="/workspace/next6/eng_test/research1021/vids"
REFS=[("Tibet (GeoGlobeTales, 33M)",f"{R}/yCNSI_EUDow.mp4"),("Tornado shelter (Zack D. Films, 31M)",f"{R}/WUfJ7Ph7D44.mp4")]
FONT=ImageFont.truetype("/usr/share/fonts/truetype/sand-box/google/Poppins/Poppins-SemiBold.ttf",22)
def dur(f): return float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f],capture_output=True,text=True).stdout)
def motion(f):
    W,H,FPS=45,80,6
    tmp=f"/tmp/qc_{os.getpid()}.mp4"; subprocess.run(["ffmpeg","-v","error","-y","-i",f,"-vf","scale=360:640","-c:v","libx264","-b:v","450k","-an",tmp],check=True)
    raw=subprocess.run(['ffmpeg','-v','error','-i',tmp,'-vf',f'fps={FPS},scale={W}:{H},format=gray','-f','rawvideo','-'],capture_output=True).stdout
    a=np.frombuffer(raw,np.uint8).reshape(-1,H,W).astype(float); d=np.abs(np.diff(a,axis=0)).mean(axis=(1,2)); du=len(a)/FPS
    ev=[];last=-9
    for i,v in enumerate(d):
        t=(i+1)/FPS
        if v>10 and t-last>0.5: ev.append(round(t,1)); last=t
    run=best=0
    for v in d: run=run+1 if v<0.8 else 0; best=max(best,run)
    # shot/visual-change proxy: frame diff peaks > 4 separated by >=0.6 s
    ch=[];last=-9
    for i,v in enumerate(d):
        t=(i+1)/FPS
        if v>4 and t-last>=0.6: ch.append(round(t,1)); last=t
    os.remove(tmp)
    return dict(dur=round(du,2),events_gt10=len(ev),mean_motion=round(d.mean(),2),still_frac=round(float((d<0.8).mean()),3),longest_still_s=round(best/FPS,2),
                motion_first2s=round(float(d[:2*FPS].mean()),2),changes_gt4=len(ch),sec_per_change=round(du/max(1,len(ch)),2))
def loud(f):
    r=subprocess.run(["ffmpeg","-nostats","-i",f,"-af","ebur128=peak=true","-f","null","-"],capture_output=True,text=True).stderr
    return dict(I=float(re.findall(r"I:\s+(-?[\d.]+) LUFS",r)[-1]),TP=float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS",r)[-1]),LRA=float(re.findall(r"LRA:\s+(-?[\d.]+) LU",r)[-1]))
def grab(f,t,w=270):
    tmp=f"/tmp/qcg_{os.getpid()}.png"; subprocess.run(["ffmpeg","-v","error","-y","-ss",f"{t:.3f}","-i",f,"-frames:v","1","-vf",f"scale={w}:-2",tmp],check=True)
    im=Image.open(tmp).convert("RGB"); return im
m=dict(file=vid,motion=motion(vid),loudness=loud(vid),dur=round(dur(vid),3))
# hangul OCR
hs=subprocess.run([sys.executable if False else "/usr/bin/python3","/workspace/lean_main/next6/eng_test/remake/hscan/scan.py",vid,slug],capture_output=True,text=True).stdout.strip()
m["hangul_ocr"]=hs.splitlines()[0] if hs else "?"
for nm,f in REFS[:1]: m["ref_"+nm.split()[0]]=motion(f)
json.dump(m,open(f"{D}/measure.json","w"),indent=1); print(json.dumps(m,indent=1))
# contact sheet: every 1.2 s, 7 columns
du=m["dur"]; ts=np.arange(0.0,du-0.05,1.2); cols=7; w=216; h=384; rows=int(np.ceil(len(ts)/cols))
sheet=Image.new("RGB",(cols*w,rows*(h+28)),(16,16,20)); dr=ImageDraw.Draw(sheet)
for i,t in enumerate(ts):
    im=grab(vid,t,w); x=(i%cols)*w; y=(i//cols)*(h+28); sheet.paste(im,(x,y+28)); dr.text((x+6,y+2),f"{t:4.1f}s",font=FONT,fill=(255,210,80))
sheet.save(f"{D}/contact.jpg",quality=88)
# side-by-side: same relative positions
fr=[0.0,0.08,0.2,0.33,0.45,0.58,0.7,0.82,0.94,0.995]; w=200; h=356
rows=[(f"{slug}",vid,du)]+[(nm,f,dur(f)) for nm,f in REFS]
S=Image.new("RGB",(len(fr)*w+250,len(rows)*(h+10)+10),(16,16,20)); dr=ImageDraw.Draw(S)
for r,(nm,f,d) in enumerate(rows):
    y=10+r*(h+10); dr.text((8,y+h/2-30),"\n".join([nm[i:i+18] for i in range(0,len(nm),18)]),font=FONT,fill=(255,255,255))
    for i,q in enumerate(fr):
        t=min(d-0.1,q*d); S.paste(grab(f,t,w),(250+i*w,y)); dr.text((250+i*w+4,y+4),f"{t:.1f}s",font=FONT,fill=(255,210,80))
S.save(f"{D}/compare_vs_refs.jpg",quality=88)
print("sheets written")
