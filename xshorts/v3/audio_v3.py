import json,subprocess,numpy as np,soundfile as sf
SR=48000; WK="/workspace/xshorts/work/ep02"; O="/workspace/xshorts/v3/ep02"
subs=json.load(open(f"{O}/subs.json")); shots=json.load(open(f"{O}/shots.json")); T=subs[-1]["end"]; N=int(T*SR)
v=np.zeros(N)
for i,s in enumerate(subs):
    a,_=sf.read(f"{O}/a/v{i:02d}.wav"); a=a if a.ndim==1 else a.mean(1); st=int(s["start"]*SR); a=a[:N-st]; v[st:st+len(a)]+=a
subprocess.run(["ffmpeg","-v","error","-y","-ss","69","-t",str(T+1),"-i","/workspace/next6/lib2/9-apprehensive.mp3","-ar","48000","-ac","1",f"{O}/bed.wav"],check=True)
b,_=sf.read(f"{O}/bed.wav"); b=np.pad(b,(0,N))[:N]
def box(x,k):
    c=np.cumsum(np.concatenate([[0],x]));h=k//2;i=np.clip(np.arange(len(x))-h,0,len(x));j=np.clip(np.arange(len(x))+k-h,0,len(x));return (c[j]-c[i])/k
rms=lambda x:np.sqrt(np.mean(x**2))+1e-12
e=np.sqrt(box(v**2,int(.05*SR))); act=e>0.01*e.max()
b*=rms(v[act])*10**(-20/20)/rms(b[act])
fd=np.ones(N); fd[:int(.2*SR)]=np.linspace(0,1,int(.2*SR)); fd[-int(.8*SR):]=np.linspace(1,0,int(.8*SR)); bed=b*fd
t=lambda x:np.arange(int(x*SR))/SR; rng=np.random.default_rng(3); nz=rng.normal(0,1,int(.35*SR)); nz=nz-np.convolve(nz,np.ones(40)/40,'same'); wh=box(nz,6)*np.sin(np.pi*t(.35)/.35)**3
sfx=np.zeros(N); vr=rms(v[act])
for at in (subs[4]["start"],subs[9]["start"]):  # 반대로 / 판정
    x=wh*vr*10**(-25/20)/rms(wh); s=int((at-0.18)*SR); sfx[s:s+len(x)]+=x
mix=v+bed+sfx; L=lambda x:20*np.log10(rms(x)); print("bed rel dB",round(L(bed[act])-L(v[act]),1))
sf.write(f"{O}/pre.wav",np.stack([mix,mix],1),SR,subtype="FLOAT")
