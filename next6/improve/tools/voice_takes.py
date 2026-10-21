"""Re-take Supertonic lines: N takes per cue, keep the take with the lowest crest (peak/active-RMS) that fits its slot.
Current voice.wav slice is candidate 0. Each chosen take is level-matched (active RMS) to the original line. No limiter.
usage: voice_takes.py <voice.json> <voice.wav in/out> --dur 21 --takes 4 [--only 1,6,7]"""
import argparse,json,re,subprocess,tempfile,shutil
from pathlib import Path
import numpy as np,soundfile as sf
ap=argparse.ArgumentParser();ap.add_argument("subs");ap.add_argument("voice");ap.add_argument("--dur",type=float,required=True)
ap.add_argument("--takes",type=int,default=4);ap.add_argument("--only",default="");ap.add_argument("--tail-ms",type=int,default=80)
a=ap.parse_args()
import supertonic
tts=supertonic.TTS(model="supertonic-3");style=tts.get_voice_style("M1")
cues=json.loads(Path(a.subs).read_text());SR=48000
v,_=sf.read(a.voice);shutil.copy(a.voice,a.voice.replace(".wav","_pre_takes.wav"))
N=int(a.dur*SR);v=np.pad(v,(0,max(0,N-len(v))))[:N]
only={int(x) for x in a.only.split(",") if x}
tmp=Path(tempfile.mkdtemp())
def stats(w):
    act=np.abs(w)>0.01;r=np.sqrt(np.mean(w[act]**2));return np.abs(w).max(),r
out=v.copy()
for i,c in enumerate(cues):
    if only and i not in only: continue
    st=int(c["start"]*SR);en=int(((cues[i+1]["start"] if i+1<len(cues) else a.dur))*SR)
    orig=v[st:en];pk0,r0=stats(orig);best=(pk0/r0,orig,"orig");room=(en-st)/SR
    text=c.get("say") or re.sub(r"\[\[|\]\]","",c["text"]).strip()
    for k in range(a.takes):
        wav,_=tts.synthesize(text,voice_style=style,total_steps=10,speed=1.0,lang="ko",silence_duration=0.0)
        raw=tmp/f"r{i}_{k}.wav";tts.save_audio(wav,str(raw));tr=tmp/f"t{i}_{k}.wav"
        subprocess.run(["ffmpeg","-v","error","-y","-i",str(raw),"-ar","48000","-ac","1","-af",
          f"silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,apad=pad_dur={a.tail_ms/1000}",str(tr)],check=True)
        w,_=sf.read(str(tr))
        if len(w)/SR>room+0.05: continue
        pk,r=stats(w);w=w*(r0/r)
        if pk/r<best[0]: best=(pk/r,w,f"take{k}")
    seg=np.zeros(en-st);seg[:min(len(best[1]),en-st)]=best[1][:en-st];out[st:en]=seg
    print(f"cue{i} {c['start']:5.1f}s crest orig {20*np.log10(pk0/r0):.1f} -> {20*np.log10(best[0]):.1f} dB ({best[2]})",flush=True)
sf.write(a.voice,out,SR)
