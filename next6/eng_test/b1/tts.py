"""B1 narration: Supertonic M1, speed 0.90, steps 12 (same as A1 narrator / voices/tuned.py)."""
import json, subprocess, sys, soundfile as sf, numpy as np
L=[("N01","This country rewired seventeen million homes."),
   ("N01b","It took thirty-two years."),
   ("N02","Most of the world runs on two-twenty volts or more."),
   ("N02b","The US and Japan stayed lower."),
   ("N03","Korea was a one-ten country too, with flat plugs."),
   ("N04","But new appliances made lights flicker and fuses blow."),
   ("N05","In 1973, in Samcheok, workers began switching homes to two-twenty."),
   ("N06","House by house, until 2005."),
   ("N07","Flat plugs became round ones."),
   ("N08","The payoff? Twice the power through the same wires, and seventy-five percent less loss."),
   ("N09","Almost every home switched. A few simply refused."),
   ("N10","So... what's in your wall?")]
only=set(sys.argv[1:])
out=json.load(open("tts/lines.json")) if only else {}
for i,t in L:
    if only and i not in only: continue
    p=f"tts/{i}.wav"
    subprocess.run(['flock','/tmp/supertonic.lock','/workspace/venv-supertonic/bin/supertonic','tts',t,'-o',p,'--voice','M1','--lang','en','--steps','12','--speed','0.90'],check=True,capture_output=True)
    subprocess.run(["ffmpeg","-v","error","-y","-i",p,"-ar","48000","-ac","1",f"tts/{i}_48k.wav"],check=True)
    x,sr=sf.read(f"tts/{i}_48k.wav"); idx=np.where(np.abs(x)>0.02*np.abs(x).max())[0]
    out[i]=dict(text=t,dur=round(len(x)/sr,3),on=round(idx[0]/sr,3),off=round(idx[-1]/sr,3)); print(i,out[i],flush=True)
json.dump(out,open("tts/lines.json","w"),indent=1)
print("total speech",round(sum(v["off"]-v["on"] for v in out.values()),2))
