"""make_spec.py -> episode.json for panama-drought-fc (high-bar port of panama-drought; source of truth - edit here, re-run)."""
import json, copy
K = json.load(open("/workspace/next6/eng_test/country/kourou-rocket/ggt/episode.json"))
GOLD = [255, 214, 45]; TEAL = [45, 245, 175]; RED = [235, 65, 50]; CYAN = [60, 235, 255]; NAVY = [10, 18, 34]; WHITE = [255, 255, 255]; ORG = [255, 150, 50]
def pill(text, x, y, fg=WHITE, border=GOLD, size=48, **k):
    d = dict(text=text, x=x, y=y, size=size, fg=fg, bg=NAVY, border=border, pad_x=24, pad_y=10); d.update(k); return d
def lab(beat, txt, scr, to, t0, t1, word=None, cap=0.030, bend=-0.18, off=(0, -14), w=5, head=18, tilt=-4.0):
    kw = dict(cap=cap, tilt=tilt, arrow=dict(to=to, off=list(off), bend=bend, w=w, head=head))
    if word: kw.update(word=list(word), beat_end=f"={t1}" if not str(t1).startswith("=") else t1)
    return dict(beat=beat, type="GM.CountryLabel", t0=t0, t1=t1, args=[txt, ["scr", *scr]], kw=kw)
def bignum(beat, txt, scr, size, t0, t1, col, word):
    return dict(beat=beat, type="GM.BigNum", t0=t0, t1=t1, args=[txt, ["scr", *scr], size], kw=dict(col=col, word=list(word), beat_end=f"={t1}", bob=5.0))

# ---------------------------------------------------------------- geometry (real canal alignment, checked on pan10/gatun13/gatunlocks16 plates)
ATL_IN = [[-79.916, 9.405], [-79.918, 9.37], [-79.919, 9.33], [-79.920, 9.30], [-79.9225, 9.285]]
GATUN_LK = [[-79.9230, 9.2785], [-79.9228, 9.2693]]
LAKE_X = [[-79.918, 9.255], [-79.895, 9.215], [-79.865, 9.185], [-79.835, 9.168], [-79.80, 9.16], [-79.765, 9.135], [-79.73, 9.12], [-79.695, 9.115]]
CUT = [[-79.665, 9.095], [-79.64, 9.06], [-79.62, 9.03], [-79.612, 9.017]]
PAC_OUT = [[-79.59, 8.997], [-79.575, 8.975], [-79.56, 8.945], [-79.545, 8.92], [-79.53, 8.895]]
SPINE = ATL_IN + GATUN_LK + LAKE_X + CUT + PAC_OUT
AC_N, AC_S = [-79.9135, 9.2783], [-79.9112, 9.2640]           # Agua Clara (Neopanamax) locks, OSM way 424799335 axis
def lerp(a, b, u): return [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u]
S = dict(
 slug="panama-drought-fc",
 version="v2.0 (fc port of panama-drought): photoreal Neopanamax container hero + photo sea/wake, real canal alignment, z16 Agua Clara 3-step locks, gravity flow to both oceans, Pacific anchorage queue, fact-checked VO (L02/L06/L07 re-voiced)",
 track="geo", country="PAN", direct_open=True,
 length_why="42.8 s Naro pacing: hook on a container ship heading for the canal, then the French failure, the lake, the 3 lock steps, gravity flow, the drought queue",
 opening_style=dict(flag="opens wide on the isthmus and pushes in on a photoreal Neopanamax container ship approaching the Atlantic entrance",
                    focus="Panama Canal: 26 m lake climb, French sea-level failure, Gatun Lake, Agua Clara 3-step locks, gravity flushing, drought queue",
                    camera="U0 isthmus -> container ship push-in -> canal wide -> Gatun Lake -> Agua Clara locks close -> Culebra Cut -> gravity-flow wide -> Pacific anchorage glide -> U0"),
 grade=dict(K["grade"]), captions_style="ggt", tlk=dict(gaps={}, default_gap=0.05, head=0.0, tail=1.5), lead=-0.08, roll_shapes=[],
 points=dict(GATUN_DAM=[-79.937, 9.262], GATUN_LAKE_L=[-79.86, 9.19], CULEBRA=[-79.655, 9.08], GAMBOA=[-79.695, 9.115], ATL_ENT=[-79.916, 9.405],
             PAC_ENT=[-79.53, 8.895], COLON=[-79.90, 9.36], AC_MID=[-79.9124, 9.2711], PEDRO=[-79.612, 9.017], MIRA=[-79.591, 8.997]),
 rings={},
 splines=dict(
   SPINE=dict(pts=SPINE, n_seg=8),
   TRENCH_A=dict(pts=ATL_IN + GATUN_LK + LAKE_X + [[-79.665, 9.095]], n_seg=8),
   TRENCH_P=dict(pts=PAC_OUT[::-1] + [[-79.612, 9.017], [-79.62, 9.03], [-79.64, 9.06], [-79.652, 9.082]], n_seg=8),
   SHIP1=dict(pts=[[-79.78, 9.545], [-79.83, 9.50], [-79.875, 9.455], [-79.905, 9.425], [-79.916, 9.405], [-79.918, 9.37]], n_seg=12),
   SHIP2=dict(pts=[[-79.445, 8.59], [-79.462, 8.65], [-79.478, 8.71], [-79.49, 8.755], [-79.50, 8.79]], n_seg=12),
   AC_PATH=dict(pts=[[-79.915, 9.300], [-79.9142, 9.290], AC_N, lerp(AC_N, AC_S, 0.5), AC_S, [-79.909, 9.256], [-79.904, 9.247]], n_seg=10),
   AC_S1=dict(pts=[lerp(AC_N, AC_S, 0.02), lerp(AC_N, AC_S, 0.31)], n_seg=4),
   AC_S2=dict(pts=[lerp(AC_N, AC_S, 0.35), lerp(AC_N, AC_S, 0.64)], n_seg=4),
   AC_S3=dict(pts=[lerp(AC_N, AC_S, 0.68), lerp(AC_N, AC_S, 0.98)], n_seg=4),
   FLOW_ATL=dict(pts=[[-79.905, 9.235], [-79.918, 9.255], [-79.9228, 9.2693], [-79.9230, 9.2785], [-79.9225, 9.285], [-79.920, 9.30], [-79.919, 9.33], [-79.918, 9.37], [-79.916, 9.405]], n_seg=8),
   FLOW_PAC=dict(pts=[[-79.64, 9.06], [-79.62, 9.03]] + [[-79.612, 9.017]] + PAC_OUT, n_seg=8),
   CUTSEG=dict(pts=[[-79.695, 9.115], [-79.665, 9.095], [-79.64, 9.06], [-79.62, 9.03], [-79.612, 9.017]], n_seg=8),
   CHAGRES=dict(pts=[[-79.64, 9.155], [-79.672, 9.128], [-79.695, 9.115], [-79.73, 9.12], [-79.765, 9.135], [-79.80, 9.16], [-79.835, 9.168], [-79.865, 9.185], [-79.895, 9.215], [-79.925, 9.25], [-79.937, 9.262]], n_seg=8),
 ),
)
LK = json.load(open("/workspace/next6/eng_test/country/panama-drought-fc/data/lake_rings.json"))   # OSM-derived Gatun Lake shoreline (z13 raster -> contour)
S["splines"]["LAKE_OUT"] = dict(pts=LK["outer"], n_seg=1)
for i, h in enumerate(LK["holes"]): S["splines"][f"LAKE_H{i}"] = dict(pts=h, n_seg=1)
LAKE = ["@LAKE_OUT"] + [f"@LAKE_H{i}" for i in range(len(LK["holes"]))]
# anchored queue at the Pacific anchorage (tiny splines -> ships swing/drift almost in place)
Q = [[-79.52, 8.73], [-79.40, 8.71], [-79.43, 8.65], [-79.535, 8.665], [-79.41, 8.775], [-79.505, 8.605], [-79.375, 8.63], [-79.455, 8.795]]
for i, p in enumerate(Q): S["splines"][f"ANC{i}"] = dict(pts=[p, [p[0] + 0.0015, p[1] + 0.0042]], n_seg=2)
QA = [[-79.885, 9.445], [-79.865, 9.432], [-79.90, 9.462], [-79.848, 9.452], [-79.872, 9.47]]          # Atlantic anchorage outside the breakwater
for i, p in enumerate(QA): S["splines"][f"ANA{i}"] = dict(pts=[p, [p[0] - 0.0035, p[1] - 0.0028]], n_seg=2)
V = dict(U0=[-79.72, 9.06, 112.0], CANAL=[-79.73, 9.14, 86.0], LAKE=[-79.855, 9.205, 36.0], LOCKS=[-79.9124, 9.2711, 2.7],
         CUTV=[-79.66, 9.07, 30.0], FLOW=[-79.73, 9.15, 92.0], ANCH=[-79.49, 8.76, 40.0])
S["camera"] = dict(loop=True, views=dict(U0=V["U0"]), start="U0", segs=[
  # L024: every move >= 1.6 s, eased, >= 2.5 s apart; hero-track ramps >= 1.4 s
  [0.0, 3.4, [-79.74, 9.16, 108.0], "drift"],
  [3.4, 5.8, V["CANAL"], "move"],
  [5.8, "b:L02-0.5", [-79.735, 9.145, 78.0], "drift"],
  ["b:L02-0.5", "a:L03+1.6", V["LAKE"], "move"],
  ["a:L03+1.6", "b:L03-1.3", [-79.855, 9.205, 33.0], "drift"],
  ["b:L03-1.3", "a:L04+1.25", V["LOCKS"], "move"],
  ["a:L04+1.25", "a:L04+2.6", [-79.9124, 9.2704, 2.55], "drift"],
  ["a:L04+2.6", "a:L05+1.2", V["FLOW"], "move"],
  ["a:L05+1.2", "w:L06:4", [-79.73, 9.15, 84.0], "drift"],
  ["w:L06:4", "w:L06:9", V["ANCH"], "move"],
  ["w:L06:9", "b:L06-0.2", [-79.48, 8.72, 37.0], "drift"],
  ["b:L06-0.2", "a:L07+2.2", [-79.735, 9.15, 100.0], "move"],
  ["a:L07+2.2", "TOT-1.6", [-79.735, 9.15, 106.0], "drift"],
  ["TOT-1.6", "TOT-0.08", "U0", "move"],
  ["TOT-0.08", "TOT", "U0", "drift"]],
 track=[
  dict(tag="ship1", t0=0.0, t1=4.9, k=[[0.2, 70.0], [3.2, 24.0]], rin=1.5, rout=1.6, off=[0.0, -60.0],
       preset="distant_push", angle="top-down", asset="container_neopanamax_photoreal_3d", grading="day", livery=dict()),
  dict(tag="ship2", t0="w:L06:4", t1="b:L06+0.25", k=[["w:L06:6", 30.0], ["w:L06:15", 26.0]], rin=1.8, rout=1.5, off=[0.0, -40.0],
       preset="lateral_glide", glide=0.45, hold_t="w:L06:9", angle="top-down", asset="container_neopanamax_photoreal_3d", grading="hazy_dry_season", livery=dict(warm=0.45, sat=0.92))])
SIZE = dict(close_px=820.0, k_close=26.0, wide_px=95.0, k_wide=600.0)
SHIP = "container_neopanamax_photoreal_3d.png"
SIZE2 = dict(close_px=640.0, k_close=26.0, wide_px=95.0, k_wide=600.0)
MATCH = dict(mask_layer="pan10_hr")
A = []
A.append(dict(beat="all", type="GS.DaylightClarityFX", t0=0.0, t1="TOT", kw=dict(alpha=0.12, col=[255, 200, 110], fi=0.01, fo=0.01, tag="clarity")))
# ---- L01 hook: Neopanamax container ship pushing in toward the Atlantic entrance, then the whole canal
A.append(dict(beat="L01", type="SeaSurfaceFX", t0=0.0, t1=5.2, kw=dict(tag="sea_ship1", tile_km=22.0, a=0.95, photo="ocean_photo_seamless.jpg",
              glint=dict(file="ocean_glint.png", x=0.78, y=0.24, r=0.8, a=0.85), k_full=55.0, k_max=130.0, drift_kmps=[0.03, -0.02], **MATCH)))
A.append(dict(beat="L01", hero="container_neopanamax_photoreal_3d", as_="Ship1FX", t0=0.0, t1="b:L01+0.1",
              kw=dict(file=SHIP, livery={}, route="@SHIP1", dur=6.0, tag="ship1", screen_px=520.0, prog=[[0.0, 0.18], [3.2, 0.30], [5.5, 0.62]], size=SIZE),
              shows=["ship", "cargo"]))
A.append(bignum("L01", "26 M", [0.5, 0.13], 175, "on:L01:6", "w:L01:10", GOLD, ["L01", 6]))
A.append(dict(beat="L01", type="GlowSplineFX", as_="CanalSpineFX", class_attrs=dict(phenomenon=True, z=12), t0="w:L01:10", t1="w:L02:4",
              kw=dict(spline="@SPINE", col=CYAN, core_w=6.5, glow_w=22.0, head=True, grow=1.2, tag="spine1",
                      halo=dict(col=CYAN, a=0.26, pulse=0.07, freq=3.6, width=40.0, blur=12), sweep=dict(period=1.6, len=0.12, n=2, col=WHITE, w=10.0, a=0.9),
                      label=pill("ATLANTIC TO PACIFIC", 540, 236, fg=CYAN, border=CYAN, anim="ee", delay=0.8)), shows=["canal"]))
# ---- L02 the French sea-level attempt (1881) and why it stopped
A.append(dict(beat="L02", type="BlockedTrajectoriesFX", as_="FrenchTrenchFX", class_attrs=dict(phenomenon=True), t0="on:L02:4", t1="b:L02+0.1",
              kw=dict(tracks=["@TRENCH_A", "@TRENCH_P"], stagger=0.35, grow=1.4, x_at=2.6, x_r=46.0, tag="french_trench")))
A.append(bignum("L02", "1881", [0.5, 0.13], 175, "on:L02:9", "b:L02-0.1", RED, ["L02", 9]))
A.append(dict(beat="L02", type="PayoffRoutesFX", as_="FrenchCausesFX", t0="on:L02:11", t1="b:L02+0.05",
              kw=dict(routes=[], nodes=[dict(at="@CULEBRA", col=RED, r=58)], tag="french_causes",
                      label=pill("DISEASE + LANDSLIDES + DEBT", 540, 405, fg=WHITE, border=RED, size=46, anim="ee", dur=0.6))))
# ---- L03 dam the Chagres -> Gatun Lake 26 m above the sea
A.append(dict(beat="L03", type="GlowSplineFX", as_="ChagresFX", class_attrs=dict(phenomenon=True), t0="a:L03+0.3", t1="b:L03+0.1",
              kw=dict(spline="@CHAGRES", col=[80, 200, 255], core_w=5.0, glow_w=20.0, head=True, grow=1.3, tag="chagres",
                      halo=dict(col=[80, 200, 255], a=0.22, pulse=0.06, freq=3.0, width=36.0, blur=12), sweep=dict(period=1.3, len=0.10, n=3, col=WHITE, w=9.0, a=0.9))))
A.append(dict(beat="L03", type="PayoffRoutesFX", as_="GatunDamFX", t0="on:L03:2", t1="b:L03+0.1",
              kw=dict(routes=[], nodes=[dict(at="@GATUN_DAM", col=GOLD, r=62)], tag="gatun_dam",
                      riders=[dict(spline="@SPINE", file=SHIP, px=78, dur=34.0, delay=-11.0 - 9.0 * i, loop=True) for i in range(3)]), shows=["ship"]))
A.append(lab("L03", "GATUN DAM", [0.25, 0.30], "@GATUN_DAM", "on:L03:2", "b:L03-0.1", word=("L03", 2), cap=0.026, bend=0.2))
A.append(dict(beat="L03", type="GS.StateFillFX", t0="on:L03:6", t1="b:L03+0.1", args=[[LAKE]], kw=dict(col=[70, 175, 215], fill_a=0.40, core=5.5, glow=18, inner=34, stagger=0.0, tag="lake_fill")))
A.append(lab("L03", "GATUN LAKE", [0.58, 0.40], "@GATUN_LAKE_L", "on:L03:7", "b:L03-1.3", word=("L03", 7), cap=0.030, bend=-0.2))
A.append(bignum("L03", "26 M HIGH", [0.5, 0.15], 100, "on:L03:9", "b:L03+0.1", TEAL, ["L03", 9]))
# ---- L04 Agua Clara: 3 lock chambers light up in turn while a Neopanamax ship climbs them, then the Culebra Cut
for i, (nm, t0) in enumerate((("LockStep1FX", "a:L04+0.15"), ("LockStep2FX", "a:L04+0.65"), ("LockStep3FX", "a:L04+1.15"))):
    A.append(dict(beat="L04", type="GlowSplineFX", as_=nm, class_attrs=dict(phenomenon=True, z=12), t0=t0, t1="w:L04:7+0.4",
                  kw=dict(spline=f"@AC_S{i+1}", col=[80, 235, 255], core_w=5.0, glow_w=20.0, head=False, grow=0.5, tag=f"lockstep{i+1}",
                          halo=dict(col=[80, 235, 255], a=0.30, pulse=0.10, freq=2.6 + 0.4 * i, width=95.0, blur=18), sweep=dict(period=1.5, len=0.35, n=1, col=WHITE, w=12.0, a=0.8))))
A.append(dict(beat="L04", type="PayoffRoutesFX", as_="LockClimbFX", class_attrs=dict(phenomenon=True), t0="b:L03-0.4", t1="w:L04:7+0.3",
              kw=dict(routes=[], riders=[dict(spline="@AC_PATH", file=SHIP, px=150, dur=26.0, delay=-9.5, loop=True),
                                         dict(spline="@AC_PATH", file=SHIP, px=150, dur=26.0, delay=-19.0, loop=True)], tag="lock_climb",
                      label=pill("3 STEPS UP = 26 M", 540, 236, fg=CYAN, border=CYAN, anim="ee", delay=1.7, until=3.0)), shows=["ship", "lock"]))
A.append(dict(beat="L04", type="GlowSplineFX", as_="CulebraCutFX", class_attrs=dict(phenomenon=True), t0="w:L04:9", t1="w:L05:7",
              kw=dict(spline="@CUTSEG", col=GOLD, core_w=6.5, glow_w=24.0, head=True, grow=0.8, tag="culebra",
                      halo=dict(col=GOLD, a=0.26, pulse=0.09, freq=3.5, width=44.0, blur=12), sweep=dict(period=1.3, len=0.18, n=2, col=WHITE, w=10.0, a=0.85)),
              shows=["canal"]))
A.append(lab("L04", "CULEBRA CUT", [0.62, 0.30], [-79.693, 9.112], "w:L04:12+0.25", "w:L05:7+0.2", word=("L04", 12), cap=0.028, bend=-0.2))
# ---- L05 zero pumps: lake water falls by gravity through the locks into both oceans; 200 million litres per ship
for nm, sp in (("FlowAtlFX", "@FLOW_ATL"), ("FlowPacFX", "@FLOW_PAC")):
    A.append(dict(beat="L05", type="GlowSplineFX", as_=nm, class_attrs=dict(phenomenon=True), t0="w:L05:4-0.3", t1="b:L05+0.3",
                  kw=dict(spline=sp, col=[80, 200, 255], core_w=7.0, glow_w=26.0, head=False, grow=0.7, tag=nm.lower(),
                          halo=dict(col=[80, 200, 255], a=0.30, pulse=0.08, freq=3.2, width=50.0, blur=14), sweep=dict(period=1.0, len=0.16, n=3, col=WHITE, w=12.0, a=0.95))))
A.append(dict(beat="L05", type="PayoffRoutesFX", as_="ZeroPumpsFX", t0="a:L05+0.5", t1="b:L05+0.3",
              kw=dict(routes=[], nodes=[dict(at="@GATUN_LAKE_L", col=[80, 200, 255], r=70)], tag="zero_pumps",
                      riders=[dict(spline="@SPINE", file=SHIP, px=90, dur=40.0, delay=-8.0 - 10.0 * i, loop=True) for i in range(3)],
                      label=pill("ZERO PUMPS: GRAVITY ONLY", 540, 365, fg=CYAN, border=CYAN, anim="ee", dur=0.6, delay=0.75, until=3.3)), shows=["ship"]))
A.append(bignum("L05", "200M LITERS", [0.5, 0.13], 86, "on:L05:6", "b:L05+0.2", CYAN, ["L05", 6]))
# ---- L06 drought: lake runs low, ships queue at the anchorage, one bid ~$4M to skip the line
A.append(dict(beat="L06", type="GS.StateFillFX", t0="a:L06-0.1", t1="w:L06:5", args=[[LAKE]], kw=dict(col=[255, 140, 40], fill_a=0.48, core=5.5, glow=18, inner=34, stagger=0.0, tag="lake_low")))
A.append(dict(beat="L06", type="PayoffRoutesFX", as_="DroughtLowFX", t0="a:L06+0.1", t1="w:L06:5",
              kw=dict(routes=[], nodes=[dict(at="@GATUN_LAKE_L", col=ORG, r=80)], tag="drought_low",
                      label=pill("DROUGHT: LAKE TOO LOW", 540, 365, fg=WHITE, border=ORG, anim="ee", dur=0.6, until=1.35))))
A.append(dict(beat="L06", type="SeaSurfaceFX", t0="w:L06:5", t1="b:L06+0.4", kw=dict(tag="sea_ship2", tile_km=22.0, a=0.95, photo="ocean_photo_seamless.jpg",
              glint=dict(file="ocean_glint.png", x=0.25, y=0.22, r=0.8, a=0.75), k_full=55.0, k_max=130.0, drift_kmps=[-0.02, 0.02], **MATCH)))
A.append(dict(beat="L06", hero="container_neopanamax_photoreal_3d", as_="Ship2FX", t0="a:L06+0.2", t1="b:L06+0.4",
              kw=dict(file=SHIP, livery=dict(warm=0.45, sat=0.92), route="@SHIP2", dur=9.0, tag="ship2", screen_px=520.0, prog=[[0.0, 0.10], [3.5, 0.40], [6.5, 0.72]], size=SIZE2),
              shows=["ship"]))
A.append(dict(beat="L06", type="PayoffRoutesFX", as_="AnchorQueueFX", class_attrs=dict(phenomenon=True), t0="w:L06:4", t1="b:L06+0.4",
              kw=dict(routes=[], riders=[dict(spline=f"@ANC{i}", file=SHIP, px=190, dur=70.0, delay=-28.0 - 3 * i, loop=True) for i in range(len(Q))], tag="anchor_queue"), shows=["ship"]))
A.append(bignum("L06", "$4M BID", [0.5, 0.13], 150, "on:L06:12", "b:L06-0.3", GOLD, ["L06", 12]))
# ---- L07 payoff: 82 km of canal, ships through it, all lifted by rain-fed lake water; loop to U0
A.append(dict(beat="L07", type="GlowSplineFX", as_="CanalSpineFX", class_attrs=dict(phenomenon=True, z=12), t0="a:L07-0.2", t1="TOT+0.5",
              kw=dict(spline="@SPINE", col=CYAN, core_w=6.5, glow_w=22.0, head=True, grow=1.0, tag="spine2",
                      halo=dict(col=CYAN, a=0.26, pulse=0.07, freq=3.6, width=40.0, blur=12), sweep=dict(period=1.6, len=0.12, n=2, col=WHITE, w=10.0, a=0.9)), shows=["canal"]))
A.append(dict(beat="L07", type="GS.StateFillFX", t0="on:L07:13", t1="TOT+0.5", args=[[LAKE]], kw=dict(col=[40, 190, 235], fill_a=0.44, core=4.5, glow=16, inner=30, stagger=0.0, tag="lake_rain")))
A.append(bignum("L07", "82 KM", [0.5, 0.13], 175, "on:L07:1", "w:L07:6", GOLD, ["L07", 1]))
A.append(dict(beat="L07", type="PayoffRoutesFX", as_="CanalPayoffFX", t0="w:L07:6-0.2", t1="TOT+0.5",
              kw=dict(routes=[dict(spline="@FLOW_ATL", col=[80, 200, 255], core=5.0, glow=18.0, dur=0.9), dict(spline="@FLOW_PAC", col=[80, 200, 255], core=5.0, glow=18.0, dur=0.9, delay=0.2)],
                      nodes=[dict(at="@GATUN_LAKE_L", col=[80, 200, 255], r=70)],
                      riders=[dict(spline="@SPINE", file=SHIP, px=115, dur=36.0, delay=-6.0 - 9.0 * i, loop=True) for i in range(4)], tag="canal_payoff",
                      label=pill("LIFTED BY RAINWATER", 540, 236, fg=CYAN, border=TEAL, size=56, pad_x=30, pad_y=14, anim="ee", dur=0.7, delay=0.6, gate=True)),
              shows=["ship", "canal"]))
for a in A:
    if "as_" in a: a["as"] = a.pop("as_")
    if a.get("type") in ("GlowSplineFX", "PayoffRoutesFX", "SpeedPinsFX", "PhotoCalloutFX", "BlockedTrajectoriesFX") or a.get("hero"):
        a["kw"].setdefault("screen_px", 400.0)
S["actors"] = A
S["qc_closeups"] = dict(ship1=dict(name="ship_wake_closeup", t=2.6, crop=700),
                        ship2=dict(name="anchorage_ship_closeup", t="w:L06:12", crop=700),
                        lock_climb=dict(name="locks_closeup", t="a:L04+1.8", center=[540, 620], crop=900),
                        gatun_dam=dict(name="lake_closeup", t="w:L03:10", center=[540, 600], crop=1000),
                        zero_pumps=dict(name="flow_closeup", t="w:L05:10", center=[540, 600], crop=1000),
                        canal_payoff=dict(name="ending_closeup", t="TOT-0.6", center=[540, 650], crop=1060))
S["decl"] = [["CountryLabel", "label", "dam / lake / cut names on their spoken word (rule K)"],
             ["BigNum", "number", "26 m climb, 1881, 200M liters, $4M bid and 82 km as big text (rule L3)"]]
S["focus"] = dict(L01="Ship1FX", L02="FrenchTrenchFX", L03="GatunDamFX", L04="LockClimbFX", L05="FlowAtlFX", L06="Ship2FX", L07="CanalPayoffFX")
S["hero"] = dict(words="\\b(Canal|canal)\\b", actor="CanalSpineFX", exempt=[])
S["payoff"] = dict(line="L07", word=13, tag="lake_rain")
S["places"] = ["Panama", "Gatun Lake", "Culebra Cut"]
S["history"] = {"L02": "1881 French sea-level attempt shown as red dashed trench halves blocked at the Culebra Cut (disease, landslides, debt)"}
S["imagery_year"] = 2020
S["caps"] = {
 "L01": ["Why must giant cargo ships", "climb 26 meters over land", "to cross the Panama Canal?"],
 "L02": ["France tried digging", "a sea-level trench here", "in 1881, until disease,", "landslides and debt stopped it."],
 "L03": ["Instead, engineers dammed", "a river to create", "Gatun Lake 26 meters high."],
 "L04": ["Three lock steps work", "like water elevators, lifting", "ships over the Culebra Cut."],
 "L05": ["Zero pumps are used:", "gravity flushes 200M liters", "of fresh water per ship."],
 "L06": ["So when drought hits,", "ships wait weeks outside,", "or bid up to $4 million", "to skip the line."],
 "L07": ["Just 82 km of canal,", "and every ship through it", "is lifted by rainwater."]}
S["cloud_ok"] = dict(world4="NASA Blue Marble NG global base", pan7_hr="tropical coastal clouds over Central America", pan10_hr="tropical rainforest cumulus specks outside the canal corridor",
                     gatun13w_hr="scattered cumulus over the rainforest", gatunlocks16_hr="a thin cloud wisp over the old Gatun Locks, west of the framed Agua Clara chambers")
S["cover_ok"] = dict(pan7_hr="wide Panama frames over world4", pan10_hr="canal-wide frames", gatun13w_hr="Gatun Lake / Culebra frames", gatunlocks16_hr="Agua Clara locks close-up (<= 3 km wide)")
S["layers"] = [["world4", 0, 0, 0], ["pan7_hr", 6000, 9000, 0.08], ["pan10_hr", 35000, 52000, 0.08], ["gatun13w_hr", 195000, 220000, 0.08], ["gatunlocks16_hr", 2000000, 2300000, 0.08]]
S["blurs"] = []
E_ = copy.deepcopy(K["episode"]); E_["extra_sfx"] = [["w:L07:13", "ding", -4]]; E_["globe"] = []; E_.pop("globe_style", None); E_["music"]["seed"] = 33
S["episode"] = E_
S["thumb"] = dict(text=["26 M", "CLIMB OVER LAND"], text_small=["LOCK STEP", "82 KM CANAL", "ATLANTIC", "PACIFIC"], hero="real Gatun Locks photo extreme close-up (closeup preset) + lift caliper + 82 km map card",
                  t=None, label="Panama Canal", why="title: Why Ships Must Climb 26 Meters Over Land to Cross the Panama Canal (t693u thumb v2 closeup)")
json.dump(S, open("episode.json", "w"), indent=1, ensure_ascii=False)
print("actors", len(A))
