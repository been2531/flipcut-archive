"""GGT factory modules — data in, map motion out.

Existing template already had: World Map, Camera/Director, Boundary (CountryFill),
Label (TypeLabel / declutter), a single-path PathProp and a YearTicker constructor
(the latter two were documented but dropped from anim.py constructors).
These files add the missing data-driven engines from the strategy doc:
Network, Route/Flow, Heatmap, Timeline, Story.
"""
from .network import Network, from_landing_data as network_from_data, draw as draw_network, KIND as KIND_NETWORK
from .flow import FlowRoutes, from_eia_data as flow_from_data, draw as draw_flow, KIND as KIND_FLOW
from .heatmap import Heatmap, from_ne_egypt as heatmap_from_ne_egypt, from_grid as heatmap_from_grid, draw as draw_heatmap, KIND as KIND_HEATMAP
from .timeline import Timeline, from_events as timeline_from_events, draw as draw_timeline, active as timeline_active, KIND as KIND_TIMELINE
from .story import compile_story, validate as validate_story, beat_at, call_module, subject_rings
from . import brandmap as brandmap_mod
from .brandmap import BrandMap, from_spec as brandmap_from_spec, KIND_FILL as KIND_BRANDMAP_FILL, KIND_LOGO as KIND_BRANDMAP_LOGO
from .core import plan_glides, pose_at
from .boundary import (FactionTint, MuteOutside, FrontLine, Steamroll, FrontSteamroll,
                       draw as draw_boundary, draw_front,
                       KIND as KIND_BOUNDARY, KIND_FRONT)
from .extras import (DRAW as EXTRA_DRAW, TargetRings, Stamp, CountGrid,
                       Medallion, KineticTrail, Caliper, CurvedArrow, format_date,
                       ExplosionGlow, RoadSign, FlagPin, HatchZone, ShapeDrop,
                       InsetCard, StatPills, Meridian, ColorGrade, CloudVignette)
from .refdevices import (DRAW as REF_DRAW, WordmarkHook, MarkerOval, IconBubble,
                         FlagCard, ArchivePhotoCard, Bloom, NeonLine, PlateStyle,
                         icon_path)

HANDLERS = {
    KIND_NETWORK: draw_network,
    KIND_FLOW: draw_flow,
    KIND_HEATMAP: draw_heatmap,
    KIND_TIMELINE: draw_timeline,
    KIND_BOUNDARY: draw_boundary,
    KIND_FRONT: draw_front,
    KIND_BRANDMAP_FILL: brandmap_mod.draw_fill,
    KIND_BRANDMAP_LOGO: brandmap_mod.draw_logo,
}
HANDLERS.update(EXTRA_DRAW)
HANDLERS.update(REF_DRAW)

def install(anim_mod=None):
    """Wrap anim._draw so factory kinds render inside the live engine."""
    if anim_mod is None:
        import anim as anim_mod
    if getattr(anim_mod, '_factory_installed', False):
        return anim_mod
    orig = anim_mod._draw
    def _draw(fr, v, e, t, vp=None):
        fn = HANDLERS.get(e.get('kind'))
        if fn:
            return fn(fr, v, e, t)
        return orig(fr, v, e, t, vp)
    anim_mod._draw = _draw
    anim_mod._factory_installed = True
    return anim_mod

__all__ = [
    'Network','FlowRoutes','Heatmap','Timeline',
    'network_from_data','flow_from_data','heatmap_from_ne_egypt','heatmap_from_grid',
    'timeline_from_events','timeline_active',
    'compile_story','validate_story','beat_at','call_module','subject_rings',
    'FactionTint','MuteOutside','FrontLine','Steamroll',
    'TargetRings','Stamp','CountGrid','Medallion','KineticTrail','Caliper','CurvedArrow',
    'ExplosionGlow','RoadSign','FlagPin','HatchZone','ShapeDrop','InsetCard','StatPills','Meridian',
    'format_date','ColorGrade','CloudVignette','plan_glides','pose_at','install','HANDLERS',
    'WordmarkHook','MarkerOval','IconBubble','FlagCard','ArchivePhotoCard','Bloom',
    'NeonLine','PlateStyle','icon_path',
]
