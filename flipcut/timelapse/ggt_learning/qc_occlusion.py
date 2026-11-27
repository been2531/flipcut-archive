#!/usr/bin/env python3
"""QC gate: map-label / flag bboxes must not be covered by other elements.

Prefers a renderer sidecar (*.occlusion.json) when present (exact asset boxes).
Otherwise analyses the MP4 with the same stroked-glyph label extractor as
qc_motion_strip, plus compact high-sat rectangles (flag plates) and
high-frequency non-glyph blobs (ships, pins, explosions) inside each label.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ggt_env as GE  # noqa: E402
import qc_motion_strip as M  # noqa: E402
import label_layout as LL  # noqa: E402

RULES_DEFAULT = Path(__file__).resolve().parent / "rules.yaml"


def _load_rules(path: Path) -> dict:
    return yaml.safe_load(path.read_text())["occlusion_qc"]


def _flag_boxes(bgr: np.ndarray) -> list[tuple[int, int, int, int]]:
    h, w = bgr.shape[:2]
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    # compact saturated plates (planted flags, not muted terrain)
    m = (hsv[:, :, 1] > 80) & (hsv[:, :, 2] > 50) & (hsv[:, :, 2] < 250)
    m[: int(h * 0.08)] = False
    m[int(h * 0.70):] = False
    m = cv2.morphologyEx(m.astype(np.uint8) * 255, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, _, st, _ = cv2.connectedComponentsWithStats(m)
    boxes = []
    for i in range(1, n):
        x, y, bw, bh, area = st[i]
        ar = bw / max(1, bh)
        if area < 80 or area > 0.04 * h * w:
            continue
        if not (1.15 <= ar <= 2.6 and 0.015 * h <= bh <= 0.12 * h):
            continue
        if area / max(1, bw * bh) < 0.45:
            continue
        boxes.append((int(x), int(y), int(x + bw), int(y + bh)))
    return boxes


def _foreign_frac(bgr: np.ndarray, box, glyph_mask: np.ndarray) -> float:
    """Fraction of a label box occupied by non-glyph, non-flat-map content."""
    x0, y0, x1, y1 = [int(v) for v in box]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(bgr.shape[1], x1), min(bgr.shape[0], y1)
    if x1 <= x0 or y1 <= y0:
        return 0.0
    roi = bgr[y0:y1, x0:x1]
    g = glyph_mask[y0:y1, x0:x1] > 0
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    lap = np.abs(cv2.Laplacian(gray, cv2.CV_32F, ksize=3))
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    # "asset" = sharp or unusually saturated, and not a glyph
    asset = ((lap > 18) | (hsv[:, :, 1] > 90)) & (~g)
    # ignore flat terrain (low lap, mid sat)
    return float(asset.mean()) if asset.size else 0.0


def analyze_video(path: Path, interval_s: float = 0.4) -> dict:
    frames = M.sample_frames_interval(path, interval_s=interval_s)
    rows = []
    worst = 0.0
    n_fail_frames = 0
    for t, bgr in frames:
        if bgr.shape[0] != M.ANALYZE_H or bgr.shape[1] != M.ANALYZE_W:
            bgr = cv2.resize(bgr, (M.ANALYZE_W, M.ANALYZE_H), interpolation=cv2.INTER_AREA)
        labels = M.extract_map_label_lines(bgr)
        # glyph mask for foreign-pixel test
        y0, y1 = int(M.ANALYZE_H * 0.14), int(M.ANALYZE_H * 0.64)
        gm = np.zeros(bgr.shape[:2], np.uint8)
        gm[y0:y1] = M._stroked_glyph_mask(bgr[y0:y1], min_h=8, max_h=46, max_w=46)
        flags = _flag_boxes(bgr)
        lab_boxes = [(int(L["bbox"][0]), int(L["bbox"][1]),
                      int(L["bbox"][0] + L["bbox"][2]), int(L["bbox"][1] + L["bbox"][3]))
                     for L in labels]
        frame_worst = 0.0
        recs = []
        for i, box in enumerate(lab_boxes):
            others = [b for j, b in enumerate(lab_boxes) if j != i] + flags
            frac_box = LL.occluded_frac(box, others)
            frac_px = _foreign_frac(bgr, box, gm)
            frac = max(frac_box, frac_px)
            frame_worst = max(frame_worst, frac)
            recs.append(dict(bbox=list(box), occluded_frac=round(frac, 4),
                             from_boxes=round(frac_box, 4), from_pixels=round(frac_px, 4)))
        # a flag covered by a label also counts
        for fb in flags:
            frac = LL.occluded_frac(fb, lab_boxes)
            frame_worst = max(frame_worst, frac)
            recs.append(dict(bbox=list(fb), kind="flag", occluded_frac=round(frac, 4)))
        worst = max(worst, frame_worst)
        if recs:
            rows.append(dict(t_s=round(float(t), 3), worst=round(frame_worst, 4), items=recs))
    return dict(n_frames=len(frames), worst_occluded_frac=round(worst, 4),
                n_labelled_frames=len(rows), frames=rows)


def evaluate(path: Path, rules: dict, sidecar: Path | None = None) -> dict:
    warn_t = float(rules.get("occluded_frac_warn", 0.12))
    fail_t = float(rules.get("occluded_frac_fail", 0.20))
    source = "sidecar"
    if sidecar and sidecar.is_file():
        data = json.loads(sidecar.read_text())
        worst = float(data.get("worst_occluded_frac") or 0.0)
        raw = data
    else:
        source = "video"
        raw = analyze_video(path)
        worst = float(raw["worst_occluded_frac"])
    if worst >= fail_t:
        status = "FAIL"
    elif worst >= warn_t:
        status = "WARN"
    else:
        status = "PASS"
    return dict(
        status=status, source=source, worst_occluded_frac=round(worst, 4),
        occluded_frac_warn=warn_t, occluded_frac_fail=fail_t,
        detail=raw if source == "video" else {"sidecar": str(sidecar), **{k: raw[k] for k in raw if k != "frames"}},
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", type=Path, required=True)
    ap.add_argument("--sidecar", type=Path, default=None)
    ap.add_argument("--rules", type=Path, default=RULES_DEFAULT)
    ap.add_argument("--out-json", type=Path, default=None)
    args = ap.parse_args()
    rules = _load_rules(args.rules)
    sidecar = args.sidecar
    if sidecar is None:
        cand = args.video.with_suffix(".occlusion.json")
        if cand.is_file():
            sidecar = cand
    report = evaluate(args.video, rules, sidecar)
    out = args.out_json or GE.out_dir() / "qc_occlusion_report.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2))
    print(f"Occlusion QC: {report['status']} | worst={report['worst_occluded_frac']} "
          f"(warn {report['occluded_frac_warn']}, fail {report['occluded_frac_fail']}) "
          f"source={report['source']}")
    print("Report:", out)
    return 0 if report["status"] != "FAIL" else 2


if __name__ == "__main__":
    raise SystemExit(main())
