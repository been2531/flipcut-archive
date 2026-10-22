"""gen_srt.py <ep ggt dir> <out.srt> — English SRT from the episode's CAPS display chunks, timed exactly like epkit.Timeline.caps
(line starts = cumulative tts/<L>_c.wav durations + gaps, chunk starts on the proportional spoken word)."""
import sys,json,math,ast,re,wave
G=sys.argv[1]; src=open(f"{G}/ep_ggt.py").read()
def grab(name):
    m=re.search(rf"^{name}=",src,re.M); i=m.end(); d=0
    for j in range(i,len(src)):
        c=src[j]; d+=c in "({["; d-=c in ")}]"
        if d==0 and c in ")}]": return src[i:j+1]
TLK=eval(grab("TLK"),{"dict":dict}); CAPS=ast.literal_eval(grab("CAPS"))
lines=json.load(open(f"{G}/lines.json")); words=json.load(open(f"{G}/tts/words.json"))
def wdur(f):
    with wave.open(f) as w: return w.getnframes()/w.getframerate()
t=TLK.get("head",0.22); T={}; gaps=TLK.get("gaps") or {}
for k in lines:
    d=wdur(f"{G}/tts/{k}_c.wav"); T[k]=(t,t+d); t+=d+gaps.get(k,TLK.get("default_gap",0.25))
def W(k,i): ws=words[k]; i=max(0,min(i,len(ws)-1)); return T[k][0]+max(0.0,ws[i][0])
out=[]
for k in lines:
    txt=lines[k] if isinstance(lines[k],str) else lines[k].get("text",""); chunks=CAPS.get(k) or [txt]
    nw=len(words[k]); tot=sum(len(c.split()) for c in chunks); acc=0; st=[]
    for c in chunks: st.append(T[k][0] if acc==0 else W(k,int(round(acc/tot*nw)))); acc+=len(c.split())
    en=[st[i+1] if i+1<len(chunks) else T[k][1]+0.12 for i in range(len(chunks))]; cur=None   # merge chunks into readable CC cues (<= 42 chars)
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
