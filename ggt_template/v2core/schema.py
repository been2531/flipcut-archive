"""`story_v2.json` contract — what an authoring bot may write, checked before a render.

The Grok bot writes a story; this module is the only thing that says yes or no.
It never renders, never loads a plate, and never costs a token: every rule is a
structural check with a stable error code, so the bot can self-repair from the
list it prints.

    python3 -m v2core.schema episodes/v2/darien_gap/story_v2.json   # exit 1 on error

Rules are deliberately about *shape*, not taste: a missing `cam` is an error, a
camera move that is too fast for the reference band is `qc_v2`'s job.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

TEXT_KINDS = {"wordmark", "label", "display", "chip", "number", "capital", "quote"}
KINDS = TEXT_KINDS | {
    "flag_card", "hex_badge", "prop", "blast", "eyes", "crowd", "route", "measure",
    "danger", "flash", "inset", "archive", "pulse", "gauge", "medallion", "compare",
    "card", "pipeline", "game_ui",
    "border", "split", "rider", "beacon", "magnifier", "thumb", "emblem",
    "pin", "timer", "ban", "ring", "flag_ring", "ballot", "elev",
    "pathtext", "loupe", "world_card", "zoomblur",
}
PLATE_STATES = {"sat", "night", "pastel", "flash", "inverse", "satellite",
                "blueprint", "sepia", "dark", "photo", "parchment", "grid", "sand"}
CUT_EASES = {"cut", "hard"}
MAX_CAPTION_WORDS = 6
MAX_CLAUSE_S = 3.5


def _num(v, lo=None, hi=None):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    if lo is not None and f < lo:
        return None
    if hi is not None and f > hi:
        return None
    return f


def validate(story: dict, total: float | None = None) -> dict:
    """[(code, path, message)] — empty `errors` means the story may be rendered."""
    errors, warnings = [], []

    def err(code, path, msg):
        errors.append({"code": code, "path": path, "msg": msg})

    def warn(code, path, msg):
        warnings.append({"code": code, "path": path, "msg": msg})

    if not isinstance(story, dict):
        err("E_ROOT", "$", "story must be a JSON object")
        return {"ok": False, "errors": errors, "warnings": warnings}
    if not isinstance(story.get("beats"), list) or not story["beats"]:
        err("E_BEATS", "$.beats", "beats must be a non-empty list")
        return {"ok": False, "errors": errors, "warnings": warnings}

    proj = story.get("projection") or {}
    if "xs" in proj and _num(proj["xs"], 0.4, 3.0) is None:
        err("E_PROJECTION", "$.projection.xs", "xs must be 0.4..3.0")
    g = story.get("grade") or {}
    for key in ("land", "sea"):
        if key in g:
            v = g[key]
            if not (isinstance(v, (list, tuple)) and len(v) == 3
                    and all(_num(c, 0, 255) is not None for c in v)):
                err("E_GRADE", f"$.grade.{key}", "must be [r,g,b] 0..255")
    if story.get("cam_range") not in (None, "authored"):
        cr = story["cam_range"]
        if not (isinstance(cr, (list, tuple)) and len(cr) == 2
                and _num(cr[0], 0.2, 400) and _num(cr[1], 0.2, 400) and cr[0] < cr[1]):
            err("E_CAM_RANGE", "$.cam_range", "must be 'authored' or [lo, hi] with lo < hi")

    seen = set()
    for bi, beat in enumerate(story["beats"]):
        bp = f"$.beats[{bi}]"
        if not isinstance(beat, dict):
            err("E_BEAT", bp, "beat must be an object")
            continue
        if not beat.get("id"):
            err("E_BEAT_ID", bp + ".id", "beat needs an id")
        elif beat["id"] in seen:
            err("E_BEAT_DUP", bp + ".id", f"duplicate beat id {beat['id']}")
        seen.add(beat.get("id"))
        cam = beat.get("cam") or {}
        if not isinstance(cam, dict) or not cam:
            err("E_CAM", bp + ".cam", "beat needs a cam {lon,lat,hd} (or moves)")
        else:
            if not cam.get("moves"):
                for k, lo, hi in (("lon", -180, 180), ("lat", -85, 85), ("hd", 0.008, 900)):
                    if _num(cam.get(k), lo, hi) is None:
                        err("E_CAM_KEY", f"{bp}.cam.{k}", f"{k} must be {lo}..{hi}")
            else:
                for mi, m in enumerate(cam["moves"]):
                    mp = f"{bp}.cam.moves[{mi}]"
                    if not (isinstance(m, (list, tuple)) and len(m) >= 4):
                        err("E_MOVE", mp, "move must be [t, lon, lat, hd(, ease)]")
                        continue
                    if _num(m[0], 0, 600) is None:
                        err("E_MOVE_T", mp, "t must be seconds from the beat start")
                    for j, (lo, hi) in ((1, (-180, 180)), (2, (-85, 85)), (3, (0.008, 900))):
                        if _num(m[j], lo, hi) is None:
                            err("E_MOVE_GEO", mp, f"component {j} must be {lo}..{hi}")
                    if len(m) > 4 and m[4] not in ("glide", "cut", "hard", "hold", "cruise"):
                        err("E_MOVE_EASE", mp, "ease must be glide|hold|cut|hard|cruise")
        plate = beat.get("plate") or {}
        if plate.get("state") and plate["state"] not in PLATE_STATES:
            # an unknown state renders as the base grade (the fills or the beat
            # carry the look), so this is a warning, not a blocker — UK's `red`
            # beat is exactly that.
            warn("W_PLATE_STATE", bp + ".plate.state",
                 f"state {plate['state']!r} is not a plate look; it renders as the "
                 f"base grade. Known: {sorted(PLATE_STATES)}")
        for fi, f in enumerate(plate.get("fills") or []):
            fp = f"{bp}.plate.fills[{fi}]"
            if not f.get("region"):
                err("E_FILL_REGION", fp, "fill needs a region")
            # `why` is optional: FILL_CONTEXT also accepts subject/said/target
            # and carried-in fills (a < 0), so its absence is not a warning.
        clauses = beat.get("clauses")
        if not isinstance(clauses, list) or not clauses:
            err("E_CLAUSES", bp + ".clauses", "beat needs at least one clause")
            continue
        for ci, c in enumerate(clauses):
            cp = f"{bp}.clauses[{ci}]"
            if not str(c.get("say") or "").strip():
                err("E_CLAUSE_SAY", cp, "clause needs `say`")
            cap = str(c.get("cap") or "")
            if cap and len(cap.split()) > MAX_CAPTION_WORDS:
                err("E_CAPTION_WORDS", cp + ".cap",
                    f"caption over {MAX_CAPTION_WORDS} words ({len(cap.split())})")
        for oi, ov in enumerate(beat.get("overlays") or []):
            op = f"{bp}.overlays[{oi}]"
            k = ov.get("kind")
            if k not in KINDS:
                err("E_OV_KIND", op, f"unknown overlay kind {k!r}")
                continue
            if k in TEXT_KINDS and not str(ov.get("text") or "").strip():
                err("E_OV_TEXT", op, f"{k} needs `text`")
            if k == "route" and not (isinstance(ov.get("pts"), list) and len(ov["pts"]) >= 2):
                err("E_OV_ROUTE", op, "route needs pts [[lon,lat], ...] (>=2)")
            if k == "border" and not (isinstance(ov.get("pts"), list) and len(ov["pts"]) >= 2):
                err("E_OV_BORDER", op, "border needs pts [[lon,lat], ...] (>=2)")
            # two split families: border (region + line) and the dingo twin
            # screen (seam / side / right camera); comp._twin_split decides
            twin = k == "split" and ("seam" in ov or isinstance(ov.get("right"), dict)) \
                and not ov.get("line")
            if k == "split" and not twin and not (ov.get("region") and isinstance(ov.get("line") or ov.get("pts"), list)
                                     and len(ov.get("line") or ov.get("pts") or []) >= 2):
                err("E_OV_SPLIT", op, "split needs region and line [[lon,lat], ...] (>=2)")
            if k == "rider" and not (isinstance(ov.get("pts"), list) and len(ov["pts"]) >= 2 and ov.get("icon")):
                err("E_OV_RIDER", op, "rider needs pts [[lon,lat], ...] and icon")
            if k == "beacon" and not (ov.get("geo") or ov.get("pos")):
                err("E_OV_BEACON", op, "beacon needs geo [lon,lat] or pos")
            if k == "magnifier" and not (ov.get("geo") or ov.get("pos")):
                err("E_OV_LENS", op, "magnifier needs geo [lon,lat] or pos")
            if k == "thumb" and not (ov.get("geo") or ov.get("pos")):
                err("E_OV_THUMB", op, "thumb needs geo [lon,lat] or pos")
            if k == "emblem" and not (ov.get("region") or ov.get("geo") or ov.get("pos")):
                err("E_OV_EMBLEM", op, "emblem needs a region or a geo")
            if k == "pipeline" and not (isinstance(ov.get("pts"), list) and len(ov["pts"]) >= 2):
                err("E_OV_PIPELINE", op, "pipeline needs pts [[lon,lat], ...] (>=2)")
            if k == "pipeline":
                for ei, e in enumerate(ov.get("ends") or []):
                    if not (isinstance(e, dict) and e.get("name") and isinstance(e.get("geo"), list)):
                        err("E_OV_PIPELINE", f"{op}.ends[{ei}]", "end needs name and geo")
            if k == "prop" and ov.get("path") is not None and not (
                    isinstance(ov["path"], list) and len(ov["path"]) >= 2):
                err("E_OV_PATH", op, "prop.path needs [[lon,lat], ...] (>=2)")
            if k == "prop" and ov.get("span") is not None and not (
                    isinstance(ov["span"], list) and len(ov["span"]) == 2):
                err("E_OV_PATH", op, "prop.span is [f0, f1] (0..1)")
            if k == "measure" and not (isinstance(ov.get("pts"), list) and len(ov["pts"]) >= 2):
                err("E_OV_MEASURE", op, "measure needs pts [[lon,lat],[lon,lat]]")
            if k in ("inset", "archive") and not ov.get("src"):
                err("E_OV_SRC", op, f"{k} needs `src` (a photo/still the bridge can resolve)")
            if k == "prop" and not ov.get("icon"):
                err("E_OV_ICON", op, "prop needs `icon` (name, model:name or extrude:name)")
            if k == "prop" and ov.get("track") is not None:
                tr = ov["track"]
                if not (isinstance(tr, dict) and isinstance(tr.get("pts"), list)
                        and len(tr["pts"]) >= 2):
                    err("E_OV_TRACK", op, "prop.track needs pts [[lon,lat], ...] (>=2)")
                elif tr.get("dur") is not None and _num(tr.get("dur"), 0.05, 600) is None:
                    err("E_OV_TRACK", op, "prop.track.dur must be 0.05..600 seconds")
            if k == "prop" and ov.get("enter") not in (None, "pop", "hold", "ride", "rise"):
                err("E_OV_ENTER", op, "prop.enter must be pop|hold|ride|rise")
            if k == "gauge" and not (isinstance(ov.get("rise"), list) and len(ov["rise"]) == 2):
                err("E_OV_GAUGE", op, "gauge needs rise [from, to] (and max, unit)")
            if k == "pulse" and not (ov.get("geo") or ov.get("pos")):
                err("E_OV_PULSE", op, "pulse needs geo [lon,lat] or pos")
            if k == "flag_card" and not ov.get("flag"):
                err("E_OV_FLAG", op, "flag_card needs `flag`")
            if k == "medallion" and not ov.get("src"):
                err("E_OV_SRC", op, "medallion needs `src` (a portrait under assets/)")
            if k == "compare" and not (ov.get("src") and ov.get("onto")):
                err("E_OV_COMPARE", op, "compare needs `src` and `onto` (region, Africa, or inline rings)")
            if k == "prop" and ov.get("ride") is not None:
                pts = (ov.get("ride") or {}).get("pts") if isinstance(ov.get("ride"), dict) else None
                if not (isinstance(pts, list) and len(pts) >= 2):
                    err("E_OV_RIDE", op, "prop ride needs pts [[lon,lat], ...] (>=2)")
            # two card families: stagecraft (`face`) and marks (`look` plane|cabin)
            if k == "card" and not ov.get("look") and \
                    ov.get("face") not in ("insert", "board", "title", "sold", "compass"):
                err("E_OV_CARD", op, "card needs face insert|board|title|sold|compass (or look plane|cabin)")
            if k == "number" and ov.get("count") is not None and ov.get("count") is not True:
                c = ov.get("count")
                ok_pair = isinstance(c, list) and len(c) == 2 and all(_num(v) is not None for v in c)
                if not (ok_pair or (isinstance(c, dict) and _num(c.get("to")) is not None)):
                    err("E_OV_COUNT", op, "number count needs true, [from, to], or {to, dur?, from?, fmt?}")
            if k == "pin" and not (ov.get("geo") or ov.get("pos")):
                err("E_OV_PIN", op, "pin needs geo or pos")
            if k == "timer" and ov.get("to") is None:
                err("E_OV_TIMER", op, "timer needs `to` (the value it counts up to)")
            if k == "ring" and not ov.get("geo"):
                err("E_OV_RING", op, "ring needs geo [lon, lat] and r (degrees)")
            if k == "flag_ring" and not (ov.get("geo") and ov.get("flags")):
                err("E_OV_FLAG_RING", op, "flag_ring needs geo and flags")
            if k == "ballot" and not ov.get("rows"):
                err("E_OV_BALLOT", op, "ballot needs rows [{text, check}]")
            a, b = ov.get("a", 0), ov.get("b")
            # a negative `a` continues a device born in an earlier beat (a persisted
            # fence, a fill already at full). A minute-long episode needs room
            # to point back at that birth.
            if _num(a, -180, 600) is None:
                err("E_OV_A", op, "a must be seconds from the beat start")
            if b is not None and _num(a) is not None and _num(b) is not None and float(b) <= float(a):
                err("E_OV_WINDOW", op, "b must be after a")
            if k == "hex_badge" and not _num(ov.get("size_w"), 0.05, 0.6):
                err("E_OV_SIZE", op, "hex_badge needs size_w 0.05..0.6")
            if k == "route" and ov.get("rider") is not None:
                rd = ov["rider"]
                # a bare string (flight branch: `rider: "airliner"`) is a tag the
                # compositor does not paint; only the dict form draws a rider
                if isinstance(rd, str):
                    pass
                elif not isinstance(rd, dict) or not str(rd.get("icon") or "").strip():
                    err("E_OV_RIDER", op, "route.rider needs {icon} (a props3d name)")
            if k == "route" and ov.get("stations") is not None:
                sts = ov["stations"]
                if not isinstance(sts, list) or not sts:
                    err("E_OV_STATIONS", op, "route.stations must be a non-empty list")
                else:
                    for si, st in enumerate(sts):
                        g = (st or {}).get("geo") if isinstance(st, dict) else None
                        if not (isinstance(g, (list, tuple)) and len(g) >= 2):
                            err("E_OV_STATIONS", f"{op}.stations[{si}]",
                                "station needs geo [lon, lat]")
            if k == "route" and isinstance(ov.get("ends"), list):
                for ei, en in enumerate(ov["ends"]):
                    g = (en or {}).get("geo") if isinstance(en, dict) else None
                    if g is not None and not (isinstance(g, (list, tuple)) and len(g) >= 2):
                        err("E_OV_ENDS", f"{op}.ends[{ei}]", "end geo must be [lon, lat]")
            if k == "prop" and ov.get("stage") not in (None, "enter", "hold", "exit"):
                err("E_OV_STAGE", op, "prop.stage must be enter|hold|exit")
            if k == "pathtext" and not (ov.get("text") and isinstance(ov.get("pts"), list) and len(ov["pts"]) >= 2):
                err("E_OV_PATHTEXT", op, "pathtext needs text and pts [[lon,lat],...]")
            if k == "loupe" and not (ov.get("geo") or ov.get("pos")):
                err("E_OV_LOUPE", op, "loupe needs geo [lon,lat] (what the glass looks at)")
            if k == "world_card" and not (ov.get("pos") or ov.get("geo")):
                err("E_OV_WORLDCARD", op, "world_card needs pos [x,y] or geo [lon,lat]")
            if k == "world_card" and ov.get("tilt") is not None and _num(ov.get("tilt"), -40, 40) is None:
                err("E_OV_WORLDCARD", op, "world_card.tilt must be degrees, -40..40")
            if k == "split" and twin:
                right = ov.get("right")
                if not (isinstance(right, dict) and _num(right.get("lon"), -180, 180) is not None
                        and _num(right.get("lat"), -85, 85) is not None
                        and _num(right.get("hd"), 0.2, 180) is not None):
                    err("E_OV_SPLIT", op, "split needs right {lon, lat, hd}")
        for fi, f in enumerate((beat.get("plate") or {}).get("fills") or []):
            if f.get("ease") is not None and _num(f.get("ease"), 0, 12) is None:
                err("E_FILL_EASE", f"{bp}.plate.fills[{fi}].ease", "ease must be seconds 0..12")

    if total is not None and total <= 0:
        err("E_TOTAL", "$.total", "timeline total must be > 0")
    return {"ok": not errors, "errors": errors, "warnings": warnings}


def validate_file(path: Path) -> dict:
    story = json.loads(Path(path).read_text())
    return validate(story)


def main(argv=None):
    argv = argv or sys.argv[1:]
    if not argv:
        print("usage: python3 -m v2core.schema <story_v2.json>")
        return 2
    rep = validate_file(Path(argv[0]))
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
