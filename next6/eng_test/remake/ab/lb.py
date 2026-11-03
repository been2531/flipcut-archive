"""letterbox re-render (no title, no source line): work mp4 (1080x1200 + final mix) -> 1080x1920 empty bars + own ASS captions in safe area"""
import sys,json,re,subprocess
sys.path.insert(0,"/workspace/lean_main/next6/eng_test/remake")
name,work,subs,dur=sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4])
D=f"/workspace/lean_main/next6/eng_test/remake/ab/{name}"; import os; os.makedirs(D,exist_ok=True)
hdr=["[Script Info]","ScriptType: v4.00+","PlayResX: 1080","PlayResY: 1920","WrapStyle: 0","",
 "[V4+ Styles]","Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
 "Style: Caption,Black Han Sans,64,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,0,0,0,0,100,100,-1,0,1,7,2,2,120,120,550,1","",
 "[Events]","Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
def tm(x): x=max(0,x); h=int(x//3600); m=int(x%3600//60); s=x%60; return f"{h}:{m:02d}:{s:05.2f}"
ev=[]
for c in json.load(open(subs)):
    t=re.sub(r"\[\[(.+?)\]\]",r"{\\c&H3C32E8&}\1{\\c&HFFFFFF&}",c["text"])
    ev.append(f"Dialogue: 0,{tm(c['start'])},{tm(c['end'])},Caption,,0,0,0,,{t}")
open(f"{D}/captions.ass","w").write("\n".join(hdr+ev)+"\n")
fd="/usr/share/fonts/truetype/sand-box/google/Black Han Sans"; out=f"{D}/{name}_nt.mp4"
subprocess.run(["ffmpeg","-v","error","-y","-i",work,"-vf",f"scale=1080:1200,pad=1080:1920:0:360:black,subtitles={D}/captions.ass:fontsdir='{fd}'",
  "-c:v","libx264","-preset","medium","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-b:a","256k","-t",str(dur),"-movflags","+faststart",out],check=True)
e=subprocess.run(["ffmpeg","-hide_banner","-nostats","-i",out,"-af","ebur128=peak=true","-f","null","-"],capture_output=True,text=True).stderr
I=float(re.findall(r"I:\s+(-?[\d.]+) LUFS",e)[-1]); P=float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS",e)[-1])
d=float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",out],capture_output=True,text=True).stdout)
res=dict(file=out,dur=d,I=I,TP=P); json.dump(res,open(f"{D}/result.json","w")); print(res)
# contact: 12 evenly spaced frames
ts=[0.05]+[round(d*i/11,2) for i in range(1,11)]+[d-0.3]
from PIL import Image,ImageDraw
ims=[]
for i,t in enumerate(ts):
    f=f"/tmp/{name}_c{i}.jpg"; subprocess.run(["ffmpeg","-v","error","-y","-ss",str(t),"-i",out,"-frames:v","1","-vf","scale=270:480",f],check=True)
    im=Image.open(f); ImageDraw.Draw(im).text((4,4),f"{t:.2f}s",fill=(255,255,0)); ims.append(im)
sheet=Image.new("RGB",(270*6,480*2),"white")
for i,im in enumerate(ims): sheet.paste(im,((i%6)*270,(i//6)*480))
sheet.save(f"{D}/{name}_contact.jpg",quality=88); print("contact",f"{D}/{name}_contact.jpg")
