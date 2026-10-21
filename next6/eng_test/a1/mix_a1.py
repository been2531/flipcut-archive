import sys,json,numpy as np,soundfile as sf
D="/workspace/next6/eng_test/a1"; GDB=float(sys.argv[1]); SR=48000; TOT=32.5; N=int(TOT*SR)
def box(x,k):
    c=np.cumsum(np.concatenate([[0],x]));h=k//2;i=np.clip(np.arange(len(x))-h,0,len(x));j=np.clip(np.arange(len(x))+k-h,0,len(x));return (c[j]-c[i])/k
PLACE=json.load(open(f"{D}/build/place.json"))
v=np.zeros(N)
for k,at in PLACE.items():
    x,_=sf.read(f"{D}/tts/{k}_48k.wav"); s=int(at*SR); v[s:s+len(x)]+=x[:N-s]
sf.write(f"{D}/build/voice.wav",v,SR,subtype="FLOAT")
b,_=sf.read(f"{D}/build/bgm.wav"); b=np.pad(b,(0,N))[:N]
w=int(.05*SR);e=np.sqrt(box(v**2,w));act=e>0.01*e.max();rms=lambda x:np.sqrt(np.mean(x**2))+1e-12
sp=box(act.astype(float),int(.4*SR))>0;g=box(np.where(sp,10**(-2/20),1.),int(.25*SR))
b*=rms(v[act])*10**(-20/20)/rms(b[act])
f=np.ones(N);f[:int(.15*SR)]=np.linspace(0.4,1,int(.15*SR));f[-int(.4*SR):]=np.linspace(1,0.3,int(.4*SR))
ec=np.ones(N);ec[int(30.5*SR):]=10**(-6/20);ec=box(ec,int(.2*SR))
bed=b*g*f*ec;t=lambda d:np.arange(int(d*SR))/SR;Rg=np.random.default_rng(11)
def noise(d,smooth=1):
    n=Rg.normal(0,1,int(d*SR));return box(n,smooth) if smooth>1 else n
def env(d,a=.005,r=8): x=t(d);return np.minimum(1,x/a)*np.exp(-x*r)
sfx=np.zeros(N);vr=rms(v[act])
def put(x,at,db):
    x=x*vr*10**(db/20)/rms(x[np.abs(x)>1e-4]);s=int(at*SR);sfx[s:s+len(x)]+=x[:N-s]
crackle=box(noise(1.2)*(Rg.random(int(1.2*SR))>0.995),4)+0.15*box(noise(1.2),30)*np.sin(np.pi*t(1.2)/1.2)
thud=np.sin(2*np.pi*(120-180*t(.25))*t(.25))*env(.25,.003,14)
tp=t(.12);pat=np.sin(2*np.pi*(180-500*tp)*tp)*np.exp(-tp*38)*np.minimum(1,tp/.003)+0.25*box(noise(.12),3)*np.exp(-tp*120)
n=noise(.35);n=n-np.convolve(n,np.ones(40)/40,'same');whoosh=box(n,6)*np.sin(np.pi*t(.35)/.35)**3
spk=sum(np.sin(2*np.pi*fq*t(.5))*env(.5,.002,9)*(t(.5)>dl) for fq,dl in [(2637,0),(3136,.07),(3951,.14)])
click=box(noise(.05),2)*env(.05,.0005,160)+np.sin(2*np.pi*1500*t(.05))*env(.05,.0005,120)
popb=np.sin(2*np.pi*(500+400*t(.06))*t(.06))*env(.06,.001,60)
boing=np.sin(2*np.pi*np.cumsum(260+180*np.sin(2*np.pi*9*t(.35))*np.exp(-t(.35)*6))/SR)*env(.35,.003,7)
ts=t(.6);stamp=np.sin(2*np.pi*(95-60*ts)*ts)*np.exp(-ts*9)*np.minimum(1,ts/.002)+0.9*box(noise(.6),2)*np.exp(-ts*40)+0.35*box(noise(.6),25)*np.exp(-ts*7)
# hollow knock: bright tok + boomy cavity ring
tk=t(.35);knock=(np.sin(2*np.pi*420*tk)*np.exp(-tk*45)+0.5*np.sin(2*np.pi*170*tk)*np.exp(-tk*11)+0.3*np.sin(2*np.pi*95*tk)*np.exp(-tk*8))*np.minimum(1,tk/.001)+0.3*box(noise(.35),2)*np.exp(-tk*200)
# drawn path sweep (1.5 s rising swish)
xs=t(1.5);sw=noise(1.5);sw=sw-box(sw,int(SR/ (600+2000*0)))
swish=box(sw,3)*np.sin(np.pi*xs/1.5)**1.5*(0.6+0.4*np.sin(2*np.pi*np.cumsum(3+6*xs/1.5)/SR))
# washer slide: low rumble + scrape
xl=t(.6);slide=box(noise(.6),40)*np.sin(np.pi*xl/.6)+0.3*box(noise(.6),6)*np.sin(np.pi*xl/.6)**2
def bell(fq,d=.9): x=t(d);return (np.sin(2*np.pi*fq*x)+.35*np.sin(2*np.pi*2*fq*x)+.15*np.sin(2*np.pi*3.01*fq*x))*np.minimum(1,x/.003)*np.exp(-x*5)
# S1 hook
put(crackle,0.0,-31); put(pat,0.08,-24); put(thud,0.78,-27)
# S2 bear jolt
put(whoosh,1.95,-32); put(boing,2.08,-28)
# S3 cross-section
put(whoosh,3.55,-31); put(stamp,4.35,-21); put(knock,5.35,-24); put(click,5.8,-27); put(spk,5.82,-30)
# S4 floor plan
put(whoosh,6.95,-31); put(crackle,7.0,-33); put(stamp,7.75,-22); put(swish,8.4,-30); put(thud,9.35,-24); put(knock,9.37,-26)
# S5
put(whoosh,10.95,-32); put(boing,12.0,-30)
# S6 law card
put(whoosh,13.15,-31); put(spk,14.4,-30); put(popb,15.8,-30); put(click,18.1,-26); put(spk,18.15,-29)
# S7 washer blocks
put(whoosh,20.25,-32); put(slide,21.55,-26); put(thud,22.1,-23); put(stamp,23.65,-21)
# S8 keep clear + sign
put(whoosh,24.35,-32); put(slide,24.65,-27); put(click,25.25,-27); put(spk,25.27,-30); put(popb,25.7,-25); put(spk,25.85,-31)
# S9 knock knock
put(whoosh,26.95,-33); put(knock,27.12,-19); put(knock,27.42,-19)
# S10 + end card
put(whoosh,29.25,-32); put(crackle,29.3,-33); put(pat,29.8,-24)
put(whoosh,30.45,-28)
for tt,fq in [(30.7,1046.5),(31.2,1318.5)]: put(click,tt,-27); put(bell(fq),tt+0.02,-26)
put(click,31.7,-27); put(bell(1567.98,0.8)+0.8*bell(2093.0,0.8),31.72,-25)
mix=(v+bed+sfx)*10**(GDB/20)
# transparent look-ahead peak limiter (sample ceiling -3.3 dBFS → ≤ -1.8 dBTP after AAC)
thr=10**(-3.3/20); req=np.minimum(1,thr/np.maximum(np.abs(mix),1e-9))
L=int(.006*SR); nb=-(-N//L); rb=np.pad(req,(0,nb*L-N),constant_values=1).reshape(nb,L).min(1)
rb=np.minimum(np.minimum(rb,np.r_[1,rb[:-1]]),np.r_[rb[1:],1]); gl=box(np.pad(np.repeat(rb,L)[:N],(L,L),constant_values=1),L)[L:-L]; gl=np.minimum(gl,req)
print("limiter max GR %.2f dB, samples touched %.3f%%"%(-20*np.log10(gl.min()),100*np.mean(gl<0.999)))
mix=mix*gl
for k in np.where(gl<0.85)[0][::2400]: print("GR@%.2fs %.1fdB"%(k/SR,-20*np.log10(gl[k])))
pk=np.abs(mix).max(); print("mix sample peak %.2f dBFS (gain %+.2f dB)"%(20*np.log10(pk),GDB))
sf.write(f"{D}/build/mix.wav",np.stack([mix,mix],1),SR,subtype="FLOAT")
