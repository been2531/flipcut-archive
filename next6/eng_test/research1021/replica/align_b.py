import json,soundfile as sf,numpy as np
from faster_whisper import WhisperModel
m=WhisperModel("medium.en",device="cpu",compute_type="int8")
A=sf.read("orig_16k.wav",dtype="float32")[0]
out=[]
for s0 in np.arange(6.0,27.0,3.0):
    a=A[int(s0*16000):int((s0+5)*16000)]; a=a/ (np.abs(a).max()+1e-6)*0.9
    r,_=m.transcribe(np.pad(a,(8000,8000)),word_timestamps=True,language="en",beam_size=5,vad_filter=False,condition_on_previous_text=False,no_speech_threshold=None,log_prob_threshold=None)
    ws=[(round(w.start-0.5+s0,2),round(w.end-0.5+s0,2),w.word.strip()) for x in r for w in x.words]
    print(s0,' '.join(f'{w[2]}@{w[0]}' for w in ws),flush=True); out.append((s0,ws))
json.dump(out,open('orig_words_b.json','w'))
