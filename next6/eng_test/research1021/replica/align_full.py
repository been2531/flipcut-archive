import json,numpy as np,soundfile as sf
from faster_whisper import WhisperModel
m=WhisperModel("medium.en",device="cpu",compute_type="int8")
r,_=m.transcribe(sf.read("orig_16k.wav",dtype="float32")[0],word_timestamps=True,language="en",beam_size=5,initial_prompt=open('full.txt').read()[:400],condition_on_previous_text=True)
W=[[round(w.start,3),round(w.end,3),w.word.strip()] for x in r for w in x.words]
json.dump(W,open('orig_words.json','w')); print(len(W)); print(" ".join(w[2] for w in W))
