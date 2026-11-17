import subprocess,numpy as np,sys,glob,os,json
W,H,FPS=45,80,6
out={}
for f in sorted(glob.glob('vids/*.mp4')):
    raw=subprocess.run(['ffmpeg','-v','error','-i',f,'-vf',f'fps={FPS},scale={W}:{H},format=gray','-f','rawvideo','-'],capture_output=True).stdout
    a=np.frombuffer(raw,np.uint8).reshape(-1,H,W).astype(float)
    d=np.abs(np.diff(a,axis=0)).mean(axis=(1,2))
    dur=len(a)/FPS
    # beat = local peak above 12 (big visual change), min gap 0.5s
    ev=[];last=-9
    for i,v in enumerate(d):
        t=(i+1)/FPS
        if v>10 and t-last>0.5: ev.append(round(t,1)); last=t
    still=(d<0.8).mean()
    first2=d[:2*FPS].mean()
    out[os.path.basename(f)[:-4]]=dict(dur=round(dur,1),events=len(ev),sec_per_event=round(dur/max(1,len(ev)),1),mean_motion=round(d.mean(),2),still_frac=round(still,2),motion_first2s=round(first2,2),ev=ev)
for k,v in out.items(): print(k,{x:y for x,y in v.items() if x!='ev'}, v['ev'][:14])
json.dump(out,open('motion.json','w'),indent=1)
