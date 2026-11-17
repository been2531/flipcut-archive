#!/usr/bin/env python3
"""Commercial-OK-only runner around maps3/mosaic_hr.build_hr (2026-11-03).
Fixes found when running PR #1 on the box, without touching merged files:
  * s2y16 URL in fetch2 404s (EOX dropped the 's2cloudless-2016_3857' id); the 2016 CC BY 4.0 layer is 's2cloudless_3857'.
  * build_hr falls back to s2y20/s2 (CC BY-NC-SA / unverified) -> NC keys removed from fetch2.URL so they can never be fetched.
  * USGS is US-only: skip USGS requests for non-US mosaics (fallback goes straight to s2y16 at z<=14).
  * bounds are inset by 1% of a tile so the tile grid matches the original (no extra row/col).
Usage: regen_commercial_runner.py NAMES_FILE [--out-suffix SUFFIX] [--min-free-gb 10]"""
import sys, os, json, math, time, shutil, argparse
ROOT = "/workspace/next6/eng_test"; M3 = f"{ROOT}/maps3"
sys.path.insert(0, M3)
os.chdir(M3)
import fetch2, mosaic_hr
fetch2.URL["s2y16"] = ("https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg", "jpg")
for k in ("s2", "s2y17", "s2y20", "esri"):
    fetch2.URL.pop(k, None)
ALLOWED = {"usgs", "s2y16", "gsi", "pdok"}
_MS = json.load(open(f"{ROOT}/geo_template/assets/MAP_SOURCES.json"))["sources"]
def _in_bbox(sid, cx, cy):
    b = _MS.get(sid, {}).get("applies_bbox")
    return bool(b) and b[0] < cx < b[2] and b[1] < cy < b[3]
_raw_job = fetch2.job
NEG = set()
def _orig_job(a):
    """fetch2.job with an in-run negative cache: a tile that already failed is not requested again."""
    if a in NEG: return 1
    rc = _raw_job(a)
    if rc: NEG.add(a)
    return rc
STATE = {"us": True}
import numpy as np, concurrent.futures as cf
from PIL import Image
from scipy import ndimage as nd
def _s2_patch(z, x, y):
    """256px s2y16 patch covering usgs tile (z,x,y), from z<=14 parent (Lanczos up)."""
    zp = min(z, 14); sc = 2 ** (z - zp); xp, yp = x // sc, y // sc
    _orig_job(("s2y16", zp, xp, yp)); pp = f"tiles/s2y16/{zp}/{xp}_{yp}.jpg"
    if not (os.path.exists(pp) and os.path.getsize(pp) > 300): return None
    im = Image.open(pp).convert("RGB"); w = 256 // sc; rx, ry = (x % sc) * w, (y % sc) * w
    return np.asarray(im.crop((rx, ry, rx + w, ry + w)).resize((256, 256), Image.LANCZOS))
def job(a):
    src, z, x, y = a
    if src not in ALLOWED or (src in ("gsi", "pdok") and src not in STATE.get("regional", ())):
        raise RuntimeError(f"blocked source {src} (non-commercial or outside its coverage)")
    if src == "usgs" and not STATE["us"]:
        return 1
    p = f"tiles/{src}/{z}/{x}_{y}.jpg"
    fresh = not (os.path.exists(p) and os.path.getsize(p) > 300)
    rc = _orig_job(a)
    if src in ("usgs", "gsi", "pdok") and not (os.path.exists(p) and os.path.getsize(p) > 300):
        zp = min(z, 14); sc = 2 ** (z - zp)
        _orig_job(("s2y16", zp, x // sc, y // sc))   # warm the fallback cache inside the parallel pool
        return rc
    if src == "usgs" and fresh and os.path.exists(p) and os.path.getsize(p) > 300:
        try:
            t = np.asarray(Image.open(p).convert("RGB"))
            blk = nd.binary_opening(t.max(-1) < 8, iterations=2)
            blk = nd.binary_dilation(blk, iterations=2)
            if blk.mean() > 0.002:
                s2 = _s2_patch(z, x, y)
                if s2 is None:
                    if blk.mean() > 0.95: os.remove(p); return 1
                else:
                    m = nd.gaussian_filter(blk.astype(np.float32), 1.5)[..., None]
                    Image.fromarray((t * (1 - m) + s2 * m).astype(np.uint8)).save(p, quality=95)
                    STATE["filled"] += 1
        except Exception as e:
            print("  warn usgs fill", p, e, flush=True)
    return rc
fetch2.job = job
STATE["filled"] = 0
def prefetch_s2(lon0, lat0, lon1, lat1, zf, z=None):
    T = mosaic_hr.tx; Y = mosaic_hr.ty
    while z is not None and zf > z and (T(lon1, zf) - T(lon0, zf) + 1) * (Y(lat0, zf) - Y(lat1, zf) + 1) > 576:
        zf -= 1   # same 576-tile cap as build_hr
    zp = min(zf, 14)
    X0, X1 = mosaic_hr.tx(lon0, zp), mosaic_hr.tx(lon1, zp); Y0, Y1 = mosaic_hr.ty(lat1, zp), mosaic_hr.ty(lat0, zp)
    J = [("s2y16", zp, x, y) for x in range(X0, X1 + 1) for y in range(Y0, Y1 + 1)]
    with cf.ThreadPoolExecutor(4) as ex: list(ex.map(_orig_job, J))
    return len(J)

def is_us(cx, cy):
    return (-125 < cx < -66 and 24 < cy < 50) or (-170 < cx < -129 and 51 < cy < 72) or (-161 < cx < -154 and 18 < cy < 23.5) or (-67.5 < cx < -64.5 and 17.5 < cy < 18.6)

def lat(y): return math.degrees(2 * math.atan(math.exp(y)) - math.pi / 2)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("names", nargs="?", default=None)
    ap.add_argument("--extent", nargs=6, action="append", metavar=("NAME", "Z", "LON0", "LAT0", "LON1", "LAT1"),
                    help="build a NEW mosaic from explicit bounds (repeatable); commercial-OK sources only")
    ap.add_argument("--force-src", choices=["s2y16"], default=None, help="extents only: single-source mosaic (uniform look)"); ap.add_argument("--out-suffix", default=""); ap.add_argument("--min-free-gb", type=float, default=10)
    a = ap.parse_args()
    if a.extent:
        return build_extents(a)
    names = [l.strip() for l in open(a.names) if l.strip()]
    ok = fail = 0
    for i, n in enumerate(names, 1):
        free = shutil.disk_usage(M3).free / 1e9
        if free < a.min_free_gb:
            print(f"STOP disk free {free:.1f} GB < {a.min_free_gb}", flush=True); break
        t = time.time()
        try:
            m = json.load(open(f"{n}.json"))
            if not a.out_suffix and m.get("commercial_ok") and os.path.exists(f"{n}.jpg") and os.path.getsize(f"{n}.jpg") > 5000:
                ok += 1; print(f"SKIP [{i}/{len(names)}] {n} already regenerated", flush=True); continue
            if "x0" not in m: raise ValueError("not a mosaic metadata file (no x0)")
            z = int(m["z"]); zf = min(18, z + 1)
            d = 2 * math.pi / 2 ** zf * 0.01
            x0, x1, yt, yb = m["x0"] + d, m["x1"] - d, m["ytop"] - d, m["ybot"] + d
            lon0, lon1, lat0, lat1 = math.degrees(x0), math.degrees(x1), lat(yb), lat(yt)
            out = n + a.out_suffix
            STATE["filled"] = 0
            # (2026-11-03 regression fix) bulk path uses the same commercial-OK stack as --extent: GSI (Japan) / PDOK (NL) first where they apply
            stack, src_tag = pick_src((lon0 + lon1) / 2, (lat0 + lat1) / 2)
            if not STATE["us"]: prefetch_s2(lon0, lat0, lon1, lat1, zf, z)
            meta = mosaic_hr.build_hr(z, out, lon0, lat0, lon1, lat1, src=stack)  # first source repeated = fallback crops for z17/18
            meta["src"] = src_tag if STATE.get("regional") else "usgs+s2y16"
            _reg = {"gsi": "gsi=GSI seamlessphoto (GSI Content Terms, commercial OK; credit '地理院タイル（全国最新写真（シームレス））を加工して作成 / Source: GSI Tiles')", "pdok": "pdok=PDOK Luchtfoto RGB (CC BY 4.0; credit 'Luchtfoto: Beeldmateriaal Nederland (beeldmateriaal.nl) via PDOK, CC BY 4.0')"}
            meta["src_detail"] = "".join(_reg[r] + "; " for r in STATE.get("regional", ())) + ("usgs=USGS NAIP/Imagery Only (public domain)" if STATE["us"] else "usgs skipped (outside US coverage)") + "; s2y16=EOX s2cloudless 2016 layer s2cloudless_3857, CC BY 4.0, credit 'Sentinel-2 cloudless 2016 by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016)'"
            meta["commercial_ok"] = True; meta["regen"] = time.strftime("%Y-%m-%d %H:%M %Z")
            json.dump(meta, open(f"{out}.json", "w"), indent=1)
            meta = post_deseam(out, meta); json.dump(meta, open(f"{out}.json", "w"), indent=1)
            assert meta.get("w",0) > 0
            ok += 1
            print(f"OK [{i}/{len(names)}] {n} us={STATE['us']} usgs_water_filled={STATE['filled']} miss={meta.get('miss','?')} {time.time()-t:.0f}s", flush=True)
        except Exception as e:
            fail += 1
            print(f"FAIL [{i}/{len(names)}] {n}: {type(e).__name__}: {e}", flush=True)
    print(f"DONE ok={ok} fail={fail}", flush=True)

def pick_src(cx, cy):
    """commercial-OK stack for a location: regional high-res (GSI Japan / PDOK NL) or USGS (US), then EOX 2016."""
    STATE["us"] = is_us(cx, cy)
    if STATE.get("force_src") == "s2y16":
        STATE["us"] = False; STATE["regional"] = ()
        return "s2y16+s2y16", "s2y16"
    reg = [sid for sid in ("gsi", "pdok") if _in_bbox(sid, cx, cy)]
    STATE["regional"] = tuple(reg)
    if reg:
        return f"{reg[0]}+{reg[0]}+s2y16", f"{reg[0]}+s2y16"
    if STATE["us"]:
        return "usgs+usgs+s2y16", "usgs+s2y16"
    return "usgs+s2y16", "s2y16"


def post_deseam(name, meta):
    """default land-seam step (lesson 2026-10-21 pass 10/11; default since 2026-11-03): seam-free BMNG land reference on the exact grid,
    used by mapr3.preclean (land_src=bmng, z<=9 land base; land_hz_m for z>9).  Records the raw swath-band score in the meta."""
    try:
        import deseam as DS
        st = DS.ensure_bmng(name); sc = DS.band_score(name)
        meta["deseam"] = dict(bmng=st, raw_band=sc["band"], fail_at=DS.BAND_FAIL, fix="mapr3.preclean land_src=bmng (+land_hz_m z>9)")
    except Exception as e:
        meta["deseam"] = dict(err=f"{type(e).__name__}: {e}"[:200])
    return meta


def build_extents(a):
    STATE["force_src"] = getattr(a, "force_src", None)
    ok = fail = 0
    for name, z, lon0, lat0, lon1, lat1 in a.extent:
        t = time.time()
        try:
            if os.path.exists(f"{name}.jpg") or os.path.exists(f"{name}.json"):
                raise FileExistsError(f"{name} already exists - pick a new name (never overwrite)")
            z = int(z); lon0, lat0, lon1, lat1 = map(float, (lon0, lat0, lon1, lat1))
            cx, cy = (lon0 + lon1) / 2, (lat0 + lat1) / 2
            src_build, src_meta = pick_src(cx, cy)
            STATE["filled"] = 0
            if not STATE["us"] and not STATE["regional"]:
                prefetch_s2(lon0, lat0, lon1, lat1, min(18, z + 1), z)
            meta = mosaic_hr.build_hr(z, name, lon0, lat0, lon1, lat1, src=src_build)
            meta["src"] = src_meta
            meta["src_detail"] = f"built {time.strftime('%Y-%m-%d %H:%M %Z')} by regen_commercial_runner --extent; " + ", ".join(
                f"{sid}={_MS[sid]['name']} ({_MS[sid]['license']})" for sid in src_meta.split("+"))
            meta["commercial_ok"] = True; meta["extent_req"] = [lon0, lat0, lon1, lat1]
            json.dump(meta, open(f"{name}.json", "w"), indent=1, ensure_ascii=False)
            meta = post_deseam(name, meta); json.dump(meta, open(f"{name}.json", "w"), indent=1, ensure_ascii=False)
            ok += 1; print(f"OK {name} src={src_meta} usgs_water_filled={STATE['filled']} {meta['w']}x{meta['h']} {time.time()-t:.0f}s", flush=True)
        except Exception as e:
            fail += 1; print(f"FAIL {name}: {type(e).__name__}: {e}", flush=True)
    print(f"DONE extents ok={ok} fail={fail}", flush=True)
    return 0


if __name__ == "__main__":
    main()
