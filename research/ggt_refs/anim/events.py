# event detection + 10 fps strips around events. Same method for refs and ours.
import sys,os,json,subprocess,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
D='/workspace/research/ggt_refs'; A=D+'/anim'; FONT='/usr/share/fonts/truetype/sand-box/google/Archivo Black/ArchivoBlack-Regular.ttf'
def run(tag,f,nstrips=6):
    cap=cv2.VideoCapture(f); fps=cap.get(5); step=max(1,int(round(fps/10))); i=0; prev=None; sig=[]; glob=[]
    while True:
        ok,fr=cap.read()
        if not ok: break
        if i%step==0:
            g=cv2.cvtColor(cv2.resize(fr,(108,192)),cv2.COLOR_BGR2GRAY).astype(np.int16)
            if prev is not None:
                d=np.abs(g-prev); sig.append((i/fps,float(np.percentile(d,98)),float(d.mean())))
            prev=g
        i+=1
    t=np.array([s[0] for s in sig]); p98=np.array([s[1] for s in sig]); mn=np.array([s[2] for s in sig])
    # local event = strong local change (p98 high) but not a whole-frame change (mean low relative)
    thr=max(25,np.median(p98)*2.2); ev=[]
    for k in range(1,len(t)-1):
        if p98[k]>=thr and p98[k]>=p98[k-1] and p98[k]>=p98[k+1] and (not ev or t[k]-ev[-1]>0.35): ev.append(float(t[k]))
    gaps=np.diff(ev) if len(ev)>1 else np.array([0])
    full=[float(t[k]) for k in range(len(t)) if mn[k]>40]
    res=dict(events=len(ev),events_per_10s=round(len(ev)/t[-1]*10,1),median_gap_s=round(float(np.median(gaps)),2),p90_gap_s=round(float(np.percentile(gaps,90)),2),max_gap_s=round(float(gaps.max()),2),hard_changes=len(full),event_times=[round(x,1) for x in ev])
    # strips: 1.2 s windows at 10 fps around evenly spread events
    os.makedirs(f'{A}/{tag}',exist_ok=True)
    pick=[ev[int(j)] for j in np.linspace(0,len(ev)-1,min(nstrips,len(ev)))] if ev else []
    w,h=162,288; fnt=ImageFont.truetype(FONT,14)
    rows=[]
    for c in pick:
        ts=[round(c-0.4+k*0.1,2) for k in range(13)]
        row=Image.new('RGB',(len(ts)*w,h+18),(15,15,15)); d=ImageDraw.Draw(row)
        for k,tt in enumerate(ts):
            p=f'/tmp/ev.jpg'; subprocess.run(['ffmpeg','-v','error','-y','-ss',str(max(0,tt)),'-i',f,'-frames:v','1','-vf',f'scale={w}:{h}',p],check=True)
            row.paste(Image.open(p),(k*w,18)); d.text((k*w+3,1),f'{tt:.1f}',fill=(255,230,0),font=fnt)
        rows.append(row)
    if rows:
        S=Image.new('RGB',(rows[0].width,sum(r.height for r in rows)),(0,0,0)); y=0
        for r in rows: S.paste(r,(0,y)); y+=r.height
        S.save(f'{A}/strips_{tag}.jpg',quality=82)
    return res
if __name__=='__main__':
    out={}; p=f'{A}/events.json'; old=json.load(open(p)) if os.path.exists(p) else {}
    for a in sys.argv[1:]:
        tag,f=a.split('=',1); out[tag]=run(tag,f); print(tag,{k:v for k,v in out[tag].items() if k!='event_times'},flush=True)
    old.update(out); json.dump(old,open(p,'w'),indent=1)
