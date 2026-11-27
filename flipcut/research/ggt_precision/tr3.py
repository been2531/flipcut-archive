import json, time, numpy as np, sys
from faster_whisper import WhisperModel
pcm_path, out = sys.argv[1], sys.argv[2]
pcm = np.fromfile(pcm_path, dtype=np.int16).astype(np.float32)/32768.0
m = WhisperModel("base.en", device="cpu", compute_type="int8", cpu_threads=2)
t0=time.time()
segs, info = m.transcribe(pcm, language="en", word_timestamps=True, vad_filter=False, beam_size=1, condition_on_previous_text=False)
o=[]
for s in segs:
    o.append({"s":round(s.start,2),"e":round(s.end,2),"t":s.text.strip(),"w":[[w.word.strip(), round(w.start,2), round(w.end,2)] for w in (s.words or [])]})
json.dump({"dur": info.duration, "segments": o}, open(out,"w"), ensure_ascii=False, indent=1)
nw=sum(len(s["w"]) for s in o)
print("elapsed", round(time.time()-t0,1), "segs", len(o), "words", nw, "wpm", round(nw/info.duration*60,1))
for s in o: print(s["s"], "-", s["e"], s["t"])
