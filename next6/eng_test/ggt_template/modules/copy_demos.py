"""Stage A copy plans: same geography + framing as each paired ref, with
ColorGrade + CloudVignette layered on the normal mercator (not a new basemap).
Each planner returns (keys, holds, elements) for render_clip / render_still.
"""
from __future__ import annotations
from .core import W, H, WHITE, plan_glides
from . import extras, boundary
from .extras import MONTSERRAT_BOLD
ROBOTO_VAR = "/usr/share/fonts/truetype/sand-box/google/Roboto/Roboto-VariableFont_wdth,wght.ttf"
COPY_CAPTION_FONT = ROBOTO_VAR  # glyph-matched to Brazil refs (Roboto 500)
from .flow import FlowRoutes
from . import timeline as tlmod
from . import network as netmod

TOTAL = 10.0
# Nagasaki hypocenter (ref4 rings / street land)
NAG_LON, NAG_LAT = 129.863, 32.773
HIRO_LON, HIRO_LAT = 132.455, 34.386

_REG = None


def reset_reg():
    global _REG
    _REG = None


def _reg():
    global _REG
    if _REG is None:
        try:
            from .copy_register import load_register
            _REG = load_register() or {}
        except Exception:
            _REG = {}
    return _REG


def _rec(mod, t):
    return ((_reg().get(mod) or {}).get(f'{float(t):.1f}')) or {}


def _cam_key(mod, t, fallback, hold_start=1.0):
    rec = _rec(mod, t)
    cam = rec.get('cam') or list(fallback)
    if abs(float(t) - float(hold_start)) > 0.05:
        try:
            from .copy_register import authored_for_effective
            lon, lat, hd = authored_for_effective(cam[0], cam[1], cam[2], t, hold_start)
            return (lon, lat, hd)
        except Exception:
            return tuple(cam[:3])
    return tuple(cam[:3])


def _caption(text, a, b, y=1370, fs=50, col=None, host=None, weight=400, stroke=0,
             rec=None):
    if rec and rec.get('caption'):
        cap = rec['caption']
        y = int(cap.get('cy') or y)
        target_w = cap.get('w')
        target_h = cap.get('h')
        if target_h or target_w:
            from .core import text_sprite
            import numpy as _np
            best_fs, best_err = fs, 10 ** 9
            for trial in range(32, 84):
                spr = text_sprite(text, size=trial, col=(222, 226, 232), stroke=stroke,
                                  font_path=COPY_CAPTION_FONT, weight=weight)
                arr = _np.asarray(spr)
                lum = arr[:, :, 0] * 0.299 + arr[:, :, 1] * 0.587 + arr[:, :, 2] * 0.114
                ys, xs = _np.where((arr[:, :, 3] > 16) & (lum > 180))
                if len(xs) < 4:
                    continue
                fw = int(xs.max() - xs.min() + 1)
                fh = int(ys.max() - ys.min() + 1)
                # Prefer cap-height; width is a tie-breaker so tracking stays tight.
                err = 0.0
                if target_h:
                    err += abs(fh - int(target_h)) * 2.0
                if target_w:
                    err += abs(fw - int(target_w)) * 0.35
                if err < best_err:
                    best_err, best_fs = err, trial
            fs = best_fs
    if rec and rec.get('caption_rgb'):
        raw = [float(x) for x in rec['caption_rgb']]
        # Use the measured grey-white; a grey pull dropped descenders below
        # the lum>205 detector and cut caption IoU (h 28 vs ref 38).
        col = col or tuple(int(round(c)) for c in raw)
    col = col or (208, 212, 218)
    fit_box = dict(rec['caption']) if rec and rec.get('caption') else None
    if fit_box:
        # Match the detected ref box exactly (no stroke halo to compensate).
        fit_box['h'] = max(8, int(round(float(fit_box.get('h') or 38))))
        fit_box['w'] = max(8, int(round(float(fit_box.get('w') or 200))))
    return extras.KineticTrail(text, a=a, b=b, anchor=(W / 2, y), fs=fs, col=col,
                               font_path=COPY_CAPTION_FONT, stroke=stroke, weight=weight,
                               host=host, fit_box=fit_box)


def _clouds(mod, t_a, t_b, host, fallback_preset='brazil_puff'):
    rec = _rec(mod, t_a if t_a >= 1 else t_b)
    # prefer the rec whose time is inside [t_a, t_b]
    for key, rec_k in (_reg().get(mod) or {}).items():
        try:
            tt = float(key)
        except Exception:
            continue
        if t_a - 0.05 <= tt <= t_b + 0.05:
            rec = rec_k
            break
    if not rec:
        extras.CloudVignette(fallback_preset, t_a, t_b, host=host)
        return
    kw = {}
    if rec.get('window'):
        kw['window'] = tuple(rec['window'])
    if rec.get('fog_frac') is not None:
        kw['target_coverage'] = float(rec['fog_frac'])
    if rec.get('lit'):
        kw['lit'] = tuple(rec['lit'])
    if rec.get('belly'):
        kw['belly'] = tuple(rec['belly'])
    if rec.get('cloud_rgb'):
        kw['match_rgb'] = tuple(rec['cloud_rgb'])
        kw['color'] = tuple(rec['cloud_rgb'])
    if rec.get('puff_cells'):
        kw['puff_cells'] = float(rec['puff_cells'])
    if rec.get('clear_contour'):
        kw['clear_contour'] = rec['clear_contour']
    if rec.get('hole_inset') is not None:
        kw['hole_inset'] = float(rec['hole_inset'])
    if rec.get('top_margin') is not None:
        kw['top_margin'] = float(rec['top_margin'])
    if rec.get('cloud_gap') is not None:
        kw['cloud_gap'] = float(rec['cloud_gap'])
    if rec.get('cloud_unsharp') is not None:
        kw['cloud_unsharp'] = float(rec['cloud_unsharp'])
    extras.CloudVignette(fallback_preset, t_a, t_b, host=host, **kw)


def plan_flow():
    """Brazil Cape t=25 Old World → t=30 Americas, parchment grade + edge clouds."""
    c4 = _cam_key('flow', 4.0, (68.0, 34.0, 330.0), hold_start=1.0)
    c68 = _rec('flow', 6.8).get('cam') or [-98.0, 44.0, 100.0]
    keys, holds = plan_glides([
        (1.0, c4[0], c4[1], c4[2]),
        (4.3, c4[0], c4[1], c4[2]),
        (6.8, c68[0], c68[1], c68[2]),
    ], TOTAL)
    el = []
    recg = _rec('flow', 4.0)
    rec68 = _rec('flow', 6.8)
    pkw = dict(res=recg.get('basemap_res') or rec68.get('basemap_res') or '50m',
               simplify_deg=recg.get('simplify_deg') if recg.get('simplify_deg') is not None
               else rec68.get('simplify_deg') or 0.0,
               relief=0.16, land_mix=0.92, brightness=0.99)
    if recg.get('land_rgb'):
        pkw['land_rgb'] = tuple(int(x) for x in recg['land_rgb'])
    if recg.get('sea_rgb'):
        pkw['sea_rgb'] = tuple(int(x) for x in recg['sea_rgb'])
    if recg.get('coast_rgb'):
        pkw['coast_rgb'] = tuple(int(x) for x in recg['coast_rgb'])
    # A drawn coast stroke classifies as extra land (coast_rgb is warm
    # enough to pass the land test) and inflates p90 by ~25 px vs the
    # NE mask. The polygon split already makes a clean tan/teal join.
    pkw['coast_w'] = 0
    # Per-frame silhouette inset (picked by minimising chamfer to the ref).
    # Split at the same beat as the clouds so each locked camera gets its d.
    pkw4 = dict(pkw)
    pkw4['coast_smooth_method'] = recg.get('coast_smooth_method') or 'offset'
    pkw4['coast_smooth_px'] = float(recg.get('coast_smooth_px') if recg.get('coast_smooth_px') is not None else -1.0)
    pkw68 = dict(pkw)
    pkw68['coast_smooth_method'] = rec68.get('coast_smooth_method') or 'offset'
    pkw68['coast_smooth_px'] = float(rec68.get('coast_smooth_px') if rec68.get('coast_smooth_px') is not None else -3.0)
    extras.BasemapStyle('parchment', 0, 5.47, host=el, **pkw4)
    extras.BasemapStyle('parchment', 5.48, TOTAL, host=el, **pkw68)
    # Green Cape route (Atlantic → around the Cape → India)
    green = [
        {'lon': -17.0, 'lat': 14.7}, {'lon': -14.0, 'lat': 4.0},
        {'lon': -8.0, 'lat': -15.0}, {'lon': 8.0, 'lat': -34.0},
        {'lon': 18.5, 'lat': -36.2}, {'lon': 32.0, 'lat': -30.0},
        {'lon': 44.0, 'lat': -18.0}, {'lon': 55.0, 'lat': -4.0},
        {'lon': 72.8, 'lat': 13.0},
    ]
    # Ref t=25: green Cape to India + a short orange stub at Iberia only.
    # Do not draw a continuous orange path across south Asia to Japan.
    iberia_stub = [
        {'lon': -19.5, 'lat': 36.2},
        {'lon': -9.3, 'lat': 38.6},
    ]
    # Ref t=30: ONE orange dash leaving the ship east across the Atlantic.
    atlantic_dash = [
        {'lon': -75.35, 'lat': 17.73},
        {'lon': -52.0, 'lat': 20.8},
    ]
    # Short east-of-Japan stub visible in the t=25 ref (not a south-Asia path).
    japan_stub = [
        {'lon': 140.8, 'lat': 35.0},
        {'lon': 152.5, 'lat': 34.2},
    ]
    FlowRoutes([
        dict(id='cape_asia', role='alternate_cape', waypoints=green,
             volume=9.0, volume_by_year={2024: 9.0}, chokepoints=[],
             ship_frac=0.46),
        dict(id='iberia_stub', role='primary_red_sea', waypoints=iberia_stub,
             volume=4.0, volume_by_year={2024: 4.0}, chokepoints=[]),
        dict(id='atlantic_dash', role='primary_red_sea', waypoints=atlantic_dash,
             volume=4.0, volume_by_year={2024: 4.0}, chokepoints=[],
             ship_frac=0.0),
        dict(id='japan_stub', role='primary_red_sea', waypoints=japan_stub,
             volume=4.0, volume_by_year={2024: 4.0}, chokepoints=[]),
    ], 0.25, TOTAL, year=2024, highlight=None, host=el)
    for name in ('Spain', 'Portugal', 'Japan'):
        try:
            boundary.FactionTint(boundary.country_rings(name), 0.35, TOTAL,
                                 faction='amber', alpha=0.50, host=el, border_pins=False)
        except Exception:
            pass
    _clouds('flow', 0.0, 5.45, el)
    _clouds('flow', 5.50, TOTAL, el)
    _caption('of Japan and China', 0.5, 5.4, host=el, rec=_rec('flow', 4.0))
    _caption("it wasn’t Asia", 5.5, TOTAL, host=el, rec=_rec('flow', 6.8))
    return keys, holds, el


def plan_network():
    """6yqQ corridor: Mexico–Black Sea yellow line + red pins/X + '?'; then Pacific to Antarctica."""
    # t5: uniform mercator (similarity-only; no kx/ky). Acapulco → Odessa
    # (north Black Sea / Ukraine) so the corridor is steeper without distorting land.
    c4 = _cam_key('network', 4.0, (-32.0, 12.0, 260.0), 1.0)
    # t12: tilted meridian shot, Kamchatka at the top, grid above the north edge.
    c68 = _cam_key('network', 6.8, (158.6, -38.0, 180.0), 6.8)
    keys, holds = plan_glides([
        (1.0, c4[0], c4[1], c4[2]),
        (4.3, c4[0], c4[1], c4[2]),
        (6.8, c68[0], c68[1], c68[2]),
    ], TOTAL)
    el = []
    extras.ColorGrade('ge_teal', 0, TOTAL, host=el)
    # t5: Acapulco (Pacific Mexico) to Odessa (north Black Sea / Ukraine coast).
    # X marks then sit on Mexico, Iberia, Italy / the Balkans.
    netmod.Corridor('acapulco', 'odessa', 0.15, 5.35, distance_at=None, show_names=False,
                    a_ll=(-99.88, 16.86), b_ll=(30.7326, 46.4825), host=el, line_w=3)
    # Bold filled yellow '?' (Montserrat Black, dark shadow) at the measured
    # mid-Atlantic box (~73x77 px, centre 519,687).
    extras.KineticTrail('?', a=0.5, b=5.35, anchor=(519, 687),
                        fs=132, col=(255, 224, 17), font_path=MONTSERRAT_BOLD,
                        stroke=0, weight=900,
                        shadow=dict(dx=5, dy=8, blur=5, alpha=210), host=el)
    _caption('without touching land?', 0.5, 5.35, y=1380, fs=52, host=el,
             weight=500)
    # t12: slightly diagonal Pacific meridian (ref angle ~7.3° from vertical).
    # Endpoints unprojected from the measured start pin and badge.
    netmod.Corridor('kamchatka', 'antarctica_pacific', 5.50, TOTAL,
                    distance_at=5.55, show_names=False,
                    a_ll=(157.6688, 69.8311), b_ll=(-179.0214, -84.7166),
                    line_end_ll=(177.9147, -80.0846),
                    end_pin='target', distance_units='mi_km',
                    distance_text='10,931 mi (17,593 km)', host=el, line_w=6,
                    end_pin_d=242, distance_fs=44, mark_land=False,
                    distance_xy=(648, 976), distance_off=90)
    _caption('and Antarctica', 5.5, TOTAL, y=1370, fs=52, host=el, weight=500)
    return keys, holds, el


def plan_heatmap():
    """ref4 f_0025: muted Japan + white glow coast + Hiroshima/Nagasaki blasts."""
    c4 = _cam_key('heatmap', 4.0, (136.2, 36.2, 24.0), 1.0)
    c68 = _rec('heatmap', 6.8).get('cam') or [NAG_LON, NAG_LAT, 7.0]
    keys, holds = plan_glides([
        (1.0, c4[0], c4[1], c4[2]),
        (4.6, c4[0], c4[1], c4[2]),
        (7.2, c68[0], c68[1], c68[2]),
    ], TOTAL)
    el = []
    extras.ColorGrade('ref4_mute', 0, TOTAL, host=el)
    rings = boundary.country_rings('Japan')
    boundary.MuteOutside(rings, 0.25, 6.4, host=el)
    extras.ExplosionGlow(HIRO_LON, HIRO_LAT, a=0.4, b=6.4, r=150, host=el)
    extras.ExplosionGlow(NAG_LON, NAG_LAT, a=0.55, b=6.4, r=150, host=el)
    extras.TargetRings(NAG_LON, NAG_LAT, a=6.5, b=TOTAL, n=3, outer_px=420, stroke=8, host=el)
    tlmod.Timeline([{'t': 6.6, 'year': '1945-08-09', 'lon': NAG_LON, 'lat': NAG_LAT, 'outer_px': 420}],
                   a=6.6, b=TOTAL, host=el)
    _caption('but', 0.8, 6.3, y=1180, fs=64, host=el)
    return keys, holds, el


def plan_timeline():
    """ref3 year-counter: 1979 USSR fill, then Afghanistan zoom."""
    c4 = _cam_key('timeline', 4.0, (56.3, 33.1, 180.0), 1.0)
    # hd=20 kept (Afghanistan fills the width); pan north so the AFG top
    # border sits ~38% from the top (N 37.4° → y≈726) and more USSR shows above.
    c68 = _cam_key('timeline', 6.8, (66.3, 35.0, 20.0), 6.8)
    keys, holds = plan_glides([
        (1.0, c4[0], c4[1], c4[2]),
        (4.4, c4[0], c4[1], c4[2]),
        (6.8, c68[0], c68[1], c68[2]),
    ], TOTAL)
    el = []
    extras.ColorGrade('ref3_vivid', 0, TOTAL, host=el)
    ussr = boundary.country_rings('USSR')
    afg = boundary.country_rings('Afghanistan')
    # Wide shot: full USSR wash. Close shot keeps USSR in the north + Afghanistan.
    # USSR wash stays lighter/orange-red; Afghanistan is a darker crimson multiply
    # so the terrain still reads and the two fills stay distinct at t8.
    # t4: bright red Russia. t8: orange-red Soviet surround. Split so each
    # still gets its own Lab target.
    boundary.FactionTint(ussr, 0.35, 5.50, faction='japan', alpha=0.58, host=el,
                         border_pins=False, blend='alpha', outline=3,
                         col=(230, 30, 28), lab_target='ussr')
    boundary.FactionTint(ussr, 5.50, TOTAL, faction='japan', alpha=0.58, host=el,
                         border_pins=False, blend='alpha', outline=3,
                         col=(230, 30, 28), lab_target='ussr_orange')
    # Darker, distinct Afghan country + thin dark outline (not the white glow).
    boundary.FactionTint(afg, 5.55, TOTAL, faction='japan', alpha=0.88, host=el,
                         border_pins=False, blend='color', outline=5,
                         outline_style='dark', col=(148, 6, 10), lab_target='afg')
    tlmod.Timeline([{'t': 0.6, 'year': '1979', 'cy': 240}], a=0.6, b=TOTAL,
                   chrome='year_flare', fs=110, host=el)
    # Two-line pale 'Soviet Union' at the measured ref position.
    extras.KineticTrail('Soviet', a=5.55, b=TOTAL, anchor=(360, 400),
                        fs=156, col=(255, 255, 255), font_path=MONTSERRAT_BOLD,
                        stroke=0, weight=500, opacity=0.50, host=el)
    extras.KineticTrail('Union', a=5.55, b=TOTAL, anchor=(340, 545),
                        fs=156, col=(255, 255, 255), font_path=MONTSERRAT_BOLD,
                        stroke=0, weight=500, opacity=0.50, host=el)
    # Thin open yellow curve through the cities (not a closed loop).
    extras.GoldPath([
        (62.20, 34.35),  # Herat
        (62.15, 33.30),  # Shindand
        (65.74, 31.63),  # Kandahar
        (68.42, 33.55),  # Ghazni
        (69.18, 34.53),  # Kabul
        (67.00, 36.73),  # Mazar-i-Sharif
        (70.46, 37.13),  # Faizabad
    ], 5.55, TOTAL, width=3, smooth=True, closed=False, host=el)
    # Small photographed yellow-white glows (~5% W) at eight cities, plus labels.
    cities = (
        (62.20, 34.35, 'Herat', 0.00, (8, 16)),
        (62.15, 33.30, 'Shindand', 0.06, (8, 16)),
        (65.74, 31.63, 'Kandahar', 0.10, (0, 18)),
        (68.42, 33.55, 'Ghazni', 0.14, (10, 16)),
        (69.18, 34.53, 'Kabul', 0.00, (-8, 16)),
        (70.45, 34.43, 'Jalalabad', 0.12, (10, 14)),
        (67.00, 36.73, 'Mazar-i-Sharif', 0.16, (0, -18)),
        (70.46, 37.13, 'Faizabad', 0.18, (8, 16)),
    )
    for lon, lat, name, dt, dxy in cities:
        extras.ExplosionGlow(lon, lat, a=5.55 + dt, b=TOTAL, r=58, look='glow', host=el)
        extras.KineticTrail(name, a=5.55 + dt, b=TOTAL, lon=lon, lat=lat, dxy=dxy,
                            fs=20, col=(255, 245, 235), font_path=MONTSERRAT_BOLD,
                            stroke=2, weight=600, host=el)
    extras.KineticTrail('Khost', a=5.55, b=TOTAL, lon=69.95, lat=33.34, dxy=(10, 12),
                        fs=18, col=(255, 245, 235), font_path=MONTSERRAT_BOLD,
                        stroke=2, weight=600, host=el)
    extras.KineticTrail('Afghanistan', a=5.55, b=TOTAL, anchor=(420, 1250),
                        fs=92, col=(235, 225, 220), font_path=MONTSERRAT_BOLD,
                        stroke=0, weight=600, opacity=0.38, host=el)
    # Glowing PD hammer-and-sickle on western Russia; big bold 'and'.
    extras.HammerSickle(37.617, 55.756, a=0.6, b=5.4, d=140, host=el)
    extras.KineticTrail('and', a=0.8, b=5.4, anchor=(540, 1286),
                        fs=96, col=WHITE, font_path=MONTSERRAT_BOLD, stroke=7,
                        weight=900, shadow=dict(dx=4, dy=6, blur=4, alpha=220), host=el)
    extras.KineticTrail('Washington', a=5.5, b=TOTAL, anchor=(540, 1475),
                        fs=88, col=(255, 255, 255), font_path=MONTSERRAT_BOLD,
                        stroke=10, weight=900,
                        shadow=dict(dx=5, dy=7, blur=5, alpha=220), host=el)
    return keys, holds, el


# Pins measured on ref4 fill_28.0.jpg (1080×1920) and unprojected through
# the locked Cam(127.5, 45.0, 32.0). Dense 2-row band on the NW/N/NE arc
# and the eastern hook only; southern and lower-western borders have none.
# Outer ring: 11 hammer-and-sickle discs (~50 px). Inner ring: 11 rising-sun
# discs (~48–53 px).
_MANCHUKUO_HS_LL = [
    (125.52953, 52.52377),  # (456.4, 474.5)
    (128.29667, 52.08708),  # (573.8, 504.8)
    (122.48661, 51.58169),  # (327.3, 539.5)
    (120.90269, 50.82261),  # (260.1, 590.9)
    (130.20586, 50.77941),  # (654.8, 593.8)
    (119.10429, 50.35724),  # (183.8, 622.0)
    (130.93182, 49.21290),  # (685.6, 697.2)
    (117.66650, 49.16360),  # (122.8, 700.4)
    (132.14333, 47.75066),  # (737.0, 790.8)
    (133.46562, 46.30317),  # (793.1, 880.9)
    (135.08961, 45.91261),  # (862.0, 904.8)
]
_MANCHUKUO_SUN_LL = [
    (125.35747, 51.36440),  # (449.1, 554.3)
    (127.27844, 50.99650),  # (530.6, 579.2)
    (123.63920, 50.38730),  # (376.2, 620.0)
    (128.51823, 49.73211),  # (583.2, 663.3)
    (122.39705, 49.44485),  # (323.5, 682.1)
    (120.50907, 48.94271),  # (243.4, 714.7)
    (129.01557, 48.29610),  # (604.3, 756.2)
    (118.88273, 48.22863),  # (174.4, 760.5)
    (129.97252, 47.20104),  # (644.9, 825.3)
    (131.04025, 46.19886),  # (690.2, 887.3)
    (133.83332, 44.94664),  # (808.7, 963.2)
]


def plan_boundary():
    """ref4 f_0169: 1945 Manchukuo+Korea+Japan crimson multiply, W/N sun pins."""
    # Tightened ~1.25× vs the previous over-wide crop; registered to the
    # Korea peninsula and the Shandong coast so Japan clips at the SE.
    c4 = _cam_key('boundary', 4.0, (127.5, 45.0, 32.0), 1.0)
    keys, holds = plan_glides([
        (1.0, c4[0], c4[1], c4[2]),
        (9.6, c4[0], c4[1], c4[2]),
    ], TOTAL)
    el = []
    # Strong chartreuse / yellow-green grade on the surrounding land.
    extras.ColorGrade('ref4_chartreuse', 0, TOTAL, host=el,
                      land_mix=0.80, sea_mix=0.20, brightness=1.06,
                      saturation=1.14, land_tint=(147, 148, 39),
                      sea_tint=(32, 96, 128))
    fill = boundary.country_rings('ManchukuoKoreaJapan')
    pins = list(_MANCHUKUO_SUN_LL)
    dots = list(_MANCHUKUO_HS_LL)
    # Lab-matched scarlet fill; 11 rising-sun pins inside, 11 HS discs outside.
    boundary.FactionTint(fill, 0.35, TOTAL, faction='japan', alpha=0.92, host=el,
                         border_pins=False, blend='multiply', outline=3,
                         col=(176, 16, 26), pin_ll=pins, marker_d=52,
                         outline_style='white_thin', dot_ll=dots, dot_d=50,
                         lab_target='manchukuo', dot_style='hammer_sickle')
    tlmod.Timeline([{'t': 0.7, 'year': '1945-08-09', 'cy': 340, 'chrome': 'white_title'}],
                   a=0.7, b=TOTAL, chrome='white_title', fs=82, host=el)
    # Slightly smaller 'Manchuria', centred in the mainland fill at this camera.
    extras.KineticTrail('Manchuria', a=0.8, b=TOTAL, anchor=(500, 900),
                        fs=82, col=WHITE, font_path=MONTSERRAT_BOLD, stroke=0,
                        weight=900, shadow=dict(dx=5, dy=7, blur=5, alpha=220),
                        host=el)
    extras.KineticTrail('invaded', a=1.2, b=TOTAL, anchor=(540, 1260),
                        fs=90, col=WHITE, font_path=MONTSERRAT_BOLD, stroke=0,
                        weight=900, shadow=dict(dx=5, dy=7, blur=5, alpha=220),
                        host=el)
    extras.Medallion('Hirohito', faction='japan', a=1.0, b=TOTAL,
                     x=968, y=1405, d=216, host=el)
    extras.KineticTrail('Japan', a=1.1, b=TOTAL, anchor=(1000, 1608),
                        fs=88, col=WHITE, font_path=MONTSERRAT_BOLD, stroke=0,
                        weight=900, shadow=dict(dx=5, dy=7, blur=5, alpha=220),
                        host=el)
    return keys, holds, el


def plan_label():
    """f_0055 Nagasaki rings+date+'9th,' then f_0121 medallion pair."""
    c4 = _cam_key('label', 4.0, (NAG_LON, NAG_LAT, 6.5), 1.2)
    c68 = _rec('label', 6.8).get('cam') or [136.5, 36.5, 26.0]
    keys, holds = plan_glides([
        (1.2, c4[0], c4[1], c4[2]),
        (5.0, c4[0], c4[1], c4[2]),
        (6.5, c68[0], c68[1], c68[2]),
    ], TOTAL)
    el = []
    extras.TargetRings(NAG_LON, NAG_LAT, a=1.35, b=5.15, n=3, outer_px=450, stroke=8, host=el)
    tlmod.Timeline([{'t': 1.70, 'year': '1945-08-09', 'lon': NAG_LON, 'lat': NAG_LAT, 'outer_px': 450}],
                   a=1.70, b=5.15, host=el)
    extras.KineticTrail('9th,', a=2.10, b=5.15, anchor=(W / 2, 1240), fs=76,
                        col=WHITE, font_path=MONTSERRAT_BOLD, stroke=5, host=el)
    rings = boundary.country_rings('Japan')
    extras.ColorGrade('ge_teal', 5.45, TOTAL, host=el)
    boundary.MuteOutside(rings, 5.50, TOTAL, host=el)
    boundary.FactionTint(rings, 5.55, TOTAL, faction='japan', alpha=0.55, host=el,
                         border_pins=False)
    md = 0.28 * W
    extras.Medallion('Hirohito', faction='japan', a=5.70, b=TOTAL,
                     x=W * 0.28, y=H * 0.40, d=md, host=el)
    extras.Medallion('Truman', faction='usa', a=5.70, b=TOTAL,
                     x=W * 0.72, y=H * 0.40, d=md, host=el)
    _caption('would', 5.80, TOTAL, y=1280, fs=56, host=el)
    return keys, holds, el


def plan_camera():
    """Hold Japan (ref4 t=1.0) through t=4, dive to Nagasaki, fade fill, rings+date."""
    c4 = _cam_key('camera', 4.0, (137.6, 37.4, 22.0), 1.0)
    c92 = _rec('camera', 9.2).get('cam') or [NAG_LON, NAG_LAT, 0.013]
    keys, holds = plan_glides([
        {'t': 1.0, 'lon': c4[0], 'lat': c4[1], 'hd': c4[2]},
        {'t': 4.5, 'lon': c4[0], 'lat': c4[1], 'hd': c4[2]},
        {'t': 8.2, 'lon': c92[0], 'lat': c92[1], 'hd': c92[2], 'dive_through': True},
    ], TOTAL)
    el = []
    extras.ColorGrade('ge_teal', 0, 6.50, host=el)
    rings = boundary.country_rings('Japan')
    boundary.FactionTint(rings, 0.40, 6.50, faction='japan', alpha=0.80, host=el,
                         border_pins=False)
    extras.FlagPin(138.25, 36.15, 0.55, 6.40, faction='white', h=96, host=el)
    extras.KineticTrail('Japan', a=0.6, b=5.2, anchor=(W / 2, 980), fs=72,
                        col=WHITE, font_path=MONTSERRAT_BOLD, stroke=5, host=el)
    extras.TargetRings(NAG_LON, NAG_LAT, a=8.35, b=TOTAL, n=3, outer_px=450, stroke=8, host=el)
    tlmod.Timeline([{'t': 8.45, 'year': '1945-08-09', 'lon': NAG_LON, 'lat': NAG_LAT, 'outer_px': 450}],
                   a=8.45, b=TOTAL, host=el)
    extras.KineticTrail('August', a=8.50, b=TOTAL, anchor=(W / 2, 1240), fs=72,
                        col=WHITE, font_path=MONTSERRAT_BOLD, stroke=5, host=el)
    return keys, holds, el


def plan_story():
    """ref4 composed story: Nagasaki street rings at t4, then the boundary
    module's Manchuria beat at t8 (not the old compile-story chrome)."""
    # Similarity fit of the GSI plate to f_0055 (stadium + oval track).
    # Measured rotation is ~0° (previous +9° was the wrong direction).
    nag = (129.86245, 32.77295, 0.0175)
    c_b = (127.5, 45.0, 32.0)
    keys, holds = plan_glides([
        (1.0, nag[0], nag[1], nag[2]),
        (4.85, nag[0], nag[1], nag[2]),
        (6.8, c_b[0], c_b[1], c_b[2]),
    ], TOTAL)
    holds.add(1.0)
    holds.add(4.85)
    el = []
    # t4: GSI seamlessphoto plate, graded in street_stack to the dive ref.
    # Ring centre unprojected from the ref ring at (492, 961) through the new cam
    # so the rings sit on the oval track as in f_0055.
    RING_LL = (129.86193, 32.77294)
    # outer_px=480 → path span 0.444W, matching the ref's measured 0.43W
    # outer-ring span on the 1080 frame (0.43*1080=464; 480 sits in the
    # 480–500 range). Inner/mid strokes are thicker and more solid.
    # Date: dx=+95 puts the gold body left edge at the ref's ~208 px margin
    # so 'August 9th, 1945' stays fully on frame. dy=-20 holds the previous y
    # (gy - 260 - h/2 - 16) after the radius change (240 - 260 = -20).
    extras.TargetRings(RING_LL[0], RING_LL[1], a=1.35, b=5.15, n=3, outer_px=480,
                       stroke=34, strokes=(52, 46, 34),
                       col=extras.RING_ORANGE, style='gapped',
                       dashes=6, gap_frac=0.20, gap_fracs=(0.08, 0.14, 0.20),
                       col_inner=extras.RING_ORANGE_INNER, core_px=22, host=el)
    tlmod.Timeline([{'t': 1.70, 'year': '1945-08-09', 'lon': RING_LL[0], 'lat': RING_LL[1],
                     'outer_px': 480, 'dx': 95, 'dy': -20}], a=1.70, b=5.15, host=el)
    extras.KineticTrail('9th,', a=2.10, b=5.15, anchor=(W / 2, 1280), fs=72,
                        col=WHITE, font_path=MONTSERRAT_BOLD, stroke=0, weight=900,
                        shadow=dict(dx=4, dy=6, blur=4, alpha=210), host=el)
    # t8: reuse the boundary module chrome (same fill, pins, type, medallion).
    extras.ColorGrade('ref4_chartreuse', 5.45, TOTAL, host=el,
                      land_mix=0.80, sea_mix=0.20, brightness=1.06,
                      saturation=1.14, land_tint=(147, 148, 39),
                      sea_tint=(32, 96, 128))
    fill = boundary.country_rings('ManchukuoKoreaJapan')
    pins = list(_MANCHUKUO_SUN_LL)
    dots = list(_MANCHUKUO_HS_LL)
    boundary.FactionTint(fill, 5.50, TOTAL, faction='japan', alpha=0.92, host=el,
                         border_pins=False, blend='multiply', outline=3,
                         col=(176, 16, 26), pin_ll=pins, marker_d=52,
                         outline_style='white_thin', dot_ll=dots, dot_d=50,
                         lab_target='manchukuo', dot_style='hammer_sickle')
    tlmod.Timeline([{'t': 5.55, 'year': '1945-08-09', 'cy': 340, 'chrome': 'white_title'}],
                   a=5.55, b=TOTAL, chrome='white_title', fs=82, host=el)
    extras.KineticTrail('Manchuria', a=5.55, b=TOTAL, anchor=(500, 900),
                        fs=82, col=WHITE, font_path=MONTSERRAT_BOLD, stroke=0,
                        weight=900, shadow=dict(dx=5, dy=7, blur=5, alpha=220),
                        host=el)
    extras.KineticTrail('invaded', a=5.60, b=TOTAL, anchor=(540, 1260),
                        fs=90, col=WHITE, font_path=MONTSERRAT_BOLD, stroke=0,
                        weight=900, shadow=dict(dx=5, dy=7, blur=5, alpha=220),
                        host=el)
    extras.Medallion('Hirohito', faction='japan', a=5.55, b=TOTAL,
                     x=968, y=1405, d=216, host=el)
    extras.KineticTrail('Japan', a=5.55, b=TOTAL, anchor=(1000, 1608),
                        fs=88, col=WHITE, font_path=MONTSERRAT_BOLD, stroke=0,
                        weight=900, shadow=dict(dx=5, dy=7, blur=5, alpha=220),
                        host=el)
    return keys, holds, el


PLANS = {
    'flow': plan_flow,
    'network': plan_network,
    'heatmap': plan_heatmap,
    'timeline': plan_timeline,
    'boundary': plan_boundary,
    'label': plan_label,
    'camera': plan_camera,
    'story': plan_story,
}
