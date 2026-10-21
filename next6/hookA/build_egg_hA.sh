#!/usr/bin/env bash
# rule-A hook rebuild of egg-shell-tall (10/17): plates reordered [2, 1, 0], new line-0 voice spliced (hookA/egg0.wav). Rest identical to improve/build_egg_tall.sh.
set -euo pipefail
R=/workspace/wt-pair1; O=/workspace/next6/hookA/egg; T=/workspace/next6/hookA/egg; mkdir -p $O
cp /workspace/next6/improve/egg-tall/plates/p*.png /workspace/next6/improve/egg-tall/plates/label.png $T/
cp /workspace/next6/improve/egg-tall/plates/p2.png $T/p0.png
cp /workspace/next6/improve/egg-tall/plates/p1.png $T/p1.png
cp /workspace/next6/improve/egg-tall/plates/p0.png $T/p2.png
export KB_W=1080 KB_H=1200; source $R/video/channel/motion/kenburns.sh
LEN=(2.0 2.5 3.3 1.6 1.8 1.8 2.0 1.6 1.4 2.0); MODE=(punch in in punch in in in in in out)
: > $T/concat.txt
for i in $(seq 0 9); do kb_clip $T/p$i.png $T/s$i.mp4 ${LEN[$i]} ${MODE[$i]} $T/label.png; echo "file '$T/s$i.mp4'" >> $T/concat.txt; done
ffmpeg -v error -y -f concat -safe 0 -i $T/concat.txt -c:v libx264 -crf 16 -pix_fmt yuv420p -an $O/video.mp4
# audio: M4 voice + Sneaky Business -19 dB

ffmpeg -v error -y -t 20.5 -i /workspace/next6/lib3/sneaky-business.mp3 -ar 48000 -ac 1 $O/bed.wav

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
put(whoosh,2.0,-26)
put(drip,8.4,-24)
put(whoosh,10.6,-26)
put(drip,17.0,-24)
mix=v+bed+sfx;mix*=10**(-4.5/20)/np.abs(mix).max()
L=lambda x:20*np.log10(rms(x))
print('bed vs voice (speaking) %.1f dB'%(L(bed[act])-L(v[act])))
sf.write(f"{O}/mix.wav",np.stack([mix,mix],1),SR)
PY
ffmpeg -v error -y -i $O/video.mp4 -i $O/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -t 20 $R/video/refs/egg-shell/egg-shell-tall-hA-work.mp4
echo OK_EGG
