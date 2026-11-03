import sys,json,numpy as np,soundfile as sf
D="/workspace/next6/eng_test/a1"; GDB=float(sys.argv[1]); SR=48000; TOT=28.92; N=int(TOT*SR)
def box(x,k):
    c=np.cumsum(np.concatenate([[0],x]));h=k//2;i=np.clip(np.arange(len(x))-h,0,len(x));j=np.clip(np.arange(len(x))+k-h,0,len(x));return (c[j]-c[i])/k
PLACE=json.load(open(f"{D}/v3/place.json")); PLACE["N8"]=27.75
v=np.zeros(N)
for k,at in PLACE.items():
    x,_=sf.read(f"{D}/v2/tts/{k}_c.wav" if k!="N8" else "/workspace/lean_main/next6/eng_test/remake/a1loop/tts/N8_c.wav"); s=int(at*SR); v[s:s+len(x)]+=x[:N-s]
sf.write("/workspace/lean_main/next6/eng_test/remake/a1loop/voice.wav",v,SR,subtype="FLOAT")
b,_=sf.read(f"{D}/build/bgm.wav"); b=np.pad(b,(0,N))[:N]
w=int(.05*SR);e=np.sqrt(box(v**2,w));act=e>0.01*e.max();rms=lambda x:np.sqrt(np.mean(x**2))+1e-12
sp=box(act.astype(float),int(.4*SR))>0;g=box(np.where(sp,10**(-2/20),1.),int(.25*SR))
b*=rms(v[act])*10**(-20/20)/rms(b[act])
f=np.ones(N);f[:int(.15*SR)]=np.linspace(0.4,1,int(.15*SR));f[-int(.25*SR):]=np.linspace(1,0.55,int(.25*SR))
ec=np.ones(N)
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
# S1 push-in + kick
put(whoosh,0.0,-33); put(thud,1.95,-22); put(stamp,1.95,-25); put(crackle,1.97,-31)
# S2 cross-section
put(whoosh,2.6,-32); put(stamp,3.0,-24); put(knock,4.4,-25); put(click,4.4,-28); put(spk,4.42,-31)
# S3 law card
put(whoosh,7.0,-32); put(click,8.25,-27); put(spk,8.27,-31); put(popb,9.0,-28); put(spk,10.85,-31)
# S4 floor plan
put(whoosh,12.7,-32); put(crackle,12.75,-33); put(stamp,14.05,-24); put(swish,14.9,-31); put(thud,15.65,-24); put(knock,15.67,-27)
# R1 bear
put(whoosh,17.1,-33); put(boing,17.4,-31)
# S5 washer blocks
put(whoosh,18.3,-33); put(slide,18.5,-27); put(thud,19.0,-24); put(stamp,20.55,-24)
# S5 end: paw push + clear slide-out (21.35-21.95)
put(pat,21.3,-27); put(slide,21.35,-25); put(whoosh,21.4,-25)
SH=0.375
# S6 knock knock (hollow)
put(knock,21.95+0.225,-21); put(knock,21.95+0.525,-21)
# S7 sign + R2
put(popb,25.5+SH,-26); put(spk,25.65+SH,-31); put(whoosh,26.05+SH,-33); put(click,26.6+SH,-27); put(spk,26.62+SH,-31)
# loop: reverse push back to the opening frame
put(whoosh,27.70,-31); put(popb,27.95,-29)
mix=(v+bed+sfx)*10**(GDB/20)
# transparent look-ahead peak limiter (sample ceiling -3.3 dBFS → ≤ -1.8 dBTP after AAC)
thr=10**(-2.4/20); req=np.minimum(1,thr/np.maximum(np.abs(mix),1e-9))
L=int(.006*SR); nb=-(-N//L); rb=np.pad(req,(0,nb*L-N),constant_values=1).reshape(nb,L).min(1)
rb=np.minimum(np.minimum(rb,np.r_[1,rb[:-1]]),np.r_[rb[1:],1]); gl=box(np.pad(np.repeat(rb,L)[:N],(L,L),constant_values=1),L)[L:-L]; gl=np.minimum(gl,req)
print("limiter max GR %.2f dB, samples touched %.3f%%"%(-20*np.log10(gl.min()),100*np.mean(gl<0.999)))
mix=mix*gl
for k in np.where(gl<0.85)[0][::2400]: print("GR@%.2fs %.1fdB"%(k/SR,-20*np.log10(gl[k])))
pk=np.abs(mix).max(); print("mix sample peak %.2f dBFS (gain %+.2f dB)"%(20*np.log10(pk),GDB))
sf.write("/workspace/lean_main/next6/eng_test/remake/a1loop/mix.wav",np.stack([mix,mix],1),SR,subtype="FLOAT")
