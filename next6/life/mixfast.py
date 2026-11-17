# Same math as supertonic_cues.py --bed-rel-db path (light duck, static gain), FFT convolution for speed.
import json,sys,subprocess,numpy as np,soundfile as sf
from scipy.signal import fftconvolve
tmp,subs,bed_f,out,rel,duck,dur,cta=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4],float(sys.argv[5]),float(sys.argv[6]),float(sys.argv[7]),float(sys.argv[8])
cues=json.load(open(subs)); st=round(dur-cta,3); cues[-1]["start"]=st; cues[-2]["end"]=min(cues[-2]["end"],st)
SR=48000; N=int(round(dur*SR)); vo=np.zeros(N)
for i,c in enumerate(cues):
    w,_=sf.read(f"{tmp}/v{i:02d}.wav"); w=w if w.ndim==1 else w.mean(1); s=int(round(c["start"]*SR)); w=w[:max(0,N-s)]; vo[s:s+len(w)]+=w
subprocess.run(["ffmpeg","-v","error","-y","-stream_loop","-1","-i",bed_f,"-t",f"{dur:.3f}","-ar",str(SR),"-ac","1","/tmp/_bed.wav"],check=True)
bed,_=sf.read("/tmp/_bed.wav"); bed=np.pad(bed,(0,max(0,N-len(bed))))[:N]
win=int(0.05*SR); env=np.sqrt(np.maximum(fftconvolve(vo**2,np.ones(win)/win,"same"),0))
act=env>10**(-40/20)*env.max(); rms=lambda x:np.sqrt(np.mean(x**2))+1e-12
bed*=rms(vo[act])*10**(rel/20)/rms(bed)
k=int(0.4*SR); speak=fftconvolve(act.astype(float),np.ones(k),"same")>0.5
g=np.where(speak,10**(-duck/20),1.0); r=int(0.25*SR); g=fftconvolve(g,np.ones(r)/r,"same")
fi,fo=int(0.08*SR),int(0.35*SR); fade=np.ones(N); fade[:fi]=np.linspace(0,1,fi); a0=N-int(0.45*SR); fade[a0:a0+fo]=np.linspace(1,0,fo); fade[a0+fo:]=0
mix=vo+bed*g*fade; pk=np.abs(mix).max(); mix*=10**(-1.5/20)/pk  # static gain to -1.5 dBFS peak, no limiter
on=speak&act; sf.write(out,np.stack([mix,mix],1),SR); sf.write(out.replace(".wav","-voice.wav"),vo,SR)
print(f"bed vs voice while speaking {20*np.log10(rms((bed*g*fade)[on])/rms(vo[on])):.1f} dB; static gain {20*np.log10(10**(-1.5/20)/pk):+.1f} dB")
