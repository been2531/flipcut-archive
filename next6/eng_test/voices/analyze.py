import numpy as np, soundfile as sf, parselmouth, jiwer, re, json, subprocess, io
from faster_whisper import WhisperModel
REF="Hey! Kick me! Seriously, kick me! Why would I kick a wall? Because I'm not concrete. I'm thin board, built to break."
def normt(s): s=s.lower().replace("i'm","i am"); return re.sub(r"[^a-z ]"," ",s).split()
NW=len(normt(REF.replace("I'm","Im")))  # 22 words spoken
files=["s1_supertonic_M1","s2_supertonic_M2","s3_supertonic_M3","s4_supertonic_M4","s5_supertonic_M5","s6_supertonic_F1","s7_char_supertonic_wallM3_bearF2",
       "k1_am_michael","k2_am_adam","k3_am_fenrir","k4_am_puck","k5_bm_george","k6_bm_lewis","k7_char_wallPuck_bearHeart","k8_char_wallFenrir_bearBella"]
raw={"s7_char_supertonic_wallM3_bearF2":"raw/s7_char.wav","k7_char_wallPuck_bearHeart":"raw/k7.wav","k8_char_wallFenrir_bearBella":"raw/k8.wav"}
m=WhisperModel("small.en",device="cpu",compute_type="int8")
rows=[]
for f in files:
    rp=raw.get(f,f"raw/{f}.wav"); x,sr=sf.read(rp); x=x if x.ndim==1 else x.mean(1)
    clip=int((np.abs(x)>=0.999).sum())
    # active speech: 20ms frames above -40 dBFS rel peak
    fr=int(sr*0.02); n=len(x)//fr; e=np.array([np.sqrt(np.mean(x[i*fr:(i+1)*fr]**2))+1e-9 for i in range(n)])
    db=20*np.log10(e/e.max()); act=(db>-35).sum()*0.02
    wpm=NW/act*60
    # final mp3 decode for true peak & dc
    snd=parselmouth.Sound(rp); p=snd.to_pitch(pitch_floor=60,pitch_ceiling=500); f0=p.selected_array['frequency']; f0=f0[f0>0]
    st=12*np.log2(f0/np.median(f0)); semistd=float(np.std(st)); med=float(np.median(f0))
    a16=np.frombuffer(subprocess.run(["ffmpeg","-v","0","-i",f+".mp3","-ar","16000","-ac","1","-f","f32le","-"],capture_output=True).stdout,dtype=np.float32)
    segs,_=m.transcribe(a16,language="en",beam_size=5)
    segs=list(segs); hyp=" ".join(s.text for s in segs); lp=float(np.mean([s.avg_logprob for s in segs]))
    wer=jiwer.wer(" ".join(normt(REF))," ".join(normt(hyp)))
    rows.append(dict(f=f,wer=round(wer*100,1),wpm=round(wpm),semistd=round(semistd,2),f0=round(med),clip=clip,lp=round(lp,3),hyp=hyp.strip()))
    print(rows[-1],flush=True)
json.dump(rows,open("analysis.json","w"),indent=1,ensure_ascii=False)
