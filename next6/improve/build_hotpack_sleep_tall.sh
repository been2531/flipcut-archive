#!/usr/bin/env bash
# hotpack-sleep (season5, rule-A opener) tall talking-phone: Seedream plates MP0-MP8 from new3/img/mask. Sneaky Business -20 dB, Supertonic M1.
set -euo pipefail
R=/workspace/wt-pair1; NI=/workspace/next6/new3/img/hotpack-sleep; O=/workspace/next6/improve/hotpack-sleep; mkdir -p $O $R/video/refs/hotpack-sleep; [[ -f $O/voice.wav ]] || cp /workspace/next6/season5/hotpack-sleep/voice.wav $O/voice.wav
FONT=$R/video/channel/letterbox-layout/fonts/BlackHanSans-Regular.ttf
python3 - "$NI" "$O" "$FONT" <<'PYX'
import sys
from PIL import Image,ImageOps,ImageEnhance,ImageDraw,ImageFont
NI,O,fp=sys.argv[1:4];W,H=1080,1200
CY={i:0.55 for i in range(9)}
def fit(i):
    im=Image.open(f"{NI}/HO{i}.png").convert("RGB")
    return ImageOps.fit(ImageEnhance.Contrast(im).enhance(1.05),(W,H),Image.Resampling.LANCZOS,centering=(0.5,CY[i]))
import numpy as np
GR={7:(0.68,0.80,0.14)}   # HO7: glowing heating pad sits behind the caption -> stronger navy grade (start, strength)
def grade(im,i=None):
    s0,k,sp=GR.get(i,(0.70,0.55,0.30))
    a=np.asarray(im).astype(float);h=a.shape[0];r=np.clip((np.arange(h)-s0*h)/(sp*h),0,1)[:,None,None]*k
    a=a*(1-r)+np.array([8,14,34])*r;return Image.fromarray(a.astype("uint8"))
for i in range(9): grade(fit(i),i).save(f"{O}/p{i}.png")
ImageEnhance.Brightness(grade(fit(8))).enhance(0.6).save(f"{O}/p9.png")   # CTA bg darkened
lab=Image.new("RGBA",(W,H),(0,0,0,0))
ImageDraw.Draw(lab).text((W-24,40),"AI 재현 이미지",font=ImageFont.truetype(fp,26),fill=(200,200,204,255),anchor="rt",stroke_width=2,stroke_fill=(0,0,0,255))
lab.save(f"{O}/label.png")
PYX
export KB_W=1080 KB_H=1200; source $R/video/channel/motion/kenburns.sh
LEN=(2.2 2.0 2.1 2.1 2.1 2.1 2.1 2.1 2.2 2.0); MODE=(punch in in punch in in in in in out)
: > $O/concat.txt
for i in $(seq 0 9); do kb_clip $O/p$i.png $O/s$i.mp4 ${LEN[$i]} ${MODE[$i]} $O/label.png; echo "file '$O/s$i.mp4'" >> $O/concat.txt; done
ffmpeg -v error -y -f concat -safe 0 -i $O/concat.txt -c:v libx264 -crf 16 -pix_fmt yuv420p -an $O/video.mp4
# audio: voice (cues 1-9, CTA silent) + Sneaky Business at at -20 dB + quiet SFX
rm -f $O/mix.wav $O/appr.wav
[[ -n "${KEEP_VOICE:-}" ]] || rm -f $O/voice.wav $O/mix_raw.wav
ffmpeg -v error -y -t 21.5 -i /workspace/next6/lib3/sneaky-business.mp3 -ar 48000 -ac 1 $O/appr.wav
[[ -n "${KEEP_VOICE:-}" ]] || /workspace/venv-supertonic/bin/python $R/video/channel/voice/supertonic_cues.py $R/video/projects/hotpack-sleep/hotpack-sleep-tall.voice.json $O/appr.wav $O/mix_raw.wav \
  --dur 21.0 --bed-rel-db -20 --duck-db 2 --tail-ms 80 --voice M1 --voice-out $O/voice.wav
/workspace/venv-supertonic/bin/python - $O <<'PY'
import sys,numpy as np,soundfile as sf
O=sys.argv[1];SR=48000;N=21*SR
def box(x,k):
    c=np.cumsum(np.concatenate([[0],x]));h=k//2;i=np.clip(np.arange(len(x))-h,0,len(x));j=np.clip(np.arange(len(x))+k-h,0,len(x));return (c[j]-c[i])/k
v,_=sf.read(f"{O}/voice.wav");v=np.pad(v,(0,N))[:N];b,_=sf.read(f"{O}/appr.wav");b=np.pad(b,(0,N))[:N]
w=int(.05*SR);e=np.sqrt(box(v**2,w));act=e>0.01*e.max();rms=lambda x:np.sqrt(np.mean(x**2))+1e-12
sp=box(act.astype(float),int(.4*SR))>0;g=box(np.where(sp,10**(-2/20),1.),int(.25*SR))
b*=rms(v[act])*10**(-20/20)/rms(b[act])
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
cr=np.sin(2*np.pi*420*t(.18))*np.exp(-t(.18)*14)*np.minimum(1,t(.18)/.008)
put(whoosh,0.05,-26)
put(whoosh,6.25,-26)  # HO3 저온화상 reveal (glow ring)
put(cr,14.65,-27)     # HO7 heating pad cut
mix=v+bed+sfx;mix*=10**(-1.8/20)/np.abs(mix).max()  # -1.8 sample peak so AAC true peak stays <= -1.5
L=lambda x:20*np.log10(rms(x))
print('bed vs voice (speaking) %.1f dB'%(L(bed[act])-L(v[act])))
sf.write(f"{O}/mix.wav",np.stack([mix,mix],1),SR)
PY
ffmpeg -v error -y -i $O/video.mp4 -i $O/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -t 21 $R/video/refs/hotpack-sleep/hotpack-sleep-tall-work.mp4
echo OK_HOTPACK
