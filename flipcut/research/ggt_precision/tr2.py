import json, time, numpy as np
from faster_whisper import WhisperModel
t0=time.time()
pcm = np.fromfile("raw/uk16k.pcm", dtype=np.int16).astype(np.float32)/32768.0
m = WhisperModel("base.en", device="cpu", compute_type="int8", cpu_threads=2)
print("load", round(time.time()-t0,1), "audio_s", round(len(pcm)/16000,2), flush=True)
segs, info = m.transcribe(pcm, language="en", word_timestamps=True, vad_filter=False, beam_size=1, condition_on_previous_text=False)
out=[]
for s in segs:
    out.append({"s":round(s.start,2),"e":round(s.end,2),"t":s.text.strip(),"w":[[w.word.strip(), round(w.start,2), round(w.end,2)] for w in (s.words or [])]})
json.dump({"dur": info.duration, "segments": out}, open("raw/uk_whisper.json","w"), ensure_ascii=False, indent=1)
print("elapsed", round(time.time()-t0,1), "segs", len(out), "words", sum(len(s["w"]) for s in out), flush=True)
for s in out[:12]: print(s["s"], s["e"], s["t"][:70])
