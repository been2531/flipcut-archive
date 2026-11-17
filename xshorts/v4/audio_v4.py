import json,subprocess,numpy as np,soundfile as sf
SR=48000; O="/workspace/xshorts/v4/ep02"; subs=json.load(open(f"{O}/subs.json")); T=subs[-1]["end"]; N=int(T*SR)
v=np.zeros(N)
for i,s in enumerate(subs):
    a,_=sf.read(f"{O}/a/v{i:02d}.wav"); st=int(s["start"]*SR); a=a[:N-st]; v[st:st+len(a)]+=a
subprocess.run(["ffmpeg","-v","error","-y","-ss","69","-t",str(T+1),"-i","/workspace/next6/lib2/9-apprehensive.mp3","-ar","48000","-ac","1",f"{O}/bed.wav"],check=True)
b,_=sf.read(f"{O}/bed.wav"); b=np.pad(b,(0,N))[:N]; rms=lambda x:np.sqrt(np.mean(x**2))+1e-12
act=np.abs(v)>0.01*np.abs(v).max(); b*=rms(v[act])*10**(-25/20)/rms(b[act])
fd=np.ones(N); fd[:int(.3*SR)]=np.linspace(0,1,int(.3*SR)); fd[-int(1*SR):]=np.linspace(1,0,int(1*SR)); b*=fd
print("bed rel",round(20*np.log10(rms(b[act])/rms(v[act])),1))
sf.write(f"{O}/pre.wav",np.stack([v+b,v+b],1),SR,subtype="FLOAT")
