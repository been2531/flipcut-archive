#!/usr/bin/env python3
"""Render a ~25s modern_geo test Short driven by DEM+Chaikin prep & event-bound camera.

No AI imagery. Uses:
  - prep_terrain_borders.py (AWS Terrarium DEM hillshade + Natural Earth Chaikin 2x AA borders)
  - camera_planner.py (event-bound targets/route-tip tracking/number-read holds + exp_out easing)
  - geoglobetales_presets.json (easing shape & QC bounds only)
  - edge-tts (word-timed narration) + subtle event SFX (no continuous BGM bed)
"""
from __future__ import annotations

import argparse
import asyncio
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parent))
import ggt_env as GE  # noqa: E402

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import camera_planner as CP  # noqa: E402
import prep_terrain_borders as PTB  # noqa: E402

W, H = 1080, 1920
FPS = 30
SAFE_TOP_Y = int(H * 0.145)  # strictly keep top 14% clear
CAPTION_CENTER_Y = int(round(H * 0.714))  # 1371px, matching GGT 71.4% H


# Measured typography (1080x1920 GGT refs, real values only):
#   map numbers cap 71-80px = 3.70-4.17%H  ("2,551 km" mB1U5W8nwTg t=12.5s; "15TH CENTURY" t=18s)
#   secondary unit cap 54-60px = 2.81-3.12%H  ("96 km", "60 mi")
#   place names cap 35-37px = 1.82-1.93%H  ("Hull, England" mtXDt-TJht4 t=16s)
#   caption cap 2.42%H ≈ 46px, font 3.36%H ≈ 64px, y=71.4%H  (ggt_precision 720p audit, scaled)
#   dark outline stroke median 2px (p25=1, p75=3) around "2,551 km"
# Anton 90 → "5" cap 79px (4.11%H); Anton 70 → "5" cap 61px (3.18%H);
# Inter 800 50 → "H" cap 37px (1.93%H); Inter 800 64 → "H" cap 47px (2.45%H).
FONT_ANTON = GE.font_path("anton") or ""
FONT_INTER = GE.font_path("inter") or ""
FONT_DEJAVU_BOLD = GE.font_path("sans_bold") or ""
YELLOW = (255, 201, 60, 255)       # #FFC93C GGT accent
WHITE = (248, 250, 252, 255)
STROKE_COL = (8, 12, 16, 255)
SHADOW_OFF = (2, 3)


def load_font(size: int, bold: bool = True, family: str = "inter") -> ImageFont.ImageFont:
    if family == "anton" and Path(FONT_ANTON).is_file():
        return ImageFont.truetype(FONT_ANTON, size)
    if family == "inter" and Path(FONT_INTER).is_file():
        font = ImageFont.truetype(FONT_INTER, size)
        try:
            font.set_variation_by_axes([14.0, 800.0 if bold else 500.0])
        except Exception:
            pass
        return font
    fallback = FONT_DEJAVU_BOLD if bold else (GE.font_path("sans") or "")
    if Path(fallback).is_file():
        return ImageFont.truetype(fallback, size)
    return ImageFont.load_default()


async def _synth_line(text: str, out_mp3: Path, voice: str, rate: str) -> list[dict]:
    import edge_tts

    comm = edge_tts.Communicate(text, voice=voice, rate=rate, boundary="WordBoundary")
    words = []
    with out_mp3.open("wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                words.append({
                    "text": chunk["text"],
                    "t0": chunk["offset"] / 1e7,
                    "dur": chunk["duration"] / 1e7,
                })
    return words


def parse_tts_rate_pct(rate: str) -> float:
    s = rate.strip().rstrip("%")
    val = float(s)
    if val < 0.0:
        raise ValueError(f"Negative TTS rate ({rate}) is forbidden by GGT audio pace rules (min 0%).")
    return val


def synthesize_narration(lines: list[str], tmp_dir: Path, voice: str = "en-US-BrianNeural", rate: str = "+16%") -> list[dict]:
    parse_tts_rate_pct(rate)

    async def run_all():
        res = []
        for idx, txt in enumerate(lines):
            mp3 = tmp_dir / f"line_{idx}.mp3"
            wav_trim = tmp_dir / f"line_{idx}_trim.wav"
            words = await _synth_line(txt, mp3, voice, rate)
            raw_dur = float(
                subprocess.check_output(
                    [GE.ffprobe(), "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(mp3)],
                    text=True,
                ).strip()
            )
            if words:
                t_trim0 = max(0.0, words[0]["t0"] - 0.025)
                t_trim1 = min(raw_dur, words[-1]["t0"] + words[-1]["dur"] + 0.035)
            else:
                t_trim0, t_trim1 = 0.0, raw_dur
            subprocess.run(
                [
                    GE.ffmpeg(), "-y", "-nostdin", "-v", "error",
                    "-ss", f"{t_trim0:.4f}", "-to", f"{t_trim1:.4f}",
                    "-i", str(mp3), "-ac", "1", "-ar", "48000", str(wav_trim),
                ],
                check=True,
            )
            dur = max(0.1, t_trim1 - t_trim0)
            shifted = [
                {"text": w["text"], "t0": max(0.0, w["t0"] - t_trim0), "dur": w["dur"]}
                for w in words
            ]
            res.append({"text": txt, "mp3": str(wav_trim), "raw_mp3": str(mp3), "dur": dur, "words": shifted})
        return res

    return asyncio.run(run_all())


def build_audio_track(
    line_infos: list[dict],
    beat_starts: list[float],
    sfx_events: list[tuple],
    total_dur: float,
    tmp_dir: Path,
    out_wav: Path,
):
    """Mix voice narration + event SFX (NO continuous BGM bed).

    ``sfx_events`` items are ``(t, kind)`` or ``(t, kind, db)``; ``db`` is the hit's level
    relative to the voice RMS (the measured reference table's unit — see sfx_plan.py), so the
    mix carries the *relationship* between a zoom-through and a number rather than one hand-set
    gain for everything.
    """
    sr = 48000
    n_samples = int(math.ceil(total_dur * sr))
    mix = np.zeros(n_samples, dtype=np.float32)

    # Load each TTS line as 48kHz float32 PCM via ffmpeg
    for info, t0 in zip(line_infos, beat_starts):
        raw = subprocess.check_output(
            [GE.ffmpeg(), "-nostdin", "-v", "error", "-i", info["mp3"], "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
        )
        pcm = np.frombuffer(raw, dtype=np.float32)
        s0 = int(round(t0 * sr))
        s1 = min(n_samples, s0 + len(pcm))
        if s1 > s0:
            mix[s0:s1] += pcm[: s1 - s0] * 0.92

    # the voice's own level sets every hit's gain (dB relative to voice RMS)
    voiced = mix[np.abs(mix) > 1e-4]
    voice_rms = float(np.sqrt(np.mean(voiced ** 2))) if voiced.size else 0.05

    # Synthesize clean band-limited SFX (soft low whoosh + muted pop/thud, zero hiss)
    rng = np.random.default_rng(42)
    for ev in sfx_events:
        t_ev, kind = float(ev[0]), str(ev[1])
        db = float(ev[2]) if len(ev) > 2 else None
        s0 = int(round(t_ev * sr))
        if s0 < 0 or s0 >= n_samples:
            continue
        if kind == "whoosh":
            d_s = 0.28
            n = int(d_s * sr)
            t = np.linspace(0.0, d_s, n, dtype=np.float32)
            env = np.maximum(0.0, np.sin(np.pi * (t / d_s))) ** 1.6
            # Low-mid filtered sweep (180..460 Hz)
            f_inst = 180.0 + 260.0 * (t / d_s)
            phase = 2.0 * np.pi * np.cumsum(f_inst) / sr
            sig = (0.6 * np.sin(phase) + 0.4 * np.sin(phase * 1.5)) * env * 0.13
        elif kind == "thud":
            d_s = 0.16
            n = int(d_s * sr)
            t = np.linspace(0.0, d_s, n, dtype=np.float32)
            freq = 125.0 * np.exp(-12.0 * t) + 48.0
            phase = 2.0 * np.pi * np.cumsum(freq) / sr
            sig = np.sin(phase) * np.exp(-20.0 * t) * 0.26
        else:  # tick_pop
            d_s = 0.085
            n = int(d_s * sr)
            t = np.linspace(0.0, d_s, n, dtype=np.float32)
            freq = 540.0 * np.exp(-26.0 * t) + 210.0
            phase = 2.0 * np.pi * np.cumsum(freq) / sr
            sig = np.sin(phase) * np.exp(-32.0 * t) * 0.16
            # subtle click transient
            sig[: int(0.004 * sr)] += rng.normal(0.0, 0.03, size=int(0.004 * sr)).astype(np.float32)

        if db is not None:
            r = float(np.sqrt(np.mean(sig ** 2)) + 1e-9)
            sig = sig * (voice_rms * (10.0 ** (db / 20.0)) / r)
        s1 = min(n_samples, s0 + len(sig))
        mix[s0:s1] += sig[: s1 - s0]

    # Soft limiter & normalize RMS without adding any continuous bed
    mix = np.nan_to_num(mix, nan=0.0, posinf=0.0, neginf=0.0)
    peak = float(np.max(np.abs(mix)))
    if peak > 0.88:
        mix = np.tanh(mix / peak * 1.25) * 0.85

    raw_wav = tmp_dir / "mix_f32.raw"
    mix.astype(np.float32).tofile(raw_wav)
    subprocess.run(
        [GE.ffmpeg(), "-y", "-nostdin", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", str(raw_wav),
         "-af", "loudnorm=I=-15.0:TP=-1.5:LRA=9", str(out_wav)],
        check=True,
    )
    raw_wav.unlink(missing_ok=True)


def geo_to_plate_px(lon: float, lat: float, plate_meta: dict) -> tuple[float, float]:
    wp = plate_meta["wp"]
    ox = plate_meta["ox"]
    oy = plate_meta["oy"]
    px = (lon + 180.0) / 360.0 * wp - ox
    py = CP.lat_to_merc_y(lat) * wp - oy
    return (px, py)


def cam_to_screen_xy(lon: float, lat: float, cam_lon: float, cam_lat: float, span_lon_deg: float, plate_meta: dict) -> tuple[float, float]:
    px, py = geo_to_plate_px(lon, lat, plate_meta)
    cx, cy = geo_to_plate_px(cam_lon, cam_lat, plate_meta)
    wp = plate_meta["wp"]
    view_w_plate = (span_lon_deg / 360.0) * wp
    scale = W / max(1e-6, view_w_plate)
    sx = (px - cx) * scale + W * 0.5
    sy = (py - cy) * scale + H * 0.5
    return (sx, sy)


def draw_ship_icon(draw: ImageDraw.ImageDraw, cx: float, cy: float, angle_rad: float, size: float = 16.0):
    """Clean crisp vector cargo-vessel silhouette pointing along angle_rad."""
    pts_local = [
        (size * 1.15, 0.0),
        (size * 0.45, size * 0.46),
        (-size * 0.95, size * 0.44),
        (-size * 0.95, -size * 0.44),
        (size * 0.45, -size * 0.46),
    ]
    ca, sa = math.cos(angle_rad), math.sin(angle_rad)
    pts = [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts_local]
    draw.polygon(pts, fill=(255, 201, 60, 245), outline=(18, 22, 28, 255))
    # Bridge cabin block
    cab_local = [(-size * 0.72, -size * 0.25), (-size * 0.38, -size * 0.25), (-size * 0.38, size * 0.25), (-size * 0.72, size * 0.25)]
    cab = [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in cab_local]
    draw.polygon(cab, fill=(245, 248, 250, 255), outline=(18, 22, 28, 255))


def _text_size(font: ImageFont.ImageFont, text: str) -> tuple[int, int, tuple[int, int, int, int]]:
    dummy = Image.new("L", (8, 8))
    d = ImageDraw.Draw(dummy)
    bb = d.textbbox((0, 0), text, font=font)
    return bb[2] - bb[0], bb[3] - bb[1], bb


def draw_stroked_text(
    ov: Image.Image,
    xy: tuple[float, float],
    text: str,
    font: ImageFont.ImageFont,
    fill=WHITE,
    stroke_px: int = 3,
    shadow_r: int = 5,
    shadow_off: tuple[int, int] = (2, 3),
    anchor: str = "mm",
    stroke_fill=STROKE_COL,
    shadow_alpha: int = 150,
) -> None:
    """Map-embedded type: fill + thin dark stroke + soft shadow. NEVER a filled box."""
    if not text:
        return
    w, h, bb = _text_size(font, text)
    # Support a simple middle-center anchor, else treat xy as top-left of ink
    if anchor == "mm":
        x = float(xy[0]) - (bb[0] + bb[2]) / 2.0
        y = float(xy[1]) - (bb[1] + bb[3]) / 2.0
    elif anchor == "lt":
        x, y = float(xy[0]) - bb[0], float(xy[1]) - bb[1]
    elif anchor == "ls":
        # Shared typographic baseline (xy[1] is baseline y; textbbox (0,0) places baseline at y=0)
        x, y = float(xy[0]) - bb[0], float(xy[1])
    else:
        x, y = float(xy[0]), float(xy[1])

    pad = shadow_r + abs(shadow_off[0]) + abs(shadow_off[1]) + stroke_px + 4
    layer_w, layer_h = int(w + pad * 2 + 8), int(h + pad * 2 + 8)
    layer = Image.new("RGBA", (layer_w, layer_h), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    lx, ly = pad - bb[0], pad - bb[1]
    # Soft shadow (no hard rectangle)
    ld.text((lx + shadow_off[0], ly + shadow_off[1]), text, font=font, fill=(0, 0, 0, shadow_alpha),
            stroke_width=stroke_px, stroke_fill=(0, 0, 0, shadow_alpha))
    layer = layer.filter(__import__("PIL.ImageFilter", fromlist=["GaussianBlur"]).GaussianBlur(radius=shadow_r))
    ld = ImageDraw.Draw(layer)
    if stroke_px > 0:
        ld.text((lx, ly), text, font=font, fill=fill, stroke_width=stroke_px, stroke_fill=stroke_fill)
    else:
        ld.text((lx, ly), text, font=font, fill=fill)
    dest = (int(round(x - pad + bb[0])), int(round(y - pad + bb[1])))
    ov.alpha_composite(layer, dest)


def draw_map_number(ov: Image.Image, sx: float, sy: float, primary: str, secondary: str | None = None,
                    fill_primary=YELLOW, fill_secondary=WHITE, f_num=None, f_unit=None) -> None:
    """Large map-embedded number typography (GGT: no box, yellow/white + dark stroke + soft shadow)."""
    f_num = f_num or load_font(90, family="anton")
    f_unit = f_unit or load_font(70, family="anton")
    pw, ph, _ = _text_size(f_num, primary)
    sw, sh = (0, 0)
    if secondary:
        sw, sh, _ = _text_size(f_unit, secondary)
    gap = 6 if secondary else 0
    total_h = ph + gap + sh
    # Keep inside the safe map band, never into the top 14% or caption band
    cx = max(pw * 0.5 + 24.0, min(W - pw * 0.5 - 24.0, float(sx)))
    cy = max(float(SAFE_TOP_Y + total_h * 0.5 + 8), min(float(CAPTION_CENTER_Y - 130 - total_h * 0.5), float(sy)))
    y_primary = cy - (total_h * 0.5) + ph * 0.5
    # one shadow offset (2, 3) for every typographic layer -> consistent light direction (motion-strip shadow std)
    draw_stroked_text(ov, (cx, y_primary), primary, f_num, fill=fill_primary, stroke_px=3, shadow_r=6, shadow_off=SHADOW_OFF, anchor="mm")
    if secondary:
        y_sec = y_primary + ph * 0.5 + gap + sh * 0.5
        draw_stroked_text(ov, (cx, y_sec), secondary, f_unit, fill=fill_secondary, stroke_px=2, shadow_r=5, shadow_off=SHADOW_OFF, anchor="mm")


def draw_map_label(ov: Image.Image, sx: float, sy: float, text: str, f_lbl) -> None:
    """Place name: plain stroked white type, no box. Cap ~1.9%H (37px @1080)."""
    if sy < SAFE_TOP_Y or sy > CAPTION_CENTER_Y - 95:
        return
    sx = max(80.0, min(W - 80.0, float(sx)))
    sy = max(float(SAFE_TOP_Y + 24), min(float(CAPTION_CENTER_Y - 110), float(sy)))
    draw_stroked_text(ov, (sx, sy), text, f_lbl, fill=WHITE, stroke_px=2, shadow_r=4, shadow_off=SHADOW_OFF, anchor="mm")


def draw_ggt_captions(ov: Image.Image, words: list[dict], t_local: float, f_cap) -> None:
    """Caption band at 71.4% H: white/gold type, thin dark stroke + soft shadow, no box."""
    if not words:
        return
    chunks = [words[i : i + 4] for i in range(0, len(words), 4)]
    active_chunk = chunks[-1]
    for ch in chunks:
        c_end = ch[-1]["t0"] + ch[-1]["dur"] + 0.18
        if t_local <= c_end:
            active_chunk = ch
            break
    dummy = ImageDraw.Draw(Image.new("L", (8, 8)))
    spaces = 14
    widths = [dummy.textlength(w["text"], font=f_cap) for w in active_chunk]
    total_w = sum(widths) + spaces * (len(active_chunk) - 1)
    # Fixed shared baseline keeps all words & lines rock-solid (0px Y jitter)
    asc, _ = f_cap.getmetrics()
    y_baseline = float(CAPTION_CENTER_Y) + asc * 0.42
    x = (W - total_w) * 0.5
    for w, ww in zip(active_chunk, widths):
        is_active = w["t0"] <= t_local <= (w["t0"] + w["dur"] + 0.14)
        col = YELLOW if is_active else WHITE
        draw_stroked_text(ov, (x, y_baseline), w["text"], f_cap, fill=col, stroke_px=3, shadow_r=5, shadow_off=(2, 3), anchor="ls")
        x += ww + spaces


def smooth_catmull_rom(pts: list[tuple[float, float]], steps_per_seg: int = 16) -> list[tuple[float, float]]:
    if len(pts) < 3:
        return pts
    ext = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = [np.array(p, dtype=np.float64) for p in ext[i - 1 : i + 3]]
        for s in range(steps_per_seg):
            t = s / steps_per_seg
            t2, t3 = t * t, t * t * t
            p = 0.5 * (
                (2 * p1)
                + (-p0 + p2) * t
                + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                + (-p0 + 3 * p1 - 3 * p2 + p3) * t3
            )
            out.append((float(p[0]), float(p[1])))
    out.append(pts[-1])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-mp4", type=Path, default=GE.out_dir() / "suez_event_cam_test.mp4")
    ap.add_argument("--work-dir", type=Path, default=GE.work_dir("flipcut_tmp_render_test"))
    args = ap.parse_args()

    args.out_mp4.parent.mkdir(parents=True, exist_ok=True)
    args.work_dir.mkdir(parents=True, exist_ok=True)

    # 1. Preprocess DEM hillshade + Chaikin-smoothed borders covering Red Sea / Suez / East Med / Southern Africa
    dem_dir = args.work_dir / "dem_plate"
    plate_name = "redsea_africa_dem_z6_v3"
    plate_meta_path = dem_dir / f"{plate_name}.json"
    if not plate_meta_path.is_file():
        print("[1/5] Baking Terrarium DEM hillshade + Chaikin 2x AA borders (z=6)...", flush=True)
        subprocess.run(
            [
                sys.executable,
                str(HERE / "prep_terrain_borders.py"),
                "--name", plate_name,
                "--bbox", "2.0", "-23.0", "62.0", "58.0",
                "--z", "6",
                "--palette", "modern_geo",
                "--simplify-px", "0.6",
                "--chaikin-iters", "1",
                "--out-dir", str(dem_dir),
            ],
            check=True,
        )
    plate_meta = json.loads(plate_meta_path.read_text(encoding="utf-8"))
    plate_bgr = cv2.imread(plate_meta["file"], cv2.IMREAD_COLOR)
    smoothed_gj = json.loads(Path(plate_meta["smoothed_borders_geojson"]).read_text(encoding="utf-8"))
    egypt_polys = [
        f["geometry"] for f in smoothed_gj["features"]
        if (f["properties"].get("name") or "").lower() == "egypt"
    ]

    # 2. Synthesize 4 crisp narration lines -> drive beat start/end from real spoken length (no fixed timers)
    print("[2/5] Synthesizing narration via edge-tts...", flush=True)
    lines = [
        "In 2023, 26,434 ships crossed the Suez Canal, a record year.",
        "Then Red Sea attacks choked the corridor to Bab el-Mandeb.",
        "By 2024, canal traffic plunged fifty percent to 13,213 ships.",
        "Cargo rerouted around Africa, adding 7,600 kilometers.",
    ]
    tts_voice = "en-US-BrianNeural"
    tts_rate = "+16%"
    tts_rate_pct = parse_tts_rate_pct(tts_rate)
    line_infos = synthesize_narration(lines, args.work_dir, voice=tts_voice, rate=tts_rate)

    # Tight GGT-calibrated inter-beat pauses (~0.28s median, p90 <= 0.66s) while camera holds 0.78-0.88s across sentence tail + pause
    gap_after = [0.28, 0.28, 0.30, 0.32]
    beat_starts = []
    beat_ends = []
    t_cur = 0.08
    for idx, info in enumerate(line_infos):
        beat_starts.append(t_cur)
        t_cur += info["dur"] + gap_after[idx]
        beat_ends.append(t_cur)
    total_dur = beat_ends[-1]

    # Save narration word metadata for audio pace QC
    abs_words = []
    for bs, info in zip(beat_starts, line_infos):
        for w in info["words"]:
            abs_words.append({"text": w["text"], "t0": round(bs + w["t0"], 4), "dur": round(w["dur"], 4)})
    narr_meta = {
        "voice": tts_voice,
        "tts_rate": tts_rate,
        "tts_rate_pct": tts_rate_pct,
        "total_dur_s": round(total_dur, 4),
        "lines": lines,
        "beat_starts": [round(x, 4) for x in beat_starts],
        "beat_ends": [round(x, 4) for x in beat_ends],
        "words": abs_words,
    }
    args.out_mp4.with_suffix(".narration_meta.json").write_text(json.dumps(narr_meta, indent=2), encoding="utf-8")

    # 3. Build event-bound camera spec & validate against geoglobetales_presets.json bounds
    print(f"[3/5] Planning & validating event-bound camera ({total_dur:.2f}s)...", flush=True)
    red_sea_wps = [[32.55, 30.00], [33.8, 27.6], [36.5, 24.0], [39.0, 20.0], [41.5, 15.8], [43.33, 12.58]]
    detour_wps = [[32.55, 30.00], [31.5, 31.3], [33.0, 28.0]]  # cape arc drawn separately in Beat 4
    cape_arc_wps = [[43.33, 12.58], [48.0, 12.0], [51.5, 8.5], [49.0, 3.0], [43.5, -2.0]]

    t_b1_hold = beat_ends[0] - 0.85
    t_b2_hold = beat_ends[1] - 0.80
    t_b3_hold = beat_ends[2] - 0.85
    t_b4_hold = beat_ends[3] - 0.80

    scene_spec = {
        "episode_id": "01_red_sea_suez_crisis_test",
        "playlist": "modern_geo",
        "beats": [
            {
                "beat_id": "b1_suez_record",
                "t_start": 0.0,
                "t_end": beat_ends[0],
                "focus_bbox": [22.0, 18.0, 42.0, 35.0],
                "start_pad_frac": 1.25,
                "labels": [
                    {"text": "EGYPT", "y_frac": 0.42},
                    {"text": "SUEZ CANAL", "y_frac": 0.30},
                    {"text": "26,434 SHIPS", "y_frac": 0.36},
                ],
                "events": [
                    {"type": "territory_focus", "t": 0.0, "t_arrive": t_b1_hold * 0.55, "bbox": [25.0, 22.0, 36.5, 32.0], "pad_frac": 0.35},
                    {"type": "chokepoint_focus", "t": t_b1_hold * 0.55, "t_arrive": t_b1_hold, "bbox": [30.8, 28.4, 34.4, 31.6], "pad_frac": 0.30, "min_span_deg": 6.8},
                    {"type": "number_label", "t_appear": t_b1_hold, "hold_for_read_s": 0.85, "text": "26,434 SHIPS"},
                ],
            },
            {
                "beat_id": "b2_red_sea_corridor",
                "t_start": beat_ends[0],
                "t_end": beat_ends[1],
                "settle_bbox": [38.0, 12.0, 45.0, 20.0],
                "settle_pad_frac": 0.45,
                "labels": [
                    {"text": "RED SEA", "y_frac": 0.38},
                    {"text": "BAB EL-MANDEB", "y_frac": 0.48},
                    {"text": "12% GLOBAL TRADE", "y_frac": 0.36},
                ],
                "events": [
                    {"type": "route_follow", "t0": beat_ends[0], "t1": t_b2_hold, "waypoints": red_sea_wps, "span_deg_start": 10.5, "span_deg_end": 12.2},
                    {"type": "number_label", "t_appear": t_b2_hold, "hold_for_read_s": 0.80, "text": "12% TRADE"},
                ],
            },
            {
                "beat_id": "b3_traffic_collapse",
                "t_start": beat_ends[1],
                "t_end": beat_ends[2],
                "labels": [
                    {"text": "SUEZ CANAL", "y_frac": 0.30},
                    {"text": "-50% TRAFFIC", "y_frac": 0.42},
                ],
                "events": [
                    {"type": "chokepoint_focus", "t": beat_ends[1], "t_arrive": t_b3_hold, "bbox": [30.2, 25.5, 36.8, 31.5], "pad_frac": 0.32, "min_span_deg": 8.6},
                    {"type": "number_label", "t_appear": t_b3_hold, "hold_for_read_s": 0.85, "text": "13,213 SHIPS"},
                ],
            },
            {
                "beat_id": "b4_cape_detour",
                "t_start": beat_ends[2],
                "t_end": beat_ends[3],
                "labels": [
                    {"text": "RED SEA", "y_frac": 0.30},
                    {"text": "INDIAN OCEAN", "y_frac": 0.46},
                    {"text": "+7,600 KM", "y_frac": 0.42},
                ],
                "events": [
                    {"type": "route_follow", "t0": beat_ends[2], "t1": t_b4_hold, "waypoints": [[34.0, 26.0], [41.5, 16.0], [45.0, 10.0], [42.0, 12.0]], "span_deg_start": 13.5, "span_deg_end": 28.0},
                    {"type": "number_label", "t_appear": t_b4_hold, "hold_for_read_s": 0.80, "text": "+7,600 km"},
                ],
            },
        ],
    }

    presets = json.loads((HERE / "geoglobetales_presets.json").read_text(encoding="utf-8"))
    cam_plan = CP.build_event_camera_plan(scene_spec, presets)
    cam_qc = CP.validate_plan(cam_plan, scene_spec, presets)
    print("Camera QC:", json.dumps(cam_qc["metrics"]), "passed=", cam_qc["passed"], "violations=", cam_qc["violations"], flush=True)
    if not cam_qc["passed"]:
        raise SystemExit(f"Camera QC failed bounds: {cam_qc['violations']}")

    # Save camera QC alongside final outputs
    cam_qc_path = args.out_mp4.with_suffix(".camera_qc.json")
    cam_qc_path.write_text(json.dumps(cam_qc, indent=2), encoding="utf-8")

    # 4. Build audio WAV
    print("[4/5] Mixing voice + event SFX (no BGM bed)...", flush=True)
    sfx_events = [
        (0.05, "whoosh"),
        (t_b1_hold, "thud"),
        (beat_ends[0] + 0.06, "whoosh"),
        (t_b2_hold, "thud"),
        (beat_ends[1] + 0.05, "whoosh"),
        (t_b3_hold, "thud"),
        (beat_ends[2] + 0.05, "whoosh"),
        (t_b4_hold, "tick_pop"),
    ]
    audio_wav = args.work_dir / "audio_mix.wav"
    build_audio_track(line_infos, beat_starts, sfx_events, total_dur, args.work_dir, audio_wav)

    # Pre-build smooth splines + plate polygon masks for Egypt highlight
    red_sea_dense = smooth_catmull_rom([tuple(p) for p in red_sea_wps], steps_per_seg=18)
    cape_dense = smooth_catmull_rom([tuple(p) for p in cape_arc_wps], steps_per_seg=16)

    egypt_plate_rings = []
    for geom in egypt_polys:
        coords_list = geom["coordinates"] if geom["type"] == "Polygon" else [p[0] for p in geom["coordinates"]]
        for ring in coords_list:
            pts = np.array([geo_to_plate_px(lon, lat, plate_meta) for lon, lat in ring], dtype=np.float32)
            egypt_plate_rings.append(pts)

    # Subtle vignette mask matching modern_geo dark framing
    yv, xv = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xv - W * 0.5) / (W * 0.5)
    dy = (yv - H * 0.42) / (H * 0.58)
    vig = np.clip(1.0 - 0.28 * np.clip(dx * dx + dy * dy - 0.42, 0.0, 2.0), 0.68, 1.0)[..., None]

    f_num = load_font(86, family="anton")          # cap 76px = 3.96%H (GGT measured 3.70-4.17%H)
    f_unit = load_font(64, family="anton")         # cap 56px = 2.92%H (GGT measured 2.81-3.12%H)
    f_lbl = load_font(50, bold=True, family="inter")  # cap 37px = 1.93%H (Hull, England)
    f_cap = load_font(64, bold=True, family="inter")  # cap 47px = 2.45%H, font 3.36%H audit

    # 5. Render frames straight into ffmpeg stdin pipe (zero temp PNG clutter!)
    n_frames = int(round(total_dur * FPS))
    print(f"[5/5] Rendering {n_frames} frames ({W}x{H} @ {FPS}fps) -> {args.out_mp4} ...", flush=True)
    ff_cmd = [
        GE.ffmpeg(), "-y", "-nostdin", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", str(audio_wav),
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest",
        str(args.out_mp4),
    ]
    proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE)

    # Pre-allocate plate Egypt overlay blend
    plate_egypt = plate_bgr.copy()
    if egypt_plate_rings:
        ov_e = plate_bgr.copy()
        for pts in egypt_plate_rings:
            cv2.fillPoly(ov_e, [pts.astype(np.int32)], (52, 130, 158))  # BGR warm golden-olive highlight
        plate_egypt = cv2.addWeighted(plate_bgr, 0.72, ov_e, 0.28, 0.0)

    wp = plate_meta["wp"]
    t_b1_badge = t_b1_hold
    t_b2_draw0, t_b2_draw1 = beat_ends[0], t_b2_hold
    t_b2_badge = t_b2_hold
    t_b3_badge = t_b3_hold
    t_b4_badge = t_b4_hold

    for fi in range(n_frames):
        t = fi / FPS
        cam_lon, cam_lat, span_lon_deg, _ = cam_plan.evaluate(t)
        cx, cy = geo_to_plate_px(cam_lon, cam_lat, plate_meta)
        view_w_plate = (span_lon_deg / 360.0) * wp
        scale = W / max(1e-6, view_w_plate)

        # Affine warp from plate_bgr (with Egypt tint active in Beat 1 & 3) into 1080x1920 BGR
        use_egypt = (t < beat_ends[0] + 0.4) or (beat_ends[1] <= t <= beat_ends[2])
        src_plate = plate_egypt if use_egypt else plate_bgr
        M = np.array([[scale, 0.0, W * 0.5 - cx * scale], [0.0, scale, H * 0.5 - cy * scale]], dtype=np.float32)
        frame_bgr = cv2.warpAffine(
            src_plate, M, (W, H),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_REPLICATE,
        )
        # Apply subtle dark vignette & rich contrast grade (modern_geo)
        frame_bgr = np.clip(frame_bgr.astype(np.float32) * vig, 0, 255).astype(np.uint8)
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        pil_im = Image.fromarray(frame_rgb, mode="RGB").convert("RGBA")
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        # Subtle geographic labels (strictly <=3, outside top 14%)
        if t < beat_ends[0]:
            ex, ey = cam_to_screen_xy(29.8, 26.8, cam_lon, cam_lat, span_lon_deg, plate_meta)
            draw_map_label(ov, ex, ey, "EGYPT", f_lbl)
            sx, sy = cam_to_screen_xy(32.55, 30.00, cam_lon, cam_lat, span_lon_deg, plate_meta)
            if t < t_b1_badge:
                draw_map_label(ov, sx + 75, sy - 22, "SUEZ CANAL", f_lbl)
        elif t < beat_ends[1]:
            rx, ry = cam_to_screen_xy(38.0, 21.0, cam_lon, cam_lat, span_lon_deg, plate_meta)
            draw_map_label(ov, rx + 70, ry, "RED SEA", f_lbl)
            bx, by = cam_to_screen_xy(43.33, 12.58, cam_lon, cam_lat, span_lon_deg, plate_meta)
            draw_map_label(ov, bx - 95, by + 64, "BAB EL-MANDEB", f_lbl)
        elif t < beat_ends[2]:
            sx, sy = cam_to_screen_xy(32.55, 30.00, cam_lon, cam_lat, span_lon_deg, plate_meta)
            draw_map_label(ov, sx, sy - 42, "SUEZ CANAL", f_lbl)
        else:
            rx, ry = cam_to_screen_xy(38.0, 21.0, cam_lon, cam_lat, span_lon_deg, plate_meta)
            draw_map_label(ov, rx, ry, "RED SEA", f_lbl)

        # Beat 1: Suez chokepoint pulse + 26,434 badge
        if t < beat_ends[0] + 0.2:
            sx, sy = cam_to_screen_xy(32.55, 30.00, cam_lon, cam_lat, span_lon_deg, plate_meta)
            d.ellipse((sx - 12, sy - 12, sx + 12, sy + 12), fill=(255, 201, 60, 235), outline=(12, 16, 20, 255), width=3)
            if t >= t_b1_badge:
                draw_map_number(ov, sx, sy - 130, "26,434", "SHIPS", fill_primary=YELLOW, f_num=f_num, f_unit=f_unit)

        # Beat 2: Advancing Red Sea route + cargo ship tip + Bab el-Mandeb red chokepoint ring
        if beat_ends[0] <= t <= beat_ends[2] + 0.3:
            if t < beat_ends[1]:
                u_draw = max(0.05, min(1.0, (t - t_b2_draw0) / max(0.1, t_b2_draw1 - t_b2_draw0)))
            else:
                u_draw = 1.0
            n_pts = max(2, int(round(u_draw * len(red_sea_dense))))
            pts_sc = [cam_to_screen_xy(lo, la, cam_lon, cam_lat, span_lon_deg, plate_meta) for lo, la in red_sea_dense[:n_pts]]
            d.line(pts_sc, fill=(10, 14, 18, 220), width=11, joint="curve")
            d.line(pts_sc, fill=(224, 72, 56, 240) if t >= t_b2_badge else (255, 201, 60, 240), width=6, joint="curve")
            if t < beat_ends[1] and len(pts_sc) >= 2:
                p_prev, p_tip = pts_sc[-2], pts_sc[-1]
                ang = math.atan2(p_tip[1] - p_prev[1], p_tip[0] - p_prev[0])
                draw_ship_icon(d, p_tip[0], p_tip[1], ang, size=18.0)

        if beat_ends[0] <= t < beat_ends[1] and t >= t_b2_badge:
            bx, by = cam_to_screen_xy(43.33, 12.58, cam_lon, cam_lat, span_lon_deg, plate_meta)
            d.ellipse((bx - 24, by - 24, bx + 24, by + 24), outline=(228, 68, 52, 245), width=5)
            draw_map_number(ov, bx - 40, by - 120, "12%", "GLOBAL TRADE", fill_primary=YELLOW, f_num=f_num, f_unit=f_unit)

        # Beat 3: -50% -> 13,213 SHIPS hold badge
        if beat_ends[1] <= t < beat_ends[2] and t >= t_b3_badge:
            cx_sc, cy_sc = cam_to_screen_xy(34.5, 26.5, cam_lon, cam_lat, span_lon_deg, plate_meta)
            draw_map_number(ov, cx_sc, cy_sc, "-50%", "13,213 SHIPS", fill_primary=YELLOW, f_num=f_num, f_unit=f_unit)

        # Beat 4: Cape detour dashed route + +7,600 KM badge
        if t >= beat_ends[2]:
            u_cap = max(0.05, min(1.0, (t - beat_ends[2]) / max(0.2, beat_ends[3] - beat_ends[2] - 0.8)))
            n_cap = max(2, int(round(u_cap * len(cape_dense))))
            c_pts = [cam_to_screen_xy(lo, la, cam_lon, cam_lat, span_lon_deg, plate_meta) for lo, la in cape_dense[:n_cap]]
            for k in range(0, len(c_pts) - 1, 2):
                d.line([c_pts[k], c_pts[k + 1]], fill=(255, 201, 60, 235), width=7)
            if len(c_pts) >= 2:
                ang = math.atan2(c_pts[-1][1] - c_pts[-2][1], c_pts[-1][0] - c_pts[-2][0])
                draw_ship_icon(d, c_pts[-1][0], c_pts[-1][1], ang, size=17.0)
            if t >= t_b4_badge:
                bx, by = cam_to_screen_xy(42.0, 12.0, cam_lon, cam_lat, span_lon_deg, plate_meta)
                draw_map_number(ov, bx, by, "+7,600 km", "4,722 mi", fill_primary=YELLOW, f_num=f_num, f_unit=f_unit)

        # Bottom captions (visible from t=0.0s, centered at 71.4% H)
        active_bi = 0
        for bi, bs in enumerate(beat_starts):
            if t >= bs - 0.04:
                active_bi = bi
        t_loc = max(0.0, t - beat_starts[active_bi])
        draw_ggt_captions(ov, line_infos[active_bi]["words"], t_loc, f_cap)

        out_rgb = Image.alpha_composite(pil_im, ov).convert("RGB")
        out_bgr = cv2.cvtColor(np.asarray(out_rgb, dtype=np.uint8), cv2.COLOR_RGB2BGR)
        proc.stdin.write(out_bgr.tobytes())

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise SystemExit(f"ffmpeg mux failed with code {rc}")

    print(f"Rendered MP4: {args.out_mp4} ({total_dur:.2f}s)")


if __name__ == "__main__":
    main()
