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
import numpy as np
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
            if v.startswith("flag:"):   # (2026-11-03) flag texture for gt.Cutout tex= (maps3/flags/Flag_of_<name>.png; licence in assets/archival/LICENSES.json)
                import ggt_kit as _K; return _K.flag("Flag_of_" + v[5:])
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
    from fc_constants import apply_style_defaults, set_episode_label_style
    S = apply_style_defaults(json.load(open(spec_path)))
    set_episode_label_style(S.get("label_style", "ggt3d" if S.get("style") != "lean2d" else "lean_map"))
    import gt, ggt_kit as K, ggt_motion as GM, ggt_fx as FX, ggt_sprites as GS, ggt_cinema_skills as CS, icons_hf
    import fc_actors as FA, fc_geo as G
    import fc_cross_section, fc_before_after, fc_same_scale_compare, fc_dot_density, fc_election, fc_cartoon_faces
    for _c in (fc_cross_section.CrossSectionFX, fc_before_after.BeforeAfterFX, fc_same_scale_compare.SameScaleCompareFX,
               fc_dot_density.DotDensityFX, fc_election.ElectionMapFX, fc_cartoon_faces.CartoonCountryFaceFX):
        FA.REGISTRY.setdefault(_c.__name__, _c)
    from epkit import Timeline
    # (t703u) shared ship preset - ONE line per episode: "ship_scale": "readable" | "readable_icon" | "true" | {"preset": ..., overrides}
    import fc_truefleet, fc_shipscale  # noqa: F401  (TrueFleetFX + readable-scale HeroShipFX hooks)
    fc_shipscale.configure(S.get("ship_scale"))
    gr = S.get("grade", {})
    if gr.get("lut"): K.make_lut_grade(*gr["lut"])
    if gr.get("name") and gr.get("sea_match"):   # t688u: one sea colour across zoom layers (map ocean == photo ocean, no teal<->navy jump)
        import fc_seamatch; gt.M.set_grade(fc_seamatch.register(gt.M, gr["name"], gr["sea_match"]))
    elif gr.get("name"): gt.M.set_grade(gr["name"])
    if gr.get("preclean"):
        pc = dict(gr["preclean"])
        # (2026-11-03) land-seam fix is a default: BMNG land base (z<=9, lesson 2026-10-21) + high-zoom tone match (z>9).
        # Opt out per spec with "land_src": "s2" or "land_hz_m": 0.
        pc.setdefault("land_src", "bmng"); pc.setdefault("land_match", 1.0); pc.setdefault("land_detail", 1.0); pc.setdefault("land_hz_m", 1200)
        if not pc.get("land_hz_m"): pc.pop("land_hz_m", None)
        gt.M.set_preclean(pc)
    if S.get("icons_hf", True): icons_hf.enable(); icons_hf.enable_lib()
    K.set_captions(S.get("captions_style", "ggt"))
    TLK = dict(S["tlk"]); TL = Timeline(HERE, **TLK); lead = S.get("lead", -0.08); T = time_fn(TL, lead)
    # ---- geometry
    named = {}
    for k, p in S.get("points", {}).items(): named[k] = tuple(p)
    for k, r in S.get("rings", {}).items():   # (2026-11-03) {"pts": [[[lon,lat],..],..]} = explicit (e.g. NE 1:10m clipped) rings
        named[k] = [np.asarray(x, float) for x in r["pts"]] if "pts" in r else G.iso_rings(r["iso"], r.get("lon"), r.get("lat"))
    import fc_searoute as SR
    SR.register_named(named, S)
    for k, sp in S.get("splines", {}).items():
        pts = [named[p[1:]] if isinstance(p, str) and p.startswith("@") else tuple(p) for p in sp["pts"]]
        named[k] = G.catmull(pts, n_seg=sp.get("n_seg", 8))
    R = resolver(named, T)
    # ---- camera
    cs = S["camera"]; views = {k: G.V(*v) for k, v in cs.get("views", {}).items()}
    def VW(v): return views[v] if isinstance(v, str) else G.V(*v)
    U0 = VW(cs["start"])

    def _widen_lean_arc_kind(kind, va, vb, min_peak_km=3000.0):
        """Raise arc peak width (km) toward min_peak_km by lowering kind[1] (EaseCam arc divisor)."""
        import math
        from fc_constants import W as _W
        if not isinstance(kind, (tuple, list)) or len(kind) < 2 or kind[0] not in ("arc", "arc2"):
            return kind
        lat_m = 0.5 * (math.degrees(2 * math.atan(math.exp(va[1])) - math.pi / 2) + math.degrees(2 * math.atan(math.exp(vb[1])) - math.pi / 2))
        peak = _W * 6371.0 * math.cos(math.radians(lat_m)) / float(kind[1])
        if peak >= min_peak_km:
            return kind
        scale = peak / min_peak_km
        return (kind[0], float(kind[1]) * scale)

    SEGS = []
    _vprev = U0
    _min_arc = float(cs.get("min_arc_peak_km", 3000 if S.get("style") == "lean2d" else 0))
    _widen_pairs = {tuple(x) for x in (cs.get("widen_arc_beats") or [["L02", "L03"]])}
    for a, b, v, kind in cs["segs"]:
        vb = VW(v)
        if _min_arc > 0 and (a, b) in _widen_pairs:
            kind = _widen_lean_arc_kind(kind, _vprev, vb, _min_arc)
        SEGS.append((T(a), T(b), vb, kind))
        _vprev = vb
    cam = GM.EaseCam(U0, SEGS, loop=cs.get("loop", True))
    _motion_lim = cs.get("motion_limits") if isinstance(cs.get("motion_limits"), dict) else None
    # ---- actors
    mods = dict(GS=GS, GM=GM, FX=FX, CS=CS, K=K, gt=gt)
    A = []; aliases = {}
    import fc_hero as HR
    import fc_lean_fx as _LFX
    actor_entries = []
    for e in S["actors"]:
        se = _LFX.sanitize_actor_kw(e, S)
        if _LFX.actor_allowed(se, S):
            actor_entries.append(se)
    for e in actor_entries:
        if e.get("type") in ("GM.CountryLabel", "CountryLabel") and S.get("label_float", 4.0):   # lesson L010: labels never sit frozen
            e = dict(e); e["kw"] = dict({"float": S.get("label_float", 4.0)}, **e.get("kw", {}))
        if e.get("hero"):   # hero_lib reference: library preset supplies type + default kw (episode kw wins)
            it = HR.lib_item(e["hero"]); e = dict(e); e.setdefault("type", it.get("actor"))
            e["kw"] = dict(it.get("params", {}), **e.get("kw", {}))
        typ = e["type"]
        if "." in typ: m, c = typ.split(".", 1); cls = getattr(mods[m], c)
        else: cls = FA.REGISTRY[typ]
        if e.get("as"):
            key = (typ, e["as"])
            if key not in aliases: aliases[key] = FA.named(e["as"], cls, **e.get("class_attrs", {}))
            cls = aliases[key]
        args = [R(x) for x in e.get("args", [])]; kw = {k: R(v) for k, v in e.get("kw", {}).items()}
        A.append(cls(T(e["t0"]), T(e["t1"]), *args, **kw))
        A[-1].layout_id = len(A) - 1
        if e.get("beat"):
            A[-1].layout_beat = e["beat"]
        if e.get("shows"): A[-1].shows = set(getattr(A[-1], "shows", set())) | {str(x).lower() for x in e["shows"]}   # [vo-noun-match] coverage
    # ---- hero tracking shots (lesson L012: hero close-up then pull-back)
    shots = []
    for sh in cs.get("track", []):
        act = [a for a in A if getattr(a, "tag", None) == sh["tag"]]
        if not act: raise ValueError(f"camera.track: no actor with tag {sh['tag']!r}")
        shots.append(dict(actor=act[0], t0=T(sh["t0"]), t1=T(sh["t1"]), k=(float(sh["k"]) if not isinstance(sh["k"], list) else [(T(a), float(b)) for a, b in sh["k"]]), rin=float(sh.get("rin", 0.6)),
                          rout=float(sh.get("rout", 0.9)), off=tuple(sh.get("off", (0.0, 0.0))),
                          preset=sh.get("preset", "topdown_dive"), hold_t=(T(sh["hold_t"]) if "hold_t" in sh else None), glide=float(sh.get("glide", 0.55)), release_out=bool(sh.get("release_out", False)),
                          staging={k: sh[k] for k in ("preset", "angle", "asset", "grading", "livery") if k in sh}))
    # lesson L012 default: a hero_kind actor without an explicit camera.track shot gets an automatic close-up (its k_close) for its
    # first 3 s, then the base camera pulls back.  Opt out with camera.auto_hero = false (the [hero-size] gate will then FAIL it).
    if cs.get("auto_hero", False):   # t686u: off by default - wide heroes are fine; 1-2 explicit key close-ups instead
        for a in A:
            if getattr(a, "hero_kind", None) and not any(q["actor"] is a for q in shots) and hasattr(a, "geo_at"):
                t0a = T(a.t0r) if not isinstance(a.t0r, (int, float)) else float(a.t0r); t1a = T(a.t1r) if not isinstance(a.t1r, (int, float)) else float(a.t1r)
                shots.append(dict(actor=a, t0=t0a, t1=min(t1a, t0a + 3.0), k=float(getattr(a, "size", {}).get("k_close", 60.0)), rin=1.4, rout=1.5, off=(0.0, 0.0), auto=True))
    if shots: cam = HR.HeroTrackCam(cam, shots)
    for n in S.get("roll_shapes", []): K.ROLL_SHAPES.add(n)
    # ---- episode
    E = S["episode"]; LAYERS = [tuple(l) for l in S["layers"]]; CAPS = S["caps"]
    if S.get("caps_verbatim", True): gt.cap_chunks = lambda caps, maxw=5: caps
    extra = [(T(t), n, d) for t, n, d in E.get("extra_sfx", [])]
    sfx = (CS.build_ggt_sfx(TL, SEGS, A) if E.get("auto_sfx", True) else []) + extra
    ep = K.GlobeEpisode(S["slug"], HERE, LAYERS, cam, A, caps=CAPS, music=E["music"], extra_sfx=sfx,
                        flashes=[(T(t), v) for t, v in E.get("flashes", [])], transitions=E.get("transitions", []), vign=E.get("vign", 0.22),
                        auto_flash=E.get("auto_flash", False), build_dir=E.get("build_dir", "build_ggt"), blurs=S.get("blurs", []),
                        globe=[(T(t), g) for t, g in E.get("globe", [])], **TLK)
    if _motion_lim is not None and S.get("style") != "lean2d":
        cam.apply_motion_limits(**_motion_lim)
    import fc_layout as _FL
    _FL.solve(ep, caps=CAPS, here=HERE, spec_path=spec_path, log=lambda *a, **k: None)
    if S.get("style") == "lean2d":
        try:
            import fc_zoomfit as _ZF
            for i, seg in enumerate(SEGS):
                tm = (seg[0] + seg[1]) / 2
                band = _ZF.zoom_range(ep, tm)
                if band:
                    pass  # band available for authors; camera segs should stay inside
        except Exception:
            pass
    for a, e in zip(A, actor_entries):
        if e.get("globe"): a.layer = "screen"; a.globe_fn = ep.globe_at   # drawn after the globe re-projection, positions follow the curvature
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
    if S.get("cartoon_faces"):
        out.append("# cartoon_faces: approved country face overlays")
    for e in S.get("actors", []):
        if e.get("type") in ("CartoonCountryFaceFX",):
            out.append(f"cartoon_face({e.get('kw', {}).get('expression', 'neutral')})")
        ph = e.get("kw", {}).get("photo")
        if isinstance(ph, dict) and ph.get("file"):
            out.append(f'archival_sticker("{ph["file"]}"{", circle=True" if ph.get("circle") else ""})')
        if (e.get("type") in ("ShipVoyageFX", "HeroShipFX") or e.get("hero")) and isinstance(e.get("kw", {}).get("count"), dict):
            out.append(f'_font("Fredoka",700,{int(e["kw"]["count"].get("size", 62))})')
    out.append("_SPEC_STRINGS = " + json.dumps(strings, ensure_ascii=False))
    return "\n".join(out) + "\n"

def run(ns):
    import gt
    gt.run(ns["ep"])
