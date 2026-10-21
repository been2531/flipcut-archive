import librosa,glob,json,numpy as np
from feat import feats
o={}
for d in sorted(glob.glob('sep/htdemucs/*')):
  y,sr=librosa.load(d+'/no_vocals.wav',sr=22050,mono=True); o[d.split('/')[-1]]=feats(y,sr); print(d.split('/')[-1],o[d.split('/')[-1]],flush=True)
json.dump(o,open('ref_feats.json','w'))
