#!/usr/bin/env bash
# flu-insure tall talking-thermometer (~20s). Stand-ins auto-replace when fluimg/flu-n2.png, flu-n5.png exist.
set -euo pipefail
R=/workspace/wt-pair1; SRC=/workspace/next6/improve/fluimg; O=/workspace/next6/improve/flu-tall; T=$O/plates; mkdir -p $T
FONT=$R/video/channel/letterbox-layout/fonts/BlackHanSans-Regular.ttf
python3 - "$SRC" "$T" "$FONT" <<'PY'
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance
src,t,fp=sys.argv[1:4]; W,H=1080,1200
def fit(im,cy=0.5,zoom=1.0,cx=0.5):
    if zoom>1:
        w,h=im.size;nw,nh=int(w/zoom),int(h/zoom);x=int((w-nw)*cx);y=int((h-nh)*cy);im=im.crop((x,y,x+nw,y+nh))
    return ImageOps.fit(ImageEnhance.Contrast(im).enhance(1.05),(W,H),Image.Resampling.LANCZOS,centering=(cx,cy))
import os
N="/workspace/next6/improve/fluimg"
def L(n): return Image.open(f"{N}/{n}.png").convert("RGB")
def grad(im):
    import numpy as np
    a=np.asarray(im).astype(float); y=np.arange(H)[:,None,None]/H
    g=1-0.6*np.clip((y-0.72)/0.2,0,1); return Image.fromarray((a*g).clip(0,255).astype("uint8"))
def stand(tag,fb,cy):
    p=f"{N}/{tag}.png"
    if os.path.exists(p): return grad(fit(L(tag),cy=0.45))
    im=fit(L(fb),cy=cy); d=ImageDraw.Draw(im); d.rectangle((0,300,W,420),fill=(255,0,200))
    d.text((W//2,360),f"[{tag} STAND-IN]",font=ImageFont.truetype(fp,64),fill="white",anchor="mm"); return im
grad(fit(L("flu-s0"),cy=0.45)).save(f"{t}/p0.png")        # hook: feverish thermometer glowing hot
fit(L("flu-s1"),cy=0.45).save(f"{t}/p1.png")        # 38도 + cough under blanket
stand("flu-n2","flu-s1",0.45).save(f"{t}/p2.png")  # [NEW] waiting for test result (hourglass)
fit(L("flu-s2"),cy=0.45).save(f"{t}/p3.png")        # viruses swarming = 유행주의보
fit(L("flu-s3"),cy=0.45).save(f"{t}/p4.png")        # calendar = 9월 11일
stand("flu-n5","flu-s4",0.45).save(f"{t}/p5.png")  # [NEW] symptoms alone are enough (no test kit)
fit(L("flu-s4"),cy=0.45).save(f"{t}/p6.png")        # antiviral molecule = 건강보험 적용
fit(L("flu-s6"),cy=0.45).save(f"{t}/p7.png")        # shield over high-risk silhouettes
fit(L("flu-s5"),cy=0.45).save(f"{t}/p8.png")        # clinic door = 병원 가
fit(L("flu-n9" if os.path.exists(f"{N}/flu-n9.png") else "flu-s7"),cy=0.45).save(f"{t}/p9.png")        # CTA wave
lab=Image.new("RGBA",(W,H),(0,0,0,0))
ImageDraw.Draw(lab).text((W-24,40),"AI 재현 이미지",font=ImageFont.truetype(fp,26),fill=(200,200,204,255),anchor="rt",stroke_width=2,stroke_fill=(0,0,0,255))
lab.save(f"{t}/label.png")
print("plates ok")
PY
export KB_W=1080 KB_H=1200; source $R/video/channel/motion/kenburns.sh
LEN=(2.2 2.0 2.0 2.2 2.0 2.2 2.0 2.0 1.4 2.0); MODE=(punch in in punch in in in in in out)
: > $T/concat.txt
for i in $(seq 0 9); do kb_clip $T/p$i.png $T/s$i.mp4 ${LEN[$i]} ${MODE[$i]} $T/label.png; echo "file '$T/s$i.mp4'" >> $T/concat.txt; done
ffmpeg -v error -y -f concat -safe 0 -i $T/concat.txt -c:v libx264 -crf 16 -pix_fmt yuv420p -an $O/video.mp4
# audio: M4 voice + Sneaky Business -19 dB
rm -f $O/voice.wav $O/mix.wav $O/bed.wav $O/mix_raw.wav
ffmpeg -v error -y -t 20.5 -i /workspace/next6/lib3/sneaky-business.mp3 -ar 48000 -ac 1 $O/bed.wav
/workspace/venv-supertonic/bin/python $R/video/channel/voice/supertonic_cues.py $R/video/projects/flu-insure/flu-insure-tall.voice.json $O/bed.wav $O/mix_raw.wav \
  --dur 20.0 --bed-rel-db -19 --duck-db 2 --tail-ms 80 --voice M1 --voice-out $O/voice.wav
/workspace/venv-supertonic/bin/python - $O <<'PY'
import sys,numpy as np,soundfile as sf
O=sys.argv[1];SR=48000;N=20*SR
def box(x,k):
    c=np.cumsum(np.concatenate([[0],x]));h=k//2;i=np.clip(np.arange(len(x))-h,0,len(x));j=np.clip(np.arange(len(x))+k-h,0,len(x));return (c[j]-c[i])/k
v,_=sf.read(f"{O}/voice.wav");v=np.pad(v,(0,N))[:N];b,_=sf.read(f"{O}/bed.wav");b=np.pad(b,(0,N))[:N]
w=int(.05*SR);e=np.sqrt(box(v**2,w));act=e>0.01*e.max();rms=lambda x:np.sqrt(np.mean(x**2))+1e-12
sp=box(act.astype(float),int(.4*SR))>0;g=box(np.where(sp,10**(-2/20),1.),int(.25*SR))
b*=rms(v[act])*10**(-18/20)/rms(b[act])
f=np.ones(N);f[:int(.3*SR)]=np.linspace(0,1,int(.3*SR));f[-int(.6*SR):]=np.linspace(1,0,int(.6*SR))
bed=b*g*f
t=lambda d:np.arange(int(d*SR))/SR
rng=np.random.default_rng(11);n=rng.normal(0,1,int(.28*SR));
k=np.ones(40)/40;n=n-np.convolve(n,k,'same');env=np.sin(np.pi*t(.28)/.28)**3;whoosh=box(n,6)*env
# soft water-ish drip for wash beats
drip=np.sin(2*np.pi*880*t(.12))*np.exp(-t(.12)*18)*np.minimum(1,t(.12)/0.01)
sfx=np.zeros(N);vr=rms(v[act])
def put(x,at,db):
    x=x*vr*10**(db/20)/(rms(x[np.abs(x)>1e-4]));s=int(at*SR);sfx[s:s+len(x)]+=x[:N-s]
put(whoosh,6.2,-26)
put(whoosh,10.6,-26)
put(drip,16.6,-25)
mix=v+bed+sfx;mix*=10**(-1.5/20)/np.abs(mix).max()
L=lambda x:20*np.log10(rms(x))
print('bed vs voice (speaking) %.1f dB'%(L(bed[act])-L(v[act])))
sf.write(f"{O}/mix.wav",np.stack([mix,mix],1),SR)
PY
ffmpeg -v error -y -i $O/video.mp4 -i $O/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -t 20 $R/video/refs/flu-insure/flu-insure-tall-work.mp4
echo OK_FLU
