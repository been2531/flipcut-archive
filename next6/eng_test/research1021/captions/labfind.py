"""labfind.py: find GGT big white heavy labels (country/city names) in ref videos at 4 fps (360x640 proxy).
Heavy white text = white pixels (min>205, sat<35) whose distance-transform core >=1.8 px (stroke >=3.6 px @360 = ~11 px @1080), outside the caption band 0.66-0.78H.
Writes motion2/labels.json: per video, runs of frames with label mass, bbox, cap-height estimate."""
import sys,json,subprocess,numpy as np
from scipy import ndimage as nd
G="/workspace/next6/eng_test/research1021/ggt_top"; out={}
for v in sys.argv[1:]:
    raw=subprocess.run(["ffmpeg","-v","error","-i",f"{G}/{v}/ref.mp4","-vf","fps=4,scale=360:640","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
    F=np.frombuffer(raw,np.uint8).reshape(-1,640,360,3).astype(int); hits=[]
    for i,f in enumerate(F):
        m=(f.min(2)>205)&((f.max(2)-f.min(2))<35); m[422:500]=False; m[:40]=False
        dt=nd.distance_transform_edt(m); core=dt>=1.8
        if core.sum()<40: continue
        lab,n=nd.label(nd.binary_dilation(m,iterations=3))
        best=None
        for j,s in enumerate(nd.find_objects(lab)):
            c=core[s][lab[s]==j+1].sum()
            if c<40: continue
            h=s[0].stop-s[0].start; w=s[1].stop-s[1].start
            if w<2.0*h or h>110: continue
            if best is None or c>best[0]: best=(c,s[1].start,s[0].start,w,h)
        if best: hits.append((i/4,)+best[1:])
    runs=[]
    for h in hits:
        if runs and h[0]-runs[-1][-1][0]<=0.5: runs[-1].append(h)
        else: runs.append([h])
    out[v]=[dict(t0=r[0][0],t1=r[-1][0],dur=r[-1][0]-r[0][0]+0.25,bbox=r[len(r)//2][1:]) for r in runs if len(r)>=3]
    print(v,len(out[v]),[(x['t0'],x['dur'],x['bbox']) for x in out[v]][:8])
json.dump(out,open("/workspace/next6/eng_test/research1021/motion2/labels.json","w"),indent=1)
