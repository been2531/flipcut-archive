"""fc_spec — declarative episode spec (JSON) -> GGT episode.  Stage 1 + 5 of flipcut.py (spec, timeline/actor build).

An episode folder needs only:  lines.json (script), ggt/episode.json (this spec), ggt/ep_ggt.py (3-line shim):
    import sys; sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
    import fc_spec; globals().update(fc_spec.load(__file__))
    if __name__=="__main__": fc_spec.run(globals())
Spec value mini-language (inside actor args / camera / extra_sfx):
    "@NAME"            named point / spline / ring set from "points" / "splines" / "rings"
    "=EXPR" or t0/t1   time: a:L02+0.7 | b:L01-0.15 | w:L08:12+0.25 | on:L03:6(+d, default lead) | TOT-0.08 | 1.25
    [scalars]          -> tuple (colours, ("scr",x,y), (line,word)); nested lists stay lists
See MODULES.md for the full schema and episode.json of kourou-rocket for a worked example."""
import os, sys, re, json
TPL = os.path.dirname(os.path.abspath(__file__))
if TPL not in sys.path: sys.path.insert(0, TPL)

_TRE = re.compile(r"^(a|b|w|on|TOT)(?::([A-Za-z0-9_]+))?(?::(\d+))?([+-]\d*\.?\d+)?$")

def time_fn(TL, lead):
    def T(x):
        if isinstance(x, (int, float)): return float(x) if isinstance(x, float) else x
        s = x[1:] if x.startswith("=") else x
        try: return float(s)
        except ValueError: pass
        m = _TRE.match(s.replace(" ", ""))
        if not m: raise ValueError(f"bad time expression {x!r}")
        kind, line, idx, off = m.groups()
        d = float(off) if off else None
        if kind == "TOT": return TL.total + d if d is not None else TL.total
        if kind == "a": return TL.a(line) + (d if d is not None else 0.0)
        if kind == "b": return TL.b(line) + (d if d is not None else 0.0)
        if kind == "w": return TL.w(line, int(idx)) + (d if d is not None else 0.0)
        if kind == "on": return TL.w(line, int(idx)) + (d if d is not None else lead)
    return T

def _scalar(v): return not isinstance(v, (list, dict)) and not hasattr(v, "shape")

def resolver(named, T):
    def R(v):
        if isinstance(v, str):
            if v.startswith("@"): return named[v[1:]]
            if v.startswith("="): return T(v)
            return v
        if isinstance(v, dict): return {k: R(x) for k, x in v.items()}
        if isinstance(v, list):
            r = [R(x) for x in v]
            return tuple(r) if all(_scalar(x) for x in r) else r
        return v
    return R

def load(ep_file, spec_path=None):
    """build everything the old hand-written ep_ggt.py module exposed (ep, TL, TOT, SEGS, cam, A, THUMB, FOCUS, ...)."""
    HERE = os.path.dirname(os.path.abspath(ep_file))
    spec_path = spec_path or os.path.join(HERE, "episode.json")
    S = json.load(open(spec_path))
    import gt, ggt_kit as K, ggt_motion as GM, ggt_fx as FX, ggt_sprites as GS, ggt_cinema_skills as CS, icons_hf
    import fc_actors as FA, fc_geo as G
    from epkit import Timeline
    gr = S.get("grade", {})
    if gr.get("lut"): K.make_lut_grade(*gr["lut"])
    if gr.get("name"): gt.M.set_grade(gr["name"])
    if gr.get("preclean"): gt.M.set_preclean(dict(gr["preclean"]))
    if S.get("icons_hf", True): icons_hf.enable(); icons_hf.enable_lib()
    K.set_captions(S.get("captions_style", "ggt"))
    TLK = dict(S["tlk"]); TL = Timeline(HERE, **TLK); lead = S.get("lead", -0.08); T = time_fn(TL, lead)
    # ---- geometry
    named = {}
    for k, p in S.get("points", {}).items(): named[k] = tuple(p)
    for k, r in S.get("rings", {}).items(): named[k] = G.iso_rings(r["iso"], r.get("lon"), r.get("lat"))
    for k, sp in S.get("splines", {}).items():
        pts = [named[p[1:]] if isinstance(p, str) else tuple(p) for p in sp["pts"]]
        named[k] = G.catmull(pts, n_seg=sp.get("n_seg", 8))
    R = resolver(named, T)
    # ---- camera
    cs = S["camera"]; views = {k: G.V(*v) for k, v in cs.get("views", {}).items()}
    def VW(v): return views[v] if isinstance(v, str) else G.V(*v)
    U0 = VW(cs["start"])
    SEGS = [(T(a), T(b), VW(v), kind) for a, b, v, kind in cs["segs"]]
    cam = GM.EaseCam(U0, SEGS, loop=cs.get("loop", True))
    # ---- actors
    mods = dict(GS=GS, GM=GM, FX=FX, CS=CS, K=K, gt=gt)
    A = []; aliases = {}
    for e in S["actors"]:
        typ = e["type"]
        if "." in typ: m, c = typ.split(".", 1); cls = getattr(mods[m], c)
        else: cls = FA.REGISTRY[typ]
        if e.get("as"):
            key = (typ, e["as"])
            if key not in aliases: aliases[key] = FA.named(e["as"], cls, **e.get("class_attrs", {}))
            cls = aliases[key]
        args = [R(x) for x in e.get("args", [])]; kw = {k: R(v) for k, v in e.get("kw", {}).items()}
        A.append(cls(T(e["t0"]), T(e["t1"]), *args, **kw))
    for n in S.get("roll_shapes", []): K.ROLL_SHAPES.add(n)
    # ---- episode
    E = S["episode"]; LAYERS = [tuple(l) for l in S["layers"]]; CAPS = S["caps"]
    if S.get("caps_verbatim", True): gt.cap_chunks = lambda caps, maxw=5: caps
    extra = [(T(t), n, d) for t, n, d in E.get("extra_sfx", [])]
    sfx = (CS.build_ggt_sfx(TL, SEGS, A) if E.get("auto_sfx", True) else []) + extra
    ep = K.GlobeEpisode(S["slug"], HERE, LAYERS, cam, A, caps=CAPS, music=E["music"], extra_sfx=sfx,
                        flashes=[(T(t), v) for t, v in E.get("flashes", [])], transitions=E.get("transitions", []), vign=E.get("vign", 0.22),
                        auto_flash=E.get("auto_flash", False), build_dir=E.get("build_dir", "build_ggt"), blurs=S.get("blurs", []), **TLK)
    th = dict(S.get("thumb", {}))
    if "view" in th: th["view"] = tuple(th["view"])
    ns = dict(TRACK=S.get("track", "geo"), COUNTRY=S.get("country"), DIRECT_OPEN=S.get("direct_open", True), LENGTH_WHY=S.get("length_why", ""),
              OPENING_STYLE=S.get("opening_style"), TLK=TLK, TL=TL, TOT=TL.total, LEAD=lead, SEGS=SEGS, cam=cam, U0=U0, A=A,
              DECL=[tuple(d) for d in S.get("decl", [])], FOCUS=S.get("focus", {}), HERO=_hero(S.get("hero")), PAYOFF=S.get("payoff"),
              PLACES=S.get("places", []), HISTORY=S.get("history", {}), IMAGERY_YEAR=S.get("imagery_year"), CAPS=CAPS,
              CLOUD_OK=S.get("cloud_ok", {}), COVER_OK=S.get("cover_ok", {}), LAYERS=LAYERS, BLURS=S.get("blurs", []), ep=ep, THUMB=th,
              SPEC=S, SPEC_PATH=spec_path, NAMED=named, HERE=HERE, EPD=os.path.dirname(HERE),
              a=lambda L, d=0.0: TL.a(L) + d, b=lambda L, d=0.0: TL.b(L) + d, w=lambda L, i, d=0.0: TL.w(L, i) + d,
              on=lambda L, i, d=lead: TL.w(L, i) + d)
    if S.get("sharp_ok") is not None: ns["SHARP_OK"] = S["sharp_ok"]
    ns.update(named)
    return ns

def _hero(h):
    if not h: return h
    h = dict(h)
    if isinstance(h.get("exempt"), list): h["exempt"] = tuple(h["exempt"])
    return h

def spec_text_for_gates(S):
    """python source synthesised from the spec so preflight's source-text gates (font floor, photo count, tofu, banned
    tokens) see what the spec draws.  Only visual fields (actors, caps, thumb) - not upload metadata."""
    out = ["# ---- spec-derived (fc_spec.spec_text_for_gates)"]
    strings = []
    def walk(v):
        if isinstance(v, str): strings.append(v)
        elif isinstance(v, dict):
            for k, x in v.items():
                if k in ("size",) and isinstance(x, (int, float)): out.append(f'_font("Fredoka",700,{int(x)})')
                walk(x)
        elif isinstance(v, list):
            for x in v: walk(x)
    walk(S.get("actors", [])); walk(S.get("caps", {})); walk(S.get("thumb", {}).get("text", []))
    for e in S.get("actors", []):
        ph = e.get("kw", {}).get("photo")
        if isinstance(ph, dict) and ph.get("file"):
            out.append(f'archival_sticker("{ph["file"]}"{", circle=True" if ph.get("circle") else ""})')
        if e["type"] in ("ShipVoyageFX",) and isinstance(e.get("kw", {}).get("count"), dict):
            out.append(f'_font("Fredoka",700,{int(e["kw"]["count"].get("size", 62))})')
    out.append("_SPEC_STRINGS = " + json.dumps(strings, ensure_ascii=False))
    return "\n".join(out) + "\n"

def run(ns):
    import gt
    gt.run(ns["ep"])
