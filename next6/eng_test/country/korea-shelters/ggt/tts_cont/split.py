import json,re,difflib,numpy as np,soundfile as sf,subprocess
L=json.load(open('lines.json')); keys=list(L)
src='tts_cont/take_0.97_1.wav'
cuts=[0,3.335,7.0,10.345,13.18,17.935,21.665,28.345,32.145,38.17,41.575,43.93]
segs=json.load(open(src+'.segs.json'))
asr=[w for s in segs for w in s[2]]
a,sr=sf.read(src)
# speech envelope for interpolation
h=int(sr*0.01); e=np.array([np.sqrt((a[i:i+h]**2).mean()) for i in range(0,len(a)-h,h)])
n=lambda s:re.sub(r"[^a-z0-9']","",s.lower())
W={}
for k,t0,t1 in zip(keys,cuts[:-1],cuts[1:]):
    ref=L[k].split(); A=[w for w in asr if t0-0.05<=(w[0]+w[1])/2<t1]
    seg=a[int(t0*sr):int(t1*sr)]
    # trim at 48k write
    sp=np.where(e[int(t0*100):int(t1*100)]>0.004)[0]; s0=t0+sp[0]*0.01; s1=t0+(sp[-1]+1)*0.01
    times=[None]*len(ref)
    sm=difflib.SequenceMatcher(None,[n(x) for x in ref],[n(x[2]) for x in A])
    for b in sm.get_matching_blocks():
        for j in range(b.size): times[b.a+j]=(A[b.b+j][0],A[b.b+j][1])
    # anchors
    anc=[(-1,s0)]+[(i,times[i][0]) for i in range(len(ref)) if times[i]]+[(len(ref),s1)]
    out=[]
    for i in range(len(ref)):
        if times[i]: st,en=times[i]
        else:
            p=max(x for x in anc if x[0]<i); q=min(x for x in anc if x[0]>i)
            ch=[len(r)+1 for r in ref]; pi=p[0]; 
            tstart=(times[pi][1] if pi>=0 and times[pi] else p[1])
            span=q[1]-tstart; seglen=sum(ch[pi+1:q[0]]); off=sum(ch[pi+1:i])
            st=tstart+span*off/seglen; en=tstart+span*(off+ch[i])/seglen
        out.append([round(max(0,st-t0),3),round(max(0,en-t0),3),ref[i]])
    for i in range(1,len(out)):
        if out[i][0]<out[i-1][0]: out[i][0]=out[i-1][0]
    W[k]=out
    subprocess.run(["ffmpeg","-y","-v","error","-i",src,"-ss",str(t0),"-to",str(t1),"-ar","48000","-ac","1",f"tts/{k}_c.wav"],check=True)
    print(k,round(t1-t0,2),sum(1 for x in times if x),'/',len(ref),out[0],out[-1])
json.dump(W,open('tts/words.json','w'))
