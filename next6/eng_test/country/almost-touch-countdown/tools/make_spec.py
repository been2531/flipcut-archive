"""make_spec.py -> ../ggt/episode.json for the 11/6 countdown 'Countries that almost touch' (generated; edit here, not the json)."""
import json, math, os, shapefile
from shapely.geometry import shape, box, Polygon, MultiPolygon
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "..", "ggt", "episode.json")
W = 1080
def s_of(lat, km): return W * 6371 * math.cos(math.radians(lat)) / km
# ---------------------------------------------------------------- NE 1:10m rings (coast fit, lesson korea ggt2 #3)
sf = shapefile.Reader("/tmp/ne/ne_10m_admin_0_countries.shp"); F = [f[0] for f in sf.fields[1:]]
REC = {}
for sr in sf.iterShapeRecords():
    d = dict(zip(F, sr.record)); iso = d.get("ADM0_A3") or d.get("ISO_A3")
    REC.setdefault(iso, []).append(shape(sr.shape.__geo_interface__))
def rings(iso, lon0, lat0, lon1, lat1, tol=0.0015, minarea=2e-5):
    g = REC[iso][0]
    for x in REC[iso][1:]: g = g.union(x)
    c = g.intersection(box(lon0, lat0, lon1, lat1)).simplify(tol, preserve_topology=True)
    polys = [c] if isinstance(c, Polygon) else [p for p in getattr(c, "geoms", []) if isinstance(p, Polygon)]
    return [[[round(x, 5), round(y, 5)] for x, y in p.exterior.coords] for p in polys if p.area > minarea]
# ---------------------------------------------------------------- spots (gap end points measured on the 10 m mosaics 2026-11-03)
SP = {
 "BAB":  dict(A=[43.4596, 12.6724], B=[43.3227, 12.4782], C=[43.39, 12.58, 46.0], R=[43.4, 12.8, 300.0], isoA="YEM", isoB="DJI", flagA="Yemen", flagB="Djibouti",
              nameA="YEMEN", nameB="DJIBOUTI", win=(39.5, 8.5, 47.5, 17.5), km="26 KM", rank="#5", line="L03", num_word="twenty-six"),
 "TRIN": dict(A=[-62.0024, 9.9694], B=[-61.9305, 10.0513], C=[-61.966, 10.0, 26.0], R=[-61.9, 10.2, 300.0], isoA="VEN", isoB="TTO", flagA="Venezuela", flagB="Trinidad_and_Tobago",
              nameA="VENEZUELA", nameB="TRINIDAD", win=(-66.0, 6.0, -58.0, 14.0), km="12 KM", rank="#4", line="L04", num_word="twelve"),
 "ORE":  dict(A=[12.6215, 56.0390], B=[12.6882, 56.0400], C=[12.655, 56.04, 10.5], R=[12.7, 56.2, 280.0], isoA="DNK", isoB="SWE", flagA="Denmark", flagB="Sweden",
              nameA="DENMARK", nameB="SWEDEN", win=(8.0, 53.0, 17.0, 59.5), km="4 KM", rank="#3", line="L05", num_word="four"),
 "SAIB": dict(A=[142.638, -9.367], B=[142.636, -9.331], C=[142.637, -9.35, 12.5], R=[142.6, -9.4, 300.0], isoA="AUS", isoB="PNG", flagA="Australia", flagB="Papua_New_Guinea",
              nameA="SAIBAI (AUSTRALIA)", nameB="PAPUA NEW GUINEA", win=(139.0, -13.0, 146.0, -6.0), km="4 KM", rank="#2", line="L06", num_word="four"),
 "DIOM": dict(A=[-169.01082, 65.7839], B=[-168.94791, 65.76077], C=[-168.985, 65.775, 8.5], R=None, isoA="RUS", isoB="USA", flagA="Russia", flagB="the_United_States",
              nameA="BIG DIOMEDE (RUSSIA)", nameB="LITTLE DIOMEDE (USA)", win=(-179.9, 63.0, -160.0, 69.0), km="3.8 KM", rank="#1", line="L07", num_word="three"),
}
ORDER = ["ORE", "SAIB", "DIOM"]   # v5 (2026-11-03 20:20 KST): 3-spot cut for the 40-45 s rule
SP = {k: SP[k] for k in ORDER}
HOP = {pr: (2800, 4.0) for pr in [("DIOM", "ORE"), ("ORE", "SAIB"), ("SAIB", "DIOM")]}   # user 2026-11-03 16:52: hops ~3-4 s; peak 2800 km >= ballistic 0.45*min(D,6000)=2700; /tmp/arcsim: zoom<=4.5 ln/s pan<=5.0 W/s za<=9.0 pa<=4.3
points, R_ = {}, {}
for k, p in SP.items():
    points[k + "_A"] = p["A"]; points[k + "_B"] = p["B"]; points[k + "_C"] = p["C"][:2]
splines = {k + "_GAP": dict(pts=["@" + k + "_A", "@" + k + "_B"], n_seg=4) for k in SP}
splines["DATELINE"] = dict(pts=[[-168.9769, 65.815], [-168.9769, 65.8], [-168.9769, 65.74], [-168.9769, 65.6]], n_seg=6)
# ---------------------------------------------------------------- v2 (2026-11-03 15:40): regional landing R -> zoom into the gap C (ref 8B8n6ULL_aY flags at country scale, then the gap)
import numpy as np
EP = os.path.join(HERE, "..", "ggt"); M3 = "/workspace/next6/eng_test/maps3"
def merc(lon, lat): return math.radians(lon), math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
def unmerc(x, y): return math.degrees(x), math.degrees(2 * math.atan(math.exp(y)) - math.pi / 2)
def s_km(lat, km): return s_of(lat, km)
GAP_Y = 640                                         # gap sits at y=640 px in the regional view (fills + labels above the 1060 px subtitle line)
REGION_KM = dict(BAB=245, TRIN=235, ORE=180, SAIB=205, DIOM=320)   # <= the widest view each z8/z7 plate fully covers
HOLD_R = 0.5                                        # settle at R before the zoom-in
def zoom_T(k):
    return round(max(1.4, 1.875 * math.log(REGION_KM[k] / SP[k]["C"][2]) / 1.9), 1)   # min-jerk peak zoom speed 2.35 ln/s (< 2.6)   # min-jerk peak = 1.875 x mean <= 2.16 ln/s (< 2.6)
def rview(k):
    p = SP[k]; gl = (p["A"][0] + p["B"][0]) / 2; gt_ = (p["A"][1] + p["B"][1]) / 2; s = s_km(gt_, REGION_KM[k])
    x, y = merc(gl, gt_); y -= (880 - (880 if k == "DIOM" else GAP_Y)) / s   # centre BELOW the gap (DIOM: centred - its z13 plate is small)
    lon, lat = unmerc(x, y); return [round(lon, 4), round(lat, 4), float(REGION_KM[k])], s, (x, y)
RV = {k: rview(k) for k in SP}
# ---------------------------------------------------------------- flag-fill windows = R viewport (x +-10 %), top +20 %, bottom at y=1230 px (above the caption band)
for k, p in SP.items():
    (_, _, _), s, (cx, cy) = RV[k]
    x0, x1 = cx - 535 / s, cx + 535 / s; ytop = cy + 875 / s; ybot = cy - (925 - 880) / s   # = the frame (no visible clip edge), bottom above the Shorts caption zone
    lon0, lat1 = unmerc(x0, ytop); lon1, lat0 = unmerc(x1, ybot)
    tol = (lon1 - lon0) / 900
    R_[k + "_RA"] = rings(p["isoA"], lon0, lat0, lon1, lat1, tol=tol, minarea=(lon1 - lon0) ** 2 * 2e-5)
    R_[k + "_RB"] = rings(p["isoB"], lon0, lat0, lon1, lat1, tol=tol, minarea=(lon1 - lon0) ** 2 * 2e-5)
RINGS = {kk: {"pts": v} for kk, v in R_.items()}
# ---------------------------------------------------------------- timeline model (TLK: a:Lk = sum(dur + gap) ; words from tts/words.json)
import wave as _wave, re as _re
LINES = json.load(open(os.path.join(EP, "lines.json"))); KS = list(LINES)
WW = json.load(open(os.path.join(EP, "tts", "words.json")))
def _dur(f):
    with _wave.open(f) as w: return w.getnframes() / w.getframerate()
DUR = {k: _dur(os.path.join(EP, "tts", k + "_c.wav")) for k in KS}
def fw(k, *cands, after=-1):   # index into the ASR word list (Timeline.w indexes tts/words.json, not the text tokens)
    for i, x in enumerate(WW[k]):
        if i > after and _re.sub(r"[^a-z0-9]", "", x[2].lower()) in cands: return i
    raise KeyError((k, cands, [x[2] for x in WW[k]]))
gaps = {k: 0.30 for k in KS[:-1]}
def starts():
    t, o = 0.0, {}
    for k in KS: o[k] = t; t += DUR[k] + gaps.get(k, 0.05)
    return o, t
def wt(k, i): return starts()[0][k] + max(0.0, WW[k][i][0])
def _spot(L, rank, a, b, km):
    iA = fw(L, *a); return dict(L=L, rank=fw(L, *rank), iA=iA, iB=fw(L, *b, after=iA), iK=fw(L, *km, after=iA))
IDX = dict(ORE=_spot("L03", ("three", "3"), ("denmark",), ("sweden",), ("4", "four")),
           SAIB=_spot("L04", ("two", "2"), ("australia",), ("papua",), ("4", "four")),
           DIOM=_spot("L05", ("one", "1"), ("russia",), ("america",), ("3", "38", "three")))
EXW = dict(hook_rus=fw("L01", "russia"), hook_usa=fw("L01", "america"), five=fw("L02", "three", "3"),
           toll=fw("L03", "400", "four", "fourhundred", after=IDX["ORE"]["iK"]), toll_end=len(WW["L03"]) - 1,
           dl=fw("L06", "date"), day=fw("L06", "almost"), flip=fw("L06", "day", after=fw("L06", "almost")), pay=fw("L07", "3", "38", "three"))
print("IDX", IDX, EXW)
for k, d in IDX.items(): SP[k]["line"] = d["L"]
KM_READ = 0.8                                        # the distance number + gap line stay >= 2 s at the close view before the next hop
for _ in range(12):   # solve gaps so each hop gets its simulated minimum duration (lands 0.15 s before name A is spoken)
    changed = False
    prev_ready = max(2.4, wt("L01", fw("L01", "kilometers")) + 0.6)   # hook: gap + 3.8 KM read on frame 0..2.4 s, then fly                 # hook: RUS/USA flag cards read on 'Russia'/'America' before the first hop
    prev_line = "L02"
    for i, k in enumerate(ORDER):
        d = IDX[k]; D = HOP[(["DIOM"] + ORDER)[i], k][1]
        t_land = wt(d["L"], d["iA"]) - 0.15; t_start = t_land - D
        if t_start < prev_ready - 1e-3:
            gl = KS[KS.index(d["L"]) - 1]; gaps[gl] = round(gaps[gl] + (prev_ready - t_start) + 0.02, 2); changed = True; break
        t_z0 = t_land + 0.15 + max(HOLD_R - 0.15, WW[d["L"]][d["iB"]][0] - WW[d["L"]][d["iA"]][0] + 1.05); t_close = t_z0 + zoom_T(k)
        prev_ready = max(t_close + 0.8, t_z0 + 2.55, wt(d["L"], d["iK"]) + KM_READ)   # camera moves start >= 2.5 s apart
    if not changed: break
ST, TOT_EST = starts()
# ---------------------------------------------------------------- camera
def V(c): return [c[0], c[1], c[2]]
U0 = V(SP["DIOM"]["C"])
segs = []
def W_(L, i, off=0.0): return "w:%s:%d%+.2f" % (L, i, off)
def land_anchor(k, x=0.0): d = IDX[k]; return W_(d["L"], d["iA"], -0.15 + x)
def hop_start(k, prevk, x=0.0): d = IDX[k]; return W_(d["L"], d["iA"], -(0.15 + HOP[(prevk, k)][1]) + x)
prevk = "DIOM"
segs.append([0.0, hop_start("ORE", "DIOM"), [U0[0], U0[1], round(U0[2] * 0.93, 3)], "drift"])
for i, k in enumerate(ORDER):
    d = IDX[k]; R0 = RV[k][0]; C = SP[k]["C"]
    if k == "DIOM": C = U0
    segs.append([hop_start(k, prevk), land_anchor(k), R0, ["arc2", HOP[(prevk, k)][0]]])
    o0 = round(max(HOLD_R - 0.15, WW[d["L"]][d["iB"]][0] - WW[d["L"]][d["iA"]][0] + 1.05), 2)
    tz0 = W_(d["L"], d["iA"], o0); tz1 = W_(d["L"], d["iA"], o0 + zoom_T(k))
    SP[k]["oz0"], SP[k]["oz1"] = o0, o0 + zoom_T(k)
    segs.append([land_anchor(k), tz0, [R0[0], R0[1], round(R0[2] * 0.97, 2)], "drift"])
    segs.append([tz0, tz1, V(C), "move"])
    SP[k]["tz0"], SP[k]["tz1"] = tz0, tz1
    if k != "DIOM":
        nk = ORDER[i + 1]; segs.append([tz1, hop_start(nk, k), [C[0], C[1], round(C[2] * 0.92, 2)], "drift"])
    prevk = k
# #1 Diomede after the zoom-in: hold, widen a little for the date line (L08), hold, loop back to U0
segs += [[SP["DIOM"]["tz1"], "b:L05+0.1", [U0[0], U0[1], round(U0[2] * 0.95, 2)], "drift"],
         ["b:L05+0.1", "a:L06+1.6", [-168.99, 65.772, 12.5], "move"],
         ["a:L06+1.6", "b:L06+0.2", [-168.99, 65.772, 12.0], "drift"],
         ["b:L06+0.2", "TOT-1.6", [-168.99, 65.772, 11.4], "drift"],
         ["TOT-1.6", "TOT-0.08", "U0", "move"], ["TOT-0.08", "TOT", "U0", "drift"]]
# ---------------------------------------------------------------- layers: gate each plate by the widest view it fully covers (no plate edge in frame)
def fit_km(name, lon, lat):
    j = json.load(open(f"{M3}/{name}.json")); cx, cy = merc(lon, lat)
    if j["x0"] <= -3.14 and j["x1"] >= 3.14: lim = [540 / 3.0]   # global-ish in x
    den = [cx - j["x0"], j["x1"] - cx, j["ytop"] - cy, cy - j["ybot"]]
    if min(den) <= 0: return 0.0
    s = max(540 / den[0], 540 / den[1], 880 / den[2], 1040 / den[3]); return W * 6371 * math.cos(math.radians(lat)) / s
LAY = {"ORE": ["ore8_c", "ore10_c", "ore13_c"],
       "SAIB": ["saib8_c", "saib10_c", "saib13_c"], "DIOM": ["bering7_hr", "bering10_hr", "diom13_s2"]}
RESMAX = {7: 1400, 8: 760, 10: 190, 12: 60, 13: 26}          # widest view each zoom stays crisp at (~0.7 px/src px)
layers = [["world4", 0, 0, 0]]; LAYER_NOTE = {}
for k, names in LAY.items():
    lat = SP[k]["C"][1]
    for n in names:
        z = json.load(open(f"{M3}/{n}.json"))["z"]
        Rw, Cw = REGION_KM[k], SP[k]["C"][2]
        def _at(u): return (RV[k][0][0] + (SP[k]["C"][0] - RV[k][0][0]) * u, RV[k][0][1] + (SP[k]["C"][1] - RV[k][0][1]) * u)
        f = fit_km(n, *SP[k]["C"][:2])
        if z <= 8: f = min(f, fit_km(n, *RV[k][0][:2]))
        else:
            for _ in range(8):   # the zoom is log-linear: the plate switches on at u = ln(R/on)/ln(R/C); it must cover the frame from there on
                on_ = min(0.93 * f, RESMAX.get(z, 60))
                u = min(1.0, max(0.0, math.log(Rw / on_) / math.log(Rw / Cw))) if on_ < Rw else 0.0
                f2 = min(f, min(fit_km(n, *_at(uu)) for uu in (u, (u + 1) / 2, 1.0)))
                if f2 >= f - 1e-6: break
                f = f2
        
        if z <= 8: f = min(f, fit_km(n, *SP[k]["C"][:2]))
        on = min(0.93 * f, RESMAX.get(z, 60)); full = on * (0.92 if z >= 12 else 0.86)
        if z <= 8 and on < REGION_KM[k] * 1.02: print("WARN", n, "covers only", round(f), "km < region", REGION_KM[k])
        if z >= 12 and on < SP[k]["C"][2] * 1.02: print("WARN", n, "covers only", round(f), "km < close view", SP[k]["C"][2])
        layers.append([n, round(s_of(lat, on)), round(s_of(lat, full)), 0.08]); LAYER_NOTE[n] = (round(on), round(full), round(f))
layers.sort(key=lambda l: l[1])
print("layers", LAYER_NOTE)
# ---------------------------------------------------------------- actors
A = []
GOLD = [255, 214, 40]
def gap_fx(k, t0, t1, tag, shows=("gap", "kilometers")):
    return dict(beat=SP[k]["line"] if tag != "hook_gap" else "L01", type="ClipGlowSplineFX", t0=t0, t1=t1, as_="GapFX",
                kw=dict(spline="@%s_GAP" % k, col=[255, 232, 60], core_w=6.0, glow_w=22.0, head=True, grow=0.5, tag=tag,
                        halo=dict(col=[255, 214, 45], a=0.30, pulse=0.18, freq=3.0, width=40.0, blur=14),
                        sweep=dict(period=0.8, len=0.22, n=2, col=[255, 255, 255], w=9.0, a=0.9), screen_px=330.0), shows=list(shows))
def bignum(txt, t0, t1, word, y=0.13, size=130, beat=None):
    return dict(beat=beat or word[0], type="GM.BigNum", t0=t0, t1=t1, args=[txt, ["scr", 0.5, y], size], kw=dict(col=GOLD, word=word, beat_end="=" + t1, bob=5.0))
def label(txt, pos, t0, t1, to, beat, word, tilt=-3.0, cap=0.026, off=(0, 0)):
    kw = dict(cap=cap, tilt=tilt, stagger=0.03, word=word, beat_end="=" + t1, off=list(off))   # v6b (t797u): plain labels under the flag cards, no leader arrows
    return dict(beat=beat, type="GM.CountryLabel", t0=t0, t1=t1, args=[txt, ["scr", pos[0], pos[1]]], kw=kw)
def cutout(k, side, t0, t1, beat):
    p = SP[k]; iso = p["isoA"] if side == "A" else p["isoB"]; fl = p["flagA"] if side == "A" else p["flagB"]
    return dict(beat=beat, type="gt.Cutout", t0=t0, t1=t1, args=["@%s_R%s" % (k, side)],
                kw=dict(tex="flag:" + fl, thick=0, lift=0, edge=[255, 255, 255], minarea=0.0, tag="cut_%s_%s" % (k.lower(), side.lower())), shows=[iso.lower()])
SHORT = dict(BAB=("YEMEN", "DJIBOUTI"), TRIN=("VENEZUELA", "TRINIDAD"), ORE=("DENMARK", "SWEDEN"), SAIB=("AUSTRALIA", "PAPUA NEW GUINEA"), DIOM=("RUSSIA", "USA"))
for _k, (_a, _b) in SHORT.items():   # name A must be the iA word's country
    pass
STRAIT = {}   # v5: no strait names spoken
def label_pos(k):
    """screen pos of the two name labels at the regional view: on each country's own side of the gap, above the 1060 px line, inside x 120..960"""
    (_, _, _), s, (cx, cy) = RV[k]; out = []
    pts = [merc(*SP[k]["A"]), merc(*SP[k]["B"])]; sx = [540 + (x - cx) * s for x, y in pts]; sy = [880 - (y - cy) * s for x, y in pts]
    mx, my = sum(sx) / 2, sum(sy) / 2
    for i, nm in enumerate(SHORT[k]):
        w = len(nm) * 0.024 * 1920 * 0.78; dx = sx[i] - mx; dy = sy[i] - my; n = math.hypot(dx, dy) or 1.0
        x = sx[i] + dx / n * 220; y = sy[i] + dy / n * 220 - 60
        x = min(max(x, 70 + w / 2), 1010 - w / 2); y = min(max(y, 360), 1000)
        out.append((x, y))
    if abs(out[0][1] - out[1][1]) < 130:   # keep the two pills apart vertically
        hi, lo = (0, 1) if out[0][1] < out[1][1] else (1, 0); out[hi] = (out[hi][0], max(360, out[hi][1] - 70)); out[lo] = (out[lo][0], min(1000, out[lo][1] + 70))
    return [(round(x / 1080, 3), round(y / 1920, 3)) for x, y in out]
PLACE = json.load(open(os.path.join(HERE, "place_off.json"))) if os.path.exists(os.path.join(HERE, "place_off.json")) else {}
# hook (first 2 s): the #1 answer first - Diomede gap glowing + 3.8 KM on 'Three' (ref 8B8n6ULL_aY @0-6 s tease; GGT R1/R2)
A.append(gap_fx("DIOM", 0.0, hop_start("ORE", "DIOM", 0.6), "hook_gap"))
A.append(bignum("3.8 KM", "w:L01:0", hop_start("ORE", "DIOM", 0.4), ["L01", 0], beat="L01"))
A.append(dict(beat="L01", type="FlagCardFX", t0="w:L01:0+0.5", t1=hop_start("ORE", "DIOM", 0.15), args=["flag_rus.png", ["scr", 210, 640]], kw=dict(tag="hook_flag_rus", wpx=150)))
A.append(dict(beat="L01", type="FlagCardFX", t0="w:L01:0+0.7", t1=hop_start("ORE", "DIOM", 0.15), args=["flag_usa.png", ["scr", 870, 640]], kw=dict(tag="hook_flag_usa", wpx=150)))
# L02 during the first climb: 'five neighbors'
A.append(bignum("3", W_("L02", EXW["five"]), W_("L03", IDX["ORE"]["rank"], -0.4), ["L02", EXW["five"]], y=0.40, size=200, beat="L02"))
for i, k in enumerate(ORDER):
    p = SP[k]; d = IDX[k]; Ln = d["L"]; nk = ORDER[i + 1] if i + 1 < len(ORDER) else None
    hs_next = (lambda x: hop_start(nk, k, x)) if nk else None
    z0 = lambda x: W_(Ln, d["iA"], p["oz0"] + x); z1 = lambda x: W_(Ln, d["iA"], p["oz1"] + x)
    # rank card on the spoken rank word while the camera flies in (ref 8B8n6ULL_aY @7, 17, 30, 50, 63 s 'Number N'; GGT R20)
    A.append(bignum(p["rank"], "w:%s:%d" % (Ln, d["rank"]), "w:%s:%d%s" % (Ln, d["iA"], "-0.25" if k == "ORE" else "+0.0"), [Ln, d["rank"]], y=0.15, size=200, beat=Ln))
    # flag-filled countries on the satellite on their spoken names, at country scale (ref 8B8n6ULL_aY @1-6, 19-30, 37-62 s)
    c0 = {"DIOM": 0.9, "ORE": 0.0, "SAIB": 0.3}.get(k, 0.0)
    ce = 0.25 if k == "DIOM" else (-0.45 if k == "ORE" else -0.3)
    # v6 (t796u): real flag cards (fully in frame, normal size, like the RUS/USA hook pair) instead of cropped flag fills
    FL = dict(ORE=("flag_dnk.png", "flag_swe.png"), SAIB=("flag_aus.png", "flag_png.png"), DIOM=("flag_rus.png", "flag_usa.png"))[k]
    c_end = z0(0.0)   # cards fade before the zoom (no box during camera moves)
    A.append(dict(beat=Ln, type="FlagCardFX", t0=W_(Ln, d["iA"], 0.1), t1=c_end, args=[FL[0], ["scr", 210, 640]], kw=dict(tag="flag_%s_a" % k.lower(), wpx=150)))
    A.append(dict(beat=Ln, type="FlagCardFX", t0=W_(Ln, d["iB"], 0.1), t1=c_end, args=[FL[1], ["scr", 870, 640]], kw=dict(tag="flag_%s_b" % k.lower(), wpx=150)))
    po = PLACE.get(k, {})
    pa, pb = label_pos(k)
    A.append(label(SHORT[k][0], po.get("posA", pa), W_(Ln, d["iA"]), z0(0.0), "@%s_A" % k, Ln, [Ln, d["iA"]], tilt=-3.0, cap=0.024, off=po.get("offA", (0, 0))))
    A.append(label(SHORT[k][1], po.get("posB", pb), W_(Ln, d["iB"]), z0(0.0), "@%s_B" % k, Ln, [Ln, d["iB"]], tilt=3.0, cap=0.024, off=po.get("offB", (0, 0))))
    # strait / region name on its spoken word (VO-noun match: 'strait', 'Europe', 'Serpent's Mouth')
    if k in STRAIT:
        sw = fw(Ln, *STRAIT[k][1]); A.append(dict(beat=Ln, type="GM.CountryLabel", t0=W_(Ln, sw), t1=STRAIT[k][2](sw), args=[STRAIT[k][0], ["scr", 0.5, 0.51 if k == "SAIB" else 0.30]],
                 kw=dict(cap=0.030, tilt=-3.0, stagger=0.03, word=[Ln, sw], beat_end="=" + STRAIT[k][2](sw), off=po.get("offS", [0, 0])), shows=["strait", "europe", "mouth"]))
    # measure line + big distance number on the spoken number at the close view (ref 8B8n6ULL_aY @15, 30, 56, 70 s; GGT R13 f3DnZlduEoE @94)
    sh = ("gap", "kilometers", "island", "islands") if k in ("SAIB", "DIOM") else ("gap", "kilometers")
    A.append(gap_fx(k, z0(0.0) if k != "DIOM" else land_anchor("DIOM", 0.1), hs_next(1.2) if nk else "b:L06+0.1", "gap_" + k.lower(), shows=sh))
    A.append(bignum(p["km"], "w:%s:%d" % (Ln, d["iK"]), W_(IDX[nk]["L"], IDX[nk]["rank"], -0.3) if nk else "b:L05+0.05", [Ln, d["iK"]], beat=Ln))   # stays up through the climb (no empty beat)
# extra facts (word-timed, upper band)
A.append(dict(beat="L03", type="GM.CountryLabel", t0=W_("L03", EXW["toll"]), t1=W_("L03", EXW["toll_end"], 0.3), args=["400 YEARS OF SHIP TOLLS", ["scr", 0.5, 0.25]],
              kw=dict(cap=0.026, tilt=-2.0, stagger=0.03, word=["L03", EXW["toll"]], beat_end="=" + W_("L03", EXW["toll_end"], 0.3), off=PLACE.get("TOLL", [0, 0]))))
# #1 date line + calendars (copied from the verified diomede-islands-fc beats)
A.append(dict(beat="L06", type="ClipGlowSplineFX", t0=W_("L06", EXW["dl"]), t1="b:L06+0.1", as_="DateLineFX",
              kw=dict(spline="@DATELINE", col=[255, 226, 70], core_w=8.0, glow_w=30.0, head=False, grow=0.75, tag="date_line",
                      halo=dict(col=[255, 200, 40], a=0.34, pulse=0.1, freq=3.6, width=56.0, blur=18),
                      sweep=dict(period=1.6, len=0.16, n=2, col=[255, 255, 235], w=12.0, a=0.95),
                      screen_px=900.0), shows=["line"]))
# v5b: DayLightSplitFX dropped (tint sat under the text)
A.append(dict(beat="L06", type="CalendarFlipFX", t0=W_("L06", fw("L06", "russian"), -0.2), t1="b:L06+0.1", kw=dict(pos=["scr", 815, 520], day0="SAT", sub0="USA", px=200.0, tag="cal_us"), shows=["america"]))
A.append(dict(beat="L06", type="CalendarFlipFX", t0=W_("L06", fw("L06", "russian"), -0.2), t1="b:L06+0.1",
              kw=dict(pos=["scr", 265, 520], day0="SAT", day1="SUN", sub0="RUSSIA", sub1="RUSSIA", flip_at="=" + W_("L06", EXW["flip"], -0.35), px=200.0, tag="cal_ru"), shows=["russian", "island", "day", "ahead"]))
A.append(dict(beat="L06", type="GM.CountryLabel", t0=W_("L06", EXW["dl"]), t1=W_("L06", fw("L06", "russian"), -0.45), args=["DATE LINE", ["scr", 0.5, 0.21]],
              kw=dict(cap=0.030, tilt=0.0, stagger=0.03, word=["L06", EXW["dl"]], beat_end="=" + W_("L06", fw("L06", "russian"), -0.45)), shows=["line", "date"]))
A.append(bignum("ALMOST 1 DAY", W_("L06", EXW["day"]), "b:L06+0.1", ["L06", EXW["day"]], size=80, beat="L06"))
A.append(bignum("3.8 KM", W_("L07", EXW["pay"]), "TOT+0.5", ["L07", EXW["pay"]], beat="L07"))   # v5b: box-free payoff number (no pill)
# loop payoff on 'three' (GGT R5: held payoff, tail loops into frame 0 = same view + same 3.8 KM)
A.append(gap_fx("DIOM", "b:L06-0.5", "TOT+0.5", "loop_gap", shows=("island", "islands", "countries", "kilometers")))
A.append(dict(beat="L07", type="PayoffRoutesFX", t0=W_("L07", EXW["pay"], -0.1), t1="TOT+0.5",
              kw=dict(routes=[], nodes=[dict(at="@DIOM_C", col=[255, 214, 45], r=60)], tag="payoff_lbl"),
              shows=["islands", "countries", "kilometers"]))
for e in A:
    if "as_" in e: e["as"] = e.pop("as_"); e["class_attrs"] = dict(phenomenon=True)
caps = {
 "L01": ["3.8 kilometers.", "That's all that separates", "Russia from America."],
 "L02": ["Here are three neighbors", "that almost touch,", "but never do."],
 "L03": ["#3.", "Denmark and Sweden,", "about 4 km apart.", "For 400 years,", "Denmark made passing ships", "pay a toll here."],
 "L04": ["#2.", "Australia and Papua New Guinea.", "Australia's Saibai Island sits", "just 4 km from New Guinea."],
 "L05": ["And #1.", "Russia and America.", "Big and Little Diomede,", "3.8 km apart."],
 "L06": ["The date line", "runs between them,", "so the Russian island is", "almost a day ahead."],
 "L07": ["Two islands, two countries,", "just 3.8 km."]}
S = {
 "slug": "almost-touch-countdown",
 "version": "v5 (2026-11-03 20:20 KST): 3-spot countdown cut to 40-45 s", "length": {"min": 40.0, "max": 46.0},
 "track": "geo", "country": "WORLD", "direct_open": True,
 "length_why": "countdown 3->1 across 3 spots: 3 arc2 globe hops (4 s) + regional flag beat + zoom into each gap; house rule 40-45 s",
 "opening_style": dict(flag="opens ON the #1 answer (Diomede 3.8 km gap glowing + 3.8 KM slam) = loop frame", focus="three closest sea gaps between neighbours",
                       camera="Diomede close -> arc2 hop to each spot's regional view (flags + names) -> smooth zoom into the gap (distance) -> back to Diomede = loop"),
 "grade": {"lut": ["ggt2", "ggt", "/workspace/next6/eng_test/research1021/replica/fit/lut_ggt2.json"], "name": "ggt2",
           "preclean": dict(chroma=4.0, sea=0.008, sea_px=40, dither=0.5, land_destripe=0.85, land_src="bmng", land_match=1.0, land_detail=1.0, land_hz_m=1200, land_hz_skip="saib13_c+saib10_c"),
           "sea_match": {"target": [46, 86, 100], "layers": {l[0]: (0.5 if l[0] == "world4" else 1.0) for l in layers}}},
 "captions_style": "ggt",
 "camera_limits": {"arc": {"zoom_v": 4.7, "pan_v": 5.2, "zoom_a": 9.5, "pan_a": 4.6}, "why": "user 2026-11-03 16:52 KST: shorten globe hops to ~3-4 s (tempo first); arc2 hops only, holds/zooms keep t686u limits"},
 "tlk": {"gaps": gaps, "default_gap": 0.05, "head": 0.0, "tail": 1.6},
 "lead": -0.08, "roll_shapes": [],
 "points": points, "rings": RINGS, "splines": splines,
 "camera": {"loop": True, "views": {"U0": U0}, "start": "U0", "auto_hero": False, "segs": segs},
 "actors": A,
 "decl": [["CountryLabel", "label", "country names on pills on their spoken word (rule K / GGT R19)"], ["BigNum", "number", "rank cards #5..#1 and the distances as big numbers (rule L3 / GGT R20)"]],
 "focus": {"L01": "hook_gap", "L02": "BigNum", "L03": "gap_ore", "L04": "gap_saib", "L05": "gap_diom", "L06": "date_line", "L07": "loop_gap"},
 "hero": {"words": "\\b(islands|Diomede|gap)\\b", "actor": "GapFX", "exempt": ["L01", "L02", "L03", "L04", "L06"], "why_exempt": "countdown: the hero (gap) is the subject of each spot's close view only"},
 "payoff": {"line": "L07", "word": EXW["pay"], "tag": "payoff_lbl"}, "tts_speed": 1.0,
 "places": ["Denmark", "Sweden", "Australia", "Papua New Guinea", "Russia", "America", "Diomede"],
 "history": {}, "imagery_year": 2016, "caps": caps,
 "cloud_ok": {"world4": "NASA Blue Marble NG global base", "bering7_hr": "Arctic snow and sea-ice pack reflectance", "bering10_hr": "Arctic tundra snow reflectance"},
 "sharp_ok": {"diom13_s2": "92% open Bering Strait water around the two tiny Diomede islands; Sentinel-2 10 m is the commercial-OK ceiling (no USGS over Russia)",
              "ore13_c": "Oresund close-up: half open water; Sentinel-2 10 m is the commercial-OK ceiling outside US/JP/NL",
              "saib13_c": "Torres Strait shallows + mangrove: low-texture water; Sentinel-2 10 m commercial-OK ceiling"},
 "cover_ok": {l[0]: "regional layer of one countdown spot, feathered over world4/lower layer; camera only enters it over its own spot" for l in layers if l[0] != "world4"},
 "layers": layers, "blurs": [],
 "episode": {"music": {"file": "/workspace/next6/bgm/loop75-a.wav", "start": 0.0, "tempo": 1.0, "db": -15, "duck": -4, "mixer": "v2", "seed": 32, "beat_snap": False},
             "auto_sfx": True, "extra_sfx": [[W_("L07", EXW["pay"]), "ding", -4]], "vign": 0.2, "auto_flash": False, "build_dir": "build_ggt", "globe": []},
 "thumb": {"text": ["3.8 KM"], "hide": ["BigNum"], "hero": "the two real Diomede islands big with the glowing gap line and the RUS/USA flag cards", "t": 1.2, "view": U0, "label": "Diomede Islands",
           "why": "visual hook = the real gap on satellite + one number (ref 8B8n6ULL_aY thumbnail style: map + flags, minimal text)"},
 "qc_closeups": {"gap_saib": dict(name="saib_closeup", t=W_("L04", IDX["SAIB"]["iK"], 0.6), center=[540, 880], crop=900), "gap_ore": dict(name="ore_closeup", t=W_("L03", EXW["toll"], 0.0), center=[540, 880], crop=900),
                 "date_line": dict(name="dateline_closeup", t=W_("L06", EXW["day"]), center=[540, 700], crop=1000), "payoff_lbl": dict(name="ending_closeup", t="TOT-0.6", center=[540, 700], crop=1060)},
}
json.dump(S, open(OUT, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT, "actors", len(A), "segs", len(segs), "gaps", gaps)
print({k: sum(len(r) for r in v) for k, v in R_.items()}); print("gaps", gaps, "est total", round(TOT_EST, 1))
