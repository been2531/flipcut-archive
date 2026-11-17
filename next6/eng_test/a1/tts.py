import json, subprocess, soundfile as sf, numpy as np
from kokoro_onnx import Kokoro
k=Kokoro('/home/box/.cache/kokoro/kokoro-v1.0.onnx','/home/box/.cache/kokoro/voices-v1.0.bin')
L=[("L01","wall","Hey! Kick me! Seriously, kick me!"),
   ("L02","bear","Why would I kick a wall?!"),
   ("L03","wall","Because I'm not concrete. I'm thin board, built to break."),
   ("L04","wall","If fire blocks your front door, you break through me to your neighbor's side."),
   ("L05","bear","Wait... is that a thing in Korea?"),
   ("L06","narr","It is. Many Korean apartments need a balcony escape space, or a breakable wall like this one."),
   ("L07","wall","The problem? People park washing machines right in front of me."),
   ("L07b","wall","Mmph!"),
   ("L08","bear","So keep it clear!"),
   ("L08b","wall","And look for my sign."),
   ("L09","wall","Knock knock. Sounds hollow? That's me."),
   ("L10","wall","Now... kick me!")]
out={}
for i,who,t in L:
    p=f"tts/{i}.wav"
    if who=="narr":
        subprocess.run(['flock','/tmp/supertonic.lock','/workspace/venv-supertonic/bin/supertonic','tts',t,'-o',p,'--voice','M1','--lang','en','--steps','12','--speed','0.90'],check=True,capture_output=True)
    else:
        v,s=("am_fenrir",1.15) if who=="wall" else ("af_bella",1.05)
        a,sr=k.create(t,voice=v,speed=s,lang='en-us'); sf.write(p,a,sr)
    x,sr=sf.read(p); x=x if x.ndim==1 else x.mean(1)
    idx=np.where(np.abs(x)>0.02*np.abs(x).max())[0]
    out[i]=dict(who=who,text=t,sr=sr,dur=round(len(x)/sr,3),on=round(idx[0]/sr,3),off=round(idx[-1]/sr,3))
    print(i,out[i])
json.dump(out,open("tts/lines.json","w"),indent=1)
