"""sfxmatch.py -> fit/sfxmatch.json : per-event SFX choice + timing matched to the original.
For each of our events: nearest original high-band onset within ±0.15 s (audio_an.json) = timing; the original's onset 'residual'
spectrum (|STFT| of 0-150 ms after the onset minus the 20-120 ms before, removes voice/music bed) on 24 log bands is compared
(cosine of log-power) with every CC0 library variant's first 150 ms; best variant wins. Output: {"t|name": [t_new, "cat#k", score]}."""
import sys,os,json,glob,subprocess,numpy as np; sys.argv=[sys.argv[0]]
def _read(p):
    r=subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','1','-ar','48000','-f','f32le','-'],capture_output=True).stdout; return np.frombuffer(r,np.float32).astype(np.float64),48000
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
os.environ["NOSFXMATCH"]="1"
import ep_replica as E
LIB="/workspace/next6/eng_test/sfxlib/clean"; SR=48000
x,sr=_read(f"{HERE}/orig_48k.wav")
ON=np.array(json.load(open(f"{HERE}/audio_an.json"))["hi"])
edges=np.geomspace(150,16000,25); fr=np.fft.rfftfreq(2048,1/SR)
def bands(seg):
    if len(seg)<2048: seg=np.pad(seg,(0,2048-len(seg)))
    n=(len(seg)-2048)//512+1; P=np.zeros(len(fr))
    for i in range(n): P+=np.abs(np.fft.rfft(seg[i*512:i*512+2048]*np.hanning(2048)))**2
    P/=max(1,n); return np.array([P[(fr>=a)&(fr<b)].sum() for a,b in zip(edges,edges[1:])])
def desc(b): v=np.log10(b+1e-9); v=v-v.mean(); return v/(np.linalg.norm(v)+1e-9)
lib={}
for p in sorted(glob.glob(f"{LIB}/*_*.wav")):
    nm=os.path.basename(p)[:-4]; cat,k=nm.rsplit("_",1); y,s2=_read(p)
    if s2!=SR: continue
    st=int(np.argmax(np.abs(y)>0.05*np.abs(y).max())); lib[f"{cat}#{k}"]=desc(bands(y[st:st+int(0.15*SR)]))
ev=E.ep.sfx(); out={}; used={}
for t,name,d in ev:
    j=np.argmin(np.abs(ON-t)) if len(ON) else None
    if j is None or abs(ON[j]-t)>0.2: continue
    to=float(ON[j]); s=int(to*SR)
    post=bands(x[s:s+int(0.15*SR)]); pre=bands(x[max(0,s-int(0.12*SR)):s-int(0.02*SR)])*(0.15/0.10)
    res=np.maximum(post-pre,post*0.02)
    if post.sum()<pre.sum()*1.05: continue                       # no clear transient in the original: keep ours
    dv=desc(res); sc={k:float(v@dv) for k,v in lib.items()}
    FAM=[{"popb","click","tock","tick","boop","spk"},{"whoosh","whooshL","sweep","zoom"},{"stamp","thud"},{"ding"}]
    fam=next((f for f in FAM if name in f),{name}); cand={k:v for k,v in sc.items() if k.split("#")[0] in fam}   # stay in the same sound family
    if not cand or max(cand.values())<0.3: continue
    best=max(cand,key=cand.get); out[f"{t:.3f}|{name}"]=[round(to,3),best,round(sc[best],3)]
    used[best.split('#')[0]]=used.get(best.split('#')[0],0)+1
json.dump(out,open(f"{HERE}/fit/sfxmatch.json","w"),indent=0)
print(len(ev),"events",len(out),"matched; categories",used)
