import json, numpy as np, sys
name = sys.argv[1]
w = json.load(open(f"raw/{'uk_whisper2' if name=='uk' else 'darien_whisper'}.json"))
aud = json.load(open(f"raw/aud_{name}.json"))
cap = json.load(open(f"../../downloads/ggt_{name}_capture.json"))
t = np.array([x[0] for x in cap["diffs"]]); v = np.array([x[1] for x in cap["diffs"]])
segs = w["segments"]
dur = w["dur"]
words = sum(len(s["w"]) for s in segs)
print(f"== {name} dur={dur} words={words} wpm_overall={words/dur*60:.1f}")
sp = [s for s in segs if s["e"]>s["s"]]
speech = sum(s["e"]-s["s"] for s in sp)
print(f"segments={len(sp)} speech_time={speech:.1f}s ({speech/dur*100:.1f}%) wpm_while_speaking={words/speech*60:.1f} mean_seg={speech/len(sp):.1f}s")
gaps = [(sp[i+1]["s"]-sp[i]["e"], sp[i]["e"], sp[i+1]["s"]) for i in range(len(sp)-1)]
g = np.array([x[0] for x in gaps])
print(f"gaps: n={len(g)} mean={g.mean():.2f}s median={np.median(g):.2f} max={g.max():.2f}s (at {gaps[int(g.argmax())][1]:.1f}s) sum={g.sum():.1f}s; >0.5s: {int((g>0.5).sum())}")
# word gaps inside segments
wg=[]
for s in sp:
    for i in range(len(s["w"])-1):
        wg.append(s["w"][i+1][1]-s["w"][i][2])
wg=np.array(wg); print(f"inter-word gaps: mean={wg.mean():.3f}s median={np.median(wg):.3f} p90={np.percentile(wg,90):.2f} max={wg.max():.2f}")
# visual response at segment start
def score(a,b):
    m=(t>=a)&(t<b); return float(v[m].mean()) if m.sum() else float('nan')
base = float(np.median(v))
print(f"visual diff baseline(median)={base:.2f}")
rows=[]
for s in sp:
    rows.append((s["s"], s["e"], len(s["w"]), round(len(s["w"])/(s["e"]-s["s"])*60), round(score(s["s"], s["s"]+0.4),1), round(score(s["s"]+0.4, s["s"]+1.0),1), s["t"][:60]))
print(f"{'start':>6} {'end':>6} {'w':>3} {'wpm':>4} {'d0-.4':>6} {'d.4-1':>6}  text")
for r in rows: print(f"{r[0]:6.2f} {r[1]:6.2f} {r[2]:3d} {r[3]:4d} {r[4]:6.1f} {r[5]:6.1f}  {r[6]}")
s0 = np.array([r[4] for r in rows]); print(f"mean diff in 0-0.4s after sentence start={np.nanmean(s0):.2f} vs baseline {base:.2f} ratio={np.nanmean(s0)/base:.2f}")
