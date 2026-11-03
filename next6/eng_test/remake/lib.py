"""Shared engine for English narration-only cartoon remakes (A1 v3 recipe)."""
import json, os, re, subprocess, hashlib, copy, sys
import numpy as np, soundfile as sf
from PIL import Image
FPS=30; W,H=1080,1920; GAP=0.3; TAIL=0.55; END=2.0
ROOT="/workspace/lean_main/next6/eng_test/remake"; KIN="/workspace/wt-pair1/packages/kinetic"; KP=KIN+"/public"; PR="/workspace/wt-pair1/video/projects"
fr=lambda s: round(s*FPS)
plain=lambda t: re.sub(r"\[\[|\]\]","",t)
STOP={"the","a","an","of","to","and","or","in","on","at","for","with","into","your","is","are","was","were","it","so","but","that","this","its"}

class Ep:
    def __init__(s, slug, lines, title, credit):
        s.slug=slug; s.lines=lines; s.title=title; s.credit=credit
        s.D=f"{ROOT}/{slug}"; os.makedirs(f"{s.D}/tts",exist_ok=True)
        s.A=f"host/ep/{slug}/"; os.makedirs(f"{KP}/{s.A}",exist_ok=True)
        s.P=f"{PR}/{slug}-en"; os.makedirs(s.P,exist_ok=True)
        s._words=None
    # ---------------------------------------------------------------- voice
    def tts(s):
        json.dump({k:plain(t) for k,t in s.lines.items()},open(f"{s.D}/tts/lines.json","w"))
        subprocess.run(["/workspace/venv-kokoro/bin/python",f"{ROOT}/takes.py",s.D,f"{s.D}/tts/lines.json"],check=True)
    def words(s):
        if s._words: return s._words
        ww=json.load(open(f"{s.D}/tts/words.json")); t=0.0; out={}
        for k,txt in s.lines.items():
            d=sf.info(f"{s.D}/tts/{k}.wav").duration; toks=plain(txt).split()
            wl=ww.get(k,[]) or []
            nz=lambda x:re.sub(r"[^a-z0-9]","",x.lower())
            import difflib
            sm=difflib.SequenceMatcher(None,[nz(x) for x in toks],[nz(w[2]) for w in wl],autojunk=False)
            st=[None]*len(toks)
            for a,b,n in sm.get_matching_blocks():
                for q in range(n): st[a+q]=t+max(0,wl[b+q][0])
            st[0]=t; ok=all(x is not None for x in st)
            L=[len(x)+1 for x in toks]; cum=np.cumsum([0]+L)
            for i in range(len(toks)):      # interpolate unmatched tokens by characters between known neighbours
                if st[i] is None:
                    a=max(j for j in range(i) if st[j] is not None); bs=[j for j in range(i+1,len(toks)) if st[j] is not None]
                    b=bs[0] if bs else None; tb=st[b] if b is not None else t+d; cb=cum[b] if b is not None else cum[-1]
                    st[i]=st[a]+(tb-st[a])*(cum[i]-cum[a])/max(1,cb-cum[a])
            for i in range(1,len(st)): st[i]=max(st[i],st[i-1])
            out[k]=dict(at=round(t,3),dur=d,end=round(t+d,3),starts=[round(a,3) for a in st],aligned=ok,heard=" ".join(w[2] for w in wl))
            t+=d+GAP
        s._words=out; s.speech_end=t-GAP; s.MAIN=round(s.speech_end+TAIL,2); s.TOT=round(s.MAIN+END,2)
        return out
    def T(s,k,i=0):
        """absolute time of word i (0-based) of line k"""
        return s.words()[k]["starts"][i]
    def Tw(s,k,word):
        toks=[re.sub(r"[^a-z0-9']","",x.lower()) for x in plain(s.lines[k]).split()]
        return s.T(k,toks.index(word.lower()))
    # ---------------------------------------------------------------- assets
    def asset(s,src,name=None,maxw=1080,grade=None):
        name=name or os.path.splitext(os.path.basename(src))[0]+".jpg"; o=f"{KP}/{s.A}{name}"
        if not os.path.exists(o):
            im=Image.open(src).convert("RGB")
            if im.width>maxw: im=im.resize((maxw,round(im.height*maxw/im.width)),Image.LANCZOS)
            im.save(o,quality=92)
        im=Image.open(o); return dict(src=s.A+name,aspect=im.width/im.height)
    def plate(s,a,z0=1.0,x0=0.5,y0=0.5,z1=None,x1=None,y1=None,br=None):
        p={"src":a["src"],"aspect":a["aspect"],"from":{"z":z0,"x":x0,"y":y0}}
        if z1: p["to"]={"z":z1,"x":x0 if x1 is None else x1,"y":y0 if y1 is None else y1}
        if br: p["brightness"]=br
        return p
    # ---------------------------------------------------------------- timeline
    def build_plan(s,shots,bandaids,extra_sfx=()):
        """shots: list of dicts with 'start' (abs s). widget/fx/emote/beat 'at' and 'until' are ABSOLUTE seconds; 'dur' seconds; img keys t relative seconds."""
        s.words(); shots=sorted(shots,key=lambda c:c["start"])
        for i,c in enumerate(shots): c["end"]=shots[i+1]["start"] if i+1<len(shots) else s.MAIN
        pr=[fr(0.2),fr(0.7),fr(1.2)]; beats=[]
        for p in pr: beats+=[dict(at=(p-1)/FPS,hostH=0.29),dict(at=(p+3)/FPS,hostH=0.30)]
        endc=dict(bg="B04",pose="P04",flip=True,hostX=0.74,floorY=0.80,hostH=0.30,bandaids=bandaids,endCard=dict(bandaids=bandaids,presses=pr,lang="en",countScale=1.3,countTop=0.15,floorShadowY=0.80),beats=beats)
        cues=[]; s.sfx=list(extra_sfx); s.cuts=[]
        for c in shots:
            c=copy.deepcopy(c); t0,t1=c.pop("start"),c.pop("end"); sfxk=c.pop("sfx",True)
            c["start"],c["end"]=fr(t0),fr(t1); c["cut"]=True; s.cuts.append(t0)
            for key in ("beats","emotes","fx","widgets","props"):
                for e in c.get(key,[]):
                    a=e.get("at",t0); e["at"]=fr(a-t0)
                    if "until" in e: e["until"]=fr(e["until"]-t0)
                    if "dur" in e and key in ("fx","widgets"): e["dur"]=fr(e["dur"])
                    if key=="widgets":
                        for kk in e.get("keys",[]): kk["t"]=fr(kk["t"])
                        if sfxk: s.sfx.append((e["kind"],a))
                    if key=="fx" and sfxk: s.sfx.append(("fx_"+e["kind"],a))
                    if key=="emotes" and sfxk: s.sfx.append(("emote_"+e["kind"],a))
            if c.get("beats") and key: pass
            keep=c.pop("keepHost",False)
            if "pose" not in c: c["noHost"]=True; c["pose"]="P01"
            elif keep: pass
            else:
                c["floorY"]=0.62; c["hostH"]=0.32
                for b in c.get("beats",[]):
                    b.pop("floorY",None)
                    if "hostH" in b: b["hostH"]=round(b["hostH"]*0.32/0.55,3)
            c.setdefault("bg","B04"); cues.append(c)
        e=copy.deepcopy(endc); e["start"],e["end"]=fr(s.MAIN),fr(s.TOT); e["cut"]=True; cues.append(e)
        json.dump({"fps":FPS,"frames":fr(s.TOT),"values":[0.0]*fr(s.TOT)},open(f"{KP}/{s.A}envelope.json","w"))
        tl={"fps":FPS,"width":W,"height":H,"durationInFrames":fr(s.TOT),"envelope":s.A+"envelope.json","label":None,"seed":7,"mouth":False,"cuts":True,"loopWhip":10,"cues":cues}
        json.dump(tl,open(f"{KP}/{s.A}timeline.json","w"),ensure_ascii=False,indent=1)
        bear=sum(c["end"]-c["start"] for c in cues if not c.get("noHost"))/FPS
        print(f"{s.slug}: body {s.MAIN}s total {s.TOT}s, bear {bear:.1f}s = {bear/s.TOT*100:.0f}%")
        s.subs()
        json.dump(dict(place={k:v["at"] for k,v in s.words().items()},sfx=s.sfx,cuts=s.cuts,MAIN=s.MAIN,TOT=s.TOT),open(f"{s.D}/mixplan.json","w"))
    # ---------------------------------------------------------------- captions
    def subs(s,maxc=23):
        out=[]; keys=list(s.lines); wd=s.words()
        for li,k in enumerate(keys):
            toks=s.lines[k].split(); units=[]; i=0
            while i<len(toks):                       # keep [[multi word]] together
                j=i
                if "[[" in toks[i] and "]]" not in toks[i]:
                    while "]]" not in toks[j]: j+=1
                units.append((i,j)); i=j+1
            ut=[plain(" ".join(toks[x:y+1])) for x,y in units]; n=len(units)
            def cost(i,j):   # chunk = units[i:j]
                txt=" ".join(ut[i:j]); L=len(txt)
                if L>maxc and j-i>1: return 1e9
                c=(maxc-L)**2*0.15
                last=re.sub(r"[^a-z']","",ut[j-1].lower())
                if j<n and last in STOP: c+=60
                if re.search(r"[,.?!:;]$",ut[j-1]): c-=25
                if L<9: c+=70
                return c
            best=[0]+[1e18]*n; prev=[0]*(n+1)
            for j in range(1,n+1):
                for i in range(max(0,j-8),j):
                    v=best[i]+cost(i,j)
                    if v<best[j]: best[j]=v; prev[j]=i
            cuts=[]; j=n
            while j>0: cuts.append((prev[j],j)); j=prev[j]
            chunks=[units[i:j] for i,j in reversed(cuts)]
            nxt=wd[keys[li+1]]["at"] if li+1<len(keys) else s.MAIN
            for ci,ch in enumerate(chunks):
                st=wd[k]["at"] if ci==0 else wd[k]["starts"][ch[0][0]]
                en=(wd[k]["starts"][chunks[ci+1][0][0]]) if ci+1<len(chunks) else nxt
                out.append({"start":round(st,3),"end":round(en,3),"text":" ".join(" ".join(toks[x:y+1]) for x,y in ch)})
        cap=" ".join(plain(o["text"]) for o in out); scr=" ".join(plain(t) for t in s.lines.values())
        assert cap==scr,(cap,scr)
        json.dump(out,open(f"{s.P}/{s.slug}-en-tall.subs.json","w"),ensure_ascii=False,indent=1)
        s.subs_list=out
    def clip(s):
        c=json.load(open(f"{PR}/a1-wall-v3/a1-wall-v3-tall.clip.json"))
        c.update({"slug":f"{s.slug}-en-tall","title":s.title.replace("\n"," "),"source":f"../../refs/{s.slug}-en/{s.slug}-en-tall-work.mp4","segment":{"start":0,"end":s.TOT},
          "subtitles":f"{s.slug}-en-tall.subs.json","doNotUpload":True,"doNotUploadReason":"EN remake build — upload via eng_test/remake/upload_remake.py only",
          "audioNote":f"EN remake (build: next6/eng_test/remake/{s.slug}/ep.py)"})
        c.pop("upload",None)
        c["titleBar"]={"title":s.title,"start":0.0,"end":s.MAIN}
        c["credit"]={"text":s.credit,"position":"bottom-right","start":0.0,"seconds":s.MAIN}
        json.dump(c,open(f"{s.P}/{s.slug}-en-tall.clip.json","w"),ensure_ascii=False,indent=2)
    # ---------------------------------------------------------------- build
    def ass(s):
        hdr=["[Script Info]","ScriptType: v4.00+","PlayResX: 1080","PlayResY: 1920","WrapStyle: 0","",
             "[V4+ Styles]","Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
             "Style: Caption,Black Han Sans,64,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,0,0,0,0,100,100,-1,0,1,7,2,2,120,120,550,1","",
             "[Events]","Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
        def tm(x): x=max(0,x); h=int(x//3600); m=int(x%3600//60); sec=x%60; return f"{h}:{m:02d}:{sec:05.2f}"
        ev=[]
        for c in s.subs_list:
            txt=re.sub(r"\[\[(.+?)\]\]",r"{\\c&H3C32E8&}\1{\\c&HFFFFFF&}",c["text"])
            ev.append(f"Dialogue: 0,{tm(c['start'])},{tm(min(c['end'],s.MAIN))},Caption,,0,0,0,,{txt}")
        open(f"{s.D}/captions.ass","w").write("\n".join(hdr+ev)+"\n")
    def build(s,skip_video=False):
        D=s.D
        if not skip_video:
            subprocess.run(f"cd {KIN} && npx remotion render src/index.ts HostShort {D}/video.mp4 --props='{{\"timeline\":\"{s.A}timeline.json\"}}' --muted --concurrency=4 --log=error",shell=True,check=True)
        PY="/workspace/venv-supertonic/bin/python"
        subprocess.run([PY,f"{ROOT}/mix.py",D,"0"],check=True,capture_output=True)
        I0=float(re.findall(r"I:\s+(-?[\d.]+) LUFS",subprocess.run(["ffmpeg","-hide_banner","-nostats","-i",f"{D}/mix.wav","-af","ebur128","-f","null","-"],capture_output=True,text=True).stderr)[-1])
        g=round(-16.9-I0,2); print(subprocess.run([PY,f"{ROOT}/mix.py",D,str(g)],check=True,capture_output=True,text=True).stdout.strip())
        s.ass(); final=f"{D}/{s.slug}_en.mp4"
        fd="/usr/share/fonts/truetype/sand-box/google/Black Han Sans"
        subprocess.run(["ffmpeg","-v","error","-y","-i",f"{D}/video.mp4","-i",f"{D}/mix.wav","-map","0:v","-map","1:a","-vf",f"subtitles={D}/captions.ass:fontsdir='{fd}'",
                        "-c:v","libx264","-preset","medium","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-b:a","256k","-t",str(s.TOT),"-movflags","+faststart",final],check=True)
        e=subprocess.run(["ffmpeg","-hide_banner","-nostats","-i",final,"-af","ebur128=peak=true","-f","null","-"],capture_output=True,text=True).stderr
        I=re.findall(r"I:\s+(-?[\d.]+) LUFS",e)[-1]; P=re.findall(r"Peak:\s+(-?[\d.]+) dBFS",e)[-1]
        dur=float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",final],capture_output=True,text=True).stdout)
        res=dict(file=final,dur=dur,I=float(I),TP=float(P)); json.dump(res,open(f"{D}/result.json","w")); print(res)
        s.contact(final)
    def contact(s,final,n=20):
        D=s.D; os.makedirs(f"{D}/cs",exist_ok=True)
        cs=s.cuts+[s.MAIN]; ts=[0.03]
        for a,b in zip(cs,cs[1:]):
            ts.append(round(a+0.35,2))
            if b-a>2.6: ts.append(round((a+b)/2+0.3,2))
        ts=sorted(set(ts))[:n-2]+[round(s.MAIN+0.6,2),round(s.TOT-0.3,2)]
        for i,t in enumerate(ts):
            subprocess.run(["ffmpeg","-v","error","-y","-ss",str(t),"-i",final,"-frames:v","1","-vf",f"scale=270:480,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='{t} s':x=6:y=6:fontsize=20:fontcolor=yellow:box=1:boxcolor=black@0.6",f"{D}/cs/{i:02d}.png"],check=True)
        cols=10 if len(ts)>10 else len(ts); rows=-(-len(ts)//cols)
        subprocess.run(["ffmpeg","-v","error","-y","-i",f"{D}/cs/%02d.png","-vf",f"tile={cols}x{rows}:padding=4:color=white",f"{D}/{s.slug}_en_contact.jpg"],check=True)
        for f in os.listdir(f"{D}/cs"): os.remove(f"{D}/cs/{f}")
