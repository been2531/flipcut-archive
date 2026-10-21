import librosa, numpy as np, json, glob, sys
KM=np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88]); Km=np.array([6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17])
def mode(ch):
    c=ch.mean(1); best=(-9,None)
    ma=max(np.corrcoef(c,np.roll(KM,k))[0,1] for k in range(12)); mi=max(np.corrcoef(c,np.roll(Km,k))[0,1] for k in range(12))
    return ma-mi
files=sys.argv[1:]; res={}
for f in files:
    y,sr=librosa.load(f,sr=22050,mono=True); D=len(y)/sr
    rms=librosa.feature.rms(y=y)[0]; rt=librosa.times_like(rms,sr=sr)
    best=None
    for s in np.arange(3,max(3.1,D-25),1.0):
        m=(rt>=s)&(rt<s+24); r=rms[m]
        if r.size==0: continue
        db=20*np.log10(r+1e-6); sc=r.mean()-1.5*r.std()
        if best is None or sc>best[0]: best=(sc,s,np.percentile(db,90)-np.percentile(db,10))
    s=best[1]; seg=y[int(s*sr):int((s+24)*sr)]
    tempo,_=librosa.beat.beat_track(y=seg,sr=sr)
    cen=float(np.median(librosa.feature.spectral_centroid(y=seg,sr=sr)))
    S=np.abs(librosa.stft(seg))**2; fr=librosa.fft_frequencies(sr=sr)
    vb=float((S[(fr>300)&(fr<3000)].sum())/S.sum())
    on=len(librosa.onset.onset_detect(y=seg,sr=sr))/24
    md=mode(librosa.feature.chroma_cqt(y=seg,sr=sr))
    res[f]=dict(dur=round(D,1),start=round(float(s),1),bpm=round(float(np.atleast_1d(tempo)[0])),cent=round(cen),vband=round(vb,2),var_db=round(float(best[2]),1),mode=round(float(md),2),ons=round(on,1))
    print(f,res[f],flush=True)
json.dump(res,open("an3.json","w"),indent=1)
