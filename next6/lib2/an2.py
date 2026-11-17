import librosa, numpy as np, json
fs={"missing":"2-missing-persons.mp3","bluescreen":"4-blue-screen.mp3","fact":"6-fact-or-friction.mp3","keys":"5-keys-to-unravel.mp3"}
res={}
for k,f in fs.items():
    y,sr=librosa.load(f,sr=22050,mono=True); D=len(y)/sr
    tempo,beats=librosa.beat.beat_track(y=y,sr=sr); bt=librosa.frames_to_time(beats,sr=sr)
    rms=librosa.feature.rms(y=y)[0]; rt=librosa.times_like(rms,sr=sr)
    on=librosa.onset.onset_strength(y=y,sr=sr); ob=on[beats]
    ph=int(np.argmax([ob[i::4].mean() for i in range(4)])); down=bt[ph::4]
    # spectral centroid in mids (density/clash with voice 300-3k)
    S=np.abs(librosa.stft(y)); fr=librosa.fft_frequencies(sr=sr)
    mid=S[(fr>300)&(fr<3000)].sum(0)/(S.sum(0)+1e-9)
    best=None
    for s in down:
        if s<4 or s+24>D-1: continue
        m=(rt>=s)&(rt<s+24); r=rms[m]
        score=r.mean()-1.5*r.std()
        if best is None or score>best[0]: best=(score,float(s),float(r.mean()),float(r.std()/r.mean()),float(mid[m[:len(mid)]].mean()))
    res[k]=dict(dur=round(D,1),bpm=round(float(np.atleast_1d(tempo)[0]),1),start=round(best[1],2),rms=round(best[2],4),cv=round(best[3],2),midratio=round(best[4],2))
    print(k,res[k],flush=True)
json.dump(res,open("an2.json","w"))
