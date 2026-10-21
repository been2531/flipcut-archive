"""capfix.py -> fit/capfix.json {CAPT t: corrected t}: confident visual onsets (qc/captime2.json) win; otherwise
first-word start (whisper, orig_words_all.json) + the lead calibrated on the confident ones; only |shift| in [0.05,0.35] applied"""
import json,re,numpy as np
W=json.load(open('orig_words_all.json')); V=json.load(open('qc/captime2.json'))
norm=lambda s:re.sub(r"[^a-z0-9']","",s.lower())
def wstart(t,text):
    w0=norm(text.lstrip('*').split()[0]); c=[a for a,b,w in W if norm(w)==w0 and abs(a-t)<0.6]
    return min(c,key=lambda a:abs(a-t)) if c else None
lead=[r['orig']-wstart(r['t'],r['text']) for r in V if r['ok'] and wstart(r['t'],r['text']) is not None]
L=float(np.median(lead)) if lead else 0.0; out={}; rows=[]
for r in V:
    ws=wstart(r['t'],r['text']); new=r['orig'] if r['ok'] else (ws+L if ws is not None else None)
    if new is None: continue
    d=new-r['t']
    if 0.05<=abs(d)<=0.35: out[f"{r['t']:.3f}"]=round(new,3); rows.append((r['t'],r['text'],round(d,3),'vis' if r['ok'] else 'word'))
json.dump(out,open('fit/capfix.json','w'),indent=0)
print('lead (caption - word start) median',round(L,3),'n',len(lead),'| shifted',len(out)); [print(x) for x in rows]
