import sys,numpy as np,soundfile as sf
MT,VOICE,D,GDB=sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4]);SR=48000;N=21*SR
def box(x,k):
    c=np.cumsum(np.concatenate([[0],x]));h=k//2;i=np.clip(np.arange(len(x))-h,0,len(x));j=np.clip(np.arange(len(x))+k-h,0,len(x));return (c[j]-c[i])/k
v,_=sf.read(VOICE);v=np.pad(v,(0,N))[:N];b,_=sf.read(f"{MT}/appr.wav");b=np.pad(b,(0,N))[:N]
w=int(.05*SR);e=np.sqrt(box(v**2,w));act=e>0.01*e.max();rms=lambda x:np.sqrt(np.mean(x**2))+1e-12
sp=box(act.astype(float),int(.4*SR))>0;g=box(np.where(sp,10**(-2/20),1.),int(.25*SR))
b*=rms(v[act])*10**(-20/20)/rms(b[act])
f=np.ones(N);f[:int(.2*SR)]=np.linspace(0.3,1,int(.2*SR));f[-int(.4*SR):]=np.linspace(1,0.3,int(.4*SR))
# end-card: bed ducks 6 dB under the jingle
ec=np.ones(N);s0=int(19.0*SR);ec[s0:]=10**(-6/20);ec=box(ec,int(.2*SR))
bed=b*g*f*ec;t=lambda d:np.arange(int(d*SR))/SR;Rg=np.random.default_rng(7)
def noise(d,smooth=1):
    n=Rg.normal(0,1,int(d*SR));return box(n,smooth) if smooth>1 else n
def env(d,a=.005,r=8): x=t(d);return np.minimum(1,x/a)*np.exp(-x*r)
sfx=np.zeros(N);vr=rms(v[act])
def put(x,at,db):
    x=x*vr*10**(db/20)/rms(x[np.abs(x)>1e-4]);s=int(at*SR);sfx[s:s+len(x)]+=x[:N-s]
crackle=noise(.9)*(Rg.random(int(.9*SR))>0.995)*1.0; crackle=box(crackle,4)+0.15*box(noise(.9),30)*np.sin(np.pi*t(.9)/.9)
x=t(.32);scratch=box(noise(.32),3)*np.sin(2*np.pi*(900-2400*x)*x)*np.sin(np.pi*x/.32)
tick=np.sin(2*np.pi*2200*t(.03))*env(.03,.001,120)
thud=np.sin(2*np.pi*(120-180*t(.25))*t(.25))*env(.25,.003,14)
puff=box(noise(.55),18)*env(.55,.01,6)+0.6*np.sin(2*np.pi*(90-60*t(.55))*t(.55))*env(.55,.004,9)
tp=t(.12);pat=np.sin(2*np.pi*(180-500*tp)*tp)*np.exp(-tp*38)*np.minimum(1,tp/.003)+0.25*box(noise(.12),3)*np.exp(-tp*120)
bz=np.sign(np.sin(2*np.pi*190*t(.16)))*env(.16,.003,3);buzz=np.concatenate([bz,np.zeros(int(.06*SR)),bz])*0.5
n=noise(.35);n=n-np.convolve(n,np.ones(40)/40,'same');whoosh=box(n,6)*np.sin(np.pi*t(.35)/.35)**3
spk=sum(np.sin(2*np.pi*fq*t(.5))*env(.5,.002,9)*(t(.5)>dl) for fq,dl in [(2637,0),(3136,.07),(3951,.14)])
click=box(noise(.05),2)*env(.05,.0005,160)+np.sin(2*np.pi*1500*t(.05))*env(.05,.0005,120)
# electric sweep: buzzing saw + crackle, pitch rising, follows the trace (1.35 s)
xs=t(1.4);ph=2*np.pi*np.cumsum(110+90*xs/1.4)/SR;elec=(2*((ph/(2*np.pi))%1)-1)*0.5*np.sin(np.pi*np.minimum(1,xs/1.4))+box(noise(1.4),2)*(Rg.random(len(xs))>0.985)*1.5
zap=box(noise(.18),2)*env(.18,.001,18)+np.sin(2*np.pi*(1800-1400*t(.18))*t(.18))*env(.18,.001,20)*0.6
xh=t(1.3);hum=np.sin(2*np.pi*np.cumsum(70+80*xh/1.3)/SR)*np.minimum(1,xh/0.3)+0.3*np.sin(2*np.pi*np.cumsum(140+160*xh/1.3)/SR)
beep=np.sin(2*np.pi*1760*t(.11))*np.minimum(1,t(.11)/.004)*np.exp(-t(.11)*6)
popb=np.sin(2*np.pi*(500+400*t(.06))*t(.06))*env(.06,.001,60)
boing=np.sin(2*np.pi*np.cumsum(260+180*np.sin(2*np.pi*9*t(.35))*np.exp(-t(.35)*6))/SR)*env(.35,.003,7)
ts=t(.6);stamp=np.sin(2*np.pi*(95-60*ts)*ts)*np.exp(-ts*9)*np.minimum(1,ts/.002)+0.9*box(noise(.6),2)*np.exp(-ts*40)+0.35*box(noise(.6),25)*np.exp(-ts*7)
pd=np.sin(2*np.pi*np.cumsum(420-300*t(.35)/.35)/SR)*env(.35,.003,6)
def bell(fq,d=.9): x=t(d);return (np.sin(2*np.pi*fq*x)+.35*np.sin(2*np.pi*2*fq*x)+.15*np.sin(2*np.pi*3.01*fq*x))*np.minimum(1,x/.003)*np.exp(-x*5)
put(crackle,0.0,-30); put(scratch,1.1,-24)
put(elec,2.25,-31); put(zap,3.55,-31)
put(hum,4.3,-32)
for k,tt in enumerate([5.2,5.45,5.7]): put(beep,tt,-31)
for k in range(14): put(tick,6.35+k*0.05,-34)
put(thud,7.15,-25)
for k in range(5): put(popb,6.88+k*0.133,-34)
put(puff,8.4,-21); put(whoosh,8.88,-31); put(pat,9.02,-22); put(boing,10.5,-28); put(buzz,11.35,-28)
put(stamp,12.6,-19)
put(click,15.0,-24); put(spk,15.18,-29)
put(click,17.17,-22); put(pd,17.2,-31); put(whoosh,17.78,-31)
for tt,fq in [(19.2,1046.5),(19.7,1318.5)]: put(click,tt,-27); put(bell(fq),tt+0.02,-26)
put(click,20.2,-27); put(bell(1567.98,1.0)+0.8*bell(2093.0,1.0),20.22,-25)
put(whoosh,20.62,-27)
mix=(v+bed+sfx)*10**(GDB/20)
pk=np.abs(mix).max(); print("mix sample peak %.2f dBFS (gain %+.2f dB)"%(20*np.log10(pk),GDB))
sf.write(f"{D}/mix.wav",np.stack([mix,mix],1),SR,subtype="FLOAT")
# reusable end-card jingle (19.0–21.0 window, SFX only)
ecs=sfx[int(19.0*SR):]*10**(GDB/20); sf.write(f"{D}/endcard_jingle.wav",np.stack([ecs,ecs],1),SR,subtype="FLOAT")
