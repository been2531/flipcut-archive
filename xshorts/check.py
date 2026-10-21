import subprocess,json,glob,re,sys
from PIL import Image,ImageDraw,ImageFont
F=ImageFont.truetype("/workspace/wt-pair1/video/channel/cta/fonts/Pretendard-Bold.otf",28)
rows=[];sheet=[]
for n in range(1,16):
    p=f"out/ep{n:02d}.mp4"
    try: d=float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p],capture_output=True,text=True).stdout)
    except: rows.append((n,"MISSING"));continue
    r=subprocess.run(["ffmpeg","-i",p,"-af","ebur128=peak=true","-f","null","-"],capture_output=True,text=True).stderr
    I=re.findall(r"I:\s+(-?[\d.]+) LUFS",r)[-1]; pk=re.findall(r"Peak:\s+(-?[\d.]+) dBFS",r)[-1]
    info=json.load(open(f"work/ep{n:02d}/info.json"))
    rows.append((n,f"{d:.2f}s",f"{I} LUFS",f"peak {pk}",f"speed {info['speed']}",f"bed {info['bed_rel_db']} dB","OK" if 25<=d<=29 else "DUR!"))
    fr=[]
    for t in (0.6,d*0.35,d*0.7,d-0.4):
        subprocess.run(["ffmpeg","-v","error","-y","-ss",f"{t:.2f}","-i",p,"-frames:v","1","/tmp/c.png"]);fr.append(Image.open("/tmp/c.png").convert("RGB").resize((270,480)))
    sheet.append(fr)
S=Image.new("RGB",(4*270*2+60,len(sheet)//2*500+520),(30,30,30));dr=ImageDraw.Draw(S)
for i,fr in enumerate(sheet):
    ox=(i%2)*(4*270+60); oy=(i//2)*500
    dr.text((ox+5,oy+2),f"ep{i+1:02d}",font=F,fill=(255,255,0))
    for j,im in enumerate(fr): S.paste(im,(ox+j*270,oy+20))
S.save("out/contact_sheet.png")
for r in rows: print(*r)
