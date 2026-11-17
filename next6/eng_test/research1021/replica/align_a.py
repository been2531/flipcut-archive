import json,soundfile as sf
from faster_whisper import WhisperModel
m=WhisperModel("medium.en",device="cpu",compute_type="int8")
a=sf.read("orig_16k.wav",dtype="float32")[0][:16000*27]
r,_=m.transcribe(a,word_timestamps=True,language="en",beam_size=5,vad_filter=False,condition_on_previous_text=False)
W=[[round(w.start,3),round(w.end,3),w.word.strip()] for x in r for w in x.words]
json.dump(W,open('orig_words_a.json','w')); print(len(W)); print(" ".join(f"{w[2]}@{w[0]}" for w in W))
