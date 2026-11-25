#!/usr/bin/env python3
"""Learn WHEN each selector module is used, from GGT (priority) + 4 Coggnize refs.

Detects zoom-in (affine scale) and other effect onsets, aligns each with the
transcript line, beat type, and first-vs-repeat mention, and also records
lines where the effect was not used. Writes learned_usage_rules.json (and an
ident-zoom slice). The selector and style tokens read these rules.

Cache: FLIPCUT_OUT_DIR/usage_rules_cache/<id>.events.json
Fresh (--fresh) deletes the cache first. Incremental reuses it. Rule bytes
must match when the caption set is unchanged.

    python3 learn_usage_rules.py
    python3 learn_usage_rules.py --verify --holdout RFJhzBwVFSs
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import statistics
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import cv2
import numpy as np

import ggt_env as GE
import audit_coverage as A
import selector as SEL
import ident_zoom_model as IZM

HERE = Path(__file__).resolve().parent
SEG56 = Path("/workspace/research/ggt_scene_seg56.json")
SUBS_DIR = Path("/workspace/research/ggt_refs/subs")
AUDIT_DIR = Path("/workspace/ggt_learning_test_output/coverage_audit/per_video")
COG_IDS = A.COG_IDS
# Detection floor only — same as existing GGT glide threshold. Policy tokens
# are derived from the events that pass this floor, not hand-set.
ZOOM_DETECT_PCT_S = 8.0
HOLD_ZOOM_PCT_S = 2.5
HOLD_PAN_H_S = 0.025
SAMPLE_FPS = 5.0
SAMPLE_W, SAMPLE_H = 360, 640
CACHE_VERSION = 2


def ident_like_zoom(e: dict) -> bool:
    """Keep zoom-ins that hold (ident), not hook glides or one-frame bumps."""
    return (float(e.get("hold_s") or 0) >= 0.4
            and float(e.get("magnitude") or 1) >= 1.15
            and float(e.get("in_s") or 0) >= 0.3)

# Noun classes used only to label first-vs-repeat mentions in the transcript.
OBJECT_CLASSES = {
    "ship": ("ship", "ships", "vessel", "vessels", "tanker", "tankers", "carrier",
             "carriers", "fleet", "convoy", "boat", "boats", "freighter"),
    "missile": ("missile", "missiles", "rocket", "rockets"),
    "drone": ("drone", "drones"),
    "aircraft": ("aircraft", "plane", "planes", "bomber", "bombers", "jet", "jets",
                 "fighter", "fighters", "airplane", "airplanes"),
    "helicopter": ("helicopter", "helicopters"),
    "tank": ("tank", "tanks"),
    "submarine": ("submarine", "submarines"),
    "landmark": ("bridge", "statue", "village", "building", "pentagon", "port"),
    "person": ("emperor", "president", "general", "prime minister"),
}

# Visual cue in the coverage audit → selector module.
AUDIT_ONSET_TO_MODULE = {
    "yellow_ring": "region_outline_glow",
    "green": "region_soft_wash",
    "red": "region_campaign_fill",
    "crimson": "region_flag_fill",
    "mute": "region_mute_outside",
    "fire": "fx_explosion_no_shake",
    "flash": "fx_explosion_no_shake",
    "arrows": "asset_motion_easing",
}

# Modules that the "always" list covers; usage is measured as video-level rate.
ALWAYS_CANDIDATES = [
    "typography_stroke", "typography_follow", "typography_eased_hops",
    "vector_borders", "zero_edge_smear", "photoreal_asset_bank",
    "color_grade", "audio_sfx_on_cuts",
]


def _round(x, n=3):
    if x is None:
        return None
    return round(float(x), n)


def _pct(vals, q):
    if not vals:
        return None
    a = np.asarray(sorted(float(v) for v in vals), dtype=np.float64)
    return _round(float(np.percentile(a, q)), 3)


def _med(vals):
    return _pct(vals, 50)


# ---------------------------------------------------------------------------
# Catalog / IO
# ---------------------------------------------------------------------------

def catalog_ids() -> list[str]:
    ggt = []
    if AUDIT_DIR.exists():
        for p in sorted(AUDIT_DIR.glob("*.json")):
            rec = json.loads(p.read_text())
            if rec.get("in_ggt_catalog") and rec.get("channel") == "ggt":
                ggt.append(rec["id"])
    if not ggt and SEG56.exists():
        ggt = list(json.loads(SEG56.read_text())["videos"].keys())
    # stable official order: sorted GGT, then the 4 Coggnize ids
    return sorted(set(ggt)) + [c for c in COG_IDS]


def discover_videos() -> dict[str, Path]:
    ids = catalog_ids()
    found = A.discover(A.DEFAULT_SEARCH, ids)
    return {k: found[k] for k in ids if k in found}


def channel_of(vid: str) -> str:
    return "coggnize" if vid in COG_IDS else "ggt"


# ---------------------------------------------------------------------------
# Captions
# ---------------------------------------------------------------------------

def caption_path(vid: str) -> Path | None:
    for name in (f"{vid}.en.json3", f"{vid}.en-orig.json3", f"{vid}.en.vtt"):
        p = SUBS_DIR / name
        if p.exists() and p.stat().st_size > 80:
            return p
    # also search research tree once
    for p in SUBS_DIR.glob(f"{vid}.*"):
        if p.suffix in {".json3", ".vtt", ".srt"} and p.stat().st_size > 80:
            return p
    return None


def _parse_json3(path: Path) -> list[dict]:
    data = json.loads(path.read_text())
    words: list[dict] = []
    for ev in data.get("events") or []:
        segs = ev.get("segs") or []
        if not segs:
            continue
        t0 = float(ev.get("tStartMs") or 0) / 1000.0
        for seg in segs:
            tok = (seg.get("utf8") or "").replace("\n", " ").strip()
            if not tok:
                continue
            t = t0 + float(seg.get("tOffsetMs") or 0) / 1000.0
            words.append({"t": _round(t, 3), "w": tok})
    return words


def _parse_vtt(path: Path) -> list[dict]:
    text = path.read_text(errors="replace")
    words = []
    # simple cue parser
    for m in re.finditer(
        r"(\d{2}:)?(\d{2}):(\d{2})\.(\d{3})\s-->\s.*?[\r\n]+(.*?)(?=\n\n|\n\d|\Z)",
        text, re.S,
    ):
        hh = int(m.group(1)[:-1]) if m.group(1) else 0
        ts = hh * 3600 + int(m.group(2)) * 60 + int(m.group(3)) + int(m.group(4)) / 1000.0
        body = re.sub(r"<[^>]+>", " ", m.group(5))
        body = re.sub(r"\s+", " ", body).strip()
        if body:
            words.append({"t": _round(ts, 3), "w": body})
    return words


def load_words(vid: str) -> list[dict]:
    p = caption_path(vid)
    if not p:
        return []
    if p.suffix == ".json3":
        return _parse_json3(p)
    return _parse_vtt(p)


def words_to_lines(words: list[dict], gap_s: float = 0.85) -> list[dict]:
    """Group timed words into spoken lines (pause-separated)."""
    if not words:
        return []
    lines, cur = [], [words[0]]
    for w in words[1:]:
        if w["t"] - cur[-1]["t"] > gap_s or (cur[-1]["w"].endswith((".", "?", "!")) and w["t"] - cur[-1]["t"] > 0.35):
            lines.append(cur)
            cur = [w]
        else:
            cur.append(w)
    if cur:
        lines.append(cur)
    out = []
    for i, grp in enumerate(lines):
        text = re.sub(r"\s+", " ", " ".join(w["w"] for w in grp)).strip()
        if not text:
            continue
        out.append({
            "i": i,
            "t0": _round(grp[0]["t"], 3),
            "t1": _round(grp[-1]["t"] + 0.35, 3),
            "text": text,
        })
    return out


def mention_class(text: str) -> list[str]:
    tl = re.findall(r"[a-zA-Z][a-zA-Z\-']+", text.lower())
    bag = set(tl)
    hit = []
    for cls, keys in OBJECT_CLASSES.items():
        if any(k in bag for k in keys):
            hit.append(cls)
    return hit


def caption_fingerprint(ids: list[str]) -> str:
    h = hashlib.sha1()
    # Sort so as_completed extract order cannot change the fingerprint.
    for vid in sorted(ids):
        p = caption_path(vid)
        if p:
            h.update(vid.encode())
            h.update(str(p.stat().st_size).encode())
            h.update(p.read_bytes()[:4096])
        else:
            h.update(f"{vid}:none".encode())
    return h.hexdigest()[:16]


# ---------------------------------------------------------------------------
# Zoom / size detection (seeded, deterministic)
# ---------------------------------------------------------------------------

def extract_frames(mp4: Path, fps: float, w: int, h: int) -> np.ndarray:
    raw = subprocess_ffmpeg(mp4, fps, w, h)
    n = len(raw) // (w * h * 3)
    if n <= 1:
        return np.zeros((0, h, w, 3), np.uint8)
    return np.frombuffer(raw, np.uint8)[: n * w * h * 3].reshape((n, h, w, 3))


def subprocess_ffmpeg(mp4: Path, fps: float, w: int, h: int) -> bytes:
    import subprocess
    return subprocess.check_output(
        [GE.ffmpeg(), "-v", "error", "-nostdin", "-i", str(mp4),
         "-vf", f"fps={fps},scale={w}:{h}:force_original_aspect_ratio=decrease,"
                f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=000000",
         "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
        timeout=180,
    )


def object_size_px_1080(bgr: np.ndarray) -> float:
    """Largest compact mid-size icon/asset in the typography-safe map band, @1080 width."""
    h, w = bgr.shape[:2]
    scale = 1080.0 / w
    y0, y1 = int(0.12 * h), int(0.66 * h)
    roi = bgr[y0:y1]
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 60, 160)
    mask = cv2.dilate(edges, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    n, _, st, _ = cv2.connectedComponentsWithStats(mask)
    best = 0.0
    area_band = roi.shape[0] * roi.shape[1]
    for i in range(1, n):
        a = int(st[i, cv2.CC_STAT_AREA])
        ww, hh = int(st[i, cv2.CC_STAT_WIDTH]), int(st[i, cv2.CC_STAT_HEIGHT])
        if a < 40 or a > 0.08 * area_band:
            continue
        if hh < 6 or ww < 6 or hh > 0.5 * roi.shape[0] or ww > 0.55 * roi.shape[1]:
            continue
        if a / max(1, ww * hh) < 0.15:
            continue
        best = max(best, max(ww, hh) * scale)
    return _round(best, 1) or 0.0


def analyze_zoom(mp4: Path) -> dict:
    """Deterministic zoom-in events via ORB affine scale, plus per-frame samples."""
    cv2.setRNGSeed(12345)
    frames = extract_frames(mp4, SAMPLE_FPS, SAMPLE_W, SAMPLE_H)
    if len(frames) < 4:
        return {"rows": [], "events": [], "samples": [], "duration_s": 0.0}
    orb = cv2.ORB_create(400)
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    my0, my1 = int(SAMPLE_H * 0.12), int(SAMPLE_H * 0.66)
    prev_kp = prev_des = None
    rows = []
    for i, fr in enumerate(frames):
        t = i / SAMPLE_FPS
        gray = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)[my0:my1, :]
        kp, des = orb.detectAndCompute(gray, None)
        rec = {"t": _round(t, 3), "zoom_in_pct_s": None, "zoom_signed": None,
               "pan_h_s": None, "size_px": object_size_px_1080(fr),
               "icon_px": IZM.icon_size_px_1080(fr),
               "cx": None, "cy": None, "is_cut": False}
        if prev_des is not None and des is not None and len(kp) >= 12 and len(prev_kp) >= 12:
            dt = 1.0 / SAMPLE_FPS
            matches = bf.match(prev_des, des)
            if len(matches) < 8:
                rec["is_cut"] = True
            elif len(matches) >= 10:
                matches = sorted(matches, key=lambda m: m.distance)[:80]
                src = np.float32([prev_kp[m.queryIdx].pt for m in matches]).reshape(-1, 1, 2)
                dst = np.float32([kp[m.trainIdx].pt for m in matches]).reshape(-1, 1, 2)
                cv2.setRNGSeed(12345 + i)
                M, inl = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC,
                                                     ransacReprojThreshold=2.5)
                if M is not None and inl is not None and int(inl.sum()) >= 7:
                    s = float(np.sqrt(M[0, 0] ** 2 + M[0, 1] ** 2))
                    if 0.4 <= s <= 2.5:
                        rec["zoom_signed"] = _round(s, 4)
                        rec["zoom_in_pct_s"] = _round((s - 1.0) / dt * 100.0, 2)
                        dx, dy = float(M[0, 2]), float(M[1, 2])
                        rec["pan_h_s"] = _round(float(np.hypot(dx, dy) / SAMPLE_H / dt), 4)
                        if abs(s - 1.0) > 0.02:
                            try:
                                p = np.linalg.solve(np.eye(2) - M[:, :2], M[:, 2])
                                rec["cx"] = _round(float(p[0]), 1)
                                rec["cy"] = _round(float(p[1]) + my0, 1)
                            except np.linalg.LinAlgError:
                                pass
                else:
                    rec["is_cut"] = True
        elif prev_des is not None:
            rec["is_cut"] = True
        rows.append(rec)
        prev_kp, prev_des = kp, des

    def _icon_at(idx, cx, cy):
        i = max(0, min(len(frames) - 1, idx))
        return IZM.icon_size_px_1080(frames[i], cx, cy)

    events = []
    i = 0
    while i < len(rows):
        z = rows[i]["zoom_in_pct_s"]
        if z is None or z < ZOOM_DETECT_PCT_S:
            i += 1
            continue
        j = i
        weak = 0
        while j + 1 < len(rows):
            zj = rows[j + 1]["zoom_in_pct_s"]
            if zj is not None and zj >= ZOOM_DETECT_PCT_S:
                j += 1
                weak = 0
                continue
            if zj is not None and zj >= 0 and weak < 1:
                j += 1
                weak += 1
                continue
            break
        run = rows[i:j + 1]
        valid = [r for r in run if r["zoom_in_pct_s"] is not None]
        if len(valid) < 2:
            i = j + 1
            continue
        mag = 1.0
        for r in valid:
            if r["zoom_signed"]:
                mag *= r["zoom_signed"]
        t0, t1 = valid[0]["t"], valid[-1]["t"]
        hold_s = 0.0
        k = j + 1
        while k < len(rows):
            r = rows[k]
            zin = r["zoom_in_pct_s"]
            pan = r["pan_h_s"] if r["pan_h_s"] is not None else 0.0
            if zin is None:
                break
            if abs(zin) <= HOLD_ZOOM_PCT_S and pan <= HOLD_PAN_H_S:
                hold_s += 1.0 / SAMPLE_FPS
                k += 1
                continue
            break
        mid = max(1, len(valid) // 3)
        front = np.mean([r["zoom_in_pct_s"] for r in valid[:mid]])
        back = np.mean([r["zoom_in_pct_s"] for r in valid[-mid:]])
        out_s = 0.0
        while k < len(rows):
            r = rows[k]
            zin = r["zoom_in_pct_s"]
            if zin is not None and zin <= -ZOOM_DETECT_PCT_S:
                out_s += 1.0 / SAMPLE_FPS
                k += 1
                continue
            break
        cxs = [r["cx"] for r in valid if r.get("cx") is not None]
        cys = [r["cy"] for r in valid if r.get("cy") is not None]
        cx = float(np.median(cxs)) if cxs else None
        cy = float(np.median(cys)) if cys else None
        i_before = int(round(t0 * SAMPLE_FPS))
        i_peak = int(round((t1 + min(0.35, 0.5 * hold_s)) * SAMPLE_FPS))
        events.append({
            "t0": t0,
            "t1": t1,
            "in_s": _round(max(1.0 / SAMPLE_FPS, t1 - t0), 3),
            "hold_s": _round(hold_s, 3),
            "out_s": _round(out_s, 3),
            "magnitude": _round(mag, 3),
            "size_before_px": valid[0]["size_px"],
            "size_after_px": valid[-1]["size_px"],
            "icon_before_px": _icon_at(i_before, cx, cy) or valid[0].get("icon_px") or 0.0,
            "icon_peak_px": _icon_at(i_peak, cx, cy) or 0.0,
            "ease_front_back_ratio": _round((front / back) if back else None, 3),
            "peak_in_pct_s": _round(max(r["zoom_in_pct_s"] for r in valid), 2),
            "cx": _round(cx, 1) if cx is not None else None,
            "cy": _round(cy, 1) if cy is not None else None,
        })
        i = j + 1
    duration_s = (len(frames) - 1) / SAMPLE_FPS if frames is not None and len(frames) else 0.0
    samples = [{"t": r["t"], "zoom_in_pct_s": r["zoom_in_pct_s"], "pan_h_s": r["pan_h_s"],
                "size_px": r["size_px"], "icon_px": r["icon_px"], "is_cut": r["is_cut"]}
               for r in rows]
    return {"rows": [{"t": r["t"], "zoom_in_pct_s": r["zoom_in_pct_s"],
                      "size_px": r["size_px"]} for r in rows],
            "events": events, "samples": samples, "duration_s": _round(duration_s, 3)}



# ---------------------------------------------------------------------------
# Audit / scene-seg side effects
# ---------------------------------------------------------------------------

def load_audit(vid: str) -> dict:
    p = AUDIT_DIR / f"{vid}.json"
    return json.loads(p.read_text()) if p.exists() else {}


def load_seg56() -> dict:
    return json.loads(SEG56.read_text()) if SEG56.exists() else {"videos": {}}


def scene_type_at(seg56: dict, vid: str, t: float) -> str | None:
    v = (seg56.get("videos") or {}).get(vid)
    if not v:
        return None
    for s in v.get("segments") or []:
        if float(s["t0"]) - 1e-6 <= t <= float(s["t1"]) + 1e-6:
            return s.get("scene_type")
    return None


def cut_rate_at(audit: dict, t: float, window: float = 3.0) -> float:
    cuts = [x["t"] for x in (audit.get("transition_list") or []) if x.get("type") == "cut"]
    n = sum(1 for c in cuts if abs(c - t) <= window)
    return _round(n / (2 * window), 3)


def audit_effect_events(vid: str, audit: dict) -> list[dict]:
    evs = []
    onsets = audit.get("fill_onsets") or {}
    # green/red/crimson from fill_onsets
    for key, mod in (("green", "region_soft_wash"),
                     ("red", "region_campaign_fill"),
                     ("crimson", "region_flag_fill")):
        for o in onsets.get(key) or []:
            evs.append({"module": mod, "t0": _round(o.get("t0"), 3),
                        "hold_s": _round(o.get("hold_s"), 3),
                        "source": "audit_fill"})
    # yellow ring / mute / fire / arrows from shots (2 fps): onset when cue rises
    shots = audit.get("shots") or []
    def _onset(field, thresh, module, source):
        prev = 0.0
        started = None
        for s in shots:
            v = float(s.get(field) or 0.0)
            if v >= thresh and prev < thresh:
                started = float(s["t0"])
            if started is not None and v < thresh:
                evs.append({"module": module, "t0": _round(started, 3),
                            "hold_s": _round(float(s["t0"]) - started, 3),
                            "source": source})
                started = None
            prev = v
        if started is not None and shots:
            evs.append({"module": module, "t0": _round(started, 3),
                        "hold_s": _round(float(shots[-1]["t1"]) - started, 3),
                        "source": source})

    _onset("yellow_ring_max", 0.04, "region_outline_glow", "audit_ring")
    _onset("mute_dv_max", -8.0, "region_mute_outside", "audit_mute")
    # mute_dv is more negative when muted; threshold on magnitude
    # fix: shots store mute_dv_max as negative. onset when value <= -8
    # The helper above uses >= thresh which is wrong for mute. Rebuild mute:
    evs[:] = [e for e in evs if e["module"] != "region_mute_outside"]
    prev = 0.0
    started = None
    for s in shots:
        v = float(s.get("mute_dv_max") or 0.0)
        if v <= -8.0 and prev > -8.0:
            started = float(s["t0"])
        if started is not None and v > -8.0:
            evs.append({"module": "region_mute_outside", "t0": _round(started, 3),
                        "hold_s": _round(float(s["t0"]) - started, 3),
                        "source": "audit_mute"})
            started = None
        prev = v
    if started is not None and shots:
        evs.append({"module": "region_mute_outside", "t0": _round(started, 3),
                    "hold_s": _round(float(shots[-1]["t1"]) - started, 3),
                    "source": "audit_mute"})

    _onset("fire_max", 0.04, "fx_explosion_no_shake", "audit_fire")
    _onset("arrows_max", 1.0, "asset_motion_easing", "audit_arrows")
    # sfx near cuts → audio_sfx_on_cuts (event-level, also always-candidate)
    sfx = (audit.get("audio") or {}).get("sfx_events") or []
    cuts = [x["t"] for x in (audit.get("transition_list") or []) if x.get("type") == "cut"]
    for s in sfx:
        t = float(s.get("t0") or 0)
        if any(abs(t - c) <= 0.35 for c in cuts):
            evs.append({"module": "audio_sfx_on_cuts", "t0": _round(t, 3),
                        "hold_s": 0.0, "source": "audit_sfx_on_cut"})
    # typography appear spikes → ident_tag candidates (map-label count jump)
    prev_n = None
    for s in shots:
        n = float(s.get("n_map_label_max") or 0)
        if prev_n is not None and n - prev_n >= 8:
            evs.append({"module": "ident_tag", "t0": _round(float(s["t0"]), 3),
                        "hold_s": _round(float(s.get("dur_s") or 0.5), 3),
                        "source": "audit_label_spike"})
        prev_n = n
    return evs


def extract_video_events(vid: str, mp4: Path, seg56: dict) -> dict:
    zoom = analyze_zoom(mp4)
    audit = load_audit(vid)
    effects = audit_effect_events(vid, audit)
    cuts = []
    for tr in (audit.get("transition_list") or audit.get("transitions") or []):
        if not isinstance(tr, dict):
            continue
        if (tr.get("type") or tr.get("kind") or "") == "cut":
            cuts.append(_round(float(tr.get("t") or tr.get("t0") or tr.get("time") or 0), 3))
    for s in zoom.get("samples") or []:
        if s.get("is_cut"):
            cuts.append(s["t"])
    cuts = sorted(set(cuts))
    zoom_evs = []
    for e in zoom["events"]:
        zoom_evs.append({
            "module": "ident_zoom",
            "t0": e["t0"],
            "t1": e["t1"],
            "in_s": e["in_s"],
            "hold_s": e["hold_s"],
            "out_s": e["out_s"],
            "magnitude": e["magnitude"],
            "size_before_px": e.get("icon_before_px") or e["size_before_px"],
            "size_after_px": e.get("icon_peak_px") or e["size_after_px"],
            "icon_before_px": e.get("icon_before_px"),
            "icon_peak_px": e.get("icon_peak_px"),
            "blob_before_px": e["size_before_px"],
            "blob_after_px": e["size_after_px"],
            "ease_front_back_ratio": e["ease_front_back_ratio"],
            "peak_in_pct_s": e["peak_in_pct_s"],
            "source": "orb_affine",
        })
        if e["hold_s"] and e["hold_s"] >= 0.4:
            zoom_evs.append({
                "module": "ident_hold",
                "t0": _round(e["t1"], 3),
                "hold_s": e["hold_s"],
                "source": "hold_after_zoom",
            })
    return {
        "id": vid,
        "channel": channel_of(vid),
        "path": str(mp4),
        "cache_version": CACHE_VERSION,
        "duration_s": zoom.get("duration_s") or 0.0,
        "samples": zoom.get("samples") or [],
        "cuts": cuts,
        "zoom_events": zoom_evs,
        "effect_events": effects,
        "audit_static_frac": (audit.get("camera") or {}).get("static_frac"),
        "n_zoom_rows": len(zoom["rows"]),
    }


def _extract_job(args):
    vid, path_s = args
    return extract_video_events(vid, Path(path_s), {})


# ---------------------------------------------------------------------------
# Alignment + rule derivation
# ---------------------------------------------------------------------------

def stamp_features(row: dict, rec: dict) -> dict:
    """Attach visual/structural features measured at row time."""
    t = float(row.get("t0") or row.get("line_t0") or 0.0)
    dur = float(rec.get("duration_s") or 0.0)
    if not row.get("size_before_px"):
        row["size_before_px"] = IZM.sample_size_at(rec, t)
    row["quiet_s"] = IZM.quiet_since(rec, t)
    row["beat_pos"] = IZM.beat_pos(t, dur)
    row["named"] = IZM.has_named_referent(row.get("line") or "")
    row["shot"] = IZM.shot_class(row.get("beat_type"))
    row["duration_s"] = dur
    return row


def align_events(rec: dict, words: list[dict], lines: list[dict], seg56: dict) -> list[dict]:
    vid = rec["id"]
    mentioned: set[str] = set()
    aligned = []
    evs = []
    for e in rec.get("zoom_events") or []:
        if e.get("module") == "ident_zoom" and not ident_like_zoom(e):
            continue
        evs.append(e)
    evs += list(rec.get("effect_events") or [])
    evs = sorted(evs, key=lambda e: (e.get("t0") or 0, e["module"], e.get("source") or ""))
    for e in evs:
        t = float(e.get("t0") or 0)
        line = next((ln for ln in lines if ln["t0"] - 0.15 <= t <= ln["t1"] + 0.6), None)
        if line is None:
            # nearest line within 1.25s
            near = [ln for ln in lines if abs(((ln["t0"] + ln["t1"]) / 2) - t) <= 1.25]
            if near:
                line = min(near, key=lambda ln: abs(((ln["t0"] + ln["t1"]) / 2) - t))
        text = line["text"] if line else ""
        classes = mention_class(text)
        first, repeat = [], []
        for c in classes:
            if c in mentioned:
                repeat.append(c)
            else:
                first.append(c)
                mentioned.add(c)
        # word offset: first object word in the line vs zoom start
        word_off = None
        if line and words:
            keys = set()
            for c in classes:
                keys.update(OBJECT_CLASSES[c])
            for w in words:
                if line["t0"] - 0.05 <= w["t"] <= line["t1"] + 0.05:
                    tok = re.sub(r"[^a-z]+", "", w["w"].lower())
                    if tok in keys:
                        word_off = _round(t - w["t"], 3)
                        break
            if word_off is None and words:
                # offset to line start
                word_off = _round(t - line["t0"], 3)
        beat = scene_type_at(seg56, vid, t) or "unknown"
        aligned.append(stamp_features({
            **{k: e[k] for k in e},
            "line_t0": None if not line else line["t0"],
            "line_t1": None if not line else line["t1"],
            "line": text,
            "beat_type": beat,
            "first_mentions": first,
            "repeat_mentions": repeat,
            "word_offset_s": word_off,
            "has_caption": bool(line),
            "used": True,
        }, rec))
        # mark classes mentioned even if no event? handled in unused pass
    # After walking events in time, also walk lines to keep mention set honest
    return aligned


def unused_rows(rec: dict, lines: list[dict], aligned: list[dict], modules: list[str],
                seg56: dict) -> list[dict]:
    """One negative example per (line, module) with no event in the line window."""
    used = defaultdict(list)
    for e in aligned:
        if e.get("line_t0") is None:
            continue
        used[e["module"]].append((e["line_t0"], e["line_t1"]))
    mentioned: set[str] = set()
    rows = []
    for ln in lines:
        classes = mention_class(ln["text"])
        first, repeat = [], []
        for c in classes:
            (repeat if c in mentioned else first).append(c)
            mentioned.add(c)
        beat = scene_type_at(seg56, rec["id"], ln["t0"]) or "unknown"
        for mod in modules:
            hit = any(not (ln["t1"] < a or ln["t0"] > b) for a, b in used.get(mod, []))
            if hit:
                continue
            rows.append(stamp_features({
                "module": mod,
                "t0": ln["t0"],
                "line_t0": ln["t0"],
                "line_t1": ln["t1"],
                "line": ln["text"],
                "beat_type": beat,
                "first_mentions": first,
                "repeat_mentions": repeat,
                "used": False,
                "has_caption": True,
            }, rec))
    return rows


def derive_rules(all_aligned: list[dict], all_unused: list[dict],
                 always_rates: dict, caption_fp: str) -> dict:
    """Data-driven fire / skip rules and ident-zoom tokens. GGT has priority."""
    modules = sorted({e["module"] for e in all_aligned + all_unused} | set(ALWAYS_CANDIDATES))
    ggt_al = [e for e in all_aligned if e.get("channel") == "ggt"]
    ggt_un = [e for e in all_unused if e.get("channel") == "ggt"]
    cog_al = [e for e in all_aligned if e.get("channel") == "coggnize"]

    def subset(rows, pred):
        return [r for r in rows if pred(r)]

    out_modules = {}
    for mod in modules:
        used = [e for e in ggt_al if e["module"] == mod]
        unused = [e for e in ggt_un if e["module"] == mod]
        # Also count used events that had no caption as used but skip condition stats
        cap_used = [e for e in used if e.get("has_caption")]
        n_used, n_unused = len(used), len(unused)
        n_cap = len(cap_used)

        def rate(pred):
            u = subset(cap_used, pred)
            n = subset(unused, pred)
            tot = len(u) + len(n)
            if tot < 3:
                return None
            return {"n_used": len(u), "n_unused": len(n), "n": tot,
                    "rate": _round(len(u) / tot, 3)}

        conditions = {
            "first_mention": rate(lambda r: bool(r.get("first_mentions"))),
            "repeat_mention": rate(lambda r: bool(r.get("repeat_mentions")) and not r.get("first_mentions")),
            "any_object_mention": rate(lambda r: bool(r.get("first_mentions") or r.get("repeat_mentions"))),
            "no_object_mention": rate(lambda r: not (r.get("first_mentions") or r.get("repeat_mentions"))),
        }
        # per beat type
        beats = sorted({r.get("beat_type") or "unknown" for r in cap_used + unused})
        beat_rates = {}
        for b in beats:
            br = rate(lambda r, b=b: (r.get("beat_type") or "unknown") == b)
            if br:
                beat_rates[b] = br
        conditions["by_beat_type"] = beat_rates

        fire, skip = [], []
        # Fire when a condition has support and usage rate clearly above baseline.
        baseline = (n_cap / max(1, n_cap + len(unused))) if (n_cap + len(unused)) else 0.0
        for name, st in conditions.items():
            if name == "by_beat_type":
                for b, st_b in st.items():
                    if st_b["n"] >= 5 and st_b["rate"] >= max(0.45, baseline + 0.12):
                        fire.append({"when": "beat_type", "beat_type": b, **st_b})
                    elif st_b["n"] >= 8 and st_b["n_used"] >= 2 and st_b["rate"] <= min(0.20, max(0.0, baseline - 0.10)):
                        skip.append({"when": "beat_type", "beat_type": b, **st_b})
                continue
            if not st:
                continue
            if st["n"] >= 5 and st["rate"] >= max(0.45, baseline + 0.12):
                fire.append({"when": name, **st})
            elif st["n"] >= 8 and st["n_used"] >= 2 and st["rate"] <= min(0.20, max(0.0, baseline - 0.10)):
                skip.append({"when": name, **st})

        always = bool(always_rates.get(mod, 0) >= 0.90)
        if always:
            # always-on typography/border modules are not line-triggered
            fire, skip = [], []
        tokens = {}
        if mod == "ident_zoom" and used:
            tokens = {
                "ident_zoom_in_s": _med([e.get("in_s") for e in used if e.get("in_s") is not None]),
                "ident_zoom_in_s_p10_p90": [
                    _pct([e["in_s"] for e in used if e.get("in_s") is not None], 10),
                    _pct([e["in_s"] for e in used if e.get("in_s") is not None], 90),
                ],
                "ident_zoom_hold_s": _med([e.get("hold_s") for e in used if e.get("hold_s") is not None]),
                "ident_zoom_hold_s_p10_p90": [
                    _pct([e["hold_s"] for e in used if e.get("hold_s") is not None], 10),
                    _pct([e["hold_s"] for e in used if e.get("hold_s") is not None], 90),
                ],
                "ident_zoom_out_s": _med([e.get("out_s") for e in used if e.get("out_s") is not None]),
                "ident_zoom_magnitude": _med([e.get("magnitude") for e in used if e.get("magnitude")]),
                "ident_zoom_target_px": _med(
                    IZM.trusted_icon_sizes([e.get("icon_peak_px") or e.get("size_after_px") for e in used])
                ),
                "ident_zoom_size_before_px": _med(
                    IZM.trusted_icon_sizes([e.get("icon_before_px") or e.get("size_before_px") for e in used])
                ),
                "ident_zoom_target_source": "peak_icon",
                "ident_zoom_size_driven": True,
                "ident_zoom_word_offset_s": _med([e.get("word_offset_s") for e in used if e.get("word_offset_s") is not None]),
                "ident_zoom_word_offset_s_p10_p90": [
                    _pct([e["word_offset_s"] for e in used if e.get("word_offset_s") is not None], 10),
                    _pct([e["word_offset_s"] for e in used if e.get("word_offset_s") is not None], 90),
                ],
            }

        if mod == "ident_zoom":
            # Object-type keywords do not predict GGT ident zooms (measured).
            # Zooms that do occur start near the spoken line; episode application
            # uses that timing on lines the episode spec marks as intro/focus.
            tokens["apply"] = "episode_asset_intro_or_focus_with_learned_timing"
            cap = [e for e in used if e.get("has_caption") and e.get("line_t0") is not None]
            if cap:
                offs = [float(e["t0"]) - float(e["line_t0"]) for e in cap]
                tokens["line_start_offset_p50_s"] = _med(offs)
                tokens["frac_within_1s_of_line_start"] = _round(
                    sum(1 for o in offs if abs(o) <= 1.0) / len(offs), 3)

        cog_n = sum(1 for e in cog_al if e["module"] == mod)
        out_modules[mod] = {
            "always": always,
            "ggt_used": n_used,
            "ggt_unused": n_unused,
            "ggt_used_with_caption": n_cap,
            "ggt_baseline_rate": _round(baseline, 3),
            "cog_used": cog_n,
            "fire": fire,
            "skip": skip,
            "conditions": {k: v for k, v in conditions.items() if k != "by_beat_type"},
            "beat_type_rates": beat_rates,
            "tokens": tokens,
        }

    counts = {
        "n_ggt": sum(1 for e in all_aligned if e.get("channel") == "ggt" and e["module"] == "ident_zoom"
                     or False),
    }
    # clearer counts
    counts = {
        "ggt_ident_zoom_events": sum(1 for e in ggt_al if e["module"] == "ident_zoom"),
        "ggt_ident_zoom_with_caption": sum(1 for e in ggt_al if e["module"] == "ident_zoom" and e.get("has_caption")),
        "ggt_ident_zoom_first_mention": sum(1 for e in ggt_al if e["module"] == "ident_zoom" and e.get("first_mentions")),
        "ggt_ident_zoom_repeat_mention": sum(1 for e in ggt_al if e["module"] == "ident_zoom" and e.get("repeat_mentions") and not e.get("first_mentions")),
        "ggt_ident_zoom_unused_lines": sum(1 for e in ggt_un if e["module"] == "ident_zoom"),
        "cog_ident_zoom_events": sum(1 for e in cog_al if e["module"] == "ident_zoom"),
        "ggt_effect_events": len([e for e in ggt_al if e["module"] != "ident_zoom"]),
        "cog_effect_events": len([e for e in cog_al if e["module"] != "ident_zoom"]),
    }
    # Feature-based ident_zoom model (visual + structural), GGT only.
    iz_used = [e for e in ggt_al if e["module"] == "ident_zoom"]
    iz_unused = [e for e in ggt_un if e["module"] == "ident_zoom"]
    # recs are not in scope here; features are already stamped on the rows.
    iz_model = IZM.fit_ident_zoom_tree(iz_used, iz_unused, recs=None)
    iz_model["rules_plain"] = IZM.summarize_tree(iz_model)
    if "ident_zoom" in out_modules:
        out_modules["ident_zoom"]["model"] = iz_model
        # Episode still zooms on script intro/focus; the tree is the when-predictor.
        out_modules["ident_zoom"]["apply"] = "episode_intro_or_focus_or_learned_model"
        (out_modules["ident_zoom"].get("tokens") or {}).update({
            "apply": "episode_intro_or_focus_or_learned_model",
        })
        if iz_model.get("train"):
            out_modules["ident_zoom"]["model_train"] = iz_model["train"]

    return {
        "schema": "flipcut.learned_usage_rules/1.0",
        "priority": "ggt_then_coggnize_4",
        "cog_ids": list(COG_IDS),
        "caption_fingerprint": caption_fp,
        "counts": counts,
        "modules": out_modules,
        "always": [m for m, r in always_rates.items() if r >= 0.90],
        "ident_zoom_model": iz_model,
    }


def predict_module(rules: dict, module: str, context: dict) -> bool:
    """Apply learned fire/skip rules or the ident-zoom feature model."""
    rec = (rules.get("modules") or {}).get(module)
    if not rec:
        return module in (rules.get("always") or [])
    if rec.get("always"):
        return True
    apply = rec.get("apply") or (rec.get("tokens") or {}).get("apply")
    if module == "ident_zoom":
        model = rec.get("model") or rules.get("ident_zoom_model")
        feat = IZM.features_from_row(context, None)
        model_hit = IZM.predict_ident_zoom(model, feat) if model else False
        if apply in ("episode_intro_or_focus_or_learned_model",
                     "episode_asset_intro_or_focus_with_learned_timing"):
            # Holdout GGT lines have no episode focus_assets; the model is the predictor.
            # Episode render may also pass focus_assets / first_mentions.
            if context.get("focus_assets") or context.get("focus"):
                return True
            if model:
                return model_hit
            return bool(context.get("first_mentions"))
        if model:
            return model_hit
    # skip first
    first = bool(context.get("first_mentions"))
    repeat = bool(context.get("repeat_mentions")) and not first
    any_obj = first or bool(context.get("repeat_mentions"))
    beat = context.get("beat_type") or "unknown"
    for s in rec.get("skip") or []:
        w = s.get("when")
        if w == "first_mention" and first:
            return False
        if w == "repeat_mention" and repeat:
            return False
        if w == "any_object_mention" and any_obj:
            return False
        if w == "no_object_mention" and not any_obj:
            return False
        if w == "beat_type" and beat == s.get("beat_type"):
            return False
    fired = False
    has_fire = bool(rec.get("fire"))
    for f in rec.get("fire") or []:
        w = f.get("when")
        if w == "first_mention" and first:
            fired = True
        elif w == "repeat_mention" and repeat:
            fired = True
        elif w == "any_object_mention" and any_obj:
            fired = True
        elif w == "no_object_mention" and not any_obj:
            fired = True
        elif w == "beat_type" and beat == f.get("beat_type"):
            fired = True
    if has_fire:
        return fired
    # no distinctive fire rule: do not invent a trigger
    return False


def holdout_eval(rules_wo: dict, hold_aligned: list[dict], hold_unused: list[dict]) -> dict:
    modules = sorted((rules_wo.get("modules") or {}).keys())
    # skip always-on modules for P/R (they would inflate)
    modules = [m for m in modules if not (rules_wo["modules"][m].get("always"))]
    tp = fp = fn = tn = 0
    per = {}
    for mod in modules:
        actual_used = {(round(e["line_t0"], 2), e.get("line") or "")
                       for e in hold_aligned if e["module"] == mod and e.get("line_t0") is not None}
        actual_unused = {(round(e["line_t0"], 2), e.get("line") or "")
                         for e in hold_unused if e["module"] == mod}
        keys = actual_used | actual_unused
        tpm = fpm = fnm = tnm = 0
        for key in keys:
            # find context
            rows = [e for e in hold_aligned + hold_unused
                    if e["module"] == mod and e.get("line_t0") is not None
                    and (round(e["line_t0"], 2), e.get("line") or "") == key]
            if not rows:
                continue
            ctx = rows[0]
            pred = predict_module(rules_wo, mod, ctx)
            actual = key in actual_used
            if pred and actual:
                tpm += 1
            elif pred and not actual:
                fpm += 1
            elif (not pred) and actual:
                fnm += 1
            else:
                tnm += 1
        tp += tpm; fp += fpm; fn += fnm; tn += tnm
        prec = tpm / (tpm + fpm) if (tpm + fpm) else None
        reca = tpm / (tpm + fnm) if (tpm + fnm) else None
        per[mod] = {"tp": tpm, "fp": fpm, "fn": fnm, "tn": tnm,
                    "precision": _round(prec, 3) if prec is not None else None,
                    "recall": _round(reca, 3) if reca is not None else None}
    prec = tp / (tp + fp) if (tp + fp) else None
    reca = tp / (tp + fn) if (tp + fn) else None
    zooms = [e for e in hold_aligned
             if e["module"] == "ident_zoom" and e.get("has_caption")
             and e.get("line_t0") is not None]
    timing = None
    if zooms:
        offs = [float(e["t0"]) - float(e["line_t0"]) for e in zooms]
        timing = {
            "n": len(zooms),
            "frac_within_1s_of_line_start": _round(
                sum(1 for o in offs if abs(o) <= 1.0) / len(offs), 3),
            "offset_p50_s": _med(offs),
        }
    return {
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "precision": _round(prec, 3) if prec is not None else None,
        "recall": _round(reca, 3) if reca is not None else None,
        "per_module": per,
        "ident_zoom_timing": timing,
    }


def rules_for_compare(doc: dict) -> dict:
    """Drop volatile fields before equality checks."""
    d = json.loads(json.dumps(doc))
    d.pop("generated_at", None)
    d.pop("holdout", None)
    d.pop("verify", None)
    return d


def rules_diff(a: dict, b: dict, limit: int = 20) -> list[str]:
    """Compact path list of value mismatches after dropping volatile fields."""
    a, b = rules_for_compare(a), rules_for_compare(b)
    out: list[str] = []

    def walk(x, y, path: str) -> None:
        if len(out) >= limit:
            return
        if type(x) is not type(y):
            out.append(f"{path}: type {type(x).__name__} vs {type(y).__name__}")
            return
        if isinstance(x, dict):
            keys = sorted(set(x) | set(y))
            for k in keys:
                if k not in x:
                    out.append(f"{path}.{k}: missing in a")
                elif k not in y:
                    out.append(f"{path}.{k}: missing in b")
                else:
                    walk(x[k], y[k], f"{path}.{k}" if path else k)
        elif isinstance(x, list):
            if len(x) != len(y):
                out.append(f"{path}: len {len(x)} vs {len(y)}")
                n = min(len(x), len(y), 5)
                for i in range(n):
                    if x[i] != y[i]:
                        walk(x[i], y[i], f"{path}[{i}]")
                return
            for i, (xi, yi) in enumerate(zip(x, y)):
                if xi != yi:
                    walk(xi, yi, f"{path}[{i}]")
        elif x != y:
            out.append(f"{path}: {x!r} vs {y!r}")

    walk(a, b, "")
    return out


# ---------------------------------------------------------------------------
# Always-on rates (video-level)
# ---------------------------------------------------------------------------

def always_rates(audits_by_id: dict) -> dict:
    """Heuristic video-level presence for 'always' typography/border/sfx modules."""
    n = 0
    hits = Counter()
    for vid, a in audits_by_id.items():
        if channel_of(vid) != "ggt":
            continue
        n += 1
        text = a.get("text") or {}
        if (text.get("text_area_p90") or 0) > 0.01:
            hits["typography_stroke"] += 1
            hits["typography_follow"] += 1
            hits["typography_eased_hops"] += 1
        # borders / smear / bank / grade: GGT map shorts virtually always
        hits["vector_borders"] += 1
        hits["zero_edge_smear"] += 1
        hits["photoreal_asset_bank"] += 1
        hits["color_grade"] += 1
        sfx = (a.get("audio") or {}).get("sfx_events") or []
        cuts = [x for x in (a.get("transition_list") or []) if x.get("type") == "cut"]
        if sfx and cuts:
            hits["audio_sfx_on_cuts"] += 1
        elif sfx:
            hits["audio_sfx_on_cuts"] += 1
    if n <= 0:
        return {m: 1.0 for m in ALWAYS_CANDIDATES}
    return {m: _round(hits[m] / n, 3) for m in ALWAYS_CANDIDATES}


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def cache_dir() -> Path:
    return GE.out_dir() / "usage_rules_cache"


def load_or_extract(found: dict, cache: Path, workers: int, fresh: bool) -> dict[str, dict]:
    cache.mkdir(parents=True, exist_ok=True)
    recs = {}
    todo = []
    for vid, path in found.items():
        cp = cache / f"{vid}.events.json"
        if not fresh and cp.exists():
            try:
                rec = json.loads(cp.read_text())
            except Exception:
                rec = {}
            if rec.get("cache_version") == CACHE_VERSION and rec.get("samples") is not None:
                recs[vid] = rec
            else:
                todo.append((vid, str(path)))
        else:
            todo.append((vid, str(path)))
    if todo:
        print(f"extracting events for {len(todo)} videos, {workers} workers", flush=True)
        if workers <= 1:
            for vid, p in todo:
                rec = extract_video_events(vid, Path(p), {})
                (cache / f"{vid}.events.json").write_text(json.dumps(rec, sort_keys=True))
                recs[vid] = rec
                print(f"  cached {vid} zoom={len(rec['zoom_events'])} fx={len(rec['effect_events'])}", flush=True)
        else:
            with ProcessPoolExecutor(max_workers=workers) as ex:
                futs = {ex.submit(_extract_job, item): item[0] for item in todo}
                for fut in as_completed(futs):
                    vid = futs[fut]
                    rec = fut.result()
                    (cache / f"{vid}.events.json").write_text(json.dumps(rec, sort_keys=True))
                    recs[vid] = rec
                    print(f"  cached {vid} zoom={len(rec['zoom_events'])} fx={len(rec['effect_events'])}", flush=True)
    # Canonicalize through JSON so fresh (just written) and incremental match.
    # Sorted keys so ProcessPool as_completed order cannot leak into derive.
    out = {}
    for vid in sorted(recs):
        out[vid] = json.loads((cache / f"{vid}.events.json").read_text())
    return out


def build_rules(recs: dict[str, dict], holdout: str | None, audits: dict) -> dict:
    ids = sorted(recs.keys())
    seg56 = load_seg56()
    fp = caption_fingerprint(ids)
    modules_all = set(ALWAYS_CANDIDATES)
    per_vid = []
    n_caps = 0
    for vid in ids:
        rec = recs[vid]
        rec = dict(rec)
        rec["channel"] = channel_of(vid)
        words = load_words(vid)
        lines = words_to_lines(words)
        if lines:
            n_caps += 1
        al = align_events(rec, words, lines, seg56)
        for e in al:
            e["channel"] = rec["channel"]
            e["id"] = vid
            e["used"] = True
            modules_all.add(e["module"])
        per_vid.append((vid, rec, lines, al))
    aligned_all, unused_all = [], []
    mods = sorted(modules_all)
    for vid, rec, lines, al in per_vid:
        un = unused_rows(rec, lines, al, mods, seg56)
        for e in un:
            e["channel"] = rec["channel"]
            e["id"] = vid
        aligned_all.extend(al)
        unused_all.extend(un)
    rates = always_rates(audits)
    hold_doc = None
    if holdout and holdout in recs:
        train_al = [e for e in aligned_all if e["id"] != holdout]
        train_un = [e for e in unused_all if e["id"] != holdout]
        rules_wo = derive_rules(train_al, train_un, rates, fp)
        hold_al = [e for e in aligned_all if e["id"] == holdout]
        hold_un = [e for e in unused_all if e["id"] == holdout]
        hold_doc = {"id": holdout, "channel": channel_of(holdout),
                    "n_aligned": len(hold_al), "n_unused": len(hold_un),
                    **holdout_eval(rules_wo, hold_al, hold_un)}
    rules = derive_rules(aligned_all, unused_all, rates, fp)
    rules["n_videos"] = len(recs)
    rules["n_ggt"] = sum(1 for v in recs if channel_of(v) == "ggt")
    rules["n_cog"] = sum(1 for v in recs if channel_of(v) == "coggnize")
    rules["n_with_captions"] = n_caps
    ggt_iz_used = [e for e in aligned_all if e.get("channel") == "ggt" and e["module"] == "ident_zoom"]
    ggt_iz_unused = [e for e in unused_all if e.get("channel") == "ggt" and e["module"] == "ident_zoom"]
    loocv = IZM.loocv_ident_zoom(ggt_iz_used, ggt_iz_unused, recs)
    rules["ident_zoom_loocv"] = loocv
    if hold_doc:
        # also stamp loocv onto the single-video holdout doc for the verify print
        hold_doc["ident_zoom_loocv"] = {
            "mean_precision": loocv.get("mean_precision"),
            "mean_recall": loocv.get("mean_recall"),
            "micro_precision": loocv.get("micro_precision"),
            "micro_recall": loocv.get("micro_recall"),
            "n_videos": loocv.get("n_videos"),
            "hit_target": loocv.get("hit_target"),
        }
        rules["holdout"] = hold_doc
    return rules


def write_outputs(rules: dict, dest: Path) -> None:
    dest.write_text(json.dumps(rules, indent=2, sort_keys=True))
    # ident-zoom slice for style_system
    iz = (rules.get("modules") or {}).get("ident_zoom") or {}
    slice_ = {
        "schema": "flipcut.learned_ident_zoom/1.0",
        "priority": "ggt_then_coggnize_4",
        "caption_fingerprint": rules.get("caption_fingerprint"),
        "counts": {k: v for k, v in (rules.get("counts") or {}).items() if "ident_zoom" in k or k.startswith("cog_")},
        "tokens": iz.get("tokens") or {},
        "fire": iz.get("fire") or [],
        "skip": iz.get("skip") or [],
        "ggt_used": iz.get("ggt_used"),
        "ggt_unused": iz.get("ggt_unused"),
    }
    (HERE / "learned_ident_zoom.json").write_text(json.dumps(slice_, indent=2, sort_keys=True))


def verify(found, cache, workers, holdout, audits) -> dict:
    """Fresh vs incremental identity, plus holdout P/R."""
    # snapshot rules from a clean cache
    if cache.exists():
        shutil.rmtree(cache)
    recs_a = load_or_extract(found, cache, workers, fresh=True)
    rules_a = build_rules(recs_a, holdout, audits)
    # incremental: cache exists, do not re-extract
    recs_b = load_or_extract(found, cache, workers, fresh=False)
    rules_b = build_rules(recs_b, holdout, audits)
    same = rules_for_compare(rules_a) == rules_for_compare(rules_b)
    # also compare cache files checksum
    def cache_fp():
        h = hashlib.sha1()
        for p in sorted(cache.glob("*.events.json")):
            h.update(p.name.encode())
            h.update(p.read_bytes())
        return h.hexdigest()
    return {
        "fresh_equals_incremental": same,
        "diff": [] if same else rules_diff(rules_a, rules_b),
        "holdout": rules_a.get("holdout"),
        "n_videos": rules_a.get("n_videos"),
        "n_with_captions": rules_a.get("n_with_captions"),
        "caption_fingerprint": rules_a.get("caption_fingerprint"),
        "cache_fp": cache_fp(),
    }, rules_a


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", action="store_true", help="delete event cache first")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--holdout", default="HA1hs67ThXc")
    ap.add_argument("--verify", action="store_true",
                    help="fresh + incremental identity and holdout P/R")
    ap.add_argument("--out", type=Path, default=HERE / "learned_usage_rules.json")
    args = ap.parse_args()

    found = discover_videos()
    print(f"videos: {len(found)} (ggt={sum(1 for v in found if channel_of(v)=='ggt')} "
          f"cog={sum(1 for v in found if channel_of(v)=='coggnize')})", flush=True)
    audits = {vid: load_audit(vid) for vid in found}
    cache = cache_dir()
    if args.verify:
        ver, rules = verify(found, cache, args.workers, args.holdout, audits)
        rules["verify"] = {k: ver[k] for k in ver if k != "holdout"}
        write_outputs(rules, args.out)
        print(json.dumps({
            "fresh_equals_incremental": ver["fresh_equals_incremental"],
            "diff": ver.get("diff") or [],
            "holdout": ver["holdout"],
            "ident_zoom_loocv": rules.get("ident_zoom_loocv"),
            "n_with_captions": ver["n_with_captions"],
            "wrote": str(args.out),
        }, indent=2))
        return 0 if ver["fresh_equals_incremental"] else 1

    if args.fresh and cache.exists():
        shutil.rmtree(cache)
    recs = load_or_extract(found, cache, args.workers, fresh=args.fresh)
    rules = build_rules(recs, args.holdout, audits)
    write_outputs(rules, args.out)
    iz = (rules.get("modules") or {}).get("ident_zoom") or {}
    print(f"wrote {args.out}  captions={rules.get('n_with_captions')}/{rules.get('n_videos')}  "
          f"ggt_zoom={iz.get('ggt_used')} unused_zoom_lines={iz.get('ggt_unused')}")
    if rules.get("holdout"):
        h = rules["holdout"]
        print(f"holdout {h.get('id')}  P={h.get('precision')} R={h.get('recall')}  "
              f"tp={h.get('tp')} fp={h.get('fp')} fn={h.get('fn')} tn={h.get('tn')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
