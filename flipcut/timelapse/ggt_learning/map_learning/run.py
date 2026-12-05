"""Run deterministic analysis for reviewed brandmap/rankingmap references."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from .core import analyze_manifest, load_json, report_markdown


def _probe(path: Path) -> dict[str, Any]:
    exe = shutil.which("ffprobe")
    if not exe:
        raise RuntimeError("ffprobe is required to inspect local reference videos")
    p = subprocess.run([exe, "-v", "error", "-show_entries",
                        "format=duration:stream=codec_type,width,height,avg_frame_rate",
                        "-of", "json", str(path)], capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(p.stderr.strip() or f"ffprobe failed for {path}")
    data = json.loads(p.stdout)
    video = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    return {"duration_s": float(data.get("format", {}).get("duration", 0)),
            "width": video.get("width"), "height": video.get("height"),
            "fps": video.get("avg_frame_rate")}


def _contact_sheet(video: Path, dest: Path, duration_s: float, step_s: float = 2.0) -> None:
    try:
        import cv2
        from PIL import Image, ImageDraw
    except ImportError as exc:
        raise RuntimeError("contact sheets require opencv-python-headless and Pillow") from exc
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise RuntimeError(f"cannot open video: {video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 1)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 1)
    samples = []
    t = 0.0
    while t < duration_s:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000.0)
        ok, frame = cap.read()
        if ok:
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            image = Image.fromarray(frame)
            image.thumbnail((180, 320))
            samples.append((t, image.copy()))
        t += step_s
    cap.release()
    if not samples:
        raise RuntimeError(f"no frames sampled from {video} (fps={fps}, size={width}x{height})")
    columns = 5
    cell_w, cell_h = 180, 348
    rows = (len(samples) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * cell_w, rows * cell_h), "#10141b")
    draw = ImageDraw.Draw(sheet)
    for i, (t, image) in enumerate(samples):
        x, y = (i % columns) * cell_w, (i // columns) * cell_h
        sheet.paste(image, (x + (cell_w - image.width) // 2, y))
        draw.text((x + 8, y + 324), f"{t:05.1f}s", fill="#ffffff")
    dest.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(dest, quality=90)


def _check_media(manifest: dict[str, Any], out: Path, contact_step: float | None) -> list[dict[str, Any]]:
    results = []
    for ref in manifest["references"]:
        name = ref.get("video_file")
        if not name:
            continue
        video = Path(name)
        if not video.is_absolute():
            video = (Path.cwd() / video).resolve()
        if not video.is_file():
            raise FileNotFoundError(f"{ref['id']}: local video not found: {video}")
        meta = _probe(video)
        expected = float(ref["duration_s"])
        actual = meta["duration_s"]
        row = {"id": ref["id"], "video_file": str(video), **meta,
               "duration_delta_s": round(actual - expected, 3)}
        if abs(actual - expected) > 0.75:
            raise ValueError(f"{ref['id']}: annotated duration {expected:.3f}s differs from media {actual:.3f}s")
        if contact_step is not None:
            dest = out / "contact_sheets" / f"{ref['id']}.jpg"
            _contact_sheet(video, dest, actual, contact_step)
            row["contact_sheet"] = str(dest)
        results.append(row)
    return results


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manifest", required=True, help="reviewed JSON observations manifest")
    ap.add_argument("--out", required=True, help="output directory; never modifies renderer specs")
    ap.add_argument("--contact-step", type=float, default=None,
                    help="also create contact sheets from local video_file fields at this interval")
    args = ap.parse_args(argv)
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    manifest = load_json(args.manifest)
    result = analyze_manifest(manifest)
    media = _check_media(manifest, out, args.contact_step)
    result["media_checks"] = media
    (out / "analysis.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "report.md").write_text(report_markdown(result), encoding="utf-8")
    print(f"profile={result['profile']} references={result['references_analyzed']} out={out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
