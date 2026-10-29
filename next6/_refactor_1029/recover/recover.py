# Recover the original (approved) L03/L05 voice takes from the lossless float mix.wav by inverting mixkit2 (deterministic).
import sys,os,json,re,subprocess,numpy as np,soundfile as sf
SR=48000; OB="/workspace/next6/_refactor_1029/build_ggt_oldvoice"; EP="/workspace/next6/eng_test/country/kourou-rocket/ggt"; NEWT="/workspace/next6/_refactor_1029/tts_new_resynth"
LIB="/workspace/next6/eng_test/sfxlib/clean"; TMP="/workspace/next6/_refactor_1029/recover"
TL=json.load(open(f"{OB}/timeline.json")); EVS=json.load(open(f"{OB}/sfx.json")); MU=json.load(open(f"{OB}/music.json"))
TOT=TL["total"]; N=int(round(TOT*SR))
MIX,_=sf.read(f"{OB}/mix.wav"); Mm=MIX.mean(1)
def box(x,k):
    c=np.cumsum(np.concatenate([[0],x]));h=k//2;i=np.clip(np.arange(len(x))-h,0,len(x));j=np.clip(np.arange(len(x))+k-h,0,len(x));return (c[j]-c[i])/k
rms=lambda x:np.sqrt(np.mean(x**2))+1e-12
b0,_=sf.read(f"{OB}/music_src2.wav")
while len(b0)<N: b0=np.concatenate([b0,b0])
b0=b0[:N]
REG={}
v=np.zeros(N)
for k,(a,bb) in TL["lines"].items():
    s=int(round(a*SR)); n=int(round((bb-a)*SR))
    if k in ("L03","L05"): REG[k]=(s,n); continue
    x,sr=sf.read(f"{EP}/tts/{k}_c.wav"); assert sr==SR and len(x)==n,(k,len(x),n)
    if x.ndim>1: x=x.mean(1)
    v[s:s+len(x)]+=x[:max(0,N-s)]
idx=json.load(open(f"{LIB}/index.json"))
def mix_of(v):
    Rg=np.random.default_rng(MU.get("seed",7))
    w=int(.05*SR); e=np.sqrt(box(v**2,w)); act=e>0.01*e.max(); vr=rms(v[act]); vpk=np.percentile(e[act],95)
    b=b0.copy()
    sp=box(act.astype(float),int(.4*SR))>0; g=box(np.where(sp,10**(MU.get("duck",-4)/20),1.),int(.3*SR))
    b*=vr*10**(MU.get("db",-15)/20)/rms(b[act].mean(1))
    f=np.ones(N); f[:int(.10*SR)]=np.linspace(0.6,1,int(.10*SR)); f[-int(.20*SR):]=np.linspace(1,0.6,int(.20*SR))
    bed=b*(g*f)[:,None]
    cache={}
    def var(name): n=len(idx[name]); return f"{LIB}/{name}_{int(Rg.integers(n))+1}.wav"
    def load(p):
        if p not in cache: cache[p]=sf.read(p)[0]
        return cache[p]
    LV=dict(popb=-14,tick=-16,click=-16,tock=-14,boop=-14,spk=-15,ding=-13,whoosh=-12,whooshL=-12,sweep=-13,zoom=-13,stamp=-7,thud=-8,siren=-10)
    SWEEP={"whoosh","whooshL","sweep","zoom"}; CENTER={"stamp","thud","siren"}
    sfx=np.zeros((N,2))
    for ev in EVS:
        at,name,d=ev[:3]; pan=ev[3] if len(ev)>3 else None
        assert not MU.get("beat_snap",True)
        pick=None
        if "#" in name: name,pick=name.split("#",1)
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
        m=min(len(st_),N-s); sfx[s:s+m]+=st_[:m]
    V=np.stack([v,v],1)
    def render(gdb,thr_db):
        mix=(V+bed+sfx)*10**(gdb/20); thr=10**(thr_db/20)
        req=np.minimum(1,thr/np.maximum(np.abs(mix).max(1),1e-9))
        L=int(.006*SR); nb=-(-N//L); rb=np.pad(req,(0,nb*L-N),constant_values=1).reshape(nb,L).min(1)
        rb=np.minimum(np.minimum(rb,np.r_[1,rb[:-1]]),np.r_[rb[1:],1]); gl=box(np.pad(np.repeat(rb,L)[:N],(L,L),constant_values=1),L)[L:-L]; gl=np.minimum(gl,req)
        mix=mix*gl[:,None]; sf.write(f"{TMP}/mix.wav",mix,SR,subtype="FLOAT")
        r=subprocess.run(["ffmpeg","-nostats","-i",f"{TMP}/mix.wav","-af","ebur128=peak=true","-f","null","-"],capture_output=True,text=True).stderr
        I=float(re.findall(r"I:\s+(-?[\d.]+) LUFS",r)[-1]); TP=float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS",r)[-1])
        return mix,gl,I,TP
    g_=0.0; thr=-3.0
    for it in range(8):
        mix,gl,I,TP=render(g_,thr)
        if TP>-1.8: thr-=(TP+1.8)+0.1; continue
        if abs(I+17)<0.15: break
        g_+=(-17-I)
    return mix,gl,10**(g_/20),bed,sfx
# init: new takes trimmed/padded as a rough guess of the region content
for k,(s,n) in REG.items(): v[s:s+n]=Mm[s:s+n]/10**(10.8/20)
inreg=np.zeros(N,bool)
for k,(s0,n) in REG.items(): inreg[s0:s0+n]=True
for it in range(12):
    mix,gl,G,bed,sfx=mix_of(v)
    d=np.abs(mix-MIX).max(1); err=d.max()
    print(f"iter {it}: G={20*np.log10(G):.5f} dB  max|mix-old|={err:.3e} (in-reg {d[inreg].max():.2e}, out {d[~inreg].max():.2e})",flush=True)
    if err<1e-6: break
    o=(~inreg)&(gl>0.999999)
    # fit bed/sfx scale on known samples (both channels): MIX/G - v = a*bed + c*sfx
    y=np.concatenate([MIX[o,0]/G-v[o],MIX[o,1]/G-v[o]]); X=np.stack([np.concatenate([bed[o,0],bed[o,1]]),np.concatenate([sfx[o,0],sfx[o,1]])],1)
    (al,be),*_=np.linalg.lstsq(X,y,rcond=None); print("   fit bed x%.6f sfx x%.6f"%(al,be))
    for k,(s0,n) in REG.items():
        sl=slice(s0,s0+n)
        v[sl]=Mm[sl]/(G*gl[sl])-al*bed[sl].mean(1)-be*sfx[sl].mean(1)
for k,(s,n) in REG.items():
    sf.write(f"{TMP}/{k}_c.wav",v[s:s+n],SR,subtype="FLOAT"); print(k,n,"rms",rms(v[s:s+n]))
d=np.abs(mix-MIX).max(1)
for k,(s0,n) in REG.items():
    dd=d[s0:s0+n]; print(k,"samples err>1e-4: %d / %d  (%.3f%%), err>1e-3: %d, p99.9 %.2e"%((dd>1e-4).sum(),n,100*(dd>1e-4).mean(),(dd>1e-3).sum(),np.percentile(dd,99.9)))
print("gl<1 samples in regions:", sum(int((gl[s0:s0+n]<0.999999).sum()) for s0,n in REG.values()))
