import sys,json,numpy as np,soundfile as sf
D=sys.argv[1]; GDB=float(sys.argv[2]); SR=48000
mp=json.load(open(f"{D}/mixplan.json")); TOT=mp["TOT"]; MAIN=mp["MAIN"]; N=int(TOT*SR)
def box(x,k):
    c=np.cumsum(np.concatenate([[0],x]));h=k//2;i=np.clip(np.arange(len(x))-h,0,len(x));j=np.clip(np.arange(len(x))+k-h,0,len(x));return (c[j]-c[i])/k
v=np.zeros(N)
for k,at in mp["place"].items():
    x,_=sf.read(f"{D}/tts/{k}_c.wav"); s=int(at*SR); v[s:s+len(x)]+=x[:N-s]
b,_=sf.read("/workspace/next6/eng_test/a1/build/bgm.wav"); b=np.pad(b,(0,N))[:N]
w=int(.05*SR);e=np.sqrt(box(v**2,w));act=e>0.01*e.max();rms=lambda x:np.sqrt(np.mean(x**2))+1e-12
sp=box(act.astype(float),int(.4*SR))>0;g=box(np.where(sp,10**(-2/20),1.),int(.25*SR))
b*=rms(v[act])*10**(-20/20)/rms(b[act])
f=np.ones(N);f[:int(.15*SR)]=np.linspace(0.4,1,int(.15*SR));f[-int(.4*SR):]=np.linspace(1,0.3,int(.4*SR))
LOOP=mp.get("loop",False)
if LOOP: f[-int(.4*SR):]=1; f[-int(.25*SR):]=np.linspace(1,0.6,int(.25*SR)); f[:int(.15*SR)]=np.linspace(0.6,1,int(.15*SR))
ec=np.ones(N)
if not LOOP: ec[int(MAIN*SR):]=10**(-6/20);ec=box(np.pad(ec,(SR,SR),mode='edge'),int(.2*SR))[SR:-SR]
bed=b*g*f*ec;t=lambda d:np.arange(int(d*SR))/SR;Rg=np.random.default_rng(11)
def noise(d,smooth=1):
    n=Rg.normal(0,1,int(d*SR));return box(n,smooth) if smooth>1 else n
def env(d,a=.005,r=8): x=t(d);return np.minimum(1,x/a)*np.exp(-x*r)
sfx=np.zeros(N);vr=rms(v[act])
def put(x,at,db):
    if at<0 or at>=TOT: return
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
tk=t(.35);knock=(np.sin(2*np.pi*420*tk)*np.exp(-tk*45)+0.5*np.sin(2*np.pi*170*tk)*np.exp(-tk*11)+0.3*np.sin(2*np.pi*95*tk)*np.exp(-tk*8))*np.minimum(1,tk/.001)+0.3*box(noise(.35),2)*np.exp(-tk*200)
xs=t(1.5);sw=noise(1.5);sw=sw-box(sw,80);swish=box(sw,3)*np.sin(np.pi*xs/1.5)**1.5
xl=t(.6);slide=box(noise(.6),40)*np.sin(np.pi*xl/.6)+0.3*box(noise(.6),6)*np.sin(np.pi*xl/.6)**2
tick=np.sin(2*np.pi*2200*t(.03))*env(.03,.001,120)
xh=t(1.0);hum=np.sin(2*np.pi*np.cumsum(70+80*xh)/SR)*np.minimum(1,xh/0.2)+0.3*np.sin(2*np.pi*np.cumsum(140+160*xh)/SR)
zap=box(noise(.18),2)*env(.18,.001,18)+np.sin(2*np.pi*(1800-1400*t(.18))*t(.18))*env(.18,.001,20)*0.6
bub=sum(np.sin(2*np.pi*(300+500*Rg.random())*t(.08))*env(.08,.002,40)*0 for _ in range(1))
def bell(fq,d=.9): x=t(d);return (np.sin(2*np.pi*fq*x)+.35*np.sin(2*np.pi*2*fq*x)+.15*np.sin(2*np.pi*3.01*fq*x))*np.minimum(1,x/.003)*np.exp(-x*5)
M={"stampX":[(stamp,-23)],"check":[(click,-27),(spk,-31)],"sparkles":[(spk,-31)],"ripple":[(popb,-29)],"stat":[(tick,-33)],"fullCard":[(tick,-33)],
   "path":[(swish,-31)],"trace":[(zap,-31)],"smoke":[],"heat":[],"gauge":[(hum,-33)],"socket":[(click,-26)],"shade":[(click,-30)],"img":[],
   "fx_punch":[(thud,-27)],"fx_shake":[(thud,-26)],"fx_flash":[(zap,-29)],"fx_freeze":[],
   "emote_bang":[(boing,-28)],"emote_sweat":[],"emote_lines":[],"emote_spark":[(spk,-31)],"emote_zzz":[],"emote_puff":[(popb,-29)],"emote_check":[(click,-27)],"emote_smoke":[],
   "whoosh":[(whoosh,-32)],"slide":[(slide,-26)],"knock":[(knock,-22)],"crackle":[(crackle,-31)],"pat":[(pat,-26)],"boing":[(boing,-29)],"stampbig":[(stamp,-21)],"pop":[(popb,-27)],"tick":[(tick,-31)],"fx_flash":[(zap,-30)],"zap":[(zap,-28)],"click":[(click,-26)]}
last={}
for kind,at in mp["sfx"]:
    for x,db in M.get(kind,[]):
        if abs(last.get((kind,id(x)),-9)-at)<0.12: continue
        last[(kind,id(x))]=at; put(x,at,db)
for c in mp["cuts"][1:]: put(whoosh,c-0.05,-32)
if not LOOP:
    put(whoosh,MAIN-0.05,-29)
    for tt,fq in [(MAIN+0.2,1046.5),(MAIN+0.7,1318.5)]: put(click,tt,-27); put(bell(fq),tt+0.02,-26)
    put(click,MAIN+1.2,-27); put(bell(1567.98,0.75)+0.8*bell(2093.0,0.75),MAIN+1.22,-25)
mix=(v+bed+sfx)*10**(GDB/20)
thr=10**(-2.4/20); req=np.minimum(1,thr/np.maximum(np.abs(mix),1e-9))
L=int(.006*SR); nb=-(-N//L); rb=np.pad(req,(0,nb*L-N),constant_values=1).reshape(nb,L).min(1)
rb=np.minimum(np.minimum(rb,np.r_[1,rb[:-1]]),np.r_[rb[1:],1]); gl=box(np.pad(np.repeat(rb,L)[:N],(L,L),constant_values=1),L)[L:-L]; gl=np.minimum(gl,req)
mix=mix*gl
print("gain %+.2f dB, limiter max GR %.2f dB, touched %.2f%%"%(GDB,-20*np.log10(gl.min()),100*np.mean(gl<0.999)))
sf.write(f"{D}/mix.wav",np.stack([mix,mix],1),SR,subtype="FLOAT")
