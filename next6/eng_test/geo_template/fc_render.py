"""fc_render — incremental, fork-shared parallel renderer for GGT episodes (stage 6 of flipcut.py).

What it does differently from epkit's `all/video` (same frames, same encoder settings):
  * the parent process loads the episode, map layers and FX textures ONCE, then forks EPJ workers that inherit
    them copy-on-write (no 9x re-import / re-decode; lower peak RAM),
  * the timeline is cut into fixed-size chunks (CHUNK frames, default 120 = 4 s) instead of EPJ*3 slices, so chunk
    boundaries do not move when one beat changes,
  * every chunk gets a content signature (code hash + camera views + captions + post-FX + the params of every actor
    alive in the chunk + frame-0 thumbnail); chunks whose signature and file are unchanged are skipped
    -> editing one beat re-renders only the chunks that beat touches.
Usage (normally via flipcut.py or `ep_ggt.py all`):
    fc_render.render_video(ep, build_dir, P=3)      -> dict(stats)
Env: EPJ (workers, default 3, never more than 3 while other bots render), FC_CHUNK (frames), FC_FORCE=1 (ignore cache)."""
import os, sys, json, hashlib, time, math, subprocess, numpy as np

ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "15", "-pix_fmt", "yuv420p"]   # identical to epkit 'part'
TPL = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TPL)
from fc_paths import ENG_TEST as ROOT, FC_CACHE

# ------------------------------------------------------------------ signatures
def _stable(o, depth=0):
    """JSON-able, deterministic digest of an actor attribute (skia objects / callables -> type name only)."""
    if depth > 6: return "…"
    if o is None or isinstance(o, (bool, int, str)): return o
    if isinstance(o, float): return round(o, 6)
    if isinstance(o, np.ndarray): return "nd:" + hashlib.sha1(np.ascontiguousarray(o).tobytes()).hexdigest()[:12]
    if isinstance(o, (np.floating, np.integer)): return round(float(o), 6)
    if isinstance(o, (list, tuple)):
        if len(o) > 400: return "seq:" + hashlib.sha1(repr([_stable(x, depth + 1) for x in o]).encode()).hexdigest()[:12]
        return [_stable(x, depth + 1) for x in o]
    if isinstance(o, dict): return {str(k): _stable(v, depth + 1) for k, v in sorted(o.items(), key=lambda kv: str(kv[0]))}
    return "<" + type(o).__name__ + ">"

def actor_sig(a):
    d = {k: _stable(v) for k, v in sorted(vars(a).items()) if not k.startswith("_")}
    return hashlib.sha1((type(a).__module__ + "." + type(a).__name__ + json.dumps(d, sort_keys=True, default=str)).encode()).hexdigest()

# orchestration / QC modules that never change a pixel (so `flipcut.py build` and `ep_ggt.py all` share one chunk cache)
NON_PIXEL = {"flipcut", "fc_post", "fc_assets", "fc_render", "preflight", "qc_kit", "qc_gt", "compose", "opening_sig"}
def code_hash(extra_files=()):
    """hash of every loaded python module under eng_test (shared modules + the episode script) + extra files."""
    fs = set()
    for m in list(sys.modules.values()):
        f = getattr(m, "__file__", None) or ""
        if f.endswith(".py") and os.path.realpath(f).startswith(ROOT) and os.path.basename(f)[:-3] not in NON_PIXEL: fs.add(os.path.realpath(f))
    if sys.argv and sys.argv[0].endswith(".py"): fs.add(os.path.realpath(sys.argv[0]))
    h = hashlib.sha1()
    for f in sorted(fs) + sorted(extra_files):
        if os.path.exists(f):
            h.update(f.encode()); h.update(open(f, "rb").read())
    return h.hexdigest()

def _file_sig(p):
    return f"{p}:{os.path.getsize(p)}:{int(os.path.getmtime(p))}" if p and os.path.exists(p) else f"{p}:none"

def _thumb_path(ep):
    for tp in (os.path.join(os.path.dirname(ep.ep), "thumb", f"thumb_{ep.slug}.jpg"), os.path.join(ep.ep, "thumb", f"thumb_{ep.slug}.jpg")):
        if os.path.exists(tp): return tp
    return None

def chunk_sigs(ep, jobs, global_sig, fps):
    """one signature per (f0,f1) chunk."""
    import mapr3 as M
    layer_files = []
    for nm, *_ in M.LAYER_SPEC: layer_files += [_file_sig(f"{M.M3}/{nm}.jpg")]
    g = hashlib.sha1((global_sig + json.dumps(layer_files) + repr(M.LAYER_SPEC) + repr((M.GRADE, M.PRECLEAN)) + f"{ep.TOT}|{fps}|{ENC}|{ep.vign}").encode()).hexdigest()
    asig = [(float(getattr(a, "t0", -1e9) or -1e9), float(getattr(a, "t1", 1e9) if getattr(a, "t1", None) is not None else 1e9), actor_sig(a)) for a in ep.actors]
    thumb = _thumb_path(ep) if os.environ.get("EMBED_THUMB_FRAME0", "1") != "0" else None
    out = []
    for f0, f1 in jobs:
        ta, tb = f0 / fps, f1 / fps
        h = hashlib.sha1(g.encode())
        for fi in range(f0, f1):
            t = fi / fps
            v = ep.camk.view(t); h.update(np.round(np.asarray(v[:3], float), 7).tobytes())
            try: h.update(repr(ep.camk.style(t)).encode())
            except Exception: pass
            h.update(repr((ep.postfx(t), ep.shake(t), ep.blur(t), ep.tilt_at(t) if hasattr(ep, "tilt_at") else 0,
                           ep.globe_at(t) if hasattr(ep, "globe_at") else 0, ep.roll_at(t) if hasattr(ep, "roll_at") else 0)).encode())
        for c in ep.caps:
            if c["end"] + 0.1 >= ta and c["start"] - 0.1 <= tb: h.update(json.dumps(c, sort_keys=True, default=str).encode())
        for t0, t1, s in asig:          # actors alive in (or fading around) the chunk; 1.5 s margin covers fade-outs / springs
            if t0 - 1.5 <= tb and t1 + 1.5 >= ta: h.update(s.encode())
        if f0 == 0 and thumb: h.update(_file_sig(thumb).encode())
        out.append(h.hexdigest())
    return out

CACHE = FC_CACHE
CACHE_MAX_GB = float(os.environ.get("FC_CACHE_GB", "3"))
def chunk_dir(ep):
    """chunk cache lives OUTSIDE build_ggt so the standing cleanup rule (rm parts/video.mp4/mix.wav) keeps working."""
    return os.environ.get("FC_CHUNK_DIR") or f"{CACHE}/{ep.slug}/chunks"
def prune_cache():
    """LRU-prune the whole render cache to CACHE_MAX_GB (oldest-accessed episode chunk files first)."""
    fs = []
    for r, _, names in os.walk(CACHE):
        for n in names:
            p = os.path.join(r, n)
            try: fs.append((os.path.getatime(p), os.path.getsize(p), p))
            except OSError: pass
    fs.sort(); tot = sum(z for _, z, _ in fs); freed = 0
    while fs and tot > CACHE_MAX_GB * 1e9:
        _, z, p = fs.pop(0); os.remove(p); tot -= z; freed += z
    return dict(cache_gb=round(tot / 1e9, 3), freed_gb=round(freed / 1e9, 3))

def _auto_workers():
    """(perf t687u) 3 workers while ANOTHER render/build is running (shared box), else up to cores-3 (max 5): each worker ~1 GB RSS.
    (fix 2026-10-30) only real python processes count; our own ancestors/children and shell loops (e.g. a `while pgrep ...` RSS monitor
    whose command line merely contains 'flipcut.py build') are ignored - that false match pinned the hormuz render to EPJ=3."""
    try:
        anc = set(); p = os.getpid()
        while p > 1:
            anc.add(p); p = int(open(f"/proc/{p}/stat").read().rsplit(")", 1)[1].split()[1])
        others = []
        for d in os.listdir("/proc"):
            if not d.isdigit() or int(d) in anc: continue
            try:
                argv = open(f"/proc/{d}/cmdline", "rb").read().split(b"\0"); a0 = os.path.basename(argv[0].decode(errors="ignore"))
                st = open(f"/proc/{d}/stat").read().rsplit(")", 1)[1].split(); ppid = int(st[1])
            except Exception: continue
            if not a0.startswith("python") or ppid in anc: continue
            cmd = b" ".join(argv).decode(errors="ignore")
            if ("flipcut.py" in cmd and " build" in cmd) or "fc_render" in cmd or "render_video" in cmd or "stills.py" in cmd or "ep_ggt.py" in cmd:
                others.append(int(d))
        mem_gb = int(open("/proc/meminfo").read().split("MemAvailable:")[1].split()[0]) / 1e6
    except Exception: others, mem_gb = ["?"], 0
    if others: return 3
    return int(max(3, min(5, (os.cpu_count() or 4) - 3, int(mem_gb // 1.3))))
# ------------------------------------------------------------------ workers
_EP = None
def _render_chunk(job):
    f0, f1, out = job
    import mapr3 as M
    W, H, FPS = M.W, M.H, M.FPS
    th_bytes = None
    if f0 == 0 and os.environ.get("EMBED_THUMB_FRAME0", "1") != "0":
        tp = _thumb_path(_EP)
        if tp:
            from PIL import Image as _PIm
            th_bytes = np.asarray(_PIm.open(tp).convert("RGBA").resize((W, H), _PIm.LANCZOS), dtype=np.uint8).tobytes()
    tmp = out + ".tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"] + ENC + [tmp], stdin=subprocess.PIPE)
    t = time.time()
    for fi in range(f0, f1):
        if fi < 2 and th_bytes is not None: p.stdin.write(th_bytes)
        else: p.stdin.write(M.to_np(_EP.frame(fi / FPS)).tobytes())
    p.stdin.close(); rc = p.wait()
    if rc != 0: raise RuntimeError(f"ffmpeg failed for chunk {f0}-{f1}")
    os.replace(tmp, out)
    return (f0, f1, round(time.time() - t, 2))

def warm(ep):
    """load everything forked workers should share: map layers, typefaces, FX textures, sprites (one frame per actor window)."""
    import mapr3 as M
    for a in getattr(ep, "actors", []) or []:
        a._render_ep = ep
    if hasattr(M, "prewarm_layer_cache"):
        M.prewarm_layer_cache()
    M.layers()
    try:
        import ggt_cinema_skills as CS
        for fn in ("_get_kelvin_wake_frames", "_get_fx_textures", "_plasma_plume_frames", "_wake_noise"):
            if hasattr(CS, fn): getattr(CS, fn)()
    except Exception: pass
    try:
        import fc_assets; fc_assets.warm(ep)
    except Exception: pass

def render_video(ep, B, P=None, chunk=None, force=None):
    import mapr3 as M
    FPS = M.FPS
    P = int(P or os.environ.get("EPJ", "0") or 0) or _auto_workers(); chunk = int(chunk or os.environ.get("FC_CHUNK", "120"))
    force = force if force is not None else os.environ.get("FC_FORCE") == "1"
    N = ep.tl.nframes; PD = chunk_dir(ep); os.makedirs(PD, exist_ok=True)
    jobs = [(f0, min(N, f0 + chunk)) for f0 in range(0, N, chunk)]
    t0 = time.time()
    gsig = code_hash()
    sigs = chunk_sigs(ep, jobs, gsig, FPS)
    man_p = f"{PD}/manifest.json"
    man = json.load(open(man_p)) if os.path.exists(man_p) else {}
    todo, outs = [], []
    for (f0, f1), s in zip(jobs, sigs):
        o = f"{PD}/c{f0:05d}_{f1:05d}.mp4"; outs.append(o)
        if force or man.get(o) != s or not os.path.exists(o): todo.append((f0, f1, o))
    t_sig = time.time() - t0
    stats = dict(chunks=len(jobs), rendered=len(todo), skipped=len(jobs) - len(todo), sig_s=round(t_sig, 2), workers=P)
    if todo:
        global _EP
        _EP = ep; tw = time.time(); warm(ep); stats["warm_s"] = round(time.time() - tw, 2)
        if os.environ.get("FC_RENDER_PROFILE") == "1" and ep.tl.nframes > 0:
            import time as _time
            import skia as _skia
            import mapr3 as _M
            import gt as _gt
            _n = ep.tl.nframes
            _idx = sorted({int(round(x * (_n - 1))) for x in np.linspace(0, 1, 12)})
            _map_t = _act_t = _actors_t = 0.0
            _frame_base_t = _frame_post_t = _keepout_t = 0.0
            _by_type = {}
            import fc_keepout as _KO
            _KO._PROFILE_KO_S = 0.0
            for fi in _idx:
                t = fi / FPS
                surf = _skia.Surface(_M.W, _M.H)
                t0 = _time.time()
                _M.draw_base(surf.getCanvas(), ep.cam(t)[1])
                _map_t += _time.time() - t0
                t0 = _time.time()
                base = surf.makeImageSnapshot()
                cv = _skia.Surface(_M.W, _M.H).getCanvas()
                cv.drawImage(base, 0, 0)
                view = ep.cam(t)[1]
                for a in ep.actors:
                    if not (getattr(a, "t0", 0) <= t <= getattr(a, "t1", 0)):
                        continue
                    ta = _time.time()
                    try:
                        a.draw(cv, view, t)
                    except Exception:
                        pass
                    dt = _time.time() - ta
                    _by_type[type(a).__name__] = _by_type.get(type(a).__name__, 0.0) + dt
                    _actors_t += dt
                tb = _time.time()
                try:
                    _ko0 = _KO._PROFILE_KO_S
                    _b = ep.base(t)
                    _keepout_t += _KO._PROFILE_KO_S - _ko0
                    _frame_base_t += _time.time() - tb
                    tp = _time.time()
                    pf = ep.postfx(t)
                    _M.post(_b, int(t * FPS), pf.get("vign", 0.5), pf.get("sep", 0.0), pf.get("bright", 1.0), pf.get("flash", 0.0))
                    _frame_post_t += _time.time() - tp
                except Exception:
                    pass
                t0 = _time.time()
                ep.frame(t)
                _act_t += _time.time() - t0
            _enc_t = 0.0
            if todo:
                f0, f1, o = todo[0]
                prof = o + ".prof.mp4"
                t0 = _time.time()
                try:
                    _render_chunk((f0, min(f0 + 3, f1), prof))
                    _enc_t = _time.time() - t0
                finally:
                    try:
                        os.remove(prof)
                    except OSError:
                        pass
            stats["profile"] = dict(
                sample_frames=len(_idx),
                sample_indices=_idx,
                map_base_s=round(_map_t, 3),
                actors_draw_s=round(_actors_t, 3),
                episode_base_s=round(_frame_base_t, 3),
                episode_post_grade_s=round(_frame_post_t, 3),
                keepout_s=round(_keepout_t, 3),
                full_frame_s=round(_act_t, 3),
                by_actor_type={k: round(v, 3) for k, v in sorted(_by_type.items(), key=lambda kv: -kv[1])[:12]},
                encode_sample_s=round(_enc_t, 3),
            )
        os.environ.setdefault("OMP_NUM_THREADS", "1")
        import multiprocessing as mp
        tr = time.time()
        todo.sort(key=lambda j: -(j[1] - j[0]))
        with mp.get_context("fork").Pool(min(P, len(todo))) as pool:
            for f0, f1, dt in pool.imap_unordered(_render_chunk, todo):
                print(f"chunk {f0}-{f1} {dt}s", file=sys.stderr, flush=True)
        stats["render_s"] = round(time.time() - tr, 2)
        for (f0, f1), s, o in zip(jobs, sigs, outs): man[o] = s
        json.dump(man, open(man_p, "w"), indent=0)
    # drop stale chunk files from an older chunking / length
    for f in os.listdir(PD):
        p = os.path.join(PD, f)
        if f.endswith(".mp4") and p not in outs: os.remove(p)
    with open(f"{B}/concat.txt", "w") as f:
        for o in outs: f.write(f"file '{os.path.abspath(o)}'\n")
    tc = time.time()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{B}/concat.txt", "-c", "copy", f"{B}/video.mp4"], check=True)
    stats["concat_s"] = round(time.time() - tc, 2); stats["total_s"] = round(time.time() - t0, 2)
    stats.update(prune_cache())
    json.dump(stats, open(f"{B}/render_stats.json", "w"), indent=1)
    print("fc_render", json.dumps(stats), file=sys.stderr)
    return stats
