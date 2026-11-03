#!/workspace/venv-map/bin/python
"""render_map.py — flat 2D US results map Short (lean, box-free bold text), driven by episode.json + tts/.
modes:  --preflight   (no video; checks layout/safe-area/overlaps/noun-on-screen/length; writes build/preflight.json + 12-up sheet)
        --render      (ONE final render -> build/video.mp4, then mix -> <slug>.mp4)
        --sheet       (12-frame contact sheet from the final mp4)
        --thumb       (vertical thumbnail jpg)"""
import json, math, os, subprocess, sys
import numpy as np
import skia

H = os.environ.get("EP_DIR") or os.path.dirname(os.path.abspath(__file__))
TPL = "/workspace/next6/eng_test/geo_template"
W, HH, FPS = 1080, 1920, 30
FONTS = "/usr/share/fonts/truetype/sand-box/google/Poppins"
TF_NUM = skia.Typeface.MakeFromFile(f"{FONTS}/Poppins-Black.ttf")
TF_LAB = skia.Typeface.MakeFromFile(f"{FONTS}/Poppins-ExtraBold.ttf")
COL = dict(D=(52, 118, 235), R=(230, 60, 60), I=(150, 150, 160), N=(58, 66, 84), UP=(96, 106, 128))
YEL = (255, 214, 40)
SAFE = (40, 150, 1040, 1640)        # x0,y0,x1,y1 — Shorts UI keep-out (top bar, right rail below y~1000 handled per element, bottom bar)
RAIL = (950, 1000, 1080, 1700)      # right action rail
HEAD, GAP, TAIL = 0.15, 0.30, 1.0

EP = json.load(open(f"{H}/episode.json"))
SL = EP["slots"]
CAPS = EP["captions"]
LINES = json.load(open(f"{H}/lines.json"))
KEYS = list(LINES)


# ------------------------------------------------------------------ timeline
def wav_dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout)


def build_timeline():
    t = HEAD; tl = {}
    WJ = json.load(open(f"{H}/tts/words.json")) if os.path.exists(f"{H}/tts/words.json") else {}
    for k in KEYS:
        d = wav_dur(f"{H}/tts/{k}_c.wav"); tl[k] = [t, t + d]; t += d + GAP
    total = round(t - GAP + TAIL, 3)
    tok_t = {}
    for k in KEYS:
        a, b = tl[k]; d = b - a
        ws = WJ.get(k) or []
        s0 = max(0.0, ws[0][0]) if ws else 0.0
        s1 = min(d, ws[-1][1]) if ws else d
        spoken = LINES[k].split()
        wts = [len(w) + 2 for w in spoken]; cum = np.concatenate([[0], np.cumsum(wts)]) / sum(wts)
        out = []; i = 0
        for txt, n in CAPS[k]:
            out.append([txt, a + s0 + cum[i] * (s1 - s0), a + s0 + cum[i + n] * (s1 - s0)]); i += n
        tok_t[k] = out
    return tl, total, tok_t


TL, TOTAL, TOK = build_timeline()


def tok_time(k, txt, nth=0):
    hits = [x for x in TOK[k] if x[0].strip(".,?!").lower() == str(txt).lower()]
    return hits[nth][1] if len(hits) > nth else TL[k][0]


# ------------------------------------------------------------------ geometry
def albers(lon, lat, lon0, lat0, p1, p2):
    r = math.radians
    n = (math.sin(r(p1)) + math.sin(r(p2))) / 2
    C = math.cos(r(p1)) ** 2 + 2 * n * math.sin(r(p1))
    rho = lambda la: math.sqrt(max(0.0, C - 2 * n * math.sin(r(la)))) / n
    th = n * r(lon - lon0)
    return rho(lat) * math.sin(th), rho(lat0) - rho(lat) * math.cos(th)


GJ = json.load(open(f"{TPL}/assets/election/us_states_cb2024_20m.geojson"))
RAW = {}
for f in GJ["features"]:
    st = f["properties"]["stusps"]
    if st == "PR": continue
    if st == "AK": prj = lambda lo, la: albers(lo, la, -154, 50, 55, 65)
    elif st == "HI": prj = lambda lo, la: albers(lo, la, -157, 3, 8, 18)
    else: prj = lambda lo, la: albers(lo, la, -96, 37.5, 29.5, 45.5)
    RAW[st] = [[[prj(lo, la) for lo, la in ring] for ring in poly] for poly in f["geometry"]["coordinates"]]


def _bbox(sts):
    xs = [p[0] for s in sts for poly in RAW[s] for ring in poly for p in ring]
    ys = [p[1] for s in sts for poly in RAW[s] for ring in poly for p in ring]
    return min(xs), min(ys), max(xs), max(ys)


CONUS = [s for s in RAW if s not in ("AK", "HI")]
MAP_BOX = (70, 690, 1000, 1290)   # screen box for the CONUS map
cx0, cy0, cx1, cy1 = _bbox(CONUS)
SC = min((MAP_BOX[2] - MAP_BOX[0]) / (cx1 - cx0), (MAP_BOX[3] - MAP_BOX[1] - 40) / (cy1 - cy0))
OX = (MAP_BOX[0] + MAP_BOX[2]) / 2 - (cx0 + cx1) / 2 * SC
OY = MAP_BOX[1] + 10 + cy1 * SC


def to_screen(st, x, y):
    if st == "AK":
        ax0, ay0, ax1, ay1 = _BB["AK"]; s = SC * 0.36
        return 95 + (x - ax0) * s, MAP_BOX[3] - 15 - (y - ay0) * s
    if st == "HI":
        hx0, hy0, hx1, hy1 = _BB["HI"]; s = SC * 1.0
        return 330 + (x - hx0) * s, MAP_BOX[3] - 10 - (y - hy0) * s
    return OX + x * SC, OY - y * SC


_BB = {"AK": _bbox(["AK"]), "HI": _bbox(["HI"])}
PATHS, CENT = {}, {}
for st, polys in RAW.items():
    pa = skia.Path(); pa.setFillType(skia.PathFillType.kEvenOdd)
    acc = []
    for poly in polys:
        for ring in poly:
            pts = [to_screen(st, x, y) for x, y in ring]
            pa.moveTo(*pts[0])
            for p in pts[1:]: pa.lineTo(*p)
            pa.close(); acc += pts
    PATHS[st] = pa
    b = pa.computeTightBounds(); CENT[st] = ((b.left() + b.right()) / 2, (b.top() + b.bottom()) / 2)
CENT["FL"] = (CENT["FL"][0] + 22, CENT["FL"][1])
MAP_SCREEN = skia.Rect.MakeEmpty()
for p in PATHS.values(): MAP_SCREEN.join(p.computeTightBounds())


# ------------------------------------------------------------------ drawing helpers
def P(c, a=1.0, stroke=0.0, blur=0.0):
    p = skia.Paint(AntiAlias=True, Color=skia.Color(int(c[0]), int(c[1]), int(c[2]), int(max(0, min(1, a)) * 255)))
    if stroke: p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke); p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p


def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def pop(t, t0, d=0.22):
    x = (t - t0) / d
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    return 1 + 0.18 * math.sin(math.pi * x) if x > 0.5 else ease(x * 2) * 1.0


class Frame:
    def __init__(s, cv, probe=False):
        s.cv = cv; s.items = []; s.probe = probe

    def text(s, txt, cx, cy, size, col, al=1.0, tf=None, tag="", scale=1.0, split=None):
        """box-free bold text: dark stroke (10% of size) + soft shadow, centred at (cx, cy baseline-centre)."""
        if al <= 0.01 or not txt: return None
        f = skia.Font(tf or TF_LAB, size * scale); tw = f.measureText(txt); m = f.getMetrics()
        cap = -m.fAscent * 0.72; x = cx - tw / 2; y = cy + cap / 2
        sw = max(3.0, size * scale * 0.10)
        desc = 0.04 if (txt.upper() == txt) else 0.22
        bb = (x - sw, y - cap - sw, x + tw + sw, y + desc * size * scale + sw)
        s.items.append(dict(tag=tag, txt=txt, bb=bb))
        cv = s.cv
        cv.drawString(txt, x + 3, y + 5, f, P((0, 0, 0), 0.6 * al, blur=6))
        cv.drawString(txt, x, y, f, P((10, 12, 20), al, stroke=sw * 2))
        if split:   # two-colour fill (left half / right half)
            cv.save(); cv.clipRect(skia.Rect(x - 5, bb[1] - 5, x + tw / 2, bb[3] + 5)); cv.drawString(txt, x, y, f, P(split[0], al)); cv.restore()
            cv.save(); cv.clipRect(skia.Rect(x + tw / 2, bb[1] - 5, x + tw + 5, bb[3] + 5)); cv.drawString(txt, x, y, f, P(split[1], al)); cv.restore()
        else:
            cv.drawString(txt, x, y, f, P(col, al))
        return bb

    def runs(s, parts, cx, cy, size, al=1.0, tag="", tf=None):
        """one line of differently coloured words, centred."""
        f = skia.Font(tf or TF_LAB, size); sp = f.measureText(" ")
        ws = [f.measureText(t) for t, _ in parts]; tot = sum(ws) + sp * (len(parts) - 1)
        x = cx - tot / 2
        for (t, c), w in zip(parts, ws):
            s.text(t, x + w / 2, cy, size, c, al, tf=tf, tag=tag); x += w + sp


def draw_map(fr, fills, al=1.0, zoom=None, outline_hi=None, hi_al=0.0, dim=1.0):
    cv = fr.cv; cv.save()
    if zoom:
        (zx, zy), k, (tx, ty) = zoom
        if k > 1.001: cv.clipRect(skia.Rect(0, 680, W, 1330))
        cv.translate(tx, ty); cv.scale(k, k); cv.translate(-zx, -zy)
    for st, pa in PATHS.items():
        c = fills.get(st, COL["N"])
        c = tuple(int(v * dim + 14 * (1 - dim)) for v in c)
        cv.drawPath(pa, P(c, al))
    for st, pa in PATHS.items():
        cv.drawPath(pa, P((235, 240, 250), 0.55 * al, stroke=1.3 / (zoom[1] if zoom else 1)))
    if outline_hi and hi_al > 0:
        k = zoom[1] if zoom else 1
        for st in outline_hi:
            cv.drawPath(PATHS[st], P(YEL, 0.55 * hi_al, stroke=14 / k, blur=6 / k))
            cv.drawPath(PATHS[st], P(YEL, hi_al, stroke=5 / k))
    cv.restore()


def map_xy(st, zoom=None):
    x, y = CENT[st]
    if zoom:
        (zx, zy), k, (tx, ty) = zoom; return tx + (x - zx) * k, ty + (y - zy) * k
    return x, y


GRID = dict(cols=29, rows=15, cell=29, gap=3, x0=0, y0=720)
GRID["x0"] = (W - GRID["cols"] * (GRID["cell"] + GRID["gap"]) + GRID["gap"]) / 2


def seat_xy(i):
    c, r = divmod(i, GRID["rows"])
    return GRID["x0"] + c * (GRID["cell"] + GRID["gap"]), GRID["y0"] + r * (GRID["cell"] + GRID["gap"])


def draw_grid(fr, n, col, al, prog, mark=None, mark_al=0.0):
    cv = fr.cv; cs = GRID["cell"]; nfill = int(round(n * ease(prog)))
    for i in range(EP["house_total"]):
        x, y = seat_xy(i)
        c = col if i < nfill else (70, 78, 98)
        cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x, y, x + cs, y + cs), 6, 6), P(c, al))
    if mark and mark_al > 0:
        x, y = seat_xy(mark - 1)
        cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x - 4, y - 4, x + cs + 4, y + cs + 4), 8, 8), P((255, 255, 255), mark_al, stroke=4))
    fr.items.append(dict(tag="grid", txt="", bb=(GRID["x0"], GRID["y0"], W - GRID["x0"], GRID["y0"] + GRID["rows"] * (cs + GRID["gap"]))))


# ------------------------------------------------------------------ scenes
SEN_FILL = {st: COL[p] for st, p in SL["STATE_FILL"].items()}
UP_ORDER = sorted(SL["STATE_FILL"], key=lambda s: CENT[s][0])
FLIP = SL["FLIP_STATES"]
NUM_Y, SUB_Y, TOP_Y = 470, 628, 300


def line_at(t):
    cur = KEYS[0]
    for k in KEYS:
        if t >= TL[k][0] - 0.12: cur = k
    return cur


def senate_fills(t, t0, dur=2.2, prev_for=()):
    out = {}
    for i, st in enumerate(UP_ORDER):
        if t >= t0 + dur * i / max(1, len(UP_ORDER)):
            p = SL["STATE_FILL"][st]
            if st in prev_for: p = SL["STATE_PREV"].get(st, p)
            out[st] = COL[p]
    return out


def draw_frame(cv, t, probe=False):
    fr = Frame(cv, probe)
    k = line_at(t); a, b = TL[k]; sc = EP["scenes"][k]
    g = skia.GradientShader.MakeLinear([(0, 0), (0, HH)], [skia.Color(18, 24, 40), skia.Color(8, 10, 18)])
    cv.drawPaint(skia.Paint(Shader=g))
    yr = "2026" if sc == "next" else str(EP["year"])
    fr.text(f"US MIDTERMS {yr}" if sc != "house_prev" else "US ELECTION 2020", W / 2, 210, 44, (200, 208, 224), tag="header")

    if sc == "hook":
        draw_map(fr, {}, al=0.9, dim=0.8)
        tsp = tok_time(k, "different")
        s = pop(t, a - 0.05)
        split = (COL["D"], COL["R"]) if t >= tsp else None
        fr.text(str(SL["HOUSE_R"]), W / 2, NUM_Y, 230, (255, 255, 255), tf=TF_NUM, tag="num", scale=s, split=split)
        fr.text("HOUSE SEATS", W / 2, SUB_Y, 58, (230, 234, 245), al=ease((t - tok_time(k, "House")) / 0.25), tag="sub")
    elif sc in ("house_prev", "house_now"):
        party = "D" if sc == "house_prev" else "R"
        n = SL["HOUSE_2020_D"] if sc == "house_prev" else SL["HOUSE_R"]
        yrs = "2020" if sc == "house_prev" else "2022"
        tn = tok_time(k, str(n)) if sc == "house_prev" else tok_time(k, str(n))
        draw_map(fr, {}, al=0.18, dim=0.6)
        if t < tn - 0.1:
            fr.text(yrs, W / 2, NUM_Y, 190, (255, 255, 255), tf=TF_NUM, tag="num", scale=pop(t, a - 0.1))
        fr.text(str(n), W / 2, NUM_Y, 210, COL[party], tf=TF_NUM, tag="num", scale=pop(t, tn - 0.1), al=1.0 if t >= tn - 0.1 else 0)
        word = "DEMOCRATS" if party == "D" else "REPUBLICANS"
        fr.text(word, W / 2, SUB_Y, 60, COL[party], tag="sub", al=ease((t - tok_time(k, word.capitalize() if party == "D" else "Republicans")) / 0.25))
        mark_t = tok_time(k, str(SL["HOUSE_MAJ"])) if sc == "house_now" else 1e9
        draw_grid(fr, n, COL[party], 1.0, (t - a - 0.2) / 1.6, mark=SL["HOUSE_MAJ"], mark_al=ease((t - mark_t) / 0.2))
        gy = GRID["y0"] + GRID["rows"] * (GRID["cell"] + GRID["gap"])
        if sc == "house_now":
            fr.text(f"{SL['HOUSE_MAJ']} NEEDED", W / 2, gy + 70, 56, (255, 255, 255), tag="maj", al=ease((t - mark_t) / 0.25))
            tm = tok_time(k, str(SL["HOUSE_MARGIN"]))
            fr.text(f"+{SL['HOUSE_MARGIN']}", 870, NUM_Y - 40, 96, YEL, tf=TF_NUM, tag="plus", scale=pop(t, tm), al=1.0 if t >= tm else 0)
        else:
            fr.text("SEATS", W / 2, gy + 70, 56, (255, 255, 255), tag="maj", al=ease((t - tok_time(k, "seats")) / 0.25))
    elif sc == "senate_map":
        fills = senate_fills(t, a + 0.6, prev_for=())
        draw_map(fr, fills)
        t1 = tok_time(k, str(SL["N_FLIPS"]))
        if t < t1 - 0.1:
            tu = tok_time(k, str(SL["SENATE_UP"]))
            fr.text(str(SL["SENATE_UP"]), W / 2, NUM_Y, 210, (255, 255, 255), tf=TF_NUM, tag="num", scale=pop(t, tu - 0.1), al=1.0 if t >= tu - 0.1 else 0)
            fr.text("SENATE SEATS UP", W / 2, SUB_Y, 58, (230, 234, 245), tag="sub", al=ease((t - a) / 0.3))
        else:
            fr.text(str(SL["N_FLIPS"]), W / 2, NUM_Y, 210, YEL, tf=TF_NUM, tag="num", scale=pop(t, t1 - 0.1))
            fr.text("CHANGED PARTIES", W / 2, SUB_Y, 58, YEL, tag="sub")
            for st in FLIP: draw_map(fr, {}, al=0, outline_hi=[st], hi_al=0.6 + 0.4 * math.sin((t - t1) * 8))
    elif sc == "flip":
        st = FLIP[0]; z = ease((t - a + 0.1) / 0.8); kz = 1 + 1.6 * z
        cx, cy = CENT[st]; tx = 540 * z + cx * (1 - z); ty = 960 * z + cy * (1 - z)
        zoom = ((cx, cy), kz, (tx, ty))
        tto = tok_time(k, SL["FLIP_TO"])
        fills = senate_fills(t, -99, prev_for=() if t >= tto else (st,))
        draw_map(fr, fills, zoom=zoom, outline_hi=[st], hi_al=0.75 + 0.25 * math.sin(t * 7))
        if t >= tto and t < tto + 0.25:
            cv.save(); cv.translate(tx, ty); cv.scale(kz, kz); cv.translate(-cx, -cy)
            cv.drawPath(PATHS[st], P((255, 255, 255), 0.6 * (1 - (t - tto) / 0.25))); cv.restore()
        nm = {"PA": "PENNSYLVANIA"}.get(st, SL["FLIP_NAMES"].upper())
        fr.text(nm, W / 2, NUM_Y - 20, 104, YEL, tf=TF_NUM, tag="num", scale=pop(t, a - 0.05))
        fp, tp = SL["FLIP_FROM"], SL["FLIP_TO"]
        al_f = ease((t - tok_time(k, fp)) / 0.2); al_t = ease((t - tto) / 0.2)
        f = skia.Font(TF_LAB, 54); sp = f.measureText(" ")
        parts = [(fp.upper(), COL[fp[0]], al_f), ("TO", (235, 238, 245), al_t), (tp.upper(), COL[tp[0]], al_t)]
        ws = [f.measureText(p[0]) for p in parts]; x = W / 2 - (sum(ws) + 2 * sp) / 2
        for (tt, c, al), w in zip(parts, ws):
            fr.text(tt, x + w / 2, SUB_Y, 54, c, al=al, tag="sub"); x += w + sp
    elif sc == "senate_total":
        st = FLIP[0] if FLIP else "PA"
        z = 1 - ease((t - a + 0.1) / 0.7); kz = 1 + 1.6 * z
        cx, cy = CENT[st]; zoom = ((cx, cy), kz, (540 * z + cx * (1 - z), 960 * z + cy * (1 - z)))
        draw_map(fr, senate_fills(t, -99), zoom=zoom)
        td = tok_time(k, str(SL["SENATE_D"])); tr = tok_time(k, str(SL["SENATE_R"]))
        fr.text(str(SL["SENATE_D"]), 330, NUM_Y, 200, COL["D"], tf=TF_NUM, tag="numD", scale=pop(t, td - 0.1), al=1.0 if t >= td - 0.1 else 0)
        fr.text(str(SL["SENATE_R"]), 750, NUM_Y, 200, COL["R"], tf=TF_NUM, tag="numR", scale=pop(t, tr - 0.1), al=1.0 if t >= tr - 0.1 else 0)
        fr.text("DEMOCRATS", 330, SUB_Y - 8, 44, COL["D"], tag="subD", al=ease((t - td) / 0.25))
        fr.text("+ INDEPENDENTS", 330, SUB_Y + 46, 34, (225, 230, 240), tag="subD2", al=ease((t - tok_time(k, "independents,")) / 0.25) if True else 0)
        fr.text("REPUBLICANS", 750, SUB_Y - 8, 44, COL["R"], tag="subR", al=ease((t - tr) / 0.25))
    elif sc == "next":
        fade = ease((t - a) / 0.6)
        base = senate_fills(t, -99)
        fills = {s: tuple(int(c * (1 - fade) + n * fade) for c, n in zip(base.get(s, COL["N"]), COL["N"])) for s in PATHS}
        tq = tok_time(k, "Will")
        pul = 0.5 + 0.5 * math.sin((t - tq) * 6) if t >= tq else 0
        draw_map(fr, fills, outline_hi=list(PATHS) if t >= tq else None, hi_al=0.35 * pul)
        fr.text("2026", W / 2, TOP_Y + 10, 120, (255, 255, 255), tf=TF_NUM, tag="year", scale=pop(t, a))
        th = tok_time(k, str(SL["NEXT_HOUSE_UP"])); ts = tok_time(k, str(SL["NEXT_SENATE_UP"]))
        fr.text(str(SL["NEXT_HOUSE_UP"]), 330, NUM_Y + 40, 150, (255, 255, 255), tf=TF_NUM, tag="numH", scale=pop(t, th - 0.1), al=1.0 if t >= th - 0.1 else 0)
        fr.text("HOUSE", 330, SUB_Y + 30, 46, (230, 234, 245), tag="subH", al=ease((t - tok_time(k, "House")) / 0.2))
        fr.text(str(SL["NEXT_SENATE_UP"]), 750, NUM_Y + 40, 150, (255, 255, 255), tf=TF_NUM, tag="numS", scale=pop(t, ts - 0.1), al=1.0 if t >= ts - 0.1 else 0)
        fr.text("SENATE", 750, SUB_Y + 30, 46, (230, 234, 245), tag="subS", al=ease((t - tok_time(k, "Senate")) / 0.2))
    draw_captions(fr, t)
    if EP.get("example"):
        fr.text("EXAMPLE DATA", W / 2, 1320, 64, (255, 80, 80), al=0.85, tag="wm")
    return fr


CAP_Y, CAP_SIZE = 1450, 74


def chunks(k):
    out, cur = [], []
    f = skia.Font(TF_LAB, CAP_SIZE)
    for tok in TOK[k]:
        test = " ".join(x[0] for x in cur + [tok])
        if cur and (f.measureText(test) > 860 or len(cur) >= 4):
            out.append(cur); cur = []
        cur.append(tok)
        if tok[0][-1] in ".?!," and len(cur) >= 2: out.append(cur); cur = []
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
        col = YEL if t0 - 0.04 <= t < max(t1, t0 + 0.12) else (255, 255, 255)
        fr.text(txt, x + w / 2, CAP_Y, CAP_SIZE, col, tag="cap"); x += w + sp


# ------------------------------------------------------------------ outputs
def surface_frame(t, probe=False):
    s = skia.Surface(W, HH); cv = s.getCanvas(); fr = draw_frame(cv, t, probe)
    return s, fr


def to_rgb(s):
    return np.asarray(s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))[:, :, :3]


def contact(frames, ts, out, cols=4, scale=0.25, title=""):
    from PIL import Image, ImageDraw
    w, h = int(W * scale), int(HH * scale)
    rows = (len(frames) + cols - 1) // cols
    im = Image.new("RGB", (cols * w + (cols + 1) * 8, rows * (h + 30) + 8 + 40), (20, 20, 20))
    d = ImageDraw.Draw(im); d.text((10, 10), title, fill=(255, 255, 255))
    for i, (a, t) in enumerate(zip(frames, ts)):
        r, c = divmod(i, cols)
        im.paste(Image.fromarray(a).resize((w, h)), (8 + c * (w + 8), 48 + r * (h + 30)))
        d.text((8 + c * (w + 8), 48 + r * (h + 30) + h + 4), f"t={t:.2f}s {line_at(t)}", fill=(220, 220, 220))
    im.save(out, quality=88)


def sample_times(n=12):
    ts = []
    for k in KEYS:
        a, b = TL[k]; ts += [a + 0.35 * (b - a), a + 0.85 * (b - a)]
    ts = sorted(ts)
    if len(ts) > n: ts = [ts[int(round(i * (len(ts) - 1) / (n - 1)))] for i in range(n)]
    return ts


def overlaps(a, b, pad=0):
    return not (a[2] + pad <= b[0] or b[2] + pad <= a[0] or a[3] + pad <= b[1] or b[3] + pad <= a[1])


def preflight():
    os.makedirs(f"{H}/build", exist_ok=True)
    errs, warns = [], []
    L = EP.get("length") or {"min": 30, "max": 45}
    if not (L["min"] <= TOTAL <= L["max"]): errs.append(f"length {TOTAL:.2f}s outside {L}")
    nwords = sum(len(v.split()) for v in LINES.values()); sp = sum(TL[k][1] - TL[k][0] for k in KEYS)
    wpm = nwords / sp * 60
    if not (130 <= wpm <= 165): warns.append(f"speech rate {wpm:.0f} wpm")
    seen_on_screen = {k: set() for k in KEYS}
    for i in range(int(TOTAL * 10)):
        t = i / 10
        s, fr = surface_frame(t, True)
        k = line_at(t)
        for it in fr.items:
            x0, y0, x1, y1 = it["bb"]
            if it["tag"] != "grid":
                if x0 < SAFE[0] or x1 > SAFE[2] or y0 < SAFE[1] or y1 > SAFE[3]: errs.append(f"t={t:.1f} '{it['txt']}' outside safe area {tuple(round(v) for v in it['bb'])}")
                if overlaps(it["bb"], RAIL) and it["tag"] != "cap": errs.append(f"t={t:.1f} '{it['txt']}' under right rail")
            if it["tag"] not in ("cap",): seen_on_screen[k].add(it["txt"].upper())
        tx = [it for it in fr.items if it["tag"] not in ("grid",)]
        for i1 in range(len(tx)):
            for i2 in range(i1 + 1, len(tx)):
                A, B = tx[i1], tx[i2]
                if A["tag"] == B["tag"] and A["tag"] in ("cap", "sub"): continue
                if overlaps(A["bb"], B["bb"], -6): errs.append(f"t={t:.1f} overlap '{A['txt']}'({A['tag']}) x '{B['txt']}'({B['tag']})")
        gr = [it for it in fr.items if it["tag"] == "grid"]
        for gi in gr:
            for it in tx:
                if overlaps(gi["bb"], it["bb"], -2): errs.append(f"t={t:.1f} '{it['txt']}' overlaps seat grid")
        caps_ = [it for it in fr.items if it["tag"] == "cap"]
        for it in caps_:
            if overlaps(it["bb"], (MAP_SCREEN.left(), MAP_SCREEN.top(), MAP_SCREEN.right(), MAP_SCREEN.bottom()), -4) and EP["scenes"][k] not in ("flip", "senate_total"):
                errs.append(f"t={t:.1f} caption over map")
    # narration noun/number must be on screen during its line
    for k in KEYS:
        scr = " ".join(seen_on_screen[k])
        for txt, n in CAPS[k]:
            w = txt.strip(".,?!")
            if any(ch.isdigit() for ch in w) and w not in scr and w not in ("2020", "2022") :
                errs.append(f"{k}: spoken number '{w}' never shown on screen")
            if w.upper() in ("PENNSYLVANIA", "SENATE", "HOUSE", "DEMOCRATS", "REPUBLICANS") and w.upper() not in scr and not (k == "L02" and w.upper() == "HOUSE"):
                warns.append(f"{k}: noun '{w}' not on screen")
    errs = list(dict.fromkeys(errs))
    ts = sample_times(); frames = [to_rgb(surface_frame(t)[0]) for t in ts]
    contact(frames, ts, f"{H}/build/preflight_12up.jpg", title=f"PREFLIGHT {EP['slug']} total={TOTAL:.2f}s wpm={wpm:.0f}")
    rep = dict(ok=not errs, total=TOTAL, wpm=round(wpm, 1), errors=errs[:60], n_errors=len(errs), warnings=warns, timeline=TL)
    json.dump(rep, open(f"{H}/build/preflight.json", "w"), indent=1)
    print(json.dumps({k: rep[k] for k in ("ok", "total", "wpm", "n_errors", "warnings")}))
    import collections, re as _re
    kinds = collections.OrderedDict()
    for e in errs:
        m = _re.match(r"t=([\d.]+) (.*)", e); key = m.group(2) if m else e
        kinds.setdefault(key, []).append(m.group(1) if m else "")
    for key, tt in kinds.items(): print(f"  ERR {key}  @ t={tt[0]}..{tt[-1]} ({len(tt)}x)")
    return rep


def render():
    os.makedirs(f"{H}/build", exist_ok=True)
    vid = f"{H}/build/video.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{HH}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", vid], stdin=subprocess.PIPE)
    n = int(math.ceil(TOTAL * FPS))
    for i in range(n):
        s, _ = surface_frame(i / FPS); p.stdin.write(to_rgb(s).tobytes())
    p.stdin.close(); p.wait()
    # audio: voice + BGM + SFX via the shared mixkit (same -17 LUFS chain as other episodes)
    B = f"{H}/build"
    json.dump(dict(ep=H, total=TOTAL, lines=TL), open(f"{B}/timeline.json", "w"))
    sfx = [[0.05, "whoosh", -30]]
    for k in KEYS:
        sfx.append([TL[k][0] - 0.05, "whooshL" if EP["scenes"][k] in ("senate_map", "flip", "next") else "popb", -8 if EP["scenes"][k] in ("senate_map", "flip", "next") else -28])
    if FLIP: sfx.append([tok_time([k for k in KEYS if EP["scenes"][k] == "flip"][0], SL["FLIP_TO"]), "ding", -6])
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
    contact(frames, ts, f"{H}/{EP['slug']}_contact12.jpg", title=f"{EP['slug']} FINAL {TOTAL:.2f}s")
    print("SHEET", f"{H}/{EP['slug']}_contact12.jpg")


def thumb():
    from PIL import Image
    s = skia.Surface(W, HH); cv = s.getCanvas(); fr = Frame(cv)
    g = skia.GradientShader.MakeLinear([(0, 0), (0, HH)], [skia.Color(18, 24, 40), skia.Color(8, 10, 18)])
    cv.drawPaint(skia.Paint(Shader=g))
    st = FLIP[0] if FLIP else "PA"
    zoom = ((540, 990), 1.0, (540, 1170))
    draw_map(fr, senate_fills(99, -99), zoom=zoom, outline_hi=FLIP, hi_al=1.0)
    fr.text(str(SL["HOUSE_R"]), W / 2, 470, 330, (255, 255, 255), tf=TF_NUM, split=(COL["D"], COL["R"]))
    fr.text("TWICE?", W / 2, 690, 110, YEL, tf=TF_NUM)
    os.makedirs(f"{H}/thumb", exist_ok=True)
    Image.fromarray(to_rgb(s)).save(f"{H}/thumb/thumb_{EP['slug']}.jpg", quality=92)
    print("THUMB", f"{H}/thumb/thumb_{EP['slug']}.jpg")


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--preflight" in a: sys.exit(0 if preflight()["ok"] else 2)
    if "--render" in a: render()
    if "--sheet" in a: sheet()
    if "--thumb" in a: thumb()
