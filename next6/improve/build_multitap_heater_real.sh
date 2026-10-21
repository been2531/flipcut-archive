#!/usr/bin/env bash
# multitap-heater B arm (A/B format test, 2026-10-17): PHOTOREALISTIC plates MR0-MR8 from new3/img/multitap-heater-real.
# Identical to build_multitap_heater_tall.sh except: real images (ImageOps.fit, no character crops), 'AI 재현 이미지' label,
# same voice.wav as A (never re-synthesised), Sneaky Business -20 dB, ~-17 LUFS, true peak <= -1.8 dBTP verified, no limiter.
# Run: bash build_multitap_heater_real.sh   (optional TAKES=1 runs voice_takes.py once on the copied voice; never two Supertonic jobs at once)
set -euo pipefail
S=multitap-heater; R=/workspace/wt-pair1; NI=${NI_OVERRIDE:-/workspace/next6/new3/img/$S-real}; O=/workspace/next6/improve/$S-real
P=$R/video/projects/$S-real; REF=$R/video/refs/$S-real; mkdir -p $O $P $REF
for i in $(seq 0 8); do [[ -f $NI/MR$i.png ]] || { echo "MISSING $NI/MR$i.png — generate images first (image_requests_real.md)"; exit 2; }; done
# same voice as the character version: A's final voice if built, else the season5 master
if [[ ! -f $O/voice.wav ]]; then
  if [[ -f /workspace/next6/improve/$S/voice.wav ]]; then cp /workspace/next6/improve/$S/voice.wav $O/voice.wav
  else cp /workspace/next6/season5/$S/voice.wav $O/voice.wav; fi
fi
# project files: same subs/voice cues as A, clip.json pointed at the -real work file
cp $R/video/projects/$S/$S-tall.subs.json $P/$S-real-tall.subs.json
cp $R/video/projects/$S/$S-tall.voice.json $P/$S-real-tall.voice.json
python3 - $R/video/projects/$S/$S-tall.clip.json $P/$S-real-tall.clip.json $S <<'PYC'
import json,sys
c=json.load(open(sys.argv[1]));s=sys.argv[3]
c['slug']=f'{s}-real-tall';c['source']=f'../../refs/{s}-real/{s}-real-tall-work.mp4'
c['subtitles']=f'{s}-real-tall.subs.json';c['audioNote']=f'Build: /workspace/next6/improve/build_{s.replace("-","_")}_real.sh (A/B arm B, realistic)'
json.dump(c,open(sys.argv[2],'w'),ensure_ascii=False,indent=1)
PYC
if [[ -n "${TAKES:-}" ]]; then /workspace/venv-supertonic/bin/python /workspace/next6/improve/tools/voice_takes.py $P/$S-real-tall.voice.json $O/voice.wav --dur 21 --takes 4; fi
FONT=$R/video/channel/letterbox-layout/fonts/BlackHanSans-Regular.ttf
python3 - "$NI" "$O" "$FONT" <<'PYX'
import sys
from PIL import Image,ImageOps,ImageEnhance,ImageDraw,ImageFont
import numpy as np
NI,O,fp=sys.argv[1:4];W,H=1080,1200
CY={i:0.45 for i in range(9)}; CY.update({0:0.5,1:0.65,4:0.68,8:0.75})   # 10/20 regenerated plates: MR1 strip, MR4 arm+strip, MR8 lower-left plug in frame   # vertical crop centre per plate (focal point is upper-middle); tune after viewing plates
GR={4:(0.80,0.5),8:(0.82,0.45)}                           # per-plate navy grade override i:(start,strength) if a bright prop sits behind captions
def fit(i):
    im=Image.open(f"{NI}/MR{i}.png").convert("RGB")
    return ImageOps.fit(ImageEnhance.Contrast(im).enhance(1.05),(W,H),Image.Resampling.LANCZOS,centering=(0.5,CY[i]))
def grade(im,i):
    st,k=GR.get(i,(0.70,0.55))
    a=np.asarray(im).astype(float);h=a.shape[0];r=np.clip((np.arange(h)-st*h)/((1-st)*h),0,1)[:,None,None]*k
    a=a*(1-r)+np.array([8,14,34])*r;return Image.fromarray(a.astype("uint8"))
for i in range(9): grade(fit(i),i).save(f"{O}/p{i}.png")
ImageEnhance.Brightness(grade(fit(8),8)).enhance(0.6).save(f"{O}/p9.png")   # CTA bg darkened
lab=Image.new("RGBA",(W,H),(0,0,0,0))
ImageDraw.Draw(lab).text((W-24,40),"AI 재현 이미지",font=ImageFont.truetype(fp,26),fill=(200,200,204,255),anchor="rt",stroke_width=2,stroke_fill=(0,0,0,255))
lab.save(f"{O}/label.png")
PYX
export KB_W=1080 KB_H=1200; source $R/video/channel/motion/kenburns.sh
LEN=(2.2 2.0 2.1 2.1 2.1 2.1 2.1 2.1 2.2 2.0); MODE=(punch panr punch out in panl in panr out out)
: > $O/concat.txt
for i in $(seq 0 9); do kb_clip $O/p$i.png $O/s$i.mp4 ${LEN[$i]} ${MODE[$i]} $O/label.png; echo "file '$O/s$i.mp4'" >> $O/concat.txt; done
ffmpeg -v error -y -f concat -safe 0 -i $O/concat.txt -c:v libx264 -crf 16 -pix_fmt yuv420p -an $O/video.mp4
rm -f $O/mix.wav $O/appr.wav
ffmpeg -v error -y -t 21.5 -i /workspace/next6/lib3/sneaky-business.mp3 -ar 48000 -ac 1 $O/appr.wav
mixit(){ /workspace/venv-supertonic/bin/python - $O "$1" <<'PY'
import sys,numpy as np,soundfile as sf
O=sys.argv[1];PK=float(sys.argv[2]);SR=48000;N=21*SR
def box(x,k):
    c=np.cumsum(np.concatenate([[0],x]));h=k//2;i=np.clip(np.arange(len(x))-h,0,len(x));j=np.clip(np.arange(len(x))+k-h,0,len(x));return (c[j]-c[i])/k
v,_=sf.read(f"{O}/voice.wav");v=np.pad(v,(0,N))[:N];b,_=sf.read(f"{O}/appr.wav");b=np.pad(b,(0,N))[:N]
w=int(.05*SR);e=np.sqrt(box(v**2,w));act=e>0.01*e.max();rms=lambda x:np.sqrt(np.mean(x**2))+1e-12
sp=box(act.astype(float),int(.4*SR))>0;g=box(np.where(sp,10**(-2/20),1.),int(.25*SR))
b*=rms(v[act])*10**(-20/20)/rms(b[act])
f=np.ones(N);f[:int(.3*SR)]=np.linspace(0,1,int(.3*SR));f[-int(.6*SR):]=np.linspace(1,0,int(.6*SR))
bed=b*g*f
t=lambda d:np.arange(int(d*SR))/SR
rng=np.random.default_rng(7);n=rng.normal(0,1,int(.35*SR));
k=np.ones(40)/40;n=n-np.convolve(n,k,'same');env=np.sin(np.pi*t(.35)/.35)**3;whoosh=box(n,6)*env
sfx=np.zeros(N);vr=rms(v[act])
def put(x,at,db):
    x=x*vr*10**(db/20)/rms(x[np.abs(x)>1e-4]);s=int(at*SR);sfx[s:s+len(x)]+=x[:N-s]
cr=np.sin(2*np.pi*420*t(.18))*np.exp(-t(.18)*14)*np.minimum(1,t(.18)/.008)
put(whoosh,0.05,-26)
put(cr,4.15,-27)      # MR2 scorched socket
put(whoosh,10.45,-26) # MR5 daisy chain
mix=v+bed+sfx;mix*=10**(PK/20)/np.abs(mix).max()   # fixed gain to sample peak PK, no limiter
L=lambda x:20*np.log10(rms(x))
print('bed vs voice (speaking) %.1f dB'%(L(bed[act])-L(v[act])))
sf.write(f"{O}/mix.wav",np.stack([mix,mix],1),SR)
PY
}
meas(){ ffmpeg -nostats -hide_banner -i "$1" -af ebur128=peak=true -f null - 2>&1 | python3 -c "
import sys,re;t=sys.stdin.read();I=re.findall(r'I:\s+(-?[\d.]+) LUFS',t)[-1];P=re.findall(r'Peak:\s+(-?[\d.]+) dBFS',t)[-1];print(I,P)"; }
PK=-1.8; WORK=$REF/$S-real-tall-work.mp4
for try in 1 2 3 4; do
  mixit $PK
  ffmpeg -v error -y -i $O/video.mp4 -i $O/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -t 21 $WORK
  read I TP < <(meas $WORK); echo "work: $I LUFS / $TP dBTP (sample peak $PK)"
  if python3 -c "import sys;sys.exit(0 if float('$TP')<=-1.8 else 1)"; then break; fi
  PK=$(python3 -c "print(round($PK-(float('$TP')+1.8)-0.1,2))")
done
python3 -c "import sys;sys.exit(0 if float('$TP')<=-1.8 else 1)" || { echo "FAIL true peak $TP > -1.8"; exit 3; }
# captions/title bar/CTA render (same renderer as A)
cd $R && npm run -s render -- video/projects/$S-real/$S-real-tall.clip.json --date=${DATE:-2026-10-18}
OUT=$R/video/out/${DATE:-2026-10-18}/$S-real-tall/$S-real-tall.mp4
read I TP < <(meas $OUT); echo "FINAL $OUT: $I LUFS / $TP dBTP"
python3 -c "import sys;sys.exit(0 if float('$TP')<=-1.8 else 1)" || { echo "FAIL final true peak $TP > -1.8 (lower PK and rebuild)"; exit 4; }
echo OK_MULTITAP_REAL
