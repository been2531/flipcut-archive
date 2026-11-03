#!/workspace/venv-map/bin/python
"""render_v7.py — '3 Neighbors That Almost Touch' v7 in the flat GlobeFlip style (Greenland real-size template).
Natural Earth 1:10m / 1:50m (public domain) + Wikimedia public-domain flags. Reuses the v6 TTS (ggt/tts).
One fixed frame per pair (flag-filled countries), hard cut + short flash between pairs, magnifier inset on the gap
(islands flag-filled, scaled up), world locator top-right.   --check (stills) | --preflight | --render | --sheet | --thumb"""
import json, math, os, subprocess, sys
import numpy as np, skia, shapefile
from PIL import Image
from shapely.geometry import shape, box
from shapely.ops import unary_union, nearest_points
from shapely import affinity

H = os.path.dirname(os.path.abspath(__file__)); EPD = os.path.dirname(H); GGT = f"{EPD}/ggt"
SLUG = "almost-touch-countdown"; OUT = f"{EPD}/{SLUG}_v7.mp4"
W, HH, FPS = 1080, 1920, 30
FONTS = "/usr/share/fonts/truetype/sand-box/google/Poppins"
TF_NUM = skia.Typeface.MakeFromFile(f"{FONTS}/Poppins-Black.ttf")
TF_LAB = skia.Typeface.MakeFromFile(f"{FONTS}/Poppins-ExtraBold.ttf")
YEL = (255, 214, 40); WHITE = (255, 255, 255); OCEAN = (16, 30, 54); OCEAN2 = (22, 42, 74); LAND = (62, 72, 92)
SAFE = (40, 150, 1040, 1640); RAIL = (950, 1000, 1080, 1700)

# ---------------------------------------------------------------- timeline (v6 TTS; the 2.2 s hop pause before #1 trimmed to 1.2 s)
OLD = json.load(open(f"{GGT}/build_ggt/timeline.json"))["lines"]
TL = {k: ([a - 1.0, b - 1.0] if k >= "L05" else [a, b]) for k, (a, b) in OLD.items()}
KEYS = list(TL); TOTAL = round(TL["L07"][1] + 1.6, 3)
WJ = json.load(open(f"{GGT}/tts/words.json"))
TOK = {}
for k in KEYS:
    a = TL[k][0]; ws = [[w[2], a + max(0, w[0]), a + w[1]] for w in WJ[k]]; out = []; i = 0
    while i < len(ws):
        w = ws[i]
        if i + 1 < len(ws) and ws[i + 1][0].startswith(".") and w[0].isdigit():
            out.append([w[0] + ws[i + 1][0], w[1], ws[i + 1][2]]); i += 2; continue
        if w[0] == "Dai" and i + 1 < len(ws): out.append(["Diomede,", w[1], ws[i + 1][2]]); i += 2; continue
        if k == "L03" and w[0] == "3.": m = (w[1] + w[2]) / 2; out += [["Number", w[1], m], ["3.", m, w[2]]]; i += 1; continue
        out.append([{"big": "Big", "little": "Little"}.get(w[0], w[0]), w[1], w[2]]); i += 1
    TOK[k] = out
def tw(k, word, nth=0):
    hits = [x for x in TOK[k] if x[0].strip(".,?!:").lower() == word.lower()]
    return hits[nth][1] if len(hits) > nth else TL[k][0]
def line_at(t):
    cur = KEYS[0]
    for k in KEYS:
        if t >= TL[k][0] - 0.12: cur = k
    return cur
# scene cuts
CUTS = [("A", 0.0), ("B", TL["L02"][0] - 0.05), ("C", TL["L03"][0] - 0.05), ("D", TL["L04"][0] - 0.2), ("E", TL["L05"][0] - 0.2)]
def scene_at(t):
    cur = CUTS[0]
    for c in CUTS:
        if t >= c[1]: cur = c
    return cur

# ---------------------------------------------------------------- geometry
S = 1000.0
def merc(lon, lat):
    lat = max(-85.0, min(85.0, lat)); return math.radians(lon) * S, -math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)) * S
def polys(g):
    if g.is_empty: return []
    if g.geom_type == "Polygon": return [g]
    return [p for p in getattr(g, "geoms", []) if p.geom_type == "Polygon"] + [q for p in getattr(g, "geoms", []) if p.geom_type == "MultiPolygon" for q in p.geoms]
def clipw(g, lon0, lon1, lat0, lat1):
    """clip to a lon/lat box; lon1 may exceed 180 (wraps west-hemisphere parts by +360)."""
    parts = [g.intersection(box(lon0, lat0, min(lon1, 180), lat1))]
    if lon1 > 180: parts.append(affinity.translate(g.intersection(box(-180, lat0, lon1 - 360, lat1)), 360, 0))
    ps = [p for p in parts if not p.is_empty]
    return (unary_union([p.buffer(1e-4) for p in ps]).buffer(-1e-4) if len(ps) > 1 else ps[0]) if ps else parts[0]   # merge the 180° seam
def path_of(g, minarea=0.0):
    pa = skia.Path(); pa.setFillType(skia.PathFillType.kEvenOdd)
    for p in polys(g):
        if p.area < minarea: continue
        for ring in [p.exterior] + list(p.interiors):
            pts = [merc(x, y) for x, y in ring.coords]; pa.moveTo(*pts[0])
            for q in pts[1:]: pa.lineTo(*q)
            pa.close()
    return pa
def main_part(g, frac=0.05):
    ps = polys(g); mx = max(p.area for p in ps); return unary_union([p for p in ps if p.area >= frac * mx])

G10, G50 = {}, []
for sr in shapefile.Reader("/tmp/ne/ne_10m_admin_0_countries.shp").shapeRecords():
    if sr.record["ADMIN"] in ("Denmark", "Sweden", "Australia", "Papua New Guinea", "Russia", "United States of America"):
        G10[sr.record["ADMIN"]] = shape(sr.shape.__geo_interface__).buffer(0)
TGT_N50 = {"Denmark", "Sweden", "Australia", "Papua New Guinea", "Russia", "United States of America"}
for sr in shapefile.Reader("/workspace/next6/eng_test/b1/data/ne50/ne_50m_admin_0_countries.shp").shapeRecords():
    if sr.record["CONTINENT"] != "Antarctica" and sr.record["ADMIN"] not in TGT_N50: G50.append(shape(sr.shape.__geo_interface__).buffer(0))
ALL50 = unary_union(G50 + [g.simplify(0.05) for g in G10.values()])
FLAGDIR = "/workspace/next6/eng_test/maps3/flags"
def flag_img(n):
    a = np.asarray(Image.open(f"{FLAGDIR}/Flag_of_{n}.png").convert("RGBA")); return skia.Image.fromarray(a.copy())
FLAG = {"Denmark": (flag_img("Denmark"), (0.38, 0.5)), "Sweden": (flag_img("Sweden"), (0.36, 0.5)),
        "Australia": (flag_img("Australia"), (0.32, 0.32)), "Papua New Guinea": (flag_img("Papua_New_Guinea"), (0.5, 0.5)),
        "Russia": (flag_img("Russia"), (0.5, 0.5)), "United States of America": (flag_img("the_United_States"), (0.32, 0.36))}

# scenes: main lon/lat window, map box on screen, country label anchors (lon,lat), gap search box, inset (cx,cy,r,half-width km)
SC = {
 "C": dict(pair=("Denmark", "Sweden"), win=(3.0, 26.0, 69.6, 54.2), box=(100, 440, 700, 1380), rank="#3", loc=(12.65, 56.04),
           lab={"Denmark": (9.5, 53.9), "Sweden": (7.3, 62.0)}, gapbox=(12.45, 55.95, 12.9, 56.12), inset=(772, 1000, 176, 9.0)),
 "D": dict(pair=("Australia", "Papua New Guinea"), win=(111.0, 157.0, 0.5, -45.0), box=(60, 560, 1020, 1180), rank="#2", loc=(142.7, -9.4),
           lab={"Australia": (118.0, -40.0), "Papua New Guinea": (138.0, 1.9)}, gapbox=(142.4, -9.6, 142.9, -9.2), inset=(720, 1310, 140, 11.0)),
 "E": dict(pair=("Russia", "United States of America"), win=(158.0, 222.0, 74.5, 50.5), box=(40, 450, 1040, 1150), rank="#1", loc=(-168.97, 65.77),
           lab={"Russia": (168.0, 71.3), "United States of America": (207.0, 71.9)}, gapbox=(-169.2, 65.6, -168.8, 66.0), inset=(540, 1250, 185, 6.3)),
}
SC["A"] = SC["E"]
NAMES = {"Denmark": "DENMARK", "Sweden": "SWEDEN", "Australia": "AUSTRALIA", "Papua New Guinea": "PAPUA NEW GUINEA", "Russia": "RUSSIA", "United States of America": "USA"}
def viewmat(win, bx):
    lon0, lon1, lat_t, lat_b = win; x0, y0 = merc(lon0, lat_t); x1, y1 = merc(lon1, lat_b)
    k = min((bx[2] - bx[0]) / (x1 - x0), (bx[3] - bx[1]) / (y1 - y0))
    m = skia.Matrix(); m.setScale(k, k); m.postTranslate((bx[0] + bx[2]) / 2 - (x0 + x1) / 2 * k, (bx[1] + bx[3]) / 2 - (y0 + y1) / 2 * k); return m, k
for key in ("C", "D", "E"):
    s = SC[key]; lon0, lon1, lat_t, lat_b = s["win"]; pad = 25
    big = (lon0 - pad, lon1 + pad, min(85, lat_t + pad), max(-85, lat_b - pad))
    s["M"], s["k"] = viewmat(s["win"], s["box"])
    s["bg"] = path_of(clipw(ALL50, *big[:2], big[3], big[2]), 0.005)
    s["tg"] = {}
    for n in s["pair"]:
        g = clipw(G10[n], *big[:2], big[3], big[2]).simplify(0.01)
        s["tg"][n] = (path_of(g, 0.0005), path_of(main_part(clipw(G10[n], lon0 - 2, lon1 + 2, lat_b - 2, lat_t + 2))))
    # gap: nearest points between the two countries inside the gap box (own measurement, km)
    gb = s["gapbox"]; a = G10[s["pair"][0]].intersection(box(*gb)); b = G10[s["pair"][1]].intersection(box(*gb))
    p, q = nearest_points(a, b); s["gap"] = ((p.x, p.y), (q.x, q.y))
    s["gap_km"] = math.hypot((p.x - q.x) * 111.32 * math.cos(math.radians(p.y)), (p.y - q.y) * 110.57)
    cx, cy = (p.x + q.x) / 2, (p.y + q.y) / 2; s["gc"] = (cx, cy)
    ic = s["inset"]; hw = ic[3] / (111.32 * math.cos(math.radians(cy))); hh = ic[3] / 110.57
    iw = (cx - hw * 1.2, cx + hw * 1.2, cy + hh * 1.2, cy - hh * 1.2)
    xa, ya = merc(cx - hw, cy); xb, _ = merc(cx + hw, cy); _, yc = merc(cx, cy); kk = 2 * ic[2] / (xb - xa)
    mi = skia.Matrix(); mi.setScale(kk, kk); mi.postTranslate(ic[0] - (xa + xb) / 2 * kk, ic[1] - yc * kk); s["Mi"] = mi
    s["itg"] = {}
    for n in s["pair"]:
        g = G10[n].intersection(box(iw[0], iw[3], iw[1], iw[2])); s["itg"][n] = (path_of(g), path_of(main_part(g, 0.3)) if not g.is_empty else None)
    s["ibg"] = path_of(ALL50.intersection(box(iw[0], iw[3], iw[1], iw[2])).difference(unary_union([G10[n] for n in s["pair"]]).buffer(0.001)))
# small Diomede labels: per-island screen boxes
WORLD_BG = path_of(ALL50, 0.3)
LOCBOX = (824, 168, 1030, 296)
def locmat():
    x0, y0 = merc(-180, 80); x1, y1 = merc(180, -58); k = (LOCBOX[2] - LOCBOX[0]) / (x1 - x0)
    m = skia.Matrix(); m.setScale(k, k); m.postTranslate(LOCBOX[0] - x0 * k, LOCBOX[1] - y0 * k); return m, k
LOCM, _ = locmat()
WMAP_M, _ = viewmat((-180, 180, 80, -58), (30, 520, 1050, 1300))

# ---------------------------------------------------------------- drawing helpers
def P(c, a=1.0, stroke=0.0, blur=0.0, dash=None):
    p = skia.Paint(AntiAlias=True, Color=skia.Color(int(c[0]), int(c[1]), int(c[2]), int(max(0, min(1, a)) * 255)))
    if stroke: p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke); p.setStrokeJoin(skia.Paint.kRound_Join); p.setStrokeCap(skia.Paint.kRound_Cap)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    if dash: p.setPathEffect(skia.DashPathEffect.Make(dash, 0))
    return p
def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def fade(t, t0, d=0.22): return ease((t - t0) / d)
def pop(t, t0, d=0.22):
    x = (t - t0) / d
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    return 1 + 0.18 * math.sin(math.pi * x) if x > 0.5 else ease(x * 2)
def cpm(m):
    r = skia.Matrix(); r.postConcat(m); return r
def tp(path, M): p = skia.Path(path); p.transform(M); return p

class Frame:
    def __init__(s, cv): s.cv = cv; s.items = []; s.flags = []
    def text(s, txt, cx, cy, size, col, al=1.0, tf=None, tag="", scale=1.0):
        if al <= 0.01 or not txt or scale <= 0.01: return None
        f = skia.Font(tf or TF_LAB, size * scale); w = f.measureText(txt); m = f.getMetrics()
        cap = -m.fAscent * 0.72; x = cx - w / 2; y = cy + cap / 2; sw = max(3.0, size * scale * 0.10)
        bb = (x - sw, y - cap - sw, x + w + sw, y + 0.22 * size * scale + sw)
        s.items.append(dict(tag=tag, txt=txt, bb=bb))
        s.cv.drawString(txt, x + 3, y + 5, f, P((0, 0, 0), 0.6 * al, blur=6))
        s.cv.drawString(txt, x, y, f, P((10, 12, 20), al, stroke=sw * 2))
        s.cv.drawString(txt, x, y, f, P(col, al)); return bb

SAMP = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
def fill_flag(fr, name, pa, ref, al=1.0, clip=None):
    """country path filled with its flag: flag cover-fitted to the bounds of the main landmass (aspect distortion <= 1.3x)."""
    img, (fx, fy) = FLAG[name]; b = ref.computeTightBounds()
    if clip is not None: b = skia.Rect(max(b.left(), clip[0]), max(b.top(), clip[1]), min(b.right(), clip[2]), min(b.bottom(), clip[3]))
    rw, rh = max(4, b.width()), max(4, b.height()); fa = img.width() / img.height(); ra = rw / rh
    a2 = max(fa / 1.3, min(fa * 1.3, ra))
    if ra > a2: dw = rw; dh = rw / a2
    else: dh = rh; dw = rh * a2
    x0 = b.left() - (dw - rw) * fx; y0 = b.top() - (dh - rh) * fy
    cv = fr.cv; cv.save(); cv.clipPath(pa, doAntiAlias=True)
    cv.drawImageRect(img, skia.Rect(x0, y0, x0 + dw, y0 + dh), SAMP, P(WHITE, al)); cv.restore()
    cv.drawPath(pa, P((10, 12, 20), 0.9 * al, stroke=2.4)); fr.flags.append(pa)

def scene_view(key, t, t0):
    """fixed frame; tiny push-in at the cut (1.035 -> 1.0 in 0.3 s) then a barely-there drift (+1.5 %)."""
    s = SC[key]; u = ease((t - t0) / 0.3); z = 1.035 + (1.0 - 1.035) * u + 0.015 * max(0, t - t0 - 0.3) / 9.0
    bx = s["box"]; cx, cy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
    m = cpm(s["M"]); m.postScale(z, z, cx, cy); return m

def draw_pair(fr, key, t, t0, inset_al, gapline_al, dateline_al=0.0):
    s = SC[key]; cv = fr.cv; M = scene_view(key, t, t0)
    cv.drawPath(tp(s["bg"], M), P(LAND))
    for n in s["pair"]:
        pa, ref = s["tg"][n]; fill_flag(fr, n, tp(pa, M), tp(ref, M), clip=(0, 150, W, 1420))
    gx, gy = merc(*s["gc"]); g = M.mapXY(gx, gy)
    # gap ring on the main map (stroke only)
    if inset_al > 0:
        cv.drawCircle(g.fX, g.fY, 24, P((0, 0, 0), 0.5 * inset_al, stroke=7))
        cv.drawCircle(g.fX, g.fY, 24, P(YEL, inset_al, stroke=4.5))
    fr.gap_scr = (g.fX, g.fY)
    if inset_al <= 0: return M
    ic = s["inset"]; cx, cy, r = ic[0], ic[1], ic[2] * (0.85 + 0.15 * inset_al)
    Mi = cpm(s["Mi"]); Mi.postScale(r / ic[2], r / ic[2], cx, cy)
    circ = skia.Path(); circ.addCircle(cx, cy, r)
    cv.drawCircle(cx + 4, cy + 7, r + 6, P((0, 0, 0), 0.55 * inset_al, blur=14))
    cv.save(); cv.clipPath(circ, doAntiAlias=True)
    cv.drawCircle(cx, cy, r, P(OCEAN2, inset_al)); cv.drawPath(tp(s["ibg"], Mi), P(LAND, inset_al))
    fr.inset_isl = {}
    for n in s["pair"]:
        pa, ref = s["itg"][n]
        if ref is None: continue
        pp = tp(pa, Mi); fill_flag(fr, n, pp, tp(ref, Mi), al=inset_al, clip=(cx - r, cy - r, cx + r, cy + r)); fr.inset_isl[n] = tp(ref, Mi).computeTightBounds()
    if dateline_al > 0:
        x, _ = merc(-168.975, 0); X = Mi.mapXY(x, 0).fX
        cv.drawLine(X, cy - r, X, cy + r, P(WHITE, dateline_al, stroke=5, dash=[18, 12]))
    if gapline_al > 0:
        (ax, ay), (bx2, by2) = s["gap"]; A = Mi.mapXY(*merc(ax, ay)); B = Mi.mapXY(*merc(bx2, by2))
        e = ease(gapline_al); Bx = A.fX + (B.fX - A.fX) * e; By = A.fY + (B.fY - A.fY) * e
        cv.drawLine(A.fX, A.fY, Bx, By, P((0, 0, 0), 0.6, stroke=11))
        cv.drawLine(A.fX, A.fY, Bx, By, P(YEL, 1, stroke=6.5, dash=[16, 9]))
        for (x, y) in ((A.fX, A.fY), (Bx, By)): cv.drawCircle(x, y, 8, P(YEL)); cv.drawCircle(x, y, 8, P((10, 12, 20), 1, stroke=2.5))
    cv.restore()
    cv.drawCircle(cx, cy, r, P(YEL, inset_al, stroke=6))
    fr.inset_c = (cx, cy, r)
    return M

def label_country(fr, key, n, M, al, size=52):
    lon, lat = SC[key]["lab"][n]; x, y = merc(lon, lat); p = M.mapXY(x, y)
    fr.text(NAMES[n], p.fX, p.fY, size, WHITE, al=al, tag="lab")

def locator(fr, t, key):
    cv = fr.cv; b = LOCBOX
    cv.drawRoundRect(skia.Rect(b[0] - 6, b[1] - 6, b[2] + 6, b[3] + 6), 12, 12, P((0, 0, 0), 0.35, blur=6))
    cv.drawRoundRect(skia.Rect(b[0] - 4, b[1] - 4, b[2] + 4, b[3] + 4), 10, 10, P(OCEAN2, 0.95))
    cv.save(); cv.clipRect(skia.Rect(*b)); cv.drawPath(tp(WORLD_BG, LOCM), P((110, 122, 146))); cv.restore()
    cv.drawRoundRect(skia.Rect(b[0] - 4, b[1] - 4, b[2] + 4, b[3] + 4), 10, 10, P(WHITE, 0.7, stroke=2))
    lon, lat = SC[key]["loc"]; p = LOCM.mapXY(*merc(lon, lat)); x = max(b[0] + 9, p.fX)
    ph = (t * 2.2) % 1.0
    cv.drawCircle(x, p.fY, 8 + 14 * ph, P(YEL, 0.8 * (1 - ph), stroke=3))
    cv.drawCircle(x, p.fY, 8, P(YEL)); cv.drawCircle(x, p.fY, 8, P((10, 12, 20), 1, stroke=2.5))
    fr.items.append(dict(tag="loc", txt="locator", bb=(b[0] - 6, b[1] - 6, b[2] + 6, b[3] + 6)))

TOP_Y = 400; RANK = (150, 232)
def draw_frame(cv, t):
    fr = Frame(cv); k = line_at(t); key, t0 = scene_at(t)
    fr.gap_scr = None; fr.inset_c = None; fr.inset_isl = {}
    cv.clear(skia.Color(*OCEAN))
    if key == "B":
        M = cpm(WMAP_M); u = ease((t - t0) / 0.3); z = 1.035 - 0.035 * u; M.postScale(z, z, 540, 910)
        cv.drawPath(tp(WORLD_BG, M), P(LAND))
        for i, kk in enumerate(("C", "D", "E")):
            lon, lat = SC[kk]["loc"]; p = M.mapXY(*merc(lon, lat)); x = max(46, p.fX); a = fade(t, tw("L02", "three") + 0.18 * i)
            ph = ((t + i * 0.3) * 1.8) % 1.0
            cv.drawCircle(x, p.fY, 14 + 26 * ph, P(YEL, a * 0.8 * (1 - ph), stroke=4))
            cv.drawCircle(x, p.fY, 13 * a, P(YEL, a)); cv.drawCircle(x, p.fY, 13 * a, P((10, 12, 20), a, stroke=3))
        fr.text("3 NEIGHBORS", W / 2, 300, 118, WHITE, tf=TF_NUM, tag="big", scale=pop(t, tw("L02", "three") - 0.1))
        if t >= tw("L02", "almost") - 0.1: fr.text("ALMOST TOUCH", W / 2, 430, 84, YEL, tf=TF_NUM, tag="big", scale=pop(t, tw("L02", "almost") - 0.1))
    else:
        s = SC[key]; sk = "E" if key == "A" else key; na, nb = s["pair"]
        if key == "A":
            M = draw_pair(fr, "E", t, t0, 1.0, 1.0)
            label_country(fr, "E", na, M, fade(t, tw("L01", "Russia") - 0.1)); label_country(fr, "E", nb, M, fade(t, tw("L01", "America") - 0.1))
            fr.text("3.8 KM", W / 2, TOP_Y, 180, YEL, tf=TF_NUM, tag="big")
        elif key == "C":
            ti = tw("L03", "about"); M = draw_pair(fr, "C", t, t0, fade(t, ti - 0.1), (t - tw("L03", "4")) / 0.5)
            label_country(fr, "C", na, M, fade(t, tw("L03", "Denmark") - 0.1)); label_country(fr, "C", nb, M, fade(t, tw("L03", "Sweden") - 0.1))
            fr.text(s["rank"], *RANK, 120, YEL, tf=TF_NUM, tag="rank", scale=pop(t, t0 + 0.05))
            if tw("L03", "4") - 0.1 <= t < tw("L03", "400") - 0.1: fr.text("4 KM", W / 2, TOP_Y, 170, YEL, tf=TF_NUM, tag="big", scale=pop(t, tw("L03", "4") - 0.1))
            if t >= tw("L03", "400") - 0.1:
                fr.text("400 YEARS", W / 2, TOP_Y, 140, WHITE, tf=TF_NUM, tag="big", scale=pop(t, tw("L03", "400") - 0.1))
            if t >= tw("L03", "toll") - 0.1: fr.text("OF SHIP TOLLS", W / 2, TOP_Y + 135, 62, YEL, tag="sub", scale=pop(t, tw("L03", "toll") - 0.1))
        elif key == "D":
            ti = tw("L04", "Saibai"); M = draw_pair(fr, "D", t, t0, fade(t, ti - 0.15), (t - tw("L04", "four")) / 0.5)
            label_country(fr, "D", na, M, fade(t, tw("L04", "Australia") - 0.1)); label_country(fr, "D", nb, M, fade(t, tw("L04", "Papua") - 0.1), size=40)
            fr.text(s["rank"], *RANK, 120, YEL, tf=TF_NUM, tag="rank", scale=pop(t, t0 + 0.05))
            if fr.inset_c and fr.inset_isl.get(na) is not None:
                cx, cy, r = fr.inset_c; a = fade(t, ti - 0.05)
                fr.text("SAIBAI", cx - r - 105, cy - 22, 40, WHITE, al=a, tag="ilab"); fr.text("ISLAND", cx - r - 105, cy + 26, 40, WHITE, al=a, tag="ilab")
            if t >= tw("L04", "four") - 0.1: fr.text("4 KM", W / 2, TOP_Y, 170, YEL, tf=TF_NUM, tag="big", scale=pop(t, tw("L04", "four") - 0.1))
        else:  # E: #1 Russia-USA, then date line, then loop frame
            ti = tw("L05", "Big"); dl = fade(t, tw("L06", "date") - 0.1) if k >= "L06" else 0.0
            if k == "L07" or t >= TL["L06"][1] + 0.1: dl = 1 - fade(t, TL["L06"][1] + 0.1)
            M = draw_pair(fr, "E", t, t0, fade(t, ti - 0.15), (t - tw("L05", "3.8")) / 0.5, dateline_al=dl)
            label_country(fr, "E", na, M, fade(t, tw("L05", "Russia") - 0.1)); label_country(fr, "E", nb, M, fade(t, tw("L05", "America") - 0.1))
            if k != "L07": fr.text(s["rank"], *RANK, 120, YEL, tf=TF_NUM, tag="rank", scale=pop(t, t0 + 0.05))
            if fr.inset_c and k == "L05":
                ib = fr.inset_isl; a = fade(t, ti - 0.05)
                cx, cy, r = fr.inset_c; a2 = fade(t, tw("L05", "Little") - 0.05)
                fr.text("BIG", cx - r - 115, cy - 24, 40, WHITE, al=a, tag="ilab"); fr.text("DIOMEDE", cx - r - 115, cy + 24, 40, WHITE, al=a, tag="ilab")
                fr.text("LITTLE", cx + r + 115, cy - 24, 40, WHITE, al=a2, tag="ilab"); fr.text("DIOMEDE", cx + r + 115, cy + 24, 40, WHITE, al=a2, tag="ilab")
            if k == "L05" and t >= tw("L05", "3.8") - 0.1: fr.text("3.8 KM", W / 2, TOP_Y, 170, YEL, tf=TF_NUM, tag="big", scale=pop(t, tw("L05", "3.8") - 0.1))
            if k == "L06":
                if t < tw("L06", "almost") - 0.1: fr.text("DATE LINE", W / 2, TOP_Y, 140, WHITE, tf=TF_NUM, tag="big", scale=pop(t, tw("L06", "date") - 0.1))
                else:
                    fr.text("ALMOST", W / 2, TOP_Y - 92, 56, WHITE, tag="sub")
                    fr.text("1 DAY AHEAD", W / 2, TOP_Y + 10, 130, YEL, tf=TF_NUM, tag="big", scale=pop(t, tw("L06", "almost") - 0.1))
            if k == "L07": fr.text("3.8 KM", W / 2, TOP_Y, 180, YEL, tf=TF_NUM, tag="big", scale=pop(t, tw("L07", "3.8") - 0.1) if t < tw("L07", "3.8") + 0.3 and t >= tw("L07", "3.8") - 0.1 else (1 if t >= tw("L07", "3.8") else 0))
        locator(fr, t, sk)
    # flash on cuts
    if t0 > 0.01 and t - t0 < 0.16: cv.drawRect(skia.Rect(0, 0, W, HH), P(WHITE, 0.55 * (1 - (t - t0) / 0.16)))
    draw_captions(fr, t)
    return fr

CAP_Y, CAP_SIZE = 1500, 70
def chunks(k):
    out, cur = [], []; f = skia.Font(TF_LAB, CAP_SIZE)
    for tok in TOK[k]:
        test = " ".join(x[0] for x in cur + [tok])
        if cur and (f.measureText(test) > 860 or len(cur) >= 4): out.append(cur); cur = []
        cur.append(tok)
        if tok[0][-1] in ".?!,:" and len(cur) >= 2: out.append(cur); cur = []
    if cur: out.append(cur)
    return out
CHUNKS = {k: chunks(k) for k in KEYS}
def draw_captions(fr, t):
    k = line_at(t)
    if t > TL[k][1] + 0.2: return
    cs = CHUNKS[k]; cur = cs[0]
    for c in cs:
        if t >= c[0][1] - 0.05: cur = c
    f = skia.Font(TF_LAB, CAP_SIZE); sp = f.measureText(" ")
    ws = [f.measureText(x[0]) for x in cur]; x = W / 2 - (sum(ws) + sp * (len(cur) - 1)) / 2
    for (txt, t0, t1), w in zip(cur, ws):
        col = YEL if t0 - 0.04 <= t < max(t1, t0 + 0.12) else WHITE
        fr.text(txt, x + w / 2, CAP_Y, CAP_SIZE, col, tag="cap"); x += w + sp

# ---------------------------------------------------------------- outputs
def surface_frame(t):
    s = skia.Surface(W, HH); fr = draw_frame(s.getCanvas(), t); return s, fr
def to_rgb(s): return np.asarray(s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))[:, :, :3]
def contact(frames, ts, out, cols=4, scale=0.25, title=""):
    from PIL import ImageDraw
    w, h = int(W * scale), int(HH * scale); rows = (len(frames) + cols - 1) // cols
    im = Image.new("RGB", (cols * w + (cols + 1) * 8, rows * (h + 30) + 48), (20, 20, 20)); d = ImageDraw.Draw(im); d.text((10, 10), title, fill=WHITE)
    for i, (a, t) in enumerate(zip(frames, ts)):
        r, c = divmod(i, cols); im.paste(Image.fromarray(a).resize((w, h)), (8 + c * (w + 8), 48 + r * (h + 30)))
        d.text((8 + c * (w + 8), 48 + r * (h + 30) + h + 4), f"t={t:.2f}s {line_at(t)} {scene_at(t)[0]}", fill=(220, 220, 220))
    im.save(out, quality=88)
def sample_times(n=12): return [0.4 + i * (TOTAL - 0.8) / (n - 1) for i in range(n)]
def overlaps(a, b, pad=0): return not (a[2] + pad <= b[0] or b[2] + pad <= a[0] or a[3] + pad <= b[1] or b[3] + pad <= a[1])
def on_flag(bb, flags, inset):
    xs = np.linspace(bb[0] + 6, bb[2] - 6, 9); ys = np.linspace(bb[1] + 6, bb[3] - 6, 4); n = 0
    for x in xs:
        for y in ys:
            if inset and math.hypot(x - inset[0], y - inset[1]) < inset[2]: n += 1; continue
            if any(f.contains(float(x), float(y)) for f in flags): n += 1
    return n

def preflight():
    errs = []
    if not (41 <= TOTAL <= 43): errs.append(f"length {TOTAL:.2f}s outside 41-43")
    for i in range(int(TOTAL * 4)):
        t = i / 4; s, fr = surface_frame(t); tx = fr.items
        for it in tx:
            a = it["bb"]
            if a[0] < SAFE[0] or a[2] > SAFE[2] or a[1] < SAFE[1] or a[3] > SAFE[3]: errs.append(f"t={t:.2f} '{it['txt']}' outside safe area")
            if it["tag"] not in ("cap",) and overlaps(a, RAIL): errs.append(f"t={t:.2f} '{it['txt']}' under right rail")
            if it["tag"] in ("lab", "big", "sub", "rank", "ilab") and on_flag(a, fr.flags, fr.inset_c if it["tag"] != "ilab" else None) > 1: errs.append(f"t={t:.2f} '{it['txt']}' covers a flag/inset")
        for i1 in range(len(tx)):
            for i2 in range(i1 + 1, len(tx)):
                A, B = tx[i1], tx[i2]
                if A["tag"] == B["tag"] == "cap": continue
                if overlaps(A["bb"], B["bb"], -4): errs.append(f"t={t:.2f} overlap '{A['txt']}' x '{B['txt']}'")
        if fr.inset_c:
            cx, cy, r = fr.inset_c
            if cx - r < SAFE[0] - 10 or cx + r > 950 or cy + r > 1440: errs.append(f"t={t:.2f} inset outside layout")
    errs = list(dict.fromkeys(errs))
    ts = sample_times(); frames = [to_rgb(surface_frame(t)[0]) for t in ts]
    os.makedirs(f"{H}/build", exist_ok=True)
    contact(frames, ts, f"{H}/build/preflight_12up.jpg", title=f"PREFLIGHT total={TOTAL:.2f}s")
    print(json.dumps(dict(ok=not errs, total=TOTAL, gaps={k: round(SC[k]["gap_km"], 2) for k in "CDE"}, n=len(errs))))
    import collections, re as _re
    kinds = collections.OrderedDict()
    for e in errs:
        m = _re.match(r"t=([\d.]+) (.*)$", e); kinds.setdefault(m.group(2) if m else e, []).append(m.group(1) if m else "")
    for kk, tt in kinds.items(): print(f"  ERR {kk} @ t={tt[0]}..{tt[-1]} ({len(tt)}x)")
    return not errs

def render():
    B = f"{H}/build"; os.makedirs(B, exist_ok=True); vid = f"{B}/video.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{HH}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", vid], stdin=subprocess.PIPE)
    for i in range(int(math.ceil(TOTAL * FPS))):
        s, _ = surface_frame(i / FPS); p.stdin.write(to_rgb(s).tobytes())
    p.stdin.close(); p.wait()
    json.dump(dict(ep=GGT, total=TOTAL, lines=TL), open(f"{B}/timeline.json", "w"))
    sfx = [[0.05, "whoosh", -30], [CUTS[1][1], "whooshL", -10], [tw("L02", "three"), "popb", -26],
           [CUTS[2][1], "whooshL", -8], [tw("L03", "4") - 0.05, "popb", -22], [tw("L03", "400") - 0.05, "popb", -24],
           [CUTS[3][1], "whooshL", -8], [tw("L04", "Saibai") - 0.1, "popb", -26], [tw("L04", "four") - 0.05, "popb", -22],
           [CUTS[4][1], "whooshL", -8], [tw("L05", "3.8") - 0.05, "ding", -6], [tw("L06", "date") - 0.05, "popb", -24], [tw("L07", "3.8") - 0.05, "popb", -22]]
    json.dump(sfx, open(f"{B}/sfx.json", "w"))
    json.dump({"file": "/workspace/next6/bgm/loop75-a.wav", "start": 0.0, "tempo": 1.0, "db": -15, "duck": -4, "mixer": "v2", "seed": 32, "beat_snap": False}, open(f"{B}/music.json", "w"))
    subprocess.run(["/usr/bin/python3", "/workspace/next6/eng_test/remake/geo3d/mixkit.py", B], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", f"{B}/mix.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
                    "-ar", "48000", "-t", str(TOTAL), "-movflags", "+faststart", OUT], check=True)
    print("OUT", OUT)

def sheet():
    ts = sample_times(); frames = []
    for t in ts:
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", OUT, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
        frames.append(np.frombuffer(r.stdout, np.uint8).reshape(HH, W, 3))
    contact(frames, ts, f"{EPD}/{SLUG}_v7_contact12.jpg", title=f"{SLUG} v7 FINAL {TOTAL:.2f}s"); print("SHEET")

def thumb():
    s = skia.Surface(W, HH); cv = s.getCanvas(); fr = Frame(cv); cv.clear(skia.Color(*OCEAN))
    M = draw_pair(fr, "E", 5.0, 0.0, 1.0, 1.0, dateline_al=0.0)
    label_country(fr, "E", "Russia", M, 1.0, size=60); label_country(fr, "E", "United States of America", M, 1.0, size=60)
    fr.text("3.8 KM", W / 2, 300, 220, YEL, tf=TF_NUM)
    fr.text("ALMOST TOUCH", W / 2, 470, 92, WHITE, tf=TF_NUM)
    os.makedirs(f"{EPD}/thumb", exist_ok=True)
    Image.fromarray(to_rgb(s)).convert("RGB").save(f"{EPD}/thumb/thumb_{SLUG}.jpg", quality=92); print("THUMB")

if __name__ == "__main__":
    a = sys.argv[1:]
    if "--check" in a:
        os.makedirs(f"{H}/build", exist_ok=True)
        for tt in a[a.index("--check") + 1].split(","): Image.fromarray(to_rgb(surface_frame(float(tt))[0])).save(f"{H}/build/c_{tt}.png")
        print({k: (round(SC[k]["gap_km"], 2), SC[k]["gap"]) for k in "CDE"}, TOTAL)
    if "--preflight" in a: sys.exit(0 if preflight() else 2)
    if "--render" in a: render()
    if "--sheet" in a: sheet()
    if "--thumb" in a: thumb()
