#!/usr/bin/env python3
"""비교 시트용 정지 프레임 — 같은 타임라인의 두 마감(현재 v2 / GGT 1:1)을 같은 시각에서 뽑는다.

    python3 ggt_1to1_stills.py                     # 현재 v2 (기본 마감)
    python3 ggt_1to1_stills.py --ggt-1to1          # GGT 1:1 마감

출력: `/workspace/work/_ggt1to1/<mode>/t_<sec>.png` + `<mode>.json` (프레임별 QC)
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "scenarios" / "hybrid_v2"))

import render_hybrid as RH  # noqa: E402

SCEN = HERE / "scenarios" / "hybrid_v2" / "bible_01_hezekiah_sennacherib.json"
TIMES = (0.2, 1.2, 2.6, 7.5, 16.0)
OUT = Path("/workspace/work/_ggt1to1")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ggt-1to1", action="store_true")
    ap.add_argument("--out-tag", default=None, help="출력 폴더 이름 (기본: v2 / ggt)")
    ap.add_argument("--times", default=",".join(str(t) for t in TIMES))
    args = ap.parse_args(argv)
    RH.GGT_ON = bool(args.ggt_1to1)
    tag = args.out_tag or ("ggt" if RH.GGT_ON else "v2")
    outdir = OUT / tag
    outdir.mkdir(parents=True, exist_ok=True)

    doc = RH.load_and_validate(SCEN)
    RH.apply_map_only(doc)
    work = HERE / "out_hybrid_bible_01"
    tl = RH.build_timeline(doc, work / "tts")
    R = RH.Renderer(doc, tl, work)
    R.post = True
    R.sea_grade = True
    R.grain = True

    rep = dict(mode=tag, times=[], ggt_qc=RH.qc_ggt_1to1(R), plate_stats={})
    for ts in [float(t) for t in args.times.split(",") if t.strip()]:
        cut = next(c for c in doc["cuts"] if R.tlby[c["n"]]["t0"] <= ts
                   < R.tlby[c["n"]]["t0"] + float(c["seconds"]) + 1e-6)
        tlc = R.tlby[cut["n"]]
        t0 = time.time()
        img, qc, scene, p = RH.frame(R, cut, tlc, ts)
        pth = outdir / f"t_{ts:05.2f}.png"
        img.save(pth)
        luma = RH._sea_land_stats(img.convert("RGB"))
        rep["times"].append(dict(t=ts, cut=cut["n"], local=round(ts - tlc["t0"], 2),
                                 file=str(pth), bad=qc.get("bad", []),
                                 below=qc.get("below", []), sub=[round(v, 1) for v in qc.get("sub", [])],
                                 bottom_delta=qc.get("bottom_delta", 0),
                                 frame=luma, secs=round(time.time() - t0, 1)))
        print(f"  {tag} t={ts:5.2f} cut{cut['n']} bad={qc.get('bad')} "
              f"sea={luma.get('sea_hex')} sep={luma.get('sep')} {time.time() - t0:.1f}s")
    rep["plate_stats"] = {str(k): v for k, v in getattr(R, "plate_stats", {}).items()}
    (outdir / f"{tag}.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1),
                                        encoding="utf-8")
    print(f"[{tag}] → {outdir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
