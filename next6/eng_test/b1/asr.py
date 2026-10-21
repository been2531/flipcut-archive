import json,sys,wave,numpy as np
from faster_whisper import WhisperModel
m=WhisperModel("small.en",device="cpu",compute_type="int8")
L=json.load(open("tts/lines.json")); out={}
for k in L:
    w=wave.open(f"tts/{k}_sq16.wav"); x=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float32)/32768
    segs,_=m.transcribe(x,word_timestamps=True,language="en")
    ws=[dict(w=w.word.strip(),s=round(w.start,2),e=round(w.end,2)) for s in segs for w in s.words]
    out[k]=ws; print(k,"|",L[k]["text"],"|"," ".join(w["w"] for w in ws),flush=True)
json.dump(out,open("tts/words.json","w"),indent=0)
