"""captime2.py -> qc/captime2.json : orig caption onsets near each CAPT time (change followed by a stable hold), offset vs CAPT"""
import sys,os,json,subprocess,numpy as np
os.environ["NOSFXMATCH"]="1"; sys.argv=['ep_replica.py']
import ep_replica as R
raw=subprocess.run(['ffmpeg','-v','error','-i','orig.mp4','-vf','fps=30,crop=iw*0.9:ih*0.09:iw*0.05:ih*0.535,scale=192:32,format=gray','-f','rawvideo','-'],capture_output=True).stdout
a=np.frombuffer(raw,np.uint8).reshape(-1,32,192).astype(np.float32); m=(a>215).astype(np.float32)
n=len(m); ch=np.zeros(n); hold=np.ones(n)
for i in range(1,n-7):
    ch[i]=np.abs(m[i]-m[i-1]).mean(); hold[i]=np.mean([np.abs(m[i+k]-m[i+k-1]).mean() for k in range(2,8)])
sc=ch-1.5*hold; rows=[]
for t,x in R.CAPT:
    if not x: continue
    i=int(round(t*30)); lo,hi=max(1,i-7),min(n-8,i+8); j=lo+int(np.argmax(sc[lo:hi]))
    ok=sc[j]>0.015 and ch[j]>3*hold[j]
    rows.append(dict(t=t,text=x,orig=round(j/30,3),d=round(j/30-t,3),score=round(float(sc[j]),3),ok=bool(ok)))
json.dump(rows,open('qc/captime2.json','w'),indent=0)
ok=[r for r in rows if r['ok']]; d=np.array([r['d'] for r in ok])
print('captions',len(rows),'confident',len(ok),'median d',np.median(d),'mean|d|',np.abs(d).mean().round(3),'|d|>0.1:',int((np.abs(d)>0.1).sum()))
for r in ok:
    if abs(r['d'])>0.05: print(r)
