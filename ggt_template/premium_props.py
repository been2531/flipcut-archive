"""Curated natural-colour 3D props, shared by compiler, bridge and QC.

Only the small CATALOG is indexed at import. Sprites are cached; no raw models
are needed at runtime. Legacy names resolve here BEFORE the old tinted alpha
mask path. Unknown names still use the archive bridge; QC flags uncatalogued
placeholders rather than silently blessing them.
"""
from functools import lru_cache
import json, math, re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
ROOT = Path(__file__).resolve().parent
CATALOG = json.loads((ROOT / 'assets/props3d/CATALOG.json').read_text())['props']
ALIASES = {
 'ban':'fl:prohibited','prohibited':'fl:prohibited','no_entry':'fl:no_entry','warning':'fl:warning',
 'palm_tree':'palm_b','tree_palm':'palm_b','tree':'tree_broadleaf_a','tree_oak':'tree_broadleaf_a',
 'tree_pine':'tree_tall','person':'person_casual_a','character':'person_casual_a',
 'migrant':'person_hiker_a','migrants':'person_hiker_a','crowd':'person_casual_a',
 'jungle':'jungle_canopy_a','forest':'jungle_canopy_b','rain':'fl:cloud_with_rain',
 'cloud':'fl:cloud_with_rain','droplet':'fl:cloud_with_rain','oil':'fl:oil_drum',
 'barrel':'fl:oil_drum','oil_barrel':'fl:oil_drum','refinery':'refinery','oilrig':'oil_rig',
 'money':'cash_stack','cash':'cash_stack','money_bag':'fl:money_bag','coin':'coin_piles',
 'coins':'coin_piles','chart':'fl:chart_increasing','container':'container_red',
 'cargo_ship':'container_ship','pp_cargo_ship':'container_ship','ship_cargo_a':'container_ship',
 'ship_cargo_b':'container_ship','ship':'container_ship','ship_large':'container_ship',
 'battleship':'warship','pp_battleship':'warship','pp_warship':'warship',
 'sailing_ship':'sailing_ship','galleon':'sailing_ship','longship':'sailing_ship','ship_sail':'sailing_ship',
 'pp_submarine':'submarine','pp_tank':'tank_mbt','tank':'tank_mbt','soldier':'armed_figure',
 'pp_soldier_alt':'armed_figure','soldier_openmoji_1F9CD':'armed_figure','uss_reagan_cvn76':'carrier','soldier_rifle_oc':'armed_figure','military_helmet':'fl:military_helmet',
 'pp_jet':'fighter_jet','jet':'fighter_jet','fighter':'fighter_jet','airplane':'airliner','pp_airplane':'airliner',
 'airplane_3d':'airliner','pp_aeroplane':'airliner','pp_airplane_small':'airliner','plane':'airliner',
 'fl:airplane':'airliner','fl:small_airplane':'airliner','fl:airplane_departure':'airliner','fl:airplane_arrival':'airliner',
 'helicopter':'helicopter','pp_helicopter':'helicopter','pp_helicopter_alt':'helicopter','fl:helicopter':'helicopter',
 'fl:rocket':'rocket','missile':'ballistic_missile','bomber':'bomber_b29','b29':'bomber_b29','b-29':'bomber_b29',
 'sabre':'jet_f86','f86':'jet_f86','mig15':'jet_mig15','mig':'jet_mig15','tomahawk':'cruise_missile',
 'pp_oil_rig':'oil_rig','factory':'fl:factory','pp_factory':'fl:factory','bridge':'bridge_truss',
 'pp_bridge':'bridge_truss','road':'fl:motorway','highway':'fl:motorway','train':'cargo_train',
 'mountain':'fl:mountain','snow':'fl:snow_capped_mountain','skull':'fl:skull',
 'gun':'rifle','document':'fl:page_facing_up','treaty':'fl:scroll','clock':'fl:alarm_clock',
 'calendar':'fl:calendar','tide':'tide_gauge','landing_ship':'landing_craft',
 'crane':'port_crane','car_firetruck':'fl:fire_engine','car_ambulance':'fl:ambulance',
 'car_sedan':'fl:automobile','car_suv':'fl:automobile','car_taxi':'fl:automobile','car_truck':'truck',
 'car_van':'fl:delivery_truck','pp_truck':'truck','train_container':'cargo_train','train_diesel':'cargo_train','dam':'fl:construction','pp_dam':'fl:construction',
}
# Full words / noun phrases, priority order. No stem matching ("oil" ≠ "soil").
KEYWORDS = [
 (r'\b(aircraft carrier|carriers?)\b','carrier'),
 (r'\b(landing craft|landing ships?|amphibious|landings?)\b','landing_craft'),
 (r'\b(tides?|tidal|low water)\b','tide_gauge'),
 (r'\b(tankers?)\b','tanker'),(r'\b(refiner(?:y|ies))\b','refinery'),
 (r'\b(oil rigs?|offshore platforms?)\b','oil_rig'),(r'\b(pipelines?|piped)\b','pipeline'),
 (r'\b(oil|crude|barrels?|petroleum|fuel)\b','oil_drum'),
 (r'\b(container ships?|cargo ships?|freighters?)\b','container_ship'),
 (r'\b(warships?|battleships?|navy|naval|fleet)\b','warship'),
 (r'\b(submarines?)\b','submarine'),(r'\b(ships?|shipping|vessels?|trade|exports?|imports?)\b','container_ship'),
 (r'\b(containers?)\b','container_red'),(r'\b(ports?|cranes?|harbou?rs?|docks?)\b','port_crane'),
 (r'\b(cruise missiles?|tomahawks?)\b','cruise_missile'),
 (r'\b(space rockets?|space launch(?:es)?|launch pad|spaceflight|space flight|saturn v)\b','rocket'),
 (r'\b(ballistic missiles?|missiles?|icbms?|scuds?|rockets?)\b','ballistic_missile'),
 (r'\b(bombers?|b-29s?|superfortress\w*|bombing)\b','bomber_b29'),
 (r'\b(airliners?|flights?|airlines?|passenger jets?)\b','airliner'),
 (r'\b(aircraft|planes?|jets?|fighters?|airstrikes?|air strikes?)\b','fighter_jet'),(r'\b(helicopters?)\b','helicopter'),
 (r'\b(tanks?|armou?red)\b','tank_mbt'),(r'\b(soldiers?|troops?|army|armies|forces?|enemy|marines|invasion)\b','armed_figure'),
 (r'\b(gangs?|armed|militias?|cartels?|kidnapp\w*)\b','armed_figure'),
 (r'\b(guns?|rifles?|weapons?)\b','rifle'),
 (r'\b(cost|costs|billions?|millions?|dollars?|cash|money|expensive|spend|spent|price|revenue)\b','cash_stack'),
 (r'\b(gold|coins?)\b','coin_piles'),(r'\b(economy|growth|gdp|market|stocks?)\b','fl:chart_increasing'),
 (r'\b(jungle|forest|canopy|trees?)\b','jungle_canopy_a'),
 (r'\b(rain|rains|raining|rainfall|storms?|mud|swamps?)\b','fl:cloud_with_rain'),
 (r'\b(rivers?|water|floods?|crossing)\b','fl:water_wave'),(r'\b(mountains?|terrain)\b','fl:mountain'),
 (r'\b(snow|arctic|ice|winter)\b','fl:snow_capped_mountain'),
 (r'\b(migrants?|refugees?|backpacks?|hikers?)\b','person_hiker_a'),
 (r'\b(people|population|civilians?|residents?|families)\b','person_casual_a'),
 (r'\b(highways?|roads?|motorways?|track)\b','fl:motorway'),
 (r'\b(bridges?)\b','bridge_truss'),(r'\b(rail|railway|trains?)\b','cargo_train'),
 (r'\b(cables?|internet|networks?)\b','fl:link'),
 (r'\b(treaty|agreement|accord|signed|documents?)\b','fl:scroll'),
 (r'\b(hours?|years?|time|(?:18|19|20)\d\d|january|february|march|april|may|june|july|august|september|october|november|december)\b','fl:calendar'),
 (r'\b(blocked|closed|stops?|ends?|break|gap|cut off)\b','fl:prohibited'),
 (r'\b(danger|dangerous|deadly|risk|not all arrive)\b','fl:warning'),
 (r'\b(countries|country|border|land|island|world)\b','fl:world_map'),
]

def canonical(name):
    n=str(name or '').strip()
    for p in ('model:','extrude:','art:'):
        if n.startswith(p): n=n[len(p):];break
    if n.startswith('flag:'): return n
    if n in CATALOG: return n
    n=ALIASES.get(n,n)
    # our own 3D bake wins over a Fluent emoji of the same noun ('oil' ->
    # oil_drum bake, not fl:oil_drum)
    if n.startswith('fl:') and n[3:] in CATALOG: return n[3:]
    if n in CATALOG: return n
    f='fl:'+n
    return f if f in CATALOG else None


def path(name, yaw=0):
    # A finished illustration drops in beside the bake and replaces it.
    # The bake stays the fallback until that file exists.
    bare = str(name or "").split(":")[-1]
    import assets_bridge
    ill = assets_bridge.illustrated_path(f"{bare}.png") if bare else None
    if ill is not None:
        return ill
    n=canonical(name) or canonical({
        "king_england": "king_map",
        "king_france": "crown_blue",
        "knight_banner": "knight_map",
        "joan_peasant": "joan_map",
        "joan_armor": "knight_map",
        "archer": "knight_map",
        "judge": "king_map",
    }.get(bare, ""))
    if not n: return None
    if n.startswith('flag:'):
        p=ROOT/'assets/flags3d'/f'{n[5:].upper()}.png'
        return p if p.is_file() else None
    fs=CATALOG[n]['files']
    if yaw:
        p=next((f for f in fs if f.endswith(f'_y{int(yaw):03d}.png')),None)
        if p: return ROOT/p
    return ROOT/fs[0] if fs else None

@lru_cache(maxsize=768)
def sprite(name,h_px=180,yaw=0):
    p=path(name,yaw)
    if p is None: return None
    im=Image.open(p).convert('RGBA')
    # Fluent already has dimensional material shading but no map contact shadow.
    if '/fluent3d/' in str(p):
        bb=im.getchannel('A').getbbox()
        if bb: im=im.crop(bb)
        pad=12; out=Image.new('RGBA',(im.width+pad*2,im.height+pad*2))
        sh=Image.new('RGBA',out.size);sh.paste((0,0,0,140),(pad+3,pad+7,pad+3+im.width,pad+7+im.height),im.getchannel('A'))
        out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)));out.alpha_composite(im,(pad,pad));im=out
    s=max(8,int(h_px)); w=max(1,round(s*im.width/im.height))
    # Very wide canopy/rail assemblies get width-capped, not giant billboard panels.
    if w>440: s=round(s*440/w);w=440
    return im.resize((w,max(1,s)),Image.Resampling.LANCZOS)

def is_emoji(name):
    """Fluent emoji (flat or the 256 px '3D' render): reads as a sticker on
    a satellite map, never as an object in the scene (hormuz 2026-11-17: the
    calendar on 'November 9', the firefighter on 'limited fire', the blue
    drum stack at the frame edge)."""
    n=canonical(name)
    return bool(n) and n.startswith('fl:')


# Abstract nouns have no object to show on a map: a date, a weekday, a
# ministry, an official, a statement. In the auto pass they are cut out of the
# line before keyword matching, so 'Saudi Energy Ministry ... November 9'
# can never pull a calendar or an 'energy' prop (hormuz 2026-11-17).
ABSTRACT_RE = re.compile(
    r"\b(?:(?:january|february|march|april|may|june|july|august|september|october|"
    r"november|december)(?:\s+\d{1,2}(?:st|nd|rd|th)?)?|\d{1,2}\s+(?:january|february|"
    r"march|april|may|june|july|august|september|october|november|december)|"
    r"(?:mon|tues|wednes|thurs|fri|satur|sun)day|today|yesterday|tonight|weekend|"
    r"(?:18|19|20)\d\d|q[1-4]|quarter|"
    r"(?:\w+\s+)?ministr(?:y|ies)|minister|government|officials?|spokes(?:man|woman|person)|"
    r"statement|announce\w*|said|says|claims?|claimed|report\w*|agency)\b", re.I)


def strip_abstract(text):
    return ABSTRACT_RE.sub(" ", str(text or ""))


def matches(text,limit=2,scene_only=False):
    out=[]
    if scene_only:
        text=strip_abstract(text)
    for pat,n in KEYWORDS:
        if scene_only and is_emoji(n):
            continue
        if re.search(pat,str(text),re.I) and canonical(n) and n not in out:
            out.append(n)
            if len(out)>=limit: break
    return out

def meaningful(name):
    return path(name) is not None

def illustrated_file(name):
    """A cutout in assets/illustrated wins over a mesh bake of the same noun."""
    n=str(name or "").split(":")[-1].strip()
    if not n: return None
    import assets_bridge
    return assets_bridge.illustrated_path(f'{n}.png')


@lru_cache(maxsize=64)
def illustrated_sprite(name, h_px=180, shadow=True, sticker=False):
    """Cropped cutout at `h_px`, with an optional white rim and a soft ground shadow."""
    p=illustrated_file(name)
    if p is None: return None
    im=Image.open(p).convert('RGBA')
    bb=im.getchannel('A').getbbox()
    if bb: im=im.crop(bb)
    if sticker:
        pad=max(6, im.height//28)
        canvas=Image.new('RGBA',(im.width+2*pad, im.height+2*pad),(0,0,0,0))
        canvas.paste(im,(pad,pad),im)
        ink=canvas.getchannel('A')
        for _ in range(3):
            ink=ink.filter(ImageFilter.MaxFilter(5))
        white=Image.new('RGBA', canvas.size,(255,255,255,255))
        white.putalpha(ink)
        white.alpha_composite(canvas)
        im=white
    if shadow:
        pad=max(10, im.height//8)
        canvas=Image.new('RGBA',(im.width+2*pad, im.height+pad+pad//2),(0,0,0,0))
        sh=Image.new('L', canvas.size, 0)
        cx, cy=canvas.width//2, im.height+pad//2
        rw, rh=max(8, int(im.width*0.28)), max(4, int(pad*0.42))
        ImageDraw.Draw(sh).ellipse((cx-rw, cy-rh, cx+rw, cy+rh), fill=140)
        sh=sh.filter(ImageFilter.GaussianBlur(max(2, pad//3)))
        shade=Image.new('RGBA', canvas.size, (0,0,0,255))
        shade.putalpha(sh)
        canvas.alpha_composite(shade)
        canvas.alpha_composite(im, (pad, pad//3))
        im=canvas
    s=max(8, int(h_px))
    w=max(1, round(s*im.width/im.height))
    return im.resize((w, s), Image.Resampling.LANCZOS)


def quality(name):
    p=illustrated_file(name) or path(name)
    if p is None: return {'ok':False,'reason':'not in curated catalogue'}
    im=Image.open(p).convert('RGBA')
    import numpy as np
    a=np.asarray(im);ink=a[:,:,3]>160;rgb=a[:,:,:3][ink]
    if not len(rgb):return {'ok':False,'reason':'empty sprite'}
    spread=float(np.mean(rgb.std(axis=0)))
    # A plain disc has essentially one colour. A silhouette is flat ink whose
    # detail is the outline, so a busy alpha edge still counts.
    ok=max(im.size)>=180 and spread>=9
    if not ok and max(im.size)>=180 and spread<9:
        from scipy import ndimage
        er=ndimage.binary_erosion(ink)
        edge=float((ink & ~er).sum())/max(1, int(ink.sum()))
        ok=edge>=0.015
    rel=str(p.relative_to(ROOT)) if str(p).startswith(str(ROOT)) else str(p)
    return {'ok':ok,'detail_std':round(spread,2),'source_px':list(im.size),'path':rel,
            'reason':None if ok else 'plain-disc/low-detail or undersized source'}

def entrance(t,a,phase=0):
    u=max(0,min(1,(t-a)/.40));bounce=1+1.55*(u-1)**3+.55*(u-1)**2
    sc=.70+.30*bounce
    bob=math.sin(max(0,t-a-.4)*2.0+phase)*2.5*min(1,max(0,(t-a-.4)/.5))
    return sc,bob


MEANINGFUL_KINDS = {"prop", "crowd", "blast", "flag_card", "hex_badge", "inset", "archive",
                    "eyes", "pulse", "gauge", "pipeline"}
DENSITY_MIN = 1          # meaningful props per caption window (story: "prop_density")
DENSITY_COVER = 0.5      # share of the window a prop must be on screen to count
AUTO_H = 0.085           # auto prop height, share of H (163 px at 1920)
BIG = {"jungle_canopy_a": 0.12, "jungle_canopy_b": 0.12, "jungle_canopy_c": 0.12,
       "container_ship": 0.075, "tanker": 0.075, "carrier": 0.075, "warship": 0.075}


def _count(wins, t0, t1, step=0.1):
    n = max(1, int(round((t1 - t0) / step)))
    best = 0
    for w in wins:
        if w["kind"] not in MEANINGFUL_KINDS:
            continue
        hit = sum(1 for i in range(n)
                  if w["a"] + 0.08 <= t0 + (i + 0.5) * (t1 - t0) / n <= w["b"] - 0.09)
        if hit / n >= DENSITY_COVER:
            best += 1
    return best


def pass_props(story, tl, log):
    """Every caption window gets >= `prop_density` real props: the nouns of
    its own caption + narration pick them (KEYWORDS), placed by comp's planner
    on the clearest spot of the region the line names (or the beat's fill),
    planned after labels so they never sit on type. A prop already shown for
    the previous cue is carried, not popped again."""
    import autodirect, comp
    need = int(story.get("prop_density", DENSITY_MIN))
    if need <= 0:
        return
    voc = autodirect.vocab(story)
    # Readability is an engine invariant, not a per-episode correction. Real
    # people need enough canvas to show head/clothes/backpack, not tiny sticks.
    for b in story.get("beats") or []:
        for ov in b.get("overlays") or []:
            if ov.get("kind") == "prop" and path(ov.get("icon")):
                floor = 120 / 1920
                if float(ov.get("h", .09)) < floor:
                    log.append({"rule": "props:minsize", "icon": ov["icon"], "from": ov.get("h"), "to": floor})
                    ov["h"] = floor
            if ov.get("kind") == "crowd" and ov.get("icon") and path(ov["icon"]):
                ov["fig_h"] = max(float(ov.get("fig_h", 0)), .0625)
            if ov.get("kind") == "crowd" and not ov.get("icon"):
                ov["fig_h"] = max(float(ov.get("fig_h", 0)), .075)
                ov["n"] = min(int(ov.get("n", 6)), 6)
    last = None
    for c in comp.caption_cues(tl):
        t0, t1 = c["t0"], c["t1"]
        wins = autodirect.windows(story, tl)
        have = _count(wins, t0, t1)
        if have >= need:
            last = None
            continue
        bi = c["beat"]
        tb = tl["beats"][bi]
        b = story["beats"][bi]
        say = " ".join(cl.get("say", "") for cl in tb["clauses"]
                       if min(cl["t1"], t1) - max(cl["t0"], t0) > 0.15)
        names = matches(c["cap"], 2, True) + [n for n in matches(say, 2, True)
                                              if n not in matches(c["cap"], 2, True)]
        names = [_ship_for(story, n) for n in names]
        names = names[:max(1, need - have)] if names else []
        regs = autodirect.named_regions(c["cap"] + " " + say, voc)
        if not regs:
            regs = [f["region"] for f in (b.get("plate") or {}).get("fills") or []
                    if isinstance(f.get("region"), str)]
        if not names:
            # No noun in this cue. Borrowing the episode theme put a ship on
            # every earlier caption of a border film. Leave the cue to its
            # authored devices (a fill, a line) instead of dumping a prop.
            continue
        for k, n in enumerate(names):
            if last and last[0]["icon"] == n and abs(last[1] - t0) < 0.35 and last[2] == bi:
                last[0]["b"] = round(t1 - tb["t0"] + 0.25, 3)
                last = (last[0], t1, bi)
                log.append({"rule": "props:carry", "cue": c["cap"], "icon": n})
                continue
            a_rel = round(t0 - tb["t0"] - 0.10, 3)
            b_rel = round(t1 - tb["t0"] + 0.25, 3)
            if n in SEA_PROPS:
                pts = _line_pts(b)
                if not pts:
                    log.append({"rule": "props:sea_needs_line", "cue": c["cap"], "icon": n})
                    continue
                ov = {"kind": "rider", "icon": n, "pts": pts, "h": BIG.get(n, 0.06),
                      "travel": max(1.6, t1 - t0), "water": True,
                      "a": a_rel, "b": b_rel, "prio": 8 - k, "auto": "props:rider"}
                b.setdefault("overlays", []).append(ov)
                log.append({"rule": "props:rider", "cue": c["cap"], "icon": n})
                last = (ov, t1, bi)
                continue
            ov = {"kind": "prop", "icon": n, "h": BIG.get(n, AUTO_H), "place": "auto",
                  "a": a_rel, "b": b_rel,
                  "prio": 8 - k, "auto": "props:keyword"}
            if not regs:
                # nowhere on the map to stand: no prop rather than a floating icon
                log.append({"rule": "props:no_anchor", "cue": c["cap"], "icon": n})
                continue
            ov["region"] = regs[0]
            b.setdefault("overlays", []).append(ov)
            log.append({"rule": "props:keyword", "cue": c["cap"], "icon": n,
                        "region": ov.get("region")})
            last = (ov, t1, bi)
    # second pass on the real layout: cues whose props are timed right but sit
    # off-screen (authored geo after a zoom) get one placed prop of their own
    try:
        import comp, render_v2
        cam_obj = render_v2.build_camera(story, tl)
        thin = [c for c in comp.caption_cues(tl) if c["t1"] - c["t0"] >= 0.2
                and visible_count(story, tl, cam_obj, c) < need]
    except Exception as e:                                        # noqa: BLE001
        log.append({"rule": "props:visibility_skipped", "why": str(e)[:120]})
        thin = []
    finally:
        try:
            comp._PLAN_FOR = None
        except Exception:                                         # noqa: BLE001
            pass
    for c in thin:
        tb = tl["beats"][c["beat"]]
        b = story["beats"][c["beat"]]
        say = " ".join(cl.get("say", "") for cl in tb["clauses"]
                       if min(cl["t1"], c["t1"]) - max(cl["t0"], c["t0"]) > 0.15)
        named = matches(c["cap"], 1, True) or matches(say, 1, True)
        if not named:
            continue
        n = _ship_for(story, named[0])
        if n in SEA_PROPS:
            pts = _line_pts(b)
            if not pts:
                log.append({"rule": "props:sea_needs_line", "cue": c["cap"], "icon": n})
                continue
            ov = {"kind": "rider", "icon": n, "pts": pts, "h": BIG.get(n, 0.06),
                  "travel": max(1.6, c["t1"] - c["t0"]), "water": True,
                  "a": round(c["t0"] - tb["t0"] - 0.10, 3),
                  "b": round(c["t1"] - tb["t0"] + 0.25, 3),
                  "prio": 7, "auto": "props:rider"}
            b.setdefault("overlays", []).append(ov)
            log.append({"rule": "props:rider", "cue": c["cap"], "icon": n})
            continue
        regs = [f["region"] for f in (b.get("plate") or {}).get("fills") or []
                if isinstance(f.get("region"), str)]
        if not regs:
            log.append({"rule": "props:no_anchor", "cue": c["cap"], "icon": n})
            continue
        ov = {"kind": "prop", "icon": n, "h": BIG.get(n, AUTO_H), "place": "auto",
              "a": round(c["t0"] - tb["t0"] - 0.10, 3), "b": round(c["t1"] - tb["t0"] + 0.25, 3),
              "prio": 7, "auto": "props:visible", "region": regs[0]}
        b.setdefault("overlays", []).append(ov)
        log.append({"rule": "props:visible", "cue": c["cap"], "icon": n})


def visible_count(story, tl, cam_obj, c):
    """Meaningful props actually on screen (>= 75 % of their box) at the
    median of three samples of cue `c` — an authored geo prop the camera has
    zoomed away from does not count."""
    import comp
    comp.ensure_plan(story, tl, cam_obj)
    counts = []
    for f in (.25, .5, .75):
        t = c["t0"] + (c["t1"] - c["t0"]) * f
        cam = cam_obj.at(t)
        items = comp.collect(story, tl, cam, t)
        comp.layout(items, cam, t)
        v = 0
        for it in items:
            if it["ov"].get("kind") not in MEANINGFUL_KINDS or not it.get("box"):
                continue
            x0, y0, x1, y1 = it["box"]
            area = max(1, (x1 - x0) * (y1 - y0))
            on = max(0, min(comp.W, x1) - max(0, x0)) * max(0, min(comp.H, y1) - max(0, y0)) / area
            v += on >= .75
        counts.append(v)
    return sorted(counts)[1]


OIL_WORDS = re.compile(r'\b(oil|crude|barrels?|tankers?|petroleum|pipeline)\b', re.I)
# Hulls. These used to be dropped on the interior of whatever country the
# caption named — a container ship standing in a Swedish forest — because the
# episode theme ("ship", mentioned once) was borrowed for every thin cue.
SEA_PROPS = {"container_ship", "tanker", "warship", "cruise_ship", "dinghy",
             "submarine", "carrier", "landing_craft"}


def _line_pts(beat):
    """A route or border already in this beat, which a ship can ride."""
    for ov in beat.get("overlays") or []:
        if ov.get("kind") in ("route", "border") and isinstance(ov.get("pts"), list) and len(ov["pts"]) >= 2:
            return ov["pts"]
    return None


def _ship_for(story, n):
    """An oil story's ships are tankers, not box ships."""
    if n != 'container_ship':
        return n
    txt = ' '.join(b.get('say', '') for b in story.get('beats') or [])
    return 'tanker' if OIL_WORDS.search(txt) else n


def _theme(story):
    from collections import Counter
    cnt = Counter()
    generic = {"fl:calendar", "fl:prohibited", "fl:warning", "fl:world_map"}
    for b in story.get("beats") or []:
        for n in matches(b.get("say", ""), 4, True):
            if n not in generic:
                cnt[n] += 1
    return _ship_for(story, cnt.most_common(1)[0][0]) if cnt else None


def place_candidates(ov, mid, W, H, cap_y, labels_v2):
    """Ordered map-locked candidates for an auto prop: its region's interior
    sites first, then a screen grid clear of the caption band, nearest the
    region (or frame centre) first."""
    out = []
    reg = ov.get("region")
    cx, cy = W * 0.5, H * 0.42
    if reg:
        try:
            sites = []
            for lo, la in list(labels_v2.sites(reg))[:24]:
                x, y = mid(lo, la)
                # a site the camera is not looking at is not a placement
                if .12 * W <= x <= .88 * W and .15 * H <= y <= cap_y - .13 * H:
                    sites.append((float(lo), float(la)))
            out += [("geo", lo, la) for lo, la in sites]
            if sites:
                cx, cy = mid(*sites[0])
        except Exception:                                         # noqa: BLE001
            pass
    if not ov.get("allow_screen"):
        # a prop is an object on the map: never a free-floating screen-grid
        # icon at the frame edge (hormuz 2026-11-17 oil-drum stack). With no
        # in-frame site it stays on its own region's land (possibly off frame).
        if not out and reg:
            try:
                out = [("geo", float(lo), float(la)) for lo, la in list(labels_v2.sites(reg))[:6]]
            except Exception:                                     # noqa: BLE001
                pass
        return out
    grid = []
    for gx in (0.20, 0.32, 0.44, 0.56, 0.68, 0.80):
        for gy in (0.20, 0.30, 0.40, 0.50, 0.60):
            x, y = W * gx, H * gy
            if y > cap_y - 0.13 * H:
                continue
            grid.append((math.hypot(x - cx, y - cy), x, y))
    grid.sort()
    out += [("screen", x, y) for _, x, y in grid]
    return out


def gate_prop_density(story, tl, cam_obj=None):
    import autodirect, comp
    need = int(story.get("prop_density", DENSITY_MIN))
    wins = autodirect.windows(story, tl)
    bad, n = [], 0
    for c in comp.caption_cues(tl):
        if c["t1"] - c["t0"] < 0.2:
            continue
        n += 1
        k = _count(wins, c["t0"], c["t1"])
        # timing alone is not enough: replay the real layout
        if cam_obj is not None and need > 0:
            k = min(k, visible_count(story, tl, cam_obj, c))
        if k < need:
            bad.append((round(c["t0"], 2), c["cap"], k))
    auto = sum(1 for d in story.get("_autodirect", []) if d["rule"].startswith("props:"))
    return {"gate": "PROP_DENSITY", "ok": not bad, "cues": n, "thin": bad[:8],
            "auto_props": auto,
            "limit": f">= {need} meaningful prop/icon on screen for >= {DENSITY_COVER:.0%} of each caption window"}


PROP_MIN_H = 0.0625       # drawn prop height, share of H (86 px at 1920)
UI_CHIP_MAX_H = 0.05     # an emoji is allowed only as a small screen-fixed UI chip


def gate_prop_quality(story):
    bad, seen = [], {}
    for b in story.get("beats") or []:
        for ov in b.get("overlays") or []:
            if ov.get("kind") != "prop":
                continue
            ic = str(ov.get("icon") or "")
            if ic in ("swords", "sail"):
                continue
            h = float(ov.get("h", 0.09))
            q = seen.get(ic) or quality(ic)
            seen[ic] = q
            if is_emoji(ic):
                # Fluent emoji are never scene props on the map. At most a small
                # screen-fixed UI chip (ui_chip: true, no geo anchor, h <= 0.05).
                on_map = ov.get("geo") or ov.get("lonlat") or ov.get("region") or ov.get("place") == "auto"
                if not ov.get("ui_chip") or on_map or h > UI_CHIP_MAX_H:
                    bad.append((b["id"], ic, "Fluent emoji on the map (use a 3D bake or skip)"))
                continue
            if not (ov.get("geo") or ov.get("lonlat") or ov.get("anchor") or ov.get("region")
                      or ov.get("track") or ov.get("path") or ov.get("along") or ov.get("allow_screen")):
                bad.append((b["id"], ic, "no map anchor (floating screen icon)"))
            elif not q["ok"]:
                bad.append((b["id"], ic, q["reason"]))
            elif h < PROP_MIN_H:
                bad.append((b["id"], ic, f"h {h:.3f} < {PROP_MIN_H}"))
    return {"gate": "PROP_QUALITY", "ok": not bad, "props": len(seen), "bad": bad[:8],
            "limit": f"own 3D bake as scene prop (Fluent emoji only as ui_chip h<={UI_CHIP_MAX_H}, never on the map; map-anchored, no plain disc, detail std >= 9, source >= 180 px), h >= {PROP_MIN_H}"}


PEOPLE = ["person_hiker_a", "person_casual_a", "person_woman", "person_hiker_b",
          "person_man", "person_hoodie", "person_worker"]


@lru_cache(maxsize=256)
def person(h_px, i=0, red=False, yaw=0):
    """A baked crowd member (7 CC0 people in rotation, two facings). `red`
    marks the share the story counts as lost: a red rim, not a red blob."""
    n = PEOPLE[i % len(PEOPLE)]
    im = sprite(n, int(h_px), 30 if (i // len(PEOPLE)) % 2 else 0)
    if im is None:
        return None
    if red:
        a = im.getchannel("A")
        rim = Image.new("RGBA", im.size, (232, 58, 46, 0))
        rim.putalpha(a.filter(ImageFilter.MaxFilter(5)).point(lambda v: min(255, int(v * 1.3))))
        rim.alpha_composite(im)
        im = rim
    return im


def crowd_sprite(ov, h_px, i=0, red=False):
    """The same real 3D props serve fleets and troops; no separate flat-alpha
    path. Default crowds use seven naturally clothed CC0 characters."""
    ic = ov.get("icon")
    if ic:
        return sprite(str(ic), int(h_px), int(ov.get("yaw", 0) or 0))
    return person(int(h_px), i, red)
