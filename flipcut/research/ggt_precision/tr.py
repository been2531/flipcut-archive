import json, sys, time
from faster_whisper import WhisperModel
t0=time.time()
m = WhisperModel("base.en", device="cpu", compute_type="int8", cpu_threads=2)
print("model load", round(time.time()-t0,1), flush=True)
segs, info = m.transcribe("../../downloads/ggt_uk_audiocap.wav", language="en", word_timestamps=True, vad_filter=False, beam_size=1, condition_on_previous_text=False)
out=[]
for s in segs:
    out.append({"s":round(s.start,2),"e":round(s.end,2),"t":s.text.strip(),
                "w":[[w.word, round(w.start,2), round(w.end,2)] for w in (s.words or [])]})
json.dump({"dur": info.duration, "lang": info.language, "segments": out}, open("raw/uk_whisper.json","w"), ensure_ascii=False, indent=1)
print("elapsed", round(time.time()-t0,1), "segs", len(out), flush=True)
print(json.dumps([ (s["s"], s["t"]) for s in out ], ensure_ascii=False)[:1500])
