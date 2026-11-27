#!/usr/bin/env python3
"""Measure NON-subtitle on-screen text in the GGT reference Shorts.

For every reference video: sample frames (default 3 fps, 1080x1920), OCR them, split detections into
subtitle vs non-subtitle, classify the non-subtitle text (country / water body / other name / numeric
subtypes / date), track each text over time (dwell, screen-fixed vs moving), measure per detection:
height (% of frame H), tilt, case, fill colour, outline colour/width, shadow offset, stem/height ratio,
stroke contrast, position, gap to the subtitle band, and whether the text is also spoken
(auto-caption narration window +/- 3 s).  Output: one JSON per video (OCR cache) + a summary
table (markdown + JSON) + crop contact sheets per text type.

Only measured values are written.  Font FAMILY is not measured automatically: stem/height and stroke
contrast are measured and compared to our own fonts rendered through the same pipeline
(`--calibrate`).  Family names in the request doc are visual labels and are marked as such.

Dependencies (not in requirements.txt, measurement-only):  pip install rapidocr-onnxruntime scikit-image
Run:
  python3 measure_text_typography.py --out OUT_DIR                    # GeoGlobeTales refs
  python3 measure_text_typography.py --out OUT_DIR --videos ggt2 --fps 2
  python3 measure_text_typography.py --out OUT_DIR --summarize-only   # re-aggregate cached OCR
  python3 measure_text_typography.py --out OUT_DIR --ours a.mp4 b.mp4 # same pipeline on our renders
Paths: FLIPCUT_GGT_REF_DIR (default /workspace/research/ggt_refs), ggt_japan dir next to it.
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import struct
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
REF_DIR = Path(os.environ.get("FLIPCUT_GGT_REF_DIR") or "/workspace/research/ggt_refs")
JAPAN = REF_DIR.parent / "ggt_japan" / "RFJhzBwVFSs.mp4"
NE_DBF = HERE.parent / "data" / "ne_admin0" / "ne_10m_admin_0_countries.dbf"
W, H = 1080, 1920
GGT_CHANNEL_IDS = ["RFJhzBwVFSs", "6yqQ2N7Yy1Q", "DjhZuN0woDY", "FmWxPKSGdms", "mtXDt-TJht4", "odfKkOyob24"]

WATER = re.compile(r"(ocean|sea|gulf|strait|bay|channel|canal|river|lake|pacific|atlantic|indian|mediterranean|arctic|"
                   r"strait|sound|bering|caribbean|baltic)", re.I)
MONTH = re.compile(r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\d", re.I)
YEAR = re.compile(r"^(1[0-9]{3}|20[0-9]{2})$")
UNIT = re.compile(r"(mi|km|m|miles|kilometers|years|year|yrs|days|hours|hrs|ships|planes|%|percent|million|billion|"
                  r"thousand|k|kg|tons|tonnes|x|c|f|°)$", re.I)
NUMW = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
        "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
        "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
        "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}


# ------------------------------------------------------------------ helpers
def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9%]", "", s.lower())


def read_dbf_names(path: Path) -> set[str]:
    """Tiny DBF reader: country names (NAME, NAME_LONG, ADMIN, ABBREV-free) from Natural Earth."""
    if not path.exists():
        return set()
    b = path.read_bytes()
    nrec, hlen, rlen = struct.unpack("<IHH", b[4:12])
    fields, off = [], 32
    while b[off] != 0x0D:
        name = b[off:off + 11].split(b"\0")[0].decode()
        fields.append((name, b[off + 16]))
        off += 32
    want = {"NAME", "NAME_LONG", "ADMIN", "NAME_EN", "FORMAL_EN", "ADM0_A3", "ABBREV"}
    out = set()
    for i in range(nrec):
        rec = b[hlen + i * rlen: hlen + (i + 1) * rlen]
        p = 1
        for name, ln in fields:
            if name in want:
                v = rec[p:p + ln].decode("utf-8", "ignore").strip()
                if v:
                    out.add(norm(v))
            p += ln
    return {n for n in out if len(n) >= 3}


def subtitle_windows(vid: str) -> list[tuple[float, float, str]]:
    p = REF_DIR / "subs" / f"{vid}.en.json3"
    if not p.exists():
        return []
    ev = json.loads(p.read_text()).get("events", [])
    out = []
    for e in ev:
        if "segs" not in e:
            continue
        t0 = e["tStartMs"] / 1000.0
        out.append((t0, t0 + e.get("dDurationMs", 0) / 1000.0, " ".join(s.get("utf8", "") for s in e["segs"])))
    return out


def ours_words(mp4: Path) -> list[tuple[float, float, str]]:
    """Our renders: spoken words with absolute times from <stem>.narration_meta.json (if present)."""
    f = mp4.with_name(mp4.stem + ".narration_meta.json")
    if not f.exists():
        return []
    return [(w["t0"], w["t0"] + w["dur"], w["text"]) for w in json.loads(f.read_text()).get("words", [])]


def narration_text(wins, t0: float, t1: float) -> str:
    return " ".join(w[2] for w in wins if w[1] >= t0 and w[0] <= t1).lower().replace("\n", " ")


def words_to_ints(text: str) -> set[int]:
    """Integers mentioned in a narration window: digits ('12,300', '26,434') and spelled numbers
    ('twelve', 'twenty five', 'twelve thousand three hundred', 'two million')."""
    vals, toks = set(), re.findall(r"[a-z]+|\d[\d,\.]*", text.lower())
    MULT = {"hundred": 100, "thousand": 1000, "million": 10**6, "billion": 10**9}
    i = 0
    while i < len(toks):
        t = toks[i]
        if t[0].isdigit():
            try:
                v = float(t.replace(",", "").rstrip("."))
                if i + 1 < len(toks) and toks[i + 1] in MULT:
                    v *= MULT[toks[i + 1]]
                    i += 1
                vals.add(int(v))
            except ValueError:
                pass
            i += 1
            continue
        if t in NUMW or t in MULT:
            total, cur, j = 0, 0, i
            while j < len(toks) and (toks[j] in NUMW or toks[j] in MULT or toks[j] == "and"):
                w = toks[j]
                if w == "and":
                    j += 1
                    continue
                if w in NUMW:
                    cur += NUMW[w]
                elif w == "hundred":
                    cur = max(cur, 1) * 100
                else:
                    total += max(cur, 1) * MULT[w]
                    cur = 0
                vals.add(total + cur)
                j += 1
            i = max(j, i + 1)
            continue
        i += 1
    return vals


def num_value(text: str) -> int | None:
    m = re.search(r"\d[\d,\.]*", text)
    if not m:
        return None
    try:
        return int(float(m.group(0).replace(",", "")))
    except ValueError:
        return None


# ------------------------------------------------------------------ frames + OCR
def sample_frames(path: Path, fps: float):
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"fps={fps},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = W * H * 3
    i = 0
    while True:
        buf = p.stdout.read(n)
        if len(buf) < n:
            break
        yield i / fps, np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        i += 1
    p.wait()


_OCR = None


def ocr(img):
    global _OCR
    if _OCR is None:
        from rapidocr_onnxruntime import RapidOCR
        _OCR = RapidOCR()
    r, _ = _OCR(img)
    return r or []


def quad_geom(b):
    b = np.array(b, np.float32)
    w = (np.linalg.norm(b[1] - b[0]) + np.linalg.norm(b[2] - b[3])) / 2
    h = (np.linalg.norm(b[3] - b[0]) + np.linalg.norm(b[2] - b[1])) / 2
    ang = float(np.degrees(np.arctan2(b[1][1] - b[0][1], b[1][0] - b[0][0])))
    cx, cy = b.mean(0)
    return float(w), float(h), ang, float(cx), float(cy)


# ------------------------------------------------------------------ style measurement
def _lab(bgr):
    return cv2.cvtColor(bgr.astype(np.uint8).reshape(-1, 1, 3), cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)


def _lum(bgr):
    c = np.array(bgr[::-1], np.float32) / 255.0
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return float(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2])


def measure_style(img, quad):
    """Fill / outline / shadow / stem / stroke-contrast of one OCR box.  Returns dict or None."""
    xs, ys = np.array(quad)[:, 0], np.array(quad)[:, 1]
    pad = 8
    x0, x1 = max(0, int(xs.min()) - pad), min(W, int(xs.max()) + pad)
    y0, y1 = max(0, int(ys.min()) - pad), min(H, int(ys.max()) + pad)
    crop = img[y0:y1, x0:x1]
    if crop.shape[0] < 12 or crop.shape[1] < 12:
        return None
    lab = _lab(crop)
    hh, ww = crop.shape[:2]
    # text polygon (OCR quad, grown 2 px): only pixels inside it can be glyph fill (route lines / other graphics
    # crossing the padded box are excluded from the fill choice)
    poly = np.zeros((hh, ww), np.uint8)
    cv2.fillPoly(poly, [np.round(np.array(quad, np.float32) - [x0, y0]).astype(np.int32)], 1)
    poly = cv2.dilate(poly, np.ones((5, 5), np.uint8))
    border = np.zeros((hh, ww), bool)
    border[:4, :] = border[-4:, :] = True
    border[:, :4] = border[:, -4:] = True
    border &= poly == 0
    if border.sum() < 20:
        border = poly == 0
    bg_lab = np.median(lab.reshape(hh, ww, 3)[border], axis=0)
    bg_bgr = np.median(crop[border], axis=0)
    lab_in = lab.reshape(hh, ww, 3)[poly > 0]
    samp = lab_in if len(lab_in) < 6000 else lab_in[np.random.default_rng(0).choice(len(lab_in), 6000, replace=False)]
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, _, cent = cv2.kmeans(samp, 4, None, crit, 2, cv2.KMEANS_PP_CENTERS)
    d = np.linalg.norm(lab[:, None, :] - cent[None], axis=2)
    lbl = d.argmin(1).reshape(hh, ww)
    inside = poly > 0
    share = np.array([(lbl[inside] == k).mean() for k in range(4)])
    dbg = np.linalg.norm(cent - bg_lab, axis=1)
    cand = [k for k in range(4) if share[k] >= 0.04 and dbg[k] > 18]
    if not cand:
        return None
    fk = max(cand, key=lambda k: dbg[k])
    fill = ((lbl == fk) & inside).astype(np.uint8)
    fill = cv2.morphologyEx(fill, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    if fill.sum() < 30:
        return None
    fill_bgr = np.median(crop[cv2.erode(fill, np.ones((2, 2), np.uint8)) > 0], axis=0) if cv2.erode(fill, np.ones((2, 2), np.uint8)).sum() else np.median(crop[fill > 0], axis=0)
    dist = cv2.distanceTransform(1 - fill, cv2.DIST_L2, 3)
    ring_cands = []
    for k in range(4):
        if k == fk or share[k] < 0.03:
            continue
        m = lbl == k
        near = np.percentile(dist[m], 40) if m.any() else 99
        dfill = float(np.linalg.norm(cent[k] - cent[fk]))
        dbk = float(np.linalg.norm(cent[k] - bg_lab))
        if near <= 3.0 and dfill > 22 and dbk > 14:
            ring_cands.append((k, near, dfill))
    outline = None
    if ring_cands:
        k = min(ring_cands, key=lambda r: r[1])[0]
        m = (lbl == k) & (dist <= 9)
        if m.sum() >= 25:
            ring_bgr = np.median(crop[m], axis=0)
            width = float(np.percentile(dist[m], 90))
            ys_, xs_ = np.nonzero(m)
            fy, fx = np.nonzero(fill)
            off = (float(xs_.mean() - fx.mean()), float(ys_.mean() - fy.mean()))
            outline = {"bgr": ring_bgr.tolist(), "width_px": round(width, 1), "centroid_off": [round(off[0], 1), round(off[1], 1)]}
    # stem width ~ 2A/P ; stroke contrast = p10/p90 of DT along skeleton
    cnts, _ = cv2.findContours(fill, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    per = sum(cv2.arcLength(c, True) for c in cnts)
    stem = 2.0 * float(fill.sum()) / max(per, 1.0)
    sc = None
    try:
        from skimage.morphology import skeletonize
        sk = skeletonize(fill > 0)
        dt = cv2.distanceTransform(fill, cv2.DIST_L2, 3)
        v = dt[sk]
        if len(v) > 20:
            sc = float(np.percentile(v, 15) / max(np.percentile(v, 90), 1e-3))
    except Exception:
        pass
    ratio = (_lum(fill_bgr) + 0.05) / (_lum(bg_bgr) + 0.05)
    ratio = max(ratio, 1 / ratio)
    return {"fill_bgr": [float(v) for v in fill_bgr], "bg_bgr": [float(v) for v in bg_bgr], "outline": outline,
            "stem_px": round(stem, 2), "stroke_contrast": None if sc is None else round(sc, 3),
            "contrast_ratio": round(float(ratio), 2), "fill_share": round(float(share[fk]), 3)}


# ------------------------------------------------------------------ classification
def classify(text: str, countries: set[str]) -> str:
    n = norm(text)
    if re.search(r"\d", text):
        if re.search(r"(1[0-9]{3}|20[0-9]{2})\s*[-–—]\s*(1[0-9]{3}|20[0-9]{2})", text):
            return "date"
        if MONTH.search(text.replace(" ", "")) or re.search(r"\b(1[0-9]{3}|20[0-9]{2})\b", text) and re.search(r"[A-Za-z]{3,}", text):
            return "date"
        core = re.sub(r"[^0-9a-z%°]", "", text.lower())
        if YEAR.match(core):
            return "year"
        if "%" in text:
            return "percent"
        if re.search(r"\d\s*[a-zA-Z°]", text) or re.search(r"[a-zA-Z]{3,}", text):
            return "quantity_unit"
        return "bare_number"
    if not re.search(r"[A-Za-z]", text):
        return "other"
    if n in countries and (len(n) >= 4 or text.replace(".", "").isupper()):
        return "country"
    if re.search(r"\b(battle|war|operation|siege|campaign)\b", text, re.I):
        return "event_title"
    if WATER.search(text):
        return "water_body"
    return "name_other"


def case_of(text: str) -> str:
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return "n/a"
    if all(c.isupper() for c in letters):
        return "ALLCAPS"
    if all(c.islower() for c in letters):
        return "lower"
    return "Title/Mixed"


# ------------------------------------------------------------------ per-video run
def restyle_video(path: Path, cache: Path):
    """Recompute only the style measurements of a cached OCR run (no OCR; re-reads the sampled frames)."""
    res = json.loads(cache.read_text())
    by_t: dict[float, list] = {}
    for d in res["dets"]:
        by_t.setdefault(round(d["t"], 3), []).append(d)
    for t, img in sample_frames(path, res["fps"]):
        for d in by_t.get(round(t, 3), []):
            q = d["b"] if len(d["b"]) == 4 else [[min(p[0] for p in d["b"]), min(p[1] for p in d["b"])],
                                                [max(p[0] for p in d["b"]), min(p[1] for p in d["b"])],
                                                [max(p[0] for p in d["b"]), max(p[1] for p in d["b"])],
                                                [min(p[0] for p in d["b"]), max(p[1] for p in d["b"])]]
            d["style"] = None if d["card"] else measure_style(img, q)
    cache.write_text(json.dumps(res))
    return res


def run_video(path: Path, vid: str, fps: float, out: Path, countries: set[str], force=False, cap_s: float | None = None,
              restyle=False):
    cache = out / "ocr" / f"{vid}.json"
    if cache.exists() and restyle:
        return restyle_video(path, cache)
    if cache.exists() and not force:
        return json.loads(cache.read_text())
    dets, nfr, dark = [], 0, []
    frames_meta = []
    for t, img in sample_frames(path, fps):
        if cap_s and t > cap_s:
            break
        nfr += 1
        luma = float(img[::8, ::8].mean())
        frames_meta.append({"t": round(t, 3), "luma": round(luma, 1)})
        raw = ocr(img)
        items = []
        for b, tx, cf in raw:
            if float(cf) < 0.55:
                continue
            w, h, ang, cx, cy = quad_geom(b)
            if h < 12 or w < 8:
                continue
            items.append({"b": [[round(float(p[0]), 1), round(float(p[1]), 1)] for p in b], "text": tx, "conf": round(float(cf), 3),
                          "w": w, "h": h, "ang": ang, "cx": cx, "cy": cy})
        # merge stacked alpha-only lines (e.g. "Pacific" / "Ocean")
        items.sort(key=lambda d: d["cy"])
        merged, used = [], set()
        for i, a in enumerate(items):
            if i in used:
                continue
            for j in range(i + 1, len(items)):
                c = items[j]
                if j in used:
                    continue
                if (not re.search(r"\d", a["text"] + c["text"]) and abs(a["cx"] - c["cx"]) < 0.6 * max(a["w"], c["w"])
                        and 0 < c["cy"] - a["cy"] < 1.5 * max(a["h"], c["h"]) and 0.7 < a["h"] / c["h"] < 1.4
                        and abs(a["ang"] - c["ang"]) < 8):
                    a = {**a, "text": a["text"] + " " + c["text"], "b": a["b"] + c["b"], "w": max(a["w"], c["w"]),
                         "h": (a["h"] + c["h"]) / 2, "cy": (a["cy"] + c["cy"]) / 2, "cx": (a["cx"] + c["cx"]) / 2, "merged": True}
                    used.add(j)
            merged.append(a)
        for d in merged:
            q = d["b"] if len(d["b"]) == 4 else [[min(p[0] for p in d["b"]), min(p[1] for p in d["b"])],
                                                [max(p[0] for p in d["b"]), min(p[1] for p in d["b"])],
                                                [max(p[0] for p in d["b"]), max(p[1] for p in d["b"])],
                                                [min(p[0] for p in d["b"]), max(p[1] for p in d["b"])]]
            d["style"] = measure_style(img, q) if luma > 35 else None
            d["t"] = round(t, 3)
            d["card"] = luma <= 35
            dets.append(d)
    res = {"vid": vid, "fps": fps, "n_frames": nfr, "duration_s": nfr / fps, "frames": frames_meta, "dets": dets}
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(res))
    return res


# ------------------------------------------------------------------ analysis
def split_subtitle(res, wins):
    """Subtitle = horizontally centred line (|cx-W/2| < 12 % W) sitting in the per-video
    caption band.  The band is found from the data: the most populated 1 %-H bin of centred text (55-90 % H, line
    height < 4.5 % H); subtitle = centred text within +/-2.5 % H of that peak.  Fallback 62-80 % H.
    Auto-captions are NOT used for this (OCR text vs ASR text differ); they only decide 'spoken' later."""
    cen = [d for d in res["dets"] if abs(d["cx"] / W - 0.5) < 0.12 and 0.55 < d["cy"] / H < 0.90 and d["h"] / H < 0.045]
    lo, hi = 0.62, 0.80
    if len(cen) >= 8:
        hist, edges = np.histogram([d["cy"] / H for d in cen], bins=np.arange(0.55, 0.905, 0.01))
        k = int(np.argmax(hist))
        peak = (edges[k] + edges[k + 1]) / 2
        if hist[k] >= 0.25 * max(res["n_frames"], 1):
            lo, hi = peak - 0.025, peak + 0.025
    res["band_range"] = [round(lo, 3), round(hi, 3)]
    for d in res["dets"]:
        d["subtitle"] = bool(abs(d["cx"] / W - 0.5) < 0.12 and lo < d["cy"] / H < hi and d["h"] / H < 0.045)


def build_tracks(res, countries, wins):
    fps = res["fps"]
    dt = 1.0 / fps
    nonsub = [d for d in res["dets"] if not d["subtitle"] and not d["card"]]
    tracks: list[dict] = []
    for d in sorted(nonsub, key=lambda x: x["t"]):
        tn = norm(d["text"])
        best = None
        for tr in tracks:
            if d["t"] - tr["last_t"] > 1.6 * dt + 1e-6:
                continue
            r = difflib.SequenceMatcher(None, tn, tr["norm"]).ratio()
            dist = float(np.hypot(d["cx"] - tr["last"]["cx"], d["cy"] - tr["last"]["cy"]))
            if r >= 0.75 and dist < 0.28 * H and (best is None or r > best[0]):
                best = (r, tr)
        if best:
            tr = best[1]
            tr["dets"].append(d)
            tr["last_t"], tr["last"] = d["t"], d
        else:
            tracks.append({"norm": tn, "dets": [d], "last_t": d["t"], "last": d, "text": d["text"]})
    out = []
    for tr in tracks:
        ds = tr["dets"]
        if len(ds) < 2 or len(norm(tr["text"])) < 2:
            continue                       # single-sample OCR hits are noise; dwell floor = 2 samples
        # best text variant = most frequent
        texts = [x["text"] for x in ds]
        txt = max(set(texts), key=texts.count)
        typ = classify(txt, countries)
        if typ in ("country", "water_body", "name_other", "event_title") and float(np.median([x["h"] for x in ds])) / H < 0.012:
            typ = "micro_label"            # < 1.2 % H (23 px): dense-map labels, own bucket
        t0, t1 = ds[0]["t"], ds[-1]["t"]
        cxs, cys = np.array([x["cx"] for x in ds]), np.array([x["cy"] for x in ds])
        disp = float(np.hypot(cxs.max() - cxs.min(), cys.max() - cys.min()))
        nar = narration_text(wins, t0 - 3, t1 + 3) if wins else None
        spoken = None
        if nar is not None:
            if typ in ("bare_number", "quantity_unit", "percent", "year", "date"):
                v = num_value(txt)
                spoken = bool(v is not None and v in words_to_ints(nar)) or (typ == "date" and bool(re.search(r"(19|20)\d\d|nineteen|twenty", nar)))
                if not spoken:
                    n = norm(re.sub(r"\d", "", txt))
                    spoken = bool(len(n) >= 4 and n in norm(nar))
            else:
                words = [w for w in re.findall(r"[a-z]{3,}", txt.lower()) if w not in ("the", "and")]
                spoken = bool(words) and all(w in nar for w in words)
        styles = [x["style"] for x in ds if x.get("style")]
        out.append({"text": txt, "type": typ, "case": case_of(txt), "t0": t0, "t1": t1,
                    "dwell_s": round(t1 - t0 + dt, 3), "n": len(ds), "disp_px": round(disp, 1),
                    "screen_fixed": disp < 15, "spoken": spoken,
                    "h_pct": round(float(np.median([x["h"] for x in ds])) / H * 100, 2),
                    "w_pct": round(float(np.median([x["w"] for x in ds])) / W * 100, 2),
                    "cy_pct": round(float(np.median(cys)) / H * 100, 1), "cx_pct": round(float(np.median(cxs)) / W * 100, 1),
                    "tilt_deg": round(float(np.median([x["ang"] for x in ds])), 1),
                    "chars": len(norm(txt)), "styles": styles,
                    "gap_to_sub_top_pctH": None if not res.get("band") else round(
                        (res["band"]["cy_p50"] - res["band"]["h_p50"] / 2) * 100 - (float(np.median(cys)) / H * 100 + float(np.median([x["h"] for x in ds])) / H * 50), 2)})
    return out


def band_of(res):
    ys = [d["cy"] / H for d in res["dets"] if d["subtitle"]]
    hs = [d["h"] / H for d in res["dets"] if d["subtitle"]]
    if len(ys) < 5:
        return None
    return {"cy_p50": float(np.median(ys)), "h_p50": float(np.median(hs)), "n": len(ys)}


def fill_class(bgr) -> str:
    """Coarse colour class of a fill (HSV): white / yellow / cyan_teal / dark / cream_tan / red_orange / other."""
    h, sa, v = cv2.cvtColor(np.uint8([[[int(c) for c in bgr]]]), cv2.COLOR_BGR2HSV)[0, 0]
    h = int(h) * 2.0
    sa, v = sa / 255.0, v / 255.0
    if v < 0.32:
        return "dark"
    if sa < 0.18 and v > 0.78:
        return "white"
    if 42 <= h <= 70 and sa > 0.45 and v > 0.6:
        return "yellow"
    if 150 <= h <= 200 and sa > 0.25:
        return "cyan_teal"
    if (h <= 42 or h >= 330) and sa > 0.45:
        return "red_orange"
    if 20 <= h <= 70 and sa <= 0.45:
        return "cream_tan"
    return "other"


def hex_of(bgr):
    b, g, r = [int(round(v)) for v in bgr]
    return f"#{r:02X}{g:02X}{b:02X}"


def pct(a, q):
    return float(np.percentile(a, q)) if len(a) else None


def summarize(per_video, label: str):
    rows = {}
    allt = []
    for v in per_video:
        for t in v["tracks"]:
            allt.append({**t, "vid": v["vid"]})
    types = ["country", "water_body", "event_title", "name_other", "micro_label", "bare_number", "quantity_unit", "percent", "year", "date"]
    for ty in types:
        ts = [t for t in allt if t["type"] == ty]
        if not ts:
            rows[ty] = {"n_tracks": 0}
            continue
        st = [s for t in ts for s in t["styles"]]
        fills = np.array([s["fill_bgr"] for s in st]) if st else np.zeros((0, 3))
        outl = [s["outline"] for s in st if s["outline"]]
        rows[ty] = {
            "n_tracks": len(ts), "n_videos": len({t["vid"] for t in ts}), "n_style_samples": len(st),
            "case": {c: sum(1 for t in ts if t["case"] == c) for c in ("ALLCAPS", "Title/Mixed", "lower", "n/a") if any(t["case"] == c for t in ts)},
            "h_pct_p10_p50_p90": [round(pct([t["h_pct"] for t in ts], q), 2) for q in (10, 50, 90)],
            "h_px_p50_at_1080x1920": round(pct([t["h_pct"] for t in ts], 50) * H / 100, 0),
            "tilt_abs_deg_p50": round(pct([abs(t["tilt_deg"]) for t in ts], 50), 1),
            "tilted_gt4deg_frac": round(sum(1 for t in ts if abs(t["tilt_deg"]) > 4) / len(ts), 2),
            "fill_hex_p50": hex_of(np.median(fills, axis=0)) if len(fills) else None,
            "fill_class_frac": {k: round(v / len(ts), 2) for k, v in sorted(
                {c: sum(1 for t in ts if t["styles"] and fill_class(np.median([x["fill_bgr"] for x in t["styles"]], axis=0)) == c)
                 for c in ("white", "yellow", "cyan_teal", "dark", "cream_tan", "red_orange", "other")}.items()) if v},
            "outline_frac": round(len(outl) / max(len(st), 1), 2),
            "outline_hex_p50": hex_of(np.median([o["bgr"] for o in outl], axis=0)) if outl else None,
            "outline_width_px_p50": round(pct([o["width_px"] for o in outl], 50), 1) if outl else None,
            "shadow_off_px_p50": [round(pct([o["centroid_off"][0] for o in outl], 50), 1), round(pct([o["centroid_off"][1] for o in outl], 50), 1)] if outl else None,
            "stem_over_h_p50": round(pct([s["stem_px"] / max(t["h_pct"] * H / 100, 1) for t in ts for s in t["styles"]], 50), 3) if st else None,
            "stroke_contrast_p50": round(pct([s["stroke_contrast"] for s in st if s["stroke_contrast"] is not None], 50), 3) if st else None,
            "width_per_char_over_h_p50": round(pct([t["w_pct"] * W / 100 / max(t["chars"], 1) / max(t["h_pct"] * H / 100, 1) for t in ts], 50), 3),
            "contrast_ratio_p50": round(pct([s["contrast_ratio"] for s in st], 50), 2) if st else None,
            "dwell_s_p10_p50_p90": [round(pct([t["dwell_s"] for t in ts], q), 2) for q in (10, 50, 90)],
            "screen_fixed_frac": round(sum(1 for t in ts if t["screen_fixed"]) / len(ts), 2),
            "cy_pct_p10_p50_p90": [round(pct([t["cy_pct"] for t in ts], q), 1) for q in (10, 50, 90)],
            "cx_pct_p10_p50_p90": [round(pct([t["cx_pct"] for t in ts], q), 1) for q in (10, 50, 90)],
            "gap_to_sub_top_pctH_p10_p50": [round(pct([t["gap_to_sub_top_pctH"] for t in ts if t["gap_to_sub_top_pctH"] is not None], q), 1) for q in (10, 50)]
            if any(t["gap_to_sub_top_pctH"] is not None for t in ts) else None,
            "top_edge_pctH_p10": round(pct([t["cy_pct"] - t["h_pct"] / 2 for t in ts], 10), 1),
            "spoken_frac": round(sum(1 for t in ts if t["spoken"]) / max(sum(1 for t in ts if t["spoken"] is not None), 1), 2)
            if any(t["spoken"] is not None for t in ts) else None,
        }
    return rows


def style_group(vid: str) -> str:
    """RFJhzBwVFSs is the only WW2 / historical-map reference (serif, parchment); the rest use the satellite look."""
    if vid.startswith("ours_"):
        return "ours"
    return "historical_ww2" if vid == "RFJhzBwVFSs" else "satellite"


def pooled(per):
    dur = sum(v["duration_s"] for v in per) or 1.0
    allt = [t for v in per for t in v["tracks"]]
    num = [t for t in allt if re.search(r"\d", t["text"])]
    nm = [t for t in allt if t["type"] in ("country", "water_body", "event_title", "name_other")]
    cov = coverage(per)
    med = lambda k: round(float(np.median([c[k] for c in cov])), 3) if cov else None
    ntypes = {}
    for t in num:
        ntypes[t["type"]] = ntypes.get(t["type"], 0) + 1
    sp = [t["spoken"] for t in num if t["spoken"] is not None]
    return {"videos": len(per), "duration_s": round(dur, 1),
            "numeric_tracks": len(num), "numeric_per_min_pooled": round(len(num) / dur * 60, 2),
            "numeric_per_min_median_video": med("numeric_per_min"),
            "numeric_per_min_min_max": [min(c["numeric_per_min"] for c in cov), max(c["numeric_per_min"] for c in cov)] if cov else None,
            "name_tracks": len(nm), "name_per_min_pooled": round(len(nm) / dur * 60, 2),
            "name_per_min_median_video": med("name_tracks_per_min"),
            "frac_time_any_nonsub_text_median": med("frac_time_any_nonsub_text"),
            "frac_time_numeric_text_median": med("frac_time_numeric_text"),
            "frac_time_numeric_text_min_max": [min(c["frac_time_numeric_text"] for c in cov), max(c["frac_time_numeric_text"] for c in cov)] if cov else None,
            "numeric_type_counts": ntypes,
            "simultaneous_texts_p90_median_video": float(np.median([c["simultaneous_texts_p50_p90_max"][1] for c in cov])) if cov else None,
            "numeric_spoken_frac": round(sum(sp) / len(sp), 2) if sp else None, "numeric_spoken_n": len(sp)}


def coverage(per_video):
    out = []
    for v in per_video:
        dur = v["duration_s"]
        fr = sorted({d["t"] for d in v["dets"] if not d["subtitle"] and not d["card"]})
        numfr = sorted({d["t"] for d in v["dets"] if not d["subtitle"] and not d["card"] and re.search(r"\d", d["text"])})
        cardfr = sum(1 for f in v["frames"] if f["luma"] <= 35)
        tr = v["tracks"]
        act = [sum(1 for t in tr if t["type"] != "micro_label" and t["t0"] <= f["t"] <= t["t1"]) for f in v["frames"]]
        row = {"vid": v["vid"], "simultaneous_texts_p50_p90_max": [int(np.percentile(act, 50)), int(np.percentile(act, 90)), int(max(act))] if act else None,
               "duration_s": round(dur, 1), "has_captions": v["has_captions"], "sub_band": v["band"],
               "tracks_total": len(tr), "tracks_per_min": round(len(tr) / dur * 60, 2),
               "numeric_tracks": sum(1 for t in tr if re.search(r"\d", t["text"])),
               "numeric_per_min": round(sum(1 for t in tr if re.search(r"\d", t["text"])) / dur * 60, 2),
               "name_tracks_per_min": round(sum(1 for t in tr if t["type"] in ("country", "water_body", "event_title", "name_other", "micro_label")) / dur * 60, 2),
               "frac_time_any_nonsub_text": round(len(fr) / max(v["n_frames"], 1), 3),
               "frac_time_numeric_text": round(len(numfr) / max(v["n_frames"], 1), 3),
               "card_frames_frac": round(cardfr / max(v["n_frames"], 1), 3)}
        out.append(row)
    return out



def calibrate(out: Path):
    """Render known fonts through the same OCR + style pipeline -> reference values for stem/h, stroke contrast."""
    from PIL import Image, ImageDraw, ImageFont
    import ggt_env as GE
    cands = []
    for fam, label in (("anton", "Anton"), ("inter", "Inter")):
        pth = GE.font_path(fam)
        if pth:
            if fam == "inter":
                for wgt in (400, 800):
                    cands.append((f"Inter {wgt}", pth, wgt))
            else:
                cands.append((label, pth, None))
    for pth, nm in (("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", "DejaVu Serif Bold"),):
        if Path(pth).exists():
            cands.append((nm, pth, None))
    rows = []
    for name, pth, wgt in cands:
        img = Image.new("RGB", (W, H), (70, 105, 92))
        d = ImageDraw.Draw(img)
        f = ImageFont.truetype(pth, 56)
        if wgt:
            try:
                f.set_variation_by_axes([14.0, float(wgt)])
            except Exception:
                pass
        for i, tx in enumerate(["Pacific Ocean", "RED SEA", "26,434", "Hawaii"]):
            d.text((200, 300 + i * 200), tx, font=f, fill=(250, 250, 250), stroke_width=2, stroke_fill=(20, 24, 28))
        arr = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
        for b, tx, cf in ocr(arr):
            w, h, ang, cx, cy = quad_geom(b)
            st = measure_style(arr, b)
            if st:
                rows.append({"font": name, "text": tx, "h_px": round(h, 1), "stem_over_h": round(st["stem_px"] / h, 3),
                             "stroke_contrast": st["stroke_contrast"], "width_per_char_over_h": round(w / max(len(norm(tx)), 1) / h, 3),
                             "outline_width_px": (st["outline"] or {}).get("width_px")})
    (out / "calibration_fonts.json").write_text(json.dumps(rows, indent=1))
    for r in rows:
        print(r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--fps", type=float, default=3.0)
    ap.add_argument("--videos", default="ggt", help="ggt (6 GeoGlobeTales refs) | ggt2 (ggt2/*.mp4) | ids,comma")
    ap.add_argument("--summarize-only", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--ours", nargs="*", help="run the same pipeline on our renders instead")
    ap.add_argument("--restyle", action="store_true", help="recompute style measurements on cached OCR (no OCR)")
    ap.add_argument("--calibrate", action="store_true", help="render our fonts through the same pipeline")
    ap.add_argument("--cap-s", type=float, default=None)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    if a.calibrate:
        calibrate(a.out)
        return
    countries = read_dbf_names(NE_DBF)
    jobs = []
    if a.ours:
        for p in a.ours:
            jobs.append((Path(p), "ours_" + Path(p).stem, None))
    elif a.videos == "ggt":
        for vid in GGT_CHANNEL_IDS:
            p = JAPAN if vid == "RFJhzBwVFSs" else REF_DIR / f"ref_{vid}.mp4"
            jobs.append((p, vid, vid))
    elif a.videos == "ggt2":
        for p in sorted((REF_DIR / "ggt2").glob("ggt2_*.mp4")):
            vid = p.stem[5:]
            jobs.append((p, vid, vid))
    else:
        for vid in a.videos.split(","):
            p = JAPAN if vid == "RFJhzBwVFSs" else next(iter(list(REF_DIR.glob(f"ref*_{vid}.mp4")) + list((REF_DIR / "ggt2").glob(f"ggt2_{vid}.mp4"))))
            jobs.append((p, vid, vid))
    per = []
    for p, vid, subid in jobs:
        if (a.summarize_only or a.restyle) and not (a.out / "ocr" / f"{vid}.json").exists():
            continue
        print(f"[typo] {vid}", flush=True)
        res = run_video(p, vid, a.fps, a.out, countries, force=a.force, cap_s=a.cap_s, restyle=a.restyle)
        wins = subtitle_windows(subid) if subid else ours_words(p)
        split_subtitle(res, wins)
        res["has_captions"] = bool(wins)
        res["band"] = band_of(res)
        res["tracks"] = build_tracks(res, countries, wins)
        per.append(res)
    tag = "ours" if a.ours else a.videos
    summ = {"schema": "flipcut.text_typography/1.0", "fps": a.fps, "label": tag, "n_videos": len(per),
            "total_duration_s": round(sum(v["duration_s"] for v in per), 1),
            "per_type": summarize(per, tag),
            "per_type_by_style_group": {g: summarize([v for v in per if style_group(v["vid"]) == g], tag)
                                        for g in sorted({style_group(v["vid"]) for v in per})},
            "per_video": coverage(per), "pooled": pooled(per)}
    (a.out / f"summary_{tag}.json").write_text(json.dumps(summ, ensure_ascii=False, indent=1))
    (a.out / f"tracks_{tag}.json").write_text(json.dumps([{"vid": v["vid"], "tracks": [{k: t[k] for k in t if k != "styles"} | {"style": track_style(t["styles"])} for t in v["tracks"]]} for v in per], ensure_ascii=False))
    md = [to_md(summ["per_type"], f"{tag}: all videos ({summ['n_videos']} videos, {summ['total_duration_s']} s)")]
    for g, pt in summ["per_type_by_style_group"].items():
        md.append(to_md(pt, f"{tag}: style group {g}"))
    md.append("### pooled\n\n```json\n" + json.dumps(summ["pooled"], indent=1) + "\n```\n")
    md.append("### per video\n\n| vid | s | captions | tracks/min | numeric/min | name/min | frac time any text | frac time numeric | simultaneous p50/p90/max |\n|---|---|---|---|---|---|---|---|---|")
    for r in summ["per_video"]:
        md.append(f"| {r['vid']} | {r['duration_s']} | {r['has_captions']} | {r['tracks_per_min']} | {r['numeric_per_min']} | {r['name_tracks_per_min']} | {r['frac_time_any_nonsub_text']} | {r['frac_time_numeric_text']} | {r['simultaneous_texts_p50_p90_max']} |")
    (a.out / f"table_{tag}.md").write_text("\n".join(md) + "\n")
    print_table(summ)


def to_md(pt: dict, title: str) -> str:
    cols = [("n", "n_tracks"), ("case", "case"), ("h %H p10/50/90", "h_pct_p10_p50_p90"), ("h px@1080 p50", "h_px_p50_at_1080x1920"),
            ("|tilt| p50 / >4deg", None), ("fill p50", "fill_hex_p50"), ("outline frac/hex/px", None), ("stem/h", "stem_over_h_p50"),
            ("stroke contrast", "stroke_contrast_p50"), ("w/char/h", "width_per_char_over_h_p50"), ("contrast", "contrast_ratio_p50"),
            ("dwell s p10/50/90", "dwell_s_p10_p50_p90"), ("screen-fixed", "screen_fixed_frac"), ("cx %W p10/50/90", "cx_pct_p10_p50_p90"),
            ("cy %H p10/50/90", "cy_pct_p10_p50_p90"), ("gap to sub top %H p10/p50", "gap_to_sub_top_pctH_p10_p50"), ("spoken", "spoken_frac"), ("fill class share", "fill_class_frac")]
    out = [f"### {title}", "", "| type | " + " | ".join(c[0] for c in cols) + " |", "|" + "---|" * (len(cols) + 1)]
    for ty, r in pt.items():
        if not r.get("n_tracks"):
            out.append(f"| {ty} | 0 |" + " |" * (len(cols) - 1))
            continue
        cells = []
        for name, key in cols:
            if name.startswith("|tilt|"):
                cells.append(f"{r['tilt_abs_deg_p50']} / {r['tilted_gt4deg_frac']}")
            elif name.startswith("outline"):
                cells.append(f"{r['outline_frac']} / {r['outline_hex_p50']} / {r['outline_width_px_p50']}")
            elif name == "fill class share":
                cells.append(", ".join(f"{k} {v}" for k, v in r["fill_class_frac"].items()))
            elif name == "case":
                cells.append(", ".join(f"{k} {v}" for k, v in r["case"].items()))
            else:
                v = r.get(key)
                cells.append("/".join(str(x) for x in v) if isinstance(v, list) else str(v))
        out.append(f"| {ty} | " + " | ".join(cells) + " |")
    return "\n".join(out) + "\n"


def track_style(styles):
    """Per-track median style (fill / outline colour, stem, widths) over all its sampled frames."""
    if not styles:
        return None
    o = [x["outline"] for x in styles if x["outline"]]
    return {"fill_bgr": np.median([x["fill_bgr"] for x in styles], axis=0).tolist(),
            "outline_bgr": np.median([x["bgr"] for x in o], axis=0).tolist() if o else None,
            "outline_width_px": float(np.median([x["width_px"] for x in o])) if o else None,
            "stem_px": float(np.median([x["stem_px"] for x in styles])), "n": len(styles)}


def print_table(s):
    print(f"\n## text typography ({s['label']}): {s['n_videos']} videos, {s['total_duration_s']} s")
    for ty, r in s["per_type"].items():
        if not r.get("n_tracks"):
            print(f"- {ty}: 0 tracks")
            continue
        print(f"- {ty}: " + json.dumps(r, ensure_ascii=False))
    print("\n| vid | s | caps | tracks/min | numeric/min | name/min | frac any text | frac numeric |")
    for r in s["per_video"]:
        print(f"| {r['vid']} | {r['duration_s']} | {r['has_captions']} | {r['tracks_per_min']} | {r['numeric_per_min']} | {r['name_tracks_per_min']} | {r['frac_time_any_nonsub_text']} | {r['frac_time_numeric_text']} |")


if __name__ == "__main__":
    main()
