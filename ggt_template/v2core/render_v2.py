"""Render driver for the v2 UK replication test: stills, comparison sheet, mp4."""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import comp
import episode
import gv2
from gv2 import H, W, build_camera

from modules.narrate import _sfx_bank, audio_report, loudness_to, mux, write_mix  # noqa: E402

ROOT = Path(__file__).resolve().parent
OUT = episode.out_dir()          # GGT_EP decides the episode folder
FPS = 30
FFMPEG = episode.ffmpeg()
os.environ["PATH"] = str(ROOT / "bin") + os.pathsep + os.environ.get("PATH", "")


def load():
    return episode.load()


NAMES = ["photo", "sea", "land", "pastel", "flash", "vignette", "caption"]


def frame(story, tl, cam_obj, t):
    comp.set_grade(story)
    cap = story.get("caption") or {}
    if cap.get("y"):
        gv2.CAPTION_Y = float(cap["y"]) * gv2.H
    if cap.get("fs"):
        gv2.CAPTION_FS = int(cap["fs"])
    comp.ensure_plan(story, tl, cam_obj)
    cam = cam_obj.at(t)
    # plate state comes from the beat that owns t (a take ends where the next
    # one starts, so the inter-beat gap keeps the previous plate)
    state = "sat"
    fills = []
    prev_state, prev_fills, own_t0 = None, [], 0.0
    beats = list(zip(story["beats"], tl["beats"]))
    for i, (b, tb) in enumerate(beats):
        end = beats[i + 1][1]["t0"] if i + 1 < len(beats) else tb["t1"] + 2.0
        if tb["t0"] - 1e-6 <= t <= end:
            pl = b.get("plate") or {}
            state = pl.get("state", "sat")
            own_t0 = tb["t0"]
            if i > 0:
                ppl = beats[i - 1][0].get("plate") or {}
                prev_state = ppl.get("state", "sat")
                ptb = beats[i - 1][1]
                prev_fills = [dict(f, a=ptb["t0"] + float(f.get("a", 0)),
                                   b=ptb["t0"] + float(f.get("b", 1e6)))
                              for f in (ppl.get("fills") or [])]
            break
    # Fills are not owned by one beat: the green Darién flood (6.4 s) and the red
    # danger zone (9.7 s) are authored to run across a line boundary, and the
    # per-beat list dropped them the moment the next beat started — the blue
    # North America fill vanished on a single frame at 5.12 s (mean |delta|
    # 2.6 -> 10.8 -> 1.8, the loudest pop in the 15 s). Every beat's fill is now
    # collected on its own absolute window, and `frame_plate` fades it out over
    # the last 0.18 s of that window.
    fills = fills_at(story, tl, t)
    import globe
    cam = globe.resolve(story, tl, cam, t)
    # Occlusion runs before the plate so a reframe (the subject was sitting in
    # the caption band) is the camera the plate is cropped with.
    # earliest start of each `persist` id (linework), before items are collected
    import linework
    linework.bind_persist(story, tl)
    import occlusion
    items = comp.collect(story, tl, cam, t)
    comp.layout(items, cam, t)
    # a globe (Ortho) beat is framed by globe.resolve; occlusion may move
    # text and the caption there but does not reframe the camera
    # `cam_lock` (a fixed-camera episode: cuts only, no move inside a beat) turns
    # the occlusion reframe off — a reframe would be a zoom pulse the format
    # forbids. Only the type steps aside.
    allow_reframe = getattr(cam, "proj", None) != "globe" and not story.get("cam_lock")
    cam2, cap_y, again = occlusion.apply(items, cam, story, tl, t, allow_reframe=allow_reframe)
    if again:
        cam = cam2
        items = comp.collect(story, tl, cam, t)
        comp.layout(items, cam, t)
        cam, cap_y, _again = occlusion.apply(items, cam, story, tl, t, allow_reframe=False)
    fr, layers = comp.frame_plate(cam, state, fills, t)
    # A whole-frame change of the plate (the pastel wash at 77.9 s, the red
    # take at 63.3 s) used to land on a single frame — the loudest snap in the
    # cut. It now dissolves over 0.40 s. The inverse plate (14.75 s) is a
    # deliberate card, so it keeps its cut.
    if prev_state and prev_state != state and "inverse" not in (state, prev_state) \
            and t < own_t0 + 0.40:
        u = max(0.0, (t - own_t0) / 0.40)
        old, _ = comp.frame_plate(cam, prev_state, prev_fills, t)
        fr = Image.blend(old.convert("RGB"), fr.convert("RGB"), u).convert("RGBA")
        layers = layers + ["plate:blend"]
    # CUTOUT & STRAIGHTEN: a beat may peel lines it measured off the plate and
    # lay them out on a board. It paints on the plate and under the map's own
    # type, and its lettering joins the frame's overlap audit below.
    board, board_t = cutout_at(story, tl, t)
    cut_boxes = []
    if board is not None:
        board.draw(fr, board_t)
        cut_boxes = list(board.boxes(board_t))
        layers.append("cutout")
    n, text_boxes = comp.draw_overlays(items, fr, cam, t)
    layers = layers + ["overlay"] * n
    fr, caption_box = _caption(fr, tl, t, y=cap_y, story=story, cam_obj=cam_obj)
    if caption_box:
        layers.append("caption")
    LAST_BOXES.clear()
    LAST_BOX_NAMES.clear()
    LAST_BOX_NAMES.extend([nm for nm, _bx in cut_boxes] + ["ov"] * len(text_boxes)
                          + (["caption"] if caption_box else []))
    LAST_BOXES.extend([bx for _nm, bx in cut_boxes] + text_boxes
                      + ([caption_box] if caption_box else []))
    return fr.convert("RGB"), len(layers)


_CUTOUT_BOARDS: dict = {}


def cutout_board(story, beat):
    """The board a beat declares, built once per render (the peel is pure math)."""
    import cutout_straighten
    key = (id(story), beat.get("id"))
    b = _CUTOUT_BOARDS.get(key)
    if b is None:
        b = cutout_straighten.board_for_beat(story, beat, cam_factory=gv2.Cam)
        _CUTOUT_BOARDS[key] = b
    return b


def cutout_at(story, tl, t):
    """(board, local t) of the cutout beat that owns t — else (None, None)."""
    for b, tb in zip(story["beats"], tl["beats"]):
        if not b.get("cutout"):
            continue
        if tb["t0"] - 1e-6 <= t <= tb["t1"] + 1e-6:
            return cutout_board(story, b), t - tb["t0"]
    return None, None


def fills_at(story, tl, t):
    """Every region fill live at t, on its own absolute window (see frame)."""
    fills = []
    for b, tb in zip(story["beats"], tl["beats"]):
        for f in ((b.get("plate") or {}).get("fills") or []):
            f0 = tb["t0"] + float(f.get("a", 0))
            f1 = tb["t0"] + float(f.get("b", (tb["t1"] - tb["t0"]) + 0.6)) \
                if f.get("b") is not None else tb["t0"] + (tb["t1"] - tb["t0"]) + 0.6
            if f0 - 1e-6 <= t <= f1:
                if not any(g.get("region") == f.get("region") and abs(g["a"] - f0) < 1e-6
                           for g in fills):
                    fills.append(dict(f, a=f0, b=f1))
    return fills


def story_hash(story):
    """Compiled story + engine code: a render's layer counts only stand for
    this exact pair (QC used a stale render's counts after a code change)."""
    import hashlib
    h = hashlib.sha1(json.dumps(story, sort_keys=True, ensure_ascii=False).encode())
    for p in sorted(ROOT.glob("*.py")):
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


LAST_NAMES: list = []
LAST_BOXES: list = []
LAST_BOX_NAMES: list = []


def _caption(fr, tl, t, y=None, story=None, cam_obj=None):
    """Caption + its box, so the frame's text boxes can be QC'd for overlap."""
    n, box = comp.draw_caption(fr, tl, t, y=y, story=story, cam_obj=cam_obj)
    return fr, box


def map_ref_time(story, tl, tr):
    """Map a reference timestamp onto our (audio-derived) timeline beat by beat.

    `story["time_aligned"]` means the episode's beats were re-timed onto the
    reference's own word timestamps (Darien Gap, 2026-11-17), so a reference
    still's timestamp *is* our timestamp — the proportional remap below would add
    the residual beat offset (up to 1.1 s at 13.6 s) and compare two different
    moments.

    Otherwise: inside a beat, proportional. Between two beats (the reference gaps
    at 12.4-13.0 s, 19.3-19.9 s, ...): proportional across our own inter-beat
    gap, so a still taken in the reference's silence lands in ours, not off the
    end.
    """
    if story.get("time_aligned") or not all(b.get("t_hint") for b in story["beats"]):
        # no reference beat times (our own story, e.g. hormuz_bypass): the
        # reference clock *is* ours — nothing to remap (was KeyError 't_hint')
        return max(0.0, min(float(tr), tl["total"] - 0.05))
    pairs = list(zip(story["beats"], tl["beats"]))
    for b, tb in pairs:
        a, z = b["t_hint"]
        if a <= tr <= z:
            f = (tr - a) / max(1e-6, z - a)
            return tb["t0"] + f * (tb["t1"] - tb["t0"])
    for (b0, t0_), (b1, t1_) in zip(pairs, pairs[1:]):
        if b0["t_hint"][1] < tr < b1["t_hint"][0]:
            # Land inside the reference's silence on the *next* beat's opening
            # frame: a still taken there is showing that beat, not a blank.
            return t1_["t0"] + 0.15
    if tr < pairs[0][0]["t_hint"][0]:
        return 0.0
    return tl["total"]


def render_still(t, path=None):
    story, tl = load()
    cam = build_camera(story, tl)
    fr, layers = frame(story, tl, cam, t)
    if path:
        fr.save(path)
    return fr, layers


def render_mp4(t0, t1, voice, out_path, sr_audio=None):
    story, tl = load()
    cam = build_camera(story, tl)
    n = int(round((t1 - t0) * FPS))
    seg = episode.seg_dir()
    for f in seg.glob("f_*.png"):
        f.unlink()
    layer_counts = []
    overlap = []
    for i in range(n):
        t = t0 + i / FPS
        fr, layers = frame(story, tl, cam, t)
        layer_counts.append(layers)
        worst = 0.0
        for a in range(len(LAST_BOXES)):
            for b in range(a + 1, len(LAST_BOXES)):
                worst = max(worst, _ov(LAST_BOXES[a], LAST_BOXES[b]))
        overlap.append(round(worst, 3))
        fr.save(seg / f"f_{i:05d}.png", compress_level=1)
        if i % 60 == 0:
            print("frame", i, "/", n, flush=True)
    (OUT / "layer_counts_15s.json").write_text(json.dumps(layer_counts))
    (OUT / "text_overlap_15s.json").write_text(json.dumps(overlap))
    subprocess.run([FFMPEG, "-y", "-v", "error", "-framerate", str(FPS),
                    "-i", str(seg / "f_%05d.png"),
                    "-ss", f"{t0:.3f}", "-t", f"{t1 - t0:.3f}", "-i", str(voice),
                    "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                    "-pix_fmt", "yuv420p", "-r", str(FPS),
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                    "-shortest", "-movflags", "+faststart", str(out_path)], check=True)
    return out_path, layer_counts


def render_pipe(t0, t1, out_path, audio=None, fps=FPS, qc_path=None, crf=18):
    """Stream frames straight into x264 (no PNG round-trip) and keep the QC.

    The PNG path above is the reference driver's; a fixed-camera episode is
    1,900 frames of one plate, and writing each of them to disk costs more than
    drawing it. Boxes and text overlap are recorded per frame exactly as
    `render_mp4` records them, so the strip review reads the same numbers.
    """
    story, tl = load()
    cam_obj = build_camera(story, tl)
    n = int(round((t1 - t0) * fps))
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{comp.W}x{comp.H}", "-r", str(fps), "-i", "-", "-an",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf),
           "-pix_fmt", "yuv420p", "-g", "60", str(out_path)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    rows = []
    for i in range(n):
        t = t0 + i / fps
        fr, layers = frame(story, tl, cam_obj, t)
        p.stdin.write(fr.tobytes())
        boxes = list(LAST_BOXES)
        worst, pair = 0.0, None
        for a in range(len(boxes)):
            for b in range(a + 1, len(boxes)):
                o = _ov(boxes[a], boxes[b])
                if o > worst:
                    worst, pair = o, (a, b)
        rows.append({"f": i, "t": round(t, 3), "layers": layers,
                     "worst": round(worst, 4), "pair": pair, "n_text": len(boxes)})
        if i % 60 == 0:
            print("frame", i, "/", n, flush=True)
    p.stdin.close()
    p.wait()
    if qc_path:
        Path(qc_path).write_text(json.dumps(rows))
    if audio:
        muxed = Path(str(out_path).replace(".mp4", "_with_audio.mp4"))
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(out_path),
                        "-i", str(audio), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                        "-ar", "48000", "-ac", "2", "-shortest", "-movflags", "+faststart",
                        str(muxed)], check=True)
        return muxed, rows
    return Path(out_path), rows


def _ov(a, b):
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    ix = max(0.0, min(ax1, bx1) - max(ax0, bx0))
    iy = max(0.0, min(ay1, by1) - max(ay0, by0))
    if ix <= 0 or iy <= 0:
        return 0.0
    inter = ix * iy
    aa = max(1.0, (ax1 - ax0) * (ay1 - ay0))
    bb = max(1.0, (bx1 - bx0) * (by1 - by0))
    return inter / min(aa, bb)


def make_mix(tl, out_wav):
    """Voice + event-driven SFX (audio: sfx.py), no bed, normalised to -14 LUFS."""
    import soundfile as sf
    import sfx as sfx_mod
    story = episode.load()[0]
    cam = build_camera(story, tl)
    x, sr = sf.read(tl["voice"])
    if x.ndim > 1:
        x = x.mean(1)
    x = np.asarray(x, np.float32)
    buf, evs = sfx_mod.track(story, tl, cam, len(x), voice=x)
    mix = x + buf
    mix, info = loudness_to(mix, -14.0)
    write_mix(mix, Path(out_wav))
    rep = audio_report(mix, x, words=tl["words"])
    rep.update({"lufs": info, "sfx_events": len(evs), "bed": None,
                "sfx": sfx_mod.report(evs, tl["total"])})
    (OUT / "mix_report.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, ensure_ascii=False))
    return Path(out_wav), rep


def t0_ok(t, tl):
    return 0.0 <= t <= tl["total"]


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "still"
    if cmd == "still":
        t = float(sys.argv[2]) if len(sys.argv) > 2 else 1.2
        p = sys.argv[3] if len(sys.argv) > 3 else str(OUT / f"still_{t:05.2f}.png")
        import time
        s = time.time()
        fr, layers = render_still(t, p)
        print("rendered", p, "layers", layers, "in", round(time.time() - s, 2), "s")
    elif cmd == "mix":
        story, tl = load()
        make_mix(tl, OUT / "mix_83s.wav")
    elif cmd == "mp4":
        a, b = float(sys.argv[2]), float(sys.argv[3])
        p = sys.argv[4] if len(sys.argv) > 4 else str(OUT / "v2_15s_test.mp4")
        print(render_mp4(a, b, OUT / "mix_83s.wav", p))
    elif cmd == "pipe":
        a, b = float(sys.argv[2]), float(sys.argv[3])
        p = sys.argv[4] if len(sys.argv) > 4 else str(OUT / "segment.mp4")
        audio = sys.argv[5] if len(sys.argv) > 5 else None
        qc = sys.argv[6] if len(sys.argv) > 6 else str(OUT / f"pipe_{int(a * 30):05d}.json")
        out, rows = render_pipe(a, b, p, audio=audio, qc_path=qc)
        print("->", out, "frames", len(rows), "worst overlap",
              max((r["worst"] for r in rows), default=0.0))
