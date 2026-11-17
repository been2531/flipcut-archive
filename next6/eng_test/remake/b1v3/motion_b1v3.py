import subprocess,numpy as np,json,sys
W,H,FPS=45,80,6
def m(f):
    raw=subprocess.run(['ffmpeg','-v','error','-i',f,'-vf',f'fps={FPS},scale={W}:{H},format=gray','-f','rawvideo','-'],capture_output=True).stdout
    a=np.frombuffer(raw,np.uint8).reshape(-1,H,W).astype(float); d=np.abs(np.diff(a,axis=0)).mean(axis=(1,2)); dur=len(a)/FPS
    ev=[];last=-9
    for i,v in enumerate(d):
        t=(i+1)/FPS
        if v>10 and t-last>0.5: ev.append(round(t,1)); last=t
    # longest still run (s)
    run=best=0
    for v in d:
        run=run+1 if v<0.8 else 0; best=max(best,run)
    return dict(dur=round(dur,1),events=len(ev),sec_per_event=round(dur/max(1,len(ev)),1),mean_motion=round(d.mean(),2),still_frac=round((d<0.8).mean(),3),longest_still_s=round(best/FPS,2),motion_first2s=round(d[:2*FPS].mean(),2))
R={}
for k,f in [("B1v3","/tmp/b1v3_360.mp4"),("B1_old","/workspace/next6/eng_test/research1021/vids/B1.mp4"),("Tibet_ref","/workspace/next6/eng_test/research1021/vids/yCNSI_EUDow.mp4")]:
    R[k]=m(f); print(k,R[k])
json.dump(R,open("motion_b1v3.json","w"),indent=1)
