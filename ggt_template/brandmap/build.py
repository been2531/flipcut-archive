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
import hashlib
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
    base = Path(__file__).resolve().parents[1]      # ggt_template/
    manifest_data = None
    manifest_ref = spec.get('asset_manifest')
    if manifest_ref:
        manifest_path = Path(manifest_ref)
        if not manifest_path.is_absolute():
            manifest_path = base / manifest_path
        if not manifest_path.is_file():
            raise ValueError(f'asset manifest does not exist: {manifest_path}')
        manifest_data = json.loads(manifest_path.read_text(encoding='utf-8'))
        records = manifest_data.get('brands') or []
        by_key = {str(a.get('brand_key')): a for a in records}
        if len(by_key) != len(records):
            raise ValueError('asset manifest has duplicate brand_key records')
        if manifest_data.get('episode') not in (None, spec.get('slug')):
            raise ValueError('asset manifest episode does not match the render spec')
        for r in spec['regions']:
            br = r.setdefault('brand', {})
            key = str(br.get('key') or r.get('key'))
            record = by_key.get(key)
            if record is None:
                raise ValueError(f'{key}: missing asset manifest record')
            raw_file = br.get('file')
            if raw_file:
                required = ('source_page_url', 'file_license', 'attribution', 'trademark_note')
                if record.get('status') != 'rights_reviewed' or any(not record.get(k) for k in required):
                    raise ValueError(f'{key}: image logo lacks a rights-reviewed file manifest')
                if str(record.get('file')) != str(raw_file):
                    raise ValueError(f'{key}: logo path does not match its asset manifest')
                logo_path = (base / raw_file).resolve()
                if not logo_path.is_file():
                    raise ValueError(f'{key}: manifested logo file is missing: {logo_path}')
                expected = record.get('sha256')
                if expected:
                    actual = hashlib.sha256(logo_path.read_bytes()).hexdigest()
                    if actual.lower() != str(expected).lower():
                        raise ValueError(f'{key}: logo checksum differs from the asset manifest')
            else:
                if not br.get('wordmark'):
                    raise ValueError(f'{key}: brand needs a logo file or exact wordmark')
                if not str(record.get('status', '')).startswith('text_fallback_') or record.get('asset_type') != 'text_wordmark':
                    raise ValueError(f'{key}: text fallback is not approved by the asset manifest')
                normalize = lambda v: ' '.join(str(v or '').replace('\n', ' ').split()).casefold()
                if normalize(record.get('wordmark')) != normalize(br.get('wordmark')):
                    raise ValueError(f'{key}: wordmark does not match the asset manifest')
        spec['_asset_manifest_data'] = manifest_data
    for r in spec['regions']:
        br = r.setdefault('brand', {})
        f = br.get('file')
        if f:
            br['file'] = str((base / f).resolve())
        elif not br.get('wordmark'):
            raise ValueError(f"{r.get('key')}: brand needs a logo file or exact wordmark")
        if br.get('wordmark'):
            br['wordmark_font_size'] = int(spec.get('wordmark_font_size', 112))
    return spec


def elements(spec, keys=None, holds=None):
    """Elements for the episode; every mark geo-locked to its own unit.

    `modules.brandmap.seat_region` owns the geometry: the anchor is the pole of
    inaccessibility of the unit's polygon and the size is solved in map degrees
    against the unit's own clearances, with the spec's `logo_w` as the ceiling at
    the beat scale. Nothing is laid out here — the old per-scale offset deck
    (`deck_layouts`/`solve_layout`) is gone, because a screen-space offset is
    exactly what let a mark drift off its prefecture when the camera moved.
    """
    if keys:
        for r in spec['regions']:
            lon, lat, hd, rot = pose_at(r['t_on'] + 0.45, keys, holds or set())
            r['beat_hd'] = float(hd)
    return BM.from_spec(spec)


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
            lead = 0.0 if spec.get('in_region_wordmarks') else float(r.get('cut_lead', 0.62))
            t = round(float(r['t_on']) - lead, 3)
            out.append(dict(t=t, kind='beat',
                            pose=(float(cam['lon']), float(cam['lat']), float(cam['hd']))))
    for s in outro_shots(spec):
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
            out.append(dict(t=round(r['t_on'] + float(r.get('cut_settle', 1.0)), 3),
                            lon=cam['lon'], lat=cam['lat'],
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
                if spec.get('in_region_wordmarks'):
                    if i < len(bounds) - 2:
                        # Hold each ordinary beat on its own prefecture until
                        # the next brand cut; the outgoing wordmark stays local.
                        keys.append((round(t0, 4), lo, la, hd))
                        pre = round(t1 - 0.0001, 4)
                        if pre > t0 + 1e-6:
                            keys.append((pre, lo, la, hd))
                            holds.add(pre)
                        continue
                    # The last active wordmark remains geo-locked through the
                    # national reveal. Hold on its true seat through the spoken
                    # line, then glide to the national frame; never add the usual
                    # cut-push/offset that could clip a small prefecture label.
                    seg = [dict(t=0.0, lon=lo, lat=la, hd=hd)] + seg
                    hold_until = spec.get('final_wordmark_hold_until')
                    if hold_until is not None and t0 < float(hold_until) < t1:
                        seg.append(dict(t=round(float(hold_until) - t0, 3),
                                        lon=lo, lat=la, hd=hd))
                        seg.sort(key=lambda target: float(target['t']))
                # enter 16 % wide and ~2 % off-axis for ordinary map beats
                if not (spec.get('in_region_wordmarks') and i == len(bounds) - 2):
                    push = float(spec.get('cut_push', PUSH))
                    seg = [dict(t=0.02, lon=lo + 0.02 * hd, lat=la + 0.015 * hd,
                                hd=hd * push)] + seg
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

    # One line per beat, in the house caption band (CAP_Y = 1400, over the sea,
    # clear of the belt and of the logos). It opens 0.1 s BEFORE the voice line
    # and holds until the next beat's arrival, so a silent scroll reads
    # "Toyota — Aichi" at exactly the moment the mark pops and the voice names
    # it, and the line never blinks between beats.
    if spec.get('beat_captions', True):
        for i, r in enumerate(spec['regions']):
            t0 = r['t_on'] - 0.10
            nxt = spec['regions'][i + 1]['t_on'] if i + 1 < len(spec['regions']) \
                else outro_shots(spec)[0]['arrive']
            out.append((t0, min(r['t_on'] + 1.58, nxt - 0.06), cap(r['caption'])))
    # End card caption, then the CTA line as its own caption (same band, no
    # extra banner): the closing question is what a silent viewer needs to take
    # the comment prompt with them.
    cta = spec.get('cta_caption')
    cta_t = None
    if cta:
        for ln in (spec.get('narration') or {}).get('lines') or []:
            if ln.get('role') == 'cta':
                cta_t = float(ln['t'])
    for o in outro_shots(spec):
        if o.get('caption'):
            t0, t1 = o.get('caption_t') or [o['arrive'] + 0.3, spec['total']]
            if cta_t is not None:
                t1 = min(t1, cta_t - 0.10)
            out.append((t0, t1, cap(o['caption'])))
    if cta and cta_t is not None:
        out.append((cta_t - 0.10, float(spec['total']), cap(cta)))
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
        draw_active_callout(fr, cam, els, t, spec)
        draw_text(fr, title_sprites(spec), t, spec)
    return fr.convert('RGB'), cam


def draw_active_callout(fr, cam, els, t, spec):
    """Render one active small-region wordmark, connected to its true polygon seat."""
    if spec.get('wordmark_policy') != 'active' or not els:
        return
    regions = els[0].get('regions') or []
    lead = float(spec.get('logo_lead', 0.0))
    r = BM.active_region(regions, t, lead)
    if not r or r.get('display_mode') != 'callout':
        return
    off = spec.get('logo_off')
    if off is not None and t >= float(off) + 0.35:
        return
    alpha = 1.0 if off is None or t <= float(off) else \
        max(0.0, 1.0 - (float(t) - float(off)) / 0.35)
    if alpha <= 0:
        return
    br = r.get('brand') or {}
    label = br.get('wordmark')
    if not label:
        return
    ax, ay = cam(*r['anchor'])
    x0, x1, y0, y1 = 70, W - 70, 870, 1060
    d = ImageDraw.Draw(fr)
    join_x = min(x1 - 24, max(x0 + 24, ax))
    join_y = y0 if ay < y0 else y1
    d.line([(ax, ay), (join_x, join_y)], fill=(255, 255, 255, int(230 * alpha)),
           width=5)
    rr = 10
    d.ellipse((ax - rr, ay - rr, ax + rr, ay + rr),
              fill=(234, 179, 8, int(255 * alpha)),
              outline=(255, 255, 255, int(255 * alpha)), width=3)
    d.rounded_rectangle((x0, y0, x1, y1), radius=28,
                        fill=(8, 12, 18, int(230 * alpha)),
                        outline=(234, 179, 8, int(245 * alpha)), width=4)
    spr = BM.wordmark_sprite(label, width=x1 - x0 - 72,
                             font_size=int(br.get('wordmark_font_size', 112)),
                             max_height=y1 - y0 - 48)
    paste(fr, spr, W / 2, (y0 + y1) / 2, al=alpha)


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
def _poly_hit(pts, x, y):
    """Ray cast in screen space (same even-odd rule as modules.brandmap.inside)."""
    hit = False
    n = len(pts)
    j = n - 1
    for i in range(n):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            hit = not hit
        j = i
    return hit


def _ink_outside_fraction(region, mark, cam):
    """Alpha-weighted share of the rendered mark ink outside its ISO polygon."""
    hd = float(cam.hd)
    if hd <= 0:
        return 1.0
    w = float(region.get('geo_w') or 0.0) * H / hd
    sprite = BM._sprite(region, w * float(region.get('spr_scale') or 1.0))
    ink_box = sprite.info.get('ink') or (0, 0, sprite.width, sprite.height)
    ix0, iy0, ix1, iy1 = map(int, ink_box)
    alpha = np.asarray(sprite.getchannel('A'), dtype=np.uint8)[iy0:iy1, ix0:ix1]
    total = int(alpha.sum())
    if total <= 0:
        return 1.0
    # Match modules.core.paste()'s integer top-left placement exactly.
    left = int(float(mark['x']) - sprite.width / 2) + ix0
    top = int(float(mark['y']) - sprite.height / 2) + iy0
    mask = Image.new('L', (alpha.shape[1], alpha.shape[0]), 0)
    draw = ImageDraw.Draw(mask)
    for ring in region['rings']:
        pts = [(cam(lon, lat)[0] - left, cam(lon, lat)[1] - top)
               for lon, lat in ring]
        if len(pts) >= 3:
            draw.polygon(pts, fill=255)
    inside = np.asarray(mask) > 0
    return float(alpha[~inside].sum()) / total


def qc(spec, keys, holds, els, step=0.25):
    """Geo-lock QC: pin, scale, containment, overlap — no layout heuristics.

    The old check accepted a mark as long as it stayed within 0.16 H of its
    hometown, which is exactly how Toyota/Nissan/Suzuki could be reported "ok"
    while sitting over Saitama or in Sagami Bay. A geo-locked mark has three
    testable properties and this checks all of them on the planned camera:

      PIN     ink centre == camera(seat), within 1.5 px, on every sample
      SCALE   ink width · hd / H == the region's geo_w, within 3 %
      INSIDE  all four corners of the ink inside the unit's own polygon
              (checked at every beat settle, mid-glide, and the outro)

    plus no two marks overlap and no mark runs into the caption band.
    """
    regions = els[0]['regions']
    cap = captions(spec)
    lead = float(spec.get('logo_lead', 0.0))
    policy = spec.get('wordmark_policy', 'cumulative')
    logo_off = spec.get('logo_off')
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
        d = BM.deck(regions, cam, float(t), lead, policy=policy, t_off=logo_off)
        live = [q for q in d if q['edge'] >= 0.999]
        if policy == 'active':
            active = BM.active_region(regions, float(t), lead)
            want = [active['key']] if active and active.get('display_mode') != 'callout' \
                and (logo_off is None or float(t) < float(logo_off) + 0.35) else []
        else:
            want = [r['key'] for r in regions
                    if r['t_on'] + lead <= t and r.get('display_mode') != 'callout']
        if len(d) != len(want):
            bad.append((round(float(t), 2), 'MISSING', ','.join(want) + ' vs ' + ','.join(x['key'] for x in d), None))
        by = {r['key']: r for r in regions}
        for q in d:
            r = by[q['key']]
            ax, ay = cam(*r['anchor'])
            sx, sy = q['seat']
            drift = math.hypot(sx - ax, sy - ay)
            if drift > 1.5:
                bad.append((round(float(t), 2), 'PIN', q['key'], round(drift, 2)))
            wmap = q['ink'][2] - q['ink'][0]
            geo = wmap * hd / H
            if r.get('geo_w') and abs(geo - r['geo_w']) > max(0.02 * r['geo_w'], 2.0 * hd / H):
                bad.append((round(float(t), 2), 'SCALE', q['key'], round(geo, 4)))
        for i, q1 in enumerate(live):
            b1 = q1['ink']
            if b1[3] > SAFE_BOTTOM:
                bad.append((round(float(t), 2), 'UI', q1['key'], [round(v) for v in b1]))
            for q2 in live[i + 1:]:
                b2 = q2['ink']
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

    # Containment: the anchor is inside its own polygon and no more than the
    # configured share of actual alpha ink may cross its boundary.
    checks = []
    own_samples = {}
    for i, r in enumerate(regions):
        if policy == 'active':
            beat_end = regions[i + 1]['t_on'] if i + 1 < len(regions) \
                else float(outro_shots(spec)[0]['arrive'])
            gap = max(0.05, beat_end - r['t_on'])
            own_samples[r['key']] = r['t_on'] + min(0.30, gap * 0.40)
            checks += [r['t_on'] + min(0.30, gap * 0.40),
                       r['t_on'] + min(0.55, gap * 0.70)]
        else:
            own_samples[r['key']] = r['t_on'] + 0.9
            checks += [r['t_on'] + 0.9, r['t_on'] + 1.7]
    for s in outro_shots(spec):
        base = float(s['arrive'])
        checks += [base + 0.9, base + 2.0, min(spec['total'] - 0.15, base + 4.2)]
    checks = sorted({round(t, 3) for t in checks if 0.0 < t < spec['total']})
    sizes = {}
    heights = {}
    overhangs = {}
    max_overhang_pct = float(spec.get('wordmark_max_overhang_pct') or 0.0)
    for t in checks:
        lon, lat, hd, rot = pose_at(t, keys, holds)
        cam = Cam(lon, lat, hd, rot)
        d = {q['key']: q for q in BM.deck(regions, cam, t, lead,
                                            policy=policy, t_off=logo_off)}
        for r in regions:
            q = d.get(r['key'])
            if q is None:
                continue
            if not BM.inside(r['rings'], *r['anchor']):
                bad.append((round(t, 2), 'ANCHOR_OUTSIDE_UNIT', r['key'], None))
            outside_pct = 100.0 * _ink_outside_fraction(r, q, cam)
            overhangs[r['key']] = max(overhangs.get(r['key'], 0.0), round(outside_pct, 2))
            if outside_pct > max_overhang_pct + 0.05:
                bad.append((round(t, 2), 'WORDMARK_OVERHANG', r['key'], round(outside_pct, 2)))
    for r in regions:
        if r.get('display_mode') == 'callout':
            if not BM.inside(r['rings'], *r['anchor']):
                bad.append((round(r['t_on'], 2), 'CALLOUT_ANCHOR_OUTSIDE', r['key'], None))
            continue
        t = own_samples[r['key']]
        lon, lat, hd, rot = pose_at(t, keys, holds)
        cam = Cam(lon, lat, hd, rot)
        q = {x['key']: x for x in BM.deck(regions, cam, t, lead,
                                           policy=policy, t_off=logo_off)}.get(r['key'])
        if q is None:
            bad.append((round(t, 2), 'OWN_MARK_MISSING', r['key'], None))
            continue
        sizes[r['key']] = round(q['ink'][2] - q['ink'][0], 1)
        heights[r['key']] = round(q['ink'][3] - q['ink'][1], 1)
        min_wordmark_px = float(spec.get('wordmark_readability_min_px') or 0.0)
        if policy == 'active' and min_wordmark_px and sizes[r['key']] < min_wordmark_px:
            bad.append((round(t, 2), 'WORDMARK_TOO_SMALL', r['key'], sizes[r['key']]))
        min_wordmark_height_px = float(spec.get('wordmark_readability_min_height_px') or 0.0)
        if policy == 'active' and min_wordmark_height_px and heights[r['key']] < min_wordmark_height_px:
            bad.append((round(t, 2), 'WORDMARK_TOO_SHORT', r['key'], heights[r['key']]))
        if q['edge'] < 0.999:
            bad.append((round(r['t_on'], 2), 'OWN_MARK_OFFFRAME', r['key'], round(q['edge'], 2)))
    # every earlier mark whose seat is inside the frame must be drawn on every
    # later beat: the accumulation is the format, so a mark may leave only with
    # its land, never by a rule of the deck.
    if policy != 'active':
        for r in regions[1:]:
            t = r['t_on'] + 0.9
            lon, lat, hd, rot = pose_at(t, keys, holds)
            cam = Cam(lon, lat, hd, rot)
            have = {q['key'] for q in BM.deck(regions, cam, t, lead)}
            for q0 in regions:
                if q0['t_on'] + lead > t or q0.get('display_mode') == 'callout':
                    continue
                ax, ay = cam(*q0['anchor'])
                if 20 <= ax <= W - 20 and 20 <= ay <= H - 20 and q0['key'] not in have:
                    bad.append((round(t, 2), 'MARK_LOST', q0['key'], None))
    return dict(ok=not bad, findings=bad[:40],
                motion_share=round(moved / max(1, len(samples) - 1), 3),
                logo_px=sizes, logo_height_px=heights,
                logo_overhang_pct=overhangs, frames=len(samples))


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
    """Credits and per-entity location evidence for this BrandMap episode."""
    regions = spec['regions']
    brands = ', '.join(r['caption'].split(' — ')[0] for r in regions)
    src = spec.get('sources') or []
    unit_name = spec.get('unit_name', 'region')
    unit_plural = {'prefecture': 'prefectures', 'state': 'states'}.get(
        unit_name, unit_name + 's')
    out = [
        spec.get('title', spec['slug']),
        '',
        f"{len(regions)} entries across {len({r['iso'] for r in regions})} distinct "
        f"{unit_plural}. Locations use the official "
        'company-location/head-office evidence in each source record; screen framing anchors '
        'come from prefecture geometry and are not company-address coordinates.',
        '',
        'Brands: ' + brands,
        '',
        'Official location sources and basis:',
    ]
    for s in src:
        out.append(f"- {s['brand']} — {s['prefecture']} ({s['iso']}): {s['hq']} "
                   f"— Basis: {s.get('basis', 'official company location')} ({s['url']})")
        if s.get('caveats'):
            out.append(f"  Note: {s['caveats']}")
    out += [
        '',
        'Map: NASA Blue Marble Next Generation via NASA GIBS (public domain). '
        'Borders: Natural Earth (public domain).',
        'Brand names are shown as exact text wordmarks unless a separately cleared '
        'logo asset is supplied. This editorial location mapping is not affiliated '
        'with or endorsed by the named companies.',
    ]
    manifest = spec.get('_asset_manifest_data') or {}
    image_assets = [a for a in manifest.get('brands') or []
                    if a.get('status') == 'rights_reviewed' and a.get('file')]
    if image_assets:
        out += ['', 'Logo asset credits:']
        for a in image_assets:
            out.append(f"- {a['brand_name']} — {a['file_license']}; {a['attribution']} "
                       f"({a['source_page_url']})")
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
        _audio_mod().N.mux(video, wav, Path(a.mp4))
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
