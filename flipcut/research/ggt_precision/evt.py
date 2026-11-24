import json, sys, numpy as np
name = sys.argv[1]
d = json.load(open(f"../../downloads/ggt_{name}_capture.json"))
t = np.array([x[0] for x in d["diffs"]]); v = np.array([x[1] for x in d["diffs"]])
dt = np.diff(t)
print(f"== {name} dur={d['duration']} samples={len(t)}")
print("sample median dt", round(float(np.median(dt)),4), "=> fps", round(1/np.median(dt),1))
gaps = [(round(t[i],2), round(t[i+1],2), round(float(dt[i]),2)) for i in range(len(dt)) if dt[i] > 0.2]
print("gaps>0.2s:", gaps)
# thresholds
p = np.percentile(v, [50,75,90,95,98,99])
print("percentiles", [round(float(x),1) for x in p], "max", round(float(v.max()),1))
# spikes: local max above 30 that is >=2.5x the median of surrounding 0.5s
cut_th = 30
cand = [i for i in range(2, len(v)-2) if v[i] >= cut_th and v[i] >= v[i-1] and v[i] >= v[i+1]]
print("spikes>=30:", [(round(t[i],2), round(float(v[i]),1)) for i in cand][:60])
# holds: runs where v <= 1.5
hold=[]; i=0
while i < len(v):
    if v[i] <= 1.5:
        j=i
        while j < len(v) and v[j] <= 1.5: j+=1
        if t[j-1]-t[i] >= 0.33: hold.append((round(t[i],2), round(t[j-1],2), round(t[j-1]-t[i],2)))
        i=j
    else: i+=1
print("holds>=0.33s:", len(hold), hold[:30])
print("total hold s", round(sum(h[2] for h in hold),2), "of", d['duration'])
# per-2s motion energy
for a in range(0, int(d['duration'])+1, 5):
    m = (t >= a) & (t < a+5)
    if m.sum(): print(f"  {a:>3}-{a+5:<3}s mean={v[m].mean():5.1f} max={v[m].max():5.1f} holdfrac={float((v[m]<=1.5).mean()):.2f}")
