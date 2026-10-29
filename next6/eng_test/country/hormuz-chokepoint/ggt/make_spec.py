"""make_spec.py -> episode.json for hormuz-chokepoint (source of truth for the spec; edit here, re-run)."""
import json, copy
K = json.load(open("/workspace/next6/eng_test/country/kourou-rocket/ggt/episode.json"))
GOLD = [255, 214, 45]; TEAL = [45, 245, 175]; RED = [235, 65, 50]; BLUE = [45, 135, 255]; NAVY = [10, 18, 34]; WHITE = [255, 255, 255]
def pill(text, x, y, fg=WHITE, border=GOLD, size=50, **k):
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
 grade=dict(K["grade"], sea_match=dict(target=[10, 100, 100], layers=dict(hormuz10_hr=1.0, hormuz11_hr=1.0, hormuz8_hr=0.6, mideast6=0.4, arabia5_hr=0.4, world4=0.3))), captions_style="ggt", tlk=dict(gaps={}, default_gap=0.05, head=0.0, tail=1.1), lead=-0.08, roll_shapes=[],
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
   YANBU_OUT=dict(pts=["@YANBU", [37.75, 23.75], [37.9, 22.8], [38.6, 21.4], [39.4, 20.0]], n_seg=8),
   FUJ_OUT=dict(pts=["@FUJAIRAH", [56.75, 24.95], [57.5, 24.6], [58.4, 24.2], [59.3, 23.9]], n_seg=8),
   PIPE_UAE=dict(pts=["@HABSHAN", [54.6, 24.2], [55.5, 24.6], [56.05, 24.95], "@FUJAIRAH"], n_seg=10),
 ),
)
V = dict(U0=[57.1, 25.3, 540.0], STRAIT=[56.48, 26.55, 175.0], GULF=[55.9, 26.0, 620.0], STRAIT2=[56.5, 26.47, 215.0], MID=[57.85, 24.95, 340.0], LANES=[56.52, 26.52, 95.0],
         ISL=[56.36, 26.42, 165.0], GULFW=[51.0, 25.3, 1150.0], PIPE=[47.3, 25.8, 2150.0])
S["camera"] = dict(loop=True, views=dict(U0=V["U0"]), start="U0", segs=[
  # t686u: every move >= 1.6 s, eased, >= 2.5 s apart; the hero track ramps are >= 1.4 s (no snaps)
  [0.0, 1.4, [57.0, 25.4, 520.0], "drift"],
  [1.4, 3.5, V["STRAIT"], "move"],
  [3.5, "b:L01-0.4", [56.48, 26.55, 165.0], "drift"],
  ["b:L01-0.4", "a:L02+1.6", V["GULF"], "move"],
  ["a:L02+1.6", "b:L02-0.5", [55.85, 26.02, 590.0], "drift"],
  ["b:L02-0.5", "a:L03+1.3", V["MID"], "move"],
  ["a:L03+1.3", "b:L03-1.6", [57.87, 24.93, 325.0], "drift"],
  ["b:L03-1.6", "w:L04:7-0.3", V["LANES"], "move"],
  ["w:L04:7-0.3", "b:L04-0.3", [56.52, 26.52, 90.0], "drift"],
  ["b:L04-0.3", "a:L05+1.5", V["ISL"], "move"],
  ["a:L05+1.5", "b:L05-0.7", [56.36, 26.42, 158.0], "drift"],
  ["b:L05-0.7", "a:L06+1.7", V["GULFW"], "move"],
  ["a:L06+1.7", "b:L06-0.5", [51.0, 25.3, 1110.0], "drift"],
  ["b:L06-0.5", "a:L07+1.7", V["PIPE"], "move"],
  ["a:L07+1.7", "b:L07-0.7", [47.3, 25.8, 2080.0], "drift"],
  ["b:L07-0.7", "a:L08+1.6", V["STRAIT2"], "move"],
  ["a:L08+1.6", "w:L08:6+0.1", [56.5, 26.47, 200.0], "drift"],
  ["w:L08:6+0.1", "w:L08:9+0.2", "U0", "move"],
  ["w:L08:9+0.2", "TOT-0.08", [57.1, 25.3, 530.0], "drift"],
  ["TOT-0.08", "TOT", "U0", "drift"]],
 track=[
  dict(tag="tanker1", t0=0.0, t1=3.6, k=[[1.8, 40.0], [2.6, 36.0]], rin=1.8, rout=1.5, off=[0.0, -20.0],
       preset="frame_entry", hold_t=2.3, angle="top-down", asset="tanker_vlcc_photoreal_3d", grading="golden_hour", livery=dict(warm=1.0)),
  dict(tag="tanker2", t0="b:L03-1.0", t1="w:L04:9+0.7", k=[["a:L04+0.6", 32.0], ["w:L04:7", 30.0]], rin=1.8, rout=1.5, off=[0.0, -20.0],
       preset="lateral_glide", glide=0.5, hold_t="a:L04+1.2", angle="top-down", asset="tanker_vlcc_photoreal_3d", grading="day", livery=dict(hue=195, sat=0.85))])
SIZE = dict(close_px=900.0, k_close=30.0, wide_px=110.0, k_wide=600.0)
MATCH = dict(mask_layer="hormuz10_hr", match=[10, 100, 100], match_k=0.7)
A = []
A.append(dict(beat="all", type="GS.DaylightClarityFX", t0=0.0, t1="TOT", kw=dict(alpha=0.12, col=[255, 188, 52], fi=0.01, fo=0.01, tag="clarity")))
# t690u staging: golden-hour grade over the opening frame-entry shot (eases out with the pull-back)
A.append(dict(beat="L01", type="GS.DaylightClarityFX", t0=0.0, t1=3.9, kw=dict(alpha=0.16, col=[255, 140, 60], fi=0.01, fo=1.2, tag="golden_hour")))
# ---- L01 hook: supertanker hero close-up, then the 39 km gap
A.append(dict(beat="L01", type="SeaSurfaceFX", t0=0.0, t1=3.9, kw=dict(tag="sea_ship1", tile_km=22.0, a=0.95, photo="ocean_photo_flat.jpg",
              glint=dict(file="ocean_glint.png", x=0.8, y=0.22, r=0.8, a=0.9), k_full=60.0, k_max=140.0, drift_kmps=[0.03, -0.02], **MATCH)))
A.append(dict(beat="L01", hero="tanker_vlcc_photoreal_3d", as_="Tanker1FX", t0=0.0, t1="b:L01+0.05",
              kw=dict(livery=dict(warm=1.0), route="@SHIP1", dur=5.0, tag="tanker1", screen_px=520.0, prog=[[0.0, 0.30], [3.0, 0.36], [5.2, 0.78]], size=SIZE), shows=["tanker", "ship", "oil"]))
A.append(bignum("L01", "1/5", [0.5, 0.115], 170, "on:L01:5", "w:L01:14", GOLD, ["L01", 5]))
A.append(dict(beat="L01", type="GlowSplineFX", as_="GapGaugeFX", class_attrs=dict(phenomenon=True), t0="w:L01:13-0.2", t1="b:L01+0.1",
              kw=dict(spline="@GAP39", col=GOLD, core_w=7.0, glow_w=24.0, head=True, grow=0.6, tag="gap39",
                      halo=dict(col=[255, 200, 40], a=0.3, pulse=0.08, freq=4.0, width=44.0, blur=14), sweep=dict(period=1.0, len=0.2, n=2, col=WHITE, w=12.0, a=0.95)),
              shows=["strait"]))
A.append(bignum("L01", "39 KM", [0.5, 0.2], 165, "on:L01:15", "b:L01+0.1", GOLD, ["L01", 15]))
A.append(dict(beat="L01", type="PayoffRoutesFX", as_="StraitTrafficFX", class_attrs=dict(phenomenon=True), t0=3.3, t1="a:L02+1.8",
              kw=dict(routes=[], riders=[dict(spline="@LANE_IN", file="tanker_vlcc_photoreal_3d.png", px=120, dur=13.0, delay=-3.0 - 4.3 * i, glow=TEAL, loop=True) for i in range(3)],
                      tag="strait_traffic"), shows=["tanker"]))
# ---- L02 the only sea door out of the Persian Gulf
A.append(lab("L02", "STRAIT OF HORMUZ", [0.56, 0.32], "@QUOIN", "on:L02:3", "b:L02-0.05", word=("L02", 3), cap=0.025, bend=0.2, off=(0, -10)))
A.append(lab("L02", "PERSIAN GULF", [0.30, 0.52], "@GULF_LBL", "on:L02:13", "b:L02+0.3", word=("L02", 13), cap=0.026, bend=-0.2))
A.append(dict(beat="L02", type="PayoffRoutesFX", as_="GulfExitFX", class_attrs=dict(phenomenon=True), t0="a:L02+0.6", t1="b:L02+0.05",
              kw=dict(routes=[dict(spline=f"@{r}", col=TEAL, core=5.0, glow=18.0, dur=1.0, delay=0.15 * i) for i, r in enumerate(("R_TANURA", "R_KUWAIT", "R_QATAR"))],
                      riders=[dict(spline=f"@{r}", file="tanker_vlcc_photoreal_3d.png", px=130, dur=10.0, delay=d, glow=TEAL, loop=True)
                              for r, d in (("R_TANURA", -2.0), ("R_TANURA", -7.0), ("R_KUWAIT", -4.0), ("R_KUWAIT", -9.0), ("R_QATAR", -3.0), ("R_QATAR", -8.0))], screen_px=400.0,
                      tag="gulf_exit", label=pill("ONLY SEA DOOR", 540, 250, fg=GOLD, border=TEAL, anim="ee", delay=1.3, until=3.4, gate=True)), shows=["gulf", "tanker", "strait"]))
# ---- L03 20 million barrels a day = 10 supertankers (convoy) + the one archival photo
A.append(dict(beat="L03", type="PayoffRoutesFX", as_="ConvoyFX", class_attrs=dict(phenomenon=True), t0="b:L02-0.1", t1="b:L03-0.9",
              kw=dict(routes=[dict(spline="@R_TANURA", col=TEAL, core=5.0, glow=18.0, dur=0.8)],
                      riders=[dict(spline="@R_TANURA", file="tanker_vlcc_photoreal_3d.png", px=110, dur=13.0, delay=1.3 * i - 13.0 + 0.3, glow=TEAL, loop=True) for i in range(10)],
                      tag="convoy"), shows=["tanker", "oil"]))
A.append(bignum("L03", "20M BARRELS/DAY", [0.5, 0.10], 76, "on:L03:5", "b:L03-0.05", GOLD, ["L03", 5]))
A.append(dict(beat="L03", type="PhotoCalloutFX", as_="SupertankerPhotoFX", t0="on:L03:8", t1="b:L03-1.15",
              kw=dict(photo=dict(file="hormuz_tanker_real.jpg", w=460, h=168, x=540, y=410, circle=False, rim=8, rot=-2.0), tag="tanker_photo",
                      label=pill("10 SUPERTANKERS A DAY (2025)", 540, 1010, size=42, fg=GOLD, delay=0.0, bob_k=0.3, pad_x=20, pad_y=8)), shows=["tanker", "oil"]))
# ---- L04 two lanes, 3 km each: second tanker hero close-up in the inbound lane, then the lanes
A.append(dict(beat="L04", type="SeaSurfaceFX", t0="b:L03-1.1", t1="w:L04:9+0.9", kw=dict(tag="sea_ship2", tile_km=22.0, a=0.95, photo="ocean_photo_flat.jpg",
              glint=dict(file="ocean_glint.png", x=0.25, y=0.25, r=0.8, a=0.8), k_full=60.0, k_max=140.0, drift_kmps=[-0.03, 0.02], **MATCH)))
A.append(dict(beat="L04", hero="tanker_vlcc_photoreal_3d", as_="Tanker2FX", t0="b:L03-1.1", t1="b:L05",
              kw=dict(livery=dict(hue=195, sat=0.85), route="@SHIP2", dur=9.0, tag="tanker2", screen_px=520.0, prog=[[0.0, 0.18], [3.2, 0.26], [9.0, 0.75]], size=SIZE), shows=["tanker", "ship", "strait"]))
for nm, sp, col, d in (("LaneOutFX", "@LANE_OUT", GOLD, 0.0), ("LaneInFX", "@LANE_IN", TEAL, 0.15)):
    A.append(dict(beat="L04", type="GlowSplineFX", as_=nm, class_attrs=dict(phenomenon=True), t0=f"on:L04:9+{d}", t1="b:L05+0.05",
                  kw=dict(spline=sp, col=col, core_w=6.0, glow_w=22.0, head=False, grow=0.5, tag=nm.lower(),
                          halo=dict(col=col, a=0.22, pulse=0.06, freq=3.5, width=40.0, blur=12), sweep=dict(period=1.4, len=0.12, n=3, col=WHITE, w=11.0, a=0.9)),
                  shows=["lane"]))
A.append(dict(beat="L04", type="PayoffRoutesFX", as_="LaneTrafficFX", class_attrs=dict(phenomenon=True), t0="on:L04:9+0.3", t1="b:L05+0.05",
              kw=dict(routes=[], riders=[dict(spline="@LANE_OUT", file="tanker_vlcc_photoreal_3d.png", px=120, dur=18.0, delay=-6.0, glow=GOLD, loop=True),
                                          dict(spline="@LANE_IN", file="tanker_vlcc_photoreal_3d.png", px=120, dur=18.0, delay=-11.0, glow=TEAL, loop=True)],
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
                      riders=[dict(spline=f"@{r}", file="tanker_vlcc_photoreal_3d.png", px=120, dur=9.0, delay=-2.0 - 2.5 * i, glow=[255, 120, 90], loop=True) for i, r in enumerate(("R_KUWAIT", "R_BASRA", "R_QATAR"))],
                      nodes=[dict(at="@QUOIN", col=GOLD, r=60)], tag="exporters", label=pill("ONLY WAY OUT: HORMUZ", 640, 170, fg=GOLD, border=RED, anim="ee", delay=1.0)),
              shows=["tanker", "strait"]))
# ---- L07 bypass pipelines (Saudi East-West to Yanbu, UAE Habshan-Fujairah)
for nm, sp, col, t0, word in (("SaudiPipeFX", "@PIPE_SA", GOLD, "on:L07:0", 0), ("UaePipeFX", "@PIPE_UAE", TEAL, "on:L07:2", 2)):
    A.append(dict(beat="L07", type="GlowSplineFX", as_=nm, class_attrs=dict(phenomenon=True), t0=t0, t1="b:L07+0.05",
                  kw=dict(spline=sp, col=col, core_w=15.0, glow_w=46.0, head=True, grow=1.3, tag=nm.lower(),
                          halo=dict(col=col, a=0.38, pulse=0.14, freq=3.3, width=80.0, blur=18), sweep=dict(period=1.37, len=0.10, n=4, col=WHITE, w=18.0, a=0.95)),
                  shows=["pipeline", "oil"]))
A.append(lab("L07", "SAUDI ARABIA", [0.30, 0.36], "@SAU_L", "a:L07+0.15", "b:L07+0.05", word=("L07", 0), cap=0.026, bend=0.18))
A.append(lab("L07", "UAE", [0.76, 0.40], "@UAE_L", "on:L07:2", "b:L07+0.05", word=("L07", 2), cap=0.028, bend=-0.2))
A.append(dict(beat="L07", type="PayoffRoutesFX", as_="BypassPortsFX", class_attrs=dict(phenomenon=True), t0="on:L07:3", t1="b:L07+0.05",
              kw=dict(routes=[], nodes=[dict(at="@YANBU", col=GOLD, r=70), dict(at="@FUJAIRAH", col=TEAL, r=70)],
                      riders=[dict(spline="@YANBU_OUT", file="tanker_vlcc_photoreal_3d.png", px=120, dur=7.0, delay=0.4, glow=GOLD, loop=True),
                              dict(spline="@FUJ_OUT", file="tanker_vlcc_photoreal_3d.png", px=120, dur=6.0, delay=0.9, glow=TEAL, loop=True)],
                      tag="bypass_ports",
                      label=pill("BYPASS PIPELINES", 540, 330, fg=GOLD, border=TEAL, anim="ee", until=3.6)), shows=["pipeline"]))
A.append(bignum("L07", "3.5-5.5M SPARE", [0.5, 0.10], 74, "on:L07:11", "b:L07+0.3", [255, 120, 90], ["L07", 11]))
# ---- L08 payoff: back to the 39 km gap, then every tanker out of the Gulf, loop to U0
A.append(dict(beat="L08", type="GlowSplineFX", as_="GapGauge2FX", class_attrs=dict(phenomenon=True), t0="a:L08+0.6", t1="w:L08:7+0.4",
              kw=dict(spline="@GAP39", col=GOLD, core_w=7.0, glow_w=24.0, head=True, grow=0.5, tag="gap39b",
                      halo=dict(col=[255, 200, 40], a=0.3, pulse=0.08, freq=4.0, width=44.0, blur=14), sweep=dict(period=1.0, len=0.2, n=2, col=WHITE, w=12.0, a=0.95)),
              shows=["strait"]))
A.append(bignum("L08", "39 KM", [0.5, 0.2], 165, "on:L08:1", "w:L08:7", GOLD, ["L08", 1]))
A.append(dict(beat="L08", type="SeaSurfaceFX", t0="b:L07", t1="w:L08:8", kw=dict(tag="sea_end", tile_km=22.0, a=0.6, k_full=120.0, k_max=400.0, photo="ocean_photo_flat.jpg", **MATCH)))
A.append(dict(beat="L08", type="PayoffRoutesFX", as_="StraitTraffic2FX", class_attrs=dict(phenomenon=True), t0="a:L08+0.3", t1="TOT+0.5",
              kw=dict(routes=[dict(spline="@LANE_OUT", col=GOLD, core=6.0, glow=20.0, dur=1.2), dict(spline="@LANE_IN", col=TEAL, core=6.0, glow=20.0, dur=1.2, delay=0.3)],
                      riders=[dict(spline="@LANE_OUT", file="tanker_vlcc_photoreal_3d.png", px=130, dur=14.0, delay=-1.5 - 4.6 * i, glow=GOLD, loop=True) for i in range(3)]
                             + [dict(spline="@LANE_IN", file="tanker_vlcc_photoreal_3d.png", px=130, dur=14.0, delay=-3.8 - 4.6 * i, glow=TEAL, loop=True) for i in range(3)],
                      tag="strait_traffic2"), shows=["tanker", "strait", "oil"]))
A.append(dict(beat="L08", type="PayoffRoutesFX", as_="HormuzPayoffFX", t0="w:L08:11-0.15", t1="TOT+0.5",
              kw=dict(routes=[], nodes=[dict(at="@QUOIN", col=GOLD, r=60)], tag="hormuz_payoff",
                      label=pill("THE WORLD'S OIL VALVE", 540, 210, fg=GOLD, border=TEAL, size=64, pad_x=34, pad_y=16, anim="ee", dur=0.8, delay=0.15, gate=True)), shows=["tanker", "strait", "oil"]))
for a in A:
    if "as_" in a: a["as"] = a.pop("as_")
    if a.get("type") in ("GlowSplineFX", "PayoffRoutesFX", "SpeedPinsFX", "PhotoCalloutFX") or a.get("hero"):
        a["kw"].setdefault("screen_px", 400.0)
S["actors"] = A
S["qc_closeups"] = dict(tanker1=dict(name="tanker_wake_closeup", t=1.8, crop=700),
                        tanker2=dict(name="lane_tanker_closeup", t="a:L04+1.0", crop=700),
                        convoy=dict(name="convoy_photo_closeup", t="w:L03:12", center=[540, 600], crop=1000),
                        lane_traffic=dict(name="lanes_closeup", t="w:L04:13", center=[540, 700], crop=1000),
                        exporters=dict(name="exporters_closeup", t="w:L06:12", center=[540, 600], crop=1060),
                        hormuz_payoff=dict(name="ending_closeup", t="TOT-0.6", center=[540, 700], crop=1060))
S["decl"] = [["CountryLabel", "label", "strait / gulf / country names on their spoken word (rule K)"],
             ["BigNum", "number", "1/5, 39 km, 20M barrels and 3-5M bypass as big text (rule L3)"]]
S["focus"] = dict(L01="Tanker1FX", L02="GulfExitFX", L03="ConvoyFX", L04="Tanker2FX", L05="IranPinsFX", L06="ExportersFX", L07="SaudiPipeFX", L08="HormuzPayoffFX")
S["hero"] = dict(words="\\b(strait|Hormuz)\\b", actor="GulfExitFX", exempt=["L03", "L04", "L05", "L06", "L07"])
S["payoff"] = dict(line="L08", word=11, tag="hormuz_payoff")
S["places"] = ["Strait of Hormuz", "Persian Gulf", "Oman", "Iran", "Kuwait", "Iraq", "Qatar", "Saudi", "Emirati"]
S["history"] = {}; S["imagery_year"] = 2020
S["caps"] = {
 "L01": ["Before the 2026 war,", "1/5 of the world's oil", "squeezed through a gap", "just 39 km wide."],
 "L02": ["This is the", "Strait of Hormuz,", "the only sea door", "out of the Persian Gulf."],
 "L03": ["Before the war,", "20 million barrels a day", "passed through,", "10 supertankers' worth."],
 "L04": ["But tankers can't use", "the whole strait:", "just two lanes,", "each 3 km wide."],
 "L05": ["Those lanes hug", "Oman's tip, right across", "from Iran's islands", "and navy base."],
 "L06": ["And there's no way around:", "Kuwait, Iraq and Qatar", "have no other", "sea route at all."],
 "L07": ["Saudi and Emirati", "pipelines can bypass it,", "but only for a fraction", "of that flow."],
 "L08": ["39 km of water,", "and the world's economy", "rides on every tanker", "passing through."]}
S["cloud_ok"] = dict(world4="NASA Blue Marble NG global base", mideast6="Esri World Imagery Middle East desert haze", hormuz8_hr="Esri Gulf coastal reflectance", hormuz11_hr="Esri strait reflectance")
S["cover_ok"] = dict(hormuz8_hr="wide Gulf + strait frames over mideast6", hormuz11_hr="strait / lane close-ups")
S["layers"] = [["world4", 0, 0, 0], ["arabia5_hr", 2200, 2600, 0.08], ["mideast6", 5300, 5700, 0.08], ["hormuz8_hr", 13300, 16500, 0.08], ["hormuz10_hr", 52000, 58000, 0.08], ["hormuz11_hr", 95000, 110000, 0.08]]
S["blurs"] = []
E_ = copy.deepcopy(K["episode"]); E_["extra_sfx"] = [["w:L08:7", "ding", -4]]; E_["globe"] = []; E_.pop("globe_style", None); E_["music"]["seed"] = 35
S["episode"] = E_
S["thumb"] = dict(text=["39 KM", "OIL CHOKEPOINT"], text_small=["ONLY WAY OUT", "20M BARRELS/DAY (2025)"], hero="giant photoreal VLCC + wake heading for the strait (map_reveal)",
                  t=3.9, v2="thumb_v2.json", bg_keep="Clarity|SeaSurface|Grade", bg_view=[0.9857619615263973, 0.4809181450914226, 35475.146182076],
                  label="Hormuz", why="title: Why 20% of the World's Oil Depended on This 39 km Gap (t693u thumb v2)")
json.dump(S, open("episode.json", "w"), indent=1, ensure_ascii=False)
print("actors", len(A))
