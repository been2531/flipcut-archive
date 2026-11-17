import librosa,numpy as np,subprocess,json,sys
R='/workspace/next6/eng_test/research1021'
vids={'ggt/'+i:f'{R}/ggt/{i}.mp4' for i in ['xAiHu447QUg','OOlrZEXV_rk','b-2lOYwi9q8','f3DnZlduEoE','kBR3Wi-fmns','p5DfhG_DKSk']}
vids.update({'geoevum/'+i:f'{R}/geoevum/{i}.mp4' for i in ['aYHVdPwhO8w','7tiHbIVm5l4','jIDE3bW6GWI','qVN5z6BmUtk']})
vids['ours']='/workspace/next6/eng_test/country/korea-shelters/korea-shelters.mp4'
FPS=10;W,H=36,64
out={}
for k,f in vids.items():
    raw=subprocess.run(['ffmpeg','-v','error','-i',f,'-vf',f'fps={FPS},scale={W}:{H},format=gray','-f','rawvideo','-'],capture_output=True).stdout
    a=np.frombuffer(raw,np.uint8).reshape(-1,H,W).astype(float); d=np.abs(np.diff(a,axis=0)).mean(axis=(1,2))
    thr=max(6,np.percentile(d,85)); vev=[(i+1)/FPS for i in range(1,len(d)-1) if d[i]>thr and d[i]>=d[i-1] and d[i]>=d[i+1]]
    y,sr=librosa.load('/tmp/an_'+k.replace('/','_').replace('ours','korea-shelters_korea-shelters')+'.wav',sr=22050)
    S=np.abs(librosa.stft(y,n_fft=1024,hop_length=256)); fr=librosa.fft_frequencies(sr=sr,n_fft=1024)
    hb=S[(fr>6500)&(fr<10500)]; flux=np.maximum(0,np.diff(np.log1p(hb*50),axis=1)).sum(0)
    flux=(flux-flux.min())/(flux.max()-flux.min()+1e-9); on=librosa.onset.onset_detect(onset_envelope=flux,sr=sr,hop_length=256,delta=0.08,units='time',wait=8)
    tb,beats=librosa.beat.beat_track(y=y,sr=sr,units='time')
    dur=len(y)/sr
    def hit(ev,ref,tol): 
        ref=np.array(ref); return float(np.mean([np.min(np.abs(ref-e))<=tol for e in ev])) if len(ev) and len(ref) else 0
    # chance baseline: random events
    rnd=np.random.uniform(0,dur,500)
    out[k]=dict(vis_ev_per_s=round(len(vev)/dur,2),hf_onsets_per_s=round(len(on)/dur,2),
      vis_with_hf_onset=round(hit(vev,on,0.12),2),chance_hf=round(hit(rnd,on,0.12),2),
      vis_on_beat=round(hit(vev,beats,0.07),2),chance_beat=round(hit(rnd,beats,0.07),2),tempo=round(float(np.atleast_1d(tb)[0])),beat_phase_R=round(float(np.abs(np.mean(np.exp(2j*np.pi*np.array([((e-beats[np.searchsorted(beats,e)-1])/(np.median(np.diff(beats)))) for e in vev if np.searchsorted(beats,e)>0])))) ),2))
    print(k,out[k],flush=True)
json.dump(out,open('sync.json','w'),indent=1)
