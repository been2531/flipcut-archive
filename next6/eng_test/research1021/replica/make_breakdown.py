import sys,json,math,numpy as np,os
os.environ.setdefault("X","1")
sys.argv=[sys.argv[0],"none"]
import ep_replica as E
from ep_replica import ep,cam,A,CAPT
tl=ep.tl; aud=json.load(open('audio_an.json')); vis=json.load(open('vis_an.json')); OW=json.load(open('orig_words_all.json'))
hi=aud['hi']; rms=aud['rms_db_0.5s']
def desc(a):
    n=type(a).__name__
    if n=="Cutout": return f"flag cutout {a.label[0] if a.label else ''}".strip()
    if n=="Terr": return "fill "+("#%02X%02X%02X"%a.col if isinstance(a.col,tuple) else "kf")
    if n=="Icon": return f"prop:{a.name}"
    if n=="FlagChar": return "flag-char"+(f"({a.face})" if a.face else "")
    if n in("Label","SerifText","BigTag"): return f"{n.lower()} '{a.txt.replace(chr(10),' ')}'"
    if n=="GStamp": return f"stamp '{a.txt}'"
    if n=="YearText": return f"year '{a.txt}'"
    return n.lower()
rows=[]
for k in range(int(73.2/0.5)+1):
    t=k*0.5; v0=cam.view(t); v1=cam.view(min(73.19,t+0.5)); sh=cam.shot(t)
    z=v1[2]/v0[2]; dx=(v1[0]-v0[0])*v0[2]; dy=(v1[1]-v0[1])*v0[2]; pan=math.hypot(dx,dy)
    cutin=[c for c in cam.cuts() if t<=c<t+0.5]
    mv="CUT→" if cutin else ""
    if abs(math.log(z))<0.01 and pan<6: mv+="hold"
    elif abs(math.log(z))>=0.01 and pan<40: mv+=("push-in" if z>1 else "pull-out")+f" x{z:.2f}"
    else: mv+=f"pan {pan:.0f}px"+(f" + zoom x{z:.2f}" if abs(math.log(z))>0.01 else "")
    lon=math.degrees(v0[0]); lat=math.degrees(2*math.atan(math.exp(v0[1]))-math.pi/2)
    ent=[desc(a) for a in A if t<=a.t0<t+0.5]
    cap=[x for (a,x) in CAPT if t<=a<t+0.5 and x]
    ons=[o for o in hi if t<=o<t+0.5]; ev=[e[0] for e in vis['events'] if t<=e[0]<t+0.5]
    wd=[w[2] for w in OW if t<=w[0]<t+0.5]
    rows.append(f"| {t:5.1f} | {sh['style']} | {lon:7.2f},{lat:6.2f} s={v0[2]:5.0f} | {mv} | {'; '.join(ent)} | {' / '.join(cap)} | {' '.join(wd)} | {' '.join(f'{o:.2f}' for o in ons)}{' **VIS '+','.join(f'{e:.2f}' for e in ev)+'**' if ev else ''} | {rms[k] if k<len(rms) else ''} |")
open('breakdown_table.md','w').write("| t (s) | base | camera centre lon,lat / scale px·rad⁻¹ | camera motion (next 0.5 s) | elements entering | caption chunk(s) appearing | spoken words (onset in slot) | hi-band onsets (likely SFX/consonants), VIS=frame-diff spikes | RMS dBFS |\n|---|---|---|---|---|---|---|---|---|\n"+"\n".join(rows)+"\n")
print(len(rows))
