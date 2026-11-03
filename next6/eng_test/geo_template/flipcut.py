#!/usr/bin/env python3
"""flipcut.py — ONE entry point for the whole FlipCut GGT episode pipeline (stage graph in MODULES.md).

    python3 geo_template/flipcut.py build <slug> [--release] [--sync] [--force STAGE[,STAGE]] [--only STAGE[,..]] [--from STAGE]
    /workspace/venv-map/bin/python geo_template/flipcut.py status <slug>
    /workspace/venv-map/bin/python geo_template/flipcut.py clean <slug> [--purge-cache]
    flipcut.py lessons                                   print the lessons ledger (LESSONS.json)
    flipcut.py add-lesson --quote "<user words>" --rule "<rule>" --enforce preflight:<gate>|actor:<module>|review:<item> [--ref tNNNu]
    flipcut.py lib [list]                                hero_lib registry (approved first)
    flipcut.py lib promote <id> [--by "중현 님 tNNNu"]     candidate -> approved (only after 중현 님 approves)

Stages (each cached by an input hash; unchanged inputs are skipped):
   spec -> tts -> maps -> assets -> build -> thumb -> preflight -> render -> mix -> qc -> meta -> package -> cleanup -> sync
Per-stage seconds + cache hits go to country/<slug>/ggt/qc/flipcut_stages.json.  Never uploads or schedules anything."""
import os, sys, json, time, hashlib, subprocess, shutil, glob
os.environ.setdefault("OMP_NUM_THREADS", "1")
TPL = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TPL)
from fc_paths import FLIPCUT_ROOT, ENG_TEST, FC_CACHE, FLIPCUT_SYNC, VENV_MAP, VENV_KOKORO

ROOT = ENG_TEST
PY_MAP = VENV_MAP
PY_KOKORO = VENV_KOKORO
if __name__ == "__main__" and os.path.exists(PY_MAP) and not os.environ.get("FC_REEXEC"):
    try: import skia  # noqa: F401
    except ImportError: os.environ["FC_REEXEC"] = "1"; os.execv(PY_MAP, [PY_MAP] + sys.argv)   # `python3 flipcut.py ...` works too: hop into the render venv
STAGES = ["spec", "tts", "maps", "assets", "build", "fastcheck", "factcheck", "thumb", "preflight", "render", "mix", "qc", "meta", "package", "cleanup", "sync"]
PROD_TIME_LOG = f"{TPL}/PROD_TIME_LOG.json"
PREFLIGHT_CODE = ("preflight.py", "fc_capgate.py", "fc_zoomfit.py", "fc_keepout.py", "fc_place.py", "fc_layout.py")

def H(*parts):
    h = hashlib.sha1()
    for p in parts:
        if isinstance(p, (bytes, bytearray)): h.update(p)
        else: h.update(json.dumps(p, sort_keys=True, default=str).encode())
    return h.hexdigest()

def fsig(*paths):
    return [(p, os.path.getsize(p), int(os.path.getmtime(p))) if os.path.exists(p) else (p, None) for p in paths]

def code_sig():
    fs = sorted(glob.glob(f"{TPL}/*.py")) + [f"{ROOT}/remake/geo3d/epkit.py", f"{ROOT}/remake/b1v3/mapr3.py", f"{ROOT}/remake/geo3d/mixkit.py", f"{ROOT}/remake/geo3d/mixkit2.py"]
    return H(*[open(f, "rb").read() for f in fs if os.path.exists(f)])

def preflight_sig():
    return H(*[open(f"{TPL}/{n}", "rb").read() for n in PREFLIGHT_CODE if os.path.exists(f"{TPL}/{n}")])

def maps_sig(layers):
    import mapr3 as M
    return H(layers, fsig(*[f"{M.M3}/{n}.jpg" for n, *_ in layers]))

class Pipeline:
    def __init__(s, slug, opts):
        s.slug = slug; s.o = opts
        s.EPD = f"{ROOT}/country/{slug}"; s.HERE = f"{s.EPD}/ggt"; s.SRC = f"{s.HERE}/ep_ggt.py"; s.SPEC = f"{s.HERE}/episode.json"
        s.B = f"{s.HERE}/build_ggt"; os.makedirs(f"{s.HERE}/qc", exist_ok=True)
        s.state_p = f"{s.HERE}/qc/flipcut_stages.json"
        s.state = json.load(open(s.state_p)) if os.path.exists(s.state_p) else {}
        s.ns = None; s.report = []
    # -------------------------------------------------------------- helpers
    def save(s): json.dump(s.state, open(s.state_p, "w"), indent=1)
    def cached(s, stage, key):
        st = s.state.get(stage, {})
        return (stage not in s.o["force"]) and st.get("key") == key and st.get("ok")
    def done(s, stage, key, dt, ok=True, **info):
        s.state[stage] = dict(key=key, ok=ok, seconds=round(dt, 2), at=time.strftime("%Y-%m-%d %H:%M:%S %Z"), **info); s.save()
        s.report.append((stage, round(dt, 2), "ok" if ok else "FAIL", info.get("note", "")))
        print(f"[{stage:9s}] {'ok ' if ok else 'FAIL'} {dt:7.2f}s  {info.get('note','')}", flush=True)
        if not ok: raise SystemExit(f"stage {stage} failed: {info}")
    def skip(s, stage):
        st = s.state.get(stage, {}); s.report.append((stage, 0.0, "cached", st.get("note", "")))
        print(f"[{stage:9s}] cached (inputs unchanged)", flush=True)
    def load_ns(s):
        if s.ns is None:
            import importlib.util
            os.chdir(s.HERE); sys.argv = [s.SRC]
            spec = importlib.util.spec_from_file_location("ep_mod", s.SRC); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
            s.ns = vars(m)
            s.ns.setdefault("HERE", s.HERE); s.ns.setdefault("EPD", s.EPD)
        return s.ns
    # -------------------------------------------------------------- stages
    def st_spec(s):
        t = time.time(); key = H(fsig(s.SRC, s.SPEC, f"{s.HERE}/lines.json"))
        if s.cached("spec", key): return s.skip("spec")
        assert os.path.exists(s.SRC) and os.path.exists(f"{s.HERE}/lines.json"), "need ggt/ep_ggt.py + ggt/lines.json"
        note = "declarative episode.json" if os.path.exists(s.SPEC) else "legacy hand-written ep_ggt.py"
        if os.path.exists(s.SPEC):
            S = json.load(open(s.SPEC))
            for k in ("slug", "tlk", "camera", "actors", "layers", "caps", "episode"): assert k in S, f"episode.json missing '{k}'"
            note += f" ({len(S['actors'])} actors)"
        s.done("spec", key, time.time() - t, note=note)
    def st_tts(s):
        """SAFE text-hash cache. Lines with NO audio are synthesised. Existing (approved) takes are NEVER re-voiced
        automatically: a text/hash mismatch only warns. Re-voice explicitly with --force tts (all stale) or --force tts:L03.
        Locked scripts (lines.json locked:true) refuse --force tts unless --unlock (lean pipeline C5)."""
        t = time.time()
        import fc_lines as _FL
        script_locked, lines = _FL.load_lines(f"{s.HERE}/lines.json")
        try:
            _S = json.load(open(s.SPEC))
            tts_speed = float(_S["tts_speed"]) if _S.get("tts_speed") is not None else float(_S.get("episode", {}).get("tts_speed", 1.10))
        except Exception:
            tts_speed = 1.10
        PR = json.load(open(f"{TPL}/pronunciations.json")) if os.path.exists(f"{TPL}/pronunciations.json") else {}
        info = json.load(open(f"{s.HERE}/tts/takes.json")) if os.path.exists(f"{s.HERE}/tts/takes.json") else {}
        missing, drift = [], []
        migrated = False
        for k, txt in lines.items():
            used = None
            for pn, pe in PR.items():
                if isinstance(pe, dict) and pe.get("tts") and pn.lower() in txt.lower() and pe["tts"] != pn: used = pe["tts"]
            h = _FL.tts_line_hash(txt, used, tts_speed)
            leg = _FL.tts_line_hash_legacy(txt, used)
            if not os.path.exists(f"{s.HERE}/tts/{k}_c.wav"):
                missing.append(k)
            elif info.get(k, {}).get("hash") not in (h, leg):
                drift.append(k)
            elif info.get(k, {}).get("hash") == leg:
                prev_sp = float(info.get(k, {}).get("speed", tts_speed))
                if abs(prev_sp - tts_speed) < 1e-3:
                    info[k] = dict(info[k], hash=h, speed=tts_speed)
                    migrated = True
                else:
                    drift.append(k)
        if migrated:
            json.dump(info, open(f"{s.HERE}/tts/takes.json", "w"), indent=1)
            drift = []
            for k, txt in lines.items():
                used = None
                for pn, pe in PR.items():
                    if isinstance(pe, dict) and pe.get("tts") and pn.lower() in txt.lower() and pe["tts"] != pn:
                        used = pe["tts"]
                if info.get(k, {}).get("hash") != _FL.tts_line_hash(txt, used, tts_speed):
                    drift.append(k)
        forced = [f for f in s.o["force"] if f == "tts" or f.startswith("tts:")]
        if script_locked and forced and not s.o.get("unlock"):
            print("[tts      ] FAIL script locked — use --unlock to re-voice after lock", flush=True)
            return s.done("tts", "", time.time() - t, ok=False, note="locked script")
        redo = list(missing)
        if "tts" in forced: redo += [k for k in drift if not info.get(k, {}).get("pinned")] + [k for k in drift if info.get(k, {}).get("pinned")]
        redo += [f.split(":", 1)[1] for f in forced if ":" in f]
        redo = [k for k in dict.fromkeys(redo) if k in lines]
        if drift and not redo: print(f"[tts      ] WARN text changed since synthesis for {drift}; keeping existing approved takes (use --force tts:<L> to re-voice)", flush=True)
        key = H(lines, round(tts_speed, 3), fsig(*[f"{s.HERE}/tts/{k}_c.wav" for k in lines]))
        if not redo and s.cached("tts", key): return s.skip("tts")
        if redo:
            print(f"[tts      ] synthesising {redo} (max 2 takes, WER<=0.15, speed={tts_speed})", flush=True)
            os.environ["FC_TTS_SPEED"] = str(tts_speed)
            os.environ["FC_TTS_MAX_TAKES"] = "2"
            bk = f"{s.HERE}/tts/_prev_{time.strftime('%m%d_%H%M%S')}"; os.makedirs(bk, exist_ok=True)
            for f in os.listdir(f"{s.HERE}/tts"):
                if f.endswith((".wav", ".json")): shutil.copy2(f"{s.HERE}/tts/{f}", bk)
            for k in redo:   # takes_nolock re-voices any hash mismatch it is given -> give it only `redo`, and drop their hash
                info.pop(k, None)
            json.dump(info, open(f"{s.HERE}/tts/takes.json", "w"), indent=1)
            sub = f"{s.HERE}/tts/_redo_lines.json"; json.dump({k: lines[k] for k in redo}, open(sub, "w"), indent=1)
            subprocess.run([PY_KOKORO, f"{ROOT}/tools/takes_nolock.py", s.HERE, sub], check=True, cwd=s.HERE)
            os.remove(sub); key = H(lines, round(tts_speed, 3), fsig(*[f"{s.HERE}/tts/{k}_c.wav" for k in lines]))
        if redo or "wordalign" in s.o["force"] or not os.path.exists(f"{s.HERE}/tts/words.json"):
            try:
                import fc_wordalign as WA
                WA.align_episode(s.HERE, lines)
            except Exception as e:
                print(f"[tts      ] WARN wordalign: {e} (timeline uses proportional fallback)", flush=True)
        info = json.load(open(f"{s.HERE}/tts/takes.json")) if os.path.exists(f"{s.HERE}/tts/takes.json") else {}
        wer_warn = [k for k in lines if info.get(k, {}).get("wer_warn")]
        note = f"{len(lines)} lines, re-voiced={redo}, text-drift kept={[k for k in drift if k not in redo]}"
        if wer_warn:
            note += f", WER>{0.15} kept best take (warn): {wer_warn}"
        s.done("tts", key, time.time() - t, note=note)
    def st_maps(s):
        """mosaics must exist; graded + feathered layers are cached as raw .npy (mapr3 LCACHE) keyed by layer/grade/mtime."""
        t = time.time(); ns = s.load_ns(); import mapr3 as M
        miss = [n for n, *_ in ns["LAYERS"] if not os.path.exists(f"{M.M3}/{n}.jpg")]
        if miss: return s.done("maps", "", time.time() - t, ok=False, note=f"missing mosaics {miss}: fetch them first (MAP_FORMAT.md)")
        key = maps_sig(ns["LAYERS"])
        if s.cached("maps", key) and all(os.path.exists(M._layer_key(n, fe)) for n, a, b, fe in ns["LAYERS"]): return s.skip("maps")
        if hasattr(M, "prewarm_layer_cache"):
            M.prewarm_layer_cache()
        else:
            M.layers()
        s.done("maps", key, time.time() - t, note=f"{len(ns['LAYERS'])} layers graded+cached")
    def st_assets(s):
        t = time.time(); ns = s.load_ns(); import fc_assets
        r = fc_assets.check(ns.get("SPEC") or {}); fc_assets.warm(ns["ep"])
        s.done("assets", H(r), time.time() - t, ok=r["ok"], note=f"{len(r['used'])} assets, missing={r['missing']}")
    def st_build(s):
        t = time.time(); ns = s.load_ns()
        lay = f"{s.HERE}/qc/layout.json"
        note = f"{len(ns['ep'].actors)} actors, TOT={ns['TOT']:.2f}s, {ns['ep'].tl.nframes} frames"
        if os.path.exists(lay):
            note += ", layout.json"
        s.done("build", H(ns["TOT"]), time.time() - t, note=note)
    def st_fastcheck(s):
        t = time.time()
        r = subprocess.run([PY_MAP, f"{TPL}/preflight_fast.py", s.SRC], capture_output=True, text=True, cwd=s.HERE)
        ok = r.returncode == 0
        if not ok:
            print(r.stdout[-3000:])
        s.done("fastcheck", "", time.time() - t, ok=ok, note="PASS" if ok else "FAIL")
    def st_factcheck(s):
        """(lesson t689u) FACTCHECK.json must exist and every claim be verified/approx/fixed with a source URL; --release FAILs otherwise,
        a draft build only warns."""
        t = time.time(); import fc_factcheck as FC
        ok, fails, rep = FC.check(s.HERE, s.EPD, release=s.o["release"])
        for f in fails: print("   " + f)
        if not ok and not s.o["release"]: return s.done("factcheck", "", time.time() - t, ok=True, note=f"WARN draft: {len(fails)} issue(s) - --release would FAIL; {rep.get('by_verdict')}")
        s.done("factcheck", "", time.time() - t, ok=ok, note=f"{rep.get('claims', 0)} claims {rep.get('by_verdict')}" + ("" if ok else f"; {len(fails)} issue(s)"), fails=fails[:12])
    def st_thumb(s):
        t = time.time(); ns = s.load_ns(); import fc_post
        r = fc_post.thumb(ns, force="thumb" in s.o["force"])
        s.done("thumb", H(fsig(r["path"])), time.time() - t, note=f"{r['status']} {os.path.basename(r['path'])} {r['bytes']//1024} KB")
    def st_preflight(s):
        t = time.time(); rel = s.o["release"]
        key = H(preflight_sig(), fsig(s.SRC, s.SPEC, f"{s.HERE}/lines.json", f"{s.EPD}/meta.json", f"{s.EPD}/thumb/thumb_{s.slug}.jpg",
                                       f"{s.HERE}/tts/words.json", f"{s.HERE}/tts/takes.json", *sorted(glob.glob(f"{s.HERE}/tts/L*_c.wav"))), rel)
        if s.cached("preflight", key): return s.skip("preflight")
        r = subprocess.run([PY_MAP, f"{TPL}/preflight.py", s.SRC] + (["--release"] if rel else []), capture_output=True, text=True, cwd=s.HERE)
        ok = "PREFLIGHT PASS" in r.stdout
        fails = [l for l in r.stdout.splitlines() if l.startswith("FAIL ") or (l.startswith("[") and "FAIL" in l)][:12]
        if not ok:
            print(r.stdout[-4000:])
            if r.stderr.strip():
                print(r.stderr[-4000:], file=sys.stderr)
            if not fails and "PREFLIGHT FAIL" not in r.stdout:
                tail = (r.stdout + "\n" + r.stderr).strip()[-6000:]
                fails = [tail[-800:] if tail else "preflight produced no verdict (see stdout/stderr above)"]
        if ok and rel: s.log_staging()
        s.done("preflight", key, time.time() - t, ok=ok, note=("PASS" if ok else "FAIL") + (" (--release)" if rel else ""), fails=fails)
    def log_staging(s):
        """(t690u) record this episode's hero staging in STAGING_LOG.json (replaces its previous entry)."""
        try:
            pj = json.load(open(f"{s.HERE}/qc/preflight.json")); sh = pj.get("staging", {}).get("shots", [])
            L = json.load(open(f"{TPL}/STAGING_LOG.json")); L["episodes"] = [e for e in L["episodes"] if e["episode"] != s.slug]
            S = json.load(open(s.SPEC)); tr = {q["tag"]: q for q in S.get("camera", {}).get("track", [])}
            L["episodes"].append(dict(episode=s.slug, date=time.strftime("%Y-%m-%d"), shots=[dict(tag=q[3], asset=q[2], preset=q[0], angle=q[1],
                                 grading=tr.get(q[3], {}).get("grading", "day"), livery=json.dumps(tr.get(q[3], {}).get("livery", "default"))) for q in sh]))
            json.dump(L, open(f"{TPL}/STAGING_LOG.json", "w"), indent=1, ensure_ascii=False)
        except Exception as e: print(f"   staging log: {e}")
    def st_render(s):
        t = time.time(); ns = s.load_ns(); import fc_render
        os.makedirs(s.B, exist_ok=True); st = fc_render.render_video(ns["ep"], s.B)
        s.done("render", "", time.time() - t, note=f"{st['rendered']}/{st['chunks']} chunks rendered ({st['skipped']} cached), EPJ={st['workers']}", stats=st)
    def len_ok(s, dur):
        """(t721u) per-episode length range from episode.json "length" {min,max}; default any Shorts length 10..180 s."""
        try: L = json.load(open(s.SPEC)).get("length") or {}
        except Exception: L = {}
        return float(L.get("min", 10.0)) <= dur <= float(L.get("max", 180.0))
    def st_mix(s):
        """voice + BGM + SFX mix (mixkit2, -17 LUFS) cached by its inputs; then mux."""
        t = time.time(); ns = s.load_ns(); ep = ns["ep"]; B = s.B
        ep.tl.dump(f"{B}/timeline.json"); json.dump(ep.sfx(), open(f"{B}/sfx.json", "w")); json.dump(ep.music, open(f"{B}/music.json", "w"))
        tl = json.load(open(f"{B}/timeline.json"))
        key = H(open(f"{B}/timeline.json", "rb").read(), open(f"{B}/sfx.json", "rb").read(), open(f"{B}/music.json", "rb").read(),
                fsig(*[f"{s.HERE}/tts/{k}_c.wav" for k in tl["lines"]], ep.music["file"]),
                open(f"{ROOT}/remake/geo3d/mixkit.py", "rb").read(), open(f"{ROOT}/remake/geo3d/mixkit2.py", "rb").read() if os.path.exists(f"{ROOT}/remake/geo3d/mixkit2.py") else b"")
        cdir = os.path.join(FC_CACHE, s.slug); os.makedirs(cdir, exist_ok=True); cmix = f"{cdir}/mix_{key[:16]}.wav"
        hit = os.path.exists(cmix) and "mix" not in s.o["force"]
        import fc_bgm as _BG
        _BG.ensure(ep.music["file"])
        if hit: shutil.copy2(cmix, f"{B}/mix.wav")
        else:
            subprocess.run(["/usr/bin/python3", f"{ROOT}/remake/geo3d/mixkit.py", B], check=True)
            for old in glob.glob(f"{cdir}/mix_*.wav"): os.remove(old)
            shutil.copy2(f"{B}/mix.wav", cmix)
        out = f"{s.HERE}/{s.slug}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{B}/video.mp4", "-i", f"{B}/mix.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
                        "-t", str(ep.tl.total), "-movflags", "+faststart", out], check=True)
        pr = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type", "-of", "json", out], capture_output=True, text=True)
        j = json.loads(pr.stdout); kinds = [x["codec_type"] for x in j["streams"]]; dur = float(j["format"]["duration"])
        mi = json.load(open(f"{B}/mixinfo.json")) if os.path.exists(f"{B}/mixinfo.json") else {}
        s.done("mix", key, time.time() - t, ok=("audio" in kinds and s.len_ok(dur)), note=f"{'cache hit' if hit else 'mixed'}; {dur:.2f}s, streams={kinds}, I={mi.get('I')} LUFS")
    def st_qc(s):
        t = time.time(); ns = s.load_ns(); import fc_post
        r = fc_post.closeups(ns)
        s.done("qc", "", time.time() - t, note=", ".join(os.path.basename(x["path"]) for x in r) + " + 12-up sheet from preflight")
    def st_meta(s):
        t = time.time(); ns = s.load_ns(); import fc_post
        r = fc_post.meta(ns)
        s.done("meta", H(fsig(r["path"])), time.time() - t, ok=not r["missing"], note=f"{r['status']}; missing={r['missing']}; prepared only (no upload)")
    def st_package(s):
        t = time.time(); ns = s.load_ns(); import fc_post
        r = fc_post.package(ns); s.done("package", "", time.time() - t, note=" ".join(os.path.relpath(v, s.EPD) for v in r.values()))
    def st_cleanup(s):
        """standing rule: remove build_ggt/parts, video.mp4, mix.wav after every render (chunk/mix caches live in .fc_cache, LRU-capped)."""
        t = time.time(); freed = 0
        for p in (f"{s.B}/parts", f"{s.B}/video.mp4", f"{s.B}/mix.wav"):
            if os.path.isdir(p): freed += sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(p) for f in fs); shutil.rmtree(p)
            elif os.path.exists(p): freed += os.path.getsize(p); os.remove(p)
        import fc_render; pc = fc_render.prune_cache()
        s.done("cleanup", "", time.time() - t, note=f"freed {freed/1e6:.0f} MB; render cache {pc['cache_gb']} GB")
    def st_sync(s):
        t = time.time()
        if not s.o["sync"]: s.report.append(("sync", 0.0, "skipped", "pass --sync")); print("[sync     ] skipped (pass --sync)"); return
        r = subprocess.run(["bash", FLIPCUT_SYNC], capture_output=True, text=True)
        ok = "pushed to github.com" in r.stdout or "no file changes" in r.stdout
        s.done("sync", "", time.time() - t, ok=ok, note=" | ".join(l for l in r.stdout.splitlines() if "pushed" in l or "committed" in l or "ERROR" in l)[:200])
    # -------------------------------------------------------------- driver
    def run(s):
        sel = STAGES
        if s.o["only"]: sel = [x for x in STAGES if x in s.o["only"]]
        elif s.o["from"]: sel = STAGES[STAGES.index(s.o["from"]):]
        t0 = time.time()
        for st in sel: getattr(s, "st_" + st)()
        tot = time.time() - t0
        print(f"\n== flipcut build {s.slug}: {tot:.1f}s")
        for st, dt, stat, note in s.report: print(f"   {st:9s} {stat:7s} {dt:7.2f}s  {note}")
        s.state["_last_build"] = dict(total_s=round(tot, 1), stages=[dict(stage=a, s=b, status=c) for a, b, c, _ in s.report], at=time.strftime("%Y-%m-%d %H:%M:%S %Z")); s.save()
        try:
            log = json.load(open(PROD_TIME_LOG)) if os.path.exists(PROD_TIME_LOG) else {"builds": []}
            log.setdefault("builds", []).append(dict(slug=s.slug, total_s=round(tot, 1), release=s.o["release"], at=s.state["_last_build"]["at"],
                                                     stages=s.state["_last_build"]["stages"]))
            json.dump(log, open(PROD_TIME_LOG, "w"), indent=1)
        except Exception as e:
            print(f"PROD_TIME_LOG: {e}")

# ---------------------------------------------------------------- lessons ledger + hero_lib registry (lessons L018/L019)
LESSONS = f"{TPL}/LESSONS.json"; HERO_LIB = f"{TPL}/assets/hero_lib/HERO_LIB.json"
def lessons_md():
    J = json.load(open(LESSONS)); L = ["# FlipCut lessons ledger", "",
         "Generated from LESSONS.json by `flipcut.py add-lesson` - edit the JSON, not this file. enforcement: `preflight:<gate>` FAILs",
         "automatically, `actor:<module>` is embodied in shared code/defaults, `review:<item>` is checked by eye on the 12-up sheet.", "",
         "| id | date | rule | enforcement | quote |", "|---|---|---|---|---|"]
    for l in J["lessons"]: L.append(f"| {l['id']} | {l['date']} | {l['rule']} | `{l['enforcement']}` | {l['quote']} ({l.get('ref','')}) |")
    open(f"{TPL}/LESSONS.md", "w").write("\n".join(L) + "\n")
def print_lessons(short=True):
    if not os.path.exists(LESSONS): return
    J = json.load(open(LESSONS)); ls = J["lessons"]; byk = {}
    for l in ls: byk.setdefault(l["enforcement"].split(":")[0], []).append(l)
    print(f"== lessons ledger: {len(ls)} active ({', '.join(f'{k} {len(v)}' for k, v in byk.items())})")
    for l in ls: print(f"   {l['id']:6s} [{l['enforcement']}] {l['rule'] if not short else l['rule'][:96]}")
def add_lesson(argv):
    def o(n, d=None): return argv[argv.index(n) + 1] if n in argv else d
    q, r, e = o("--quote"), o("--rule"), o("--enforce")
    if not (q and r and e) or e.split(":")[0] not in ("preflight", "actor", "review"):
        print('need --quote "..." --rule "..." --enforce preflight:<gate>|actor:<module>|review:<item>'); return 2
    if e.startswith("preflight:") and f"[{e.split(':', 1)[1]}]" not in open(f"{TPL}/preflight.py").read():
        print(f"WARNING: preflight has no [{e.split(':', 1)[1]}] gate yet - preflight will FAIL until you add it (or use review:)")
    J = json.load(open(LESSONS)); n = 1 + max(int("".join(c for c in l["id"][1:4] if c.isdigit()) or 0) for l in J["lessons"])
    J["lessons"].append(dict(id=f"L{n:03d}", date=time.strftime("%Y-%m-%d"), ref=o("--ref", ""), quote=q, rule=r, enforcement=e))
    json.dump(J, open(LESSONS, "w"), indent=1, ensure_ascii=False); lessons_md(); print(f"added L{n:03d}; LESSONS.md regenerated"); return 0
def lib_cmd(argv):
    J = json.load(open(HERO_LIB)); it = J["items"]; sub = argv[2] if len(argv) > 2 else "list"
    if sub == "list":
        for k, v in sorted(it.items(), key=lambda kv: (kv[1]["status"] != "approved", kv[0])):
            print(f"  {v['status']:9s} {k:24s} {v['type']:16s} {v.get('actor', v.get('fn', '')):22s} min {v.get('min_px', '-')}px  eps={','.join(v.get('episodes', []))}  {v.get('use', '')}")
        return 0
    if sub == "promote" and len(argv) > 3:
        i = argv[3]
        if i not in it: print(f"no hero_lib item {i}"); return 2
        it[i]["status"] = "approved"; it[i]["approved"] = dict(at=time.strftime("%Y-%m-%d %H:%M %Z"), by=argv[argv.index("--by") + 1] if "--by" in argv else "")
        json.dump(J, open(HERO_LIB, "w"), indent=1, ensure_ascii=False); print(f"{i}: approved"); return 0
    print(__doc__); return 2
def print_hero_refs(spec_path):
    try:
        S = json.load(open(spec_path)); it = json.load(open(HERO_LIB))["items"]
        refs = [a["hero"] for a in S.get("actors", []) if a.get("hero")]
        if refs: print("== hero_lib refs: " + ", ".join(f"{r} ({it.get(r, {}).get('status', 'MISSING')})" for r in refs))
        appr = [k for k, v in it.items() if v["status"] == "approved" and k not in refs]
        if appr: print("   approved hero_lib items not used here (prefer them): " + ", ".join(appr))
    except Exception as e: print(f"   hero_lib: {e}")

def main(argv):
    if len(argv) >= 2 and argv[1] == "lessons": print_lessons(short=False); return 0
    if len(argv) >= 2 and argv[1] == "add-lesson": return add_lesson(argv)
    if len(argv) >= 2 and argv[1] == "lib": return lib_cmd(argv)
    if len(argv) >= 2 and argv[1] == "new":
        if len(argv) < 3:
            print("flipcut.py new <slug> --template countdown|whatif [--data data.yaml]"); return 2
        slug = argv[2]
        def _o(n):
            return argv[argv.index(n) + 1] if n in argv else None
        tmpl = _o("--template") or "countdown"
        data = _o("--data")
        epd = f"{ROOT}/country/{slug}"; ggt = f"{epd}/ggt"; os.makedirs(ggt, exist_ok=True)
        import fc_template as FT
        epj, lines = FT.expand(tmpl, data, slug)
        json.dump(epj, open(f"{ggt}/episode.json", "w"), indent=1, ensure_ascii=False)
        import fc_lines as _FL
        _FL.dump_lines(f"{ggt}/lines.json", lines, locked=bool(_o("--lock")))
        open(f"{ggt}/ep_ggt.py", "w").write(
            f'import sys; sys.path.insert(0,{TPL!r})\n'
            'import fc_spec; globals().update(fc_spec.load(__file__))\n'
            'if __name__=="__main__": fc_spec.run(globals())\n')
        print(f"created {epd} from template {tmpl}"); return 0
    if len(argv) < 3: print(__doc__); return 2
    cmd, slug = argv[1], argv[2]
    def opt(name):
        return argv[argv.index(name) + 1].split(",") if name in argv else []
    o = dict(release="--release" in argv, sync="--sync" in argv, unlock="--unlock" in argv, force=set(opt("--force")), only=set(opt("--only")), **{"from": (opt("--from") or [None])[0]})
    p = Pipeline(slug, o)
    if cmd == "build":
        print_lessons(); print_hero_refs(f"{ROOT}/country/{slug}/ggt/episode.json"); p.run()
    elif cmd == "status": print(json.dumps(p.state, indent=1))
    elif cmd == "clean":
        p.o["only"] = {"cleanup"}; p.run()
        if "--purge-cache" in argv: shutil.rmtree(os.path.join(FC_CACHE, slug), ignore_errors=True); print("purged cache")
    else: print(__doc__); return 2
    return 0

if __name__ == "__main__": sys.exit(main(sys.argv))
