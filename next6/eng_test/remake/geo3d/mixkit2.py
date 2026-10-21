"""mixkit2 — stereo mixer v2 (enable with music.json {"mixer":"v2"}).
Real recorded CC0/PD SFX from sfxlib/clean/<name>_<n>.wav: random variant, ±2 st pitch, ±2 dB gain, constant-power pan
(short UI sounds ±0.15 random; whooshes sweep ±0.4), levels set relative to voice PEAKS per class (AUDIO.md),
stereo music bed (db relative to speech RMS, ducked), limiter, loudness loop to -17 LUFS with true peak <= -1.8 dBTP.
Event = [t, name, d(, pan)]: |d|<=8 is a dB offset on the class level; old absolute values (<-8) are ignored."""
import sys,os,json,re,subprocess,numpy as np,soundfile as sf
SR=48000; B=sys.argv[1]; LIB=os.environ.get("FC_SFXLIB","/workspace/next6/eng_test/sfxlib/clean")
TL=json.load(open(f"{B}/timeline.json")); EVS=json.load(open(f"{B}/sfx.json")); MU=json.load(open(f"{B}/music.json"))
TOT=TL["total"]; N=int(round(TOT*SR)); Rg=np.random.default_rng(MU.get("seed",7))
def box(x,k):
    c=np.cumsum(np.concatenate([[0],x]));h=k//2;i=np.clip(np.arange(len(x))-h,0,len(x));j=np.clip(np.arange(len(x))+k-h,0,len(x));return (c[j]-c[i])/k
rms=lambda x:np.sqrt(np.mean(x**2))+1e-12
v=np.zeros(N)
for k,(a,b) in TL["lines"].items():
    x,sr=sf.read(f"{TL['ep']}/tts/{k}_c.wav"); assert sr==SR
    if x.ndim>1: x=x.mean(1)
    s=int(round(a*SR)); v[s:s+len(x)]+=x[:max(0,N-s)]
w=int(.05*SR); e=np.sqrt(box(v**2,w)); act=e>0.01*e.max(); vr=rms(v[act]); vpk=np.percentile(e[act],95)
# ---- music (stereo)
tmp=f"{B}/music_src2.wav"; _tp=float(MU.get("tempo",1.0))      # opt-in: music.json "tempo" (e.g. 0.956 = 92->88 BPM, pitch kept)
subprocess.run(["ffmpeg","-y","-v","error","-ss",str(MU.get("start",0)),"-t",str((TOT+2)*_tp),"-i",MU["file"]]+(["-af",f"atempo={_tp:.5f}"] if abs(_tp-1)>1e-4 else [])+["-ac","2","-ar",str(SR),tmp],check=True)
b,_=sf.read(tmp)
while len(b)<N: b=np.concatenate([b,b])
b=b[:N]
sp=box(act.astype(float),int(.4*SR))>0; g=box(np.where(sp,10**(MU.get("duck",-4)/20),1.),int(.3*SR))
b*=vr*10**(MU.get("db",-15)/20)/rms(b[act].mean(1))
f=np.ones(N); f[:int(.10*SR)]=np.linspace(0.6,1,int(.10*SR)); f[-int(.20*SR):]=np.linspace(1,0.6,int(.20*SR))
bed=b*(g*f)[:,None]
# ---- sfx
LV=dict(popb=-14,tick=-16,click=-16,tock=-14,boop=-14,spk=-15,ding=-13,whoosh=-12,whooshL=-12,sweep=-13,zoom=-13,stamp=-7,thud=-8,siren=-10)
SWEEP={"whoosh","whooshL","sweep","zoom"}; CENTER={"stamp","thud","siren"}
idx=json.load(open(f"{LIB}/index.json")); cache={}
def var(name):
    n=len(idx[name]); return f"{LIB}/{name}_{int(Rg.integers(n))+1}.wav"
def load(p):
    if p not in cache: cache[p]=sf.read(p)[0]
    return cache[p]
# ---- beat grid of the bed (spectral-flux onsets, tempo by autocorrelation 80-160 BPM, best phase); pops within +-60 ms snap to it
def beats(x):
    hop=480; n=1024; m=x.mean(1); fr=np.lib.stride_tricks.sliding_window_view(m,n)[::hop]*np.hanning(n)
    S=np.abs(np.fft.rfft(fr,axis=1)); fl=np.maximum(0,np.diff(np.log1p(S),axis=0)).sum(1); fl=fl-np.convolve(fl,np.ones(21)/21,'same'); fl=np.maximum(fl,0)
    fps=SR/hop; ac=np.correlate(fl,fl,'full')[len(fl)-1:]; lags=np.arange(int(fps*60/160),int(fps*60/80)); L=lags[np.argmax(ac[lags])]
    ph=max(range(L),key=lambda p:fl[p::L].sum()); return np.arange(ph,len(fl),L)/fps+n/2/SR, 60*fps/L
BEATS,BPM=beats(b); SNAP={"popb","tick","click","tock","ding","spk","boop","thud","stamp"}; snapped=0
sfx=np.zeros((N,2)); log=[]
for ev in EVS:
    at,name,d=ev[:3]; pan=ev[3] if len(ev)>3 else None
    if MU.get("beat_snap",True) and name.split("#")[0] in SNAP and len(BEATS):
        j=np.argmin(np.abs(BEATS-at))
        if abs(BEATS[j]-at)<=0.06: at=float(BEATS[j]); snapped+=1
    pick=None
    if "#" in name: name,pick=name.split("#",1)                  # opt-in: explicit variant "popb#3" (sfxmatch.py), no pitch jitter
    if name not in idx: name={"zap":"whoosh","bell":"ding","gong":"thud","clank":"stamp","rumble":"thud","splash":"whoosh"}.get(name,"popb"); pick=None
    x=load(f"{LIB}/{name}_{pick}.wav" if pick else var(name)); st=Rg.uniform(-2,2) if not pick else 0.0; r=2**(st/12)
    x=np.interp(np.arange(int(len(x)/r))*r,np.arange(len(x)),x)
    off=(d if abs(d)<=8 else 0)+Rg.uniform(-2,2)
    pk=np.sqrt(box(x**2,w)).max()+1e-9; x=x*vpk*10**((LV.get(name,-14)+off)/20)/pk
    n=len(x)
    if name in CENTER: p=np.zeros(n)
    elif name in SWEEP:
        d0=pan if pan is not None else (0.4 if Rg.random()<0.5 else -0.4); p=np.linspace(-d0,d0,n)
    else: p=np.full(n,pan if pan is not None else Rg.uniform(-0.15,0.15))
    th=(p+1)*np.pi/4; st_=np.stack([x*np.cos(th),x*np.sin(th)],1)*np.sqrt(2)
    s=int(at*SR)
    if s<0: st_=st_[-s:]; s=0
    m=min(len(st_),N-s); sfx[s:s+m]+=st_[:m]; log.append([round(at,3),name,round(st,2),round(off,2)])
V=np.stack([v,v],1)
def render(gdb,thr_db):
    mix=(V+bed+sfx)*10**(gdb/20); thr=10**(thr_db/20)
    req=np.minimum(1,thr/np.maximum(np.abs(mix).max(1),1e-9))
    L=int(.006*SR); nb=-(-N//L); rb=np.pad(req,(0,nb*L-N),constant_values=1).reshape(nb,L).min(1)
    rb=np.minimum(np.minimum(rb,np.r_[1,rb[:-1]]),np.r_[rb[1:],1]); gl=box(np.pad(np.repeat(rb,L)[:N],(L,L),constant_values=1),L)[L:-L]; gl=np.minimum(gl,req)
    mix=mix*gl[:,None]; sf.write(f"{B}/mix.wav",mix,SR,subtype="FLOAT")
    r=subprocess.run(["ffmpeg","-nostats","-i",f"{B}/mix.wav","-af","ebur128=peak=true","-f","null","-"],capture_output=True,text=True).stderr
    I=float(re.findall(r"I:\s+(-?[\d.]+) LUFS",r)[-1]); TP=float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS",r)[-1])
    return I,TP,round(-20*np.log10(gl.min()),2)
g=0.0; thr=-3.0
for it in range(8):
    I,TP,gr=render(g,thr)
    if TP>-1.8: thr-=(TP+1.8)+0.1; continue
    if abs(I+17)<0.15: break
    g+=(-17-I)
side=(V+bed+sfx); sd=20*np.log10(rms(side[:,0]-side[:,1])/rms(side[:,0]+side[:,1]))
info=dict(mixer="v2",bpm=round(float(BPM),1),snapped=snapped,gain=round(g,2),I=I,TP=TP,limiter_thr=round(thr,2),limiter_maxGR=gr,events=len(EVS),side_mid_db=round(float(sd),1),sfx=log)
json.dump(info,open(f"{B}/mixinfo.json","w")); print(json.dumps({k:v for k,v in info.items() if k!="sfx"}))
