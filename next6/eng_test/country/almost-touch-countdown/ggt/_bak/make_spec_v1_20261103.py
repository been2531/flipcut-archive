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
 "TRIN": dict(A=[-61.9305, 10.0513], B=[-62.0024, 9.9694], C=[-61.966, 10.0, 26.0], R=[-61.9, 10.2, 300.0], isoA="TTO", isoB="VEN", flagA="Trinidad_and_Tobago", flagB="Venezuela",
              nameA="TRINIDAD", nameB="VENEZUELA", win=(-66.0, 6.0, -58.0, 14.0), km="12 KM", rank="#4", line="L04", num_word="twelve"),
 "ORE":  dict(A=[12.6215, 56.0390], B=[12.6882, 56.0400], C=[12.655, 56.04, 10.5], R=[12.7, 56.2, 280.0], isoA="DNK", isoB="SWE", flagA="Denmark", flagB="Sweden",
              nameA="DENMARK", nameB="SWEDEN", win=(8.0, 53.0, 17.0, 59.5), km="4 KM", rank="#3", line="L05", num_word="four"),
 "SAIB": dict(A=[142.638, -9.367], B=[142.636, -9.331], C=[142.637, -9.35, 13.0], R=[142.6, -9.4, 300.0], isoA="AUS", isoB="PNG", flagA="Australia", flagB="Papua_New_Guinea",
              nameA="SAIBAI (AUSTRALIA)", nameB="PAPUA NEW GUINEA", win=(139.0, -13.0, 146.0, -6.0), km="4 KM", rank="#2", line="L06", num_word="four"),
 "DIOM": dict(A=[-169.01082, 65.7839], B=[-168.94791, 65.76077], C=[-168.985, 65.775, 9.5], R=None, isoA="RUS", isoB="USA", flagA="Russia", flagB="the_United_States",
              nameA="BIG DIOMEDE (RUSSIA)", nameB="LITTLE DIOMEDE (USA)", win=(-179.9, 63.0, -160.0, 69.0), km="3.8 KM", rank="#1", line="L07", num_word="three"),
}
HOP = {("DIOM", "BAB"): (7000, 8.0), ("BAB", "TRIN"): (5000, 7.0), ("TRIN", "ORE"): (5000, 7.8), ("ORE", "SAIB"): (7000, 8.6), ("SAIB", "DIOM"): (5000, 8.2)}   # arcsim.py (+-10 % under camera-smooth limits)
LEAD_OUT, LAND_IN = 1.5, 3.0          # hop starts 1.5 s before the previous line ends, lands 3.0 s into the next line ("Number N: A and B.")
points, R_ = {}, {}
for k, p in SP.items():
    points[k + "_A"] = p["A"]; points[k + "_B"] = p["B"]; points[k + "_C"] = p["C"][:2]
    R_[k + "_RA"] = rings(p["isoA"], *p["win"]); R_[k + "_RB"] = rings(p["isoB"], *p["win"])
RINGS = {kk: {"pts": v} for kk, v in R_.items()}
splines = {k + "_GAP": dict(pts=["@" + k + "_A", "@" + k + "_B"], n_seg=4) for k in SP}
splines["DATELINE"] = dict(pts=[[-168.9769, 65.93], [-168.9769, 65.8], [-168.9769, 65.74], [-168.9769, 65.6]], n_seg=6)
# ---------------------------------------------------------------- timeline gaps so each arc2 hop fits (TLK gaps = silence AFTER a line)
order = ["DIOM", "BAB", "TRIN", "ORE", "SAIB", "DIOM"]
gaps = {"L01": 0.40, "L02": 0.55}
lines_of = {"BAB": "L03", "TRIN": "L04", "ORE": "L05", "SAIB": "L06", "DIOM": "L07"}
for a, b in [("BAB", "TRIN"), ("TRIN", "ORE"), ("ORE", "SAIB"), ("SAIB", "DIOM")]:
    gaps[lines_of[a]] = round(HOP[(a, b)][1] - LEAD_OUT - LAND_IN, 2)
gaps.update({"L07": 0.35, "L08": 0.45})
def V(c): return [c[0], c[1], c[2]]
segs = []
U0 = V(SP["DIOM"]["C"])
# hook hold on Diomede, then hop to #5 during L02
segs.append([0.0, "b:L01-1.0", [U0[0], U0[1], U0[2] * 0.93], "drift"])
segs.append(["b:L01-1.0", "a:L03+%.1f" % LAND_IN, V(SP["BAB"]["C"]), ["arc2", HOP[("DIOM", "BAB")][0]]])
for a, b in [("BAB", "TRIN"), ("TRIN", "ORE"), ("ORE", "SAIB"), ("SAIB", "DIOM")]:
    La = lines_of[a]; Lb = lines_of[b]; ca = SP[a]["C"]
    segs.append(["a:%s+%.1f" % (La, LAND_IN), "b:%s-%.1f" % (La, LEAD_OUT), [ca[0], ca[1], round(ca[2] * 0.9, 2)], "drift"])     # hold: slow 10 % push-in
    segs.append(["b:%s-%.1f" % (La, LEAD_OUT), "a:%s+%.1f" % (Lb, LAND_IN), V(SP[b]["C"]), ["arc2", HOP[(a, b)][0]]])
# #1 Diomede: L07 hold, L08 widen a little for the date line, L09 hold, loop back to U0
segs += [["a:L07+%.1f" % LAND_IN, "b:L07+0.1", [U0[0], U0[1], round(U0[2] * 0.92, 2)], "drift"],
         ["b:L07+0.1", "a:L08+1.6", [-168.99, 65.772, 12.5], "move"],
         ["a:L08+1.6", "b:L08+0.2", [-168.99, 65.772, 12.0], "drift"],
         ["b:L08+0.2", "TOT-1.6", [-168.99, 65.772, 11.4], "drift"],
         ["TOT-1.6", "TOT-0.08", "U0", "move"], ["TOT-0.08", "TOT", "U0", "drift"]]
# ---------------------------------------------------------------- layers (s thresholds at each layer's latitude; z8 <= ~300 km, z10 <= ~90-110 km, close layers per extent)
def L(name, lat, km_on, km_full): return [name, round(s_of(lat, km_on)), round(s_of(lat, km_full)), 0.08]
layers = [["world4", 0, 0, 0],
          L("bab8_c", 12.7, 330, 280), L("bab10_c", 12.6, 110, 95), L("bab12_c", 12.6, 52, 48),
          L("trin8_c", 10.2, 330, 280), L("trin10_c", 10.1, 110, 95), L("trin12_s", 10.0, 32, 28),
          L("ore8_c", 56.2, 300, 260), L("ore10_c", 56.0, 90, 78), L("ore13_c", 56.04, 12.0, 11.0),
          L("saib8_c", -9.4, 330, 280), L("saib10_c", -9.4, 110, 95), L("saib13_c", -9.35, 15.0, 14.0),
          L("bering7_hr", 65.8, 600, 520), L("bering10_hr", 65.8, 200, 170), L("diom13_s", 65.775, 11.0, 10.2)]
layers.sort(key=lambda l: l[1])
# ---------------------------------------------------------------- actors
A = []
GOLD = [255, 214, 40]
def gap_fx(k, t0, t1, tag):
    return dict(beat=SP[k]["line"] if k != "DIOM" else "L01", type="ClipGlowSplineFX", t0=t0, t1=t1, as_="GapFX",
                kw=dict(spline="@%s_GAP" % k, col=[255, 232, 60], core_w=6.0, glow_w=22.0, head=True, grow=0.5, tag=tag,
                        halo=dict(col=[255, 214, 45], a=0.26, pulse=0.08, freq=4.0, width=40.0, blur=14),
                        sweep=dict(period=1.0, len=0.22, n=2, col=[255, 255, 255], w=9.0, a=0.9), screen_px=330.0), shows=["gap", "kilometers"])
def bignum(txt, t0, t1, word, y=0.13, size=130, beat=None):
    return dict(beat=beat or word[0], type="GM.BigNum", t0=t0, t1=t1, args=[txt, ["scr", 0.5, y], size], kw=dict(col=GOLD, word=word, beat_end="=" + t1 if not t1.startswith("=") else t1, bob=5.0))
def label(txt, pos, t0, t1, to, beat, word=None, tilt=-3.0):
    kw = dict(cap=0.026, tilt=tilt, stagger=0.03, arrow=dict(to=to, off=[0, -8], bend=-0.2, w=5, head=18))
    if word: kw["word"] = word
    kw["beat_end"] = "=" + t1
    return dict(beat=beat, type="GM.CountryLabel", t0=t0, t1=t1, args=[txt, ["scr", pos[0], pos[1]]], kw=kw)
def cutout(k, side, t0, t1, beat):
    p = SP[k]; iso = p["isoA"] if side == "A" else p["isoB"]; fl = p["flagA"] if side == "A" else p["flagB"]
    return dict(beat=beat, type="gt.Cutout", t0=t0, t1=t1, args=["@%s_R%s" % (k, side)],
                kw=dict(tex="flag:" + fl, thick=6, lift=10, edge=[255, 255, 255], minarea=0.0005, tag="cut_%s_%s" % (k.lower(), side.lower())), shows=[iso.lower()])
# hook (first 2 s): Diomede gap glowing + 3.8 KM slammed on 'Three' (ref 8B8n6ULL_aY @0-6 s claim/tease; GGT R1/R2 weird thing by 2-3 s)
A.append(gap_fx("DIOM", 0.0, "b:L01+0.2", "hook_gap"))
A.append(bignum("3.8 KM", "w:L01:0", "b:L01-0.05", ["L01", 0], beat="L01"))
A.append(dict(beat="L01", type="FlagCardFX", t0="w:L01:6-0.1", t1="b:L01+0.2", args=["flag_rus.png", ["scr", 210, 640]], kw=dict(tag="hook_flag_rus", wpx=150)))
A.append(dict(beat="L01", type="FlagCardFX", t0="w:L01:8-0.1", t1="b:L01+0.2", args=["flag_usa.png", ["scr", 870, 640]], kw=dict(tag="hook_flag_usa", wpx=150)))
# L02 at the arc peak: world view - 'five neighbors'
A.append(bignum("5", "w:L02:2", "b:L02+0.3", ["L02", 2], y=0.40, size=200, beat="L02"))
for k, nxt in [("BAB", None), ("TRIN", None), ("ORE", None), ("SAIB", None), ("DIOM", None)]:
    p = SP[k]; Ln = p["line"]
    # rank card slammed while the camera descends (ref 8B8n6ULL_aY @7 s 'Number 5 is'; GGT R20 big numbers)
    A.append(bignum(p["rank"], "a:%s+0.0" % Ln, "a:%s+2.2" % Ln, [Ln, 1], y=0.40, size=210, beat=Ln))
    # flag-filled country cut-outs on the satellite as the names are spoken (ref 8B8n6ULL_aY @1-6, 19-30, 37-62 s)
    if k != "DIOM":
        A.append(cutout(k, "A", "w:%s:2-0.1" % Ln, "a:%s+%.1f" % (Ln, LAND_IN + 0.6), Ln))
        A.append(cutout(k, "B", "w:%s:4-0.1" % Ln, "a:%s+%.1f" % (Ln, LAND_IN + 0.6), Ln))
    # measure line + big distance number on the spoken number (ref 8B8n6ULL_aY @15, 30, 56, 70 s; GGT R13 f3DnZlduEoE @94)
    A.append(gap_fx(k, "a:%s+%.1f" % (Ln, LAND_IN - 0.2), "b:%s-%.1f" % (Ln, LEAD_OUT - 0.3), "gap_" + k.lower()))
    A.append(bignum(p["km"], "a:%s+%.1f" % (Ln, LAND_IN + 0.1), "b:%s-%.1f" % (Ln, LEAD_OUT - 0.2), [Ln, 6], beat=Ln))
    # names on pills with arrows (GGT R19) + small flag cards (GGT R16)
    A.append(label(p["nameA"], (0.30, 0.30), "a:%s+%.1f" % (Ln, LAND_IN + 0.3), "b:%s-%.1f" % (Ln, LEAD_OUT), "@%s_A" % k, Ln, tilt=-3.0))
    A.append(label(p["nameB"], (0.70, 0.56), "a:%s+%.1f" % (Ln, LAND_IN + 0.5), "b:%s-%.1f" % (Ln, LEAD_OUT), "@%s_B" % k, Ln, tilt=3.0))
# extra facts
A.append(dict(beat="L05", type="GM.CountryLabel", t0="w:L05:13", t1="b:L05-1.3", args=["400 YEARS OF SHIP TOLLS", ["scr", 0.5, 0.235]],
              kw=dict(cap=0.026, tilt=-2.0, stagger=0.03, word=["L05", 13], beat_end="=b:L05-1.3", arrow=dict(to="@ORE_A", off=[0, -8], bend=-0.25, w=5, head=18))))
A.append(dict(beat="L06", type="GM.CountryLabel", t0="w:L06:18", t1="b:L06-1.3", args=["MAINLAND AUSTRALIA: 140 KM", ["scr", 0.5, 0.88]],
              kw=dict(cap=0.024, tilt=0.0, stagger=0.03, word=["L06", 18], beat_end="=b:L06-1.3")))
# #1 date line + calendars (copied from the verified diomede-islands-fc beats)
A.append(dict(beat="L08", type="ClipGlowSplineFX", t0="w:L08:1", t1="b:L08+0.1", as_="DateLineFX",
              kw=dict(spline="@DATELINE", col=[255, 226, 70], core_w=8.0, glow_w=30.0, head=False, grow=0.75, tag="date_line",
                      halo=dict(col=[255, 200, 40], a=0.34, pulse=0.1, freq=3.6, width=56.0, blur=18),
                      sweep=dict(period=1.6, len=0.16, n=2, col=[255, 255, 235], w=12.0, a=0.95),
                      label=dict(text="INTERNATIONAL DATE LINE", x=540, y=300, size=46, fg=[255, 232, 60], bg=[10, 18, 34], border=[255, 214, 45],
                                 pad_x=24, pad_y=10, anim="ee", dur=0.6, delay=0.25, until=2.6), screen_px=900.0), shows=["line"]))
A.append(dict(beat="L08", type="DayLightSplitFX", t0="w:L08:4", t1="b:L08+0.2", kw=dict(lon=-168.9769, west_col=[255, 206, 140], east_col=[120, 190, 255], a=0.11, tag="daysplit")))
A.append(dict(beat="L08", type="CalendarFlipFX", t0="w:L08:9-0.2", t1="b:L08+0.1", kw=dict(pos=["scr", 815, 520], day0="SAT", sub0="USA", px=200.0, tag="cal_us"), shows=["america"]))
A.append(dict(beat="L08", type="CalendarFlipFX", t0="w:L08:9-0.2", t1="b:L08+0.1",
              kw=dict(pos=["scr", 265, 520], day0="SAT", day1="SUN", sub0="RUSSIA", sub1="RUSSIA", flip_at="=w:L08:13-0.35", px=200.0, tag="cal_ru"), shows=["russian", "day", "ahead"]))
A.append(bignum("ALMOST 1 DAY", "w:L08:13", "b:L08+0.1", ["L08", 13], size=80, beat="L08"))
# loop payoff (GGT R5: held payoff, VO ends before the video, tail loops into frame 0 = same view + same 3.8 KM)
A.append(gap_fx("DIOM", "a:L09+0.0", "TOT+0.5", "payoff"))
A.append(dict(beat="L09", type="PayoffRoutesFX", t0="a:L09+0.0", t1="TOT+0.5",
              kw=dict(routes=[], nodes=[dict(at="@DIOM_C", col=[255, 214, 45], r=60)], tag="payoff_lbl",
                      label=dict(text="3.8 KM", x=540, y=250, size=110, fg=[255, 232, 60], bg=[10, 18, 34], border=[255, 214, 45], pad_x=26, pad_y=10, anim="ee", dur=0.5, delay=1.0, gate=True)),
              shows=["islands", "countries", "kilometers"]))
for e in A:
    if "as_" in e: e["as"] = e.pop("as_"); e["class_attrs"] = dict(phenomenon=True)
# ---------------------------------------------------------------- captions (GGT R18: 2-5 words per chunk, y ~0.70H; digits on screen)
caps = {
 "L01": ["3.8 kilometers.", "That's all that separates", "Russia from America."],
 "L02": ["Here are five neighbors", "that almost touch,", "but never do."],
 "L03": ["#5: Yemen and Djibouti.", "Just 26 km of sea,", "the Gate of Tears,", "splits Arabia from Africa."],
 "L04": ["#4: Venezuela and Trinidad.", "Across the Serpent's Mouth,", "the two coasts are only", "about 12 km apart."],
 "L05": ["#3: Denmark and Sweden.", "Just over 4 km of water,", "and for 400 years, Denmark", "made passing ships", "pay a toll right here."],
 "L06": ["#2: Australia and", "Papua New Guinea.", "Australia's Saibai Island sits", "about 4 km from New Guinea,", "but 140 km from", "the Australian mainland."],
 "L07": ["And #1:", "Russia and America.", "Big and Little Diomede,", "3.8 km apart."],
 "L08": ["The International Date Line", "runs between them,", "so the Russian island is", "almost a day ahead."],
 "L09": ["Two islands, two countries,", "and just 3.8 km."]}
S = {
 "slug": "almost-touch-countdown",
 "version": "v0.1 (2026-11-03): 11/6 Fri countdown 'Countries that almost touch' - storyboard + proxy preflight only (no final render)",
 "track": "geo", "country": "WORLD", "direct_open": True,
 "length_why": "countdown 5->1 across 5 spots: 4 globe hops (arc2, 7-8.6 s each at camera-smooth limits) + holds; ref 8B8n6ULL_aY is 74 s",
 "opening_style": dict(flag="opens ON the #1 answer (Diomede 3.8 km gap glowing + 3.8 KM slam) = loop frame", focus="five closest sea gaps between neighbours",
                       camera="Diomede close -> arc2 hop to each spot (peak 5000-7000 km wide) -> 10 % push-in holds -> back to Diomede = loop"),
 "grade": {"lut": ["ggt2", "ggt", "/workspace/next6/eng_test/research1021/replica/fit/lut_ggt2.json"], "name": "ggt2",
           "preclean": dict(chroma=4.0, sea=0.008, sea_px=40, dither=0.5, land_destripe=0.85, land_src="bmng", land_match=1.0, land_detail=1.0, land_hz_m=1200),
           "sea_match": {"target": [46, 86, 100], "layers": {l[0]: (0.5 if l[0] == "world4" else 1.0) for l in layers}}},
 "captions_style": "ggt", "tts_speed": 1.0,
 "tlk": {"gaps": gaps, "default_gap": 0.05, "head": 0.0, "tail": 1.6},
 "lead": -0.08, "roll_shapes": [],
 "points": points, "rings": RINGS, "splines": splines,
 "camera": {"loop": True, "views": {"U0": U0}, "start": "U0", "auto_hero": False, "segs": segs},
 "actors": A,
 "decl": [["CountryLabel", "label", "country names on pills on their spoken word (rule K / GGT R19)"], ["BigNum", "number", "rank cards #5..#1 and the distances as big numbers (rule L3 / GGT R20)"]],
 "focus": {"L01": "hook_gap", "L02": "BigNum", "L03": "gap_bab", "L04": "gap_trin", "L05": "gap_ore", "L06": "gap_saib", "L07": "gap_diom", "L08": "date_line", "L09": "payoff"},
 "hero": {"words": "\\b(islands|Diomede|gap)\\b", "actor": "GapFX", "exempt": ["L01", "L02", "L03", "L04", "L05", "L06", "L08"]},
 "payoff": {"line": "L09", "word": 6, "tag": "payoff"},
 "places": ["Yemen", "Djibouti", "Venezuela", "Trinidad", "Denmark", "Sweden", "Australia", "Papua New Guinea", "Russia", "America", "Diomede"],
 "history": {}, "imagery_year": 2016, "caps": caps,
 "cloud_ok": {"world4": "NASA Blue Marble NG global base", "bering7_hr": "Arctic snow and sea-ice pack reflectance", "bering10_hr": "Arctic tundra snow reflectance"},
 "sharp_ok": {"diom13_s": "92% open Bering Strait water around the two tiny Diomede islands; Sentinel-2 10 m is the commercial-OK ceiling (no USGS over Russia)",
              "ore13_c": "Oresund close-up: half open water; Sentinel-2 10 m is the commercial-OK ceiling outside US/JP/NL",
              "saib13_c": "Torres Strait shallows + mangrove: low-texture water; Sentinel-2 10 m commercial-OK ceiling"},
 "cover_ok": {l[0]: "regional layer of one countdown spot, feathered over world4/lower layer; camera only enters it over its own spot" for l in layers if l[0] != "world4"},
 "layers": layers, "blurs": [],
 "episode": {"music": {"file": "/workspace/next6/bgm/loop75-a.wav", "start": 0.0, "tempo": 1.0, "db": -15, "duck": -4, "mixer": "v2", "seed": 32, "beat_snap": False},
             "auto_sfx": True, "extra_sfx": [["w:L09:6", "ding", -4]], "vign": 0.2, "auto_flash": False, "build_dir": "build_ggt", "globe": []},
 "thumb": {"text": ["3.8 KM"], "hero": "the two real Diomede islands big with the glowing gap line and the RUS/USA flag cards", "t": 1.2, "view": U0, "label": "Diomede Islands",
           "why": "visual hook = the real gap on satellite + one number (ref 8B8n6ULL_aY thumbnail style: map + flags, minimal text)"},
 "qc_closeups": {"gap_bab": dict(name="bab_closeup", t="a:L03+5.0", center=[540, 760], crop=900), "gap_ore": dict(name="ore_closeup", t="a:L05+5.0", center=[540, 760], crop=900),
                 "date_line": dict(name="dateline_closeup", t="w:L08:8", center=[540, 700], crop=1000), "payoff_lbl": dict(name="ending_closeup", t="TOT-0.6", center=[540, 700], crop=1060)},
}
json.dump(S, open(OUT, "w"), indent=1, ensure_ascii=False)
print("wrote", OUT, "actors", len(A), "segs", len(segs), "gaps", gaps)
print({k: sum(len(r) for r in v) for k, v in R_.items()})
