import sys,json,numpy as np,subprocess
sys.argv=["x"]
from faster_whisper import WhisperModel
m=WhisperModel("medium.en",device="cpu",compute_type="int8")
def load16(p): return np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",p,"-f","f32le","-ac","1","-ar","16000","-"],capture_output=True).stdout,np.float32)
lines=json.load(open("/workspace/next6/eng_test/country/kourou-rocket/ggt/lines.json"))
out={}
for k in ["L03","L05"]:
    a=load16(f"{k}_c_i16.wav"); n=len(lines[k].split())
    segs,_=m.transcribe(np.pad(a,(8000,8000)),language="en",condition_on_previous_text=False,beam_size=5); heard=" ".join(s.text for s in segs).strip()
    best=None
    for pad in (8000,16000,4000):
        segs,_=m.transcribe(np.pad(a,(pad,pad)),word_timestamps=True,language="en",condition_on_previous_text=False,beam_size=5)
        w=[[round(x.start-pad/16000,3),round(x.end-pad/16000,3),x.word.strip()] for s in segs for x in s.words]
        if len(w)==n: best=w;break
        if best is None or abs(len(w)-n)<abs(len(best)-n): best=w
    out[k]=dict(heard=heard,n=n,words=best); print(k,"|",heard,"| nwords",len(best),"expected",n,flush=True)
json.dump(out,open("words_old.json","w"),indent=1)
