"""layer_cover.py: for every frame (15 fps) check that each detail layer whose ramp has started covers the whole (rotated) frame -> no layer box edges"""
import sys,os,json,math,numpy as np
sys.argv=[sys.argv[0]]; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import ep_ggt as E
L={n:json.load(open(f"/workspace/next6/eng_test/maps3/{n}.json")) for n in ("seoul_s2_12","seoul14")}   # kor9 edges sit in BMNG-matched land/sea (seam-free, ggt2)
R={"seoul_s2_12":E.LAYR["s2"][0],"seoul14":E.LAYR["z14"][0],"kor9":2100}
E.cam.bind(E.TL); bad=[]
for t in np.arange(0,E.TOT,1/15):
    x,y,s=E.cam.view(t); rl=math.radians(abs(np.interp(t,[k[0] for k in E.ROLL],[k[1] for k in E.ROLL])))
    hw=(E.W/2*math.cos(rl)+E.H/2*math.sin(rl))/s; hh=(E.W/2*math.sin(rl)+E.H/2*math.cos(rl))/s
    for n,l in L.items():
        if s<R[n]: continue
        out=max(l["x0"]-(x-hw),(x+hw)-l["x1"],(y+hh)-l["ytop"],l["ybot"]-(y-hh))*s
        if out>0: bad.append((round(t,2),n,int(out)))
print("frames with an uncovered active layer:",len(bad)); 
for b in bad[:60]: print(b)
