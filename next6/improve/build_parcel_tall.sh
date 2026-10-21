#!/usr/bin/env bash
# parcel-sms tall talking-phone — reuse refund phone plates (NO Higgsfield credits).
set -euo pipefail
for n in s0 s2b s3 s4 s5 s5b s6 s6b s7 s8; do
  f=/workspace/next6/improve/newimg/new-$n.png
  [[ -s $f ]] && cp -f $f /workspace/wt-pair1/video/refs/parcel-sms/src/new-$n.png
done
R=/workspace/wt-pair1; S=$R/video/refs/parcel-sms/src; O=/workspace/next6/improve/parcel; mkdir -p $O
FONT=$R/video/channel/letterbox-layout/fonts/BlackHanSans-Regular.ttf
python3 - "$S" "$O" "$FONT" <<'PY'
import sys,os
from PIL import Image,ImageOps,ImageEnhance,ImageDraw,ImageFont
S,O,fp=sys.argv[1:4];W,H=1080,1200
def fit(path,cy=0.5,zoom=1.0,cx=0.5):
    im=Image.open(path).convert("RGB")
    if zoom>1:
        w,h=im.size;nw,nh=int(w/zoom),int(h/zoom);x=int((w-nw)*cx);y=int((h-nh)*cy);im=im.crop((x,y,x+nw,y+nh))
    return ImageOps.fit(ImageEnhance.Contrast(im).enhance(1.05),(W,H),Image.Resampling.LANCZOS,centering=(cx,cy))
# Scene map (danger-first, one idea each):
# 0 hook mid-harm | 1 SMS envelope | 2 smishing reveal | 3 malware app icon
# 4 stop-link | 5 alert siren | 6 official shield | 7 block unknown | 8 trash link | 9 CTA
fit(f"{S}/new-s0.png",cy=0.42).save(f"{O}/p0.png")          # danger in progress (hooked)
fit(f"{S}/new-s5b.png",cy=0.47).save(f"{O}/p1.png")         # envelope SMS "배송 취소"
fit(f"{S}/new-s2b.png",cy=0.47).save(f"{O}/p2.png")         # smishing reveal (hook bubble)
fit(f"{S}/new-s6b.png",cy=0.40).save(f"{O}/p3.png")         # malware/phishing app
fit(f"{S}/new-s4.png",cy=0.30).save(f"{O}/p4.png")          # stop — no links
fit(f"{S}/new-s3.png",cy=0.38).save(f"{O}/p5.png")          # alert (peak season)
fit(f"{S}/new-s7.png",cy=0.42).save(f"{O}/p6.png")          # official app / shield
# p7 overwritten below with zoomed block gesture
fit(f"{S}/new-s6b.png",cy=0.40).save(f"{O}/p7.png")
fit(f"{S}/new-s8.png",cy=0.55).save(f"{O}/p8.png")          # delete / trash link
fit(f"{S}/ai-03.png",cy=0.55).save(f"{O}/p9.png")           # CTA bg
lab=Image.new("RGBA",(W,H),(0,0,0,0))
ImageDraw.Draw(lab).text((W-24,40),"AI 재현 이미지",font=ImageFont.truetype(fp,26),fill=(200,200,204,255),anchor="rt",stroke_width=2,stroke_fill=(0,0,0,255))
lab.save(f"{O}/label.png")
PY
# fix p7 properly (overwrite any partial)
python3 - <<'PY'
from PIL import Image,ImageOps,ImageEnhance
import os
S="/workspace/wt-pair1/video/refs/parcel-sms/src"; O="/workspace/next6/improve/parcel"; W,H=1080,1200
def fit(path,cy=0.5):
    im=Image.open(path).convert("RGB")
    return ImageOps.fit(ImageEnhance.Contrast(im).enhance(1.05),(W,H),Image.Resampling.LANCZOS,centering=(0.5,cy))
# block unknown: phone blocking phishing app icon
src = f"{S}/new-s6b.png" if os.path.exists(f"{S}/new-s6b.png") else f"{S}/new-s6.png"
# Use a slightly different crop than p3: more zoom on blocking gesture
im=Image.open(src).convert("RGB")
w,h=im.size; nw,nh=int(w/1.15),int(h/1.15); x=int((w-nw)*0.45); y=int((h-nh)*0.38)
ImageOps.fit(ImageEnhance.Contrast(im.crop((x,y,x+nw,y+nh))).enhance(1.05),(W,H),Image.Resampling.LANCZOS).save(f"{O}/p7.png")
print("p7 ok")
PY
export KB_W=1080 KB_H=1200; source $R/video/channel/motion/kenburns.sh
LEN=(2.2 2.0 2.0 2.2 2.0 2.0 2.0 2.0 1.6 2.0); MODE=(punch in punch in in in in in in out)
: > $O/concat.txt
for i in $(seq 0 9); do kb_clip $O/p$i.png $O/s$i.mp4 ${LEN[$i]} ${MODE[$i]} $O/label.png; echo "file '$O/s$i.mp4'" >> $O/concat.txt; done
ffmpeg -v error -y -f concat -safe 0 -i $O/concat.txt -c:v libx264 -crf 16 -pix_fmt yuv420p -an $O/video.mp4
# audio: voice (cues 1-9, CTA silent) + Apprehensive at Best 1:09 at -19 dB + quiet SFX
rm -f $O/voice.wav $O/mix.wav $O/appr.wav $O/mix_raw.wav
ffmpeg -v error -y -ss 69 -t 20.5 -i /workspace/next6/lib2/9-apprehensive.mp3 -ar 48000 -ac 1 $O/appr.wav
/workspace/venv-supertonic/bin/python $R/video/channel/voice/supertonic_cues.py $R/video/projects/parcel-sms/parcel-sms-tall.voice.json $O/appr.wav $O/mix_raw.wav \
  --dur 20.0 --bed-rel-db -19 --duck-db 2 --tail-ms 80 --voice M1 --voice-out $O/voice.wav
/workspace/venv-supertonic/bin/python - $O <<'PY'
import sys,numpy as np,soundfile as sf
O=sys.argv[1];SR=48000;N=20*SR
def box(x,k):
    c=np.cumsum(np.concatenate([[0],x]));h=k//2;i=np.clip(np.arange(len(x))-h,0,len(x));j=np.clip(np.arange(len(x))+k-h,0,len(x));return (c[j]-c[i])/k
v,_=sf.read(f"{O}/voice.wav");v=np.pad(v,(0,N))[:N];b,_=sf.read(f"{O}/appr.wav");b=np.pad(b,(0,N))[:N]
w=int(.05*SR);e=np.sqrt(box(v**2,w));act=e>0.01*e.max();rms=lambda x:np.sqrt(np.mean(x**2))+1e-12
sp=box(act.astype(float),int(.4*SR))>0;g=box(np.where(sp,10**(-2/20),1.),int(.25*SR))
b*=rms(v[act])*10**(-18/20)/rms(b[act])
f=np.ones(N);f[:int(.3*SR)]=np.linspace(0,1,int(.3*SR));f[-int(.6*SR):]=np.linspace(1,0,int(.6*SR))
bed=b*g*f
t=lambda d:np.arange(int(d*SR))/SR
ding=(np.sin(2*np.pi*1318.5*t(.7))+.5*np.sin(2*np.pi*1975.5*t(.7)))*np.exp(-t(.7)*7)
ding*=np.minimum(1,t(.7)/0.015)
rng=np.random.default_rng(7);n=rng.normal(0,1,int(.35*SR));
k=np.ones(40)/40;n=n-np.convolve(n,k,'same');env=np.sin(np.pi*t(.35)/.35)**3;whoosh=box(n,6)*env
sfx=np.zeros(N);vr=rms(v[act])
def put(x,at,db):
    x=x*vr*10**(db/20)/rms(x[np.abs(x)>1e-4]);s=int(at*SR);sfx[s:s+len(x)]+=x[:N-s]
put(ding,2.2,-19)
for at in (4.05,12.25): put(whoosh,at,-25)
mix=v+bed+sfx;mix*=10**(-1.5/20)/np.abs(mix).max()
L=lambda x:20*np.log10(rms(x))
print('bed vs voice (speaking) %.1f dB'%(L(bed[act])-L(v[act])))
sf.write(f"{O}/mix.wav",np.stack([mix,mix],1),SR)
PY
ffmpeg -v error -y -i $O/video.mp4 -i $O/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -t 20 $R/video/refs/parcel-sms/parcel-sms-tall-work.mp4
echo OK_PARCEL
