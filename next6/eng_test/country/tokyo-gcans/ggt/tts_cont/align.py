import sys,json,numpy as np,subprocess,re,jiwer
from faster_whisper import WhisperModel
m=WhisperModel("medium.en",device="cpu",compute_type="int8")
for f in sys.argv[1:]:
    a=np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",f,"-f","f32le","-ac","1","-ar","16000","-"],capture_output=True).stdout,np.float32)
    pad=8000; segs,_=m.transcribe(np.pad(a,(pad,pad)),word_timestamps=True,language="en",condition_on_previous_text=False,beam_size=5,initial_prompt="Kasukabe, Tokyo, Edogawa River. Football field.")
    W=[[round(x.start-pad/16000,3),round(x.end-pad/16000,3),x.word.strip()] for s in segs for x in s.words]
    heard=" ".join(w[2] for w in W); ref=open('full.txt').read()
    NUM="zero one two three four five six seven eight nine ten twenty thirty forty fifty hundred seventy".split()
    n=lambda s:" ".join(w for w in re.sub(r"[^a-z0-9' ]"," ",s.lower().replace('-',' ')).split() if not re.search(r"\d",w) and w not in NUM)
    print(f,'WER(non-num)',round(jiwer.wer(n(ref),n(heard)),3)); print(heard,flush=True)
    json.dump(W,open(f+'.words.json','w'))
