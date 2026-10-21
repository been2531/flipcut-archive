"""captime.py ours.mp4 -> qc/captime.json : caption onset per CAPT entry in orig vs ours (caption-band change peaks at 30 fps)"""
import sys,os,json,subprocess,numpy as np
os.environ["NOSFXMATCH"]="1"; ours=sys.argv[1]; sys.argv=['ep_replica.py']
import ep_replica as R
def band(p):
    raw=subprocess.run(['ffmpeg','-v','error','-i',p,'-vf','fps=30,crop=iw*0.9:ih*0.09:iw*0.05:ih*0.535,scale=192:32,format=gray','-f','rawvideo','-'],capture_output=True).stdout
    a=np.frombuffer(raw,np.uint8).reshape(-1,32,192).astype(np.float32); w=(a>200).astype(np.float32)     # white caption text pixels
    return w
def onsets(w):
    d=np.abs(np.diff(w,axis=0)).mean((1,2)); return np.concatenate([[0],d])
O,U=onsets(band('orig.mp4')),onsets(band(ours)); rows=[]
for t,x in R.CAPT:
    if not x: continue
    i=int(round(t*30)); lo,hi=max(0,i-9),i+10
    io=lo+int(np.argmax(O[lo:hi])); iu=lo+int(np.argmax(U[lo:hi]))
    rows.append(dict(t=t,text=x,orig=round(io/30,3),ours=round(iu/30,3),d=round((io-iu)/30,3),po=round(float(O[io]),3),pu=round(float(U[iu]),3)))
json.dump(rows,open('qc/captime.json','w'),indent=0)
d=np.array([r['d'] for r in rows if r['po']>0.01 and r['pu']>0.01]); print('n',len(d),'median',np.median(d),'mean abs',np.abs(d).mean().round(3),'>|0.1|',int((np.abs(d)>0.1).sum()))
for r in rows:
    if abs(r['d'])>0.07: print(r)
