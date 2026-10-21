#!/usr/bin/env bash
# [TEST] 반창곰 HostShort demo on the multitap-heater voice/script. NOT for upload. Reads improve/multitap-heater/{voice,appr}.wav (read-only).
# Same mix recipe as build_multitap_heater_tall.sh (BGM -20 dB rel., 2 dB duck, quiet SFX, fixed gain to -1.8 dBFS sample peak, no limiter)
# + a soft "pat" SFX when band-aids slap on. Then the unchanged ffmpeg renderer with loopEnd + sourceLine.
set -euo pipefail
R=/workspace/wt-pair1; K=$R/packages/kinetic; EP=$K/public/host/ep/bear-demo; MT=/workspace/next6/improve/multitap-heater
D=/workspace/next6/host/test/bear_demo; T=/workspace/next6/host/test; mkdir -p $D $R/video/refs/bear-demo
python3 /workspace/next6/host/tools/envelope.py $MT/voice.wav $EP/envelope.json --dur 21
python3 /workspace/next6/host/tools/host_timeline.py $R/video/projects/bear-demo/bear-demo-tall.subs.json $EP/plan.yaml $EP/timeline.json
( cd $K && npx remotion render src/index.ts HostShort $D/video.mp4 --props='{"timeline":"host/ep/bear-demo/timeline.json"}' --muted --concurrency=4 --log=error )
# band-aid slap times (s) from the timeline: cue start + bandaidAt (8f) whenever the count rises (+5f per extra one)
PATS=$(python3 -c "
import json;t=json.load(open('$EP/timeline.json'));p=0;o=[]
for c in t['cues']:
    b=c.get('bandaids',0) if not c.get('full') else 0
    for k in range(p,b): o.append((c['start']+c.get('bandaidAt',8)+(k-p)*5)/30)
    p=b
print(','.join('%.3f'%x for x in o))")
echo "band-aid pats at: $PATS"
/workspace/venv-supertonic/bin/python - $MT $D "$PATS" <<'PY'
import sys,numpy as np,soundfile as sf
MT,D,PATS=sys.argv[1:4];SR=48000;N=21*SR
def box(x,k):
    c=np.cumsum(np.concatenate([[0],x]));h=k//2;i=np.clip(np.arange(len(x))-h,0,len(x));j=np.clip(np.arange(len(x))+k-h,0,len(x));return (c[j]-c[i])/k
v,_=sf.read(f"{MT}/voice.wav");v=np.pad(v,(0,N))[:N];b,_=sf.read(f"{MT}/appr.wav");b=np.pad(b,(0,N))[:N]
w=int(.05*SR);e=np.sqrt(box(v**2,w));act=e>0.01*e.max();rms=lambda x:np.sqrt(np.mean(x**2))+1e-12
sp=box(act.astype(float),int(.4*SR))>0;g=box(np.where(sp,10**(-2/20),1.),int(.25*SR))
b*=rms(v[act])*10**(-20/20)/rms(b[act])
f=np.ones(N);f[:int(.3*SR)]=np.linspace(0,1,int(.3*SR));f[-int(.6*SR):]=np.linspace(1,0,int(.6*SR))
bed=b*g*f;t=lambda d:np.arange(int(d*SR))/SR
rng=np.random.default_rng(7);n=rng.normal(0,1,int(.35*SR));k=np.ones(40)/40;n=n-np.convolve(n,k,'same');env=np.sin(np.pi*t(.35)/.35)**3;whoosh=box(n,6)*env
sfx=np.zeros(N);vr=rms(v[act])
def put(x,at,db):
    x=x*vr*10**(db/20)/rms(x[np.abs(x)>1e-4]);s=int(at*SR);sfx[s:s+len(x)]+=x[:N-s]
put(whoosh,0.05,-26)
# "pat": short low thump + tiny sticky click
tp=t(.12);pat=np.sin(2*np.pi*(180-500*tp)*tp)*np.exp(-tp*38)*np.minimum(1,tp/.003)
cl=box(np.random.default_rng(3).normal(0,1,len(tp)),3)*np.exp(-tp*120);pat=pat+0.25*cl
for at in [float(x) for x in PATS.split(",") if x]: put(pat,at,-24)
mix=v+bed+sfx;mix*=10**(-1.8/20)/np.abs(mix).max()
sf.write(f"{D}/mix.wav",np.stack([mix,mix],1),SR);print("mix ok")
PY
ffmpeg -v error -y -i $D/video.mp4 -i $D/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -t 21 $R/video/refs/bear-demo/bear-demo-tall-work.mp4
cd $R && npm run -s render -- video/projects/bear-demo/bear-demo-tall.clip.json | tee $D/render.log
OUT=$(sed -n 's/^✔ \(.*\.mp4\)$/\1/p' $D/render.log | tail -1); cp "$OUT" $T/bear_demo_final.mp4
ffmpeg -hide_banner -nostats -i $T/bear_demo_final.mp4 -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|Peak):" | tr -s ' '
echo OK_BEAR_DEMO
