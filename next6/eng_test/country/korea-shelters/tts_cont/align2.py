import sys,json,numpy as np,subprocess,re,jiwer
from faster_whisper import WhisperModel
m=WhisperModel("medium.en",device="cpu",compute_type="int8")
f=sys.argv[1]
a=np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",f,"-f","f32le","-ac","1","-ar","16000","-"],capture_output=True).stdout,np.float32)
D=len(a)/16000; W=[]; win=8.0; hop=5.0; s=0.0
while s<D:
    seg=a[int(s*16000):int((s+win)*16000)]
    r,_=m.transcribe(np.pad(seg,(8000,8000)),word_timestamps=True,language="en",condition_on_previous_text=False,beam_size=5,no_speech_threshold=None,log_prob_threshold=None)
    core0=s+(0 if s==0 else 1.5); core1=s+win-1.5 if s+win<D else D+1
    for x in r:
        for w in x.words:
            st=w.start-0.5+s; en=w.end-0.5+s; mid=(st+en)/2
            if core0<=mid<core1: W.append([round(st,3),round(en,3),w.word.strip()])
    s+=hop
W.sort()
heard=" ".join(w[2] for w in W); ref=open('full.txt').read()
n=lambda q:" ".join(re.sub(r"[^a-z0-9' ]"," ",q.lower().replace('-',' ')).split())
print('WER',round(jiwer.wer(n(ref),n(heard)),3),'n',len(W)); print(heard)
json.dump(W,open(f+'.words.json','w'))
g=[W[i+1][0]-W[i][1] for i in range(len(W)-1)]; gg=[x for x in g if x>0.12]
print('gaps>0.12',len(gg),'per min',round(len(gg)/D*60,1),'median',round(float(np.median(gg)),2) if gg else 0,'max',round(max(g),2))
