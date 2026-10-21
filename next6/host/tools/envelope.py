#!/usr/bin/env python3
"""voice.wav -> per-frame 0..1 RMS envelope JSON for HostShort (bounce / mouth).
usage: envelope.py voice.wav out/envelope.json [--fps 30] [--dur 21]
RMS per frame -> normalised by the 98th percentile -> 2-frame attack / 4-frame release smoothing."""
import argparse, json, subprocess, numpy as np
ap=argparse.ArgumentParser(); ap.add_argument("wav"); ap.add_argument("out"); ap.add_argument("--fps",type=int,default=30); ap.add_argument("--dur",type=float,default=None)
a=ap.parse_args(); SR=48000
raw=subprocess.run(["ffmpeg","-v","error","-i",a.wav,"-ac","1","-ar",str(SR),"-f","f32le","-"],capture_output=True,check=True).stdout
x=np.frombuffer(raw,dtype=np.float32)
n=int(round((a.dur if a.dur else len(x)/SR)*a.fps)); hop=SR//a.fps
x=np.pad(x,(0,max(0,n*hop-len(x))))[:n*hop]
rms=np.sqrt((x.reshape(n,hop)**2).mean(1))
ref=np.percentile(rms[rms>1e-5],98) if (rms>1e-5).any() else 1.0
v=np.clip(rms/ref,0,1); v[v<0.04]=0
att,rel=1-np.exp(-1/2),1-np.exp(-1/4); out=np.zeros(n); y=0.0
for i,t in enumerate(v):
    y+= (att if t>y else rel)*(t-y); out[i]=y
json.dump({"fps":a.fps,"frames":n,"values":[round(float(t),3) for t in out]},open(a.out,"w"))
print(f"envelope {n} frames, mean {out.mean():.3f}, active {(out>0.1).mean()*100:.0f}% -> {a.out}")
