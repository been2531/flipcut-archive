#!/usr/bin/env python3
"""Reusable 반창곰 end-card pre-render (2.0 s, 1080x1200 picture track + signature jingle).
Usage: make_endcard.py N   → /workspace/next6/host/endcard/bear_endcard_bN.mp4 (only the band-aid count changes per episode).
Same cue spec as STORYBOARD_v3 shot #10 (HostShort endCard). In an episode, prefer the in-timeline cue (adds the loop whip)."""
import json, subprocess, sys, os
N=int(sys.argv[1]) if len(sys.argv)>1 else 1
FPS=30; pr=[6,21,36]; beats=[]
for p in pr: beats+= [dict(at=p-1,hostH=0.585),dict(at=p+3,hostH=0.6)]
cue=dict(start=0,end=60,cut=True,bg="B04",pose="P04",flip=True,hostX=0.80,floorY=0.965,hostH=0.6,bandaids=N,bandaidAt=0,endCard=dict(bandaids=N,presses=pr),beats=beats)
tl=dict(fps=FPS,width=1080,height=1200,durationInFrames=60,envelope=None,label=None,seed=5,mouth=False,cuts=True,cues=[cue])
K="/workspace/wt-pair1/packages/kinetic"; rel=f"host/endcard/timeline_b{N}.json"
json.dump(tl,open(f"{K}/public/{rel}","w"))
D="/workspace/next6/host/endcard"; v=f"{D}/_v_b{N}.mp4"; out=f"{D}/bear_endcard_b{N}.mp4"
subprocess.run(["npx","remotion","render","src/index.ts","HostShort",v,f"--props={json.dumps({'timeline':rel})}","--muted","--log=error"],cwd=K,check=True)
jing="/workspace/next6/host/test/bear_ep_v3/endcard_jingle.wav"
subprocess.run(["ffmpeg","-v","error","-y","-i",v,"-i",jing,"-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-b:a","192k","-t","2",out],check=True)
os.remove(v); print(out)
