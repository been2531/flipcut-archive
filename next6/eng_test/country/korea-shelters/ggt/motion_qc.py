"""motion_qc.py video [out.json]: hard-cut count (scene score > 0.3 via ffmpeg scdet-like luma histogram diff + mean abs diff spikes)
and max static span (consecutive frames whose mean abs luma diff < 0.35/255*... threshold), at full fps on a 270x480 proxy."""
import sys,json,subprocess,numpy as np
v=sys.argv[1]; out=sys.argv[2] if len(sys.argv)>2 else None
w,h=270,480
p=subprocess.run(["ffmpeg","-v","error","-i",v,"-vf",f"scale={w}:{h},format=gray","-f","rawvideo","-"],capture_output=True)
F=np.frombuffer(p.stdout,np.uint8).reshape(-1,h,w).astype(np.float32); fps=30.0
d=np.abs(np.diff(F,axis=0)).mean(axis=(1,2))                         # mean abs diff per frame step (0..255)
hist=[np.histogram(f,bins=32,range=(0,255))[0]/f.size for f in F]; hd=np.array([0.5*np.abs(hist[i+1]-hist[i]).sum() for i in range(len(F)-1)])
med=np.array([np.median(d[max(0,i-7):i+8]) for i in range(len(d))])
Z=(F-F.mean(axis=(1,2),keepdims=True))/(F.std(axis=(1,2),keepdims=True)+1e-3)   # brightness-normalised: dims / flashes are not cuts
nd=np.abs(np.diff(Z,axis=0)).mean(axis=(1,2)); nmed=np.array([np.median(nd[max(0,i-7):i]) if i>0 else 1.0 for i in range(len(nd))])   # vs the preceding 7 steps
cut=(nd>0.5)&(nd>4*np.maximum(nmed,0.03))
raw=[(i+1)/fps for i in np.where(cut)[0]]; cuts=[]
for x in raw:
    if not cuts or x-cuts[-1]>0.3: cuts.append(round(x,2))
STATIC=0.25                                                            # < 0.25 grey levels mean change per frame = visually static
run=0; best=0; bt=0; spans=[]
for i,x in enumerate(d):
    if x<STATIC: run+=1
    else:
        if run/fps>0.5: spans.append((round((i-run)/fps,2),round(i/fps,2)))
        run=0
    if run>best: best=run; bt=(i+1-run)/fps
if run/fps>0.5: spans.append((round((len(d)-run)/fps,2),round(len(d)/fps,2)))
r=dict(video=v,frames=len(F),hard_cuts=len(cuts),cut_times=cuts,max_static_s=round(best/fps,2),max_static_at=round(bt,2),static_spans_gt_0p5s=spans,
       static_thr_grey_per_frame=STATIC,median_motion=round(float(np.median(d)),3))
print(json.dumps(r))
if len(sys.argv)>3:
    for tc in map(float,sys.argv[3].split(",")):
        i=int(tc*fps); print(tc,[round(float(x),2) for x in nd[i-4:i+5]],[round(float(x),1) for x in d[i-4:i+5]])
if out: json.dump(r,open(out,"w"),indent=1)
