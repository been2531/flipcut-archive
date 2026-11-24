#!/usr/bin/env python3
"""`render_hybrid` 엔진 하나로 지정 시각의 프레임만 뽑는 도구 (MP4 인코드 없음).

    python3 still_frames.py --engine render_hybrid --map-only --out tmp/v3 \
        --shots 2:2.30 3:3.00 6:3.20 7:2.60

shots 는 `컷번호:컷로컬초` 목록. 각 샷은
  <out>/cut02_t2.30.png   … 1080×1920 프레임
  <out>/frames.json       … 샷별 QC(교차/하단/자막 사각형/스크림 유무 실측)
를 남긴다. 비교 시트가 v2 스냅샷과 v3 를 **같은 시각**으로 나란히 놓기 위한 도구.
"""
from __future__ import annotations

import argparse
import importlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "scenarios"))
sys.path.insert(0, str(HERE / "scenarios" / "hybrid_v2"))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", default="render_hybrid")
    ap.add_argument("--scenario", default=str(HERE / "scenarios/hybrid_v2/bible_01_hezekiah_sennacherib.json"))
    ap.add_argument("--map-only", action="store_true")
    ap.add_argument("--out", required=True)
    ap.add_argument("--shots", nargs="+", required=True)
    ap.add_argument("--work", default=None)
    args = ap.parse_args(argv)

    M = importlib.import_module(args.engine)
    doc = M.load_and_validate(Path(args.scenario))
    if args.map_only:
        M.apply_map_only(doc)
    work = Path(args.work) if args.work else HERE / "out_hybrid_map"
    tl = M.build_timeline(doc, work / "tts")
    R = M.Renderer(doc, tl, work)
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    recs = []
    for shot in args.shots:
        cn, cl = shot.split(":")
        cn, cl = int(cn), float(cl)
        cut = next(c for c in doc["cuts"] if c["n"] == cn)
        tlc = R.tlby[cn]
        t = tlc["t0"] + cl
        img, qc, scene, p = M.frame(R, cut, tlc, t)
        name = f"cut{cn:02d}_t{cl:.2f}.png"
        img.save(outdir / name)
        # --- 실측: 자막 밴드에서 '박스(어두운 판)' 가 남아 있는지
        sub = R.subs[cn]
        band = (0, 1300, M.W, 1540)          # 모듈 판과 무관한 고정 측정 밴드 (1080 그리드)
        # 두 이미지를 1080×1920 으로 내려 **같은 좌표계**에서 비교한다 (캔버스는 1620×2880)
        a1080 = img.convert("RGB").resize((M.W, M.H), Image.LANCZOS)
        b1080 = scene.convert("RGB").resize((M.W, M.H), Image.LANCZOS)
        a = np.asarray(a1080.crop(band), np.int16)
        b = np.asarray(b1080.crop(band), np.int16)
        dm = (a - b).max(axis=2)
        darken = int((dm < -24).sum())                     # 장면보다 어두워진 픽셀 = 판/스트로크
        dark60 = int((dm < -60).sum())                     # 진하게 덮은 픽셀 = 판(알약) 본체
        brighten = int((dm > 40).sum())                    # 밝아진 픽셀 = 글자 잉크
        band_px = int(dm.size)
        rec = dict(shot=shot, cut=cn, local=cl, t=round(t, 3), p=round(p, 3),
                   sub_rect=[round(v, 1) for v in qc["sub"]],
                   sub_top=round(sub.top, 1), sub_size=round(sub.size, 1),
                   sub_chunk_words=sub.max_words, sub_chunks=sub.n_chunks,
                   bad=qc["bad"], bottom_delta=qc["bottom_delta"],
                   band_darken_px=darken, band_dark60_px=dark60, band_px=band_px,
                   band_ink_px=brighten,
                   rects=qc["rects"], below=qc["below"])
        recs.append(rec)
        print(f"  {name}  p={p:.2f}  bad={qc['bad']}  bottom={qc['bottom_delta']}  "
              f"darken={darken}  ink={brighten}")
    (outdir / "frames.json").write_text(json.dumps(recs, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
