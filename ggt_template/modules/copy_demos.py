"""Stage A copy plans: same geography + framing as each paired ref, with
ColorGrade + CloudVignette layered on the normal mercator (not a new basemap).
Each planner returns (keys, holds, elements) for render_clip / render_still.
"""
from __future__ import annotations
from .core import W, H, WHITE, plan_glides
from . import extras, boundary
from .extras import MONTSERRAT_BOLD
from .flow import FlowRoutes
from . import timeline as tlmod
from . import network as netmod

TOTAL = 10.0
# Nagasaki hypocenter (ref4 rings / street land)
NAG_LON, NAG_LAT = 129.863, 32.773
HIRO_LON, HIRO_LAT = 132.455, 34.386


def _caption(text, a, b, y=1264, fs=56, col=WHITE, host=None):
    return extras.KineticTrail(text, a=a, b=b, anchor=(W / 2, y), fs=fs, col=col,
                               font_path=MONTSERRAT_BOLD, stroke=4, host=host)


def plan_flow():
    """Brazil Cape t=25 Old World → t=30 Americas, parchment grade + edge clouds."""
    keys, holds = plan_glides([
        (1.0, 52.0, 20.0, 280),
        (4.3, 52.0, 20.0, 280),
        (6.8, -92.0, 42.0, 250),
    ], TOTAL)
    el = []
    extras.ColorGrade('brazil_warm', 0, TOTAL, host=el)
    # Green Cape route (Atlantic → around the Cape → India)
    green = [
        {'lon': -17.0, 'lat': 14.7}, {'lon': -14.0, 'lat': 4.0},
        {'lon': -8.0, 'lat': -15.0}, {'lon': 8.0, 'lat': -34.0},
        {'lon': 18.5, 'lat': -36.2}, {'lon': 32.0, 'lat': -30.0},
        {'lon': 44.0, 'lat': -18.0}, {'lon': 55.0, 'lat': -4.0},
        {'lon': 72.8, 'lat': 13.0},
    ]
    # Orange eastbound toward Japan (Iberia / Med / Red Sea / India / Japan)
    orange = [
        {'lon': -9.1, 'lat': 38.7}, {'lon': -5.8, 'lat': 36.0},
        {'lon': 12.0, 'lat': 36.5}, {'lon': 32.3, 'lat': 31.4},
        {'lon': 43.3, 'lat': 12.6}, {'lon': 59.0, 'lat': 14.0},
        {'lon': 80.2, 'lat': 6.0}, {'lon': 105.0, 'lat': 6.5},
        {'lon': 130.0, 'lat': 28.0}, {'lon': 139.8, 'lat': 35.4},
    ]
    FlowRoutes([
        dict(id='cape_asia', role='alternate_cape', waypoints=green,
             volume=9.0, volume_by_year={2024: 9.0}, chokepoints=[]),
        dict(id='east_japan', role='primary_red_sea', waypoints=orange,
             volume=4.0, volume_by_year={2024: 4.0}, chokepoints=[]),
    ], 0.25, TOTAL, year=2024, highlight=None, host=el)
    for name in ('Spain', 'Portugal', 'Japan'):
        try:
            boundary.FactionTint(boundary.country_rings(name), 0.35, TOTAL,
                                 faction='amber', alpha=0.50, host=el, border_pins=False)
        except Exception:
            pass
    extras.CloudVignette('brazil_edge', 0, TOTAL, host=el)
    _caption('of Japan and China', 0.5, 5.4, host=el)
    _caption("it wasn't Asia", 5.5, TOTAL, host=el)
    return keys, holds, el


def plan_network():
    """6yqQ corridor: Atlantic yellow line + red pins/X + '?' ; then south toward Antarctica."""
    keys, holds = plan_glides([
        (1.0, -42.0, 8.0, 340),
        (4.3, -42.0, 8.0, 340),
        (6.8, 10.0, -58.0, 280),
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
    """ref4 f_0025: muted Japan + white glow coast + Hiroshima/Nagasaki blasts."""
    keys, holds = plan_glides([
        (1.0, 136.2, 36.2, 24),
        (4.6, 136.2, 36.2, 24),
        (7.2, NAG_LON, NAG_LAT, 7),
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
    """ref3 year-counter: USSR fill + large white 1979 at top."""
    keys, holds = plan_glides([
        (1.0, 70.0, 55.0, 95),
        (4.4, 70.0, 55.0, 95),
        (6.8, 66.0, 36.0, 70),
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
    keys, holds = plan_glides([
        (1.0, 128.0, 44.0, 32),
        (9.6, 128.0, 44.0, 32),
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
    keys, holds = plan_glides([
        (1.2, NAG_LON, NAG_LAT, 6.5),
        (5.0, NAG_LON, NAG_LAT, 6.5),
        (6.5, 136.5, 36.5, 26),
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
    keys, holds = plan_glides([
        {'t': 1.0, 'lon': 137.6, 'lat': 37.4, 'hd': 22},
        {'t': 4.5, 'lon': 137.6, 'lat': 37.4, 'hd': 22},
        {'t': 8.2, 'lon': NAG_LON - 1.15, 'lat': NAG_LAT - 0.50, 'hd': 5.4, 'dive_through': True},
    ], TOTAL)
    el = []
    extras.ColorGrade('ge_teal', 0, 6.50, host=el)
    rings = boundary.country_rings('Japan')
    boundary.FactionTint(rings, 0.40, 6.50, faction='japan', alpha=0.80, host=el,
                         border_pins=False)
    extras.KineticTrail('Japan', a=0.6, b=5.2, anchor=(W / 2, 980), fs=72,
                        col=WHITE, font_path=MONTSERRAT_BOLD, stroke=5, host=el)
    extras.TargetRings(NAG_LON, NAG_LAT, a=8.35, b=TOTAL, n=3, outer_px=450, stroke=8, host=el)
    tlmod.Timeline([{'t': 8.45, 'year': '1945-08-09', 'lon': NAG_LON, 'lat': NAG_LAT, 'outer_px': 450}],
                   a=8.45, b=TOTAL, host=el)
    extras.KineticTrail('August', a=8.50, b=TOTAL, anchor=(W / 2, 1240), fs=72,
                        col=WHITE, font_path=MONTSERRAT_BOLD, stroke=5, host=el)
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
