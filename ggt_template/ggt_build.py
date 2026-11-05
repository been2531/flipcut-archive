#!/usr/bin/env python3
"""GlobeFlip GGT builder (non-interactive).   python3 ggt_build.py build <slug> [--workers N] [--force-tts]
Inputs (AI-written, in country/<slug>/):  ggt/episode.json (with "variant"), ggt/lines.json, ggt/FACTCHECK.json, meta.json (24 localizations),
  ggt/props/ (props listed in episode.json "props"; every asset must be in ggt_template/ASSET_LICENSES.json), ggt/scenes.py (choreography spec; imports ggt_template/engine.py).
Stages: validate -> tts -> layers+check -> render -> mix -> mux+cover -> refgate (refmeasure.py vs ref medians) -> sheet -> layout -> package -> cleanup.  Writes ggt/build_summary.json.
Exit 0 only when every stage is ok. Never uploads; never calls thumbnails.set; no network except cached S2-2016 tile fetch (maps3/tiles)."""
import os, sys, json, time, subprocess, hashlib, resource, shutil, glob, re
ROOT="/workspace/next6/eng_test"; TPL=os.path.dirname(os.path.abspath(__file__))
TYPES=("size","people","borders","why","route")   # fixed content types (TYPES.md)
EMPHASIS=("flag","glow","mute","oddity")   # per-beat fill emphasis; defaults by type: people/borders=flag, size=glow, route=mute, why=oddity
PY_KOKORO="/workspace/venv-kokoro/bin/python"; MIX=f"{ROOT}/remake/geo3d/mixkit.py"
REQ_META=dict(categoryId="27",defaultLanguage="en",defaultAudioLanguage="en",containsSyntheticMedia=True,playlistId="PLPieavUuLBEo",privacyStatus="private")
ASSET_EXT=(".jpg",".jpeg",".png",".webp",".tif",".tiff",".wav",".mp3",".ogg",".flac",".m4a",".ttf",".otf",".svg",".mp4",".mov",".gif",".shp")
def asset_audit(HERE,M,E):
    """Licence gate (ASSET_LICENSES.json): every asset file the episode uses must be in the manifest (sha1 match, commercial_ok),
    every maps3 layer must come from a commercial_ok source, and every required credit must be in meta.json descriptions."""
    try: A=json.load(open(f"{TPL}/ASSET_LICENSES.json"))
    except Exception as e: return [f"ASSET_LICENSES.json unreadable: {e}"],0
    def sha(p):
        h=hashlib.sha1()
        with open(p,"rb") as f:
            for b in iter(lambda:f.read(1<<20),b""): h.update(b)
        return h.hexdigest()
    by={f["sha1"]:f for f in A.get("files",[])}; errs=[]; used=set(); tokens={}
    for d in ("props","portraits"):
        for p in glob.glob(f"{HERE}/{d}/*"):
            if os.path.isfile(p) and p.lower().endswith(ASSET_EXT): used.add(os.path.realpath(p))
    for p in E.get("people",[]):
        if not str(p.get("file","")).startswith("cartoon:"): used.add(os.path.realpath(f"{HERE}/{p.get('file')}"))
    code=sorted(glob.glob(f"{HERE}/*.py"))+[f"{TPL}/engine.py",f"{TPL}/anim.py"]
    src="\n".join(open(c).read() for c in code if os.path.exists(c))
    for q in set(re.findall(r"['\"](/(?:workspace|usr|home|tmp|opt|mnt)/[^'\"{}\n]+)['\"]",src)):
        if q.lower().endswith(ASSET_EXT) and os.path.isfile(q): used.add(os.path.realpath(q))
        elif os.path.isfile(q+".shp"): used.add(os.path.realpath(q+".shp"))
    for p in sorted(used):
        if not os.path.exists(p): errs.append(f"asset missing on disk {p}"); continue
        f=by.get(sha(p))
        if not f: errs.append(f"asset not in ASSET_LICENSES.json (or sha1 changed): {p}")
        elif not f.get("commercial_ok"): errs.append(f"asset not commercial_ok: {p} ({f.get('license')})")
        elif f.get("credit_required"): tokens[f["credit_token"]]=p
    BS=A.get("basemap_sources",{}); nl=0
    for n in sorted(set(re.findall(r"['\"]([A-Za-z0-9_.\-]+)['\"]",open(f"{HERE}/scenes.py").read()))):
        mj=f"{ROOT}/maps3/{n}.json"
        if not os.path.exists(mj): continue
        nl+=1; lm=json.load(open(mj)); b=BS.get(lm.get("src"))
        if not b: errs.append(f"maps3 layer {n}: src {lm.get('src')!r} not in ASSET_LICENSES.json basemap_sources"); continue
        if not (b.get("commercial_ok") and lm.get("commercial_ok")): errs.append(f"maps3 layer {n}: not commercial_ok")
        if b.get("credit_required"): tokens[b["credit_token"]]=f"maps3/{n}"
    for k,e in A.get("engines",{}).items():
        if not e.get("commercial_ok"): errs.append(f"engine {k} not commercial_ok")
        if e.get("credit_required"): tokens[e["credit_token"]]=f"engine {k}"
    descs={"description":M.get("description","")}; descs.update({f"localizations.{l}":v.get("description","") for l,v in M.get("localizations",{}).items()})
    for t,why in tokens.items():
        miss=[k for k,d in descs.items() if t not in d]
        if miss: errs.append(f"credit {t!r} (for {why}) missing in meta {', '.join(miss[:4])}{'...' if len(miss)>4 else ''}")
    for k,d in descs.items():
        if len(d)>5000: errs.append(f"meta {k} > 5000 chars")
    return errs,(len(used),nl,len(tokens))
URL_RE=re.compile(r"https?://",re.I)
def meta_url_audit(M):
    """blocking META_URL: no http:// or https:// in the title / description or in any localization's title / description (uploader rejects
    URLs; credits are written URL-free, ASSET_LICENSES.json attribution)."""
    f={"title":M.get("title",""),"description":M.get("description","")}
    for l,v in (M.get("localizations") or {}).items(): f[f"localizations.{l}.title"]=v.get("title",""); f[f"localizations.{l}.description"]=v.get("description","")
    return [f"meta {k} contains a URL ({URL_RE.search(str(d)).group(0)}...)" for k,d in f.items() if URL_RE.search(str(d or ""))]
def run(cmd,cwd,log):
    with open(log,"a") as f:
        f.write(f"\n$ {' '.join(cmd)}\n"); f.flush(); return subprocess.run(cmd,cwd=cwd,stdout=f,stderr=subprocess.STDOUT).returncode
def main(argv):
    if len(argv)<3 or argv[1]!="build": print(__doc__); return 2
    slug=argv[2]; nw=int(argv[argv.index("--workers")+1]) if "--workers" in argv else 3
    EPD=f"{ROOT}/country/{slug}"; HERE=f"{EPD}/ggt"; WK=f"{HERE}/work"; os.makedirs(WK,exist_ok=True); LOG=f"{WK}/build.log"; open(LOG,"w").close()
    S=dict(slug=slug,started=time.strftime("%Y-%m-%d %H:%M:%S %Z"),stages={},gpu_required=False,webgl_required=False,builder=os.path.abspath(__file__))
    t0=time.time()
    def stage(name,fn):
        t=time.time()
        try: ok,note=fn()
        except Exception as e: ok,note=False,f"{type(e).__name__}: {e}"
        S["stages"][name]=dict(ok=bool(ok),seconds=round(time.time()-t,1),note=str(note)[:400]); print(f"[{name:9s}] {'ok  ' if ok else 'FAIL'} {time.time()-t:6.1f}s {note}",flush=True)
        return ok
    def v_validate():
        errs=[]
        try:
            E=json.load(open(f"{HERE}/episode.json")); L=json.load(open(f"{HERE}/lines.json")); FC=json.load(open(f"{HERE}/FACTCHECK.json")); M=json.load(open(f"{EPD}/meta.json"))
        except Exception as e: return False,f"missing/invalid input: {e}"
        if "variant" not in E: errs.append("episode.json: no variant")
        if E.get("type") not in TYPES: errs.append(f"episode.json type={E.get('type')!r} (need one of {TYPES}; see research/ggt_refs/TYPES.md)")
        for k,v in (E.get("emphasis") or {}).items():   # per-beat fill emphasis (TYPES.md "Fill emphasis")
            if v not in EMPHASIS: errs.append(f"episode.json emphasis[{k}]={v!r} (need one of {EMPHASIS})")
            if k!="default" and k not in L: errs.append(f"episode.json emphasis key {k!r} is not a line id")
        for p in E.get("people",[]):   # PD portraits only: file + recorded source/licence
            if not str(p.get("file","")).startswith("cartoon:") and not os.path.exists(f"{HERE}/{p.get('file')}"): errs.append(f"people file missing {p.get('file')}")
            pf=FC.get("portraits",{}).get(p.get("name"),{})
            if "public domain" not in str(pf.get("license","")).lower() or not str(pf.get("page","")).startswith("http"): errs.append(f"portrait {p.get('name')}: FACTCHECK.portraits needs PD license + page url")
        if not os.path.exists(f"{HERE}/scenes.py"): errs.append("no ggt/scenes.py")
        for p in E.get("props",[]):
            if not os.path.exists(f"{HERE}/props/{p}"): errs.append(f"prop missing props/{p}")
        sha=hashlib.sha1(json.dumps(L,sort_keys=True).encode()).hexdigest()[:12]
        if FC.get("lines_sha")!=sha: errs.append(f"FACTCHECK lines_sha {FC.get('lines_sha')} != {sha}")
        for c in FC.get("claims",[]):
            if c.get("verdict") not in ("verified","approx","fixed"): errs.append(f"claim {c.get('id')} verdict {c.get('verdict')}")
            if not any(str(u).startswith("http") for u in c.get("sources",[])): errs.append(f"claim {c.get('id')} no source")
        for k,v in REQ_META.items():
            if M.get(k)!=v: errs.append(f"meta.{k}={M.get(k)!r} (need {v!r})")
        if "thumbnail_file" in M: errs.append("meta has thumbnail_file (not allowed)")
        if len(M.get("localizations",{}))<24: errs.append(f"meta localizations {len(M.get('localizations',{}))} < 24")
        if len(M.get("title",""))>100: errs.append("title > 100 chars")
        ae,ac=asset_audit(HERE,M,E); errs+=ae; errs+=meta_url_audit(M)
        return not errs,("; ".join(errs) or f"{len(L)} lines, {len(FC.get('claims',[]))} claims, variant={E['variant'].get('id')}, type={E.get('type')}, licences ok: {ac[0]} files/{ac[1]} layers/{ac[2]} credits")
    def v_tts():
        need=[k for k in json.load(open(f"{HERE}/lines.json")) if not os.path.exists(f"{HERE}/tts/{k}_c.wav")]
        info=json.load(open(f"{HERE}/tts/takes.json")) if os.path.exists(f"{HERE}/tts/takes.json") else {}
        if need or "--force-tts" in argv or not os.path.exists(f"{HERE}/tts/words.json"):
            os.makedirs(f"{HERE}/tts",exist_ok=True)
            if run(["nice","-n","12",PY_KOKORO,f"{ROOT}/tools/takes_nolock.py",HERE,f"{HERE}/lines.json"],HERE,LOG): return False,"takes_nolock failed"
            info=json.load(open(f"{HERE}/tts/takes.json"))
        bad={k:round(v["wer"],2) for k,v in info.items() if v.get("wer",1)>0.25}
        return not bad,f"WER max {max(v.get('wer',0) for v in info.values()):.2f}"+(f" high={bad}" if bad else "")
    def v_check():
        if run(["nice","-n","10","python3","scenes.py","summary"],HERE,LOG): return False,"scenes.py summary failed"
        r=subprocess.run(["nice","-n","10","python3","scenes.py","check"],cwd=HERE,capture_output=True,text=True); open(LOG,"a").write(r.stdout+r.stderr)
        if r.returncode or "checked" not in r.stdout: return False,"checker crashed"
        E=json.load(open(f"{HERE}/episode.json")); ign={tuple(x) for x in E.get("check_ignore",[])}
        issues=[l for l in r.stdout.splitlines() if l.startswith("(")]
        # every rule is BLOCKING (QC_RULES.md); check_ignore pairs only waive an OVERLAP between two named elements
        hard=[l for l in issues if not (", 'OVERLAP', " in l and any(f"'{a}', '{b}'" in l for a,b in ign))]
        try:
            M=json.load(open(f"{EPD}/meta.json")); ae,_=asset_audit(HERE,M,E)
        except Exception as ex: ae=[f"licence audit crashed: {ex}"]
        try: mu=meta_url_audit(json.load(open(f"{EPD}/meta.json")))
        except Exception as ex: mu=[f"meta url audit crashed: {ex}"]
        lic=[f"(0.0, 'LICENCE', {x!r}, '')" for x in ae]+[f"(0.0, 'META_URL', {x!r}, '')" for x in mu]; issues+=lic; hard+=lic
        rub=[json.loads(l[7:]) for l in r.stdout.splitlines() if l.startswith("RUBRIC ")]
        quality=dict(rubric="amateur-look rubric per beat, 0-5 each, any score < 3 = blocking AMATEUR line (QC_RULES.md)",min_score=3,beats=rub[0] if rub else [])
        json.dump(dict(command="python3 scenes.py check",rules_doc="research/ggt_refs/QC_RULES.md",quality=quality,pass_criteria="ALL issue lines are blocking (QC_RULES.md) except OVERLAP pairs listed in episode.json check_ignore. Rules: CUT, OVERLAP, UI, STATIC, CLUTTER, NUMBERS, WORDS, STALE, DUPBADGE, DUPLABEL, CHROME (series title <= 2.5 s), ROT (any non-subtitle text != 0 deg), CAPGAP (< 77 px to the subtitle box), SPACING (people < 120 px, other objects < 48 px), EDGE (< 40 px to frame edge), SIZE (props 9-21 % W, badges 6-11 %, icons 6-12 %, people 14-26 %, hero 30-40 %), NAMEDUP (label repeats an on-screen person tag), ANCHOR (label with a screen anchor or an absent on() target), ZONES (text in 3 vertical zones at once), LICENCE (asset not in ASSET_LICENSES.json / sha1 changed / not commercial), META_URL (http:// or https:// in a meta title/description, any language), AMATEUR (rubric score < 3), LEADER / LDOT / LLINE / LDIST (t892u: no leader line, no marker dot within 140 px of text, no arrow end within 30 px of text, label box <= 60 px from its anchor point / ring / on() element), DWELL (t893u: every non-subtitle text fully visible >= max(1.2 s, 0.25 s/word + 0.6 s), in-animation excluded), CHURN (t893u: an exit / ticker change < 0.8 s from another text change of the same beat cluster). Legacy summary:  0 CUT, 0 OVERLAP (>4% of smaller bbox) among labels/props/subtitles (badges exempt, episode.json check_ignore pairs allowed), 0 UI (label/prop bbox below y=1500 or in the right action-button column x>990,y>880), 0 STATIC (cam or gfx still >3.5 s, OF thresholds; MOTION.md), 0 REGION_MARK, 0 BEAT_SYNC (rate>=2.5/10s, sync>=0.70), declutter (t875u): 0 CLUTTER (>3 text labels on screen), 0 NUMBERS (>1 big number), 0 WORDS (label >3 words), 0 STALE (label past the end of the next narration line), 0 DUPBADGE/DUPLABEL, 0 CHROME (series tag past 4 s)",issues=issues,blocking=hard),open(f"{WK}/check.json","w"),indent=1)
        return not hard,f"{len(issues)} issue(s), {len(hard)} blocking"+(f": {hard[:4]}" if hard else "")
    def v_render():
        if run(["nice","-n","10","python3","scenes.py","render",str(nw)],HERE,LOG): return False,"render failed"
        return os.path.exists(f"{WK}/video.mp4"),"video.mp4"
    def v_mix():
        if run(["nice","-n","10","/usr/bin/python3",MIX,WK],HERE,LOG): return False,"mixkit failed"
        mi=json.load(open(f"{WK}/mixinfo.json")); return abs(mi["I"]+17)<0.5,f"I={mi['I']} LUFS TP={mi['TP']}"
    info={}
    def v_mux():
        SI=json.load(open(f"{WK}/scene_info.json")); info.update(SI); out=f"{EPD}/{slug}.mp4"; os.makedirs(f"{EPD}/thumb",exist_ok=True)
        if run(["ffmpeg","-v","error","-y","-i",f"{WK}/video.mp4","-i",f"{WK}/mix.wav","-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-b:a","256k","-ar","48000","-t",str(SI["total"]),"-movflags","+faststart",out],HERE,LOG): return False,"mux failed"
        if run(["ffmpeg","-v","error","-y","-ss",str(SI.get("cover_t",0)),"-i",out,"-frames:v","1","-q:v","1",f"{EPD}/thumb/cover_{slug}.jpg"],HERE,LOG): return False,"cover export failed"
        p=json.loads(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration:stream=codec_type,width,height","-of","json",out],capture_output=True,text=True).stdout)
        dur=float(p["format"]["duration"]); info["duration"]=dur; info["mp4"]=out
        E=json.load(open(f"{HERE}/episode.json")); lo,hi=E.get("length",{}).get("min",10),E.get("length",{}).get("max",180)
        kinds=[s["codec_type"] for s in p["streams"]]; ok=lo<=dur<=hi and "audio" in kinds and any(s.get("height")==1920 for s in p["streams"])
        return ok,f"{dur:.2f}s (range {lo}-{hi}) streams={kinds}"
    def v_refgate():
        """t904u: measure the built mp4 with refmeasure.py (same method as the refs) and block on the ref-median thresholds"""
        r=subprocess.run(["nice","-n","10","python3",f"{TPL}/refmeasure.py","ours",slug,info["mp4"],"--out",f"{HERE}/refgate.json"],capture_output=True,text=True)
        open(LOG,"a").write(r.stdout+r.stderr); blk=[l[6:] for l in r.stdout.splitlines() if l.startswith("BLOCK ")]
        try:
            C=json.load(open(f"{WK}/check.json")); C["refgate"]=json.load(open(f"{HERE}/refgate.json")); C["blocking"]=C.get("blocking",[])+[f"(0.0, 'REFGATE', {x!r}, '')" for x in blk]
            json.dump(C,open(f"{WK}/check.json","w"),indent=1)
        except Exception as ex: blk.append(f"refgate merge failed: {ex}")
        m=[l for l in r.stdout.splitlines() if l.startswith("METRICS ")]
        return r.returncode==0 and not blk,(m[0][8:] if m else "")[:300]+(f" BLOCK: {blk}" if blk else "")
    def v_sheet():
        d=info["duration"]; ts=[0.0]+[round(d*(i+0.5)/11,2) for i in range(11)]
        code=f"import sys;sys.path.insert(0,'{TPL}');import engine as E;E.G['WK']='{WK}';E.sheet('{EPD}/qc_sheet_{slug}.jpg',{ts},src='{info['mp4']}')"
        return run(["python3","-c",code],HERE,LOG)==0,f"qc_sheet_{slug}.jpg (12 frames)"
    def v_layout():
        if run(["nice","-n","10","python3","scenes.py","layout"],HERE,LOG): return False,"layout failed"
        shutil.copy2(f"{WK}/layout.json",f"{HERE}/layout.json"); shutil.copy2(f"{WK}/check.json",f"{HERE}/check.json"); return True,"ggt/layout.json"
    def v_package():
        M=json.load(open(f"{EPD}/meta.json")); pk=dict(slug=slug,mp4=info["mp4"],cover=f"{EPD}/thumb/cover_{slug}.jpg",meta=f"{EPD}/meta.json",title=M["title"],duration=info["duration"],cover_t=info.get("cover_t",0.0),note="thumbnail is NOT set via API; cover = video frame at cover_t (set in Studio if wanted)")
        json.dump(pk,open(f"{EPD}/package.json","w"),indent=1,ensure_ascii=False); return True,"package.json"
    def v_cleanup():
        fr=0
        for p in glob.glob(f"{WK}/parts")+glob.glob(f"{WK}/video.mp4")+glob.glob(f"{WK}/mix.wav")+glob.glob(f"{WK}/music_src*.wav"):
            if os.path.isdir(p): fr+=sum(os.path.getsize(os.path.join(a,f)) for a,_,fs in os.walk(p) for f in fs); shutil.rmtree(p)
            else: fr+=os.path.getsize(p); os.remove(p)
        return True,f"freed {fr/1e6:.0f} MB"
    ok=True
    for n,fn in [("validate",v_validate),("tts",v_tts),("check",v_check),("render",v_render),("mix",v_mix),("mux",v_mux),("refgate",v_refgate),("sheet",v_sheet),("layout",v_layout),("package",v_package),("cleanup",v_cleanup)]:
        if not stage(n,fn): ok=False; break
    ru=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss; rs=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    S.update(ok=ok,mp4=info.get("mp4"),duration=info.get("duration"),hero_cover_t=info.get("cover_t",0.0),cover=f"{EPD}/thumb/cover_{slug}.jpg" if ok else None,
             wall_s=round(time.time()-t0,1),peak_rss_mb=round(max(ru,rs)/1024),log=LOG,finished=time.strftime("%Y-%m-%d %H:%M:%S %Z"))
    json.dump(S,open(f"{HERE}/build_summary.json","w"),indent=1); print(json.dumps(dict(ok=ok,wall_s=S["wall_s"],peak_rss_mb=S["peak_rss_mb"],mp4=S["mp4"],duration=S["duration"])))
    return 0 if ok else 1
if __name__=="__main__": sys.exit(main(sys.argv))
