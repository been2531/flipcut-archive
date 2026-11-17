#!/usr/bin/env bash
# [TEST] 반창곰 HostShort demo v2 — format A "저지르곰" (EPISODE_STRUCTURE_v1.md). NOT for upload.
# New bear-centric script + Supertonic M1 TTS (voice.wav, made once by supertonic_cues.py; SKIP_TTS=1 default reuse).
# Mix: BGM (multitap appr.wav) -20 dB rel., 2 dB duck, synthesized SFX from the timeline beats, fixed gain (no limiter)
# set so the final file lands at -17 LUFS; true peak must stay <= -1.8 dBTP (checked after render).
set -euo pipefail
R=/workspace/wt-pair1; K=$R/packages/kinetic; EP=$K/public/host/ep/bear-demo-v2; MT=/workspace/next6/improve/multitap-heater
D=/workspace/next6/host/test/bear_demo_v2; T=/workspace/next6/host/test; P=$R/video/projects/bear-demo-v2; mkdir -p $R/video/refs/bear-demo-v2
GAIN_DB=${GAIN_DB:-0}
if [[ ! -f $D/voice.wav || -n "${REDO_TTS:-}" ]]; then
  /workspace/venv-supertonic/bin/python $R/video/channel/voice/supertonic_cues.py $P/bear-demo-v2-tall.voice.json $MT/appr.wav $D/mix_raw.wav \
    --dur 21.0 --bed-rel-db -20 --duck-db 2 --tail-ms 80 --voice M1 --voice-out $D/voice.wav
fi
python3 /workspace/next6/host/tools/envelope.py $D/voice.wav $EP/envelope.json --dur 21
python3 $D/plan_v2.py
if [[ -z "${SKIP_VIDEO:-}" ]]; then
( cd $K && npx remotion render src/index.ts HostShort $D/video.mp4 --props='{"timeline":"host/ep/bear-demo-v2/timeline.json"}' --muted --concurrency=4 --log=error )
fi
/workspace/venv-supertonic/bin/python - $MT $D "$GAIN_DB" <<'PY'
import sys,numpy as np,soundfile as sf
MT,D,GDB=sys.argv[1],sys.argv[2],float(sys.argv[3]);SR=48000;N=21*SR
def box(x,k):
    c=np.cumsum(np.concatenate([[0],x]));h=k//2;i=np.clip(np.arange(len(x))-h,0,len(x));j=np.clip(np.arange(len(x))+k-h,0,len(x));return (c[j]-c[i])/k
v,_=sf.read(f"{D}/voice.wav");v=np.pad(v,(0,N))[:N];b,_=sf.read(f"{MT}/appr.wav");b=np.pad(b,(0,N))[:N]
w=int(.05*SR);e=np.sqrt(box(v**2,w));act=e>0.01*e.max();rms=lambda x:np.sqrt(np.mean(x**2))+1e-12
sp=box(act.astype(float),int(.4*SR))>0;g=box(np.where(sp,10**(-2/20),1.),int(.25*SR))
b*=rms(v[act])*10**(-20/20)/rms(b[act])
f=np.ones(N);f[:int(.3*SR)]=np.linspace(0,1,int(.3*SR));f[-int(.6*SR):]=np.linspace(1,0,int(.6*SR))
bed=b*g*f;t=lambda d:np.arange(int(d*SR))/SR;R=np.random.default_rng(7)
def noise(d,smooth=1):
    n=R.normal(0,1,int(d*SR));return box(n,smooth) if smooth>1 else n
def env(d,a=.005,r=8): x=t(d);return np.minimum(1,x/a)*np.exp(-x*r)
sfx=np.zeros(N);vr=rms(v[act])
def put(x,at,db):
    x=x*vr*10**(db/20)/rms(x[np.abs(x)>1e-4]);s=int(at*SR);sfx[s:s+len(x)]+=x[:N-s]
# library (all synthesized here, no samples)
crackle=noise(.9)*(R.random(int(.9*SR))>0.995)*1.0; crackle=box(crackle,4)+0.15*box(noise(.9),30)*np.sin(np.pi*t(.9)/.9)
x=t(.32);scratch=box(noise(.32),3)*np.sin(2*np.pi*(900-2400*x)*x)*np.sin(np.pi*x/.32)
ding=(np.sin(2*np.pi*1318.5*t(.6))+.5*np.sin(2*np.pi*1975.5*t(.6)))*env(.6,.01,7)
tick=np.sin(2*np.pi*2200*t(.03))*env(.03,.001,120)
thud=np.sin(2*np.pi*(120-180*t(.25))*t(.25))*env(.25,.003,14)
puff=box(noise(.55),18)*env(.55,.01,6)+0.6*np.sin(2*np.pi*(90-60*t(.55))*t(.55))*env(.55,.004,9)
tp=t(.12);pat=np.sin(2*np.pi*(180-500*tp)*tp)*np.exp(-tp*38)*np.minimum(1,tp/.003)+0.25*box(noise(.12),3)*np.exp(-tp*120)
bz=np.sign(np.sin(2*np.pi*190*t(.16)))*env(.16,.003,3);buzz=np.concatenate([bz,np.zeros(int(.06*SR)),bz])*0.5
n=noise(.35);n=n-np.convolve(n,np.ones(40)/40,'same');whoosh=box(n,6)*np.sin(np.pi*t(.35)/.35)**3
sp=sum(np.sin(2*np.pi*fq*t(.5))*env(.5,.002,9)*(t(.5)>dl) for fq,dl in [(2637,0),(3136,.07),(3951,.14)])
click=box(noise(.05),2)*env(.05,.0005,160)+np.sin(2*np.pi*1500*t(.05))*env(.05,.0005,120)
put(crackle,0.0,-30); put(scratch,0.9,-24); put(ding,2.27,-27)
for k in range(10): put(tick,6.42+k*0.06,-33)
put(thud,7.0,-24); put(puff,8.67,-21); put(pat,9.03,-22); put(buzz,11.5,-28)
put(whoosh,13.33,-26); put(whoosh,14.72,-28); put(sp,15.2,-29); put(click,17.22,-24); put(whoosh,17.95,-29)
mix=(v+bed+sfx)*10**(GDB/20)
pk=np.abs(mix).max(); print("mix sample peak %.2f dBFS (gain %+.2f dB)"%(20*np.log10(pk),GDB))
sf.write(f"{D}/mix.wav",np.stack([mix,mix],1),SR,subtype="FLOAT");print("mix ok")
PY
ffmpeg -v error -y -i $D/video.mp4 -i $D/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -t 21 $R/video/refs/bear-demo-v2/bear-demo-v2-tall-work.mp4
cd $R && npm run -s render -- video/projects/bear-demo-v2/bear-demo-v2-tall.clip.json | tee $D/render.log
OUT=$(sed -n 's/^✔ \(.*\.mp4\)$/\1/p' $D/render.log | tail -1); cp "$OUT" $T/bear_demo_v2.mp4
ffmpeg -hide_banner -nostats -i $T/bear_demo_v2.mp4 -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|Peak):" | tr -s ' '
echo OK_BEAR_DEMO_V2
