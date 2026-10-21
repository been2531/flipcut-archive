import sys,numpy as np,subprocess
from faster_whisper import WhisperModel
m=WhisperModel("medium.en",device="cpu",compute_type="int8")
f=sys.argv[1]
a=np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",f,"-f","f32le","-ac","1","-ar","16000","-"],capture_output=True).stdout,np.float32)
for t0 in range(0,44,8):
    s,_=m.transcribe(a[t0*16000:(t0+9)*16000],language="en",beam_size=5,condition_on_previous_text=False)
    print(t0," ".join(x.text for x in s))
