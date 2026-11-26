#!/usr/bin/env python3
"""Generate / verify linework_policy.json (the thin-line width policy used by linework.py).

The GGT learning inventory lists one still-open measurement:
  "1080p 라벨 stroke px / 박스 패딩 ±1px 정밀도 — ggt_precision is 720p only (~2px border);
   18 MP4s gave connected-component approximations, so 1080p OCR+bounding measurement is
   still needed."

Until that exists, the policy is derived from the measurements we do have and states its
provenance honestly (`measured_1080p: false`). When reference MP4s are available
(`FLIPCUT_GGT_REF_DIR` / `--mp4-dir`), the same script measures real 1080p frames and
rewrites the policy with `measured_1080p: true`, n and percentiles - then `--check` gates
reproducibility from the committed snapshot, exactly like check_presets.py does for presets.

Usage
  python3 measure_linework.py                      # regenerate from committed derivation
  python3 measure_linework.py --check              # exit 1 if the committed file drifted
  python3 measure_linework.py --mp4-dir <dir>      # measure 1080p reference frames
  python3 measure_linework.py --self-test          # synthetic widths: known 2/3/6 px lines
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE / "linework_policy.json"

# ggt_precision 720p audit: country border ~2px at 720p -> 3.0px on the 1080 grid.
BORDER_PX_1080 = 3.0
# A measurement/dimension line is one stroke class thinner than a country border: the
# measured class is 2.7-3.4px total, the dimension line sits at 4.2px total (2.2px core
# plus a 1.0px dark casing per side) so ticks and core stay legible over terrain without
# becoming a marker bar (the 10px casing this replaces).
MEASURE_CORE_PX = 2.2
MEASURE_CASING_PX = 1.0


def build_policy(measured: dict | None = None) -> dict:
    src = measured or {}
    core = float(src.get("measurement_core_px") or MEASURE_CORE_PX)
    casing = float(src.get("measurement_casing_px") or MEASURE_CASING_PX)
    total = round(core + 2 * casing, 2)
    return {
        "schema": "flipcut.linework_policy/1.0",
        "canvas": [1080, 1920],
        "measurement_line": {
            "core_px": round(core, 2), "casing_px": round(casing, 2),
            "tick_px": 9.0, "tick_stroke_px": 2.0, "total_px": total,
            "qc_bounds_px": [round(max(1.0, total - 2.0), 2), round(total + 2.0, 2)],
        },
        # route lines keep the staged widths (Grok v7): 6px core inside a 12px casing.
        "route_line": {"core_px": 6.0, "casing_px": 12.0},
        "border_stroke": {
            "core_px": 1.15, "casing_px": 2.4, "target_px": BORDER_PX_1080,
            "qc_bounds_px": [0.8, 4.5],
            "source": "ggt_precision 720p (~2px) x 1080/720 -> 3.0px; multi_plate.BORDER_PX_BOUNDS_1080",
        },
        "provenance": {
            "measured_1080p": bool(src.get("measured_1080p", False)),
            "n_frames": int(src.get("n_frames", 0)),
            "median_stroke_px": src.get("median_stroke_px"),
            "p10_stroke_px": src.get("p10_stroke_px"),
            "p90_stroke_px": src.get("p90_stroke_px"),
            "derivation": src.get("derivation") or (
                "border class 3.0px @1080 from the 720p precision audit; dimension line set one "
                "class thinner (2.2px core / 4.2px total). Run with --mp4-dir to replace this "
                "with a direct 1080p measurement."
            ),
        },
    }


def measure_from_mp4s(mp4_dir: Path, max_videos: int = 8, frames_per_video: int = 6) -> dict:
    """Measure thin stroke widths on real 1080p reference frames."""
    import cv2

    sys.path.insert(0, str(HERE))
    import ggt_env as GE
    import linework as LW

    vals: list[float] = []
    used = 0
    for mp4 in sorted(Path(mp4_dir).rglob("*.mp4")):
        if used >= max_videos:
            break
        try:
            dur = float(subprocess.check_output(
                [GE.ffprobe(), "-v", "error", "-show_entries", "format=duration",
                 "-of", "default=nw=1:nk=1", str(mp4)], text=True).strip() or 0)
        except Exception:
            continue
        if dur < 5:
            continue
        used += 1
        for k in range(frames_per_video):
            t = dur * (0.12 + 0.76 * k / max(1, frames_per_video - 1))
            raw = subprocess.run(
                [GE.ffmpeg(), "-v", "error", "-ss", f"{t:.3f}", "-i", str(mp4), "-frames:v", "1",
                 "-vf", "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2",
                 "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, timeout=40).stdout
            if len(raw) < 1080 * 1920 * 3:
                continue
            frame = np.frombuffer(raw[:1080 * 1920 * 3], np.uint8).reshape(1920, 1080, 3)
            band = frame[int(1920 * 0.12):int(1920 * 0.66)]
            from PIL import Image
            st = LW.stroke_width_px(Image.fromarray(band))
            if st.get("median_px"):
                vals.append(float(st["median_px"]))
    if not vals:
        return {}
    vals.sort()
    med = float(np.median(vals))
    return {
        "measured_1080p": True, "n_frames": len(vals),
        "median_stroke_px": round(med, 2),
        "p10_stroke_px": round(float(np.percentile(vals, 10)), 2),
        "p90_stroke_px": round(float(np.percentile(vals, 90)), 2),
        "measurement_core_px": round(max(1.4, min(3.2, med * 0.75)), 2),
        "measurement_casing_px": round(max(0.6, min(1.6, med * 0.33)), 2),
        "derivation": f"measured on {len(vals)} frames from {used} reference MP4s (1080 grid)",
    }


def self_test() -> dict:
    """Draw lines of known width and confirm stroke_width_px recovers them (±0.8px)."""
    from PIL import Image, ImageDraw

    import linework as LW
    rows = []
    ok = True
    for w in (2, 3, 6):
        im = Image.new("RGB", (600, 200), (120, 130, 120))
        d = ImageDraw.Draw(im)
        d.line([(40, 100), (560, 100)], fill=(20, 24, 28), width=w)
        st = LW.stroke_width_px(im)
        got = st.get("median_px") or 0.0
        good = abs(got - w) <= 0.8
        ok = ok and good
        rows.append({"drawn_px": w, "measured_px": got, "ok": good})
    return {"ok": ok, "rows": rows}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--mp4-dir", type=Path, default=None)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        r = self_test()
        print(json.dumps(r, indent=1))
        return 0 if r["ok"] else 1

    measured = measure_from_mp4s(args.mp4_dir) if args.mp4_dir else None
    doc = build_policy(measured)
    txt = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if not args.out.is_file():
            print(f"missing {args.out.name}")
            return 1
        a = args.out.read_text(encoding="utf-8")
        if a == txt:
            print(f"OK: {args.out.name} regenerates byte-exact ({len(a)} bytes)")
            return 0
        import difflib
        diff = difflib.unified_diff(a.splitlines(), txt.splitlines(), "committed", "regenerated", lineterm="", n=1)
        print("DRIFT:\n" + "\n".join(list(diff)[:30]))
        return 1
    args.out.write_text(txt, encoding="utf-8")
    print(f"wrote {args.out} (measured_1080p={doc['provenance']['measured_1080p']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
