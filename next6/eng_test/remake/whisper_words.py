# usage: venv-kokoro python whisper_words.py out.json wav1 wav2 ...  → {name:[[start,end,word],...]} (seconds within the wav)
import sys,json,subprocess,numpy as np,os
from faster_whisper import WhisperModel
m=WhisperModel("medium.en",device="cpu",compute_type="int8"); out={}
for p in sys.argv[2:]:
    a=np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",p,"-f","f32le","-ac","1","-ar","16000","-"],capture_output=True).stdout,np.float32)
    segs,_=m.transcribe(np.pad(a,(8000,8000)),word_timestamps=True,language="en",condition_on_previous_text=False,beam_size=5)
    out[os.path.basename(p)[:-4]]=[[round(w.start-0.5,3),round(w.end-0.5,3),w.word.strip()] for s in segs for w in s.words]
json.dump(out,open(sys.argv[1],"w"),indent=1)
