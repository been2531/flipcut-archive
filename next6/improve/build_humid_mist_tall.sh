#!/usr/bin/env bash
# humid-mist (season5, rule-A opener) tall talking-object: Seedream 4.5 plates HU0-HU8 (2880x5120) from new3/img/humid-mist.
# Sneaky Business -20 dB, Supertonic M1 (lowest-crest takes, voice_takes.py 10/17). Fixed gain, no limiter, true peak verified <= -1.8 dBTP.
# Run: KEEP_VOICE=1 bash build_humid_mist_tall.sh   then  cd /workspace/wt-pair1 && npm run -s render -- video/projects/humid-mist/humid-mist-tall.clip.json
set -euo pipefail
PK0=${PK0:--2.6}
R=/workspace/wt-pair1; NI=/workspace/next6/new3/img/humid-mist; O=/workspace/next6/improve/humid-mist; mkdir -p $O $R/video/refs/humid-mist; [[ -f $O/voice.wav ]] || cp /workspace/next6/season5/humid-mist/voice.wav $O/voice.wav
FONT=$R/video/channel/letterbox-layout/fonts/BlackHanSans-Regular.ttf
python3 - "$NI" "$O" "$FONT" <<'PYX'
import sys
from PIL import Image,ImageOps,ImageEnhance,ImageDraw,ImageFont,ImageFilter
import numpy as np
NI,O,fp=sys.argv[1:4];W,H=1080,1200
# per-plate crop: (w = crop width as fraction of source width, cx, cy = crop centre in source fractions); crop height follows the 1080x1200 window
BOX={0:(1.0,0.50,0.45),1:(0.85,0.50,0.42),2:(1.0,0.50,0.50),3:(0.90,0.50,0.45),4:(0.80,0.50,0.38),
     5:(1.0,0.50,0.45),6:(0.90,0.55,0.50),7:(0.85,0.50,0.40),8:(1.0,0.50,0.45)}  # 10/17 19:2x new HU7 (flat navy band below y .72 cropped out) / HU8 (bed bottom third)
GR={8:(0.62,0.65)}  # per-plate navy grade override i:(start,strength)
def prefix(i,im):
    pass
    return im
def fit(i):
    im=Image.open(f"{NI}/HU{i}.png").convert("RGB");im=prefix(i,im)
    im=ImageEnhance.Contrast(im).enhance(1.05)
    z,cx,cy=BOX[i];w=im.width*z;h=w*H/W
    x0=min(max(cx*im.width-w/2,0),im.width-w);y0=min(max(cy*im.height-h/2,0),im.height-h)
    return im.crop((round(x0),round(y0),round(x0+w),round(y0+h))).resize((W,H),Image.Resampling.LANCZOS)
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
LEN=(2.2 2.0 2.1 2.1 2.1 2.1 2.1 2.1 2.2 2.0); MODE=(punch panr in out in panl in panr out out)
: > $O/concat.txt
for i in $(seq 0 9); do kb_clip $O/p$i.png $O/s$i.mp4 ${LEN[$i]} ${MODE[$i]} $O/label.png; echo "file '$O/s$i.mp4'" >> $O/concat.txt; done
ffmpeg -v error -y -f concat -safe 0 -i $O/concat.txt -c:v libx264 -crf 16 -pix_fmt yuv420p -an $O/video.mp4
rm -f $O/mix.wav $O/appr.wav
[[ -n "${KEEP_VOICE:-}" ]] || { echo "KEEP_VOICE=1 required (voice.wav holds the selected takes)"; exit 2; }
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
ding=(np.sin(2*np.pi*1318.5*t(.7))+.5*np.sin(2*np.pi*1975.5*t(.7)))*np.exp(-t(.7)*7)*np.minimum(1,t(.7)/0.015)
sfx=np.zeros(N);vr=rms(v[act])
def put(x,at,db):
    x=x*vr*10**(db/20)/rms(x[np.abs(x)>1e-4]);s=int(at*SR);sfx[s:s+len(x)]+=x[:N-s]
put(whoosh,0.05,-26)
put(ding,2.25,-30)     # HU1 germs
put(whoosh,4.25,-27)   # HU2 pour
mix=v+bed+sfx;mix*=10**(PK/20)/np.abs(mix).max()   # fixed gain to sample peak PK, no limiter
L=lambda x:20*np.log10(rms(x))
print('bed vs voice (speaking) %.1f dB'%(L(bed[act])-L(v[act])))
sf.write(f"{O}/mix.wav",np.stack([mix,mix],1),SR)
PY
}
meas(){ ffmpeg -nostats -hide_banner -i "$1" -af ebur128=peak=true -f null - 2>&1 | python3 -c "
import sys,re;t=sys.stdin.read();I=re.findall(r'I:\s+(-?[\d.]+) LUFS',t)[-1];P=re.findall(r'Peak:\s+(-?[\d.]+) dBFS',t)[-1];print(I,P)"; }
PK=${PK0:--1.8}; WORK=$R/video/refs/humid-mist/humid-mist-tall-work.mp4
for try in 1 2 3 4; do
  mixit $PK
  ffmpeg -v error -y -i $O/video.mp4 -i $O/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -t 21 $WORK
  read I TP < <(meas $WORK); echo "work: $I LUFS / $TP dBTP (sample peak $PK)"
  python3 -c "import sys;sys.exit(0 if float('$TP')<=-1.8 else 1)" && break
  PK=$(python3 -c "print(round($PK-(float('$TP')+1.8)-0.1,2))")
done
python3 -c "import sys;sys.exit(0 if float('$TP')<=-1.8 else 1)" || { echo "FAIL true peak $TP"; exit 3; }
echo OK_HUMID
