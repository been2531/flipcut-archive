#!/workspace/venv-map/bin/python
"""render_realsize.py — flat 2D Mercator 'real size' Short (GlobeFlip). Natural Earth 1:50m (public domain).
--preflight (one check pass + 12-up) | --render (ONE final render + mix) | --sheet | --thumb"""
import json, math, os, subprocess, sys
import numpy as np, skia, shapefile
from shapely.geometry import shape
from shapely.ops import unary_union

H = os.path.dirname(os.path.abspath(__file__))
W, HH, FPS = 1080, 1920, 30
FONTS = "/usr/share/fonts/truetype/sand-box/google/Poppins"
TF_NUM = skia.Typeface.MakeFromFile(f"{FONTS}/Poppins-Black.ttf")
TF_LAB = skia.Typeface.MakeFromFile(f"{FONTS}/Poppins-ExtraBold.ttf")
YEL = (255, 214, 40); WHITE = (255, 255, 255)
OCEAN = (16, 30, 54); LAND = (62, 72, 92); AFR = (242, 146, 38)
GL_RED = (208, 12, 51)
SAFE = (40, 150, 1040, 1640); RAIL = (950, 1000, 1080, 1700)
HEAD, GAP, TAIL = 0.15, 0.30, 0.9
EP = json.load(open(f"{H}/episode.json")); LINES = json.load(open(f"{H}/lines.json")); KEYS = list(LINES)
CAPFIX = {"L05": {"two point two million square kilometers.": "2.2 million km²."},
          "L06": {"thirty point four million.": "30.4 million."},
          "L07": {"fourteen times": "14×"}, "L08": {"Fourteen times.": "14×."}}

# ---------------------------------------------------------------- timeline
def wav_dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout)

WJ = json.load(open(f"{H}/tts/words.json"))
TL, TOK = {}, {}
t = HEAD
for k in KEYS:
    d = wav_dur(f"{H}/tts/{k}_c.wav"); TL[k] = [t, t + d]; t += d + GAP
TOTAL = round(t - GAP + TAIL, 3)
for k in KEYS:
    a, b = TL[k]; d = b - a; spoken = LINES[k].split(); ws = WJ.get(k) or []
    if len(ws) == len(spoken):
        tt = [[a + max(0, w[0]), a + min(d, w[1])] for w in ws]
    else:
        s0 = max(0, ws[0][0]) if ws else 0; s1 = min(d, ws[-1][1]) if ws else d
        wts = [len(x) + 2 for x in spoken]; cum = np.concatenate([[0], np.cumsum(wts)]) / sum(wts)
        tt = [[a + s0 + cum[i] * (s1 - s0), a + s0 + cum[i + 1] * (s1 - s0)] for i in range(len(spoken))]
    toks = [[w, x0, x1] for w, (x0, x1) in zip(spoken, tt)]
    for src, dst in CAPFIX.get(k, {}).items():   # merge spoken number words into one numeric caption token
        sw = src.split(); n = len(sw)
        for i in range(len(toks) - n + 1):
            if [x[0] for x in toks[i:i + n]] == sw:
                dw = dst.split(); seg = toks[i:i + n]; t0, t1 = seg[0][1], seg[-1][2]
                new = [[w, t0 + (t1 - t0) * j / len(dw), t0 + (t1 - t0) * (j + 1) / len(dw)] for j, w in enumerate(dw)]
                toks = toks[:i] + new + toks[i + n:]; break
    TOK[k] = toks

def tw(k, word, nth=0):
    hits = [x for x in TOK[k] if x[0].strip(".,?!:").lower() == word.lower()]
    return hits[nth][1] if len(hits) > nth else TL[k][0]

def line_at(t):
    cur = KEYS[0]
    for k in KEYS:
        if t >= TL[k][0] - 0.12: cur = k
    return cur

# ---------------------------------------------------------------- geometry (Mercator, radians*1000)
S = 1000.0
def merc(lon, lat):
    lat = max(-85.0, min(85.0, lat))
    return math.radians(lon) * S, -math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)) * S

R = shapefile.Reader("/workspace/next6/eng_test/b1/data/ne50/ne_50m_admin_0_countries.shp")
GL_GEOM, AFR_GEOMS, OTHER = None, [], []
for sr in R.shapeRecords():
    rec = sr.record; g = shape(sr.shape.__geo_interface__)
    if rec["ADMIN"] == "Greenland": GL_GEOM = g
    elif rec["CONTINENT"] == "Africa": AFR_GEOMS.append(g)
    elif rec["CONTINENT"] != "Antarctica": OTHER.append(g)
AFR_GEOM = unary_union(AFR_GEOMS).buffer(0)

def polys(g):
    return list(g.geoms) if g.geom_type == "MultiPolygon" else [g]

def path_lonlat(g, fn=merc, minarea=0.0):
    pa = skia.Path(); pa.setFillType(skia.PathFillType.kEvenOdd)
    for p in polys(g):
        if p.area < minarea: continue
        for ring in [p.exterior] + list(p.interiors):
            pts = [fn(x, y) for x, y in ring.coords]
            pa.moveTo(*pts[0])
            for q in pts[1:]: pa.lineTo(*q)
            pa.close()
    return pa

P_OTHER = skia.Path()
for g in OTHER: P_OTHER.addPath(path_lonlat(g, minarea=0.02))
P_AFR = path_lonlat(AFR_GEOM, minarea=0.02)
GL_C = (GL_GEOM.centroid.x, GL_GEOM.centroid.y)          # ~(-41, 74)
GL_ARR = [[np.array(r.coords) for r in [p.exterior] + list(p.interiors)] for p in polys(GL_GEOM) if p.area > 0.02]
GL_TARGET = (21.0, 4.0)                                     # true-size position on Africa (central Africa, near the equator)

def gl_path(prog):
    """Greenland rigidly moved on the sphere (true size): centroid travels from GL_C to GL_TARGET."""
    lon0, lat0 = GL_C; lont = lon0 + (GL_TARGET[0] - lon0) * prog; latt = lat0 + (GL_TARGET[1] - lat0) * prog
    th = math.radians(lat0 - latt); c, s = math.cos(th), math.sin(th)
    pa = skia.Path(); pa.setFillType(skia.PathFillType.kEvenOdd)
    for poly in GL_ARR:
        for ring in poly:
            lo = np.radians(ring[:, 0] - lon0); la = np.radians(ring[:, 1])
            x = np.cos(la) * np.cos(lo); y = np.cos(la) * np.sin(lo); z = np.sin(la)
            x2 = x * c + z * s; z2 = -x * s + z * c
            lon = np.degrees(np.arctan2(y, x2)) + lont; lat = np.degrees(np.arcsin(np.clip(z2, -1, 1)))
            lat = np.clip(lat, -85, 85)
            X = np.radians(lon) * S; Y = -np.log(np.tan(np.pi / 4 + np.radians(lat) / 2)) * S
            pa.moveTo(X[0], Y[0])
            for i in range(1, len(X)): pa.lineTo(X[i], Y[i])
            pa.close()
    return pa

# camera views: (lon0, lon1, lat_top, lat_bot) fitted into screen box
MAPBOX = (60, 290, 1020, 1385)
def view(lon0, lon1, lat_t, lat_b):
    x0, y0 = merc(lon0, lat_t); x1, y1 = merc(lon1, lat_b)
    k = min((MAPBOX[2] - MAPBOX[0]) / (x1 - x0), (MAPBOX[3] - MAPBOX[1]) / (y1 - y0))
    return ((x0 + x1) / 2, (y0 + y1) / 2, k)
V_WORLD = view(-75, 62, 84, -37)
V_AFR = view(-24, 58, 40, -37)
def lerpv(a, b, u):
    u = ease(u); return tuple(a[i] + (b[i] - a[i]) * u for i in range(3))
def mat(v):
    cx, cy, k = v; m = skia.Matrix(); m.setScale(k, k); m.postTranslate(540 - cx * k, (MAPBOX[1] + MAPBOX[3]) / 2 - cy * k); return m

# ---------------------------------------------------------------- helpers
def P(c, a=1.0, stroke=0.0, blur=0.0, dash=None):
    p = skia.Paint(AntiAlias=True, Color=skia.Color(int(c[0]), int(c[1]), int(c[2]), int(max(0, min(1, a)) * 255)))
    if stroke: p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke); p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    if dash: p.setPathEffect(skia.DashPathEffect.Make(dash, 0))
    return p
def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def fade(t, t0, d=0.25): return ease((t - t0) / d)
def pop(t, t0, d=0.22):
    x = (t - t0) / d
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    return 1 + 0.18 * math.sin(math.pi * x) if x > 0.5 else ease(x * 2)

class Frame:
    def __init__(s, cv): s.cv = cv; s.items = []
    def text(s, txt, cx, cy, size, col, al=1.0, tf=None, tag="", scale=1.0):
        if al <= 0.01 or not txt or scale <= 0.01: return None
        f = skia.Font(tf or TF_LAB, size * scale); w = f.measureText(txt); m = f.getMetrics()
        cap = -m.fAscent * 0.72; x = cx - w / 2; y = cy + cap / 2; sw = max(3.0, size * scale * 0.10)
        bb = (x - sw, y - cap - sw, x + w + sw, y + 0.22 * size * scale + sw)
        s.items.append(dict(tag=tag, txt=txt, bb=bb))
        s.cv.drawString(txt, x + 3, y + 5, f, P((0, 0, 0), 0.6 * al, blur=6))
        s.cv.drawString(txt, x, y, f, P((10, 12, 20), al, stroke=sw * 2))
        s.cv.drawString(txt, x, y, f, P(col, al)); return bb

def draw_greenland_flag(cv, pa, al=1.0):
    """Greenland's flag (Erfalasorput) clipped INSIDE the Greenland shape: white over red, counter-changed disc."""
    b = pa.computeTightBounds(); h = b.height(); cxm = (b.left() + b.right()) / 2; cym = (b.top() + b.bottom()) / 2
    cv.save(); cv.clipPath(pa, doAntiAlias=True)
    cv.drawRect(skia.Rect(b.left() - 2, b.top() - 2, b.right() + 2, cym), P(WHITE, al))
    cv.drawRect(skia.Rect(b.left() - 2, cym, b.right() + 2, b.bottom() + 2), P(GL_RED, al))
    r = h / 3; ccx = cxm - 0.06 * b.width()
    cv.save(); cv.clipRect(skia.Rect(ccx - r - 1, cym - r - 1, ccx + r + 1, cym)); cv.drawCircle(ccx, cym, r, P(GL_RED, al)); cv.restore()
    cv.save(); cv.clipRect(skia.Rect(ccx - r - 1, cym, ccx + r + 1, cym + r + 1)); cv.drawCircle(ccx, cym, r, P(WHITE, al)); cv.restore()
    cv.restore()
    cv.drawPath(pa, P((10, 12, 20), 0.9 * al, stroke=2.2))

# ---------------------------------------------------------------- scene state
def state(t):
    """returns camera view, greenland progress (0=Mercator spot, 1=on Africa)"""
    k = line_at(t)
    s3 = tw("L03", "slide"); e4 = TL["L04"][1]
    prog = ease((t - s3) / (e4 - s3)) if t >= s3 else 0.0
    zin0 = TL["L04"][0]; zin1 = TL["L05"][0]
    v = lerpv(V_WORLD, V_AFR, (t - zin0) / (zin1 - zin0)) if t >= zin0 else V_WORLD
    # L08: camera returns + Greenland slides back up (loop to the opening frame)
    b0 = tw("L08", "Yet"); b1 = TL["L08"][1] - 0.6
    if t >= b0:
        u = (t - b0) / (b1 - b0); prog = 1 - ease(u); v = lerpv(V_AFR, V_WORLD, u)
    return v, prog

NUM_Y, TOP_Y = 225, 225
def draw_frame(cv, t):
    fr = Frame(cv); k = line_at(t)
    cv.clear(skia.Color(*OCEAN))
    v, prog = state(t); M = mat(v)
    def tp(path): p = skia.Path(path); p.transform(M); return p
    po = tp(P_OTHER); pa = tp(P_AFR)
    # Mercator stretch: latitude lines (L02 only)
    gal = fade(t, TL["L02"][0]) * (1 - fade(t, TL["L03"][0]))
    if gal > 0:
        for lat in (0, 20, 40, 60, 80):
            _, y = merc(0, lat); yy = M.mapXY(0, y).fY
            cv.drawLine(0, yy, W, yy, P((150, 175, 215), 0.55 * gal, stroke=2.5))
    cv.drawPath(po, P(LAND))
    afr_hi = 1.0
    if TL["L06"][0] - 0.1 <= t < TL["L07"][1]:
        afr_hi = 1.0 + 0.12 * math.sin((t - TL["L06"][0]) * 6)
    cv.drawPath(pa, P(tuple(min(255, c * afr_hi) for c in AFR)))
    # equator (L03)
    eal = fade(t, tw("L03", "equator") - 0.15) * (1 - fade(t, TL["L04"][0] + 0.4))
    if eal > 0:
        _, y = merc(0, 0); yy = M.mapXY(0, y).fY
        cv.drawLine(0, yy, W, yy, P(YEL, eal, stroke=5, dash=[22, 14]))
        fr.text("EQUATOR", 230, yy - 40, 50, YEL, eal, tag="lab")
    # ghost of Mercator Greenland once it moves
    if prog > 0.02:
        cv.drawPath(tp(gl_path(0)), P(WHITE, 0.55 * min(1, prog * 3), stroke=3, dash=[14, 10]))
    gp = tp(gl_path(prog)); draw_greenland_flag(cv, gp)
    gb = gp.computeTightBounds(); ab = pa.computeTightBounds()
    fr.gl_bb = (gb.left(), gb.top(), gb.right(), gb.bottom())
    # ---------------- labels / numbers: ONE essential thing per shot
    if k == "L01" or (k == "L08" and t >= TL["L08"][1] - 0.6):
        al = 1.0 if k == "L08" else fade(t, -1)
        fr.text("SAME SIZE?", W / 2, TOP_Y, 120, YEL, tf=TF_NUM, tag="big", al=al)
    if k == "L01" or (k == "L08" and t >= TL["L08"][1] - 0.6):
        fr.text("GREENLAND", (gb.left() + gb.right()) / 2, gb.bottom() + 42, 54, WHITE, tag="lab", al=fade(t, tw("L01", "Greenland") - 0.1) if k == "L01" else 1)
        fr.text("AFRICA", (ab.left() + ab.right()) / 2 - 30, (ab.top() + ab.bottom()) / 2 - 120, 64, WHITE, tag="lab", al=fade(t, tw("L01", "Africa") - 0.1) if k == "L01" else 1)
    if k == "L02":
        fr.text("MERCATOR", W / 2, TOP_Y - 20, 108, WHITE, tf=TF_NUM, tag="big", al=fade(t, tw("L02", "Mercator") - 0.1))
    if k in ("L03", "L04"):
        lab = "REAL SIZE" if (k == "L04" and t >= tw("L04", "real") - 0.1) else "SHRINKING..." if (k == "L04") else None
        if k == "L03": fr.text("GREENLAND", W / 2, TOP_Y, 110, WHITE, tf=TF_NUM, tag="big", al=fade(t, tw("L03", "Greenland") - 0.1))
        if lab: fr.text(lab, W / 2, TOP_Y, 110, YEL if lab == "REAL SIZE" else WHITE, tf=TF_NUM, tag="big", scale=pop(t, tw("L04", "real") - 0.1) if lab == "REAL SIZE" else 1)
    if k == "L05":
        fr.text("GREENLAND", W / 2, TOP_Y - 20, 70, WHITE, tag="sub", al=fade(t, TL["L05"][0]))
        fr.text("2.2M km²", W / 2, TOP_Y + 115, 130, WHITE, tf=TF_NUM, tag="big", scale=pop(t, tw("L05", "2.2") - 0.1))
    if k == "L06":
        fr.text("AFRICA", W / 2, TOP_Y - 20, 70, AFR, tag="sub", al=fade(t, TL["L06"][0]))
        fr.text("30.4M km²", W / 2, TOP_Y + 115, 130, WHITE, tf=TF_NUM, tag="big", scale=pop(t, tw("L06", "30.4") - 0.1))
    if k == "L07" or (k == "L08" and t < tw("L08", "Yet") - 0.05):
        t14 = tw("L07", "14×")
        if t >= t14 - 0.1 or k == "L08":
            fr.text("14×", W / 2, TOP_Y + 70, 210, YEL, tf=TF_NUM, tag="big", scale=pop(t, t14 - 0.1) if k == "L07" else 1)
        if k == "L07" and t >= tw("L07", "bigger") - 0.1:
            fr.text("BIGGER", W / 2, TOP_Y + 245, 60, WHITE, tag="sub")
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
    if t > TL[k][1] + GAP * 0.6: return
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
    from PIL import Image, ImageDraw
    w, h = int(W * scale), int(HH * scale); rows = (len(frames) + cols - 1) // cols
    im = Image.new("RGB", (cols * w + (cols + 1) * 8, rows * (h + 30) + 48), (20, 20, 20)); d = ImageDraw.Draw(im); d.text((10, 10), title, fill=WHITE)
    for i, (a, t) in enumerate(zip(frames, ts)):
        r, c = divmod(i, cols); im.paste(Image.fromarray(a).resize((w, h)), (8 + c * (w + 8), 48 + r * (h + 30)))
        d.text((8 + c * (w + 8), 48 + r * (h + 30) + h + 4), f"t={t:.2f}s {line_at(t)}", fill=(220, 220, 220))
    im.save(out, quality=88)
def sample_times(n=12): return [0.4 + i * (TOTAL - 0.8) / (n - 1) for i in range(n)]
def overlaps(a, b, pad=0): return not (a[2] + pad <= b[0] or b[2] + pad <= a[0] or a[3] + pad <= b[1] or b[3] + pad <= a[1])

def preflight():
    errs, warns = [], []
    if not (40 <= TOTAL <= 43.5): errs.append(f"length {TOTAL:.2f}s outside 40-43.5")
    nw = sum(len(v.split()) for v in LINES.values()); sp = sum(TL[k][1] - TL[k][0] for k in KEYS); wpm = nw / sp * 60
    if not (135 <= wpm <= 165): warns.append(f"speech rate {wpm:.0f} wpm")
    for i in range(int(TOTAL * 5)):
        t = i / 5; s, fr = surface_frame(t)
        x0, y0, x1, y1 = fr.gl_bb
        if x0 < 0 or x1 > W or y0 < 150 or y1 > 1420: errs.append(f"t={t:.1f} Greenland shape cropped/outside map area {tuple(round(v) for v in fr.gl_bb)}")
        for it in fr.items:
            a = it["bb"]
            if a[0] < SAFE[0] or a[2] > SAFE[2] or a[1] < SAFE[1] or a[3] > SAFE[3]: errs.append(f"t={t:.1f} '{it['txt']}' outside safe area")
            if it["tag"] != "cap" and overlaps(a, RAIL): errs.append(f"t={t:.1f} '{it['txt']}' under right rail")
        tx = fr.items
        for i1 in range(len(tx)):
            for i2 in range(i1 + 1, len(tx)):
                A, B = tx[i1], tx[i2]
                if A["tag"] == B["tag"] == "cap": continue
                if overlaps(A["bb"], B["bb"], -6): errs.append(f"t={t:.1f} overlap '{A['txt']}' x '{B['txt']}'")
            if tx[i1]["tag"] in ("big", "sub") and overlaps(tx[i1]["bb"], fr.gl_bb, -8): errs.append(f"t={t:.1f} '{tx[i1]['txt']}' covers Greenland")
    errs = list(dict.fromkeys(errs))
    ts = sample_times(); frames = [to_rgb(surface_frame(t)[0]) for t in ts]
    os.makedirs(f"{H}/build", exist_ok=True)
    contact(frames, ts, f"{H}/build/preflight_12up.jpg", title=f"PREFLIGHT total={TOTAL:.2f}s wpm={wpm:.0f}")
    rep = dict(ok=not errs, total=TOTAL, wpm=round(wpm, 1), n_errors=len(errs), errors=errs[:80], warnings=warns, timeline=TL)
    json.dump(rep, open(f"{H}/build/preflight.json", "w"), indent=1)
    import collections, re as _re
    kinds = collections.OrderedDict()
    for e in errs:
        m = _re.match(r"t=([\d.]+) (.*?)( \(.*)?$", e); key = _re.sub(r"\(.*\)", "", m.group(2)) if m else e
        kinds.setdefault(key, []).append(m.group(1) if m else "")
    print(json.dumps({k: rep[k] for k in ("ok", "total", "wpm", "n_errors", "warnings")}))
    for key, tt in kinds.items(): print(f"  ERR {key} @ t={tt[0]}..{tt[-1]} ({len(tt)}x)")
    return rep

def render():
    os.makedirs(f"{H}/build", exist_ok=True); vid = f"{H}/build/video.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{HH}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", vid], stdin=subprocess.PIPE)
    for i in range(int(math.ceil(TOTAL * FPS))):
        s, _ = surface_frame(i / FPS); p.stdin.write(to_rgb(s).tobytes())
    p.stdin.close(); p.wait()
    B = f"{H}/build"
    json.dump(dict(ep=H, total=TOTAL, lines=TL), open(f"{B}/timeline.json", "w"))
    sfx = [[0.05, "whoosh", -30], [tw("L03", "slide"), "whooshL", -8], [tw("L04", "real") - 0.05, "ding", -6],
           [tw("L05", "2.2") - 0.05, "popb", -24], [tw("L06", "30.4") - 0.05, "popb", -24], [tw("L07", "14×") - 0.05, "ding", -6], [tw("L08", "Yet"), "whooshL", -10]]
    json.dump(sfx, open(f"{B}/sfx.json", "w"))
    json.dump({"file": "/workspace/next6/bgm/loop75-b.wav", "start": 0.0, "tempo": 1.0, "db": -15, "duck": -4, "mixer": "v2", "seed": 7, "beat_snap": False}, open(f"{B}/music.json", "w"))
    subprocess.run(["/usr/bin/python3", "/workspace/next6/eng_test/remake/geo3d/mixkit.py", B], check=True)
    out = f"{H}/{EP['slug']}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", f"{B}/mix.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
                    "-ar", "48000", "-t", str(TOTAL), "-movflags", "+faststart", out], check=True)
    print("OUT", out)

def sheet():
    out = f"{H}/{EP['slug']}.mp4"; ts = sample_times(); frames = []
    for t in ts:
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", out, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
        frames.append(np.frombuffer(r.stdout, np.uint8).reshape(HH, W, 3))
    contact(frames, ts, f"{H}/{EP['slug']}_contact12.jpg", title=f"{EP['slug']} FINAL {TOTAL:.2f}s"); print("SHEET")

def thumb():
    from PIL import Image
    s = skia.Surface(W, HH); cv = s.getCanvas(); fr = Frame(cv); cv.clear(skia.Color(*OCEAN))
    M = mat(view(-62, 62, 84, -37))
    def tp(path): p = skia.Path(path); p.transform(M); return p
    cv.drawPath(tp(P_OTHER), P(LAND)); cv.drawPath(tp(P_AFR), P(AFR))
    cv.drawPath(tp(gl_path(0)), P(WHITE, 0.8, stroke=4, dash=[16, 10]))
    draw_greenland_flag(cv, tp(gl_path(1)))
    fr.text("REAL SIZE?", W / 2, 215, 140, YEL, tf=TF_NUM)
    os.makedirs(f"{H}/thumb", exist_ok=True)
    Image.fromarray(to_rgb(s)).convert("RGB").save(f"{H}/thumb/thumb_{EP['slug']}.jpg", quality=92); print("THUMB")

if __name__ == "__main__":
    a = sys.argv[1:]
    if "--preflight" in a: sys.exit(0 if preflight()["ok"] else 2)
    if "--render" in a: render()
    if "--sheet" in a: sheet()
    if "--thumb" in a: thumb()
    if "--frame" in a:
        from PIL import Image
        for tt in a[a.index("--frame") + 1].split(","): Image.fromarray(to_rgb(surface_frame(float(tt))[0])).save(f"{H}/build/f_{tt}.png")
