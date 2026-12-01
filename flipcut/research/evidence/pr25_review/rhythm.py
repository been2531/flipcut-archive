import sys, json, numpy as np
sys.path.insert(0,'/tmp/flipcut-pr25c/flipcut/timelapse/ggt_learning')
from pathlib import Path
import segment_scenes as SS
import measure_reference_extras as M
def analyze(mp4):
    w0,h0,fps0,dur=SS.probe(Path(mp4)); crop=SS.crop_filter(w0,h0)
    fr=SS.decode(Path(mp4),270,480,8.0,vf_pre=crop); rows=SS.pass_motion(fr,8.0)
    trans=SS.detect_transitions(rows,8.0); beats=SS.camera_beats(rows,8.0)
    bb=[0.0]
    for t in sorted(set([x['t'] for x in trans]+beats))+[dur]:
        if t-bb[-1]>=0.35: bb.append(t)
    if bb[-1]<dur-0.05: bb.append(dur)
    shots=[b-a for a,b in zip(bb,bb[1:])]
    mv=M.camera_moves(rows,8.0)
    def spd(r):
        z=abs(r['zoom']) if r.get('zoom') is not None else 0.0; p=r['pan'] if r.get('pan') is not None else 0.0
        return float(np.hypot(z/200.0,p)),z,p
    sp=[spd(r) for r in rows if r.get('zoom') is not None]
    static=[s[0]<0.025 for s in sp]
    runs=[];cur=0
    for s in static:
        if s: cur+=1
        else:
            if cur: runs.append(cur/8.0)
            cur=0
    if cur: runs.append(cur/8.0)
    zs=[s[1] for s in sp if s[0]>=0.025]; ps=[s[2] for s in sp if s[0]>=0.025]
    q=lambda a,p:(round(float(np.percentile(a,p)),3) if len(a) else None)
    from collections import Counter
    return {'dur_s':round(dur,2),'n_transitions':len(trans),'trans_types':dict(Counter(t['type'] for t in trans)),
            'trans_per_min':round(len(trans)/(dur/60),1),
            'beat_shot_median_s':q(shots,50),'beat_shot_p10_s':q(shots,10),'beat_shot_p90_s':q(shots,90),'n_beat_shots':len(shots),
            'camera_moves_per_min':round(len(mv)/(dur/60),1),'move_dur_median_s':q([m['dur_s'] for m in mv],50),
            'move_zoom_pct_s_p50':q(zs,50),'move_zoom_pct_s_p90':q(zs,90),'move_pan_H_s_p50':q(ps,50),'move_pan_H_s_p90':q(ps,90),
            'static_frac':round(float(np.mean(static)),3) if static else None,
            'static_run_median_s':q(runs,50),'static_run_p90_s':q(runs,90),'static_run_max_s':round(max(runs),2) if runs else None,
            'moving_frac':round(1-float(np.mean(static)),3) if static else None}
out={}
for name,p in [('RFJ','/workspace/research/ggt_japan/RFJhzBwVFSs.mp4'),('6yq','/workspace/research/ggt_refs/ref_6yqQ2N7Yy1Q.mp4'),('Djh','/workspace/research/ggt_refs/ref_DjhZuN0woDY.mp4'),('Fm','/workspace/research/ggt_refs/ref_FmWxPKSGdms.mp4'),('mtX','/workspace/research/ggt_refs/ref_mtXDt-TJht4.mp4'),('odf','/workspace/research/ggt_refs/ref_odfKkOyob24.mp4'),
  ('ours_red_sea','/workspace/ci_run46160559143/red_sea.mp4'),('ours_panama','/workspace/ci_run46160559143/panama_canal.mp4'),('ours_hormuz','/workspace/ci_run46160559143/hormuz_strait.mp4')]:
    try: out[name]=analyze(p); print(name,json.dumps(out[name]),flush=True)
    except Exception as e: print(name,'ERR',e,flush=True)
    json.dump(out,open('/workspace/ref_cmp/rhythm.json','w'),indent=1)
