import json,numpy as np
R=json.load(open('rhythm.json')); F=json.load(open('feel.json')); V=json.load(open('version_metrics.json'))
refs=['RFJ','6yq','Djh','Fm','mtX','odf']
M=['trans_per_min','beat_shot_median_s','camera_moves_per_min','move_zoom_pct_s_p90','move_pan_H_s_p90','static_frac','static_run_p90_s','luma_change_per_s_p50','luma_change_per_s_p90','sat_mean','rms_contrast_p50','independent_movers_p90']
def refv(m): return [ (R[r].get(m) if m in R[r] else F[r].get(m)) for r in refs]
rng={m:(min(refv(m)),float(np.median(refv(m))),max(refv(m))) for m in M}
def score(x):
    out=0;inn=0;med=0;per={}
    for m in M:
        lo,md,hi=rng[m]; v=x[m]; w=max(1e-9,hi-lo)
        d=max(0,lo-v,v-hi)/w; out+=d; inn+= (d==0); med+=abs(v-md)/w; per[m]=round(d,2)
    return round(out/len(M),3),inn,round(med/len(M),3),per
print('ref ranges',{m:tuple(round(v,3) for v in rng[m]) for m in M})
rows=[]
for n,x in V.items():
    s=score(x); rows.append((n,s)); print(n.ljust(36),'out-of-range dist',s[0],'in-range',f'{s[1]}/{len(M)}','median dist',s[2]); 
    print('    worst:',sorted(s[3].items(),key=lambda a:-a[1])[:4])
# leave-one-out: each ref scored against the other 5 for a floor
import copy
loo=[]
for r in refs:
    others=[o for o in refs if o!=r]
    def rv(m): return [(R[o].get(m) if m in R[o] else F[o].get(m)) for o in others]
    rg={m:(min(rv(m)),float(np.median(rv(m))),max(rv(m))) for m in M}
    x={m:(R[r].get(m) if m in R[r] else F[r].get(m)) for m in M}
    out=0;med=0;inn=0
    for m in M:
        lo,md,hi=rg[m]; v=x[m]; w=max(1e-9,hi-lo); d=max(0,lo-v,v-hi)/w; out+=d; med+=abs(v-md)/w; inn+=(d==0)
    loo.append((r,round(out/len(M),3),inn,round(med/len(M),3)))
print('leave-one-out refs (dist, in-range, median-dist):',loo)
json.dump({'ranges':rng,'versions':{n:{'dist':s[0],'in_range':s[1],'median_dist':s[2],'per':s[3]} for n,s in rows},'loo':loo,'metrics':M,'values':{n:{m:x[m] for m in M} for n,x in V.items()}},open('version_scores.json','w'),indent=1)
