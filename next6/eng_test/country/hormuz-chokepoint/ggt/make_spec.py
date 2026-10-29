"""make_spec.py -> episode.json for hormuz-chokepoint (source of truth for the spec; edit here, re-run)."""
import json, copy
K = json.load(open("/workspace/next6/eng_test/country/kourou-rocket/ggt/episode.json"))
GOLD = [255, 214, 45]; TEAL = [45, 245, 175]; RED = [235, 65, 50]; BLUE = [45, 135, 255]; NAVY = [10, 18, 34]; WHITE = [255, 255, 255]
def pill(text, x, y, fg=WHITE, border=GOLD, size=44, **k):
    d = dict(text=text, x=x, y=y, size=size, fg=fg, bg=NAVY, border=border, pad_x=24, pad_y=10); d.update(k); return d
def lab(beat, txt, scr, to, t0, t1, word=None, cap=0.030, bend=-0.18, off=(0, -14), w=5, head=18, tilt=-4.0):
    kw = dict(cap=cap, tilt=tilt, arrow=dict(to=to, off=list(off), bend=bend, w=w, head=head))
    if word: kw.update(word=list(word), beat_end=f"={t1}" if not t1.startswith("=") else t1)
    return dict(beat=beat, type="GM.CountryLabel", t0=t0, t1=t1, args=[txt, ["scr", *scr]], kw=kw)
def bignum(beat, txt, scr, size, t0, t1, col, word):
    return dict(beat=beat, type="GM.BigNum", t0=t0, t1=t1, args=[txt, ["scr", *scr], size], kw=dict(col=col, word=list(word), beat_end=f"={t1}", bob=5.0))

OUT_TAIL = [[55.97, 26.48], [56.19, 26.58], [56.41, 26.595], [56.62, 26.47], [56.75, 26.27], [56.88, 26.0], [57.25, 25.5], [57.9, 25.1], [58.8, 24.8]]
S = dict(
 slug="hormuz-chokepoint",
 version="v1.0: photoreal VLCC tanker hero (new hero_lib tanker_vlcc_photoreal_3d) + photo wake/sea, TSS lanes, Gulf exporters, bypass pipelines",
 track="geo", country="IRN", direct_open=True,
 length_why="42s Naro-formula pacing: hook on a supertanker close-up, then step-by-step on-map reveal of the chokepoint",
 opening_style=dict(flag="opens wide on the Gulf + strait and dives straight onto a photoreal supertanker ploughing the outbound lane",
                    focus="Strait of Hormuz: 39 km gap, 20 mb/d, two 2-mile TSS lanes past Oman/Iran, Gulf exporters with no other sea route, Saudi/UAE bypass pipelines",
                    camera="U0 wide Gulf -> tanker hero close-up -> strait gauge -> Gulf -> convoy -> lane tanker close-up -> islands -> Gulf exporters -> pipelines -> strait -> U0"),
 grade=K["grade"], captions_style="ggt", tlk=dict(gaps={}, default_gap=0.05, head=0.0, tail=1.3), lead=-0.08, roll_shapes=[],
 points=dict(QUOIN=[56.52, 26.50], LARAK=[56.36, 26.86], BANDAR=[56.28, 27.18], HORMUZ_IS=[56.46, 27.06], MUSANDAM=[56.33, 26.30],
             GULF_LBL=[52.2, 27.0], RAS_TANURA=[50.25, 26.70], KUWAIT_P=[48.30, 29.0], BASRA=[48.85, 29.65], RAS_LAFFAN=[51.62, 25.98],
             ABQAIQ=[49.68, 25.93], YANBU=[38.10, 24.09], HABSHAN=[53.65, 23.85], FUJAIRAH=[56.36, 25.12], EXIT=[58.8, 24.8],
             KWT_L=[47.6, 29.35], IRQ_L=[47.4, 30.6], QAT_L=[51.2, 25.3], SAU_L=[44.0, 24.6], UAE_L=[54.3, 23.6], IRN_L=[57.0, 27.6], OMN_L=[56.25, 26.05]),
 rings=dict(MUSANDAM_R=dict(iso="OMN", lon=[55.5, 57.0], lat=[25.4, 26.7]), IRN_R=dict(iso="IRN")),
 splines=dict(
   GAP39=dict(pts=["@QUOIN", [56.44, 26.68], "@LARAK"], n_seg=8),
   LANE_OUT=dict(pts=[[55.40, 26.22], [55.73, 26.34]] + OUT_TAIL[:7], n_seg=8),
   LANE_IN=dict(pts=[[57.20, 25.62], [56.97, 26.05], [56.83, 26.36], [56.66, 26.585], [56.43, 26.685], [56.17, 26.675], [55.93, 26.57], [55.67, 26.43], [55.35, 26.30]], n_seg=8),
   SHIP1=dict(pts=[[55.95, 26.47], [56.19, 26.58], [56.41, 26.595], [56.62, 26.47], [56.75, 26.27]], n_seg=12),
   SHIP2=dict(pts=[[56.83, 26.36], [56.66, 26.585], [56.43, 26.685], [56.17, 26.675]], n_seg=12),
   R_TANURA=dict(pts=["@RAS_TANURA", [51.5, 27.0], [53.0, 26.75], [54.4, 26.45], [55.4, 26.25], [55.73, 26.34]] + OUT_TAIL, n_seg=8),
   R_KUWAIT=dict(pts=["@KUWAIT_P", [48.9, 28.5], [50.2, 27.65], [51.8, 27.0], [53.4, 26.65], [54.6, 26.4], [55.4, 26.25], [55.73, 26.34]] + OUT_TAIL[:6], n_seg=8),
   R_BASRA=dict(pts=["@BASRA", [49.25, 29.15], [50.0, 28.35], [51.4, 27.45], [53.2, 26.75], [54.6, 26.4], [55.4, 26.25], [55.73, 26.34]] + OUT_TAIL[:6], n_seg=8),
   R_QATAR=dict(pts=["@RAS_LAFFAN", [52.3, 26.25], [53.6, 26.35], [54.6, 26.32], [55.4, 26.25], [55.73, 26.34]] + OUT_TAIL[:6], n_seg=8),
   PIPE_SA=dict(pts=["@ABQAIQ", [47.6, 25.3], [45.2, 24.75], [42.6, 24.45], [40.2, 24.25], "@YANBU"], n_seg=10),
   PIPE_UAE=dict(pts=["@HABSHAN", [54.6, 24.2], [55.5, 24.6], [56.05, 24.95], "@FUJAIRAH"], n_seg=10),
 ),
)
V = dict(U0=[54.6, 25.6, 1100.0], STRAIT=[56.48, 26.55, 175.0], GULF=[53.3, 26.2, 1000.0], MID=[56.15, 26.2, 470.0], LANES=[56.52, 26.52, 95.0],
         ISL=[56.36, 26.42, 165.0], GULFW=[51.0, 25.3, 1150.0], PIPE=[47.3, 25.8, 2150.0])
S["camera"] = dict(loop=True, views=dict(U0=V["U0"]), start="U0", segs=[
  [0.0, 1.6, [54.6, 25.6, 1080.0], "drift"],
  [1.6, "w:L01:13-0.25", V["STRAIT"], "move"],
  ["w:L01:13-0.25", "b:L01+0.04", [56.48, 26.55, 165.0], "drift"],
  ["b:L01+0.04", "a:L02+1.5", V["GULF"], "move"],
  ["a:L02+1.5", "b:L02+0.04", [53.3, 26.2, 960.0], "drift"],
  ["b:L02+0.04", "a:L03+0.9", V["MID"], "move"],
  ["a:L03+0.9", "b:L03-0.2", [56.15, 26.2, 450.0], "drift"],
  ["b:L03-0.2", "w:L04:9+0.4", V["LANES"], "move"],
  ["w:L04:9+0.4", "b:L04+0.04", [56.52, 26.52, 90.0], "drift"],
  ["b:L04+0.04", "a:L05+0.8", V["ISL"], "move"],
  ["a:L05+0.8", "b:L05+0.04", [56.36, 26.42, 158.0], "drift"],
  ["b:L05+0.04", "a:L06+0.9", V["GULFW"], "move"],
  ["a:L06+0.9", "b:L06+0.04", [51.0, 25.3, 1110.0], "drift"],
  ["b:L06+0.04", "a:L07+0.9", V["PIPE"], "move"],
  ["a:L07+0.9", "b:L07+0.04", [47.3, 25.8, 2080.0], "drift"],
  ["b:L07+0.04", "a:L08+0.7", V["STRAIT"], "move"],
  ["a:L08+0.7", "w:L08:3", [56.48, 26.55, 165.0], "drift"],
  ["w:L08:3", "w:L08:7-0.1", [54.6, 25.6, 1130.0], "move"],
  ["w:L08:7-0.1", "TOT-0.08", "U0", "drift"],
  ["TOT-0.08", "TOT", "U0", "drift"]],
 track=[
  dict(tag="tanker1", t0=0.0, t1=3.0, k=[[0.95, 40.0], [1.6, 36.0], [2.4, 30.0]], rin=0.95, rout=0.9, off=[0.0, -20.0]),
  dict(tag="tanker2", t0="a:L04-0.05", t1="w:L04:7+0.4", k=[["a:L04+0.6", 32.0], ["w:L04:7", 30.0]], rin=0.7, rout=0.8, off=[0.0, -20.0])])
SIZE = dict(close_px=900.0, k_close=30.0, wide_px=110.0, k_wide=600.0)
MATCH = dict(mask_layer="hormuz10_hr", match=[31, 49, 63], match_k=0.8)
A = []
A.append(dict(beat="all", type="GS.DaylightClarityFX", t0=0.0, t1="TOT", kw=dict(alpha=0.12, col=[255, 188, 52], fi=0.01, fo=0.01, tag="clarity")))
# ---- L01 hook: supertanker hero close-up, then the 39 km gap
A.append(dict(beat="L01", type="SeaSurfaceFX", t0=0.0, t1=3.9, kw=dict(tag="sea_ship1", tile_km=22.0, a=0.95, photo="ocean_photo_flat.jpg",
              glint=dict(file="ocean_glint.png", x=0.8, y=0.22, r=0.8, a=0.9), k_full=60.0, k_max=140.0, drift_kmps=[0.03, -0.02], **MATCH)))
A.append(dict(beat="L01", hero="tanker_vlcc_photoreal_3d", as_="Tanker1FX", t0=0.0, t1="b:L01+0.05",
              kw=dict(route="@SHIP1", dur=5.0, tag="tanker1", screen_px=520.0, prog=[[0.0, 0.30], [3.0, 0.36], [5.2, 0.78]], size=SIZE), shows=["tanker", "ship", "oil"]))
A.append(bignum("L01", "1/5", [0.5, 0.115], 170, "on:L01:3", "w:L01:12", GOLD, ["L01", 3]))
A.append(dict(beat="L01", type="GlowSplineFX", as_="GapGaugeFX", class_attrs=dict(phenomenon=True), t0="w:L01:11-0.2", t1="b:L01+0.1",
              kw=dict(spline="@GAP39", col=GOLD, core_w=7.0, glow_w=24.0, head=True, grow=0.6, tag="gap39",
                      halo=dict(col=[255, 200, 40], a=0.3, pulse=0.08, freq=4.0, width=44.0, blur=14), sweep=dict(period=1.0, len=0.2, n=2, col=WHITE, w=12.0, a=0.95)),
              shows=["strait"]))
A.append(bignum("L01", "39 KM", [0.5, 0.2], 165, "on:L01:13", "b:L01+0.1", GOLD, ["L01", 13]))
A.append(dict(beat="L01", type="PayoffRoutesFX", as_="StraitTrafficFX", class_attrs=dict(phenomenon=True), t0="w:L01:8", t1="b:L01+0.1",
              kw=dict(routes=[], riders=[dict(spline="@LANE_IN", file="tanker_vlcc_photoreal_3d.png", px=120, dur=6.0, delay=-2.0 - 2.0 * i, glow=TEAL, loop=True) for i in range(3)],
                      tag="strait_traffic"), shows=["tanker"]))
# ---- L02 the only sea door out of the Persian Gulf
A.append(lab("L02", "STRAIT OF HORMUZ", [0.56, 0.32], "@QUOIN", "on:L02:3", "b:L02-0.05", word=("L02", 3), cap=0.025, bend=0.2, off=(0, -10)))
A.append(lab("L02", "PERSIAN GULF", [0.34, 0.40], "@GULF_LBL", "on:L02:13", "b:L02+0.3", word=("L02", 13), cap=0.026, bend=-0.2))
A.append(dict(beat="L02", type="PayoffRoutesFX", as_="GulfExitFX", class_attrs=dict(phenomenon=True), t0="a:L02+0.05", t1="b:L02+0.05",
              kw=dict(routes=[dict(spline=f"@{r}", col=TEAL, core=5.0, glow=18.0, dur=1.0, delay=0.15 * i) for i, r in enumerate(("R_TANURA", "R_KUWAIT", "R_QATAR"))],
                      riders=[dict(spline=f"@{r}", file="tanker_vlcc_photoreal_3d.png", px=150, dur=4.5, delay=d, glow=TEAL, loop=True)
                              for r, d in (("R_TANURA", -1.0), ("R_TANURA", -3.2), ("R_KUWAIT", -2.0), ("R_KUWAIT", -0.2), ("R_QATAR", -1.5), ("R_QATAR", -3.6))], screen_px=400.0,
                      tag="gulf_exit", label=pill("ONLY SEA DOOR", 540, 250, fg=GOLD, border=TEAL, anim="ee", delay=1.6, gate=True)), shows=["gulf", "tanker", "strait"]))
# ---- L03 20 million barrels a day = 10 supertankers (convoy) + the one archival photo
A.append(dict(beat="L03", type="PayoffRoutesFX", as_="ConvoyFX", class_attrs=dict(phenomenon=True), t0="b:L02-0.1", t1="b:L03+0.2",
              kw=dict(routes=[dict(spline="@R_TANURA", col=TEAL, core=5.0, glow=18.0, dur=0.8)],
                      riders=[dict(spline="@R_TANURA", file="tanker_vlcc_photoreal_3d.png", px=110, dur=10.0, delay=1.0 * i - 10.0 + 0.3, glow=TEAL, loop=True) for i in range(10)],
                      tag="convoy"), shows=["tanker", "oil"]))
A.append(bignum("L03", "20M BARRELS", [0.5, 0.10], 120, "on:L03:4", "b:L03-0.05", GOLD, ["L03", 4]))
A.append(dict(beat="L03", type="PhotoCalloutFX", as_="SupertankerPhotoFX", t0="w:L03:9-0.3", t1="b:L03-0.05",
              kw=dict(photo=dict(file="hormuz_tanker_real.jpg", w=460, h=168, x=540, y=410, circle=False, rim=8, rot=-2.0), tag="tanker_photo",
                      label=pill("10 SUPERTANKERS A DAY", 540, 570, size=42, fg=GOLD, delay=0.0, bob_k=0.3, pad_x=20, pad_y=8)), shows=["tanker", "oil"]))
# ---- L04 two lanes, 3 km each: second tanker hero close-up in the inbound lane, then the lanes
A.append(dict(beat="L04", type="SeaSurfaceFX", t0="b:L03-0.4", t1="w:L04:7+0.6", kw=dict(tag="sea_ship2", tile_km=22.0, a=0.95, photo="ocean_photo_flat.jpg",
              glint=dict(file="ocean_glint.png", x=0.25, y=0.25, r=0.8, a=0.8), k_full=60.0, k_max=140.0, drift_kmps=[-0.03, 0.02], **MATCH)))
A.append(dict(beat="L04", hero="tanker_vlcc_photoreal_3d", as_="Tanker2FX", t0="b:L03-0.4", t1="b:L05",
              kw=dict(route="@SHIP2", dur=9.0, tag="tanker2", screen_px=520.0, prog=[[0.0, 0.18], [3.2, 0.26], [9.0, 0.75]], size=SIZE), shows=["tanker", "ship", "strait"]))
for nm, sp, col, d in (("LaneOutFX", "@LANE_OUT", GOLD, 0.0), ("LaneInFX", "@LANE_IN", TEAL, 0.15)):
    A.append(dict(beat="L04", type="GlowSplineFX", as_=nm, class_attrs=dict(phenomenon=True), t0=f"on:L04:9+{d}", t1="b:L05+0.05",
                  kw=dict(spline=sp, col=col, core_w=6.0, glow_w=22.0, head=False, grow=0.5, tag=nm.lower(),
                          halo=dict(col=col, a=0.22, pulse=0.06, freq=3.5, width=40.0, blur=12), sweep=dict(period=1.4, len=0.12, n=3, col=WHITE, w=11.0, a=0.9)),
                  shows=["lane"]))
A.append(dict(beat="L04", type="PayoffRoutesFX", as_="LaneTrafficFX", class_attrs=dict(phenomenon=True), t0="on:L04:9+0.3", t1="b:L05+0.05",
              kw=dict(routes=[], riders=[dict(spline="@LANE_OUT", file="tanker_vlcc_photoreal_3d.png", px=120, dur=7.0, delay=0.0, glow=GOLD, loop=True),
                                          dict(spline="@LANE_IN", file="tanker_vlcc_photoreal_3d.png", px=120, dur=7.0, delay=2.0, glow=TEAL, loop=True)],
                      tag="lane_traffic", label=pill("2 LANES, 3 KM EACH", 540, 290, fg=GOLD, anim="ee", until=2.1)), shows=["lane", "tanker"]))
# ---- L05 Oman's tip vs Iran's islands + navy base
A.append(dict(beat="L05", type="GS.StateFillFX", t0="on:L05:4-0.1", t1="b:L05-0.05", args=[["@MUSANDAM_R"]],
              kw=dict(col=TEAL, fill_a=0.44, core=5.5, glow=18, stagger=0.0, tag="oman_fill"), shows=["oman"]))
A.append(lab("L05", "OMAN", [0.24, 0.47], "@MUSANDAM", "on:L05:4", "b:L05-0.05", word=("L05", 4), cap=0.032, bend=0.2))
A.append(lab("L05", "IRAN", [0.72, 0.18], "@IRN_L", "on:L05:9", "b:L05-0.05", word=("L05", 9), cap=0.034, bend=-0.2))
A.append(dict(beat="L05", type="SpeedPinsFX", as_="IranPinsFX", t0="on:L05:10", t1="b:L05-0.05",
              kw=dict(tag="iran_pins", stagger=0.5, count=0.01, pins=[
                  dict(at="@LARAK", name="ISLANDS", value=0, fmt="", col=[255, 120, 90], off=[-170, -60], delay=0.0),
                  dict(at="@BANDAR", name="NAVY BASE", value=1, fmt="", col=[255, 120, 90], off=[-170, -40], delay=0.45)], screen_px=300.0),
              shows=["island", "base", "iran"]))
# ---- L06 Kuwait, Iraq, Qatar: no other sea route
for i, (iso, nm, scr, to) in enumerate((("KWT", "KUWAIT", [0.20, 0.32], "@KWT_L"), ("IRQ", "IRAQ", [0.18, 0.12], "@IRQ_L"), ("QAT", "QATAR", [0.30, 0.50], "@QAT_L"))):
    w = (5, 6, 8)[i]
    A.append(dict(beat="L06", type="GS.StateFillFX", t0=f"on:L06:{w}-0.1", t1="b:L06+0.1", args=[[iso]],
                  kw=dict(col=RED, fill_a=0.46, core=5.5, glow=18, stagger=0.0, tag=f"{iso.lower()}_fill"), shows=[nm.lower()]))
    A.append(lab("L06", nm, scr, to, f"on:L06:{w}", "b:L06-0.1", word=("L06", w), cap=0.030, bend=0.18 if i != 2 else -0.18))
A.append(dict(beat="L06", type="PayoffRoutesFX", as_="ExportersFX", class_attrs=dict(phenomenon=True), t0="a:L06+0.3", t1="b:L06+0.1",
              kw=dict(routes=[dict(spline=f"@{r}", col=RED, core=5.0, glow=18.0, dur=0.9, delay=0.25 * i) for i, r in enumerate(("R_KUWAIT", "R_BASRA", "R_QATAR"))],
                      riders=[dict(spline=f"@{r}", file="tanker_vlcc_photoreal_3d.png", px=120, dur=4.2, delay=0.3 + 0.35 * i, glow=[255, 120, 90], loop=True) for i, r in enumerate(("R_KUWAIT", "R_BASRA", "R_QATAR"))],
                      nodes=[dict(at="@QUOIN", col=GOLD, r=60)], tag="exporters", label=pill("ONLY WAY OUT: HORMUZ", 640, 170, fg=GOLD, border=RED, anim="ee", delay=1.0)),
              shows=["tanker", "strait"]))
# ---- L07 bypass pipelines (Saudi East-West to Yanbu, UAE Habshan-Fujairah)
for nm, sp, col, t0, word in (("SaudiPipeFX", "@PIPE_SA", GOLD, "on:L07:0", 0), ("UaePipeFX", "@PIPE_UAE", TEAL, "on:L07:2", 2)):
    A.append(dict(beat="L07", type="GlowSplineFX", as_=nm, class_attrs=dict(phenomenon=True), t0=t0, t1="b:L07+0.05",
                  kw=dict(spline=sp, col=col, core_w=8.0, glow_w=28.0, head=True, grow=0.9, tag=nm.lower(),
                          halo=dict(col=col, a=0.3, pulse=0.08, freq=4.0, width=48.0, blur=14), sweep=dict(period=1.0, len=0.14, n=3, col=WHITE, w=13.0, a=0.95)),
                  shows=["pipeline", "oil"]))
A.append(lab("L07", "SAUDI ARABIA", [0.30, 0.36], "@SAU_L", "a:L07+0.15", "b:L07+0.05", word=("L07", 0), cap=0.026, bend=0.18))
A.append(lab("L07", "UAE", [0.76, 0.40], "@UAE_L", "on:L07:2", "b:L07+0.05", word=("L07", 2), cap=0.028, bend=-0.2))
A.append(dict(beat="L07", type="PayoffRoutesFX", as_="BypassPortsFX", class_attrs=dict(phenomenon=True), t0="on:L07:3", t1="b:L07+0.05",
              kw=dict(routes=[], nodes=[dict(at="@YANBU", col=GOLD, r=54), dict(at="@FUJAIRAH", col=TEAL, r=54)],
                      tag="bypass_ports",
                      label=pill("BYPASS PIPELINES", 540, 330, fg=GOLD, border=TEAL, anim="ee")), shows=["pipeline"]))
A.append(bignum("L07", "3-5M OF 20M", [0.5, 0.10], 110, "on:L07:13", "b:L07-0.05", [255, 120, 90], ["L07", 13]))
# ---- L08 payoff: back to the 39 km gap, then every tanker out of the Gulf, loop to U0
A.append(dict(beat="L08", type="GlowSplineFX", as_="GapGauge2FX", class_attrs=dict(phenomenon=True), t0="a:L08+0.1", t1="w:L08:3+0.3",
              kw=dict(spline="@GAP39", col=GOLD, core_w=7.0, glow_w=24.0, head=True, grow=0.5, tag="gap39b",
                      halo=dict(col=[255, 200, 40], a=0.3, pulse=0.08, freq=4.0, width=44.0, blur=14), sweep=dict(period=1.0, len=0.2, n=2, col=WHITE, w=12.0, a=0.95)),
              shows=["strait"]))
A.append(bignum("L08", "39 KM", [0.5, 0.2], 165, "on:L08:0+0.1", "w:L08:3+0.1", GOLD, ["L08", 0]))
A.append(dict(beat="L08", type="SeaSurfaceFX", t0="b:L07", t1="w:L08:3+0.5", kw=dict(tag="sea_end", tile_km=6.0, a=0.6, k_full=120.0, k_max=400.0)))
A.append(dict(beat="L08", type="PayoffRoutesFX", as_="HormuzPayoffFX", t0="w:L08:7-0.15", t1="TOT+0.5",
              kw=dict(routes=[dict(spline="@R_TANURA", col=TEAL, core=6.5, glow=20.0, dur=0.9), dict(spline="@R_QATAR", col=GOLD, core=6.0, glow=20.0, dur=0.9, delay=0.2)],
                      riders=[dict(spline="@R_TANURA", file="tanker_vlcc_photoreal_3d.png", px=150, dur=3.6, delay=0.1 + 1.2 * i, glow=TEAL, loop=True) for i in range(3)]
                             + [dict(spline="@R_QATAR", file="tanker_vlcc_photoreal_3d.png", px=150, dur=3.0, delay=0.6, glow=GOLD, loop=True)],
                      nodes=[dict(at="@QUOIN", col=GOLD, r=60)], tag="hormuz_payoff",
                      label=pill("1/5 OF WORLD OIL, 39 KM WIDE", 540, 190, fg=GOLD, border=TEAL, anim="ee", dur=0.65, delay=0.25, gate=True)), shows=["tanker", "strait", "oil"]))
for a in A:
    if "as_" in a: a["as"] = a.pop("as_")
    if a.get("type") in ("GlowSplineFX", "PayoffRoutesFX", "SpeedPinsFX", "PhotoCalloutFX") or a.get("hero"):
        a["kw"].setdefault("screen_px", 400.0)
S["actors"] = A
S["qc_closeups"] = dict(tanker1=dict(name="tanker_wake_closeup", t=1.8, crop=700),
                        tanker2=dict(name="lane_tanker_closeup", t="a:L04+1.0", crop=700),
                        convoy=dict(name="convoy_photo_closeup", t="w:L03:11", center=[540, 600], crop=1000),
                        lane_traffic=dict(name="lanes_closeup", t="w:L04:13", center=[540, 700], crop=1000),
                        exporters=dict(name="exporters_closeup", t="w:L06:12", center=[540, 600], crop=1060),
                        hormuz_payoff=dict(name="ending_closeup", t="TOT-0.6", center=[540, 700], crop=1060))
S["decl"] = [["CountryLabel", "label", "strait / gulf / country names on their spoken word (rule K)"],
             ["BigNum", "number", "1/5, 39 km, 20M barrels and 3-5M bypass as big text (rule L3)"]]
S["focus"] = dict(L01="Tanker1FX", L02="GulfExitFX", L03="ConvoyFX", L04="Tanker2FX", L05="IranPinsFX", L06="ExportersFX", L07="SaudiPipeFX", L08="HormuzPayoffFX")
S["hero"] = dict(words="\\b(strait|Hormuz)\\b", actor="GulfExitFX", exempt=["L03", "L04", "L05", "L06", "L07"])
S["payoff"] = dict(line="L08", word=7, tag="hormuz_payoff")
S["places"] = ["Strait of Hormuz", "Persian Gulf", "Oman", "Iran", "Kuwait", "Iraq", "Qatar", "Saudi", "Emirati"]
S["history"] = {}; S["imagery_year"] = 2020
S["caps"] = {
 "L01": ["Why does 1/5 of", "the world's oil squeeze", "through a gap", "just 39 km wide?"],
 "L02": ["This is the", "Strait of Hormuz,", "the only sea door", "out of the Persian Gulf."],
 "L03": ["Every day,", "20 million barrels", "of oil pass through,", "10 supertankers' worth."],
 "L04": ["But tankers can't use", "the whole strait:", "just two lanes,", "each 3 km wide."],
 "L05": ["Those lanes hug", "Oman's tip, right across", "from Iran's islands", "and navy base."],
 "L06": ["And there's no way around:", "Kuwait, Iraq and Qatar", "have no other", "sea route at all."],
 "L07": ["Saudi and Emirati", "pipelines bypass it,", "but carry only a few", "million barrels a day."],
 "L08": ["39 km of water,", "and the world's economy", "rides on every tanker", "passing through."]}
S["cloud_ok"] = dict(world4="NASA Blue Marble NG global base", mideast6="Esri World Imagery Middle East desert haze", hormuz8_hr="Esri Gulf coastal reflectance", hormuz11_hr="Esri strait reflectance")
S["cover_ok"] = dict(hormuz8_hr="wide Gulf + strait frames over mideast6", hormuz11_hr="strait / lane close-ups")
S["layers"] = [["world4", 0, 0, 0], ["arabia5_hr", 2200, 2600, 0.08], ["mideast6", 5000, 5400, 0.08], ["hormuz8_hr", 13300, 16500, 0.08], ["hormuz10_hr", 33500, 36500, 0.08], ["hormuz11_hr", 75000, 90000, 0.08]]
S["blurs"] = []
E_ = copy.deepcopy(K["episode"]); E_["extra_sfx"] = [["w:L08:7", "ding", -4]]; E_["globe"] = []; E_.pop("globe_style", None); E_["music"]["seed"] = 35
S["episode"] = E_
S["thumb"] = dict(text=["39 KM GAP", "20% OF OIL"], hero="Photoreal supertanker close-up in the Strait of Hormuz outbound lane (wake, sea)",
                  t="a:L04+1.0", view=V["U0"], label="Hormuz", why="title: Why 20% of the World's Oil Squeezes Through This 39 km Gap")
json.dump(S, open("episode.json", "w"), indent=1, ensure_ascii=False)
print("actors", len(A))
