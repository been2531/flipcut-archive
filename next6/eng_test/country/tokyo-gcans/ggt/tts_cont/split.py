"""split one continuous take into tts/<L>_c.wav at mid-pauses between lines + per-word times (difflib match of whisper words, interpolated)."""
import json,re,difflib,sys,numpy as np,soundfile as sf,subprocess
src=sys.argv[1]; L=json.load(open('lines.json')); keys=list(L)
A=json.load(open(src+'.words.json')); a,sr=sf.read(src); a=a if a.ndim==1 else a.mean(1)
NUMS={"22":"twenty-two","177":"a hundred seventy-seven","59":"fifty-nine","500":"five hundred","50":"fifty","200":"two hundred"}
n=lambda s:re.sub(r"[^a-z0-9']","",s.lower())
ref=[]; owner=[]
for k in keys:
    for w in L[k].split(): ref.append(w); owner.append(k)
hyp=[]; ht=[]
for s,e,w in A:
    ww=NUMS.get(re.sub(r"[^0-9]","",w),None) if re.search(r"\d",w) else None
    parts=(ww.split() if ww else [w]); 
    for i,p in enumerate(parts): hyp.append(p); ht.append((s+(e-s)*i/len(parts),s+(e-s)*(i+1)/len(parts)))
sm=difflib.SequenceMatcher(None,[n(x).replace('-','') for x in ref],[n(x).replace('-','') for x in hyp],autojunk=False)
T=[None]*len(ref)
for b in sm.get_matching_blocks():
    for j in range(b.size): T[b.a+j]=ht[b.b+j]
# interpolate missing
idx=[i for i in range(len(ref)) if T[i]]
for i in range(len(ref)):
    if T[i] is None:
        p=max([j for j in idx if j<i],default=None); q=min([j for j in idx if j>i],default=None)
        t0=T[p][1] if p is not None else 0.0; t1=T[q][0] if q is not None else len(a)/sr
        gp=(q if q is not None else len(ref))-(p if p is not None else -1); k=i-(p if p is not None else -1)
        T[i]=(t0+(t1-t0)*(k-1)/gp*1.0+0.0,t0+(t1-t0)*k/gp)
print('matched',len(idx),'/',len(ref))
# energy envelope for pause search
h=int(sr*0.01); e=np.array([np.sqrt((a[i:i+h]**2).mean()) for i in range(0,len(a)-h,h)])
cuts=[0.0]
for k0,k1 in zip(keys[:-1],keys[1:]):
    last=max(i for i in range(len(ref)) if owner[i]==k0); first=min(i for i in range(len(ref)) if owner[i]==k1)
    lo,hi=T[last][1]-0.05,T[first][0]+0.05
    seg=e[int(lo*100):int(hi*100)+1]
    c=lo+int(np.argmin(seg))*0.01 if len(seg) else (lo+hi)/2
    cuts.append(round(c,3))
cuts.append(len(a)/sr)
W={}
for k,t0,t1 in zip(keys,cuts[:-1],cuts[1:]):
    ii=[i for i in range(len(ref)) if owner[i]==k]
    W[k]=[[round(max(0,T[i][0]-t0),3),round(max(0,T[i][1]-t0),3),ref[i]] for i in ii]
    subprocess.run(["ffmpeg","-y","-v","error","-i",src,"-ss",str(t0),"-to",str(t1),"-af","highpass=f=70,acompressor=threshold=-24dB:ratio=3:attack=4:release=90:knee=4:makeup=1","-ar","48000","-ac","1",f"tts/{k}_c.wav"],check=True)
    print(k,round(t0,2),round(t1,2),W[k][0],W[k][-1])
json.dump(W,open('tts/words.json','w'),indent=0); json.dump(dict(src=src,cuts=cuts),open('tts/split.json','w'))
