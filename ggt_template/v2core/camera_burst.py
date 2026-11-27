"""GeoGlobeTales camera grammar — smooth move + hold, C2 everywhere.

The reference camera, measured on the channel (5 episodes, 10 Hz frame-difference
capture — `REF_CAMERA_ANALYSIS.md`, `REF_CAMERA_CROSSCHECK.md`):

  * the camera is **still** most of the time (moves occupy 18-30 % of an episode),
  * a move is a **0.6-1.2 s** excursion that lands on the next composition,
  * a hold is not frozen: it drifts at ~0.1 H/s,
  * moves come **3.4 times per 10 s**, and one episode uses only a **3-4x zoom
    range** (hd 6-25°) with **zero roll**.

Pass 1 of this module (`camera_burst.py.exp_burst_v1`, 2026-11-17) reproduced that
with an **exponential attack** (1-frame ramp, tau 0.21 s): "1/3 of the travel in
the first 20 %". It matched the 10 Hz frame-difference numbers, but on the 30 fps
render the user heard it as *"딱딱 끊기는 느낌"* — it is a 1-frame jolt: the speed
goes from 5 px to 100 px between two frames, and the move then stops dead at the
composition.

This pass keeps the rhythm (when a move happens, how long it is) and replaces the
*shape* with one that has continuous velocity and acceleration:

    every move = smootherstep  s(u) = 6u^5 - 15u^4 + 10u^3,  u in [0,1]

`s(0)=0, s(1)=1, s'(0)=s'(1)=0, s''(0)=s''(1)=0`, so speed and acceleration are
zero at both ends of every move: a move leaves the hold's creep, accelerates,
travels, decelerates, and settles — no jolt at either end, and two moves can
never snap into each other.

Three more things make a big move smooth *on screen* (pixels, not degrees):

  * **pan leads the zoom.** A 5° pan costs 175 px at hd 55 and 1600 px at hd 6 —
    moving the frame while it is still wide is 9x cheaper. So a segment that pans
    *and* zooms in runs its pan in the first 60 % of the move window and its zoom
    in the last 75 %; a segment that pans and zooms out does the opposite. The
    progress curves are independent (`pan_win` / `zoom_win`), each still a
    smootherstep, so the composition is reached exactly at its authored time and
    no component ever reverses.
  * **the move window scales with the travel.** A move that carries 300 px of
    screen travel gets a longer window than one carrying 30 px (both inside the
    reference's 0.35-1.25 s band), which is what keeps the peak speed of a dive
    down.
  * **no landing shoulder.** The exponential profile needed a 0.30 s shoulder to
    decay into the hold; smootherstep already arrives at zero speed, so the move
    ends exactly on the composition and the hold starts from rest.

`hd` is the vertical field of view in degrees of latitude (the unit
`modules/core.Cam` takes). "H" below is one frame height.

A hold longer than `long_hold_s` does not put its whole travel into one move: the
reference punctuates a long hold with a pulse every 1.5-2.3 s. Such a segment
reaches the same composition at the same time through 2-6 evenly spaced moves of
the same shape, each carrying at most `sub_dist_h`. Both caps are policy values
(`story["cam_policy"]`), so an episode whose reference really does hold still for
five seconds can say so.
"""
from __future__ import annotations

import math

# ---------------------------------------------------------------- constants
BURST_S = 0.58            # nominal move window (shorter: the gate is the total moving time)
BURST_MIN = 0.38
BURST_MAX = 1.25          # longest single move seen across the 5 episodes
LONG_HOLD_S = 2.60        # a segment longer than this distributes its travel
SUB_GAP_S = 2.40          # nominal spacing of sub-move starts (gate limit 3.5 s)
SUB_DIST_H = 0.090        # travel one move may carry (0.09 H = 173 px at 1080)
SUB_SLOT_MIN = 0.90       # a sub-move needs this much room to read as a move
SUB_MAX = 6               # and never more than six pulses inside one segment
PAN_BURST_S = 0.80        # A→B moves run 0.8 s in the measurement
BURST_MIN_GAP = 0.35      # the reference never fires two moves closer than this
SIZE_GAP = 0.12           # room the sizing leaves between two moves of one segment
STILL_S = 1.80            # typical hold (1.5-2.3 s median across the 5 episodes)
CREEP_H = 0.10            # H/s hold drift of the reference (kept for reference)
HD_RANGE = (6.5, 26.0)    # UK reference's 3-4x zoom range (fallback only)
CUT_EASES = ("hard", "cut")   # both mean "no interpolation: cut to it"
LEAD = 0.20               # s: a move starts ~0.2 s after its line begins
ACCEPT_M = 0.13           # a composition closer than this is not its own move
MIN_SPACING = 1.05        # s: no two moves this close, unless the move is big
BIG_MOVE = 0.45           # a move this large may come sooner
ZOOM_W = 0.9              # H per log(hd): weight of a zoom in the distance metric
DRIFT = ((0.024, 8.60, 0.0), (0.007, 4.30, 1.7))   # ambient operator drift, H/s
# A frame-matched episode turns the wander off so its stills sit on the
# reference, but a hold that is *frozen* is its own defect (HOLD_ALIVE: the
# reference drifts ~0.02 H/s even inside a hold). This is the smallest drift
# that still reads as breathing: ~0.008-0.03 H/s, i.e. 15-55 px/s at 1080x1920.
DRIFT_MICRO = ((0.0200, 6.00, 0.0), (0.0080, 3.10, 1.3))

# The camera never stops. A hold is the *slow* part of one continuous move, not
# dead time between pulses: the travel is played at a floor of `hold_drift_h`
# frame-heights per second for the whole segment, and the burst (if the segment
# carries more travel than that floor can deliver) only carries the surplus.
# 0.06-0.10 H/s is the reference's own hold drift (see the HOLD_ALIVE gate);
# 0.07 is ~134 px/s at 1080x1920 — alive, but below the speed at which the eye
# reads a "move". The old grammar stopped dead between pulses (0-15 s of the
# france_brazil cut held still 1.3-3.0 s at a time), which the user heard as
# 가다 서다.
HOLD_DRIFT_H = 0.070

# ---------------------------------------------------------------- policy
# Every number above that a *different episode* may need to set differently lives
# in one dict. `story["cam_policy"]` overrides any of these keys; an episode that
# sets nothing gets the UK behaviour, so the 83 s episode reproduces.
POLICY = {
    "long_hold_s": LONG_HOLD_S,
    "sub_gap_s": SUB_GAP_S,
    "sub_dist_h": SUB_DIST_H,
    "sub_max": SUB_MAX,
    "burst_s": BURST_S,
    "burst_min": BURST_MIN,
    "burst_max": BURST_MAX,
    # window (start, end) as a fraction of the move window, per component.
    "pan_win_in": (0.00, 0.62),      # panning in while zooming in: pan first
    "zoom_win_in": (0.25, 1.00),
    "zoom_win_out": (0.00, 0.58),    # panning out while zooming out: zoom first
    "pan_win_out": (0.42, 1.00),
    "pan_flat": (0.00, 1.00),        # no zoom change
    "creep_h": 0.0,                  # core creep (hold drift comes from DRIFT)
    "drift": True,                   # ambient wobble; a frame-matched story turns it off
    # The hold is the slow part of one continuous move. `hold_drift_h` is the
    # floor screen speed (H/s) the whole segment keeps; `split_holds` restores
    # the old pulse rhythm (1.5-2.3 s bursts inside a long hold) for an episode
    # whose reference really does stop and go.
    "hold_drift_h": HOLD_DRIFT_H,
    "split_holds": False,
    # comfort targets the move window is sized against (see `size_segment`):
    # per-frame change of the screen speed (px/f^2) and of the zoom rate (%/f).
    "target_dv": 2.3,
    "target_zj": 1.10,
    "size": True,                    # travel-aware window sizing
    # A move that carries more screen travel than one move window can play
    # inside `target_dv` (a 2,000 px pan at hd 7 needs 2.0 s, the band allows
    # 1.25) used to be crammed into the longest allowed window: greenland's
    # 3.4 s opener measured 128 px/frame and a 17 px/f^2 speed step. Such a
    # move is now played the way an operator plays it: pull back, cross while
    # wide, settle in — a `cruise`. Its window may run past `burst_max` because
    # it is one continuous eased glide, not a snap.
    "cruise_px": 0.0,                # optional floor on the screen travel
    "cruise_max": 2.30,              # longest cruise glide (s)
    "cruise_pad": 1.18,              # how much wider than the span it pulls back
    "accept_m": 0.13,                # two compositions closer than this are one
    "zoom_budget": 12.0,             # the episode's own zoom range (ref_stats)
    "cruise_hd_cap": 35.0,           # widest field a pull-back may open (plate coverage)
}


def policy_of(story_policy=None):
    p = dict(POLICY)
    for k, v in (story_policy or {}).items():
        if k in p:
            p[k] = tuple(v) if isinstance(p[k], tuple) else v
    return p


def _clamp(x, a, b):
    return a if x < a else (b if x > b else x)


def smootherstep(u):
    u = _clamp(u, 0.0, 1.0)
    return u * u * u * (u * (u * 6.0 - 15.0) + 10.0)


def smootherstep_win(u, a, b):
    """smootherstep remapped onto [a, b] of the window."""
    if b - a < 1e-6:
        return 1.0 if u >= b else 0.0
    return smootherstep((u - a) / (b - a))


def softfloor(u, k=0.10):
    """Shape of the hold floor: g(0)=0, g(1)=1, never at rest.

    A straight line (g=u) would put a corner in the velocity at every
    composition: the speed is right, but the direction changes between two
    frames. A smootherstep fixes the corner by going to *zero* speed at both
    ends — which is the stop-and-go we are removing. This is the middle shape:
    g'(u) = 1 - 2πk cos(2πu), so the speed breathes between 0.37x and 1.63x of
    its mean and never reaches zero (k < 1/2π keeps it monotone). At a
    composition the camera is still creeping at ~2 px/frame, so a change of
    target reads as a re-frame, not as a jump from a full stop.
    """
    u = _clamp(u, 0.0, 1.0)
    return u - k * math.sin(2.0 * math.pi * u)


# ---------------------------------------------------------------- planning
def burst_plan(dist, T, mode, pol=None):
    """Timing of a segment's travel: [(start_s, length_s), ...].

    A short segment is **one** move that lands the composition. A long hold is
    punctuated: its travel is cut into 2-6 moves of the same shape, each carrying
    at most `sub_dist_h`, spaced about `sub_gap_s` apart — the same travel,
    delivered as a readable rhythm instead of five flat seconds and one snap.

    The move window also grows with what it carries on screen: asking for one
    fixed 0.70 s window for a 2 H dive would put the whole travel into 21 frames.
    `travel_s` is the extra room, capped so the window stays inside the measured
    0.35-1.25 s band.

    The move **ends on the composition** (no landing shoulder: smootherstep is
    already at zero speed when it arrives).
    """
    pol = pol or POLICY
    T = max(0.10, T)
    one = burst_length(mode, dist, T, pol)
    bmax = float(pol["burst_max"])
    if T <= float(pol["long_hold_s"]) or dist <= 0.045:
        one = min(one, max(0.20, T - 0.05))
        return [(max(0.0, T - one), one)]
    if not pol.get("split_holds", True):
        one = min(one, max(0.20, T - 0.05))
        return [(max(0.0, T - one), one)]
    k = max(int(math.ceil(T / float(pol["sub_gap_s"]) - 1e-9)),
            int(math.ceil(dist / float(pol["sub_dist_h"]) - 1e-9)), 1)
    k = min(int(pol["sub_max"]), k, max(1, int(T // SUB_SLOT_MIN)))
    if k <= 1:
        one = min(one, max(0.20, T - 0.05))
        return [(max(0.0, T - one), one)]
    slot = T / k
    L = burst_length(mode, dist / k, slot, pol)
    L = min(L, max(float(pol["burst_min"]) * 0.8, slot - BURST_MIN_GAP), bmax)
    out = [[i * slot + max(0.0, 0.5 * (slot - L)), L] for i in range(k)]
    shift = T - (out[-1][0] + out[-1][1])       # last move ends on the composition
    for e in out:
        e[0] = max(0.0, e[0] + shift)
    return [(round(t, 6), L) for t, L in out]


def burst_length(mode, dist, gap, pol=None):
    """Move window for a move. Same grammar in every mode; distance and the
    segment's room change it, and a move that carries a lot of screen travel gets
    extra room so its peak speed stays down."""
    pol = pol or POLICY
    bmin, bmax = float(pol["burst_min"]), float(pol["burst_max"])
    if mode == "pan":
        base = PAN_BURST_S + _clamp((dist - 0.17) * 1.2, 0.0, 0.30)
    elif mode in ("zoom_in", "zoom_out") and dist > 0.35:
        base = 0.92
    elif dist < 0.10:
        base = 0.40
    else:
        base = float(pol["burst_s"])
    # No extra stretch for distance any more: `size_segment` already sizes the
    # window from the actual screen travel (R_pan / R_zoom). Adding a second,
    # distance-based stretch on top pushed the moving share of the whole episode
    # to 40 % against the reference's 19 %.
    return _clamp(base, bmin, min(bmax, 0.92 * max(0.30, gap)))


def _seg_frames(px_travel, frames_per_s=30.0, target=2.4, accel=5.77):
    """Frames a smootherstep move needs to keep |dv| under `target` px/f^2.

    smootherstep's peak |s''| is 5.77, so the per-frame speed change is
    5.77 * travel_px / N^2.
    """
    return math.sqrt(max(1.0, accel * px_travel / max(1e-6, target)))


def size_segment(a, b, T, pol=None):
    """(k, L, pan_win, zoom_win) — how many moves, how long, and how the two
    components share the window.

    The window is sized from what the shot has to carry *on screen*:

      pan  : pan degrees at the field of view the pan plays over. A segment that
             zooms in pans first (while the frame is still wide, which is 5-10x
             cheaper in pixels); one that zooms out zooms first and pans last.
      zoom : log(hd) span, against the 1.5 %/frame zoom-rate limit.

    Each component then gets the share of the window it actually needs
    (`R/L`, at least 35 %), so a pan that needs 1.0 s of a 1.2 s move is not
    squeezed into the 0.74 s a fixed 62 % policy would give it. A move that needs
    more window than the segment has is split into k moves of the same shape
    (travel/k each, so the need shrinks by sqrt(k)); both k and the window stay
    inside the policy's caps and the moves never overlap.
    """
    pol = pol or POLICY
    dlat = b.lat - a.lat
    dlon = (b.lon - a.lon) * math.cos(math.radians(0.5 * (a.lat + b.lat)))
    pan_deg = math.hypot(dlat, dlon)
    ratio = b.hd / max(1e-6, a.hd)
    log_r = math.log(max(1e-6, ratio))
    full = distance(a, b)
    bmin, bmax = float(pol["burst_min"]), float(pol["burst_max"])
    flat = (pan_deg < 0.25 or abs(log_r) < 0.12)
    zoom_in = ratio <= 0.85 and not flat
    zoom_out = ratio >= 1.18 and not flat
    # where in the zoom the pan plays
    z_at = 0.25 if zoom_in else (0.75 if zoom_out else 0.5)
    hd_pan = a.hd * math.exp(log_r * z_at)
    px_pan = pan_deg / max(0.4, hd_pan) * 1920.0
    R_pan = _seg_frames(px_pan, target=float(pol["target_dv"])) / 30.0
    R_zoom = _seg_frames(577.0 * abs(log_r), target=float(pol["target_zj"]),
                         accel=1.0) / 30.0

    def wins(L):
        if flat:
            return (0.0, 1.0), (0.0, 1.0)
        f_pan = _clamp(R_pan / max(1e-6, L), 0.35, 1.0)
        f_zoom = _clamp(R_zoom / max(1e-6, L), 0.35, 1.0)
        if zoom_in:                      # pan while wide, then zoom in
            return (0.0, f_pan), (1.0 - f_zoom, 1.0)
        return (1.0 - f_pan, 1.0), (0.0, f_zoom)   # zoom out, then pan

    if not pol.get("size", True):
        L = _clamp(base, bmin, min(bmax, 0.95 * T))
        return 1, L, *wins(L)
    kmax = int(pol["sub_max"])
    kmin = 1
    if not pol.get("split_holds", True):
        # one glide per segment. The floor speed (`hold_drift_h`) is what keeps
        # the camera alive across a long hold now, so the travel no longer has
        # to be chopped into pulses to prove it is moving — and a single eased
        # glide is what reads as "물 흐르듯" instead of go-stop-go-stop.
        kmax = 1
    elif T > float(pol["long_hold_s"]) and full > 0.045:
        # (legacy) the reference punctuates a long hold: one move every sub_gap_s
        kmin = min(kmax, max(1, int(math.ceil(T / float(pol["sub_gap_s"]) - 1e-9))))
    for k in range(max(1, kmin), kmax + 1):
        room = min(bmax, T / k - SIZE_GAP)
        if room < 0.22:
            break
        # a split move carries 1/k of the travel, so its own base window shrinks too
        base = burst_length(b.mode, full / k, T / k, pol)
        need = max(base, R_pan / math.sqrt(k), R_zoom / math.sqrt(k))
        if need <= room:
            L = _clamp(max(need, bmin), bmin, room)
            return k, L, *wins(L)
    # Nothing fits: splitting only shortens each window further, so the travel
    # plays as one move with all the room the segment has.
    rm = max(0.22, min(bmax, T - SIZE_GAP))
    L = _clamp(max(burst_length(b.mode, full, T, pol), R_pan, R_zoom), min(bmin, rm), rm)
    return 1, L, *wins(L)


class Composition:
    __slots__ = ("t", "lon", "lat", "hd", "mode", "ease", "dist", "burst",
                 "creep", "ev", "pan_win", "zoom_win", "_d", "wide", "rot",
                 "folded", "ramp", "base", "ta", "span")

    def __init__(self, t, lon, lat, hd, mode="reframe", ease="burst", rot=0.0):
        self.t = float(t)
        self.lon, self.lat, self.hd = float(lon), float(lat), float(hd)
        self.rot = float(rot or 0.0)
        self.mode = mode
        self.ease = ease
        self.dist = 0.0
        self.burst = 0.0
        self.creep = 0.0
        self.ev = []                 # [(start_t, length_s), ...] absolute times
        self.pan_win = (0.0, 1.0)
        self.zoom_win = (0.0, 1.0)
        self._d = (0.0, 0.0, 0.0)
        self.wide = 0.0
        self.ramp = 0.34
        self.folded = False
        # Continuous-flow floor: `base` is the fraction of this segment's travel
        # carried at a constant speed from `ta` to `ta + span` (the whole
        # segment). The burst, if any, carries the remaining (1 - base).
        self.base = 0.0
        self.ta = 0.0
        self.span = 0.0

    def as_key(self):
        return {"t": self.t, "lon": self.lon, "lat": self.lat, "hd": self.hd,
                "rot": self.rot, "ease": self.ease, "mode": self.mode}

    def __repr__(self):                                              # pragma: no cover
        return (f"<{self.t:6.2f}s {self.mode:8s} lon {self.lon:7.2f} lat {self.lat:5.2f} "
                f"hd {self.hd:5.1f} d {self.dist:4.2f} L {self.burst:4.2f}>")


def distance(a, b):
    """Metric between two compositions, in frame heights (H)."""
    hd = max(1e-6, 0.5 * (a.hd + b.hd))
    dlat = b.lat - a.lat
    dlon = (b.lon - a.lon) * math.cos(math.radians(0.5 * (a.lat + b.lat)))
    pan = math.hypot(dlat, dlon) / hd
    zoom = ZOOM_W * abs(math.log(max(1e-6, b.hd) / max(1e-6, a.hd)))
    return math.hypot(pan, zoom)


def pan_of(a, b):
    hd = max(1e-6, 0.5 * (a.hd + b.hd))
    dlat = b.lat - a.lat
    dlon = (b.lon - a.lon) * math.cos(math.radians(0.5 * (a.lat + b.lat)))
    return math.hypot(dlat, dlon) / hd


def classify(a, b):
    """Geometry mode of the move a→b (cross-check §4 heuristics)."""
    pan = pan_of(a, b)
    ratio = b.hd / max(1e-6, a.hd)          # >1 = pulled back (wider)
    if pan >= 0.17:                          # 0.30 frame width = 0.17 H
        return "pan"
    if ratio <= 0.90:
        return "zoom_in"
    if ratio >= 1.10:
        return "zoom_out"
    return "reframe"


class Camera:
    """Smooth move + hold camera over a list of compositions.

    `cam_factory(lon, lat, hd)` builds the projection object (`gv2.Cam` in the
    renderer), so this module stays free of projection code.
    """

    DRIFT = DRIFT
    BREATH = None                 # no regular breathing: the reference has none

    def __init__(self, comps, cam_factory, total=None, policy=None, coverage=None):
        self.cam = cam_factory
        # coverage(lon, lat, hd) -> True when the basemap can carry that frame.
        # A cruise pulls back until the crossing is cheap; past what the plates
        # cover it would paint a flat band (PLATE_PAD), so the pull-back asks.
        self.coverage = coverage
        self.comps = sorted(comps, key=lambda c: c.t)
        self.pol = policy_of(policy)
        self.DRIFT = DRIFT if self.pol.get("drift", True) else ()
        self._prepare()
        self.total = total if total is not None else self.comps[-1].t

    # -- planning -------------------------------------------------------
    def _windows(self, a, b):
        """(pan_win, zoom_win) for this move: lead the expensive component."""
        pol = self.pol
        dlon = (b.lon - a.lon) * math.cos(math.radians(0.5 * (a.lat + b.lat)))
        pan_deg = math.hypot(b.lat - a.lat, dlon)
        ratio = b.hd / max(1e-6, a.hd)
        if pan_deg < 0.25 or abs(math.log(max(1e-9, ratio))) < 0.12:
            return pol["pan_flat"], pol["pan_flat"]
        if ratio <= 0.85:                     # zooming in: pan while still wide
            return pol["pan_win_in"], pol["zoom_win_in"]
        if ratio >= 1.18:                     # zooming out: zoom, then pan
            return pol["pan_win_out"], pol["zoom_win_out"]
        return pol["pan_flat"], pol["pan_flat"]

    def _floor(self, a, b, T):
        """Fraction of this segment's travel played at the hold floor speed.

        A move that carries `v0 * T` frame-heights of travel or less is *all*
        drift: the floor already delivers everything, so no burst is needed and
        the camera glides the whole segment. A bigger move plays the floor as
        its slow part and the surplus in one eased burst.
        """
        b.ta, b.span = a.t, T
        v0 = float(self.pol.get("hold_drift_h") or 0.0)
        if v0 <= 0:
            return 0.0
        return _clamp(v0 * T / max(1e-6, b.dist), 0.0, 1.0)

    def _prepare(self):
        cs = self.comps
        # A composition that lands within one move-gap of a cut is not a move:
        # the cut has already put the new view on screen, so the 0.2 s "move"
        # that follows it is a 6-frame blur nobody can read (dingo 15.97 s cut →
        # 16.17 s re-frame inside a 0.20 s window: CAM_FLOW read the 15 px snap
        # at the end of it, CAM_BURST read a 0.22 s burst below its 0.35 s floor).
        # The authored framing of the later key is the one the cut should land
        # on, so fold it into the cut instead of playing it.
        keep = []
        for c in cs:
            if keep and keep[-1].ease == "hard" and c.ease not in CUT_EASES \
                    and c.t - keep[-1].t < BURST_MIN_GAP:
                prev = keep[-1]
                prev.lon, prev.lat, prev.hd, prev.rot = c.lon, c.lat, c.hd, c.rot
                prev.folded = True
                continue
            keep.append(c)
        if len(keep) != len(cs):
            self.comps = cs = keep
        for i in range(1, len(cs)):
            a, b = cs[i - 1], cs[i]
            T = max(1e-6, b.t - a.t)
            b.dist = distance(a, b)
            b.mode = "cut" if b.ease == "hard" else classify(a, b)
            b.base = 0.0
            b.ta, b.span = a.t, T
            if b.ease == "hard":
                b.pan_win = b.zoom_win = (0.0, 1.0)
                b.ev = [(b.t, 0.0)]
                continue
            if b.ease == "cruise":
                # An authored cruise is the same glide, sized by what it really
                # carries: a fixed 1.45 s window made every authored cruise as
                # long as the cap, whether it crossed a continent or a bay.
                b.base = self._floor(a, b, T)
                self._make_cruise(a, b, T, authored=True)
                continue
            kind = self._glide_kind(a, b, T)
            if kind == "cut":
                # A travel with no room to play leaves the reference's grammar
                # only one way out: the cut it uses for a jump. Stretching the
                # glide past `cruise_max`, or past the segment's own room, is
                # what put 1,402 px of travel into a 0.91 s window (chile
                # 68.7 s, peak 103 px/frame).
                b.ease = "hard"
                b.pan_win = (0.0, 1.0)
                b.zoom_win = (0.0, 1.0)
                b.ev = [(b.t, 0.0)]
                b.burst = 0.0
                b.mode = "cut"
                b._d = (0.0, 0.0, 0.0)
                b.creep = 0.0
                continue
            if kind == "cruise":
                b.base = self._floor(a, b, T)
                self._make_cruise(a, b, T)
                continue
            k, L, b.pan_win, b.zoom_win = size_segment(a, b, T, self.pol)
            b.base = self._floor(a, b, T)
            slot = T / k
            plan = []
            for j in range(k):
                st = j * slot + max(0.0, 0.5 * (slot - L))
                plan.append((st, L))
            shift = T - (plan[-1][0] + plan[-1][1])   # last move lands on the comp
            plan = [(max(0.0, ts + shift), L) for ts, L in plan]
            b.ev = [(a.t + ts, L) for ts, L in plan]
            b.burst = plan[-1][1]
            b._d = (b.lon - a.lon, b.lat - a.lat,
                    math.log(max(1e-6, b.hd) / max(1e-6, a.hd)))
            b.creep = 0.0
        cs[0].dist = 0.0
        cs[0].mode = "open"
        cs[0].burst = 0.0
        cs[0].ev = []
        cs[0].pan_win = cs[0].zoom_win = (0.0, 1.0)


    # -- long moves -----------------------------------------------------
    def _px_travel(self, a, b, hd=None):
        """Screen pixels the pan carries at a field of view (no zoom term)."""
        dlat = b.lat - a.lat
        dlon = (b.lon - a.lon) * math.cos(math.radians(0.5 * (a.lat + b.lat)))
        pan_deg = math.hypot(dlat, dlon)
        h = hd if hd is not None else max(0.05, min(a.hd, b.hd))
        return pan_deg / h * 1920.0

    def _px_zoom(self, a, b):
        """Screen pixels the zoom alone carries (the frame edge's travel)."""
        return 0.5 * abs(math.log(max(1e-6, b.hd) / max(1e-6, a.hd))) * 1920.0

    def _need_s(self, px):
        """Window a smootherstep needs to hold |dv| at the comfort target."""
        return math.sqrt(5.77 * max(1.0, px) / max(0.2, float(self.pol["target_dv"]))) / 30.0

    def _wide_of(self, a, b):
        """Widest field a cruise may cross at (zoom budget, plates, 3.5x)."""
        hds = [c.hd for c in self.comps]
        floor = min(hds) if hds else a.hd
        wide_max = max(max(a.hd, b.hd), min(170.0, float(self.pol["zoom_budget"]) * floor))
        return min(wide_max, 3.5 * max(a.hd, b.hd),
                   max(hds) if hds else wide_max,
                   float(self.pol.get("cruise_hd_cap") or 1e9))

    def _glide_kind(self, a, b, T):
        """burst / cruise / cut for this segment, from what it carries on screen.

        The measure is the *whole* picture travel, pan and zoom together: the
        displacement gate reads the sum of the two, so a 20->35 deg pull-back
        added to a cross is not free just because the pan alone is small.
        """
        px_pan = self._px_travel(a, b)
        if px_pan < float(self.pol.get("cruise_px") or 0.0):
            return "burst"
        if self._need_s(px_pan) <= float(self.pol["burst_max"]) + 1e-6:
            return "burst"
        # it needs more than one move window: glide it wide (a cruise). The
        # crossing is measured at the widened field, because that is where it
        # plays — a 6,157 px jump at the 7 deg framing is 890 px at 66 deg, and
        # the pull-back is what buys the room (greenland 3.4 s opener).
        dlon = (b.lon - a.lon) * math.cos(math.radians(0.5 * (a.lat + b.lat)))
        span = math.hypot(b.lat - a.lat, dlon)
        wide = self._wide_of(a, b)
        ratio = max(1.0, wide / max(1e-6, min(a.hd, b.hd)))
        # the crossing is what the middle of the glide plays; the pull-back and
        # the settle are two eased ramps at its edges, and their budget is the
        # whip line, not the displacement one
        px_cross = span / max(0.05, wide) * 1920.0
        need = max(self._need_s(px_cross), 1.875 * math.log(ratio) / (6.0 * 0.55))
        cap = min(float(self.pol["cruise_max"]), max(0.20, T - 0.10))
        return "cut" if need > cap + 1e-6 else "cruise"

    def _make_cruise(self, a, b, T, authored=False):
        """Pull back, cross while wide, settle in (one continuous glide)."""
        pol = self.pol
        dlat = b.lat - a.lat
        dlon = (b.lon - a.lon) * math.cos(math.radians(0.5 * (a.lat + b.lat)))
        span = math.hypot(dlat, dlon)
        hds = [c.hd for c in self.comps]
        floor = min(hds) if hds else a.hd
        wide_max = max(max(a.hd, b.hd), min(170.0, float(pol["zoom_budget"]) * floor))
        # the shortest glide that fits the speed budget, pulling back no more
        # than the episode's zoom range allows. Sizing the window first and the
        # pull-back after it made every cruise 2.3 s long (45 % of the episode
        # moving); the window is what costs the rhythm, the pull-back is free.
        # A pull-back is capped at 3.5x the shot it leaves: that is the widest
        # zoom ZOOM_BAND's 600 %/s line allows inside a ~0.9 s glide, and a
        # deeper one both whips the scale and pads the plate.
        ceiling = min(wide_max, 3.5 * max(a.hd, b.hd),
                      max(c.hd for c in self.comps) if hds else wide_max,
                      float(pol.get("cruise_hd_cap") or 1e9))
        # Two budgets decide the window, and both are measured at the *widest*
        # pull-back the episode allows:
        #   crossing : px at the ceiling, smootherstep's 5.77 speed step
        #   pull-back: ZOOM_BAND's 600 %/s whip line (1.875x the mean rate)
        # Solving them in a loop let the pair drift to "tiny window, huge
        # pull-back", which is a 2.2 k%/s zoom lurch (greenland 47.9 s).
        ratio_cap = max(1.0, ceiling / max(1e-6, min(a.hd, b.hd)))
        px_cap = span / max(0.05, ceiling) * 1920.0
        L_cross = math.sqrt(5.77 * max(1.0, px_cap) / max(0.2, float(pol["target_dv"]))) / 30.0
        L_zoom = 1.875 * math.log(ratio_cap) / (0.55 * 6.0)
        L_cap = max(float(pol["burst_min"]), min(float(pol["cruise_max"]), T - 0.10))
        L = _clamp(max(float(pol["burst_min"]), L_cross, L_zoom), float(pol["burst_min"]), L_cap)
        n = max(8.0, L * 30.0)
        px_target = float(pol["target_dv"]) * n * n / 5.77
        hd_pan = span / max(1.0, px_target) * 1920.0
        b.ease = "cruise"                 # the renderer plays the wide glide
        b.ev = [(b.t - L, L)]
        b.burst = L
        b.pan_win = b.zoom_win = (0.0, 1.0)
        lo_wide = max(a.hd, b.hd)
        b.wide = _clamp(hd_pan * float(pol["cruise_pad"]), lo_wide, max(ceiling, lo_wide))
        if self.coverage is not None:
            def covers(hd):
                # The whole glide, at the field of view it actually plays: the
                # path crosses the span and the ramp passes through every field
                # between the shot it leaves and `hd`. Checking only the ends at
                # `hd` still let a frame at 54 deg / 71.6 N pad its edge
                # (greenland 76.7 s).
                for k in range(9):
                    u = k / 8.0
                    lon = a.lon + (b.lon - a.lon) * u
                    lat = a.lat + (b.lat - a.lat) * u
                    if u < 0.34:
                        f = smootherstep(u / 0.34)
                        h = a.hd * (hd / max(1e-6, a.hd)) ** f
                    elif u < 0.66:
                        h = hd
                    else:
                        f = smootherstep((u - 0.66) / 0.34)
                        h = hd * (b.hd / max(1e-6, hd)) ** f
                    if not self.coverage(lon, lat, h):
                        return False
                return True

            lo, hi = max(a.hd, b.hd), b.wide
            if not covers(hi):
                if covers(lo):
                    for _ in range(7):             # widest field the plates carry
                        mid = 0.5 * (lo + hi)
                        if covers(mid):
                            lo = mid
                        else:
                            hi = mid
                    b.wide = lo
                else:
                    b.wide = max(a.hd, b.hd)
        # the arrival framing can itself be the whole zoom (dingo 42.2 s: a
        # 3.2 deg blur shot settles on a 72 deg map). The glide has to be long
        # enough to carry that ratio, not only the pull-back above.
        ratio = max(1.0, b.wide / max(1e-6, min(a.hd, b.hd)))
        L_need = 1.875 * math.log(ratio) / (0.55 * 6.0)
        if L_need > L:
            L = min(L_cap, L_need)
            px_target2 = float(pol["target_dv"]) * (max(8.0, L * 30.0)) ** 2 / 5.77
            b.wide = _clamp(span / max(1.0, px_target2) * 1920.0 * float(pol["cruise_pad"]),
                            lo_wide, max(ceiling, lo_wide))
            b.ev = [(b.t - L, L)]
            b.burst = L
        ratio = max(1.0, b.wide / max(1e-6, min(a.hd, b.hd)))
        # smootherstep's peak rate is 1.875x its mean: the ramp has to carry
        # the whole pull-back inside 600 %/s (ZOOM_BAND's whip line)
        b.ramp = _clamp(1.875 * math.log(max(1.0, b.wide / max(1e-6, min(a.hd, b.hd))))
                        / (6.0 * max(0.2, L)), 0.34, 0.58)
        b._d = (b.lon - a.lon, b.lat - a.lat,
                math.log(max(1e-6, b.hd) / max(1e-6, a.hd)))
        b.creep = 0.0

    # -- progress -------------------------------------------------------
    @staticmethod
    def _progress(b, t, win):
        """Fraction of this segment's travel done at t, for one component.

        Inside a move window it is a smootherstep remapped onto `win`; between
        the windows of a split segment it is flat (the camera holds). The value
        is continuous at every window edge and so is its derivative.
        """
        ev = b.ev
        k = len(ev)
        base = b.base
        u_all = (_clamp((t - b.ta) / max(1e-6, b.span), 0.0, 1.0)
                 if base > 0.0 else 0.0)
        if not ev:
            # a segment whose whole travel is the floor: one soft glide
            return softfloor(u_all) if base > 0.0 else 1.0
        for i, (ts, L) in enumerate(ev):
            if t < ts:
                return (i / k) * (1.0 - base) + base * softfloor(u_all)
            u = (t - ts) / L
            if u <= 1.0:
                s = smootherstep_win(u, win[0], win[1])
                return ((i + s) / k) * (1.0 - base) + base * softfloor(u_all)
        return 1.0

    # -- evaluation -----------------------------------------------------
    def core(self, t):
        """Authored position at t (no ambient drift)."""
        cs = self.comps
        if t <= cs[0].t or len(cs) < 2:
            c = cs[0]
            return c.lon, c.lat, c.hd, c.rot
        i = 0
        for j, c in enumerate(cs):
            if c.t <= t:
                i = j
        if i >= len(cs) - 1:
            c = cs[-1]
            return c.lon, c.lat, c.hd, c.rot
        a, b = cs[i], cs[i + 1]
        if b.ease == "hard":
            # A cut holds the frame it was on, but a hold is not a freeze: the
            # floor plays as a slow push-in (half the hold speed, in scale).
            # france_brazil has two cut segments (9.2-11.1 s, 21.0-23.6 s) and
            # without this the picture sat dead still for ~2 s before each cut.
            v0 = float(self.pol.get("hold_drift_h") or 0.0)
            dt = max(0.0, t - a.t)
            if v0 > 0.0 and dt > 0.0:
                # |dlog hd| = v0 * dt plays the floor in scale (0.5 H per log unit)
                return a.lon, a.lat, a.hd * math.exp(-0.5 * v0 * dt), a.rot
            return a.lon, a.lat, a.hd, a.rot
        if b.ease == "cruise" and b.ev:
            ts, L = b.ev[0]
            u = _clamp((t - ts) / max(1e-6, L), 0.0, 1.0)
            wide = b.wide or max(a.hd, b.hd)
            # Zoom out quickly, pan across the whole glide (fastest while wide),
            # then settle. Smootherstep ends at zero speed so the hold is smooth.
            # A 6-8x pull-back spread over 22 % of a 1.2 s glide is 3.5 %/frame
            # of zoom — a snap the eye reads as a lurch. A third of the window
            # each way keeps the pull-back inside the 1.5 %/frame band.
            r = getattr(b, "ramp", 0.34)
            base = b.base
            u_all = (_clamp((t - b.ta) / max(1e-6, b.span), 0.0, 1.0)
                     if base > 0.0 else 0.0)
            dlog = math.log(max(1e-6, b.hd) / max(1e-6, a.hd))
            # The window profile, expressed as a fraction of the segment's *net*
            # log change so the floor can be added to it without double counting:
            # w1 = how far the pull-back overshoots the net change.
            w1 = (math.log(max(1e-6, wide) / max(1e-6, a.hd)) / dlog
                  if abs(dlog) > 1e-9 else 0.0)
            if r > 1e-6 and u < r:
                zf = w1 * smootherstep(u / r)
            elif u < 1.0 - r:
                zf = w1
            else:
                zf = w1 + (1.0 - w1) * smootherstep((u - (1.0 - r)) / r)
            # outside the window this is the floor alone (a slow drift in scale,
            # no pull-back), inside it the glide carries the rest
            zf = base * softfloor(u_all) + (1.0 - base) * zf
            hd = a.hd * math.exp(dlog * zf)
            # The pan carries the floor for the whole segment, so the glide
            # starts from the drift speed it has been creeping at and settles
            # back into it — no dead stretch before the pull-back.
            pp = base * softfloor(u_all) + (1.0 - base) * smootherstep(u)
            dlon, dlat, _dlog = b._d
            return a.lon + dlon * pp, a.lat + dlat * pp, hd, a.rot + (b.rot - a.rot) * pp
        pp = self._progress(b, t, b.pan_win)
        pz = self._progress(b, t, b.zoom_win)
        dlon, dlat, dlog = b._d
        lon = a.lon + dlon * pp
        lat = a.lat + dlat * pp
        hd = a.hd * math.exp(dlog * pz)
        rot = a.rot + (b.rot - a.rot) * pp
        return lon, lat, hd, rot

    def at(self, t):
        lon, lat, hd, rot = self.core(t)
        two = 2 * math.pi
        dlat = dlon = 0.0
        for amp, per, ph in self.DRIFT:
            w = two * t / per + ph
            dlat += amp * math.sin(w)
            dlon += amp * math.cos(w)
        lat += hd * dlat
        lon += hd * dlon / max(0.25, math.cos(math.radians(lat)))
        return self.cam(lon, lat, hd, rot=rot)

    # -- description, for QC / diagnostics ------------------------------
    @property
    def keys(self):
        return [c.as_key() for c in self.comps]

    def moves(self, t0=0.0, t1=None, min_dist=0.06):
        """Composed arrivals. A hard cut is a picture change, not a move: it has
        no window and no travel to play, so it is not counted here (the rhythm
        gates read `burst_events`, the peak gates skip cuts themselves)."""
        t1 = self.total if t1 is None else t1
        out = []
        for c in self.comps[1:]:
            if c.t < t0 or c.t > t1 or c.dist < min_dist or c.ease == "hard":
                continue
            out.append({"t": round(c.t, 3), "mode": c.mode, "dist": round(c.dist, 3),
                        "burst": round(c.burst, 2), "pass": 0.0, "hd": round(c.hd, 2),
                        "ease": c.ease})
        return out

    def mode_mix(self, t0=0.0, t1=None):
        out = {}
        for m in self.moves(t0, t1):
            out[m["mode"]] = out.get(m["mode"], 0) + 1
        return out

    def burst_events(self, t0=0.0, t1=None):
        """Every move the curve actually plays, in order.

        `moves()` counts composed arrivals (one per authored composition, the
        unit the reference's 2.7-4.2 per episode was measured in). A long hold
        plays two or three moves to reach one composition, so the rhythm gates
        (spacing, peak-to-median) read this list instead.
        """
        t1 = self.total if t1 is None else t1
        out = []
        for c in self.comps[1:]:
            if not c.ev or c.ease == "hard":
                continue
            k = len(c.ev)
            for ts, L in c.ev:
                if ts + L < t0 or ts > t1:
                    continue
                out.append({"t0": round(ts, 3), "t1": round(ts + L, 3), "L": round(L, 3),
                            "seg": round(c.t, 3), "mode": c.mode,
                            "dist": round(c.dist / k, 3), "n_in_seg": k})
        out.sort(key=lambda e: e["t0"])
        return out

    def rate_profile(self, t0, t1, steps=900):
        out = []
        for i in range(steps):
            t = t0 + (t1 - t0) * i / (steps - 1)
            c = self.at(t)
            out.append((t, c.hd, c.lon, c.lat))
        return out


# ---------------------------------------------------------------- from story
def compressor(hds, lo, hi):
    """Log-range compression of the authored hd values into (lo, hi).

    The story's compositions were framed against the reference stills, but the
    whole episode spanned hd 4.7-52.4 (11x) where the reference uses 3-4x. A
    log-linear map keeps every beat's relative wideness (which is what the still
    comparison tuned) and pulls the extremes in: 4.7 → 6.5, 52.4 → 26.0.
    """
    a, b = math.log(min(hds)), math.log(max(hds))
    A, B = math.log(lo), math.log(hi)
    if b - a < 1e-6:
        return lambda hd: hd
    k = (B - A) / (b - a)

    def f(hd):
        return math.exp(A + (math.log(max(1e-6, hd)) - a) * k)
    return f


def comps_from_story(story, tl, hd_range=None, lead=LEAD, accept_m=None):
    """Authored keys → compositions, with the reference's timing grammar.

    * a key's time is when the camera **arrives** there (that is what the PCHIP
      engine treated them as, and it is how the stills were matched),
    * a beat with no authored keys is one composition, reached `lead` after its
      line starts (the reference starts a move ~0.2 s after speech),
    * hd is compressed into the reference's 3-4x range,
    * a composition closer than ACCEPT_M, or than MIN_SPACING in time, is folded
      into the previous one — it would be a micro-snap, not a move.
    """
    if hd_range is None:
        hd_range = story.get("cam_range", HD_RANGE)
    if accept_m is None:
        accept_m = float((story.get("cam_policy") or {}).get("accept_m") or ACCEPT_M)
    hds = []
    pairs = list(zip(story["beats"], tl["beats"]))
    for b, _tb in pairs:
        for m in (b.get("cam") or {}).get("moves") or []:
            hds.append(float(m[3]))
        c = b.get("cam") or {}
        if not (c.get("moves")) and c.get("hd"):
            hds.append(float(c["hd"]))
    if hd_range == "authored":
        # same floor as gv2.Cam (border.HD_FLOOR): authored deep zooms such as
        # a 300 m island must survive. Episodes whose keys stay above 0.4°
        # are unchanged.
        C = lambda hd: max(0.008, float(hd))                        # noqa: E731
    else:
        C = compressor(hds, *[float(v) for v in hd_range])

    raw = []                       # (t, lon, lat, hd, ease, rot)
    for bi, (b, tb) in enumerate(pairs):
        c = b.get("cam") or {}
        moves = c.get("moves")
        if not moves:
            raw.append((tb["t0"] + lead, float(c["lon"]), float(c["lat"]),
                        float(c["hd"]), c.get("transition", "glide"), float(c.get("rot") or 0)))
            continue
        for mi, m in enumerate(moves):
            ease = m[4] if len(m) > 4 and not isinstance(m[4], (int, float)) else "glide"
            rot = 0.0
            if len(m) > 5:
                rot = float(m[5])
            elif len(m) > 4 and isinstance(m[4], (int, float)):
                rot = float(m[4])
            raw.append((tb["t0"] + float(m[0]), float(m[1]), float(m[2]),
                        float(m[3]), ease, rot))

    comps = []
    for t, lon, lat, hd, ease, rot in raw:
        hd2 = C(hd)
        cut = ease in CUT_EASES
        kind = "hard" if cut else ("cruise" if ease == "cruise" else "burst")
        if not comps:
            comps.append(Composition(max(0.0, t - (0.08 if t >= 0.08 else t)), lon, lat, hd2,
                                     "open", kind, rot))
            continue
        prev = comps[-1]
        cand = Composition(t, lon, lat, hd2, rot=rot)
        d = distance(prev, cand)
        # a roll is a real move even when the centre barely shifts
        if abs(rot - prev.rot) > 8:
            d = max(d, 0.35)
        if not cut:
            too_close = (t - prev.t < BURST_MIN_GAP) or \
                        (t - prev.t < MIN_SPACING and d < BIG_MOVE)
            if too_close or d < accept_m:
                prev.lon, prev.lat, prev.hd, prev.rot = lon, lat, hd2, rot
                if kind == "cruise":
                    prev.ease = "cruise"
                continue
        comps.append(Composition(t, lon, lat, hd2, "reframe", kind, rot))
    return comps
