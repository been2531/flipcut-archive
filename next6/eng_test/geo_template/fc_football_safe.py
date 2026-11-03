"""fc_football_safe — preflight gate for football-tagged episodes (no club/FIFA logos, trophies, player photos, broadcast frames)."""
import json
import os
import re

TPL = os.path.dirname(os.path.abspath(__file__))

BANNED_TAG_RE = re.compile(
    r"(club[_-]?logo|fifa|uefa|premier[_-]?league|champions[_-]?league|trophy|world[_-]?cup[_-]?trophy|"
    r"player[_-]?photo|headshot|broadcast|match[_-]?frame|goal[_-]?replay|shirt[_-]?badge)",
    re.I,
)
BANNED_PATH_RE = re.compile(r"(fifa|uefa|premier|champions_league|club_logo|player_photo|trophy|broadcast_frame)", re.I)


def _episode_tags(spec):
    tags = spec.get("tags") or []
    if isinstance(tags, str):
        tags = [tags]
    return [str(t).lower() for t in tags]


def _collect_asset_strings(spec, src_text):
    out = []
    for e in spec.get("actors", []):
        kw = e.get("kw") or {}
        for k in ("photo", "file", "card", "logo", "image"):
            v = kw.get(k)
            if isinstance(v, dict) and v.get("file"):
                out.append(str(v["file"]))
            elif isinstance(v, str):
                out.append(v)
        if e.get("hero"):
            out.append(str(e["hero"]))
    for m in re.finditer(r"""archival_sticker\(\s*["']([^"']+)["']""", src_text):
        out.append(m.group(1))
    for m in re.finditer(r"""logo_card_sticker\([^)]*["']([^"']+)["']""", src_text):
        out.append(m.group(1))
    return out


def audit(spec, src_text="", icon_catalog_path=None):
    """Return (ok, messages) when episode is football-tagged."""
    if "football" not in _episode_tags(spec):
        return True, []
    msgs = []
    for s in _collect_asset_strings(spec, src_text):
        if BANNED_PATH_RE.search(s):
            msgs.append(f"banned asset path: {s}")
    cat_p = icon_catalog_path or os.path.join(TPL, "assets", "icon_lib", "catalog.json")
    if os.path.exists(cat_p):
        cat = json.load(open(cat_p))
        names = {ic.get("name", "") for ic in cat.get("icons", [])}
        for e in spec.get("actors", []):
            typ = e.get("type", "")
            kw = e.get("kw") or {}
            for ref in (typ, kw.get("icon"), kw.get("name")):
                if ref and BANNED_TAG_RE.search(str(ref)):
                    msgs.append(f"banned icon reference: {ref}")
            icn = kw.get("icon")
            if icn and icn in names and BANNED_TAG_RE.search(icn):
                msgs.append(f"banned catalog icon: {icn}")
    return (not msgs, msgs[:12])
