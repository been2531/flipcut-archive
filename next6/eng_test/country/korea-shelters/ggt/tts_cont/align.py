import sys,json,numpy as np,subprocess,re,jiwer
from faster_whisper import WhisperModel
m=WhisperModel("medium.en",device="cpu",compute_type="int8")
f=sys.argv[1]
a=np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",f,"-f","f32le","-ac","1","-ar","16000","-"],capture_output=True).stdout,np.float32)
pad=8000; segs,_=m.transcribe(np.pad(a,(pad,pad)),word_timestamps=True,language="en",condition_on_previous_text=False,beam_size=5,vad_filter=True,vad_parameters=dict(min_silence_duration_ms=300),initial_prompt="Civil-defense shelters in South Korea. Naver, Kakao Map, T map.")
W=[[round(x.start-pad/16000,3),round(x.end-pad/16000,3),x.word.strip()] for s in segs for x in s.words]
heard=" ".join(w[2] for w in W); ref=open('full.txt').read()
n=lambda s:" ".join(re.sub(r"[^a-z0-9' ]"," ",s.lower().replace('-',' ')).split())
print('WER',round(jiwer.wer(n(ref),n(heard)),3)); print(heard)
json.dump(W,open(f+'.words.json','w'))
g=[W[i+1][0]-W[i][1] for i in range(len(W)-1)]; print('nwords',len(W),'gaps>0.12',sum(x>0.12 for x in g),'median gap>0.12',np.median([x for x in g if x>0.12]) if any(x>0.12 for x in g) else 0, 'max',max(g) if g else 0)
