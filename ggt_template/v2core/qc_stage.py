"""Stage QC gates: what the 2026-11-17 Hormuz review found by eye, measured.

Safety net only — v2core/stage.py makes these right by construction. Every gate
replays the real compositor (comp.collect + comp.layout) or reads the compiled
story, and none depends on stage.py having run, so the same gates can judge an
old render compiled by an old engine.

  OCCLUSION        text / number / prop / line boxes overlap for >= 0.5 s
  PROP_REASON      a map prop needs a beat reason (`why`, an auto rule, or its
                   noun in the beat's words)
  PROP_CAP         <= PROP_MAX map props on screen at once
  STATIC_ON_ROUTE  a ship / vehicle parked on a visible travel line
  INFRA_BUILD      infrastructure the words name is built (pipeline device with
                   build + flow/stations + ends), never a lone sticker; no line is
                   drawn on again in a later beat (REDRAW)
  EMPTY_FRAME      >= 0.3 s with nothing but the plate, a fill and the caption
  VO_MATCH         the words' verbs have a device: sail/flow -> a mover or flow,
                   hit -> a pulse/blast/danger, pipeline -> a pipeline, retreat ->
                   a land mover with a path, a changed figure -> a count
  SEA_MASK         a ship's hull sits on land for >= 0.3 s
  TRAVEL_HEADING   a traveller never flips heading between samples
"""
from __future__ import annotations

import math
import re

W, H = 1080, 1920
PROP_MAX = 3
STEP = 0.25
TEXTISH = {"label", "capital", "display", "number", "chip", "wordmark", "quote"}
MARITIME = {"tanker", "warship", "container_ship", "carrier", "submarine",
            "landing_craft", "pp_battleship", "battleship", "ship", "cargo_ship",
            "sailing_ship", "galleon", "longship", "cog_ship", "cog", "sail"}
LAND_MOVERS = {"armored_pickup", "truck", "tank_mbt", "tank", "cargo_train", "car_truck"}
INFRA_ICONS = {"pipeline", "oil_pipeline", "pipe"}
OVL_MIN = 0.12           # share of the smaller box


def _canon(icon):
    try:
        import premium_props
        return premium_props.canonical(icon) or icon
    except Exception:                                             # noqa: BLE001
        return icon


def _beat_words(b):
    return " ".join([b.get("say", "")] + [c.get("cap", "") for c in b.get("clauses") or []])


def _ov_win(ov, tb):
    import comp
    a, z = comp._frames_of(ov, tb)
    return a, (z if z is not None else tb["t1"] + 0.4)


def _line_run(ov, cam, t, a):
    """Screen points of the drawn part of a route / pipeline (no stage needed)."""
    pts = [cam(float(x), float(y)) for x, y in ov["pts"]]
    if ov["kind"] == "pipeline":
        dur = float(ov.get("build", 2.4))
    else:
        dur = float(ov.get("reveal", 0.0))
    f = 1.0 if dur <= 0 or ov.get("_continued") else min(1.0, max(0.0, (t - a) / dur))
    run = []
    for p, q in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(q[0] - p[0], q[1] - p[1]) / 8))
        run += [(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n) for k in range(n)]
    run.append(pts[-1])
    return run[:max(2, int(len(run) * f))]


def _ovl(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    if ix <= 0 or iy <= 0:
        return 0.0
    return ix * iy / max(1.0, min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1])))


def _on(b):
    return b[2] > 0 and b[0] < W and b[3] > 0 and b[1] < H


def _shrink(b, f):
    w, h = b[2] - b[0], b[3] - b[1]
    return (b[0] + w * f, b[1] + h * f, b[2] - w * f, b[3] - h * f)


# ------------------------------------------------------------------ replay
_REPLAY = {}
_HEAD = {}


def replay(story, tl, cam_obj, step=STEP):
    """One layout replay shared by every frame gate: per t, the visible items."""
    key = (id(story), step)
    if key in _REPLAY:
        return _REPLAY[key]
    import comp
    import qc_v2
    comp.ensure_plan(story, tl, cam_obj)
    lines = []
    for b, tb in zip(story["beats"], tl["beats"]):
        for ov in b.get("overlays") or []:
            if ov.get("kind") in ("route", "pipeline"):
                lines.append((ov, _ov_win(ov, tb)))
    frames = []
    for i in range(int(tl["total"] / step) + 1):
        t = i * step
        c0 = cam_obj.at(t)
        import globe
        c = globe.resolve(story, tl, c0, t)
        items = comp.collect(story, tl, c, t)
        comp.layout(items, c, t)
        vis = []
        for it in items:
            ov = it["ov"]
            k = ov["kind"]
            if k in ("route", "pipeline", "measure", "flash"):
                continue
            if "box" not in it or not _on(it["box"]) or qc_v2._alpha_of(it, t) < 0.5:
                continue
            vis.append((it["key"], k, ov, tuple(it["box"]), it.get("anchor")))
        lv = []
        for ov, (a, z) in lines:
            if a <= t <= z:
                run = _line_run(ov, c, t, a)
                if any(0 <= x <= W and 0 <= y <= H for x, y in run):
                    lv.append((ov, run))
        frames.append((t, c, vis, lv))
        _HEAD.setdefault(key, []).append({it["key"]: it["heading"] for it in items
                                          if it.get("heading") is not None and "box" in it})
    _REPLAY[key] = frames
    return frames


def _runs(flags, step):
    """Longest run (s) of True per key over the replay."""
    best, cur = {}, {}
    for fl in flags:
        for k in list(cur):
            if k not in fl:
                best[k] = max(best.get(k, 0), cur.pop(k))
        for k in fl:
            cur[k] = cur.get(k, 0) + step
    for k, v in cur.items():
        best[k] = max(best.get(k, 0), v)
    return best


# ------------------------------------------------------------------ gates
def _raster_hit(a, b, gw=180, gh=320):
    """True when two screen boxes share raster cells.

    A graze under three cells is ignored so a shadow pad does not fail a
    frame the eye still reads as clear. Text against a graphic uses this,
    not the 12 % box share, so a king sitting on its country name fails.
    """
    from PIL import Image, ImageDraw
    import numpy as np
    sx, sy = gw / float(W), gh / float(H)
    ia = Image.new("L", (gw, gh), 0)
    ib = Image.new("L", (gw, gh), 0)
    ImageDraw.Draw(ia).rectangle([a[0] * sx, a[1] * sy, a[2] * sx, a[3] * sy], fill=255)
    ImageDraw.Draw(ib).rectangle([b[0] * sx, b[1] * sy, b[2] * sx, b[3] * sy], fill=255)
    return int(((np.asarray(ia) > 0) & (np.asarray(ib) > 0)).sum()) >= 3


def _caption_box(story, tl, cam_obj, t):
    """The caption band actually drawn at t (stage.caption_anchor)."""
    import gv2
    import stage
    wide = (W * 0.10, gv2.CAPTION_Y - 0.035 * H, W * 0.90, gv2.CAPTION_Y + 0.035 * H)
    try:
        import comp
        cue = comp.active_caption(tl, t)
        if not cue or not (cue.get("cap") or "").strip():
            return wide
        spr = comp.caption_spr(cue["cap"].strip(), gv2.CAPTION_FS)
        x, y = stage.caption_anchor(story, tl, cam_obj, t, spr.width, spr.height)
        return (x - spr.width / 2, y - spr.height / 2, x + spr.width / 2, y + spr.height / 2)
    except Exception:                                             # noqa: BLE001
        return wide


def gate_occlusion(story, tl, cam_obj, min_s=0.5):
    flags = []
    for t, c, vis, lv in replay(story, tl, cam_obj):
        cap = _caption_box(story, tl, cam_obj, t)
        fl = {}
        for x in range(len(vis)):
            kx, kindx, ovx, bx, _ = vis[x]
            solid_x = kindx in TEXTISH or kindx == "prop"
            if not solid_x:
                continue
            bxs = _shrink(bx, 0.12) if kindx == "prop" else bx
            if kindx == "prop" and (_raster_hit(bx, cap) or _ovl(bxs, cap) > OVL_MIN):
                fl[(kx, "caption")] = 1
            for y in range(x + 1, len(vis)):
                ky, kindy, ovy, by, _ = vis[y]
                if not (kindy in TEXTISH or kindy == "prop"):
                    continue
                bys = _shrink(by, 0.12) if kindy == "prop" else by
                text_graphic = (kindx in TEXTISH and kindy == "prop") or (kindy in TEXTISH and kindx == "prop")
                if text_graphic and _raster_hit(bx, by):
                    fl[tuple(sorted((kx, ky)))] = 1
                elif _ovl(bxs, bys) > OVL_MIN:
                    fl[tuple(sorted((kx, ky)))] = 1
            moving = ovx.get("path") or ovx.get("track") or ovx.get("on_line") or (
                kindx == "prop" and _canon(ovx.get("icon")) in MARITIME | LAND_MOVERS and ovx.get("along"))
            if moving:
                continue
            for lov, run in lv:
                n = sum(1 for px, py in run if bxs[0] <= px <= bxs[2] and bxs[1] <= py <= bxs[3])
                if n >= 3:
                    fl[(kx, "line")] = 1
        flags.append(fl)
    runs = _runs(flags, STEP)
    bad = sorted(((round(v, 2), k) for k, v in runs.items() if v >= min_s), reverse=True)
    return {"gate": "OCCLUSION", "ok": not bad, "pairs": len(bad),
            "worst": [f"{k[0]} x {k[1]} {v}s" for v, k in bad[:8]],
            "limit": f"no text/number/prop/line overlap > {OVL_MIN:.0%} for >= {min_s}s"}


def gate_prop_reason(story):
    bad, n = [], 0
    for b in story["beats"]:
        words = _beat_words(b).lower()
        for ov in b.get("overlays") or []:
            if ov.get("kind") != "prop":
                continue
            n += 1
            icon = str(_canon(ov.get("icon")) or "")
            noun = icon.replace("_", " ").split()[-1] if icon else ""
            if ov.get("why") or (noun and noun[:5] in words):
                continue
            bad.append(f"{b['id']}:{icon}" + (f" (auto {ov['auto']})" if ov.get("auto") else ""))
    return {"gate": "PROP_REASON", "ok": not bad, "props": n, "unmotivated": bad[:10],
            "limit": "every map prop carries a beat reason (why / its noun in the words)"}


def gate_prop_cap(story, tl, cam_obj):
    worst, at = 0, []
    for t, c, vis, lv in replay(story, tl, cam_obj):
        n = sum(1 for v in vis if v[1] == "prop")
        if n > PROP_MAX:
            at.append(round(t, 2))
        worst = max(worst, n)
    return {"gate": "PROP_CAP", "ok": not at, "max_props": worst, "over_at": at[:10],
            "limit": f"<= {PROP_MAX} props on screen"}


def gate_static_on_route(story, tl, cam_obj, px=110.0, min_s=1.0):
    flags = []
    for t, c, vis, lv in replay(story, tl, cam_obj):
        fl = {}
        for k, kind, ov, bx, anc in vis:
            if kind != "prop" or ov.get("path") or ov.get("static"):
                continue
            if _canon(ov.get("icon")) not in MARITIME | LAND_MOVERS:
                continue
            cx, cy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
            for lov, run in lv:
                if lov.get("kind") == "route" and min(math.hypot(x - cx, y - cy) for x, y in run) < px:
                    fl[k] = 1
        flags.append(fl)
    runs = _runs(flags, STEP)
    bad = sorted(((round(v, 2), k) for k, v in runs.items() if v >= min_s), reverse=True)
    return {"gate": "STATIC_ON_ROUTE", "ok": not bad, "parked": [f"{k} {v}s" for v, k in bad[:8]],
            "limit": f"a ship/vehicle within {px:.0f}px of a travel line moves along it"}


def gate_infra_build(story, tl):
    bad, redraw, n_pipe = [], [], 0
    seen = {}
    for b, tb in zip(story["beats"], tl["beats"]):
        words = _beat_words(b).lower()
        kinds = [ov.get("kind") for ov in b.get("overlays") or []]
        stickers = [ov for ov in b.get("overlays") or [] if ov.get("kind") == "prop"
                    and str(_canon(ov.get("icon"))) in INFRA_ICONS]
        if stickers:
            bad.append(f"{b['id']}: infrastructure as a sticker ({len(stickers)} pipeline prop)")
        if "pipeline" in words and "pipeline" not in kinds and not any(
                (ov.get("kind") == "pipeline") for b2 in story["beats"] for ov in b2.get("overlays") or []):
            bad.append(f"{b['id']}: words name a pipeline, no pipeline device")
        for ov in b.get("overlays") or []:
            k = ov.get("kind")
            if k == "pipeline":
                n_pipe += 1
                if not ov.get("_continued"):
                    if float(ov.get("build", 2.4)) <= 0:
                        bad.append(f"{b['id']}: pipeline not built (build 0)")
                    if not (ov.get("stations") or ov.get("flow", True)):
                        bad.append(f"{b['id']}: pipeline without flow or stations")
                    if len(ov.get("ends") or []) < 2:
                        bad.append(f"{b['id']}: pipeline ends not named")
            if k in ("route", "pipeline") and not ov.get("_continued"):
                sig = tuple((round(float(x), 1), round(float(y), 1)) for x, y in ov["pts"])
                drawn = float(ov.get("reveal", 0) or 0) > 0 or k == "pipeline"
                if drawn and sig in seen and seen[sig] != b["id"]:
                    redraw.append(f"{b['id']} redraws {seen[sig]}")
                seen.setdefault(sig, b["id"])
    return {"gate": "INFRA_BUILD", "ok": not bad and not redraw, "pipelines": n_pipe,
            "bad": bad[:8], "redraw": redraw[:8],
            "limit": "named infrastructure is built (draw-on + flow/stations + ends); no line redrawn"}


def gate_empty_frame(story, tl, cam_obj, min_s=0.3):
    run, worst, at, empties = 0.0, 0.0, None, []
    t_end = tl["total"] - 0.3
    for t, c, vis, lv in replay(story, tl, cam_obj):
        dev = [v for v in vis if v[1] not in ("danger",)]
        empty = not dev and not lv and 0.3 < t < t_end
        if empty:
            run += STEP
            if run >= min_s and (not empties or empties[-1] != at):
                at = round(t - run + STEP, 2)
                empties.append(at)
        else:
            run = 0.0
        worst = max(worst, run)
    return {"gate": "EMPTY_FRAME", "ok": not empties, "empty_at": empties[:12],
            "longest_s": round(worst, 2), "limit": f"no >= {min_s}s plate-only frame"}


VO_RULES = [
    ("sail/flow", re.compile(r"\b(sail\w*|flow\w*|tankers?|shipp\w*|pump\w*|transit\w*)\b", re.I),
     lambda ovs: any(o.get("kind") == "prop" and o.get("path") for o in ovs)
     or any(o.get("kind") in ("route", "pipeline") and o.get("flow") for o in ovs)
     or any(o.get("kind") == "pipeline" for o in ovs)
     or any(o.get("kind") == "route" and o.get("gap") for o in ovs)),     # a cut flow
    ("hit", re.compile(r"\b(hit|struck|strikes?|attack\w*|bomb\w*|drones?|missiles?)\b", re.I),
     lambda ovs: any(o.get("kind") in ("pulse", "blast", "danger", "flash") for o in ovs)),
    ("pipeline", re.compile(r"\bpipelines?\b", re.I),
     lambda ovs: any(o.get("kind") == "pipeline" for o in ovs)),
    ("retreat", re.compile(r"\b(retreat\w*|pulled back|pull back|withdr\w*|fled)\b", re.I),
     lambda ovs: any(o.get("kind") == "prop" and (o.get("path") or o.get("track")) for o in ovs)),
]


def gate_vo_match(story, tl):
    """Per beat: the verbs the voice says have a device on screen in that beat."""
    import autodirect
    acts = []
    for b, tb in zip(story["beats"], tl["beats"]):
        for ov in b.get("overlays") or []:
            acts.append((ov, _ov_win(ov, tb)))
    bad = []
    last_num = None
    for b, tb in zip(story["beats"], tl["beats"]):
        a0, a1 = tb["t0"], tb["t1"]
        live = [ov for ov, (a, z) in acts if a < a1 - 0.2 and z > a0 + 0.2]
        words = _beat_words(b)
        for name, rx, ok in VO_RULES:
            if rx.search(words) and not ok(live):
                bad.append(f"{b['id']}: '{rx.search(words).group(0)}' has no {name} device")
        for ov in b.get("overlays") or []:
            if ov.get("kind") in ("number", "display") and autodirect.number_like(ov.get("text", "")):
                if last_num and last_num[1] != ov.get("text") and last_num[2] == (ov.get("sub") or "").split("·")[0].strip() \
                        and not ov.get("count_from") and not ov.get("count") and tb["t0"] + float(ov.get("a", 0)) - last_num[0] < 6.0:
                    bad.append(f"{b['id']}: {last_num[1]} -> {ov.get('text')} swaps without a count")
                z = _ov_win(ov, tb)[1]
                last_num = (z, ov.get("text"), (ov.get("sub") or "").split("·")[0].strip())
    return {"gate": "VO_MATCH", "ok": not bad, "beats": len(story["beats"]), "mismatch": bad[:10],
            "limit": "sail/flow, hit, pipeline, retreat and changed figures each have their device"}


def gate_sea_mask(story, tl, cam_obj, share=0.30, min_s=0.3):
    import stage
    flags, worst = [], 0.0
    for t, c, vis, lv in replay(story, tl, cam_obj):
        fl = {}
        for k, kind, ov, bx, anc in vis:
            if kind != "prop" or _canon(ov.get("icon")) not in MARITIME or _canon(ov.get("icon")) == "landing_craft":
                continue
            # the hull core: the claimed box carries shadow and glow padding, so
            # only its middle half (lower-middle rows) is the waterline
            w, h = bx[2] - bx[0], bx[3] - bx[1]
            hit = tot = 0
            for i in range(5):
                for j in range(3):
                    x = bx[0] + w * (0.25 + 0.5 * i / 4)
                    y = bx[1] + h * (0.45 + 0.3 * j / 2)
                    lo, la = stage.unproject(c, x, y)
                    tot += 1
                    hit += stage.is_land(lo, la)
            s = hit / tot
            worst = max(worst, s)
            if s > share:
                fl[k] = 1
        flags.append(fl)
    runs = _runs(flags, STEP)
    bad = sorted(((round(v, 2), k) for k, v in runs.items() if v >= min_s), reverse=True)
    return {"gate": "SEA_MASK", "ok": not bad, "on_land": [f"{k} {v}s" for v, k in bad[:8]],
            "max_land_share": round(worst, 2), "limit": f"hull on land <= {share:.0%}"}


def gate_travel_heading(story, tl, cam_obj, max_turn=55.0):
    """A traveller turns smoothly: no heading jump > max_turn deg per 0.25 s
    (a kinked path flipped tankers between yaw bins)."""
    replay(story, tl, cam_obj)
    hs = _HEAD.get((id(story), STEP), [])
    bad, n = [], 0
    for i in range(1, len(hs)):
        for k, h in hs[i].items():
            if k in hs[i - 1]:
                n += 1
                d = abs((h - hs[i - 1][k] + 540.0) % 360.0 - 180.0)
                if d > max_turn:
                    bad.append(f"{k} {round(i * STEP, 2)}s {round(d)}deg")
    return {"gate": "TRAVEL_HEADING", "ok": not bad, "samples": n, "jumps": bad[:8],
            "limit": f"heading change <= {max_turn:.0f} deg per {STEP}s"}


def all_gates(story, tl, cam_obj):
    return [gate_occlusion(story, tl, cam_obj), gate_prop_reason(story),
            gate_prop_cap(story, tl, cam_obj), gate_static_on_route(story, tl, cam_obj),
            gate_infra_build(story, tl), gate_empty_frame(story, tl, cam_obj),
            gate_vo_match(story, tl), gate_sea_mask(story, tl, cam_obj),
            gate_travel_heading(story, tl, cam_obj)]


def pre_gates(story, tl):
    """The story-only gates (cheap: no layout replay) for produce's preflight."""
    return {"PROP_REASON": lambda: gate_prop_reason(story),
            "INFRA_BUILD": lambda: gate_infra_build(story, tl),
            "VO_MATCH": lambda: gate_vo_match(story, tl)}


if __name__ == "__main__":
    import json
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import render_v2
    st, tl_ = render_v2.load()
    cam_ = render_v2.build_camera(st, tl_)
    rows = all_gates(st, tl_, cam_)
    for g in rows:
        print(("PASS " if g["ok"] else "FAIL ") + g["gate"], json.dumps({k: v for k, v in g.items() if k not in ("gate", "ok")}, ensure_ascii=False, default=str))
    out = sys.argv[1] if len(sys.argv) > 1 else None
    if out:
        Path(out).write_text(json.dumps(rows, indent=1, ensure_ascii=False, default=str))
    print(f"{sum(g['ok'] for g in rows)}/{len(rows)} stage gates pass")
