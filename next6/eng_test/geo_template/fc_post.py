"""fc_post — stages 9-12 of flipcut.py: thumbnail, QC closeups/sheet, upload metadata (prepare only), packaging.
Nothing here uploads anything or touches YouTube."""
import os, json, shutil, hashlib, math
import numpy as np

def _still(ep, t, captions=False):
    import mapr3 as M
    surf = ep.frame(t) if captions else ep.base(t)
    return M.to_np(surf)[..., :3]

# ------------------------------------------------------------------ 9. thumbnail (baked into frame 0 by the renderer)
def thumb(ns, force=False):
    """thumb/thumb_<slug>.jpg (1080x1920, <2 MB) + layout json from the THUMB plan; existing approved thumbs are kept."""
    from PIL import Image
    ep = ns["ep"]; EPD = ns["EPD"]; slug = ep.slug; T = ns.get("THUMB") or {}
    out = os.path.join(EPD, "thumb", f"thumb_{slug}.jpg")
    if os.path.exists(out) and not force: return dict(status="kept", path=out, bytes=os.path.getsize(out))
    import sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "thumbs"))
    import compose as C
    t = T.get("t")
    if t is None:          # hero actor's mid-beat, else 60% of the episode
        hero = (T.get("hero") or "").split(" ")[0]
        hs = [a for a in ep.actors if type(a).__name__ == hero]
        t = (hs[0].t0 + 0.6 * (min(hs[0].t1, ep.TOT) - hs[0].t0)) if hs else 0.6 * ep.TOT
    if isinstance(t, str):   # spec time language (2026-10-29 hormuz)
        import fc_spec; t = fc_spec.time_fn(ns["TL"], ns.get("LEAD", -0.08))(t)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if T.get("v2"):   # (t693u) thumb v2: photoreal hero + number + proof graphic + filled lower area, preset rotated via THUMB_LOG
        import json as _j, re as _re, thumb2
        rc = _j.load(open(os.path.join(ns["HERE"], T["v2"]))); bg = T.get("bg")
        if not bg:
            bg = os.path.join(EPD, "thumb", "bg_0.png"); keep = ep.actors
            if T.get("bg_keep"): ep.actors = [a for a in keep if _re.search(T["bg_keep"], type(a).__name__ + "#" + str(getattr(a, "tag", "")))]
            cam0 = ep.camk.view
            if T.get("bg_view"): ep.camk.view = lambda _t, v=tuple(T["bg_view"]): v     # fixed framing (recipe coords are tied to it)
            try: Image.fromarray(_still(ep, float(t))).save(bg)
            finally: ep.actors = keep; ep.camk.view = cam0
        L = thumb2.build(rc, bg, out, slug)
        if L["gates"]["fails"]: print("   thumb v2 gates:", L["gates"]["fails"])
        else: thumb2.log(slug, rc["preset"], out)
        return dict(status="generated v2 " + rc["preset"], path=out, t=round(float(t), 2), bytes=os.path.getsize(out), gates=L["gates"])
    bg = os.path.join(EPD, "thumb", "bg_0.png")
    hide = tuple(T.get("hide") or ())   # class names kept out of the thumb background (e.g. BigNum would ghost behind the thumb text)
    keep = ep.actors
    if hide: ep.actors = [a for a in keep if not any(h in type(a).__name__ for h in hide)]
    try: Image.fromarray(_still(ep, float(t))).save(bg)
    finally: ep.actors = keep
    im = C.base(bg)
    lines = T.get("text") or [slug.upper()]
    cols = [(255, 214, 40), (255, 255, 255)]
    im, _ = C.text(im, [(ln, 170 if i == 0 else 150, cols[i % 2]) for i, ln in enumerate(lines[:2])], 245)
    C.save_thumb(im, out, png_path=out[:-4] + ".png")
    return dict(status="generated", path=out, t=round(float(t), 2), bytes=os.path.getsize(out))

# ------------------------------------------------------------------ 10. QC closeups (+ 12-up sheet comes from preflight)
def closeups(ns, crop=440, up=2):
    """one closeup per vehicle actor (anything with a qc_anchor), mid-beat, 2x upscale -> qc/<name>.jpg.
    qc_closeups: {tag: "name"} (anchor, mid-beat) | {tag: {"name", "t", "center": [x, y], "crop"}} (explicit beat closeups; actor
    needs no qc_anchor) — used for the review closeups (wake, booster splash, equator compare, hurricanes, ending)."""
    from PIL import Image
    ep = ns["ep"]; HERE = ns["HERE"]; names = (ns.get("SPEC") or {}).get("qc_closeups", {})
    out = []; done = set()
    for a in ep.actors:
        tag = getattr(a, "tag", ""); cfg = names.get(tag)
        if isinstance(cfg, str) or cfg is None: cfg = dict(name=cfg) if cfg else {}
        if not hasattr(a, "qc_anchor") and "center" not in cfg: continue
        if tag in done: continue
        done.add(tag)
        t = cfg.get("t", a.t0 + 0.55 * (min(a.t1, ep.TOT) - a.t0))
        if isinstance(t, str):   # spec time language (a:L04+1.0, w:L03:11, TOT-0.6) - 2026-10-29 hormuz
            import fc_spec; t = fc_spec.time_fn(ns["TL"], ns.get("LEAD", -0.08))(t)
        t = float(t); cr = int(cfg.get("crop", crop))
        img = _still(ep, t, captions=True); view = ep.camk.view(t)
        x, y = cfg["center"] if "center" in cfg else a.qc_anchor(view, t)
        x0 = int(min(max(0, x - cr / 2), img.shape[1] - cr)); y0 = int(min(max(0, y - cr / 2), img.shape[0] - cr))
        sz = min(1320, cr * up)
        im = Image.fromarray(img[y0:y0 + cr, x0:x0 + cr]).resize((sz, sz), Image.LANCZOS)
        p = os.path.join(HERE, "qc", (cfg.get("name") or f"{tag or 'vehicle'}_closeup") + ".jpg")
        im.save(p, quality=90); out.append(dict(actor=type(a).__name__, t=round(t, 2), path=p))
    return out

# ------------------------------------------------------------------ 11. upload metadata (prepare only, no upload)
REQ = ("title", "description", "tags", "categoryId", "defaultLanguage", "defaultAudioLanguage", "containsSyntheticMedia", "playlistId", "firstComment")


def _upload_title(S, slug, lines, thumb):
    for key in ("upload_title", "title"):
        t = (S.get(key) or (S.get("episode") or {}).get(key) or "").strip()
        if t and "title:" not in t.lower() and not t.startswith("#"):
            return t[:95]
    hook = (lines.get("L01") or "").strip()
    if hook.endswith("?"):
        return hook[:95]
    topic = (S.get("topic") or S.get("hook") or (S.get("episode") or {}).get("topic") or "").strip()
    if topic and "visual hook" not in topic.lower():
        return topic[:95]
    why = (thumb.get("why") or "").strip()
    if why:
        if "title:" in why.lower():
            why = why.split("title:", 1)[-1].strip()
        if why and "visual hook" not in why.lower() and not why.startswith("#"):
            return why[:95]
    return (hook[:72] + "…") if len(hook) > 75 else (hook or slug.replace("-", " ").title())[:95]


def _payoff_text(val):
    if isinstance(val, dict):
        return (val.get("text") or val.get("comment") or val.get("hook") or "").strip()
    if isinstance(val, str):
        return val.strip()
    return ""


def _meta_looks_like_spec_draft(m, lines):
    title = (m.get("title") or "").strip()
    fc = (m.get("firstComment") or "").strip()
    l01 = (lines.get("L01") or "").strip()
    tl = title.lower()
    if "visual hook" in tl or tl.startswith("#") or "title:" in tl or "satellite" in tl and "gap" in tl:
        return True
    if fc and l01 and fc == l01 and "?" not in fc[:40]:
        return True
    return False


def _upload_first_comment(S, lines):
    ep = S.get("episode") or {}
    fc = (ep.get("firstComment") or S.get("firstComment") or "").strip()
    if fc and fc != lines.get("L01"):
        return fc[:220]
    payoff = _payoff_text(S.get("payoff") or ep.get("payoff"))
    if payoff:
        return payoff[:220]
    qs = [v.strip() for v in lines.values() if isinstance(v, str) and v.strip().endswith("?")]
    if qs:
        return qs[-1][:220]
    return "Which place on this map surprised you most? 🌍"


def meta(ns):
    EPD = ns["EPD"]; p = os.path.join(EPD, "meta.json"); slug = ns["ep"].slug
    S = ns.get("SPEC") or {}; T = ns.get("THUMB") or {}
    import fc_lines as _FL
    _, lines = _FL.load_lines(os.path.join(ns["HERE"], "lines.json"))
    force = os.environ.get("FC_FORCE_META") == "1"
    had_meta = os.path.exists(p)
    if not had_meta or force:
        title = _upload_title(S, slug, lines, T)
        cred_p = os.path.join(ns["HERE"], "qc", "licence_credits.txt")
        cred_block = ""
        if os.path.exists(cred_p):
            cred_block = "\n\n" + open(cred_p).read().strip()
        ep_meta = S.get("episode") or {}
        playlist = ep_meta.get("playlistId") or S.get("playlistId") or ""
        first_comment = _upload_first_comment(S, lines)
        m = dict(title=title[:95], description=" ".join(lines.values()) + "\n\nNarration: AI voice. Map imagery: USGS, EOX Sentinel-2 cloudless 2016 (CC BY 4.0), NASA Blue Marble where noted." + cred_block + "\n\n#shorts #geography #maps",
                 tags=list(S.get("places", []))[:10] + ["geography", "map", "shorts"], categoryId="27", defaultLanguage="en", defaultAudioLanguage="en",
                 madeForKids=False, selfDeclaredMadeForKids=False, containsSyntheticMedia=True, doNotUpload=True, playlistId=playlist, firstComment=first_comment)
        json.dump(m, open(p, "w"), indent=1, ensure_ascii=False)
        status = "rebuilt" if had_meta else "draft-created"
    else:
        m = json.load(open(p)); status = "kept"
        ep_meta = S.get("episode") or {}
        changed = False
        if _meta_looks_like_spec_draft(m, lines):
            m["title"] = _upload_title(S, slug, lines, T)[:95]
            m["firstComment"] = _upload_first_comment(S, lines)[:220]
            changed = True
        if not m.get("firstComment"):
            fc = (ep_meta.get("firstComment") or S.get("firstComment") or lines.get("L01") or "").strip()
            if fc:
                m["firstComment"] = fc[:220]
                changed = True
        if not m.get("playlistId") and (ep_meta.get("playlistId") or S.get("playlistId")):
            m["playlistId"] = ep_meta.get("playlistId") or S.get("playlistId")
            changed = True
        if changed:
            json.dump(m, open(p, "w"), indent=1, ensure_ascii=False)
            status = "refreshed"
    cred_p = os.path.join(ns["HERE"], "qc", "licence_credits.txt")
    if os.path.exists(cred_p):
        block = open(cred_p).read().strip()
        if block and block not in m.get("description", ""):
            m["description"] = (m.get("description", "").rstrip() + "\n\n" + block).strip()
            json.dump(m, open(p, "w"), indent=1, ensure_ascii=False)
    S = ns.get("SPEC") or {}
    ep_meta = S.get("episode") or {}
    if not m.get("playlistId"):
        m["playlistId"] = ep_meta.get("playlistId") or S.get("playlistId") or S.get("upload", {}).get("playlistId") or "pending-playlist-id"
        json.dump(m, open(p, "w"), indent=1, ensure_ascii=False)
    missing = [k for k in REQ if not m.get(k) and m.get(k) is not False]
    if "playlistId" in missing and m.get("playlistId"):
        missing = [k for k in missing if k != "playlistId"]
    return dict(status=status, path=p, missing=missing, doNotUpload=bool(m.get("doNotUpload")), title=m.get("title", "")[:80])

# ------------------------------------------------------------------ 12. package
def package(ns):
    """copy the muxed ggt/<slug>.mp4 + 12-up sheet to the episode root (the deliverable location)."""
    ep = ns["ep"]; HERE = ns["HERE"]; EPD = ns["EPD"]; slug = ep.slug
    src = os.path.join(HERE, f"{slug}.mp4"); dst = os.path.join(EPD, f"{slug}.mp4"); res = {}
    if os.path.exists(src): shutil.copy2(src, dst); res["video"] = dst
    sh = os.path.join(HERE, "qc", f"{slug}_42s_sheet.jpg")
    if os.path.exists(sh): shutil.copy2(sh, os.path.join(EPD, f"{slug}_qc_12up.jpg")); res["sheet"] = os.path.join(EPD, f"{slug}_qc_12up.jpg")
    return res
