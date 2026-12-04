#!/usr/bin/env python3
"""BrandMap episode builder — a spec file in, stills sheet (and clip) out.

    python3 brandmap/build.py spec/japan_brands.json --sheet /workspace/downloads/x.png
    python3 brandmap/build.py spec/japan_brands.json --stills 1.3,3.95,18.9
    python3 brandmap/build.py spec/japan_brands.json --clip out.mp4

Reuse map (nothing here re-implements the factory):
  * modules.core.build_mercator / crop_basemap / plan_glides / pose_at / Cam —
    the same satellite stack, camera easing and hold drift every episode uses.
    The country frame is served by the regional plate stack
    (`data/basemap_cache/regions/<country>_bm8.jpg`), not the 4096 px world plate.
  * modules.demo_render.render_still — the factory's still/clip host (grade,
    ocean mask, factory module handlers, label flush).
  * modules.boundary.fill_rings — highlight fill clipped to the photographed coast.
  * modules.brandmap — admin-1 geometry, the highlight, the logo deck.

Beat grammar (reference @맵리지Mapledge): hook (1 s fly-in, title) → one unit per
beat (1.85 s: 0.45 s glide, fill 0.42 s, logo pop 0.34 s, hold) → pull back with
the deck accumulated and a closing line. Caption sits at the house CAP_Y=1400.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parents[1]          # ggt_template/
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / 'modules'))

from modules.core import (W, H, Cam, WHITE, INK, text_sprite, paste,   # noqa: E402
                          build_mercator, plan_glides, pose_at, collect_reacts,
                          interpolate_cam)
from modules import brandmap as BM                                     # noqa: E402
from modules.demo_render import render_still                           # noqa: E402
from modules.searoute import set_ocean_merc                            # noqa: E402

CAP_Y = 1400
SAFE_BOTTOM = 1500
PUSH = 1.16          # cut-beat entry scale (see cut_points)


# --------------------------------------------------------------------------- #
# spec
# --------------------------------------------------------------------------- #
def load(path):
    spec = json.loads(Path(path).read_text())
    base = Path(path).resolve().parents[2]          # ggt_template/
    for r in spec['regions']:
        f = r['brand']['file']
        r['brand']['file'] = str((base / f).resolve())
    return spec


def elements(spec, keys=None, holds=None):
    """Elements for the episode; sizes each logo from its own unit.

    A deck logo is set from the unit it sits on, not from a global constant: Tokyo
    is 1/5 the screen width of Aichi, and a fixed 205 px mark swallowed Kanagawa
    whole on the Honda beat. Rule: 0.78 × the unit's on-screen width, clamped to
    150–215 px (the reference deck sits at 15–20 % of the frame).

    The deck layout itself is solved ONCE at the beat scale and once at the
    outro scale (`deck_layouts`) and carried on each region as a fixed screen
    offset, so panning never re-solves it and never nudges a mark.
    """
    if keys:
        lo, hi = int(spec.get('logo_min', 165)), int(spec.get('logo_max', 215))
        for r in spec['regions']:
            lon, lat, hd, rot = pose_at(r['t_on'] + 0.45, keys, holds or set())
            cam = Cam(lon, lat, hd, rot)
            r['beat_hd'] = float(hd)
            ring = BM.widest_ring(r['rings']) if r.get('rings') else None
            if ring is None:
                g = BM.admin1(spec['country'], r['iso'])
                ring = BM.widest_ring(g['rings'])
            xs = [cam(lo, la)[0] for lo, la in ring]
            uw = max(xs) - min(xs)
            r['logo_w'] = int(min(hi, max(lo, 0.78 * uw)))
    els = BM.from_spec(spec)
    if spec.get('deck') == 'rigid':
        deck_layouts(spec, els)
    return els


def deck_layouts(spec, els):
    """Solve the deck once per zoom scale and hang it on the regions.

    The beat scale (all beats share one `hd`, so a pan translates the deck
    without changing it) and then a ~14 % geometric ladder up to the outro scale
    (the pull-back to the whole country, where all eight marks are on screen at
    once and the anchors are ~2.3× closer together). Each rung is solved at its
    own logo size, so the marks walk to their wide arrangement through layouts
    that are collision-free at every rung — a designed move, not a re-flow.
    """
    regions = els[0]['regions']
    lw = int(spec.get('logo_w', 230))
    hd_beat = float(spec.get('deck_hd') or 0) or float(regions[0].get('beat_hd') or 8.6)
    hd_out = float(outro_shots(spec)[-1]['hd'])

    def solve(hd):
        ref = Cam(spec['hook']['lon'], spec['hook']['lat'], hd)
        items = []
        for r in regions:
            w = int(r.get('logo_w') or lw)
            bh = float(r.get('beat_hd') or hd)
            if hd > bh:
                w = int(round(w * max(0.60, (bh / hd) ** 0.5)))
            spr = BM._sprite(r, w)
            box = spr.info.get('box') or (0, 0, spr.width, spr.height)
            x, y = ref(r['lon'], r['lat'])
            items.append(dict(key=r['key'], x=x, y=y,
                              w=box[2] - box[0], h=box[3] - box[1]))
        return BM.solve_layout(items)

    scales = [hd_beat]
    while scales[-1] < hd_out - 1e-6:
        scales.append(min(hd_out, scales[-1] * 1.14))
    solved = [(hd, solve(hd)) for hd in scales]
    for r in regions:
        r['offs'] = [(hd, o[r['key']]) for hd, o in solved]
        r['hd_beat'] = hd_beat
        r['hd_out'] = hd_out


def outro_shots(spec):
    """Outro as a list of shots: [{arrive, lon, lat, hd, caption, caption_t}].

    One shot is the compact case (Japan's first cut pulled back over the whole
    belt). A country whose belt is wider than one portrait frame (the east/west
    halves of Japan, the US) needs two: the deck cannot shrink far enough to keep
    8 logos legible over 1 000 km, and the module is honest about it (a mark that
    would have to drift > 130 px from its hometown is not drawn at all), so the
    eighth logo simply vanished from the single-shot outro. Two shots — the half
    that just closed, then a cut to the other half — keep every mark on its own
    ground. `cut: true` on a shot makes the join a hard cut, not a glide.
    """
    o = spec['outro']
    return [o] if isinstance(o, dict) else list(o)


def cut_points(spec):
    """Hard cuts: a beat that opens its own camera segment, or an outro shot.

    A continent is not a prefecture chain: the US hops are 10-23° apart, and a
    glide that big needs ~6 s at the house pan cap. Asked for a 2.6 s beat the
    planner simply starts the move earlier, so the beat's fill lands while the
    camera is still crossing Nevada (measured at hd 26: 9 s of glide for the
    Texas beat). The format's answer is a cut — each state gets its own frame,
    the hold drift keeps it alive, and the deck still accumulates.
    """
    out = []
    for r in spec['regions']:
        cam = r.get('cam') or {}
        if r.get('cut'):
            t = round(float(r['t_on']) - 0.62, 3)
            out.append(dict(t=t, kind='beat',
                            pose=(float(cam['lon']), float(cam['lat']), float(cam['hd']))))
    for s in outro_shots(spec)[1:]:
        if s.get('cut'):
            out.append(dict(t=float(s['arrive']), kind='shot',
                            pose=(float(s['lon']), float(s['lat']), float(s['hd']))))
    return sorted(out, key=lambda c: c['t'])


def targets(spec):
    """Camera destinations: hook pose, one per unit, outro shot(s).

    A unit's beat frames the BELT it belongs to (`cam`), not the unit alone: the
    format's payoff is the growing yellow mass, so the camera stays wide enough
    that the fills already laid down are on screen with the new one. When two
    consecutive beats share a camera the plan inserts no key and the hold drift
    carries the motion.
    """
    out = [dict(t=0.0, lon=spec['hook']['lon'], lat=spec['hook']['lat'],
                hd=spec['hook']['hd'])]
    # explicit hook hold: the title needs the wide frame for ~2.5 s, and a same-
    # pose target stops plan_glides from starting the first glide underneath it
    hold_to = spec['hook'].get('hold_to')
    if hold_to:
        out.append(dict(t=hold_to, lon=spec['hook']['lon'], lat=spec['hook']['lat'],
                        hd=spec['hook']['hd']))
    cam = dict(lon=spec['hook']['lon'], lat=spec['hook']['lat'], hd=spec['hook']['hd'])
    # How long before a beat the camera is already parked on it. The house value
    # is 0.55 s; a country whose belt doubles back (Japan: Tokyo -> Osaka is 4.2°
    # back west) cannot spend that much of the beat on the arrival, or the beat's
    # own mark pops while the camera is already leaving it.
    lead = float(spec.get('arrive_lead', 0.55))
    for r in spec['regions']:
        cam = dict(r.get('cam') or cam)
        if r.get('cut'):
            # A cut beat starts its own segment: one target, the pose it settles
            # on after the push-in (camera() opens it 16 % wider and a little
            # off-axis, so the beat still moves without travelling the continent).
            out.append(dict(t=round(r['t_on'] + 1.0, 3), lon=cam['lon'], lat=cam['lat'],
                            hd=cam['hd']))
            continue
        out.append(dict(t=round(r['t_on'] - lead, 3), lon=cam['lon'], lat=cam['lat'],
                        hd=cam['hd'], snap=bool(r.get('snap'))))
        # a same-pose target keeps the camera on the beat instead of drifting
        # toward the next one the moment the fill lands. It is not a fixed
        # 1.35 s: on a country whose belt doubles back, a hold that long leaves
        # the next hop only ~1 s and the planner takes it out of the PREVIOUS
        # beat (the mark pops while the camera is already leaving). `hold_beat`
        # trades a shorter hold for an unhurried hop.
        out.append(dict(t=round(r['t_on'] + float(spec.get('hold_beat', 1.35)), 3),
                        lon=cam['lon'], lat=cam['lat'], hd=cam['hd']))
    for s in outro_shots(spec):
        out.append(dict(t=s['arrive'], lon=s['lon'], lat=s['lat'], hd=s['hd']))
        out.append(dict(t=round(s['arrive'] + 0.9, 3), lon=s['lon'], lat=s['lat'],
                        hd=s.get('hd1', s['hd'])))
    last = outro_shots(spec)[-1]
    out.append(dict(t=spec['total'], lon=last['lon'], lat=last['lat'], hd=last['hd']))
    return out


def camera(spec):
    """Keys/holds for the episode, split at every declared cut.

    Each segment is planned independently (its own arrive budget) and then
    joined: a segment's first key IS the cut, so no glide is spent travelling
    between them. A segment opens with `hook_k=1.0` so the planner takes the
    authored pose as the start key instead of synthesising a 1.6x opening zoom.
    The outgoing frame is frozen one frame before each cut — without that key the
    gap reads as a slow pan instead of a cut.
    """
    fps = float(spec.get('fps', 30))
    total = float(spec['total'])
    cuts = cut_points(spec)
    if not cuts:
        return plan_glides(targets(spec), total, hook_k=1.6, settle=1.0)
    all_t = targets(spec)
    bounds = [0.0] + [c['t'] for c in cuts] + [total]
    keys, holds = [], set()
    for i in range(len(bounds) - 1):
        t0, t1 = bounds[i], bounds[i + 1]
        seg = [t for t in all_t
               if ((0.0 <= float(t['t']) < t1 - 1e-6) if i == 0
                   else (t0 + 1e-6 < float(t['t']) < t1 - 1e-6))]
        # plan in segment-relative time: plan_glides' hook path always opens at
        # 0.0, so absolute times would put every segment's first key at 0 s
        seg = [dict(t=round(float(t['t']) - t0, 3), lon=t['lon'], lat=t['lat'], hd=t['hd'])
               for t in seg]
        if i > 0:
            lo, la, hd = cuts[i - 1]['pose']
            if cuts[i - 1]['kind'] == 'beat':
                # enter 16 % wide and ~2 % off-axis: the push-in plus the drift
                # keeps a single-state beat alive without a continental pan
                seg = [dict(t=0.02, lon=lo + 0.02 * hd, lat=la + 0.015 * hd,
                            hd=hd * PUSH)] + seg
            else:
                seg = [dict(t=0.0, lon=lo, lat=la, hd=hd)] + seg
        k, h = plan_glides(seg, t1 - t0, hook_k=(1.6 if i == 0 else 1.0),
                           settle=(1.0 if i == 0 else 0.2))
        keys += [(round(t0 + t, 4), lo, la, hd) for t, lo, la, hd in k]
        holds |= {round(t0 + t, 4) for t in h}
        pre = round(t1 - 1.0 / fps, 4)
        if i < len(bounds) - 2 and pre > keys[-1][0] + 1e-6:
            lo0, la0, hd0 = interpolate_cam(keys, pre)
            keys.append((pre, lo0, la0, hd0))
            holds.add(pre)
    uniq = {round(k[0], 4): k for k in keys}
    return [uniq[t] for t in sorted(uniq)], holds


def captions(spec):
    """(t0, t1, [sprites]) — one subtitle per beat, house caption band.

    Each line is auto-fitted to a 920 px safe width (1080 − 80 px each side): at
    58 px the outro line measured ~1210 px and was cut on both sides. A caption
    may carry \n to break into stacked lines (the closing line does).
    """
    out = []

    def cap(text, size=58):
        lines = text.split('\n')
        while True:
            sprs = [text_sprite(t, size, WHITE, stroke=max(4, size // 10)) for t in lines]
            if max(s.width for s in sprs) <= 920 or size <= 40:
                return sprs
            size -= 2

    if spec.get('beat_captions', True):
        # The per-beat subtitle is the factory default. Japan's audio-first pass
        # turns it off (`beat_captions: false`): the logo already carries the
        # brand, the voice already says the prefecture, and a third copy of the
        # same two words at the bottom pulled the eye off the map. The `caption`
        # fields stay in the spec — the sheet labels and the description read
        # them; only the drawn band goes away.
        for i, r in enumerate(spec['regions']):
            t0 = r['t_on'] - 0.12
            t1 = r['t_on'] + 1.58
            out.append((t0, t1, cap(r['caption'])))
    for o in outro_shots(spec):
        if o.get('caption'):
            t0, t1 = o.get('caption_t') or [o['arrive'] + 0.3, spec['total']]
            out.append((t0, t1, cap(o['caption'])))
    return out


def title_sprites(spec):
    """Hook title, auto-fitted to the 920 px safe width like the captions.

    At the fixed 84 px the authored lines measured 942 px (Japan), 1 058 (US)
    and 1 100 (Germany) — Germany was clipped by the frame edge and the other
    two sat inside the 80 px margin. The size now walks down until the widest
    line fits 920 px ("KEEP AMERICA ALIVE" lands at 74 px).
    """
    h = spec['hook']
    kick = text_sprite(h.get('kicker', ''), 40, (234, 179, 8), stroke=4) if h.get('kicker') else None
    size = 84
    while True:
        lines = [text_sprite(t, size, WHITE, stroke=max(4, size // 12))
                 for t in h.get('title') or []]
        if max((s.width for s in lines), default=0) <= 920 or size <= 56:
            return kick, lines
        size -= 2


def draw_text(fr, sprites, t, spec):
    d = ImageDraw.Draw(fr)
    h = spec['hook']
    kick, lines = sprites
    if h.get('t0', 0) <= t < h.get('t1', 0):
        a, _ = (1.0, 1.0)
        u = min(1.0, max(0.0, (t - h['t0']) / 0.30))
        v = min(1.0, max(0.0, (h['t1'] - t) / 0.25))
        al = min(u, v)
        y = 330
        if kick is not None:
            paste(fr, kick, W / 2, y, al=al)
            y += 78
        for spr in lines:
            paste(fr, spr, W / 2, y + spr.height / 2, al=al, sc=0.96 + 0.04 * u)
            y += spr.height + 6
    for t0, t1, sprs in captions(spec):
        if t0 <= t < t1:
            u = min(1.0, (t - t0) / 0.12)
            n = len(sprs)
            for i, spr in enumerate(sprs):
                y = CAP_Y + (i - (n - 1) / 2) * 78
                paste(fr, spr, W / 2, y, al=1.0, sc=0.94 + 0.06 * u)


# --------------------------------------------------------------------------- #
# stills
# --------------------------------------------------------------------------- #
def still(spec, t, merc=None, keys=None, holds=None, els=None, text=True):
    keys = keys or camera(spec)[0]
    holds = holds if holds is not None else camera(spec)[1]
    els = els if els is not None else elements(spec, keys, holds)
    rgb, cam = render_still(keys, holds, els, t, merc=merc)
    fr = rgb.convert('RGBA')
    if text:
        draw_text(fr, title_sprites(spec), t, spec)
    return fr.convert('RGB'), cam


def sheet(spec, times, out, merc=None):
    """Contact sheet: 4×2 panels, each labelled with its beat (and the seconds)."""
    keys, holds = camera(spec)
    els = elements(spec, keys, holds)
    cols = 4 if len(times) > 6 else 3
    w = 500
    h = int(w * H / W)
    pad = 46
    head = 96
    rows = (len(times) + cols - 1) // cols
    S = Image.new('RGB', (cols * w, head + rows * (h + pad)), (14, 16, 20))
    d = ImageDraw.Draw(S)
    from modules.core import font as _font
    d.text((26, 26), f'{spec.get("title", spec["slug"])}  ·  BrandMap template sheet  ·  {len(times)} cuts',
           fill=(255, 255, 255), font=_font(34))
    labels = []
    for r in spec['regions']:
        labels.append((r['t_on'] + 0.9, r['caption']))
    labels.append((times[0], 'HOOK'))
    shots = outro_shots(spec)
    for i, s in enumerate(shots):
        name = 'OUTRO' if len(shots) == 1 else 'OUTRO ' + str(s.get('name') or i + 1)
        labels.append((float(s['arrive']) + 0.35, name))
    for i, t in enumerate(times):
        im, cam = still(spec, t, merc=merc, keys=keys, holds=holds, els=els)
        x, y = (i % cols) * w, head + (i // cols) * (h + pad)
        S.paste(im.resize((w, h), Image.LANCZOS), (x, y + pad))
        near = min(labels, key=lambda q: abs(q[0] - t))[1]
        d.text((x + 10, y + 12), f'{i + 1}. {near}   {t:.2f}s',
               fill=(236, 240, 246), font=_font(21))
    S.save(out, quality=92)
    return out


# --------------------------------------------------------------------------- #
# self-check
# --------------------------------------------------------------------------- #
def qc(spec, keys, holds, els, step=0.25):
    regions = els[0]['regions']
    cap = captions(spec)
    lw = int(spec.get('logo_w', 230))
    lead = float(spec.get('logo_lead', 0.22))
    rigid = els[1].get('rigid', True)
    bad = []
    prev = None
    moved = 0
    samples = np.arange(0.0, spec['total'] + 1e-6, step)
    for t in samples:
        lon, lat, hd, rot = pose_at(float(t), keys, holds)
        cam = Cam(lon, lat, hd, rot)
        if prev is not None:
            if abs(math.log(hd / prev[2])) > 1e-4 or math.hypot(lon - prev[0], lat - prev[1]) > 1e-4:
                moved += 1
        prev = (lon, lat, hd)
        d = BM.deck(regions, cam, float(t), lead, lw, rigid)
        live = [q for q in d if q['edge'] >= 0.999]    # whole mark on screen
        for i, q1 in enumerate(live):
            b1 = q1['box']
            if b1[1] < 24 or b1[3] > H - 24 or b1[0] < 0 or b1[2] > W:
                bad.append((round(float(t), 2), 'EDGE', q1['key'], [round(v) for v in b1]))
            if b1[3] > SAFE_BOTTOM:
                bad.append((round(float(t), 2), 'UI', q1['key'], [round(v) for v in b1]))
            for q2 in live[i + 1:]:
                b2 = q2['box']
                if not (b1[2] <= b2[0] or b2[2] <= b1[0] or b1[3] <= b2[1] or b2[3] <= b1[1]):
                    bad.append((round(float(t), 2), 'OVERLAP', f"{q1['key']}/{q2['key']}", None))
            for t0, t1, sprs in cap:
                if not (t0 <= t < t1):
                    continue
                n = len(sprs)
                for si, spr in enumerate(sprs):
                    cy = CAP_Y + (si - (n - 1) / 2) * 78
                    cb = (W / 2 - spr.width / 2, cy - spr.height / 2,
                          W / 2 + spr.width / 2, cy + spr.height / 2)
                    if not (b1[2] <= cb[0] or cb[2] <= b1[0] or b1[3] <= cb[1] or cb[3] <= b1[1]):
                        bad.append((round(float(t), 2), 'CAPTION_HIT', q1['key'], None))
                    if cb[0] < 80 or cb[2] > W - 80:
                        bad.append((round(float(t), 2), 'CAPTION_EDGE', spr.width, None))
    # every unit is on screen and big enough on its own beat, and its own mark
    # is actually drawn there — fully inside the picture, near its hometown.
    sizes = {}
    for r in regions:
        lon, lat, hd, rot = pose_at(r['t_on'] + 0.9, keys, holds)
        cam = Cam(lon, lat, hd, rot)
        ring = BM.widest_ring(r['rings'])
        pts = [cam(lo, la) for lo, la in ring]
        a2 = 0.0
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            a2 += x0 * y1 - x1 * y0
        area = abs(a2) / 2
        sizes[r['key']] = round(area / (W * H) * 100, 2)
        if area < 0.0012 * W * H:
            bad.append((round(r['t_on'], 2), 'UNIT_SMALL', r['key'], sizes[r['key']]))
        if not BM.inside(r['rings'], r['lon'], r['lat']):
            bad.append((round(r['t_on'], 2), 'ANCHOR_OUTSIDE', r['key'], None))
        qi = {q['key']: q for q in BM.deck(regions, cam, r['t_on'] + 0.9, lead, lw, rigid)}.get(r['key'])
        if qi is None or qi['edge'] < 0.999:
            bad.append((round(r['t_on'], 2), 'OWN_MARK_MISSING', r['key'],
                        None if qi is None else round(qi['edge'], 2)))
        else:
            ax, ay = cam(r['lon'], r['lat'])
            band = 0.16 * H
            if abs(qi['y'] - ay) > band:
                bad.append((round(r['t_on'], 2), 'MARK_DRIFT', r['key'], round(qi['y'] - ay)))
    # never delete a mark that is still over its own land: on every beat, every
    # earlier mark whose hometown is inside the safe frame must still be drawn.
    for r in regions[1:]:
        t = r['t_on'] + 0.9
        lon, lat, hd, rot = pose_at(t, keys, holds)
        cam = Cam(lon, lat, hd, rot)
        have = {q['key']: q for q in BM.deck(regions, cam, t, lead, lw, rigid)}
        for q0 in regions:
            if q0['t_on'] + lead > t:
                continue
            ax, ay = cam(q0['lon'], q0['lat'])
            if 260 <= ax <= W - 260 and 240 <= ay <= 1240:
                e = (have.get(q0['key']) or {}).get('edge', 0.0)
                if e < 0.99:
                    bad.append((round(t, 2), 'MARK_LOST', q0['key'], round(e, 2)))
    # the outro payoff: on a ONE-SHOT outro all eight marks must be held at the
    # settle point. A multi-shot outro splits the deck on purpose (the US belt is
    # 10.7° across and cannot hold eight legible marks in one frame), so the rule
    # only applies where the spec promises a single frame.
    if len(outro_shots(spec)) == 1:
        last = outro_shots(spec)[-1]
        t = float(last['arrive']) + 1.0
        lon, lat, hd, rot = pose_at(t, keys, holds)
        cam = Cam(lon, lat, hd, rot)
        held = {q['key']: q for q in BM.deck(regions, cam, t, lead, lw, rigid)
                if q['edge'] >= 0.99}
        missing = [r['key'] for r in regions if r['t_on'] + lead <= t and r['key'] not in held]
        if missing:
            bad.append((round(t, 2), 'OUTRO_MISSING', ','.join(missing), None))
    return dict(ok=not bad, findings=bad, motion_share=round(moved / max(1, len(samples) - 1), 3),
                unit_area_pct=sizes, frames=len(samples))


# --------------------------------------------------------------------------- #
# clip
# --------------------------------------------------------------------------- #
def clip(spec, out, fps=None, merc=None, t0=0.0, t1=None):
    """Encode [t0, t1) — a chunk of the cut, default the whole of it.

    Each call opens its own encoder, so a render that does not fit in one
    process's budget can be split on frame boundaries and joined with the
    concat demuxer (`render_chunks.py`); identical encoder settings keep the
    join a stream copy. The camera plan is always built from the FULL spec:
    planning a truncated episode would change the glide timing and leave a
    seam at the join.
    """
    fps = fps or int(spec.get('fps', 30))
    keys, holds = camera(spec)
    els = elements(spec, keys, holds)
    merc = merc or build_mercator()
    i0 = int(round(float(t0) * fps))
    n = int(round((float(t1) if t1 is not None else spec['total']) * fps))
    cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y',
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fps),
           '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
           '-pix_fmt', 'yuv420p', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(i0, n):
        im, _cam = still(spec, i / fps, merc=merc, keys=keys, holds=holds, els=els)
        p.stdin.write(np.asarray(im).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit('ffmpeg failed')
    return out


# --------------------------------------------------------------------------- #
# audio (TTS narration + bed + SFX) and the muxed cut
# --------------------------------------------------------------------------- #
def _audio_mod():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import audio as _a
    return _a


def audio_workdir(spec, work=None):
    d = Path(work) if work else Path('/workspace/work_brandmap_audio') / spec['slug']
    d.mkdir(parents=True, exist_ok=True)
    return d


def build_audio(spec, work=None, wav=None, quiet=True):
    """Narrate the spec onto the cut's own beat grid and master it to spec."""
    A = _audio_mod()
    errs = A.validate(spec)
    if errs:
        raise SystemExit('narration spec: ' + '; '.join(errs))
    work = audio_workdir(spec, work)
    wav = Path(wav) if wav else work / 'mix.wav'
    timings = A.synthesize(spec, work / 'tts', quiet=quiet)
    mix_info, loud = A.mix(spec, timings, wav, quiet=quiet)
    rep = A.report(spec, timings, wav, mix_info, loud)
    (work / 'audio_report.json').write_text(json.dumps(rep, indent=1, ensure_ascii=False) + '\n')
    if rep['overruns']:
        raise SystemExit(f"narration overruns: {rep['overruns']}")
    if not loud['ok']:
        raise SystemExit(f"loudness off spec: {loud}")
    return rep


def streams(path):
    """The `ffmpeg -i` read-out: one entry per stream, for the report."""
    p = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(path)],
                       capture_output=True, text=True)
    out = []
    for line in p.stderr.splitlines():
        s = line.strip()
        if s.startswith('Stream #'):
            out.append(s.split('Stream #')[1].split(':')[0].strip() + ': ' + s.split(': ', 1)[-1])
    dur = None
    for line in p.stderr.splitlines():
        if 'Duration:' in line:
            dur = line.split('Duration:')[1].split(',')[0].strip()
    return {'duration': dur, 'streams': out, 'has_video': any('Video:' in s for s in out),
            'has_audio': any('Audio:' in s for s in out)}


def sheet_from_video(spec, video, out, step=0.4, cols=6, w=240):
    """0.4 s inspection sheet taken from the DELIVERED mp4, not from stills.

    A still-based sheet can differ from the encode; this one samples the real
    file (`fps=1/step`) so what is labelled 12.0 s is the frame at 12.0 s.
    """
    from modules.core import font as _font
    work = Path(out).parent / ('_frames_' + Path(out).stem)
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    # `showinfo` gives the real PTS of every sampled frame: the fps filter picks
    # the nearest source frame, so a label computed from the index alone can sit
    # one frame off the thing it claims to show.
    import math as _m
    fps = float(spec.get('fps', 30))
    every = max(1, int(round(fps * step)))
    r = subprocess.run(['ffmpeg', '-hide_banner', '-y', '-i', str(video),
                        '-vf', f'select=not(mod(n\\,{every})),showinfo',
                        '-fps_mode', 'passthrough',
                        '-q:v', '2', str(work / 'f_%04d.jpg')],
                       capture_output=True, text=True)
    pts = [float(x) for x in re.findall(r'pts_time:([\d.]+)', r.stderr)]
    files = sorted(work.glob('f_*.jpg'))
    if len(pts) != len(files):
        pts = [i * step for i in range(len(files))]
    h = int(round(w * H / W))
    pad, head = 30, 96
    rows = (len(files) + cols - 1) // cols
    S = Image.new('RGB', (cols * w, head + rows * (h + pad)), (14, 16, 20))
    d = ImageDraw.Draw(S)
    d.text((26, 26), f'{spec.get("title", spec["slug"])}  ·  {step}s sheet  ·  '
                     f'{len(files)} frames from {Path(video).name}',
           fill=(255, 255, 255), font=_font(30))
    labels = [(1.3, 'HOOK')]
    for r in spec['regions']:
        labels.append((r['t_on'] + 0.9, r['caption']))
    shots = outro_shots(spec)
    for i, s in enumerate(shots):
        labels.append((float(s['arrive']) + 0.35,
                       'OUTRO' if len(shots) == 1 else 'OUTRO ' + str(s.get('name') or i + 1)))
    for i, f in enumerate(files):
        t = round(pts[i], 2)
        im = Image.open(f).resize((w, h), Image.LANCZOS)
        x, y = (i % cols) * w, head + (i // cols) * (h + pad)
        S.paste(im, (x, y + pad))
        near = min(labels, key=lambda q: abs(q[0] - t))[1]
        d.text((x + 8, y + 8), f'{i + 1}. {near}  {t:.1f}s',
               fill=(236, 240, 246), font=_font(16))
    S.save(out, quality=90)
    shutil.rmtree(work, ignore_errors=True)
    return out


def description(spec):
    """The YouTube description for one episode: credits + trademark notice.

    The deck is made of real company marks, so the upload needs two things the
    licence manifest cannot carry on its own: the map/source credits the factory
    rules ask for, and the statement that every logo is its owner's trademark,
    reproduced to show where that company is headquartered. HQ sources come from
    the spec so the description can be checked line by line against it.
    """
    regions = spec['regions']
    brands = ', '.join(r['caption'].split(' — ')[0] for r in regions)
    src = spec.get('sources') or []
    out = [
        spec.get('title', spec['slug']),
        '',
        f"{len(regions)} brands, {len(regions)} places. Every mark sits on the "
        f"{spec.get('unit_name', 'region')} its company is headquartered in.",
        '',
        'Brands: ' + brands,
        '',
        'Sources (company headquarters):',
    ]
    for s in src:
        out.append(f"- {s['brand']}: {s['hq']} ({s['url']})")
    out += [
        '',
        'Map: NASA Blue Marble Next Generation via NASA GIBS (public domain). '
        'Borders: Natural Earth (public domain).',
        'Logos: each logo is the trademark of its owner and is shown here to '
        'identify the company behind a location; they are not affiliated with or '
        'endorsing this video.',
    ]
    return '\n'.join(out) + '\n'


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('spec')
    ap.add_argument('--sheet')
    ap.add_argument('--stills')
    ap.add_argument('--clip')
    ap.add_argument('--qc')
    ap.add_argument('--description', help='write the YouTube description (credits + '
                                          'trademark notice) for this episode')
    ap.add_argument('--audio', help='narration + bed + SFX mix (mastered wav) for this spec')
    ap.add_argument('--mp4', help='render the clip and mux the mastered narration into it')
    ap.add_argument('--sheet04', help='0.4s inspection sheet taken from the delivered mp4')
    ap.add_argument('--work', help='working dir for tts/video/mix (default /workspace/work_brandmap_audio/<slug>)')
    a = ap.parse_args(argv)
    spec = load(a.spec)
    set_ocean_merc(None) if False else None
    merc = build_mercator()
    set_ocean_merc(merc)
    keys, holds = camera(spec)
    els = elements(spec, keys, holds)
    arep = None
    if a.audio or a.mp4:
        work = audio_workdir(spec, a.work)
        wav = Path(a.audio) if a.audio else work / 'mix.wav'
        arep = build_audio(spec, work=work, wav=wav, quiet=False)
        if a.audio:
            print('audio', wav)
    if a.mp4:
        work = audio_workdir(spec, a.work)
        video = work / 'video.mp4'
        if not video.is_file():
            # a killed render must not leave a file the next run would trust
            part = work / 'video.part.mp4'
            clip(spec, part, merc=merc)
            part.replace(video)
        _audio_mod().N.mux(video, work / 'mix.wav', Path(a.mp4))
        st = streams(a.mp4)
        print('mp4', a.mp4, json.dumps(st, ensure_ascii=False))
        if not (st['has_video'] and st['has_audio']):
            raise SystemExit(f'{a.mp4} is missing a stream: {st}')
        if arep:
            arep['format'] = st
            (audio_workdir(spec, a.work) / 'audio_report.json').write_text(
                json.dumps(arep, indent=1, ensure_ascii=False) + '\n')
    if a.sheet04:
        if not a.mp4:
            raise SystemExit('--sheet04 needs --mp4 (the sheet is taken from the delivered file)')
        sheet_from_video(spec, Path(a.mp4), a.sheet04)
        print('sheet04', a.sheet04)
    if a.stills:
        ts = [float(x) for x in a.stills.split(',')]
        for t in ts:
            im, cam = still(spec, t, merc=merc, keys=keys, holds=holds, els=els)
            p = f'/workspace/downloads/brandmap_still_{t:.2f}.png'
            im.save(p)
            print('still', p, f'cam=({cam.lon:.2f},{cam.lat:.2f},{cam.hd:.2f})')
    if a.sheet:
        times = [float(x) for x in spec.get('sheet_times') or [1.3, 4.0, 9.5, 18.9]]
        sheet(spec, times, a.sheet, merc=merc)
        print('sheet', a.sheet)
    if a.clip:
        clip(spec, a.clip, merc=merc)
        print('clip', a.clip)
    if a.description:
        Path(a.description).write_text(description(spec), encoding='utf-8')
        print('description', a.description)
    q = qc(spec, keys, holds, els)
    print(json.dumps(q, ensure_ascii=False, indent=1))
    if a.qc:
        Path(a.qc).write_text(json.dumps(q, ensure_ascii=False, indent=1) + '\n')
    return 0 if q['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
