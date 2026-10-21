"""trim lead/tail and squeeze intra-line silences (>0.22 s → 0.16 s) → tts/<id>_sq.wav"""
import json,numpy as np,soundfile as sf
SR=48000; L=json.load(open("tts/lines.json")); out={}
for k in L:
    x,_=sf.read(f"tts/{k}_48k.wav"); hop=int(.01*SR); n=len(x)//hop
    e=np.array([np.sqrt(np.mean(x[i*hop:(i+1)*hop]**2)) for i in range(n)]); th=0.03*e.max(); v=e>th
    on=np.argmax(v); off=n-np.argmax(v[::-1]); segs=[]; i=on
    keep=np.ones(n,bool); keep[:max(0,on-3)]=False; keep[min(n,off+6):]=False
    i=on
    while i<off:
        if not v[i]:
            j=i
            while j<off and not v[j]: j+=1
            if j-i>22: keep[i+8:j-8]=False
            i=j
        else: i+=1
    y=np.concatenate([x[i*hop:(i+1)*hop] for i in range(n) if keep[i]])
    sf.write(f"tts/{k}_sq.wav",y,SR); out[k]=round(len(y)/SR,3)
print(out, "sum",round(sum(out.values()),2))
json.dump(out,open("tts/sq.json","w"))
