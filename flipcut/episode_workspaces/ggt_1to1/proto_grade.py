#!/usr/bin/env python3
"""GGT 1:1 판 색감 후보 실험 — 컷1 판을 굽고 후보 그레이딩 3종을 나란히 비교한다."""
import sys, json, math, time
from pathlib import Path
sys.path.insert(0, "/workspace/work/timelapse")
sys.path.insert(0, "/workspace/work/timelapse/scenarios/hybrid_v2")
from PIL import Image, ImageFilter
import numpy as np
import bible3b_video as V
import bible_empires as BE
import render_hybrid as RH

S = V.S


def build_pcam(cut, mult=1.95, pscale=1.36):
    win = cut["camera_mode"]["window"]
    mc = (BE._merc(win["top_lat"]) + BE._merc(win["bottom_lat"])) / 2
    lonc = (win["lon0"] + win["lon1"]) / 2
    xs = (win["lon1"] - win["lon0"]) * pscale
    ys = (BE._merc(win["top_lat"]) - BE._merc(win["bottom_lat"])) * pscale
    return BE.Cam(lonc - xs / 2, lonc + xs / 2, BE._lat(mc + ys / 2),
                  w=int(RH.CW * mult), h=int(RH.CH * mult))


def ggt_grade(raw, lm, sat=1.45, lift=0.82, warm=1.0, sea_k=0.62, clarity=0.45):
    rgb = raw.convert("RGB")
    w, h = rgb.size
    src = np.asarray(rgb, np.uint8)
    lm8 = np.asarray(lm.convert("L"), np.uint8)
    out = np.empty((h, w, 3), np.uint8)
    # sea mean from water pixels (1/8 downsample)
    sm = np.asarray(rgb.resize((w // 8, h // 8), Image.BILINEAR), np.float32) / 255.0
    sl = np.asarray(lm.resize((w // 8, h // 8), Image.BILINEAR), np.float32) / 255.0
    water = sl < 0.4
    smean = sm[water].mean(0) if water.any() else np.array([0.1, 0.15, 0.2], np.float32)
    teal = np.array(RH.SEA_TARGET, np.float32) / 255.0
    for y0 in range(0, h, 384):
        y1 = min(h, y0 + 384)
        b = src[y0:y1].astype(np.float32) / 255.0
        L0 = b[..., 0] * 0.299 + b[..., 1] * 0.587 + b[..., 2] * 0.114
        L = np.power(np.clip(L0, 0, 1), lift)
        blur = np.asarray(Image.fromarray((L * 255).clip(0, 255).astype(np.uint8))
                          .filter(ImageFilter.GaussianBlur(9 * S))).astype(np.float32) / 255
        L = np.clip(L + clarity * (L - blur), 0, 1)
        col = L[..., None] + (b - L0[..., None]) * sat
        lmF = (lm8[y0:y1].astype(np.float32) / 255.0)[..., None]
        lmF = lmF * lmF * (3 - 2 * lmF)
        land = np.clip(col * 1.06 + np.array([0.030, 0.022, 0.004], np.float32) * warm, 0, 1)
        sea = np.clip(teal * 0.94 + (col - smean) * 1.25, 0, 1)
        sea = np.clip(sea * (0.90 + 0.25 * L[..., None]), 0, 1)
        band = land * lmF + sea * (1 - lmF)
        out[y0:y1] = np.clip(band * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(out)


def main():
    doc = json.load(open("/workspace/work/timelapse/scenarios/hybrid_v2/bible_01_hezekiah_sennacherib.json"))
    cut = doc["cuts"][0]
    pcam = build_pcam(cut)
    t = time.time()
    raw = V.z8_crop(pcam)
    lm = BE.land_mask(pcam)
    print("plate", raw.size, f"{time.time()-t:.1f}s")
    raw.resize((raw.width // 4, raw.height // 4)).save("/workspace/work/_ggt1to1/plate_raw.png")
    cands = {
        "A_sat145": dict(sat=1.45, lift=0.82, sea_k=0.62, clarity=0.45),
        "B_sat170": dict(sat=1.70, lift=0.78, sea_k=0.70, clarity=0.50),
        "C_soft": dict(sat=1.30, lift=0.86, sea_k=0.55, clarity=0.35),
    }
    tiles = []
    for k, kw in cands.items():
        t = time.time()
        g = ggt_grade(raw, lm, **kw)
        print(k, f"{time.time()-t:.1f}s")
        g.resize((g.width // 4, g.height // 4)).save(f"/workspace/work/_ggt1to1/plate_{k}.png")
        # frame crop through camera
        cam = BE.Cam(pcam.lon0 + (pcam.x_span - pcam.x_span / 1.0) / 2, pcam.lon1,
                     pcam.top_lat, w=RH.CW, h=RH.CH)
        tiles.append(g.resize((g.width // 3, g.height // 3)))
    # strip of 3 candidates at 1/3
    Wt = sum(t.width for t in tiles)
    s = Image.new("RGB", (Wt, tiles[0].height))
    x = 0
    for t in tiles:
        s.paste(t, (x, 0))
        x += t.width
    s.resize((Wt // 2, s.height // 2)).save("/workspace/work/_ggt1to1/plate_cands.png")
    print("ok")


if __name__ == "__main__":
    main()
