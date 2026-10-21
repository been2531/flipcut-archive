import librosa,numpy as np,sys,json
def feats(y,sr,win=None):
  if win:  # steadiest 24s window by RMS std
    hop=sr; r=librosa.feature.rms(y=y,frame_length=sr,hop_length=hop)[0]; rd=20*np.log10(r+1e-9)
    best=min(range(max(1,len(rd)-24)),key=lambda s:np.std(rd[s:s+24])-0.01*np.mean(rd[s:s+24]))
    y=y[best*sr:(best+24)*sr]; start=best
  else: start=0
  rms=librosa.feature.rms(y=y,frame_length=4096,hop_length=2048)[0];rd=20*np.log10(rms+1e-9)
  S=np.abs(librosa.stft(y,n_fft=4096,hop_length=2048))**2;f=librosa.fft_frequencies(sr=sr,n_fft=4096)
  vb=S[(f>=300)&(f<=3000)].sum()/S.sum()
  cen=np.median(librosa.feature.spectral_centroid(S=np.sqrt(S),sr=sr))
  tempo=float(np.atleast_1d(librosa.beat.beat_track(y=y,sr=sr)[0])[0])
  ch=librosa.feature.chroma_cqt(y=y,sr=sr).mean(1)
  maj=np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88]);mi=np.array([6.33,2.68,3.52,5.38,2.6,3.53,2.54,4.75,3.98,2.69,3.34,3.17])
  cm=max(np.corrcoef(ch,np.roll(maj,k))[0,1] for k in range(12));cn=max(np.corrcoef(ch,np.roll(mi,k))[0,1] for k in range(12))
  on=librosa.onset.onset_strength(y=y,sr=sr);dens=len(librosa.onset.onset_detect(onset_envelope=on,sr=sr))/(len(y)/sr)
  return dict(tempo=round(tempo),centroid=round(float(cen)),voiceband=round(float(vb),2),steady_db=round(float(np.std(rd[rd>rd.max()-40])),1),range_db=round(float(np.percentile(rd,95)-np.percentile(rd,10)),1),majmin=round(float(cm-cn),2),onsets_s=round(dens,1),start=start)
if __name__=='__main__':
  out={}
  for p in sys.argv[1:]:
    y,sr=librosa.load(p,sr=22050,mono=True);out[p.split('/')[-1].split('.')[0]]=feats(y,sr,win=True);print(p,out[p.split('/')[-1].split('.')[0]],flush=True)
  json.dump(out,open('cand_feats.json','w'))
