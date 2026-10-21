#!/usr/bin/env bash
# rule-A hook rebuild of tentstove-tall (10/17): plates reordered [2, 1, 0], new line-0 voice spliced (hookA/tent0.wav). Rest identical to improve/build_tentstove_tall.sh.
set -euo pipefail
R=/workspace/wt-pair1; O=/workspace/next6/hookA/tent; T=/workspace/next6/hookA/tent; mkdir -p $O
cp /workspace/next6/improve/tentstove/p*.png /workspace/next6/improve/tentstove/label.png $T/
cp /workspace/next6/improve/tentstove/p2.png $T/p0.png
cp /workspace/next6/improve/tentstove/p1.png $T/p1.png
cp /workspace/next6/improve/tentstove/p0.png $T/p2.png
export KB_W=1080 KB_H=1200; source $R/video/channel/motion/kenburns.sh
LEN=(2.2 2.0 2.1 2.1 2.1 2.1 2.1 2.1 2.2 2.0); MODE=(punch in in punch in in in in in out)
: > $O/concat.txt
for i in $(seq 0 9); do kb_clip $O/p$i.png $O/s$i.mp4 ${LEN[$i]} ${MODE[$i]} $O/label.png; echo "file '$O/s$i.mp4'" >> $O/concat.txt; done
ffmpeg -v error -y -f concat -safe 0 -i $O/concat.txt -c:v libx264 -crf 16 -pix_fmt yuv420p -an $O/video.mp4
# audio: voice (cues 1-9, CTA silent) + Sneaky Business at at -20 dB + quiet SFX


ffmpeg -v error -y -t 21.5 -i /workspace/next6/lib3/sneaky-business.mp3 -ar 48000 -ac 1 $O/appr.wav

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
put(cr,1.95,-27)
put(whoosh,4.25,-26)
mix=v+bed+sfx;mix*=10**(-1.5/20)/np.abs(mix).max()
L=lambda x:20*np.log10(rms(x))
print('bed vs voice (speaking) %.1f dB'%(L(bed[act])-L(v[act])))
sf.write(f"{O}/mix.wav",np.stack([mix,mix],1),SR)
PY
ffmpeg -v error -y -i $O/video.mp4 -i $O/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -t 21 $R/video/refs/tentstove/tentstove-tall-hA-work.mp4
echo OK_MOMPHONE
