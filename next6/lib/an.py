import librosa, numpy as np, json
names=["Sneaky Spelunking","Goofy Gubbins","Silly Snickerdoodle","Slapstick Sports Jam"]
res={}
for n in names:
    y,sr=librosa.load(f"/home/box/Downloads/{n} - Joel Cummins.mp3",sr=22050,mono=True)
    tempo,beats=librosa.beat.beat_track(y=y,sr=sr); bt=librosa.frames_to_time(beats,sr=sr)
    rms=librosa.feature.rms(y=y)[0]; rt=librosa.times_like(rms,sr=sr)
    # downbeat guess: beat phase (0..3) with max onset strength
    on=librosa.onset.onset_strength(y=y,sr=sr); ob=on[beats]
    ph=int(np.argmax([ob[i::4].mean() for i in range(4)])); down=bt[ph::4]
    best=None
    for s in down:
        if s+24>len(y)/sr-0.5: break
        m=rms[(rt>=s)&(rt<s+24)].mean()
        if best is None or m>best[1]: best=(float(s),float(m))
    # vocal heuristic: pyin voiced ratio + pitch wobble on harmonic part, mid band
    h=librosa.effects.harmonic(y[int(best[0]*sr):int((best[0]+24)*sr)])
    f0,vf,vp=librosa.pyin(h,fmin=80,fmax=1000,sr=sr)
    v=f0[~np.isnan(f0)]; cents=np.abs(np.diff(1200*np.log2(v))) if len(v)>2 else np.array([0])
    glide=float(np.mean((cents>15)&(cents<150)))  # continuous pitch glides typical of singing
    res[n]=dict(dur=round(len(y)/sr,1),bpm=round(float(np.atleast_1d(tempo)[0]),1),start=round(best[0],2),rms=round(best[1],4),voiced=round(float(np.mean(vf)),2),glide=round(glide,3))
    print(n,res[n])
json.dump(res,open("an.json","w"),ensure_ascii=False)
