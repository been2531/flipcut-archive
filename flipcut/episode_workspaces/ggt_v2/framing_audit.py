"""REF 스틸 대비 우리 프레이밍(영국 화면 높이) 대조 → 비트별 hd 보정치 산출.

REF 스틸에서 붉은 채움(영국) 마스크의 화면 높이와, 같은 시각의 우리 카메라로
투영한 영국 폴리곤 높이를 비교한다. 비율이 1보다 크면 우리 영국이 작게 잡힌
것이므로 hd(화면 세로 각도)를 그만큼 줄여야 한다.
"""
import glob, json, os
import numpy as np
from PIL import Image
import render_v2
import gv2


def red_bbox(path):
    im = np.asarray(Image.open(path).convert("RGB")).astype(int)
    H, W, _ = im.shape
    r, g, b = im[:, :, 0], im[:, :, 1], im[:, :, 2]
    m = (r > 95) & (r - g > 42) & (r - b > 34) & (g < 120) & (b < 120)
    # biggest connected-ish blob: keep the densest columns/rows
    ys, xs = np.nonzero(m)
    if len(ys) < 400:
        return None
    return xs.min(), ys.min(), xs.max(), ys.max(), len(ys)


def uk_bbox(cam):
    pts = []
    for ring in gv2.region_rings("United Kingdom"):
        for lon, lat in ring:
            x, y = cam(lon, lat)
            pts.append((x, y))
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def main():
    story, tl = render_v2.load()
    cam = render_v2.build_camera(story, tl)
    ts = sorted(glob.glob(str(render_v2.ROOT / "ref_stills" / "*.jpg")))
    out = []
    for p in ts:
        tr = float(os.path.basename(p)[1:-4])
        t = render_v2.map_ref_time(story, tl, tr)
        bb = red_bbox(p)
        if bb is None:
            continue
        x0, y0, x1, y1, npx = bb
        ref_h = y1 - y0 + 1
        ref_w = x1 - x0 + 1
        c = cam.at(t)
        ux0, uy0, ux1, uy1 = uk_bbox(c)
        our_h = uy1 - uy0
        beat = None
        for b, tb in zip(story["beats"], tl["beats"]):
            if tb["t0"] - 1e-6 <= t <= tb["t1"] + 1e-6:
                beat = b["id"]
        out.append(dict(ref_t=tr, our_t=round(t, 2), beat=beat, ref_h=ref_h,
                        ref_w=ref_w, our_h=round(our_h, 1),
                        ratio=round((min(uy1, 1920) - max(uy0, 0)) / 1920 / max(1e-6, ref_h / 1280), 3),
                        hd=round(c.hd, 2),
                        ref_cx=round((x0 + x1) / 2 / 720, 3), ref_cy=round((y0 + y1) / 2 / 1280, 3),
                        our_cx=round((ux0 + ux1) / 2 / 1080, 3), our_cy=round((uy0 + uy1) / 2 / 1920, 3)))
    for r in out:
        print(f"{r['ref_t']:6.2f} {str(r['beat']):16s} refH {r['ref_h']:4d} ourH {r['our_h']:6.1f} "
              f"ratio {r['ratio']:.2f}  cx {r['ref_cx']:.2f}/{r['our_cx']:.2f} cy {r['ref_cy']:.2f}/{r['our_cy']:.2f}")
    json.dump([{k: (float(v) if hasattr(v, 'dtype') else v) for k, v in r.items()} for r in out],
              open(render_v2.ROOT / "out" / "framing_audit.json", "w"), indent=1)


if __name__ == "__main__":
    main()
