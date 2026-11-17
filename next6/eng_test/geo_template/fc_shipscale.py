"""fc_shipscale — READABLE-SCALE ship policy (t703u 중현 님: "현실성있게 다가가지만, 어느정도 유도리있게 가야지. 우리가 레퍼런스 삼았던 그 영상들을
분석하면서 어떻게 하겠다 정리했었던 것도 있고" / "어떤 방향으로 구도나 크기나 이런걸 잘잡아가자" / "사실상 레퍼런스에서 답이 다 있었어" /
"사실적인 요소를 잘녹이는 포인트를 가져갈 필요도 있겠지").  Supersedes the strict ground-true rule of L042 (t702u) for ship SIZE only.

Grounded in our reference notes (not invented):
  * research1021/PRERENDER_CHECKLIST.md (s) + MAP_FORMAT.md rule s - Kansai lesson "the tanker was a speck": key vehicles must read on a
    phone, median drawn size >= 6 % of frame width; "draw ships/planes at a minimum screen size, not true scale".
  * GGT 50Hvy-PZMaM (Red Sea, 4.6M views) @12-16 s (ggt_channel_study bible #29 "Top-Down Tanker Cutouts"; measured 2026-10-30 on the
    360x640 source): photoreal top-down container ships with wakes in a ~300 km-wide view drawn ~0.15-0.17 W long, all ships the
    SAME size, heading along the sea, camera stays wide (no zoom just to show a ship).  oGrW_SVy-UI @58 s: sailing-ship props ~0.3 W
    on a wide map.  MYles8JV_1Q @46 s: route vehicle ~0.06 W riding a wide route.
  * research1021/GGT_PLAYBOOK.md R16 / section I: standard props 250-350 px, hero props 450-600 px, heroes map-anchored, nothing in the
    caption band; ggt_motion EaseCam: every change eased, no pops.  GGT_MASTER_50VID_BIBLE M1: "never a static wide shot with tiny" items.
Policy (per-episode configurable through episode.json "ship_scale"; hormuz / kourou reuse the DEFAULT):
  1. close shots stay TRUE scale (hull px = length_m x camera px/m);
  2. as the camera widens the drawn hull eases (smooth soft-max, power p) toward a readable floor `wide_px` (~0.15 W, the GGT Red Sea
     size) instead of shrinking to a speck - it never pops, it is a continuous function of the camera width;
  3. ONE scale factor per frame for every ship (factor = drawn px / true px depends only on the view) -> no big+small mix;
  4. readability gate: key ships fully on screen must be >= read_min_px (0.11 W) - no 2-4 px specks;
  5. realism points blended in (fc_truefleet / HeroShipFX): photoreal hull texture, ONE world-fixed sun direction for every cast
     shadow (matches the satellite plates: the real ship in gatunlocks16_hr casts its shadow to the E-NE), soft contact/cast shadow
     on the water, hull-attached Kelvin wake whose far trail is world-anchored and decimated by octave (no sliding, no flicker).
  mode="true" restores the strict t702u ground-true rule."""
import math, json, os
R_E = 6371000.0
DEFAULT = dict(mode="readable", wide_px=162.0, p=6.0, frame_tol=0.15, read_min_px=120.0, gate_key_only=True,
               sun_dir=(0.95, -0.31), sun_len=0.045, sun_blur=0.020, sun_a=0.55,          # cast shadow: screen dir, len/blur in hull lengths
               declutter=1.15,
               wide_style="enlarged", icon_f=(1.6, 3.0), icon_rim=2.3)   # t703u 06:51 "화면을 크게 잡을 때는 ... 아이콘 느낌처럼 가던지 / 줌 될때는 자세하게":
               # wide_style "enlarged" = the photoreal hull + wake just drawn bigger (GGT Red Sea 50Hvy); "icon" = the same 3D hull read as a GGT
               # map prop (2.3 px white rim like the GGT cut-outs J2, soft drop shadow, wake toned down) - crossfaded in as the frame factor goes
               # icon_f[0] -> icon_f[1], so zoomed shots always show the detailed photoreal hull, wake, foam and shadow.
def icon_w(f, pol=None):
    pol = pol or POLICY
    if pol.get("wide_style") != "icon": return 0.0
    a, b = pol["icon_f"]; x = min(1.0, max(0.0, (f - a) / max(1e-6, b - a))); return x * x * (3 - 2 * x)                                                             # fade a ship whose hull overlaps a higher-priority one
PRESETS = {"readable": {}, "readable_icon": dict(wide_style="icon"), "true": dict(mode="true")}
POLICY = dict(DEFAULT)
def configure(over=None):
    """over: None (DEFAULT = "readable") | preset name | dict(preset=name, **overrides)."""
    POLICY.clear(); POLICY.update(DEFAULT)
    if isinstance(over, str): over = dict(preset=over)
    if over:
        over = dict(over); POLICY.update(PRESETS[over.pop("preset", "readable")]); POLICY.update(over)
    return POLICY
def configure_from_episode(path):
    try: configure(json.load(open(path)).get("ship_scale"))
    except Exception: configure(None)
def px_per_m(view, lat): return view[2] / (R_E * math.cos(math.radians(lat)))
def true_px(view, lat, length_m): return px_per_m(view, lat) * length_m
def _lat_c(view): return math.degrees(2 * math.atan(math.exp(view[1])) - math.pi / 2)
def factor(view, lat=None, ref_m=240.0, pol=None):
    """drawn/true scale factor for this camera view (one value per frame; ref hull 240 m)."""
    pol = pol or POLICY
    if pol.get("mode") == "true": return 1.0
    lat = _lat_c(view) if lat is None else lat; tp = true_px(view, lat, ref_m); p = pol["p"]
    return (tp ** p + pol["wide_px"] ** p) ** (1.0 / p) / max(1e-9, tp)
def draw_px(view, lat, length_m, pol=None):
    """drawn hull length: true x the frame's single factor (ref-hull based so mixed hull lengths keep their real ratio)."""
    return true_px(view, lat, length_m) * factor(view, None, pol=pol)
