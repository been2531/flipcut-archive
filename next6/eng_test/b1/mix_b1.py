import sys,json,numpy as np,soundfile as sf
D="/workspace/next6/eng_test/b1"; GDB=float(sys.argv[1]); SR=48000; TOT=37.0; N=int(TOT*SR)
def box(x,k):
    c=np.cumsum(np.concatenate([[0],x]));h=k//2;i=np.clip(np.arange(len(x))-h,0,len(x));j=np.clip(np.arange(len(x))+k-h,0,len(x));return (c[j]-c[i])/k
PLACE=json.load(open(f"{D}/build/place.json"))
v=np.zeros(N)
for k,at in PLACE.items():
    x,_=sf.read(f"{D}/tts/{k}_sq.wav"); s=int(at*SR); v[s:s+len(x)]+=x[:N-s]
sf.write(f"{D}/build/voice.wav",v,SR,subtype="FLOAT")
b,_=sf.read(f"{D}/build/bgm.wav"); b=np.pad(b,(0,N))[:N]
w=int(.05*SR);e=np.sqrt(box(v**2,w));act=e>0.01*e.max();rms=lambda x:np.sqrt(np.mean(x**2))+1e-12
sp=box(act.astype(float),int(.4*SR))>0;g=box(np.where(sp,10**(-3/20),1.),int(.25*SR))
b*=rms(v[act])*10**(-19/20)/rms(b[act])
f=np.ones(N);f[:int(.12*SR)]=np.linspace(0.5,1,int(.12*SR));f[-int(.5*SR):]=np.linspace(1,0.25,int(.5*SR))
ec=np.ones(N);ec[int(35.0*SR):]=10**(-5/20);ec=box(ec,int(.2*SR))
bed=b*g*f*ec;t=lambda d:np.arange(int(d*SR))/SR;Rg=np.random.default_rng(12)
def noise(d,smooth=1):
    n=Rg.normal(0,1,int(d*SR));return box(n,smooth) if smooth>1 else n
def env(d,a=.005,r=8): x=t(d);return np.minimum(1,x/a)*np.exp(-x*r)
sfx=np.zeros(N);vr=rms(v[act])
def put(x,at,db):
    x=x*vr*10**(db/20)/rms(x[np.abs(x)>1e-4]);s=int(at*SR);sfx[s:s+len(x)]+=x[:max(0,N-s)]
thud=np.sin(2*np.pi*(120-180*t(.25))*t(.25))*env(.25,.003,14)
n=noise(.35);n=n-np.convolve(n,np.ones(40)/40,'same');whoosh=box(n,6)*np.sin(np.pi*t(.35)/.35)**3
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
# S1
put(zoom,0.0,-27); put(popb,0.32,-27); put(whoosh,1.85,-31); put(spk,2.35,-31); put(popb,2.87,-26)
# S2
put(whoosh,4.0,-30); put(sweep,4.2,-34); put(popb,4.40,-29); put(popb,7.02,-27); put(popb,7.13,-30); put(popb,7.55,-29)
# S3
put(zoom,8.72,-29); put(popb,10.12,-28); put(click,10.37,-28); put(whoosh,10.85,-33); put(thud,11.08,-24)
# S4
put(whoosh,11.68,-32); put(thud,12.35,-23); put(thud,12.70,-24); put(buzz,12.95,-36); put(zap,14.05,-22); put(stamp,14.08,-24)
# S5
put(whoosh,15.0,-31); put(popb,15.28,-28); put(thud,16.72,-24); put(popb,17.05,-29); put(boing,17.65,-28); put(spk,18.38,-29); put(popb,18.90,-28)
# S6
put(whoosh,20.25,-31)
for i,tt in enumerate(np.linspace(20.5,22.15,22)): put(tick,tt,-33)
put(bell(1318.5),22.23,-27)
# S7
put(whoosh,22.68,-31); put(popb,22.82,-29); put(whoosh,22.85,-33); put(stamp,23.17,-24); put(click,23.64,-24); put(spk,23.67,-29); put(popb,23.55,-29)
# S8
put(whoosh,24.45,-31); put(popb,24.62,-27); put(whoosh,25.28,-31); put(click,25.45,-27); put(spk,25.92,-30); put(whoosh,27.52,-31); put(click,27.70,-27); put(spk,28.22,-30)
# S9
put(whoosh,30.05,-31); put(popb,30.33,-28); put(boop,32.02,-24); put(popb,32.1,-30)
# S10 + end card
put(zoom,33.38,-29); put(whoosh,34.95,-28)
for tt,fq in [(35.2,1046.5),(35.7,1318.5)]: put(click,tt,-27); put(bell(fq),tt+0.02,-26)
put(click,36.2,-27); put(bell(1567.98,0.8)+0.8*bell(2093.0,0.8),36.22,-25)
mix=(v+bed+sfx)*10**(GDB/20)
thr=10**(-3.3/20); req=np.minimum(1,thr/np.maximum(np.abs(mix),1e-9))
L=int(.006*SR); nb=-(-N//L); rb=np.pad(req,(0,nb*L-N),constant_values=1).reshape(nb,L).min(1)
rb=np.minimum(np.minimum(rb,np.r_[1,rb[:-1]]),np.r_[rb[1:],1]); gl=box(np.pad(np.repeat(rb,L)[:N],(L,L),constant_values=1),L)[L:-L]; gl=np.minimum(gl,req)
print("limiter max GR %.2f dB, samples touched %.3f%%"%(-20*np.log10(gl.min()),100*np.mean(gl<0.999)))
mix=mix*gl
pk=np.abs(mix).max(); print("mix sample peak %.2f dBFS (gain %+.2f dB)"%(20*np.log10(pk),GDB))
sf.write(f"{D}/build/mix.wav",np.stack([mix,mix],1),SR,subtype="FLOAT")
