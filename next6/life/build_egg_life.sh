#!/usr/bin/env bash
# egg-shell-talk2 in tall window (1080x1200 plates, straight edge) + life-BGM candidates. Preview only.
set -euo pipefail
R=/workspace/wt-pair1; SRC=$R/video/refs/egg-shell/src; O=/workspace/next6/life; T=$O/plates; mkdir -p $T
FONT=$R/video/channel/letterbox-layout/fonts/BlackHanSans-Regular.ttf
python3 - "$SRC" "$T" "$FONT" <<'PY'
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance
src,t,fp=sys.argv[1:4]; W,H=1080,1200
f=lambda s: ImageFont.truetype(fp,s)
def fit(im,cy): return ImageOps.fit(ImageEnhance.Contrast(im).enhance(1.05),(W,H),Image.Resampling.LANCZOS,centering=(0.5,cy))
e1,e2,e3=(Image.open(f"{src}/egg_talk{n}.png").convert("RGB") for n in (1,2,3))
fit(e1,0.70).save(f"{t}/t1.png"); fit(e2,0.68).save(f"{t}/t2.png"); fit(e3,0.32).save(f"{t}/t3.png")
fit(e1.crop((120,1100,1320,2400)),0.6).save(f"{t}/t1b.png"); fit(e3.crop((0,1200,1440,2560)),0.45).save(f"{t}/t3b.png")
ai=lambda n: ImageOps.fit(ImageEnhance.Contrast(Image.open(f"{src}/ai-0{n}.png").convert("RGB")).enhance(1.1),(W,H),Image.Resampling.LANCZOS)
ai(1).save(f"{t}/01-ai.png"); ai(2).save(f"{t}/02-ai.png")
lab=Image.new("RGBA",(W,H),(0,0,0,0)); ImageDraw.Draw(lab).text((W-24,40),"AI 재현 이미지",font=f(26),fill=(200,200,204,255),anchor="rt",stroke_width=2,stroke_fill=(0,0,0,255)); lab.save(f"{t}/label.png")
FG,MUTED,CYAN=(245,245,247),(150,150,154),(0,235,255)
STY={"label":(40,MUTED),"big":(150,FG),"sub":(64,CYAN),"src":(34,MUTED)}; GAP={"label":70,"big":190,"sub":100,"src":60}
def center(d,s,y,size,fill):
    fo=f(size)
    while d.textlength(s,font=fo)>W-100 and size>30: size-=6; fo=f(size)
    b=d.textbbox((0,0),s,font=fo); d.text(((W-(b[2]-b[0]))/2-b[0],y),s,font=fo,fill=fill,stroke_width=4,stroke_fill=(0,0,0))
def card(bg,lines,name):
    im=ImageEnhance.Brightness(bg).enhance(0.3); d=ImageDraw.Draw(im)
    tot=sum(GAP[k] for _,k in lines)+40*(len(lines)-1); y=(H-tot)/2-170
    for s,k in lines: center(d,s,y,*STY[k]); y+=GAP[k]+40
    im.save(f"{t}/{name}.png")
card(ai(2),[("추석 뒤 한 주 만에","label"),("93.7% 증가","big"),("살모넬라 환자 275명","sub"),("질병관리청","src")],"03-card")
card(ai(3),[("달걀 만진 뒤","label"),("손 씻기","big"),("날재료 도마는 따로","sub"),("질병관리청·식약처","src")],"05-card")
PY
export KB_W=1080 KB_H=1200; source $R/video/channel/motion/kenburns.sh
FILES=(t1 t2 03-card 03-card 02-ai t3b 05-card 01-ai t1b t3 t2)
HOLDS=(2.6 2.6 2.2 2.2 2.4 2.4 2.2 2.0 1.8 1.6 2.0)
MODES=(punch in card in in panl card out in in out)
CARD=" 2 3 6 "; : > $T/concat.txt
for i in "${!FILES[@]}"; do ov="$T/label.png"; [[ "$CARD" == *" $i "* ]] && ov=""
  kb_clip "$T/${FILES[$i]}.png" "$T/f$i.mp4" "${HOLDS[$i]}" "${MODES[$i]}" $ov; echo "file '$T/f$i.mp4'" >> $T/concat.txt; done
ffmpeg -v error -y -f concat -safe 0 -i $T/concat.txt -c:v libx264 -crf 16 -pix_fmt yuv420p -an $O/video.mp4
echo VIDEO_OK
