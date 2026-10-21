import sys,json,numpy as np,soundfile as sf,subprocess
from faster_whisper import WhisperModel
m=WhisperModel("medium.en",device="cpu",compute_type="int8")
f=sys.argv[1]; S=json.loads(sys.argv[2])
a=np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",f,"-f","f32le","-ac","1","-ar","16000","-"],capture_output=True).stdout,np.float32)
cuts=[0]+[(x+y)/2 for x,y in S[1:-1]]+[len(a)/16000]
R=[]
for t0,t1 in zip(cuts[:-1],cuts[1:]):
    seg=np.pad(a[int(t0*16000):int(t1*16000)],(8000,8000))
    s,_=m.transcribe(seg,language="en",beam_size=5,word_timestamps=True,condition_on_previous_text=False)
    W=[[round(t0+w.start-0.5,3),round(t0+w.end-0.5,3),w.word.strip()] for x in s for w in x.words]
    R.append([round(t0,2),round(t1,2),W]); print(round(t0,2),round(t1,2)," ".join(w[2] for w in W),flush=True)
json.dump(R,open(f+'.segs.json','w'))
