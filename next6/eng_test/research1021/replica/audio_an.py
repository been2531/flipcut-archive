import soundfile as sf,numpy as np,json
a,sr=sf.read('orig_48k.wav'); m=a.mean(1); side=(a[:,0]-a[:,1])/2
hop=480; n=2048; win=np.hanning(n)
fr=[(m[i:i+n]*win) for i in range(0,len(m)-n,hop)]
S=np.abs(np.fft.rfft(np.array(fr),axis=1)); f=np.fft.rfftfreq(n,1/sr)
def band(lo,hi): return S[:,(f>=lo)&(f<hi)].sum(1)
hb=np.log1p(band(5000,16000)); lb=np.log1p(band(30,150)); mb=np.log1p(band(300,3000))
def onsets(x,th,mind=0.12):
    d=np.maximum(0,np.diff(x,prepend=x[0])); d=d-np.convolve(d,np.ones(30)/30,'same')
    o=[];last=-9
    for i in range(1,len(d)-1):
        if d[i]>th and d[i]>=d[i-1] and d[i]>=d[i+1] and i*hop/sr-last>mind:
            o.append(round(i*hop/sr,2));last=i*hop/sr
    return o
r={}
for k,x,th in [('hi',hb,1.0),('lo',lb,1.2),('mid',mb,1.0)]: r[k]=onsets(x,th)
# rms per 0.5s
rms=[round(float(20*np.log10(np.sqrt((m[int(t*sr):int((t+.5)*sr)]**2).mean())+1e-9)),1) for t in np.arange(0,len(m)/sr,0.5)]
r['rms_db_0.5s']=rms
r['side_mid_db']=round(float(20*np.log10(np.std(side)/np.std(m))),1)
# tempo via autocorr of low+mid flux
fl=np.maximum(0,np.diff(lb+hb)); ac=np.correlate(fl,fl,'full')[len(fl)-1:]
lags=np.arange(len(ac))*hop/sr; sel=(lags>0.3)&(lags<1.0); L=lags[sel][np.argmax(ac[sel])]
r['bpm']=round(60/L,1)
json.dump(r,open('audio_an.json','w'))
print({k:(v if not isinstance(v,list) else len(v)) for k,v in r.items()}); print('hi',r['hi'])
