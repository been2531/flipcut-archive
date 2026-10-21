import json,numpy as np,soundfile as sf,glob,os
from scipy.ndimage import median_filter
C={x['id']:x for x in json.load(open('cands.json'))}
R=[]
def db(x):return 20*np.log10(np.sqrt(np.mean(x**2,axis=1))+1e-9)
for d in sorted(glob.glob('sep/htdemucs/*')):
  i=os.path.basename(d)
  v,sr=sf.read(d+'/vocals.wav');m,_=sf.read(d+'/no_vocals.wav')
  v=v.mean(1);m=m.mean(1);h=int(sr*.05);n=len(v)//h
  V=db(v[:n*h].reshape(n,h));M=db(m[:n*h].reshape(n,h))
  sp=V>max(V.max()-25,-45)
  Ms=np.median(M[sp]);Vs=np.median(V[sp])
  gap=~sp&(V<V.max()-35)
  Mg=np.median(M[gap]) if gap.sum()>10 else np.nan
  cont=np.mean(M>Vs-35)   # fraction of time accompaniment is within 35dB of voice level
  loc=median_filter(M,size=21);sfx=int(np.sum((M-loc>12)&(M>Vs-20)))
  # count onset events (merge adjacent)
  ev=np.diff(np.r_[0,((M-loc>12)&(M>Vs-20)).astype(int)])==1
  R.append(dict(id=i,rel_sp=round(Ms-Vs,1),rel_gap=None if np.isnan(Mg) else round(Mg-Vs,1),cont=round(cont,2),sfx=int(ev.sum()),speech=round(sp.mean(),2),dur=round(n*.05,1)))
for r in R:
  c=C[r['id']];r.update(title=c['title'],ch=c['ch'],views=c['views'],q=c['q'])
  print(r['id'],r['rel_sp'],r['rel_gap'],r['cont'],r['sfx'],r['speech'],r['dur'],c['ch'][:10],c['title'][:30])
json.dump(R,open('res.json','w'),ensure_ascii=False)
