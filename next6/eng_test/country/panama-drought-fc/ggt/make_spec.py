"""make_spec.py -> episode.json for panama-drought-fc (high-bar port of panama-drought; source of truth - edit here, re-run)."""
import json, copy
K = json.load(open("/workspace/next6/eng_test/country/kourou-rocket/ggt/episode.json"))
GOLD = [255, 214, 45]; TEAL = [45, 245, 175]; RED = [235, 65, 50]; CYAN = [60, 235, 255]; NAVY = [10, 18, 34]; WHITE = [255, 255, 255]; ORG = [255, 150, 50]
def pill(text, x, y, fg=WHITE, border=GOLD, size=48, **k):
    d = dict(text=text, x=x, y=y, size=size, fg=fg, bg=NAVY, border=border, pad_x=24, pad_y=10); d.update(k); return d
def lab(beat, txt, scr, to, t0, t1, word=None, cap=0.030, bend=-0.18, off=(0, -14), w=5, head=18, tilt=-4.0, arrow_delay=0.05):
    kw = dict(cap=cap, tilt=tilt, arrow=dict(to=to, off=list(off), bend=bend, w=w, head=head, delay=arrow_delay))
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
import math
def off_m(p, de, dn): return [round(p[0] + de / (111320.0 * math.cos(math.radians(p[1]))), 6), round(p[1] + dn / 110574.0, 6)]
def dist_m(a, b): return math.hypot((b[0] - a[0]) * 111320.0 * math.cos(math.radians(0.5 * (a[1] + b[1]))), (b[1] - a[1]) * 110574.0)
def polylen(pts): return sum(dist_m(a, b) for a, b in zip(pts, pts[1:]))
SHIP_M = 240.0                 # hull length the container asset depicts (fc_truefleet.SHIP_LEN_M) - every ship is drawn at TRUE scale (t702u)
def tsize(lat): c = SHIP_M * 1080 / 1000.0; return dict(close_px=c / 0.15, k_close=0.15, wide_px=c / 400.0, k_wide=400.0, true_m=SHIP_M)
# hero 1: Atlantic approach, heading SW for the Colon breakwater entrance, 9 m/s (~17 kn); at t=0 it is at P1 (route has ~9 km of history)
P1 = [-79.893, 9.432]; V1 = 9.0
SH1 = [[-79.835, 9.497], [-79.864, 9.4645], P1, [-79.905, 9.4185], [-79.916, 9.405]]
U1 = polylen(SH1[:3]) / polylen(SH1)
# hero 2: Pacific anchorage, heading WNW toward the canal entrance past the anchored queue, 7 m/s; at its hold time it is at P2
P2 = [-79.47, 8.83]; V2 = 7.0
SH2 = [[-79.37, 8.79], [-79.42, 8.81], P2, [-79.52, 8.851], [-79.56, 8.868]]
S = dict(
 slug="panama-drought-fc",
 version="v2.0 (fc port of panama-drought): photoreal Neopanamax container hero + photo sea/wake, real canal alignment, z16 Agua Clara 3-step locks, gravity flow to both oceans, Pacific anchorage queue, fact-checked VO (L02/L06/L07 re-voiced)",
 track="geo", country="PAN", direct_open=True,
 length_why="42.8 s Naro pacing: hook on a container ship heading for the canal, then the French failure, the lake, the 3 lock steps, gravity flow, the drought queue",
 opening_style=dict(flag="opens wide on the isthmus and pushes in on a photoreal Neopanamax container ship approaching the Atlantic entrance",
                    focus="Panama Canal: 26 m lake climb, French sea-level failure, Gatun Lake, Agua Clara 3-step locks, gravity flushing, drought queue",
                    camera="U0 isthmus -> container ship push-in -> canal wide -> Gatun Lake -> Agua Clara locks close -> Culebra Cut -> gravity-flow wide -> Pacific anchorage glide -> U0"),
 grade=dict(K["grade"], preclean=dict(K["grade"]["preclean"], sea=0.02, sea_px=110), sea_match=dict(target=[30, 64, 100], layers={"world4": 0.5, "pan7_hr": 1.0, "pan10_hr": 0.6})), captions_style="ggt", tlk=dict(gaps={}, default_gap=0.05, head=0.0, tail=1.5), lead=-0.08, roll_shapes=[],
 points=dict(GATUN_DAM=[-79.937, 9.262], GATUN_LAKE_L=[-79.86, 9.19], CULEBRA=[-79.655, 9.08], GAMBOA=[-79.695, 9.115], ATL_ENT=[-79.916, 9.405],
             PAC_ENT=[-79.53, 8.895], COLON=[-79.90, 9.36], AC_MID=[-79.9124, 9.2711], PEDRO=[-79.612, 9.017], MIRA=[-79.591, 8.997]),
 rings={},
 splines=dict(
   SPINE=dict(pts=SPINE, n_seg=8), SPINE_R=dict(pts=SPINE[::-1], n_seg=8),
   TRENCH_A=dict(pts=ATL_IN + GATUN_LK + LAKE_X + [[-79.665, 9.095]], n_seg=8),
   TRENCH_P=dict(pts=PAC_OUT[::-1] + [[-79.612, 9.017], [-79.62, 9.03], [-79.64, 9.06], [-79.652, 9.082]], n_seg=8),
   SHIP1=dict(pts=SH1, n_seg=1),
   SHIP2=dict(pts=SH2, n_seg=1),
   AC_PATH=dict(pts=[[-79.915, 9.300], [-79.9142, 9.290], AC_N, lerp(AC_N, AC_S, 0.5), AC_S, [-79.909, 9.256], [-79.904, 9.247]], n_seg=10),
   AC_S1=dict(pts=[lerp(AC_N, AC_S, 0.02), lerp(AC_N, AC_S, 0.31)], n_seg=4),
   AC_S2=dict(pts=[lerp(AC_N, AC_S, 0.35), lerp(AC_N, AC_S, 0.64)], n_seg=4),
   AC_S3=dict(pts=[lerp(AC_N, AC_S, 0.68), lerp(AC_N, AC_S, 0.98)], n_seg=4),
   FLOW_ATL=dict(pts=[[-79.905, 9.235], [-79.918, 9.255], [-79.9228, 9.2693], [-79.9230, 9.2785], [-79.9225, 9.285], [-79.920, 9.30], [-79.919, 9.33], [-79.918, 9.37], [-79.916, 9.405]], n_seg=8),
   FLOW_PAC=dict(pts=[[-79.64, 9.06], [-79.62, 9.03]] + [[-79.612, 9.017]] + PAC_OUT, n_seg=8),
   CUTSEG=dict(pts=[[-79.695, 9.115], [-79.665, 9.095], [-79.64, 9.06], [-79.62, 9.03], [-79.612, 9.017]], n_seg=8),
   CHAGRES=dict(pts=[[-79.64, 9.155], [-79.672, 9.128], [-79.695, 9.115], [-79.73, 9.12], [-79.765, 9.135], [-79.80, 9.16], [-79.835, 9.168], [-79.865, 9.185], [-79.895, 9.215], [-79.925, 9.25], [-79.937, 9.262]], n_seg=8),
 FL1=dict(pts=[[-79.94, 9.72], [-79.932, 9.58], [-79.925, 9.42]], n_seg=2),
   FL2=dict(pts=[[-79.42, 9.95], [-79.44, 9.76], [-79.66, 9.48]], n_seg=2),
   FL3=dict(pts=[[-80.44, 9.80], [-80.42, 9.60], [-80.12, 9.42]], n_seg=2),
 ),
)
LK = json.load(open("/workspace/next6/eng_test/country/panama-drought-fc/data/lake_rings.json"))   # OSM-derived Gatun Lake shoreline (z13 raster -> contour)
S["splines"]["LAKE_OUT"] = dict(pts=LK["outer"], n_seg=1)
for i, h in enumerate(LK["holes"]): S["splines"][f"LAKE_H{i}"] = dict(pts=h, n_seg=1)
LAKE = ["@LAKE_OUT"] + [f"@LAKE_H{i}" for i in range(len(LK["holes"]))]
# anchored queue at the Pacific anchorage (tiny splines -> ships swing/drift almost in place)
QOFF = [(-420, -40, 243), (150, -320, 252), (-260, -390, 246), (470, -560, 250), (-600, -120, 249), (640, -300, 247), (720, 90, 251)]
# t721u heading-consistency: the anchorage queue shares the hero's heading (ship2 crosses P2 at ~203 deg screen); the whole formation is
# rotated with it (screen-space rotation of the offsets) so spacing between hulls is unchanged
QROT = -45.0
def _rot(de, dn, d=QROT):
    import math
    r = math.radians(d); x, y = de, -dn; return x * math.cos(r) - y * math.sin(r), -(x * math.sin(r) + y * math.cos(r))
QSHIPS = [dict(at=off_m(P2, *_rot(de, dn)), heading=hd + QROT, length_m=SHIP_M) for de, dn, hd in QOFF]
QA = [[-79.885, 9.445], [-79.865, 9.432], [-79.90, 9.462], [-79.848, 9.452], [-79.872, 9.47]]          # Atlantic anchorage outside the breakwater
for i, p in enumerate(QA): S["splines"][f"ANA{i}"] = dict(pts=[p, [p[0] - 0.0035, p[1] - 0.0028]], n_seg=2)
# t702u framing: every map graphic sits above the caption band (Shorts CC zone y >= 1220) -> view centres sit south of the subject
# t716u restage = faithful copy of GGT 3G9Ce2UK1fg (their own Panama Canal short) flow: open WIDE on the region, never static,
# continuous eased push onto the isthmus while the pin pulses, the subject fills/draws on the spoken word, numbers sit ON the map thing
S0 = [-79.75, 9.0, 650.0]   # loop view: western Caribbean + isthmus, canal 220 px above centre
CANW = [-79.80, 9.10, 210.0]
V = dict(S0=S0, U0=[-79.72, 9.05, 112.0], CANAL=[-79.77, 9.02, 86.0], LAKE=[-79.84, 9.07, 52.0], LOCKS=[-79.9124, 9.2647, 2.7],
         FLOW=[-79.73, 9.04, 88.0], ANCH=[P2[0], round(P2[1] - 300 * (1.4 / 1080) / 111.0, 5), 1.4])
S["camera"] = dict(loop=True, views=dict(S0=V["S0"]), start="S0", segs=[
  # L024: every move >= 1.6 s, eased, >= 2.5 s apart; zoom <= 2.6 ln/s; the hero shots blend in/out over >= 2 s
  [0.0, 3.2, CANW, "move"],
  [3.2, 6.6, [-79.78, 9.05, 95.0], "move"],
  [6.6, "b:L02-0.5", [-79.775, 9.02, 82.0], "drift"],
  ["b:L02-0.5", "a:L03+1.6", V["LAKE"], "move"],
  ["a:L03+1.6", "b:L03-0.5", [-79.845, 9.075, 46.0], "drift"],
  ["b:L03-0.5", "a:L04+2.1", V["LOCKS"], "move"],
  ["a:L04+2.1", "a:L04+2.7", [-79.9124, 9.2652, 2.55], "drift"],
  ["a:L04+2.7", "a:L05+0.9", [-79.755, 9.045, 70.0], "move"],
  ["a:L05+0.9", "a:L06+0.15", [-79.755, 9.05, 67.0], "drift"],
  ["a:L06+0.15", "w:L06:9+0.5", V["ANCH"], "move"],
  ["w:L06:9+0.5", "b:L06-1.0", [V["ANCH"][0] - 0.0005, V["ANCH"][1], 1.15], "drift"],
  ["b:L06-1.0", "a:L07+3.15", [-79.72, 9.05, 92.0], "move"],
  ["a:L07+3.15", "TOT-2.0", [-79.725, 9.05, 86.0], "drift"],
  ["TOT-2.0", "TOT-0.08", "S0", "move"],
  ["TOT-0.08", "TOT", "S0", "drift"]],
 track=[
  dict(tag="ship2", t0="w:L06:9-1.4", t1="b:L06-0.6", k=1.0, rin=1.4, rout=1.2, off=[0.0, -340.0],
       preset="lateral_glide", glide=0.45, hold_t="w:L06:9", angle="top-down", asset="container_neopanamax_photoreal_3d", grading="hazy_dry_season", livery=dict(warm=0.45, sat=0.92))])
SIZE = tsize(P1[1])
SHIP = "container_neopanamax_photoreal_3d.png"
SIZE2 = tsize(P2[1])
WAKE = lambda v: dict(file="wake_photoreal_matte.png", length=2.9, flow=0.55, boil=0.018, trail=round(2.0 + 0.25 * v, 2))   # trail length grows with speed
L1 = polylen(SH1); L2 = polylen(SH2)
PROG1 = [[0.0, round(U1, 6)], [60.0, round(U1 + V1 * 60.0 / L1, 6)]]                                   # constant 9 m/s (no speed-ups)
U2 = (polylen(SH2[:3]) - 2.0 * V2) / L2                                                                 # at P2 2.0 s after w:L06:4 (~ hold_t)
# true scale at the 1 km camera floor: a 240 m hull is 259 px - the hero-size floor follows the camera floor instead of inflating the hull (t702u)
HEROCA = dict(hero_min=250.0)
PROG1E = [[0.0, round(U1 - V1 * 1.6 / L1, 6)], [3.0, round(U1 + V1 * 1.4 / L1, 6)]]                 # loop tail: same hull back at P1 at TOT
PROG2 = [[0.0, round(U2, 6)], [20.0, round(U2 + V2 * 20.0 / L2, 6)]]
ACP = [[-79.915, 9.300], [-79.9142, 9.290], AC_N]
LOCKSHIPS = [dict(route="@AC_PATH", speed=0.8, s0=round(polylen(ACP) + f * dist_m(AC_N, AC_S), 1), length_m=SHIP_M, wake=False) for f in (0.165, 0.50, 0.835)]
# t703u readable-scale policy (fc_shipscale.DEFAULT, GGT Red Sea 50Hvy @13.5 s ~0.15 W ships): close shots true, wide shots ease to ~162 px
S["ship_scale"] = dict(preset="readable", sun_dir=[0.95, -0.31], wide_px=200.0)   # t721u: wide fleet hulls read as ships   # one line (fc_shipscale preset); sun: the real ship's shadow in gatunlocks16_hr falls E-NE
# t703u: readable-size traffic only where the water is wide enough to hold an enlarged hull in wide frames (Limon Bay, open Gatun Lake,
# Pacific approach) - no enlarged hulls sitting on the land beside the narrow Culebra Cut / Miraflores channel
TRAFFIC = [dict(route="@SPINE", speed=v, s0=s0, length_m=SHIP_M, wake_a=0.9) for s0, v in ((75500, 6.0),)]
TRAFFIC_ATL = [dict(route="@SPINE", speed=v, s0=s0, length_m=SHIP_M, wake_a=0.9) for s0, v in ((2100, 6.0), (24100, 5.0))]   # Limon Bay + lake ships join after the ZERO PUMPS pill (t703u review: a wake touched the pill)
MATCH = dict(mask_layer="pan10_hr")
A = []
A.append(dict(beat="all", type="GS.DaylightClarityFX", t0=0.0, t1="TOT", kw=dict(alpha=0.2, col=[255, 200, 110], fi=0.01, fo=0.01, tag="clarity")))
# ---- L01 hook: Neopanamax container ship pushing in toward the Atlantic entrance, then the whole canal
FLEET = [dict(route="@FL1", speed=7.0, s0=round(dist_m([-79.94, 9.72], [-79.932, 9.58]), 0), length_m=SHIP_M, wake_a=0.55),
         dict(route="@FL2", speed=7.0, s0=round(dist_m([-79.42, 9.95], [-79.44, 9.76]), 0), length_m=SHIP_M, wake_a=0.55),
         dict(route="@FL3", speed=7.0, s0=round(dist_m([-80.44, 9.80], [-80.42, 9.60]), 0), length_m=SHIP_M, wake_a=0.55)]   # t721u: spread ~55 km apart, all heading S (no declutter dimming)
WAKE_S = dict(file="wake_photoreal_matte.png", length=1.6, near=0.95, flow=0.55, boil=0.012, trail=1.1)   # near plate overlaps the first far stamp (no detached foam)       # short, hull-scaled (no fan many hulls wide)
A.append(dict(beat="L01", type="PayoffRoutesFX", as_="CanalPinFX", t0=0.25, t1=3.0, kw=dict(routes=[], nodes=[dict(at=[-79.80, 9.25], col=GOLD, r=70)], tag="canal_pin"), shows=["canal"]))
A.append(dict(beat="L01", type="TrueFleetFX", as_="ApproachFleetFX", t0="on:L01:4-0.3", t1=3.6, kw=dict(ships=FLEET, tag="approach_fleet", key=False, declutter=False, wake_photo=WAKE_S, fade_km=[330.0, 520.0], fi=0.5, fo=0.6), shows=["ship", "cargo"]))
A.append(dict(beat="L01", type="GS.StateFillFX", as_="LakeLiftFX", class_attrs=dict(phenomenon=True), t0="on:L01:6-0.25", t1="w:L01:11", args=[[LAKE]], kw=dict(col=[70, 200, 235], fill_a=0.42, core=4.5, glow=16, inner=30, stagger=0.0, tag="lake_lift")))
A.append(lab("L01", "26 M UP", [0.61, 0.503], "@GATUN_LAKE_L", "on:L01:6", "w:L01:10", word=("L01", 6), cap=0.040, bend=0.22))   # position from fc_place
A.append(dict(beat="L01", type="GlowSplineFX", as_="CanalSpineFX", class_attrs=dict(phenomenon=True, z=12), t0="on:L01:8", t1="w:L02:10",
              kw=dict(spline="@SPINE", col=CYAN, core_w=6.5, glow_w=22.0, head=True, grow=1.4, tag="spine1",
                      halo=dict(col=CYAN, a=0.34, pulse=0.07, freq=3.6, width=70.0, blur=14), sweep=dict(period=1.8, len=0.14, n=3, col=WHITE, w=12.0, a=0.9),
                      label=pill("ATLANTIC TO PACIFIC", 540, 236, fg=CYAN, border=CYAN, anim="ee", delay=1.0, until=3.0)), shows=["canal"]))
# ---- L02 the French sea-level attempt (1881) and why it stopped
A.append(dict(beat="L02", type="BlockedTrajectoriesFX", as_="FrenchTrenchFX", class_attrs=dict(phenomenon=True), t0="on:L02:4", t1="b:L02+0.7",
              kw=dict(tracks=["@TRENCH_A", "@TRENCH_P"], stagger=0.35, grow=1.4, x_at=2.6, x_r=56.0, width=13.0, tag="french_trench")))
A.append(dict(beat="L02", type="GM.BigNum", t0="on:L02:8", t1="w:L02:10+0.45", args=["1881", "@CULEBRA", 150], kw=dict(col=RED, enter="pop", off=[40, -160], word=["L02", 8], beat_end="=w:L02:10+0.45", bob=4.0)))
for nm, ic, wi, t1, off in (("disease", "lib:fluent/mosquito", 11, "on:L02:12", [-330, -60]), ("landslides", "lib:fluent/warning", 12, "on:L02:14+0.6", [-120, -340]),
                            ("debt", "lib:fluent/money_with_wings", 14, "b:L02-0.05", [120, -440])):
    A.append(dict(beat="L02", type="GM.Prop", as_="CauseIconFX", class_attrs=dict(phenomenon=True, qc_kind="icon"), t0=f"on:L02:{wi}", t1=t1, args=[ic, "@CULEBRA"], kw=dict(size=240, off=off, word=["L02", wi], beat_end="=" + t1, bob=3.0), shows=[nm]))
# ---- L03 dam the Chagres -> Gatun Lake 26 m above the sea
A.append(dict(beat="L03", type="GlowSplineFX", as_="ChagresFX", class_attrs=dict(phenomenon=True), t0="a:L03", t1="b:L03-1.2",
              kw=dict(spline="@CHAGRES", col=[80, 200, 255], core_w=5.0, glow_w=28.0, head=True, grow=1.3, tag="chagres",
                      halo=dict(col=[80, 200, 255], a=0.22, pulse=0.06, freq=3.0, width=52.0, blur=12), sweep=dict(period=1.3, len=0.10, n=3, col=WHITE, w=9.0, a=0.9))))
A.append(dict(beat="L03", type="PayoffRoutesFX", as_="GatunDamFX", t0="on:L03:2", t1="b:L03+0.1",
              kw=dict(routes=[], nodes=[dict(at="@GATUN_DAM", col=GOLD, r=62)], tag="gatun_dam",
                      riders=[])))
A.append(lab("L03", "GATUN DAM", [0.25, 0.30 - 320 / 1920], "@GATUN_DAM", "on:L03:2", "on:L03:7", word=("L03", 2), cap=0.026, bend=0.2))
A.append(dict(beat="L03", type="GS.StateFillFX", as_="LakeFillFX", class_attrs=dict(phenomenon=True), t0="on:L03:6-0.4", t1="b:L03-1.2", args=[[LAKE]], kw=dict(col=[70, 175, 215], fill_a=0.40, core=5.5, glow=18, inner=34, stagger=0.0, tag="lake_fill")))
A.append(lab("L03", "GATUN LAKE", [0.58, 0.525], "@GATUN_LAKE_L", "on:L03:7", "on:L03:9-0.05", word=("L03", 7), cap=0.024, bend=-0.2))
A.append(dict(beat="L03", type="GM.BigNum", t0="on:L03:9-0.1", t1="b:L03-0.45", args=["26 M HIGH", "@GATUN_LAKE_L", 84], kw=dict(col=TEAL, enter="pop", off=[-200, -400], word=["L03", 9], beat_end="=b:L03-0.45", bob=4.0)))
# ---- L04 Agua Clara: 3 lock chambers light up in turn while a Neopanamax ship climbs them, then the Culebra Cut
for i, (nm, t0) in enumerate((("LockStep1FX", "a:L04+0.2"), ("LockStep2FX", "a:L04+0.55"), ("LockStep3FX", "a:L04+0.9"))):
    A.append(dict(beat="L04", type="GlowSplineFX", as_=nm, class_attrs=dict(phenomenon=True, z=12), t0=t0, t1="w:L04:7+0.4",
                  kw=dict(spline=f"@AC_S{i+1}", col=[80, 235, 255], core_w=5.0, glow_w=20.0, head=False, grow=0.5, tag=f"lockstep{i+1}",
                          halo=dict(col=[80, 235, 255], a=0.30, pulse=0.10, freq=2.6 + 0.4 * i, width=95.0, blur=18), sweep=dict(period=1.5, len=0.35, n=1, col=WHITE, w=12.0, a=0.8))))
A.append(dict(beat="L04", type="PayoffRoutesFX", as_="LockClimbFX", class_attrs=dict(phenomenon=True), t0="b:L03-0.4", t1="w:L04:7+0.3",
              kw=dict(routes=[], riders=[], tag="lock_climb",
                      ), shows=["lock"]))
A.append(dict(beat="L04", type="GM.CountryLabel", t0="a:L04+1.2", t1="w:L04:7", args=["3 STEPS = 26 M", [-79.9124, 9.2711]], kw=dict(cap=0.021, tilt=-4.0, off=[-240, 40], word=["L04", 5], beat_end="=w:L04:7")))
A.append(dict(beat="L04", type="TrueFleetFX", as_="LockShipsFX", t0="b:L03-1.0", t1="a:L05+0.5", kw=dict(ships=LOCKSHIPS, tag="lock_ships", key=False, max_factor=1.0, fade_km=[3.4, 6.0]), shows=["ship"]))
A.append(dict(beat="L04", type="TrueFleetFX", as_="CanalTrafficFX", t0="a:L05-0.6", t1="TOT-1.0", kw=dict(ships=TRAFFIC, tag="canal_traffic", wake_photo=WAKE_S, key=False), shows=["ship"]))
A.append(dict(beat="L06", type="TrueFleetFX", as_="CanalTrafficAtlFX", t0="a:L06+0.4", t1="a:L07+0.2", kw=dict(ships=TRAFFIC_ATL, tag="canal_traffic_atl", wake_photo=WAKE_S, key=False), shows=["ship"]))
A.append(dict(beat="L04", type="GlowSplineFX", as_="CulebraCutFX", class_attrs=dict(phenomenon=True), t0="w:L04:12", t1="w:L05:7",
              kw=dict(spline="@CUTSEG", col=GOLD, core_w=6.5, glow_w=24.0, head=True, grow=0.8, tag="culebra",
                      halo=dict(col=GOLD, a=0.26, pulse=0.09, freq=3.5, width=44.0, blur=12), sweep=dict(period=1.3, len=0.18, n=2, col=WHITE, w=10.0, a=0.85)),
              shows=["canal"]))
A.append(lab("L04", "CULEBRA CUT", [0.62, 0.30], [-79.693, 9.112], "w:L04:12+0.25", "w:L05:6-0.6", word=("L04", 12), cap=0.028, bend=-0.2))
# ---- L05 zero pumps: lake water falls by gravity through the locks into both oceans; 200 million litres per ship
for nm, sp in (("FlowAtlFX", "@FLOW_ATL"), ("FlowPacFX", "@FLOW_PAC")):
    A.append(dict(beat="L05", type="GlowSplineFX", as_=nm, class_attrs=dict(phenomenon=True), t0="a:L05+0.4", t1="b:L05+0.3",
                  kw=dict(spline=sp, col=[80, 200, 255], core_w=7.0, glow_w=26.0, head=False, grow=0.7, tag=nm.lower(),
                          halo=dict(col=[80, 200, 255], a=0.30, pulse=0.08, freq=3.2, width=50.0, blur=14), sweep=dict(period=1.0, len=0.16, n=3, col=WHITE, w=12.0, a=0.95))))
A.append(dict(beat="L05", type="PayoffRoutesFX", as_="ZeroPumpsFX", t0="a:L05+0.1", t1="b:L05+0.3",
              kw=dict(routes=[], nodes=[dict(at="@GATUN_LAKE_L", col=[80, 200, 255], r=70)], tag="zero_pumps",
                      label=pill("ZERO PUMPS: GRAVITY ONLY", 540, 170, fg=CYAN, border=CYAN, anim="ee", dur=0.6, delay=0.3, until=3.5))))
A.append(dict(beat="L05", type="GM.BigNum", t0="on:L05:6", t1="b:L05+0.2", args=["200M LITERS", "@GATUN_LAKE_L", 86], kw=dict(col=CYAN, enter="pop", off=[360, -40], word=["L05", 6], beat_end="=b:L05+0.2", bob=4.0)))
# ---- L06 drought: lake runs low, ships queue at the anchorage, one bid ~$4M to skip the line
A.append(dict(beat="L06", type="GS.StateFillFX", as_="LakeLowFX", class_attrs=dict(phenomenon=True), t0="a:L06-0.4", t1="a:L06+1.0", args=[[LAKE]], kw=dict(col=[255, 140, 40], fill_a=0.48, core=5.5, glow=18, inner=34, stagger=0.0, tag="lake_low")))
A.append(dict(beat="L06", type="PayoffRoutesFX", as_="DroughtLowFX", t0="a:L06-0.2", t1="a:L06+1.0",
              kw=dict(routes=[], nodes=[dict(at="@GATUN_LAKE_L", col=ORG, r=80)], tag="drought_low")))
A.append(dict(beat="L06", type="SeaSurfaceFX", t0="a:L06+0.8", t1="a:L07+2.8", kw=dict(tag="sea_ship2", tile_km=0.5, a=0.95, photo="ocean_photo_seamless.jpg",
              glint=dict(file="ocean_glint.png", x=0.25, y=0.22, r=0.8, a=0.75), k_full=55.0, k_max=130.0, drift_kmps=[-0.02, 0.02], match=[30, 64, 100], match_k=0.5, **MATCH)))
A.append(dict(beat="L06", hero="container_neopanamax_photoreal_3d", as_="Ship2FX", class_attrs=HEROCA, t0="w:L06:4", t1="b:L06+0.4",
              kw=dict(file=SHIP, livery=dict(warm=0.45, sat=0.92), route="@SHIP2", dur=9.0, tag="ship2", screen_px=520.0, prog=PROG2, size=SIZE2, wake_photo=WAKE_S),
              shows=["ship"]))
A.append(dict(beat="L06", type="TrueFleetFX", as_="AnchorQueueFX", t0="a:L06+0.45", t1="b:L06", kw=dict(ships=QSHIPS, tag="anchor_queue", fade_km=[2.0, 3.6]), shows=["ship"]))
A.append(dict(beat="L06", type="GM.BigNum", t0="on:L06:12", t1="b:L06-0.3", args=["$4M BID", P2, 150], kw=dict(col=GOLD, off=[0, -160], word=["L06", 12], beat_end="=b:L06-0.3", bob=4.0)))
# ---- L07 payoff: 82 km of canal, ships through it, all lifted by rain-fed lake water; loop to U0
A.append(dict(beat="L07", type="GlowSplineFX", as_="CanalSpineFX", class_attrs=dict(phenomenon=True, z=12), t0="a:L07+1.0", t1="TOT-2.1",
              kw=dict(spline="@SPINE_R", col=CYAN, core_w=6.5, glow_w=22.0, head=True, grow=1.0, tag="spine2",   # grows from the Pacific end the camera is pulling out of
                      halo=dict(col=CYAN, a=0.26, pulse=0.07, freq=3.6, width=40.0, blur=12), sweep=dict(period=1.6, len=0.12, n=2, col=WHITE, w=10.0, a=0.9)), shows=["canal"]))
A.append(dict(beat="L07", type="GS.StateFillFX", as_="LakeRainFX", class_attrs=dict(phenomenon=True), t0="on:L07:13", t1="TOT-2.1", args=[[LAKE]], kw=dict(col=[40, 190, 235], fill_a=0.44, core=4.5, glow=16, inner=30, stagger=0.0, tag="lake_rain")))
A.append(dict(beat="L07", type="GM.CountryLabel", t0="a:L07+1.1", t1="w:L07:10", args=["82 KM", ["scr", 0.70, 0.19]], kw=dict(cap=0.060, tilt=-4.0, word=["L07", 2], beat_end="=w:L07:10")))   # no arrow: the glowing 82 km spine grows beside it as the camera frames the canal (anchor rule)   # number on "82"; arrow lands once the pull-out frames the canal (zoom-fit)
A.append(dict(beat="L07", type="PayoffRoutesFX", as_="CanalPayoffFX", t0="w:L07:6-0.2", t1="TOT-2.2",
              kw=dict(routes=[],
                      nodes=[dict(at="@GATUN_LAKE_L", col=[80, 200, 255], r=70)],
                      riders=[], tag="canal_payoff",
                      label=pill("LIFTED BY RAINWATER", 540, 236, fg=CYAN, border=TEAL, size=56, pad_x=30, pad_y=14, anim="ee", dur=0.7, delay=0.6, gate=True)),
              shows=["canal"]))
for a in A:
    if "as_" in a: a["as"] = a.pop("as_")
    if a.get("type") in ("GlowSplineFX", "PayoffRoutesFX", "SpeedPinsFX", "PhotoCalloutFX", "BlockedTrajectoriesFX", "TrueFleetFX") or a.get("hero"):
        a["kw"].setdefault("screen_px", 400.0)
S["actors"] = A
S["qc_closeups"] = dict(approach_fleet=dict(name="approach_fleet_closeup", t=3.4, center=[540, 600], crop=1000),
                        ship2=dict(name="anchorage_ship_closeup", t="w:L06:12", center=[540, 760], crop=1080),
                        lock_climb=dict(name="locks_closeup", t="a:L04+1.8", center=[540, 620], crop=900),
                        gatun_dam=dict(name="lake_closeup", t="w:L03:10", center=[540, 600], crop=1000),
                        zero_pumps=dict(name="flow_closeup", t="w:L05:10", center=[540, 600], crop=1000),
                        canal_payoff=dict(name="ending_closeup", t="TOT-0.6", center=[540, 650], crop=1060))
S["decl"] = [["CauseIconFX", "prop", "3D cause icons on the spoken word over the blocked Culebra trench: mosquito=disease, warning=landslides, money=debt (GGT 3G9Ce2UK1fg 27-30 s)"],
             ["Prop", "prop", "3D icons on the spoken cause / payoff word: mosquito=disease, warning=landslides, money=debt, rain cloud=rainwater (GGT 3G9Ce2UK1fg 27-30 s hazard icons)"],
             ["CountryLabel", "label", "dam / lake / cut names on their spoken word (rule K)"],
             ["BigNum", "number", "26 m climb, 1881, 200M liters, $4M bid and 82 km as big text (rule L3)"]]
S["focus"] = dict(L01="ApproachFleetFX", L02="FrenchTrenchFX", L03="GatunDamFX", L04="LockClimbFX", L05="FlowAtlFX", L06="Ship2FX", L07="CanalPayoffFX")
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
S["cloud_ok"] = dict(gatun14m_hr="scattered cumulus over the rainforest around Gatun", world4="NASA Blue Marble NG global base", pan7_hr="tropical coastal clouds over Central America", pan10_hr="tropical rainforest cumulus specks outside the canal corridor",
                     gatun13w_hr="scattered cumulus over the rainforest", gatunlocks16_hr="a thin cloud wisp over the old Gatun Locks, west of the framed Agua Clara chambers")
S["cover_ok"] = dict(gatun14m_hr="Agua Clara locks dive 18-3 km (t721u sharp intermediate z14 plate)", pan7_hr="wide Panama frames over world4", pan10_hr="canal-wide frames", gatun13w_hr="Gatun Lake / Culebra frames", gatunlocks16_hr="Agua Clara locks close-up (<= 3 km wide)")
S["layers"] = [["world4", 0, 0, 0], ["pan7_hr", 6000, 9000, 0.08], ["pan10_hr", 42000, 58000, 0.08], ["gatun13w_hr", 195000, 220000, 0.08], ["gatun14m_hr", 560000, 720000, 0.08], ["gatunlocks16_hr", 2450000, 2600000, 0.08]]
S["blurs"] = []
E_ = copy.deepcopy(K["episode"]); E_["extra_sfx"] = [["w:L07:13", "ding", -4]]; E_["globe"] = []; E_.pop("globe_style", None); E_["music"]["seed"] = 33
S["episode"] = E_
S["length"] = dict(min=41.0, max=43.5)   # t721u: approved voice track, no re-voicing (length range is per-episode now)
S["thumb"] = dict(v2="thumb_v2.json", text=["26 M", "CLIMB OVER LAND"], text_small=["LOCK STEP", "82 KM CANAL", "ATLANTIC", "PACIFIC"], hero="real Gatun Locks photo extreme close-up (closeup preset) + lift caliper + 82 km map card",
                  t=None, label="Panama Canal", why="title: Why Ships Must Climb 26 Meters Over Land to Cross the Panama Canal (t693u thumb v2 closeup)")
json.dump(S, open("episode.json", "w"), indent=1, ensure_ascii=False)
print("actors", len(A))
