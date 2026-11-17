import json, subprocess, soundfile as sf, numpy as np, sys
L=[("N1","In Korea, this wall is made to be kicked."),
   ("N2","It's not concrete. It's thin gypsum board, between two balconies."),
   ("N3","Korean law requires it, or an escape space, in apartments four floors and up."),
   ("N4","If fire blocks your front door, you kick through it to your neighbor's side."),
   ("N5","The problem? People block it with washing machines and boxes."),
   ("N6","So knock on it. If it sounds hollow, that's the one."),
   ("N7","Look for the sign, and keep it clear.")]
only=sys.argv[1:]
out=json.load(open("v2/tts/lines.json")) if only else {}
for i,t in L:
    if only and i not in only: continue
    p=f"v2/tts/{i}_raw.wav"
    subprocess.run(['flock','/tmp/supertonic.lock','/workspace/venv-supertonic/bin/supertonic','tts',t,'-o',p,'--voice','M1','--lang','en','--steps','12','--speed','0.90'],check=True,capture_output=True)
    x,sr=sf.read(p); x=x if x.ndim==1 else x.mean(1)
    idx=np.where(np.abs(x)>0.02*np.abs(x).max())[0]
    a=max(0,idx[0]-int(0.01*sr)); b=min(len(x),idx[-1]+int(0.08*sr)); x=x[a:b]
    x[:int(0.004*sr)]*=np.linspace(0,1,int(0.004*sr)); x[-int(0.03*sr):]*=np.linspace(1,0,int(0.03*sr))
    sf.write(f"v2/tts/{i}_trim.wav",x,sr)
    subprocess.run(["ffmpeg","-v","error","-y","-i",f"v2/tts/{i}_trim.wav","-ar","48000","-ac","1",f"v2/tts/{i}.wav"],check=True)
    y,_=sf.read(f"v2/tts/{i}.wav")
    out[i]=dict(text=t,dur=round(len(y)/48000,3))
    print(i,out[i])
json.dump(out,open("v2/tts/lines.json","w"),indent=1)
print("total speech %.2fs"%sum(v["dur"] for v in out.values()))
