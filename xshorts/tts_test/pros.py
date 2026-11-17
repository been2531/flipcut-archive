import librosa,numpy as np,json,glob,re,difflib
A=json.load(open("asr.json")); L=[l.strip() for l in open("lines.txt")]
norm=lambda s:re.sub(r"[^가-힣0-9A-Za-z]","",s.replace("AI","에이아이").replace("1등","일등").replace("1년","일년"))
rows={}
for f,txt in A.items():
    i=int(re.search(r"_(\d)\.",f).group(1)); ref=norm(L[i-1]); hyp=norm(txt.replace("AI","에이아이").replace("1등","일등").replace("1년","일년"))
    cer=1-difflib.SequenceMatcher(None,ref,hyp).ratio()
    y,sr=librosa.load(f,sr=16000); f0,v,_=librosa.pyin(y,fmin=70,fmax=400,sr=sr); f0=f0[~np.isnan(f0)]
    st=np.std(12*np.log2(f0/np.median(f0))); dur=len(y)/sr
    k=re.sub(r"_\d\.(mp3|wav)$","",f); rows.setdefault(k,[]).append((cer,st,dur))
for k,v in sorted(rows.items()):
    a=np.array(v); print(f"{k:42s} CER={a[:,0].mean():.3f} pitchSD={a[:,1].mean():.2f}st dur={a[:,2].sum():.1f}s")
