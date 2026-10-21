import sys,numpy as np,soundfile as sf,subprocess,json,re
SR=48000; TOT=1037/30; N=int(round(TOT*SR)); SP=1.058; T=lambda x:x/SP
GDB=float(sys.argv[1]) if len(sys.argv)>1 else 0.0
def box(x,k):
    c=np.cumsum(np.concatenate([[0],x]));h=k//2;i=np.clip(np.arange(len(x))-h,0,len(x));j=np.clip(np.arange(len(x))+k-h,0,len(x));return (c[j]-c[i])/k
v,_=sf.read("voice_sp.wav"); v=np.pad(v,(0,N))[:N]
b,_=sf.read("/workspace/next6/eng_test/b1/build/bgm.wav")
if b.ndim>1: b=b.mean(1)
while len(b)<N: b=np.concatenate([b,b])
b=b[:N]
w=int(.05*SR);e=np.sqrt(box(v**2,w));act=e>0.01*e.max();rms=lambda x:np.sqrt(np.mean(x**2))+1e-12
sp=box(act.astype(float),int(.4*SR))>0;g=box(np.where(sp,10**(-3/20),1.),int(.25*SR))
b*=rms(v[act])*10**(-18/20)/rms(b[act])
f=np.ones(N);f[:int(.10*SR)]=np.linspace(0.6,1,int(.10*SR));f[-int(.20*SR):]=np.linspace(1,0.6,int(.20*SR))
bed=b*g*f;t=lambda d:np.arange(int(d*SR))/SR;Rg=np.random.default_rng(12)
def noise(d,smooth=1):
    n=Rg.normal(0,1,int(d*SR));return box(n,smooth) if smooth>1 else n
def env(d,a=.005,r=8): x=t(d);return np.minimum(1,x/a)*np.exp(-x*r)
sfx=np.zeros(N);vr=rms(v[act])
def put(x,at,db):
    x=x*vr*10**(db/20)/rms(x[np.abs(x)>1e-4]);s=int(at*SR);sfx[s:s+len(x)]+=x[:max(0,N-s)]
thud=np.sin(2*np.pi*(120-180*t(.25))*t(.25))*env(.25,.003,14)
n=noise(.35);n=n-np.convolve(n,np.ones(40)/40,'same');whoosh=box(n,6)*np.sin(np.pi*t(.35)/.35)**3
n=noise(.7);n=n-np.convolve(n,np.ones(60)/60,'same');whooshL=box(n,8)*np.sin(np.pi*t(.7)/.7)**2
n2=noise(.9);n2=n2-np.convolve(n2,np.ones(30)/30,'same');zoom=box(n2,5)*np.sin(np.pi*t(.9)/.9)**2*(0.5+0.5*t(.9)/.9)
spk=sum(np.sin(2*np.pi*fq*t(.5))*env(.5,.002,9)*(t(.5)>dl) for fq,dl in [(2637,0),(3136,.07),(3951,.14)])
click=box(noise(.05),2)*env(.05,.0005,160)+np.sin(2*np.pi*1500*t(.05))*env(.05,.0005,120)
popb=np.sin(2*np.pi*(500+400*t(.06))*t(.06))*env(.06,.001,60)
boing=np.sin(2*np.pi*np.cumsum(260+180*np.sin(2*np.pi*9*t(.35))*np.exp(-t(.35)*6))/SR)*env(.35,.003,7)
ts=t(.6);stamp=np.sin(2*np.pi*(95-60*ts)*ts)*np.exp(-ts*9)*np.minimum(1,ts/.002)+0.9*box(noise(.6),2)*np.exp(-ts*40)+0.35*box(noise(.6),25)*np.exp(-ts*7)
xs=t(1.0);sweep=box(noise(1.0),3)*np.sin(np.pi*xs/1.0)**1.5
tb=t(1.1);buzz=np.sign(np.sin(2*np.pi*120*tb))*0.5*(0.6+0.4*(Rg.random(len(tb))>0.5))*np.minimum(1,tb/.05)*np.minimum(1,(1.1-tb)/.05)
tz=t(.45);zap=(box(noise(.45),2)*np.exp(-tz*9)+0.6*np.sin(2*np.pi*(900-1600*tz)*tz)*np.exp(-tz*12))
tick=np.sin(2*np.pi*2200*t(.03))*env(.03,.0005,200)
tl=t(.4);boop=np.sin(2*np.pi*(330-140*tl)*tl)*env(.4,.004,7)
def bell(fq,d=.9): x=t(d);return (np.sin(2*np.pi*fq*x)+.35*np.sin(2*np.pi*2*fq*x)+.15*np.sin(2*np.pi*3.01*fq*x))*np.minimum(1,x/.003)*np.exp(-x*5)
EV=[]
def P(x,at,db,name): put(x,at,db); EV.append((round(at,2),name))
# S1 globe → Korea
P(zoom,0.0,-28,"zoom"); P(popb,0.25,-29,"pop border"); P(whoosh,1.9,-31,"whoosh globe→map")
for tt in np.linspace(1.1,2.3,12): P(tick,tt,-35,"tick counter")
P(popb,2.55,-27,"pop 32 years")
# S2 world
P(whooshL,T(4.03)-0.05,-29,"whoosh fly-out"); P(sweep,4.15,-35,"sweep 220V"); P(popb,4.95,-28,"pop label")
P(whoosh,6.3,-32,"whoosh pan"); P(popb,6.55,-28,"pop flags"); P(popb,6.75,-30,"pop label"); P(sweep,6.85,-37,"arc")
# S3
P(zoom,T(8.76)-0.05,-29,"zoom fly-in"); P(popb,9.05,-28,"pop flag"); P(thud,9.25,-25,"thud 110V"); P(popb,10.12,-28,"pop plug"); P(click,10.2,-29,"click")
# S4
for i in range(5): P(popb,11.15+i*0.2,-29,"pop appliance")
P(buzz,12.05,-37,"flicker buzz"); P(zap,13.15,-22,"zap fuse"); P(thud,13.16,-24,"thud")
# S5
P(stamp,T(15.07)-0.05,-25,"stamp 1973"); P(zoom,14.6,-29,"zoom Samcheok"); P(thud,15.7,-25,"pin"); P(popb,15.85,-29,"pop label")
P(spk,16.55,-31,"ring"); P(spk,17.65,-32,"ring"); P(popb,T(18.77),-27,"pop 220V")
# S6
P(whoosh,T(20.27)-0.05,-31,"whoosh")
for tt in np.linspace(19.45,21.3,24): P(tick,tt,-34,"tick year")
P(bell(1318.5),21.3,-28,"bell 2005")
# S7
P(whoosh,T(22.70)-0.02,-32,"whoosh"); P(popb,T(22.75),-28,"pop plug"); P(stamp,22.25,-25,"stamp morph"); P(click,22.3,-26,"click"); P(spk,22.35,-30,"sparkle")
# S8
P(whoosh,T(24.48)-0.05,-31,"whoosh"); P(sweep,23.3,-35,"wire draw"); P(click,23.9,-28,"click pulses"); P(spk,24.0,-31,"sparkle")
P(popb,T(25.33),-27,"pop 2x"); P(whoosh,T(26.05),-34,"heat"); P(popb,T(27.17),-27,"pop -75")
for tt in np.linspace(T(27.17)+0.05,T(27.17)+1.0,10): P(tick,tt,-35,"tick count")
# S9-S11
P(whoosh,T(30.07)-0.05,-31,"whoosh pull-back"); P(sweep,28.5,-37,"ripple"); P(zoom,29.85,-30,"zoom refuser"); P(boop,T(32.0),-24,"boop refused"); P(popb,T(32.0)+0.15,-30,"pop label")
P(whoosh,T(33.40)-0.05,-31,"whoosh"); P(popb,31.8,-28,"pop socket"); P(popb,T(35.0)-0.25,-27,"pop badge"); P(spk,T(35.0)-0.2,-31,"sparkle badge"); P(zoom,33.3,-29,"zoom to globe")
mix=(v+bed+sfx)*10**(GDB/20)
thr=10**(-2.9/20); req=np.minimum(1,thr/np.maximum(np.abs(mix),1e-9))
L=int(.006*SR); nb=-(-N//L); rb=np.pad(req,(0,nb*L-N),constant_values=1).reshape(nb,L).min(1)
rb=np.minimum(np.minimum(rb,np.r_[1,rb[:-1]]),np.r_[rb[1:],1]); gl=box(np.pad(np.repeat(rb,L)[:N],(L,L),constant_values=1),L)[L:-L]; gl=np.minimum(gl,req)
mix=mix*gl
sf.write("mix.wav",np.stack([mix,mix],1),SR,subtype="FLOAT")
json.dump(EV,open("sfx_events.json","w"))
r=subprocess.run(["ffmpeg","-nostats","-i","mix.wav","-af","ebur128=peak=true","-f","null","-"],capture_output=True,text=True).stderr
I=float(re.findall(r"I:\s+(-?[\d.]+) LUFS",r)[-1]); TP=float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS",r)[-1])
print(json.dumps(dict(gain=GDB,I=I,TP=TP,limiter_maxGR=round(-20*np.log10(gl.min()),2))))
