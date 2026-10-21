import subprocess, sys, numpy as np, soundfile as sf
sys.path.insert(0,'.')
from make import norm, concat, R
from kokoro_onnx import Kokoro
k=Kokoro('/home/box/.cache/kokoro/kokoro-v1.0.onnx','/home/box/.cache/kokoro/voices-v1.0.bin')
L=["Hey! Kick me! Seriously, kick me!","Why would I kick a wall?","Because I'm not concrete. I'm thin board, built to break."]
def span(p):
    x,sr=sf.read(p); x=x if x.ndim==1 else x.mean(1); i=np.where(np.abs(x)>0.02*np.abs(x).max())[0]; return (i[-1]-i[0])/sr
for name,kind,v,sp in [("t1_supertonic_M1_speed090","st","M1",0.90),("t2_kokoro_fenrir_speed085","k","am_fenrir",0.85)]:
    ps=[];tot=0
    for i,t in enumerate(L):
        o=f"{R}/{name}_{i}.wav"
        if kind=="st": subprocess.run(['flock','/tmp/supertonic.lock','/workspace/venv-supertonic/bin/supertonic','tts',t,'-o',o,'--voice',v,'--lang','en','--steps','12','--speed',str(sp)],check=True,capture_output=True)
        else:
            a,sr=k.create(t,voice=v,speed=sp,lang='en-us'); sf.write(o,a,sr)
        ps.append(o); tot+=span(o)
    concat(ps,f"{R}/{name}.wav",0.35); norm(f"{R}/{name}.wav",f"{name}.mp3"); print(name, round(22/tot*60),"wpm")
