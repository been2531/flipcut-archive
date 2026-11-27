# Same-method measurement for refs and ours: 1 fps frames, scene cuts, camera motion, loudness, WPM.
import sys,os,json,subprocess,re,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
D='/workspace/research/ggt_refs'; FONT='/usr/share/fonts/truetype/sand-box/google/Archivo Black/ArchivoBlack-Regular.ttf'
def dur(f): return float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f],capture_output=True,text=True).stdout)
def frames(f,tag):
    od=f'{D}/frames/{tag}'; os.makedirs(od,exist_ok=True)
    if not os.listdir(od): subprocess.run(['ffmpeg','-v','error','-i',f,'-vf','fps=1,scale=540:960','-q:v','3',f'{od}/%03d.jpg'],check=True)
    return sorted(os.listdir(od))
def cuts(f):
    r=subprocess.run(['ffmpeg','-v','info','-i',f,'-vf',"scale=270:480,select='gt(scene,0.30)',showinfo",'-an','-f','null','-'],capture_output=True,text=True).stderr
    return [float(x) for x in re.findall(r'pts_time:([\d.]+)',r)]
def motion(f):
    """global similarity motion between frames 1/6 s apart: zoom rate (%/s) and pan (screen-heights/s); fraction of time moving"""
    cap=cv2.VideoCapture(f); fps=cap.get(5) or 30; step=int(round(fps/6)); prev=None; out=[]; i=0
    orb=cv2.ORB_create(800)
    while True:
        ok,fr=cap.read()
        if not ok: break
        if i%step==0:
            g=cv2.cvtColor(cv2.resize(fr,(270,480)),cv2.COLOR_BGR2GRAY)
            if prev is not None:
                p0=cv2.goodFeaturesToTrack(prev,300,0.01,6)
                z=pan=None
                if p0 is not None and len(p0)>12:
                    p1,st,_=cv2.calcOpticalFlowPyrLK(prev,g,p0,None)
                    a=p0[st==1]; b=p1[st==1]
                    if len(a)>12:
                        M,inl=cv2.estimateAffinePartial2D(a,b,ransacReprojThreshold=2.0)
                        if M is not None and inl.sum()>10:
                            s=float(np.hypot(M[0,0],M[1,0])); z=abs(np.log(s))*6*100; pan=float(np.hypot(M[0,2],M[1,2]))*6/480
                out.append((i/fps,z,pan))
            prev=g
        i+=1
    v=[(z,p) for _,z,p in out if z is not None]
    if not v: return {}
    Z=np.array([x[0] for x in v]); P=np.array([x[1] for x in v])
    moving=((Z>1.0)|(P>0.02)).mean()
    return dict(zoom_pct_s_median=round(float(np.median(Z)),2),pan_h_s_median=round(float(np.median(P)),3),moving_frac=round(float(moving),2),samples=len(v))
def loud(f):
    r=subprocess.run(['ffmpeg','-v','info','-i',f,'-vn','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr
    I=float(re.findall(r'I:\s+(-?[\d.]+) LUFS',r)[-1]); LRA=float(re.findall(r'LRA:\s+([\d.]+) LU',r)[-1])
    st=[float(x) for x in re.findall(r'S:\s*(-?[\d.]+)',r)]; st=[x for x in st if x>-70]
    return dict(I=I,LRA=LRA,short_term_p10=round(float(np.percentile(st,10)),1),short_term_p90=round(float(np.percentile(st,90)),1))
def words_json3(p):
    j=json.load(open(p)); ws=[]
    for e in j.get('events',[]):
        t0=e.get('tStartMs',0)/1000
        for s in e.get('segs',[]) or []:
            w=s.get('utf8','').strip()
            if w and w!='\n': ws.append((t0+s.get('tOffsetMs',0)/1000,w))
    return ws
def sheet(tag,files,out,cols=10,w=216):
    h=int(w*16/9); rows=(len(files)+cols-1)//cols; im=Image.new('RGB',(cols*w,rows*(h+22)),(20,20,20)); d=ImageDraw.Draw(im); fnt=ImageFont.truetype(FONT,16)
    for k,fn in enumerate(files):
        x=(k%cols)*w; y=(k//cols)*(h+22); im.paste(Image.open(f'{D}/frames/{tag}/{fn}').resize((w,h)),(x,y+22)); d.text((x+4,y+2),f'{k}s',fill=(255,255,0),font=fnt)
    im.save(out,quality=80)
if __name__=='__main__':
    res={}
    items=[(os.path.basename(f)[:-4],f'{D}/{f}') for f in sorted(os.listdir(D)) if f.endswith('.mp4') and (len(sys.argv)<2 or any(a in f for a in sys.argv[1:]))]
    for tag,f in items:
        T=dur(f); fr=frames(f,tag); c=cuts(f); m=motion(f); L=loud(f)
        r=dict(duration=round(T,2),cuts=len(c),cuts_per_min=round(len(c)/T*60,1),cut_times=[round(x,1) for x in c],motion=m,loud=L)
        sub=f"{D}/{tag}.en.json3"
        if os.path.exists(sub):
            ws=words_json3(sub); n=len(ws); sp=(ws[-1][0]-ws[0][0]) if n>1 else T
            r.update(words=n,wpm=round(n/T*60,1),wpm_speech=round(n/max(1,sp)*60,1),first3s=' '.join(w for t,w in ws if t<3.2),first_line=' '.join(w for t,w in ws if t<6))
        sheet(tag,fr,f'{D}/sheet_{tag}.jpg'); res[tag]=r; print(tag,json.dumps(r)[:600],flush=True)
    p=f'{D}/measure.json'; old=json.load(open(p)) if os.path.exists(p) else {}; old.update(res); json.dump(old,open(p,'w'),indent=1)
