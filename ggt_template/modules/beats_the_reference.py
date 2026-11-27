"""Per-beat side-by-side strip against real high-performing refs (not harvest proofs)."""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw

from .core import ROOT, W, H, text_sprite, paste, WHITE

# Matched high-performing refs per REFERENCE_COVERAGE section E — not harvest proofs.
DEFAULT_MATCHED_REFS = {
    'hook': 'QA/refs/ggt_6yqQ_corridor_t5.jpg',
    'country': 'QA/refs/ggt_spain_hook_f3DnZlduEoE.jpg',
    'cut': 'QA/refs/ref4_stamp_t40.3.jpg',
    'number': 'QA/refs/ref3_year_t8.jpg',
    'detour': 'QA/refs/ggt_brazil_cape_t25.jpg',
    'close': 'QA/refs/ref4_dive_t8.50.jpg',
    'corridor': 'QA/refs/ggt_6yqQ_corridor_t5.jpg',
    'stamp': 'QA/refs/ref4_stamp_t40.3.jpg',
    'caption': 'QA/refs/ggt_6yqQ_corridor_t5.jpg',
}
DEFAULT_SHOT_REFS = DEFAULT_MATCHED_REFS  # back-compat alias



def _single_ref_frame(im):
    """If the ref is a contact/filmstrip, crop one portrait tile (last full cell)."""
    if im is None:
        return im
    w, h = im.size
    if w > h * 2.2:
        tile_w = max(8, int(round(h * 1080 / 1920.0)))
        n = max(1, w // tile_w)
        x0 = (n - 1) * tile_w
        return im.crop((x0, 0, min(w, x0 + tile_w), h))
    if h > w * 2.2:
        tile_h = max(8, int(round(w * 1920 / 1080.0)))
        n = max(1, h // tile_h)
        y0 = (n - 1) * tile_h
        return im.crop((0, y0, w, min(h, y0 + tile_h)))
    return im


def _plate_style(beat):
    """The plate look a beat draws, when it draws one (`sand`/`blueprint`/…)."""
    for m in beat.get('modules') or []:
        if m.get('engine') in ('plate', 'plate_style') and m.get('style'):
            return str(m['style'])
    return None


def _genre(beat):
    """Story-move key from REFERENCE_COVERAGE, not the raw shot_type string."""
    style = _plate_style(beat)
    if style:
        # A plate episode's matched ref is the plate look it draws, so the genre
        # is the look (`plate_sand`) and `reference.shot_type_refs` of the
        # episode names a real frame of that look.
        return 'plate_' + style
    blob = ' '.join(str(beat.get(k) or '') for k in ('narration', 'caption', 'line', 'id')).lower()
    mods = beat.get('modules') or []
    has_cu = any((m.get('engine') == 'countup' or m.get('action') == 'countup') for m in mods)
    if any(c in blob for c in ('yemen', 'egypt', 'saudi')):
        return 'country'
    if beat.get('shot_type') == 'hook' or beat.get('role') == 'hook':
        return 'hook'
    if has_cu or any(tok in blob for tok in ('90%', '25%', 'ninety', 'twenty-five', 'twenty five')):
        return 'number'
    if beat.get('shot_type') == 'cut' or 'cut' in blob:
        return 'cut'
    if beat.get('shot_type') == 'detour':
        return 'detour'
    if beat.get('shot_type') == 'close' or beat.get('role') == 'close':
        return 'close'
    return beat.get('shot_type') or 'corridor'


def _resolve_ref(story, shot_type, beat=None):
    genre = _genre(beat) if beat is not None else shot_type
    refs = ((story.get('reference') or {}).get('shot_type_refs')) or {}
    rel = refs.get(genre) or DEFAULT_MATCHED_REFS.get(genre) or refs.get(shot_type)
    if not rel:
        return None, genre
    p = Path(rel)
    if not p.is_file():
        p = ROOT / rel
    if not p.is_file():
        p = Path('/workspace/next6/eng_test') / rel
    if not p.is_file() and 'research1021' not in rel:
        p = Path('/workspace/next6/eng_test/research1021') / Path(rel).name
    return (p if p.is_file() else None), genre


def _checklist(beat, plan):
    """Chrome the matched ref genre expects — plan/element evidence, not SSIM vs Esri."""
    st = str(beat.get('shot_type') or '')
    t0, t1 = float(beat.get('t0') or 0), float(beat.get('t1') or 0)
    els = [e for e in (plan.get('elements') or [])
           if float(e.get('a') or 0) < t1 and float(e.get('b') or 999) > t0]
    kinds = {e.get('kind') for e in els}
    items = []
    blob = ' '.join(str(beat.get(k) or '') for k in ('narration', 'caption', 'line')).lower()
    style = _plate_style(beat)
    if style:
        # The chrome a plate beat's matched ref shows: the look itself, and a
        # device drawn on it so the plate is not an empty background. The
        # network-family items below belong to corridor episodes and would fail
        # every plate beat for missing a graph this episode never draws.
        plate_ok = any(e.get('kind') == 'factory_plate'
                       and str(e.get('style') or '') == style for e in els)
        device_ok = any(e.get('kind') != 'factory_plate' for e in els)
        items.append(('plate_look', plate_ok))
        items.append(('beat_device', device_ok))
    if not style and any(c in blob for c in ('yemen', 'egypt', 'saudi')):
        items.append(('country_fill',
                      bool(kinds & {'factory_flagfill', 'factory_countryfill'})))
        items.append(('country_label', 'factory_maplabel' in kinds))
    if not style and st in ('hook', 'corridor', 'cut', 'detour', 'close'):
        items.append(('network', 'factory_network' in kinds or any(
            e.get('kind') == 'factory_network' for e in plan.get('elements') or [])))
    if not style and (st == 'cut' or 'cut' in blob):
        items.append(('cut_chrome', bool(kinds & {'factory_stamp', 'factory_explosion'})
                      or any((e.get('cut') or {}).get('t') is not None
                             for e in plan.get('elements') or [])))
    if any(tok in blob for tok in ('90%', '25%', 'ninety', 'twenty-five', 'twenty five')):
        items.append(('stat_card', bool(kinds & {'factory_statpills', 'factory_countup'})))
    if 'aae-1' in blob or 'seacom' in blob or 'three systems' in blob:
        items.append(('system_type', 'factory_inset' in kinds or 'factory_maplabel' in kinds))
    extra = (plan or {}).get('_chrome_checklist') or {}
    row = extra.get(str(beat.get('id') or ''))
    if row:
        for c in row.get('checks') or []:
            items.append((c['name'], bool(c['ok'])))
    return items


def write_beats_the_reference(story, plan, frames, out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    beats = list(story.get('beats') or plan.get('beats') or [])
    try:
        from .frame_qc import run_frame_qc
        qc = run_frame_qc(plan, story, mp4=None, frames=None)
        plan = dict(plan)
        plan['_chrome_checklist'] = {r['id']: r for r in (qc.get('checklist') or [])}
    except Exception:
        pass
    rows = []
    findings = []
    pair_w = 360
    tiles = []
    for b in beats:
        st = b.get('shot_type') or ''
        mid = round((float(b['t0']) + float(b['t1'])) / 2.0, 2)
        ours = frames.get(mid)
        ref_path, genre = _resolve_ref(story, st, beat=b)
        checks = _checklist(b, plan)
        failed = [name for name, ok in checks if not ok]
        if failed:
            findings.append(f"{b.get('id')} [{genre}] missing {failed}")
        if ours is None:
            findings.append(f"{b.get('id')} no mid-beat frame at {mid}s")
        ours_im = ours.convert('RGB') if ours is not None else Image.new('RGB', (W, H), (20, 20, 24))
        if ref_path is not None:
            ref_im = _single_ref_frame(Image.open(ref_path).convert('RGB'))
        else:
            ref_im = Image.new('RGB', (W, H), (12, 12, 16))
            findings.append(f"{b.get('id')} [{genre}] missing ref frame")
        def _fit(im, min_w=360):
            r = min_w / float(im.width)
            w = max(min_w, int(round(im.width * r)))
            h = max(1, int(round(im.height * r)))
            return im.resize((w, h), Image.BILINEAR)
        a, c = _fit(ours_im), _fit(ref_im)
        gap = 12
        tile_h = max(a.height, c.height)
        tile = Image.new('RGBA', (a.width + c.width + gap, tile_h + 40), (16, 16, 20, 255))
        tile.paste(a.convert('RGBA'), (0, 40))
        tile.paste(c.convert('RGBA'), (a.width + gap, 40))
        label = f"{b.get('id')}  {genre}  t={mid:.2f}s  ours | ref {Path(ref_path).name if ref_path else '?'}"
        if failed:
            label += '  FAIL ' + ','.join(failed)
        spr = text_sprite(label[:88], size=18, col=WHITE, stroke=2)
        paste(tile, spr, tile.width / 2, 18, 1, 1)
        tiles.append(tile.convert('RGB'))
        rows.append({
            'id': b.get('id'), 'shot_type': st, 'genre': genre, 't': mid,
            'ref': str(ref_path) if ref_path else None,
            'checks': [{'name': n, 'ok': ok} for n, ok in checks],
            'ok': not failed,
        })
    if tiles:
        w = max(t.width for t in tiles)
        h = sum(t.height for t in tiles) + 8 * (len(tiles) - 1)
        strip = Image.new('RGB', (w, h), (10, 10, 14))
        y = 0
        for t in tiles:
            strip.paste(t, (0, y))
            y += t.height + 8
        strip_path = out_dir / 'beats_the_reference.jpg'
        strip.save(strip_path, quality=90)
    else:
        strip_path = None
    report = {
        'ok': not findings,
        'findings': findings,
        'rows': rows,
        'strip': str(strip_path) if strip_path else None,
        'note': 'ok' if not findings else '; '.join(findings[:6]),
    }
    (out_dir / 'beats_the_reference.json').write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    return report
