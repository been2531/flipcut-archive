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
# Nagasaki hypocenter monument ~129.863, 32.773. Street rings sit on the
# beige athletic oval immediately west of it (stadium north, river west,
# white hall south) so the camera matches ref4_dive_t8.50 / f_0055.
NAG_LON, NAG_LAT = 129.8615, 32.7734
HIRO_LON, HIRO_LAT = 132.455, 34.386
SOLDIER_ICON = 'assets/icons/props/soldier_rifle_oc.png'
CARRIER_PROP = 'uss_reagan_cvn76.png'
STREET_HD = 0.01325  # 1.15× previous; stadium at ~27% from top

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


# Module B caption look ('invaded' / 'Manchuria'): Montserrat Black 900,
# solid white fill, no hard stroke, soft dark drop shadow.
COPY_SHADOW = dict(dx=5, dy=7, blur=5, alpha=220)


def _bold_cap(text, a, b, y=1370, fs=90, host=None, anchor=None,
              lon=None, lat=None, dy=48):
    return extras.KineticTrail(
        text, a=a, b=b, anchor=anchor or (W / 2, y), fs=fs, col=WHITE,
        font_path=MONTSERRAT_BOLD, stroke=0, weight=900, shadow=COPY_SHADOW,
        lon=lon, lat=lat, dy=dy, host=host)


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
    if rec.get('tone_l_cdf'):
        kw['tone_l_cdf'] = rec['tone_l_cdf']
        kw['tone_a_cdf'] = rec.get('tone_a_cdf')
        kw['tone_b_cdf'] = rec.get('tone_b_cdf')
        if rec.get('tone_l_range'):
            kw['tone_l_range'] = rec['tone_l_range']
        if rec.get('tone_ab_range'):
            kw['tone_ab_range'] = rec['tone_ab_range']
    if rec.get('tone_hf') is not None:
        kw['tone_hf'] = float(rec['tone_hf'])
    if rec.get('tone_puff') is not None:
        kw['tone_puff'] = float(rec['tone_puff'])
    for k in ('tone_a_mean', 'tone_a_std', 'tone_b_mean', 'tone_b_std'):
        if rec.get(k) is not None:
            kw[k] = float(rec[k])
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
    """6yqQ corridor: Atlantic yellow line + red pins/X + '?' ; then south toward Antarctica."""
    c4 = _cam_key('network', 4.0, (-42.0, 8.0, 340.0), 1.0)
    c68 = _rec('network', 6.8).get('cam') or [10.0, -58.0, 280.0]
    keys, holds = plan_glides([
        (1.0, c4[0], c4[1], c4[2]),
        (4.3, c4[0], c4[1], c4[2]),
        (6.8, c68[0], c68[1], c68[2]),
    ], TOTAL)
    el = []
    extras.ColorGrade('ge_teal', 0, TOTAL, host=el)
    netmod.Corridor('miami', 'alexandria', 0.15, TOTAL, distance_at=None, show_names=False, host=el)
    extras.KineticTrail('?', a=0.5, b=5.35, anchor=(W * 0.48, H * 0.40),
                        fs=120, col=(255, 220, 40), font_path=MONTSERRAT_BOLD,
                        stroke=5, host=el)
    _caption('without touching land?', 0.5, 5.35, y=1280, fs=52, host=el)
    _caption('and Antarctica', 5.5, TOTAL, y=1280, fs=52, host=el)
    return keys, holds, el


def plan_heatmap():
    """ref4 f_0025: greyscale hillshaded BM + white coast + smaller labeled blasts;
    then the colour GSI street plate + gapped rings at t6.8."""
    c4 = _cam_key('heatmap', 4.0, (130.94, 33.56, 11.3), 1.0)
    c68 = _rec('heatmap', 6.8).get('cam') or [NAG_LON, NAG_LAT, STREET_HD]
    keys, holds = plan_glides([
        (1.0, c4[0], c4[1], c4[2]),
        (4.6, c4[0], c4[1], c4[2]),
        (7.2, c68[0], c68[1], c68[2]),
    ], TOTAL)
    el = []
    extras.ColorGrade('grey_hill', 0, 6.35, host=el, brightness=1.50,
                      shade_floor=0.70, desaturate_land=True,
                      land_lab=dict(mean=(88.8, 128.0, 128.0), std=(18.0, 3.0, 3.0)),
                      sea_lab=dict(mean=(55.0, 128.0, 128.0), std=(10.0, 1.8, 1.5)))
    # Buffered NE Japan outline; southern islands merged with a larger buffer
    # into 4–6 sausages. Stroke is a soft 8–10 px grey-white line.
    coast = boundary.japan_buffered_coast(buffer_km=35.0, south_buffer_km=38.0,
                                          simplify_deg=0.035, inset_km=12.0)
    boundary.CoastGlow(coast, 0.25, 6.35, width=9, outline_style='thick',
                       min_pts=3, min_extent=0.0, host=el)
    extras.ExplosionGlow(HIRO_LON, HIRO_LAT, a=0.4, b=6.35, r=78, host=el)
    extras.ExplosionGlow(NAG_LON, NAG_LAT, a=0.55, b=6.35, r=72, host=el)
    _bold_cap('Hiroshima', 0.85, 6.3, fs=42, lon=HIRO_LON, lat=HIRO_LAT, dy=58, host=el)
    _bold_cap('Nagasaki', 0.95, 6.3, fs=42, lon=NAG_LON, lat=NAG_LAT, dy=54, host=el)
    extras.TargetRings(NAG_LON, NAG_LAT, a=6.5, b=TOTAL, n=3, outer_px=520,
                       stroke=36, col=extras.RING_ORANGE, style='gapped',
                       dashes=6, gap_frac=0.16, host=el)
    tlmod.Timeline([{'t': 6.6, 'year': '1945-08-09', 'lon': NAG_LON, 'lat': NAG_LAT,
                     'outer_px': 520, 'dx': -90}],
                   a=6.6, b=TOTAL, host=el)
    _bold_cap('9th,', 6.15, TOTAL, y=1360, fs=88, host=el)
    _bold_cap('but', 0.8, 6.3, y=1285, fs=104, host=el)
    return keys, holds, el


def plan_timeline():
    """ref3 year-counter: USSR fill + large white 1979 at top."""
    c4 = _cam_key('timeline', 4.0, (70.0, 55.0, 95.0), 1.0)
    c68 = _rec('timeline', 6.8).get('cam') or [66.0, 36.0, 70.0]
    keys, holds = plan_glides([
        (1.0, c4[0], c4[1], c4[2]),
        (4.4, c4[0], c4[1], c4[2]),
        (6.8, c68[0], c68[1], c68[2]),
    ], TOTAL)
    el = []
    extras.ColorGrade('ge_teal', 0, TOTAL, host=el)
    rings = boundary.country_rings('Russia')
    boundary.FactionTint(rings, 0.35, TOTAL, faction='japan', alpha=0.78, host=el,
                         border_pins=False)
    tlmod.Timeline([{'t': 0.6, 'year': '1979'}], a=0.6, b=TOTAL, host=el)
    _caption('and', 0.8, 5.4, y=1288, fs=60, host=el)
    _caption('Washington', 5.5, TOTAL, y=1288, fs=60, host=el)
    return keys, holds, el


def plan_boundary():
    """ref4 f_0169: Manchuria crimson fill + rising-sun pins."""
    c4 = _cam_key('boundary', 4.0, (128.0, 44.0, 32.0), 1.0)
    keys, holds = plan_glides([
        (1.0, c4[0], c4[1], c4[2]),
        (9.6, c4[0], c4[1], c4[2]),
    ], TOTAL)
    el = []
    extras.ColorGrade('ge_teal', 0, TOTAL, host=el)
    manch = boundary.country_rings('Manchuria')
    jp = boundary.country_rings('Japan')
    boundary.MuteOutside(manch + jp, 0.3, TOTAL, host=el)
    boundary.FactionTint(manch, 0.4, TOTAL, faction='japan', alpha=0.78, host=el,
                         border_pins=True)
    _caption('Manchuria', 0.8, TOTAL, y=980, fs=56, host=el)
    _caption('invaded', 1.2, TOTAL, y=1260, fs=56, host=el)
    return keys, holds, el


def plan_label():
    """f_0055 Nagasaki rings+date+'9th,' then f_0121 medallion pair."""
    c4 = _cam_key('label', 4.0, (NAG_LON, NAG_LAT, STREET_HD), 1.2)
    # Final framing: zoom out another 1.2x (hd 59.8→71.76) and pan so
    # Hokkaido lands at ref x≈0.49W, y≈0.16H. Overlay chrome stays put.
    c68 = [143.23, 21.58, 71.76]
    keys, holds = plan_glides([
        (1.2, c4[0], c4[1], c4[2]),
        (5.0, c4[0], c4[1], c4[2]),
        (6.5, c68[0], c68[1], c68[2]),
    ], TOTAL)
    el = []
    extras.TargetRings(NAG_LON, NAG_LAT, a=1.35, b=5.15, n=3, outer_px=520,
                       stroke=36, col=extras.RING_ORANGE, style='gapped',
                       dashes=6, gap_frac=0.16, host=el)
    tlmod.Timeline([{'t': 1.70, 'year': '1945-08-09', 'lon': NAG_LON, 'lat': NAG_LAT,
                     'outer_px': 520, 'dx': -90}],
                   a=1.70, b=5.15, host=el)
    _bold_cap('9th,', 2.10, 5.15, y=1360, fs=88, host=el)
    extras.ColorGrade('ge_teal', 5.45, TOTAL, host=el)
    jp = boundary.country_rings('Japan')
    # Fill all of Japan, but do not outline Hokkaido (no ring in f_0121).
    jp_outline = [r for r in jp if (sum(p[1] for p in r) / len(r)) < 41.2]
    boundary.FactionTint(jp, 5.55, TOTAL, faction='japan', alpha=0.78, host=el,
                         border_pins=False, texture=True, outline_width=3,
                         thick_outline=False, lab_target='japan_dive',
                         outline_style='dashed', outline_rings=jp_outline)
    extras.Medallion('Hirohito', faction='japan', a=5.70, b=TOTAL, shape='circle',
                     x=254, y=724, d=236, host=el)
    extras.Medallion('Harry S. Truman', faction='usa', a=5.70, b=TOTAL,
                     x=922, y=743, d=232, host=el)
    _bold_cap('Japan', 5.75, TOTAL, fs=90, anchor=(243, 925), host=el)
    extras.CountGrid(5.80, TOTAL, n=33, rows=3, cols=11, cell=46, gap=8,
                     aspect=2.04, overlap=0, col=(238, 225, 39),
                     origin=(33, 977), icon=SOLDIER_ICON, host=el)
    extras.CutoutProp(CARRIER_PROP, a=5.80, b=TOTAL,
                      x=853, y=1056, w=520, rot=28, host=el)
    _bold_cap('would', 5.80, TOTAL, fs=90, anchor=(537, 1280), host=el)
    return keys, holds, el


def plan_camera():
    """Hold Japan (ref4 t=1.0) through t=4, dive to Nagasaki, fade fill, rings+date."""
    c4 = _cam_key('camera', 4.0, (135.2, 35.2, 31.4), 1.0)
    c92 = _rec('camera', 9.2).get('cam') or [NAG_LON, NAG_LAT, STREET_HD]
    keys, holds = plan_glides([
        {'t': 1.0, 'lon': c4[0], 'lat': c4[1], 'hd': c4[2]},
        {'t': 4.5, 'lon': c4[0], 'lat': c4[1], 'hd': c4[2]},
        {'t': 8.2, 'lon': c92[0], 'lat': c92[1], 'hd': c92[2], 'dive_through': True},
    ], TOTAL)
    el = []
    extras.ColorGrade('ge_teal', 0, 6.50, host=el)
    rings = boundary.country_rings('Japan')
    boundary.FactionTint(rings, 0.40, 6.50, faction='japan', alpha=0.82, host=el,
                         border_pins=False, texture=True, outline_width=4,
                         thick_outline=False, lab_target='japan_dive',
                         outline_style='thin')
    extras.FlagPin(138.25, 36.15, 0.55, 6.40, faction='white', h=96, host=el)
    _bold_cap('Japan', 0.6, 5.2, fs=70, anchor=(W * 0.56, 880), host=el)
    _bold_cap('Japan', 0.6, 5.2, y=1293, fs=90, host=el)
    extras.TargetRings(NAG_LON, NAG_LAT, a=8.35, b=TOTAL, n=3, outer_px=520,
                       stroke=36, col=extras.RING_ORANGE, style='gapped',
                       dashes=6, gap_frac=0.16, host=el)
    tlmod.Timeline([{'t': 8.50, 'year': '1945-08-09', 'lon': NAG_LON, 'lat': NAG_LAT,
                     'outer_px': 520, 'dx': -90}],
                   a=8.50, b=TOTAL, host=el)
    _bold_cap('August', 8.50, TOTAL, y=1340, fs=90, host=el)
    return keys, holds, el


PLANS = {
    'flow': plan_flow,
    'network': plan_network,
    'heatmap': plan_heatmap,
    'timeline': plan_timeline,
    'boundary': plan_boundary,
    'label': plan_label,
    'camera': plan_camera,
}
