"""gen_srt_fc.py <ep ggt dir> <out.srt> — English SRT for flipcut.py (episode.json) episodes: caps chunks from episode.json,
line times from build_ggt/timeline.json, chunk starts on the proportional spoken word (tts/words.json, line-relative)."""
import sys,json
G=sys.argv[1]; E=json.load(open(f"{G}/episode.json")); CAPS=E["caps"]
T={k:tuple(v) for k,v in json.load(open(f"{G}/build_ggt/timeline.json"))["lines"].items()}
words=json.load(open(f"{G}/tts/words.json"))
def W(k,i): ws=words[k]; i=max(0,min(i,len(ws)-1)); return T[k][0]+max(0.0,ws[i][0])
out=[]
for k in T:
    chunks=CAPS[k]; nw=len(words[k]); tot=sum(len(c.split()) for c in chunks); acc=0; st=[]
    for c in chunks: st.append(T[k][0] if acc==0 else W(k,int(round(acc/tot*nw)))); acc+=len(c.split())
    en=[st[i+1] if i+1<len(chunks) else T[k][1]+0.12 for i in range(len(chunks))]; cur=None
    for i,c in enumerate(chunks):
        if cur and len(cur[2])+1+len(c)<=42: cur=(cur[0],en[i],cur[2]+" "+c)
        else:
            if cur: out.append(cur)
            cur=(st[i],en[i],c)
    out.append(cur)
out=[(a,min(b,out[i+1][0]) if i+1<len(out) else b,c) for i,(a,b,c) in enumerate(out)]
def ts(x): x=max(0,x); h=int(x//3600); m=int(x%3600//60); s=x%60; return f"{h:02d}:{m:02d}:{int(s):02d},{int(round((s-int(s))*1000))%1000:03d}"
with open(sys.argv[2],"w") as f:
    for i,(a,b,c) in enumerate(out,1): f.write(f"{i}\n{ts(a)} --> {ts(min(b,a+6))}\n{c}\n\n")
print(sys.argv[2],len(out),"cues, last end",round(out[-1][1],2))
