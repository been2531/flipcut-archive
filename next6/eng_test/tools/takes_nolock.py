# venv-kokoro: python takes_nolock.py <ep_dir> lines.json  → tts/<k>.wav, <k>_c.wav, words.json, takes.json (best-of-N Supertonic takes by Whisper WER)
import sys,json,subprocess,numpy as np,soundfile as sf,re,os,hashlib,jiwer
from faster_whisper import WhisperModel
D=sys.argv[1]; lines=json.load(open(sys.argv[2])); os.makedirs(f"{D}/tts",exist_ok=True)
PR_PATH="/workspace/next6/eng_test/geo_template/pronunciations.json"
PR=json.load(open(PR_PATH)) if os.path.exists(PR_PATH) else {}
try: SPEED=float(json.load(open(f"{D}/episode.json")).get("tts_speed",0.92))   # (2026-11-03) per-episode Supertonic speed; house default 0.92
except Exception: SPEED=0.92
m=WhisperModel("medium.en",device="cpu",compute_type="int8")
NUMW=set("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth twentieth thirtieth".split())
norm=lambda s:" ".join(w for w in re.sub(r"[^a-z0-9' ]"," ",s.lower().replace("-"," ")).split() if w not in NUMW and not re.search(r"\d",w))
def load16(p): return np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",p,"-f","f32le","-ac","1","-ar","16000","-"],capture_output=True).stdout,np.float32)
def text(a,pad=8000):
    segs,_=m.transcribe(np.pad(a,(pad,pad)),language="en",condition_on_previous_text=False,beam_size=5); return " ".join(s.text for s in segs).strip()
def words(a,n):
    best=None
    for pad in (8000,16000,4000):
        segs,_=m.transcribe(np.pad(a,(pad,pad)),word_timestamps=True,language="en",condition_on_previous_text=False,beam_size=5)
        w=[[round(x.start-pad/16000,3),round(x.end-pad/16000,3),x.word.strip()] for s in segs for x in s.words]
        if len(w)==n: return w
        if best is None or abs(len(w)-n)<abs(len(best)-n): best=w
    return best
info=json.load(open(f"{D}/tts/takes.json")) if os.path.exists(f"{D}/tts/takes.json") else {}
ww=json.load(open(f"{D}/tts/words.json")) if os.path.exists(f"{D}/tts/words.json") else {}
for k,txt in lines.items():
    tts_txt=txt; resp_used=None
    for pname,pentry in PR.items():
        if not isinstance(pentry,dict) or not pentry.get("tts"): continue
        if pname.lower() in txt.lower() and pentry["tts"]!=pname:
            tts_txt=re.sub(re.escape(pname),pentry["tts"],tts_txt,flags=re.I)
            resp_used=pentry["tts"]
    h=hashlib.md5((txt+"|"+str(resp_used)+("" if SPEED==0.92 else "|sp%.2f"%SPEED)).encode()).hexdigest()[:10]
    if info.get(k,{}).get("hash")==h and os.path.exists(f"{D}/tts/{k}_c.wav"): continue
    best=None
    for take in range(5):
        raw=f"{D}/tts/{k}_raw{take}.wav"
        subprocess.run(['/workspace/venv-supertonic/bin/supertonic','tts',tts_txt,'-o',raw,'--voice','M1','--lang','en','--steps','12','--speed','%.2f'%SPEED],check=True,capture_output=True)
        x,sr=sf.read(raw); x=x if x.ndim==1 else x.mean(1)
        idx=np.where(np.abs(x)>0.02*np.abs(x).max())[0]
        x=x[max(0,idx[0]-int(0.01*sr)):min(len(x),idx[-1]+int(0.08*sr))].copy()
        n=int(0.004*sr); x[:n]*=np.linspace(0,1,n); n=int(0.03*sr); x[-n:]*=np.linspace(1,0,n)
        t=f"{D}/tts/{k}_t{take}.wav"; sf.write(t,x,sr)
        heard=text(load16(t)); wer=jiwer.wer(norm(txt),norm(heard)) if norm(heard) else 1.0
        print(k,"take",take,"WER %.2f"%wer,"|",heard,flush=True)
        if best is None or wer<best[0]: best=(wer,t,heard,take)
        if wer==0: break
    wer,t,heard,take=best
    subprocess.run(["ffmpeg","-v","error","-y","-i",t,"-ar","48000","-ac","1",f"{D}/tts/{k}.wav"],check=True)
    subprocess.run(["ffmpeg","-v","error","-y","-i",f"{D}/tts/{k}.wav","-af","highpass=f=70,acompressor=threshold=-24dB:ratio=3:attack=4:release=90:knee=4:makeup=1","-ar","48000",f"{D}/tts/{k}_c.wav"],check=True)
    ww[k]=words(load16(f"{D}/tts/{k}.wav"),len(txt.split()))
    entry=dict(hash=h,wer=wer,heard=heard,take=take)
    if resp_used: entry["respelling"]=resp_used
    info[k]=entry
    json.dump(info,open(f"{D}/tts/takes.json","w"),indent=1); json.dump(ww,open(f"{D}/tts/words.json","w"),indent=1)
for f in os.listdir(f"{D}/tts"):
    if "_raw" in f or "_t" in f:
        try: os.remove(f"{D}/tts/{f}")
        except Exception: pass
print("WER:",{k:round(v["wer"],2) for k,v in info.items() if k in lines})
