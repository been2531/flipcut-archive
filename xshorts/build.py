import sys,os,json,subprocess,re,shutil
sys.path.insert(0,"/workspace/xshorts"); import episodes as E, scenes, say as SAY
import numpy as np, soundfile as sf
R="/workspace/wt-pair1"; SR=48000
BGM={"sneaky":("/workspace/next6/lib3/sneaky-business.mp3",8.0),"appr":("/workspace/next6/lib2/9-apprehensive.mp3",69.0)}
def sh(*a,**k): return subprocess.run(a,check=True,**k)
def tts_lines(lines,speed,O):
    import supertonic
    tts=supertonic.TTS(model="supertonic-3"); st=tts.get_voice_style("M1"); out=[]
    for i,(t,_) in enumerate(lines):
        w,_=tts.synthesize(SAY.say(t),voice_style=st,total_steps=10,speed=speed,lang="ko",silence_duration=0.0)
        raw=f"{O}/raw{i:02d}.wav"; tts.save_audio(w,raw); v=f"{O}/v{i:02d}.wav"
        sh("ffmpeg","-v","error","-y","-i",raw,"-ar","48000","-ac","1","-af","silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,apad=pad_dur=0.08",v)
        a,_=sf.read(v); out.append(a if a.ndim==1 else a.mean(1))
    return out
def build(n,bgm="sneaky"):
    ep=E.EP[n]; O=f"/workspace/xshorts/work/ep{n:02d}"; os.makedirs(O,exist_ok=True); lines=ep["lines"]
    for speed in (1.05,1.15,1.25):
        vo=tts_lines(lines,speed,O); d=[len(a)/SR for a in vo]
        slot=[max(x+0.15,1.5) for x in d]; slot[-1]=max(d[-1]+0.5,2.4)
        T=sum(slot)
        if T<=28.6: break
    if T<25.5:  # pad evenly (not the hook)
        extra=(25.6-T)/(len(slot)-1); slot=[s+(extra if i else 0) for i,s in enumerate(slot)]; T=sum(slot)
    T=round(T+0.05,2); st=np.concatenate([[0],np.cumsum(slot)[:-1]])
    subs=[{"start":round(float(st[i]),2),"end":round(float(st[i]+slot[i]),2) if i<len(slot)-1 else T,"text":t} for i,(t,_) in enumerate(lines)]
    json.dump(subs,open(f"{O}/subs.json","w"),ensure_ascii=False,indent=1)
    # --- video plates
    os.makedirs(f"{O}/p",exist_ok=True); segs=[]; cur=None
    for i,(t,sc) in enumerate(lines):
        if sc is not None or cur is None:
            cur=len(segs); scenes.render(sc).save(f"{O}/p/s{cur:02d}.png"); segs.append([subs[i]["start"],subs[i]["end"]])
        else: segs[cur][1]=subs[i]["end"]
    segs[-1][1]=T
    with open(f"{O}/concat.txt","w") as c:
        for j,(a,b) in enumerate(segs):
            mode="punch" if j==0 else "card"
            sh("bash","-c",f'export KB_W=1080 KB_H=1200; source {R}/video/channel/motion/kenburns.sh; kb_clip {O}/p/s{j:02d}.png {O}/p/s{j:02d}.mp4 {b-a:.3f} {mode}')
            c.write(f"file '{O}/p/s{j:02d}.mp4'\n")
    sh("ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",f"{O}/concat.txt","-c:v","libx264","-crf","16","-pix_fmt","yuv420p","-an",f"{O}/video.mp4")
    # --- audio
    N=int(T*SR); v=np.zeros(N)
    for i,a in enumerate(vo): s=int(st[i]*SR); a=a[:N-s]; v[s:s+len(a)]+=a
    p,off=BGM[bgm]; sh("ffmpeg","-v","error","-y","-ss",str(off),"-t",str(T+1),"-i",p,"-ar","48000","-ac","1",f"{O}/bed.wav")
    b,_=sf.read(f"{O}/bed.wav"); b=np.pad(b,(0,N))[:N]
    def box(x,k):
        c=np.cumsum(np.concatenate([[0],x]));h=k//2;i=np.clip(np.arange(len(x))-h,0,len(x));j=np.clip(np.arange(len(x))+k-h,0,len(x));return (c[j]-c[i])/k
    e=np.sqrt(box(v**2,int(.05*SR))); act=e>0.01*e.max(); rms=lambda x:np.sqrt(np.mean(x**2))+1e-12
    sp=box(act.astype(float),int(.4*SR))>0; g=box(np.where(sp,10**(-2/20),1.),int(.25*SR))
    b*=rms(v[act])*10**(-18/20)/rms(b[act])
    fd=np.ones(N); fd[:int(.3*SR)]=np.linspace(0,1,int(.3*SR)); fd[-int(.7*SR):]=np.linspace(1,0,int(.7*SR)); bed=b*g*fd
    t=lambda x:np.arange(int(x*SR))/SR; sfx=np.zeros(N); vr=rms(v[act])
    tick=np.sin(2*np.pi*880*t(.25))*np.exp(-t(.25)*22)*np.minimum(1,t(.25)/.01)
    rng=np.random.default_rng(3); nz=rng.normal(0,1,int(.35*SR)); nz=nz-np.convolve(nz,np.ones(40)/40,'same'); wh=box(nz,6)*np.sin(np.pi*t(.35)/.35)**3
    def put(x,at,db):
        x=x*vr*10**(db/20)/rms(x[np.abs(x)>1e-4]); s=max(0,int(at*SR)); sfx[s:s+len(x)]+=x[:N-s]
    put(tick,0.02,-22)
    for j in (1,len(segs)//2): put(wh,segs[j][0]-0.18,-27)
    pop=np.sin(2*np.pi*660*t(.18))*np.exp(-t(.18)*25); put(pop,segs[-1][0]+0.05,-24)
    mix=v+bed+sfx; mix*=10**(-1.5/20)/np.abs(mix).max()
    L=lambda x:20*np.log10(rms(x)); rel=L(bed[act])-L(v[act])
    sf.write(f"{O}/mix.wav",np.stack([mix,mix],1),SR)
    src=f"{R}/video/refs/xshorts/ep{n:02d}-work.mp4"; os.makedirs(os.path.dirname(src),exist_ok=True)
    sh("ffmpeg","-v","error","-y","-i",f"{O}/video.mp4","-i",f"{O}/mix.wav","-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-b:a","192k","-t",str(T),src)
    pj=f"{R}/video/projects/xshorts"; os.makedirs(pj,exist_ok=True)
    shutil.copy(f"{O}/subs.json",f"{pj}/ep{n:02d}.subs.json")
    title=ep["title"][0]+" "+ep["title"][1]
    spec={"kind":"clip","slug":f"x-ep{n:02d}","title":title,"source":f"../../refs/xshorts/ep{n:02d}-work.mp4","segment":{"start":0,"end":T},
      "layout":"letterbox","look":"r3c1","titleBar":{"title":ep["title"][0]+"\n"+ep["title"][1]},"audio":"source","subtitles":f"ep{n:02d}.subs.json",
      "subtitleTimebase":"clip","credit":{"text":ep["credit"],"position":"bottom-right"},"style":{"window":"tall","edge":"straight","hostLayout":False},
      "letterbox":{"grayscale":False},"endCta":False,"hookIntro":False,"loudnorm":False,"hookSfxVolume":0}
    json.dump(spec,open(f"{pj}/ep{n:02d}.clip.json","w"),ensure_ascii=False,indent=1)
    r=subprocess.run(["npm","run","render","--",f"video/projects/xshorts/ep{n:02d}.clip.json"],cwd=R,capture_output=True,text=True)
    if r.returncode: print(r.stdout[-2000:],r.stderr[-2000:]); raise SystemExit(1)
    outs=subprocess.run(f"ls -t {R}/video/out/*/x-ep{n:02d}/x-ep{n:02d}.mp4",shell=True,capture_output=True,text=True).stdout.split()
    shutil.copy(outs[0],f"/workspace/xshorts/out/ep{n:02d}.mp4")
    info=dict(ep=n,dur=T,speed=speed,bed_rel_db=round(rel,1),over=[i for i,x in enumerate(d) if x+0.15>slot[i]+0.01],segs=len(segs))
    json.dump(info,open(f"{O}/info.json","w")); print(info)
if __name__=="__main__":
    for a in sys.argv[1:]: build(int(a))
