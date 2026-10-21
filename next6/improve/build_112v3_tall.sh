#!/usr/bin/env bash
# app-112 v3 with tall window (1080x1200 source, style.window="tall"). Rebuilds plates from originals.
set -euo pipefail
R=/workspace/wt-pair1; S=$R/video/refs/app-112/src; O=/workspace/next6/improve/tall; mkdir -p $O
FONT=$R/video/channel/letterbox-layout/fonts/BlackHanSans-Regular.ttf
python3 - "$S" "$O" "$FONT" <<'PY'
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance
src,o,fp=sys.argv[1:4]; W,H=1080,1200
f=lambda s: ImageFont.truetype(fp,s)
def ai(n,cy=0.5):
    im=Image.open(f"{src}/ai-0{n}.png").convert("RGB")
    return ImageOps.fit(ImageEnhance.Contrast(im).enhance(1.1),(W,H),Image.Resampling.LANCZOS,centering=(0.5,cy))
FG,MUTED,CYAN=(245,245,247),(150,150,154),(0,235,255)
def center(d,t,y,size,fill):
    fo=f(size)
    while d.textlength(t,font=fo)>W-100 and size>30: size-=6; fo=f(size)
    b=d.textbbox((0,0),t,font=fo); d.text(((W-(b[2]-b[0]))/2-b[0],y),t,font=fo,fill=fill,stroke_width=4,stroke_fill=(0,0,0))
STY={"label":(40,MUTED),"big":(150,FG),"sub":(64,CYAN),"src":(34,MUTED)}; GAP={"label":70,"big":190,"sub":100,"src":60}
def card(bg,lines,name):
    im=ImageEnhance.Brightness(bg).enhance(0.3); d=ImageDraw.Draw(im)
    tot=sum(GAP[k] for _,k in lines)+40*(len(lines)-1); y=(H-tot)/2-60  # sit above caption zone
    for t,k in lines: center(d,t,y,*STY[k]); y+=GAP[k]+40
    im.save(f"{o}/{name}.png")
ai(2).save(f"{o}/hack.png")
ImageOps.fit(Image.open(f"{src}/store_delete.png").convert("RGB"),(W,H),Image.Resampling.LANCZOS,centering=(0.5,0.573)).save(f"{o}/store.png")
ai(3).save(f"{o}/hand.png")  # store_delete.png = text painted out from store_delete_orig.png
card(ai(2),[["의심해서 건 전화도","label"],["112·1332","big"],["사기범에게 연결","sub"],["금융위원회·금감원","src"]],"card1")
card(ai(3),[["의심되면","label"],["전원 OFF","big"],["비행기모드 → 통신사 매장","sub"],["금융위원회·금감원","src"]],"card2")
lab=Image.new("RGBA",(W,H),(0,0,0,0))
ImageDraw.Draw(lab).text((W-24,40),"AI 재현 이미지",font=f(26),fill=(200,200,204,255),anchor="rt",stroke_width=2,stroke_fill=(0,0,0,255))
lab.save(f"{o}/label.png")
PY
# phone UI at 1500 tall canvas, same 1.45x as v2, crop 1200 around the phone
( cd $O && sed -e '/^from PIL import Image as I$/,$d' /workspace/next6/app112/phone2.py > ph.py && cat >> ph.py <<'PX'
call("1332","연결된 상대: 사기범",red=True,out="call1332.png")
call("1332","다른 전화 · 통화 중 00:05",out="callsafe.png")
def airplane(out="air.png"):
    im,d,px,py,pw,ph=base()
    # control-centre tile: one big orange airplane-mode toggle, no words
    tx,ty,ts=W/2-110,py+200,220
    d.rounded_rectangle((tx,ty,tx+ts,ty+ts),56,fill=(255,149,0))
    cx_,cy_=W/2,ty+ts/2; s_=1.0
    body=[(cx_-8,cy_-80),(cx_+8,cy_-80),(cx_+10,cy_-20),(cx_+75,cy_+15),(cx_+75,cy_+32),(cx_+10,cy_+12),(cx_+8,cy_+55),(cx_+30,cy_+72),(cx_+30,cy_+84),(cx_,cy_+75),(cx_-30,cy_+84),(cx_-30,cy_+72),(cx_-8,cy_+55),(cx_-10,cy_+12),(cx_-75,cy_+32),(cx_-75,cy_+15),(cx_-10,cy_-20)]
    d.polygon(body,fill=(255,255,255))
    for i in range(4):
        x=px+50+i*72; d.rounded_rectangle((x,py+470,x+52,py+522),16,fill=(52,52,58))
    im.save(out)
airplane()
PX
python3 ph.py && python3 - <<'PY'
from PIL import Image as I
for n in ["call2.png","sms.png","call1332.png","air.png","callsafe.png"]:
    im=I.open(n); im=im.resize((int(im.width*1.25),int(im.height*1.25)),I.Resampling.LANCZOS)
    # phone (740px * 1.25 = 925) sits high: its bottom ends ~1000px into the 1200 window, clear of the caption zone
    py=int((1500-740)/2*1.25); x=(im.width-1080)//2; y=py-50
    im.crop((x,y,x+1080,y+1200)).save(n)
    continue
    im.crop((x,y,x+1080,y+1200)).save(n)
PY
)
export KB_W=1080 KB_H=1200; source $R/video/channel/motion/kenburns.sh
vclip(){ ffmpeg -v error -y -ss $1 -t $2 -i $S/clip1.mp4 -i $O/label.png -filter_complex "[0:v]fps=30,scale=1080:-2:flags=lanczos,crop=1080:1200,setsar=1[m];[m][1:v]overlay=0:0,format=yuv420p" -an -c:v libx264 -crf 16 -pix_fmt yuv420p $3; }
kb_clip $O/call2.png $O/s0.mp4 2.4 punch
kb_clip $O/sms.png   $O/s1.mp4 1.8 in
kb_clip $O/hack.png  $O/s2.mp4 2.0 in $O/label.png
vclip 0.0 2.0 $O/s3.mp4
kb_clip $O/call1332.png $O/s4.mp4 2.2 punch
kb_clip $O/hand.png  $O/s5.mp4 2.0 in $O/label.png
kb_clip $O/air.png $O/s6.mp4 2.0 punch
kb_clip $O/store.png $O/s7.mp4 1.8 card $O/label.png  # slight push-in 1.00->1.04
kb_clip $O/callsafe.png $O/s8.mp4 1.8 in
kb_clip $O/hack.png  $O/s9.mp4 2.0 out $O/label.png
: > $O/concat.txt; for i in $(seq 0 9); do echo "file '$O/s$i.mp4'" >> $O/concat.txt; done
ffmpeg -v error -y -f concat -safe 0 -i $O/concat.txt -c:v libx264 -crf 16 -pix_fmt yuv420p -an $O/video.mp4
ffmpeg -v error -y -i $O/video.mp4 -i /workspace/next6/improve/mix_appr.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -t 20 $R/video/refs/app-112/app-112-v3-tall-work.mp4
echo OK
