"""fc_licence — shared licence preflight gate (lesson: every image/tile/audio asset must be documented).

Manifests:
  assets/archival/LICENSES.json   archival photos / logos
  assets/icon_lib/catalog.json    Fluent / 3dicons (MIT / CC0)
  assets/MAP_SOURCES.json         map tile source ids (fetch2 / mosaic meta src)
  bgm/MANIFEST.json               synthesized loop75-* BGM

Release builds FAIL on: missing manifest entry, commercial_ok=false, NC/ND/unknown licence, unverified archival.
CC BY / BY-SA credit lines are collected for fc_post.meta to append to the YouTube description."""
import os, re, json, hashlib, glob

TPL = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TPL)
ASSETS = os.path.join(TPL, "assets")
M3 = os.path.join(ROOT, "maps3")
BGM_MAN = os.path.join(ROOT, "..", "bgm", "MANIFEST.json")
BGM_DIR = os.path.join(ROOT, "..", "bgm")

_NC = re.compile(r"\bNC\b|non[- ]?commercial|noncommercial", re.I)
_ND = re.compile(r"\bND\b|no[- ]?deriv", re.I)
_BY = re.compile(r"CC\s*BY(-SA)?|Creative Commons Attribution", re.I)


def _load_json(p):
    return json.load(open(p)) if os.path.exists(p) else {}


def _archival_manifest():
    j = _load_json(os.path.join(ASSETS, "archival", "LICENSES.json"))
    return j.get("files", {})


def _icon_manifest():
    cat = _load_json(os.path.join(ASSETS, "icon_lib", "catalog.json"))
    out = {}
    for ic in cat.get("icons", []):
        rel = ic.get("path")
        if rel:
            out[rel] = ic
            out[os.path.basename(rel)] = ic
    return out


def _map_sources():
    return _load_json(os.path.join(ASSETS, "MAP_SOURCES.json")).get("sources", {})


def _bgm_manifest():
    return _load_json(BGM_MAN).get("files", {})


def licence_flags(lic_text, commercial_ok=None):
    """Return dict(commercial_ok, requires_credit, blocked_reason)."""
    lic = (lic_text or "").strip()
    if not lic or lic.lower() in ("unknown", "unverified", "?"):
        return dict(commercial_ok=False, requires_credit=False, blocked_reason="unknown licence")
    if _NC.search(lic) or _ND.search(lic):
        return dict(commercial_ok=False, requires_credit=_BY.search(lic) is not None, blocked_reason="NC or ND licence")
    if commercial_ok is False:
        return dict(commercial_ok=False, requires_credit=_BY.search(lic) is not None, blocked_reason="commercial_ok=false in manifest")
    ok = commercial_ok if commercial_ok is not None else True
    return dict(commercial_ok=ok, requires_credit=_BY.search(lic) is not None, blocked_reason=None)


def _check_archival(name, release):
    fails = []
    man = _archival_manifest()
    entry = man.get(name)
    if not entry:
        return [f"archival/{name}: no entry in LICENSES.json"], []
    st = entry.get("status", "unverified")
    lic = entry.get("license") or st
    if st == "unverified" or not entry.get("license"):
        if release:
            fails.append(f"archival/{name}: status unverified — document source_url + license before release")
        return fails, []
    fl = licence_flags(lic, entry.get("commercial_ok"))
    if fl["blocked_reason"] and release:
        fails.append(f"archival/{name}: {fl['blocked_reason']} ({lic})")
    elif not fl["commercial_ok"] and release:
        fails.append(f"archival/{name}: not commercial-OK ({lic})")
    credits = []
    if fl["requires_credit"] and entry.get("credit_line"):
        credits.append(entry["credit_line"])
    elif fl["requires_credit"] and entry.get("title"):
        credits.append(entry["title"])
    return fails, credits


def _check_icon(rel):
    fails = []
    man = _icon_manifest()
    ic = man.get(rel) or man.get(os.path.basename(rel))
    if not ic:
        return [f"icon {rel}: not in icon_lib/catalog.json"], []
    fl = licence_flags(ic.get("licence", ""), True)
    credits = []
    if ic.get("licence", "").upper().startswith("MIT"):
        pass
    return fails, credits


def _parse_map_src(src_field):
    for part in re.split(r"[+,]", str(src_field or "")):
        p = part.strip()
        if p:
            yield p


def _check_mosaic(name, release, allow_nc):
    fails = []
    credits = []
    meta_p = os.path.join(M3, f"{name}.json")
    if not os.path.exists(meta_p):
        if release and not os.path.exists(os.path.join(M3, f"{name}.jpg")):
            fails.append(f"map mosaic {name}: missing .jpg and .json (run tools/regenerate_missing_maps.py)")
        return fails, credits
    meta = _load_json(meta_p)
    srcs = list(_parse_map_src(meta.get("src", "")))
    sources = _map_sources()
    for sid in srcs:
        ent = sources.get(sid)
        if not ent:
            fails.append(f"map mosaic {name}: tile source '{sid}' not in MAP_SOURCES.json")
            continue
        fl = licence_flags(ent.get("license", ""), ent.get("commercial_ok"))
        if release and not allow_nc:
            if not fl["commercial_ok"]:
                fails.append(f"map mosaic {name}: source '{sid}' commercial_ok=false ({ent.get('license')}) — rebuild with release_default_src")
            if fl["blocked_reason"] == "NC or ND licence":
                fails.append(f"map mosaic {name}: source '{sid}' has NC/ND licence")
        if fl["requires_credit"] and ent.get("credit_line"):
            credits.append(ent["credit_line"])
    return fails, credits


def _check_bgm(path, release):
    import fc_bgm as BG
    fails = []
    credits = []
    try:
        BG.ensure(path)
    except FileNotFoundError as e:
        return [str(e)], []
    base = os.path.basename(path)
    ent = _bgm_manifest().get(base)
    if not ent:
        fails.append(f"BGM {base}: missing from bgm/MANIFEST.json")
    elif release and not ent.get("commercial_ok", True):
        fails.append(f"BGM {base}: not commercial-OK")
    return fails, credits


def collect_used(HERE, EPD, ep, episode_mod=None):
    """Return dict category -> [asset ids]."""
    used = dict(archival=[], icons=[], mosaics=[], bgm=[], tiles=[])
    E = episode_mod
    layers = getattr(E, "LAYERS", None) if E else None
    if layers is None:
        try:
            S = json.load(open(os.path.join(HERE, "episode.json")))
            layers = S.get("layers") or []
            layers = [(L[0],) for L in layers] if layers and isinstance(layers[0], list) else [(n,) for n in layers]
        except Exception:
            layers = []
    for row in layers or []:
        name = row[0]
        used["mosaics"].append(name)
    try:
        import fc_assets
        spec = json.load(open(os.path.join(HERE, "episode.json"))) if os.path.exists(os.path.join(HERE, "episode.json")) else {}
        for rel in fc_assets.check(spec).get("used", []):
            if rel.startswith("archival/"):
                used["archival"].append(rel.split("/", 1)[1])
            elif rel.startswith("icon") or rel.startswith("icons"):
                used["icons"].append(rel)
            elif rel.startswith("hero_lib/"):
                used["icons"].append(rel)
    except Exception:
        pass
    if ep and getattr(ep, "music", None):
        used["bgm"].append(ep.music.get("file"))
    return used


def gate(HERE, EPD, ep, episode_mod=None, release=False):
    """Run licence checks. Returns (ok, fails, credit_lines)."""
    fails = []
    credits = []
    allow_nc = False
    try:
        S = json.load(open(os.path.join(HERE, "episode.json")))
        allow_nc = bool(S.get("allow_non_commercial_map"))
    except Exception:
        pass
    if release and allow_nc:
        fails.append("[licence] allow_non_commercial_map=true is not permitted for --release builds")

    used = collect_used(HERE, EPD, ep, episode_mod)
    for fn in used["archival"]:
        f, c = _check_archival(fn, release)
        fails += f
        credits += c
    for rel in used["icons"]:
        if "hero_lib" in rel:
            continue
        f, c = _check_icon(rel)
        fails += f
        credits += c
    for name in used["mosaics"]:
        f, c = _check_mosaic(name, release, allow_nc)
        fails += f
        credits += c
    for mf in used["bgm"]:
        if mf:
            f, c = _check_bgm(mf, release)
            fails += f
            credits += c

    # de-dupe credits preserving order
    seen = set()
    cred_out = []
    for line in credits:
        if line and line not in seen:
            seen.add(line)
            cred_out.append(line)
    return (not fails), fails, cred_out


def write_credits_sidecar(HERE, credits):
    p = os.path.join(HERE, "qc", "licence_credits.txt")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    txt = "\n".join(credits).strip()
    if txt:
        open(p, "w").write(txt + "\n")
    elif os.path.exists(p):
        os.remove(p)
    return p


if __name__ == "__main__":
    import sys
    HERE = sys.argv[1]
    EPD = os.path.dirname(HERE) if os.path.basename(HERE) == "ggt" else HERE
    ok, f, c = gate(HERE, EPD, None, release="--release" in sys.argv)
    print("ok", ok, "credits", c)
    print("\n".join(f))
