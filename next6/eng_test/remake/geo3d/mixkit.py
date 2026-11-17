"""mixkit — voice + ducked BGM + synthesized SFX, limiter, loudness to -17 LUFS (system python3: soundfile)
usage: python3 mixkit.py <build_dir>   (reads timeline.json, sfx.json, music.json; writes mix.wav, mixinfo.json)"""
import sys,os,json,re,subprocess,numpy as np,soundfile as sf
SR=48000; B=sys.argv[1]
TL=json.load(open(f"{B}/timeline.json")); EVS=json.load(open(f"{B}/sfx.json")); MU=json.load(open(f"{B}/music.json"))
if MU.get("mixer")=="v2":     # stereo sample-library mixer (mixkit2.py); default path below unchanged
    sys.exit(subprocess.run([sys.executable,os.path.join(os.path.dirname(os.path.abspath(__file__)),"mixkit2.py"),B]).returncode)
TOT=TL["total"]; N=int(round(TOT*SR))
def box(x,k):
    c=np.cumsum(np.concatenate([[0],x]));h=k//2;i=np.clip(np.arange(len(x))-h,0,len(x));j=np.clip(np.arange(len(x))+k-h,0,len(x));return (c[j]-c[i])/k
v=np.zeros(N)
for k,(a,b) in TL["lines"].items():
    x,sr=sf.read(f"{TL['ep']}/tts/{k}_c.wav"); assert sr==SR
    if x.ndim>1: x=x.mean(1)
    s=int(round(a*SR)); v[s:s+len(x)]+=x[:max(0,N-s)]
mf=MU["file"]
if mf.endswith(".wav"): b,sr=sf.read(mf)
else:
    tmp=f"{B}/music_src.wav"; subprocess.run(["ffmpeg","-y","-v","error","-ss",str(MU.get("start",0)),"-t",str(TOT+2),"-i",mf,"-ac","1","-ar",str(SR),tmp],check=True); b,sr=sf.read(tmp)
if b.ndim>1: b=b.mean(1)
while len(b)<N: b=np.concatenate([b,b])
b=b[:N]
w=int(.05*SR);e=np.sqrt(box(v**2,w));act=e>0.01*e.max();rms=lambda x:np.sqrt(np.mean(x**2))+1e-12
sp=box(act.astype(float),int(.4*SR))>0;g=box(np.where(sp,10**(MU.get("duck",-3)/20),1.),int(.25*SR))
b*=rms(v[act])*10**(MU.get("db",-18)/20)/rms(b[act])
f=np.ones(N);f[:int(.10*SR)]=np.linspace(0.6,1,int(.10*SR));f[-int(.20*SR):]=np.linspace(1,0.6,int(.20*SR))
bed=b*g*f;t=lambda d:np.arange(int(d*SR))/SR;Rg=np.random.default_rng(12)
def noise(d,smooth=1):
    n=Rg.normal(0,1,int(d*SR));return box(n,smooth) if smooth>1 else n
def env(d,a=.005,r=8): x=t(d);return np.minimum(1,x/a)*np.exp(-x*r)
sfx=np.zeros(N);vr=rms(v[act])
def put(x,at,db):
    x=x*vr*10**(db/20)/rms(x[np.abs(x)>1e-4]);s=int(at*SR)
    if s<0: x=x[-s:]; s=0
    sfx[s:s+len(x)]+=x[:max(0,N-s)]
S={}
S["thud"]=np.sin(2*np.pi*(120-180*t(.25))*t(.25))*env(.25,.003,14)
n=noise(.35);n=n-np.convolve(n,np.ones(40)/40,'same');S["whoosh"]=box(n,6)*np.sin(np.pi*t(.35)/.35)**3
n=noise(.7);n=n-np.convolve(n,np.ones(60)/60,'same');S["whooshL"]=box(n,8)*np.sin(np.pi*t(.7)/.7)**2
n2=noise(.9);n2=n2-np.convolve(n2,np.ones(30)/30,'same');S["zoom"]=box(n2,5)*np.sin(np.pi*t(.9)/.9)**2*(0.5+0.5*t(.9)/.9)
S["spk"]=sum(np.sin(2*np.pi*fq*t(.5))*env(.5,.002,9)*(t(.5)>dl) for fq,dl in [(2637,0),(3136,.07),(3951,.14)])
S["click"]=box(noise(.05),2)*env(.05,.0005,160)+np.sin(2*np.pi*1500*t(.05))*env(.05,.0005,120)
S["popb"]=np.sin(2*np.pi*(500+400*t(.06))*t(.06))*env(.06,.001,60)
ts=t(.6);S["stamp"]=np.sin(2*np.pi*(95-60*ts)*ts)*np.exp(-ts*9)*np.minimum(1,ts/.002)+0.9*box(noise(.6),2)*np.exp(-ts*40)+0.35*box(noise(.6),25)*np.exp(-ts*7)
xs=t(1.0);S["sweep"]=box(noise(1.0),3)*np.sin(np.pi*xs/1.0)**1.5
tz=t(.45);S["zap"]=(box(noise(.45),2)*np.exp(-tz*9)+0.6*np.sin(2*np.pi*(900-1600*tz)*tz)*np.exp(-tz*12))
S["tick"]=np.sin(2*np.pi*2200*t(.03))*env(.03,.0005,200)
tl=t(.4);S["boop"]=np.sin(2*np.pi*(330-140*tl)*tl)*env(.4,.004,7)
def bell(fq,d=.9): x=t(d);return (np.sin(2*np.pi*fq*x)+.35*np.sin(2*np.pi*2*fq*x)+.15*np.sin(2*np.pi*3.01*fq*x))*np.minimum(1,x/.003)*np.exp(-x*5)
S["bell"]=bell(1318.5); S["ding"]=bell(1760,.7)
# new: siren (two-tone wail), rumble (low water), splash, clank (metal), gong
x=t(1.6); fm=650+250*np.sin(2*np.pi*0.9*x-np.pi/2); S["siren"]=np.sin(2*np.pi*np.cumsum(fm)/SR)*np.minimum(1,x/.15)*np.minimum(1,(1.6-x)/.3)
x=t(1.4); r=box(noise(1.4),120); S["rumble"]=r*np.sin(np.pi*x/1.4)**1.2
x=t(.6); S["splash"]=(box(noise(.6),3)-box(noise(.6),40))*np.exp(-x*6)*np.minimum(1,x/.01)
x=t(.5); S["clank"]=(np.sin(2*np.pi*410*x)+.6*np.sin(2*np.pi*1033*x)+.4*np.sin(2*np.pi*1720*x))*np.exp(-x*11)*np.minimum(1,x/.001)+0.4*box(noise(.5),2)*np.exp(-x*60)
x=t(1.2); S["gong"]=(np.sin(2*np.pi*98*x)+.5*np.sin(2*np.pi*196.7*x)+.3*np.sin(2*np.pi*302*x))*np.exp(-x*2.6)*np.minimum(1,x/.004)
x=t(.25); S["tock"]=np.sin(2*np.pi*(800-300*x)*x)*env(.25,.001,30)
for at,name,db in EVS: put(S[name],at,db)
def render(gdb):
    mix=(v+bed+sfx)*10**(gdb/20)
    thr=10**(-2.9/20); req=np.minimum(1,thr/np.maximum(np.abs(mix),1e-9))
    L=int(.006*SR); nb=-(-N//L); rb=np.pad(req,(0,nb*L-N),constant_values=1).reshape(nb,L).min(1)
    rb=np.minimum(np.minimum(rb,np.r_[1,rb[:-1]]),np.r_[rb[1:],1]); gl=box(np.pad(np.repeat(rb,L)[:N],(L,L),constant_values=1),L)[L:-L]; gl=np.minimum(gl,req)
    mix=mix*gl; sf.write(f"{B}/mix.wav",np.stack([mix,mix],1),SR,subtype="FLOAT")
    r=subprocess.run(["ffmpeg","-nostats","-i",f"{B}/mix.wav","-af","ebur128=peak=true","-f","null","-"],capture_output=True,text=True).stderr
    I=float(re.findall(r"I:\s+(-?[\d.]+) LUFS",r)[-1]); TP=float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS",r)[-1])
    return I,TP,round(-20*np.log10(gl.min()),2)
g=0.0
for it in range(5):
    I,TP,gr=render(g)
    if abs(I+17)<0.15: break
    g+=(-17-I)
info=dict(gain=round(g,2),I=I,TP=TP,limiter_maxGR=gr,events=len(EVS)); json.dump(info,open(f"{B}/mixinfo.json","w")); print(json.dumps(info))
