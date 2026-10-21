import librosa,numpy as np,json,sys,glob,os,subprocess,re
R='/workspace/next6/eng_test/research1021'
files=sorted(glob.glob(R+'/ggt/*.mp4'))+sorted(glob.glob(R+'/geoevum/*.mp4'))+['/workspace/next6/eng_test/country/korea-shelters/korea-shelters.mp4']
out={}
for f in files:
    k=os.path.basename(os.path.dirname(f))+'/'+os.path.basename(f)[:-4]
    wav='/tmp/an_'+k.replace('/','_')+'.wav'
    subprocess.run(['ffmpeg','-v','error','-y','-i',f,'-ac','1','-ar','22050',wav]); y,sr=librosa.load(wav,sr=22050)
    if len(y)<sr: continue
    dur=len(y)/sr
    hop=256
    rms=librosa.feature.rms(y=y,hop_length=hop)[0]; db=20*np.log10(rms+1e-9)
    # voice band energy ratio (300-3400) vs total
    S=np.abs(librosa.stft(y,n_fft=1024,hop_length=hop))
    fr=librosa.fft_frequencies(sr=sr,n_fft=1024)
    vb=S[(fr>300)&(fr<3400)].sum(0); tot=S.sum(0)+1e-9
    # pitch on voiced
    f0,vf,vp=librosa.pyin(y[:sr*30],fmin=60,fmax=400,sr=sr,hop_length=512)
    f0v=f0[vf]
    # onsets (percussive transients = SFX/beat proxies)
    yp=librosa.effects.percussive(y)
    oenv=librosa.onset.onset_strength(y=yp,sr=sr,hop_length=hop)
    on=librosa.onset.onset_detect(onset_envelope=oenv,sr=sr,hop_length=hop,delta=0.25,units='time')
    # high-freq transient energy >6k (whoosh/pop proxy)
    hf=S[fr>6000].sum(0)/tot
    tempo=librosa.beat.beat_track(y=y,sr=sr)[0]
    lo=np.percentile(db,10); md=np.percentile(db,50); hi=np.percentile(db,95)
    lufs=subprocess.run(['ffmpeg','-v','info','-i',f,'-af','ebur128','-f','null','-'],capture_output=True,text=True).stderr
    import re
    I=re.findall(r'I:\s+(-?[\d.]+) LUFS',lufs)[-1]; LRA=re.findall(r'LRA:\s+([\d.]+) LU',lufs)[-1]
    voiced_frac=float(np.mean(vf))
    out[k]=dict(dur=round(dur,1),LUFS=float(I),LRA=float(LRA),db_p10=round(float(lo),1),db_p50=round(float(md),1),db_p95=round(float(hi),1),
        floor_rel=round(float(lo-md),1),voiced_frac=round(voiced_frac,2),
        f0_med=round(float(np.nanmedian(f0v)),0) if len(f0v) else None,f0_iqr=round(float(np.nanpercentile(f0v,75)-np.nanpercentile(f0v,25)),0) if len(f0v) else None,
        f0_st_sd=round(float(np.nanstd(12*np.log2(f0v/np.nanmedian(f0v)))),2) if len(f0v) else None,
        onsets_per_s=round(len(on)/dur,2),hf_ratio=round(float(np.mean(hf)),4),voiceband=round(float(np.mean(vb/tot)),3),tempo=round(float(np.atleast_1d(tempo)[0]),0))
    print(k,out[k],flush=True)
json.dump(out,open(R+'/audio/audio_metrics.json','w'),indent=1)
