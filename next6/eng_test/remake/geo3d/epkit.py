"""epkit — episode framework: TTS timeline, captions, 2D map / 3D (geo3d) cameras with matched transitions,
motion blur, parallel render, mix (mixkit.py), mux, measurements.  Scene scripts subclass Scene."""
import os,sys,json,math,subprocess,re,wave,numpy as np,skia
HERE=os.path.dirname(os.path.abspath(__file__))
_GT=os.path.join(os.environ.get("FLIPCUT_ROOT","/workspace/next6"),"eng_test","geo_template")
if _GT not in sys.path: sys.path.insert(0,_GT)
from fc_paths import REMAKE_B1V3, GEO_TEMPLATE
B1V3=REMAKE_B1V3
sys.path.insert(0,B1V3); sys.path.insert(0,HERE)
import mapr3 as M
from mapr3 import W,H,FPS,clamp,ease,eio,eo,spring,SAMP
import geo3d as G
PY_SYS="/usr/bin/python3"
BADGE=skia.Image.open("/workspace/wt-pair1/packages/kinetic/public/host/ep/loop/badge1.png")
def wdur(p):
    with wave.open(p) as w: return w.getnframes()/w.getframerate()
def pop(t,t0): return spring(t-t0) if t>=t0 else 0.0
def fade(t,a,b,fi=0.25,fo=0.25): return clamp((t-a)/fi)*clamp((b-t)/fo) if a<=t<=b else 0.0
def seg(t,a,b): return clamp((t-a)/(b-a)) if b>a else float(t>=a)
def lerp(a,b,k): return a+(b-a)*k
# ------------------------------------------------------------------ timeline
class Timeline:
    def __init__(s,ep,gaps=None,default_gap=0.25,head=0.22,tail=0.35):
        s.ep=ep
        if GEO_TEMPLATE not in sys.path: sys.path.insert(0, GEO_TEMPLATE)
        import fc_lines as _FL
        _, s.lines = _FL.load_lines(f"{ep}/lines.json")
        try:
            s.words=json.load(open(f"{ep}/tts/words.json"))
        except (FileNotFoundError, json.JSONDecodeError):
            s.words={}
        if not s.words or not all(s.words.get(k) for k in s.lines):
            try:
                if GEO_TEMPLATE not in sys.path: sys.path.insert(0, GEO_TEMPLATE)
                import fc_wordalign as WA
                s.words=WA.merge_or_fallback(ep)
            except Exception:
                pass
        t=head; s.T={}; s.order=list(s.lines); gaps=gaps or {}
        for k in s.order:
            d=wdur(f"{ep}/tts/{k}_c.wav"); s.T[k]=(t,t+d); t+=d+gaps.get(k,default_gap)
        s.total=round(s.T[s.order[-1]][1]+tail,3); s.nframes=int(math.ceil(s.total*FPS))
    def a(s,k): return s.T[k][0]
    def b(s,k): return s.T[k][1]
    def w(s,k,i):
        ws=s.words[k]; i=max(0,min(i,len(ws)-1)); return s.T[k][0]+max(0.0,ws[i][0])
    def txt(s,k): v=s.lines[k]; return v if isinstance(v,str) else v.get("text","")
    def caps(s,disp=None):
        """disp: {line: [display chunk, ...]} (digits allowed); chunk timing follows spoken words proportionally"""
        disp=disp or {}; out=[]
        for k in s.order:
            spoken=s.txt(k).split(); chunks=disp.get(k)
            if chunks is None:
                n=len(spoken); kk=max(1,math.ceil(n/5)); sz=[n//kk+(1 if i<n%kk else 0) for i in range(kk)]; chunks=[]; i=0
                for z in sz: chunks.append(" ".join(spoken[i:i+z])); i+=z
            nw=len(s.words[k]); tot=sum(len(c.split()) for c in chunks); acc=0; st=[]
            for c in chunks:
                wi=int(round(acc/tot*nw)); st.append(s.T[k][0] if acc==0 else s.w(k,wi)); acc+=len(c.split())
            for i,c in enumerate(chunks):
                e=st[i+1] if i+1<len(chunks) else s.T[k][1]+0.12
                out.append(dict(start=st[i],end=e,text=c))
        return out
    def dump(s,path):
        json.dump(dict(ep=s.ep,total=s.total,lines=s.T),open(path,"w"),indent=1)
# ------------------------------------------------------------------ cameras
def orbit(tgt,dist,pitch,head,fov=40.0):
    return ("3d",dict(tgt=np.asarray(tgt,float),dist=float(dist),pitch=float(pitch),head=float(head),fov=float(fov)))
def cam_eye(c):
    p=math.radians(c["pitch"]); h=math.radians(c["head"]); f=np.array([math.cos(p)*math.sin(h),math.cos(p)*math.cos(h),-math.sin(p)])
    eye=c["tgt"]-f*c["dist"]; up=np.array([math.sin(h),math.cos(h),0.0])
    if c["pitch"]<89.5: up=np.array([0,0,1.0])
    return eye,up
def lerp_orbit(a,b,k):
    a=a[1]; b=b[1]; hd=((b["head"]-a["head"]+180)%360)-180
    return ("3d",dict(tgt=a["tgt"]+(b["tgt"]-a["tgt"])*k,dist=math.exp(lerp(math.log(a["dist"]),math.log(b["dist"]),k)),
                      pitch=lerp(a["pitch"],b["pitch"],k),head=a["head"]+hd*k,fov=lerp(a["fov"],b["fov"],k)))
def view_to_orbit(fr,view,zg=0.0,fov=40.0,pitch=90.0,head=0.0):
    """top-down 3D camera reproducing a 2D mercator view (same scale & centre)"""
    cx,cy,s=view[:3]; mpp=fr.k/s
    tx=(cx-math.radians(fr.lon0))*fr.k; ty=(cy-fr.my0)*fr.k-(H/2-M.CY)*mpp
    return orbit((tx,ty,zg),G.topdown_height(mpp,H,fov),pitch,head,fov)
def orbit_to_view(fr,c):
    """inverse (top-down only)"""
    c=c[1]; mpp=c["dist"]*2*math.tan(math.radians(c["fov"])/2)/H; s=fr.k/mpp
    cx=math.radians(fr.lon0)+c["tgt"][0]/fr.k; cy=fr.my0+(c["tgt"][1]+(H/2-M.CY)*mpp)/fr.k
    return (cx,cy,s)
# ------------------------------------------------------------------ scene base
class Scene:
    slug="ep"; ep=""; music=None; reference=None
    def __init__(s): s.eng=None; s.fr=None
    # overridables
    def cam(s,t): raise NotImplementedError
    def setup3d(s,eng): pass
    def update3d(s,eng,t): pass
    def draw2d(s,cv,view,t): pass
    def draw3d(s,cv,eng,t): pass
    def screen(s,cv,t): pass
    def postfx(s,t): return dict(vign=0.5,sep=0.0,bright=1.0,flash=0.0)
    def blur(s,t): return 1
    def shake(s,t): return (0,0)
    badge_t=None; caps=[]
    # ---------------------------------------------------------------
    def engine(s):
        if s.eng is None:
            s.eng=G.Engine(W,H,samples=4,shadow_res=2048); s.setup3d(s.eng)
        return s.eng
    def _img(s,c,t):
        surf=skia.Surface(W,H); cv=surf.getCanvas(); cv.clear(skia.Color(4,10,28))
        if c[0]=="2d":
            M.draw_base(cv,c[1]); s.draw2d(cv,c[1],t)
        else:
            e=s.engine(); s.update3d(e,t); cc=c[1]; eye,up=cam_eye(cc)
            a=e.render(eye,cc["tgt"],fov=cc["fov"],up=up,psize=s.psize(t) if hasattr(s,"psize") else 3.0)
            cv.drawImage(skia.Image.fromarray(a,colorType=skia.kRGBA_8888_ColorType),0,0)
            s.draw3d(cv,e,t)
        return surf
    def base(s,t):
        c=s.cam(t)
        if c[0]=="mix":
            _,ca,cb,k=c
            if k<=0.001: surf=s._img(ca,t)
            elif k>=0.999: surf=s._img(cb,t)
            else:
                sa=s._img(ca,t); sb=s._img(cb,t); p=skia.Paint(); p.setAlphaf(k)
                sa.getCanvas().drawImage(sb.makeImageSnapshot(),0,0,skia.SamplingOptions(),p); surf=sa
        else: surf=s._img(c,t)
        s.screen(surf.getCanvas(),t)
        return surf
    def frame(s,t):
        n=max(1,int(s.blur(t)))
        if n==1: surf=s.base(t)
        else:
            acc=None
            for i in range(n):
                tt=t+(i/(n-1)-0.5)*0.5/FPS
                a=M.to_np(s.base(tt)).astype(np.float32); acc=a if acc is None else acc+a
            arr=(acc/n).astype(np.uint8); arr[...,3]=255
            surf=skia.Surface(W,H); surf.getCanvas().drawImage(skia.Image.fromarray(arr,colorType=skia.kRGBA_8888_ColorType),0,0)
        pf=s.postfx(t); M.post(surf,int(t*FPS),pf.get("vign",0.5),pf.get("sep",0.0),pf.get("bright",1.0),pf.get("flash",0.0))
        sx,sy=s.shake(t)
        if sx or sy:
            img=surf.makeImageSnapshot(); s2=skia.Surface(W,H); c2=s2.getCanvas(); c2.clear(0xFF000000)
            c2.translate(sx,sy); c2.scale(1.02,1.02); c2.translate(-W*0.01,-H*0.01); c2.drawImage(img,0,0); surf=s2
        cv=surf.getCanvas()
        if s.badge_t is not None and t>=s.badge_t:
            k=pop(t,s.badge_t); bw=0.24*W*clamp(k,0,1.25); bh=bw*BADGE.height()/BADGE.width()
            cv.drawImageRect(BADGE,skia.Rect.MakeXYWH(0.155*W-bw/2,0.165*H-bh/2,bw,bh),SAMP,skia.Paint())
        for c in s.caps:
            if c["start"]-0.02<=t<c["end"]+0.06:
                M.caption(cv,c["text"],clamp((t-c["start"]+0.02)/0.08),0.94+0.06*eo((t-c["start"])/0.15)); break
        return surf
    # ---------------------------------------------------------------- CLI
    def sfx(s): return []
    def main(s,argv):
        B=f"{s.ep}/"+getattr(s,"build_dir","build"); os.makedirs(B,exist_ok=True); me=os.path.abspath(sys.argv[0])
        cmd=argv[1] if len(argv)>1 else "all"
        if cmd=="still":
            from PIL import Image
            for tt in argv[2].split(","):
                Image.fromarray(M.to_np(s.frame(float(tt)))[...,:3]).save(argv[3].replace("%",tt))
            return
        if cmd=="part":
            f0,f1,out=int(argv[2]),int(argv[3]),argv[4]
            th_bytes=None
            if f0==0 and os.environ.get("EMBED_THUMB_FRAME0","1")!="0":
                for _tp in (os.path.join(os.path.dirname(s.ep),"thumb",f"thumb_{s.slug}.jpg"), os.path.join(s.ep,"thumb",f"thumb_{s.slug}.jpg")):
                    if os.path.exists(_tp):
                        from PIL import Image as _PIm
                        th_bytes=np.asarray(_PIm.open(_tp).convert("RGBA").resize((W,H),_PIm.LANCZOS),dtype=np.uint8).tobytes()
                        break
            p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgba","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-preset","medium","-crf","15","-pix_fmt","yuv420p",out],stdin=subprocess.PIPE)
            for fi in range(f0,f1):
                if fi<2 and th_bytes is not None: p.stdin.write(th_bytes)
                else: p.stdin.write(M.to_np(s.frame(fi/FPS)).tobytes())
            p.stdin.close(); p.wait(); print("done",f0,f1,file=sys.stderr); return
        if cmd in("all","video"):
            N=s.tl.nframes; P=int(os.environ.get("EPJ","6")); nparts=P*3; os.makedirs(f"{B}/parts",exist_ok=True)
            jobs=[(round(i*N/nparts),round((i+1)*N/nparts),f"{B}/parts/p{i:02d}.mp4") for i in range(nparts)]
            def _ok(a,b,o):     # resume: keep parts that already hold the right number of frames (EPK_RESUME=1)
                if os.environ.get("EPK_RESUME")!="1" or not os.path.exists(o): return False
                r=subprocess.run(["ffprobe","-v","error","-count_frames","-select_streams","v:0","-show_entries","stream=nb_read_frames","-of","csv=p=0",o],capture_output=True,text=True)
                return r.stdout.strip()==str(b-a)
            with open(f"{B}/jobs.txt","w") as f:
                for a,b,o in jobs:
                    if not _ok(a,b,o): f.write(f"{a} {b} {o}\n")
            env=dict(os.environ,OMP_NUM_THREADS="1",LP_NUM_THREADS="2")
            r=subprocess.run(f"cat {B}/jobs.txt | xargs -P {P} -L 1 sh -c '{sys.executable} {me} part $0 $1 $2'",shell=True,env=env)
            assert r.returncode==0
            with open(f"{B}/concat.txt","w") as f:
                for a,b,o in jobs: f.write(f"file '{os.path.abspath(o)}'\n")
            subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",f"{B}/concat.txt","-c","copy",f"{B}/video.mp4"],check=True)
        if cmd in("all","audio","mux"):
            if cmd!="mux":
                s.tl.dump(f"{B}/timeline.json"); json.dump(s.sfx(),open(f"{B}/sfx.json","w")); json.dump(s.music,open(f"{B}/music.json","w"))
                subprocess.run([PY_SYS,f"{HERE}/mixkit.py",B],check=True)
            out=f"{s.ep}/{s.slug}.mp4"
            subprocess.run(["ffmpeg","-v","error","-y","-i",f"{B}/video.mp4","-i",f"{B}/mix.wav","-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-b:a","256k","-ar","48000","-t",str(s.tl.total),"-movflags","+faststart",out],check=True)
            print("wrote",out)
