"""python3 build_rb.py <ep_build_dir> <slug>  -> renders timeline host/ep/<slug>/timeline.json, mixes, burns captions, QC, contact"""
import sys,json,re,subprocess,os
D,slug=sys.argv[1],sys.argv[2]; KIN="/workspace/wt-pair1/packages/kinetic"; L="/workspace/next6/eng_test/rebuild/lib"
mp=json.load(open(f"{D}/mixplan.json")); MAIN=mp["MAIN"]
if "--skip-video" not in sys.argv:
    subprocess.run(f"cd {KIN} && npx remotion render src/index.ts HostShort {D}/video.mp4 --props='{{\"timeline\":\"host/ep/{slug}/timeline.json\"}}' --muted --concurrency=4 --log=error",shell=True,check=True)
PY="/workspace/venv-supertonic/bin/python"
subprocess.run([PY,f"{L}/mix_rb.py",D,"0"],check=True,capture_output=True)
I0=float(re.findall(r"I:\s+(-?[\d.]+) LUFS",subprocess.run(["ffmpeg","-hide_banner","-nostats","-i",f"{D}/mix.wav","-af","ebur128","-f","null","-"],capture_output=True,text=True).stderr)[-1])
print(subprocess.run([PY,f"{L}/mix_rb.py",D,str(round(-16.9-I0,2))],check=True,capture_output=True,text=True).stdout.strip())
subs=json.load(open(mp["subs"]))
hdr=["[Script Info]","ScriptType: v4.00+","PlayResX: 1080","PlayResY: 1920","WrapStyle: 0","","[V4+ Styles]",
 "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
 "Style: Caption,Black Han Sans,64,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,0,0,0,0,100,100,-1,0,1,7,2,2,120,120,550,1","","[Events]","Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
def tm(x): x=max(0,x); return f"{int(x//3600)}:{int(x%3600//60):02d}:{x%60:05.2f}"
ev=[f"Dialogue: 0,{tm(c['start'])},{tm(min(c['end'],MAIN))},Caption,,0,0,0,,"+re.sub(r"\[\[(.+?)\]\]",r"{\\c&H3C32E8&}\1{\\c&HFFFFFF&}",c["text"]) for c in subs]
open(f"{D}/captions.ass","w").write("\n".join(hdr+ev)+"\n")
fd="/usr/share/fonts/truetype/sand-box/google/Black Han Sans"; out=f"{D}/{slug}.mp4"
subprocess.run(["ffmpeg","-v","error","-y","-i",f"{D}/video.mp4","-i",f"{D}/mix.wav","-map","0:v","-map","1:a","-vf",f"subtitles={D}/captions.ass:fontsdir='{fd}'",
  "-c:v","libx264","-preset","medium","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-b:a","256k","-t",str(MAIN),"-movflags","+faststart",out],check=True)
e=subprocess.run(["ffmpeg","-hide_banner","-nostats","-i",out,"-af","ebur128=peak=true","-f","null","-"],capture_output=True,text=True).stderr
I=float(re.findall(r"I:\s+(-?[\d.]+) LUFS",e)[-1]); P=float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS",e)[-1])
d=float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",out],capture_output=True,text=True).stdout)
res=dict(file=out,dur=d,I=I,TP=P,version="rb1"); json.dump(res,open(f"{D}/result.json","w"),indent=1); print(res)
from PIL import Image,ImageDraw
ts=[0.05]+[round(d*i/17,2) for i in range(1,17)]+[d-0.1]; ims=[]
for i,t in enumerate(ts):
    f=f"/tmp/{slug}_c{i}.jpg"; subprocess.run(["ffmpeg","-v","error","-y","-ss",str(t),"-i",out,"-frames:v","1","-vf","scale=216:384",f],check=True)
    im=Image.open(f); ImageDraw.Draw(im).text((4,4),f"{t:.2f}s",fill=(255,255,0)); ims.append(im)
sh=Image.new("RGB",(216*9,384*2),"white")
for i,im in enumerate(ims): sh.paste(im,((i%9)*216,(i//9)*384))
sh.save(f"{D}/{slug}_contact.jpg",quality=88); print("contact",f"{D}/{slug}_contact.jpg")
