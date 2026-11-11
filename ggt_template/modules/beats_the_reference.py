"""Per-beat side-by-side strip against real high-performing refs (not harvest proofs)."""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw

from .core import ROOT, W, H, text_sprite, paste, WHITE

DEFAULT_SHOT_REFS = {
    'hook': 'QA/refs/ggt_6yqQ_corridor_t5.jpg',
    'corridor': 'QA/refs/ggt_spain_hook_f3DnZlduEoE.jpg',
    'cut': 'QA/refs/ggt_6yqQ_corridor_t5.jpg',
    'detour': 'QA/refs/ggt_brazil_cape_t25.jpg',
    'close': 'QA/refs/ggt_brazil_cape_t25.jpg',
    'stamp': 'QA/refs/ggt_6yqQ_corridor_t5.jpg',
    'caption': 'QA/refs/ggt_spain_hook_f3DnZlduEoE.jpg',
}


def _resolve_ref(story, shot_type):
    refs = ((story.get('reference') or {}).get('shot_type_refs')) or {}
    rel = refs.get(shot_type) or DEFAULT_SHOT_REFS.get(shot_type)
    if not rel:
        return None
    p = Path(rel)
    if not p.is_file():
        p = ROOT / rel
    if not p.is_file():
        p = Path('/workspace/next6/eng_test') / rel
    return p if p.is_file() else None


def _checklist(beat, plan):
    """Chrome the matched ref genre expects — plan/element evidence, not SSIM vs Esri."""
    st = str(beat.get('shot_type') or '')
    t0, t1 = float(beat.get('t0') or 0), float(beat.get('t1') or 0)
    els = [e for e in (plan.get('elements') or [])
           if float(e.get('a') or 0) < t1 and float(e.get('b') or 999) > t0]
    kinds = {e.get('kind') for e in els}
    items = []
    blob = ' '.join(str(beat.get(k) or '') for k in ('narration', 'caption', 'line')).lower()
    if any(c in blob for c in ('yemen', 'egypt', 'saudi')):
        items.append(('country_fill',
                      bool(kinds & {'factory_flagfill', 'factory_countryfill'})))
        items.append(('country_label', 'factory_maplabel' in kinds))
    if st in ('hook', 'corridor', 'cut', 'detour', 'close'):
        items.append(('network', 'factory_network' in kinds or any(
            e.get('kind') == 'factory_network' for e in plan.get('elements') or [])))
    if st == 'cut' or 'cut' in blob:
        items.append(('cut_chrome', bool(kinds & {'factory_stamp', 'factory_explosion'})
                      or any((e.get('cut') or {}).get('t') is not None
                             for e in plan.get('elements') or [])))
    if any(tok in blob for tok in ('90%', '25%', 'ninety', 'twenty-five', 'twenty five')):
        items.append(('stat_card', bool(kinds & {'factory_statpills', 'factory_countup'})))
    if 'aae-1' in blob or 'seacom' in blob or 'three systems' in blob:
        items.append(('system_type', 'factory_inset' in kinds or 'factory_maplabel' in kinds))
    return items


def write_beats_the_reference(story, plan, frames, out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    beats = list(story.get('beats') or plan.get('beats') or [])
    rows = []
    findings = []
    pair_h = 360
    tiles = []
    for b in beats:
        st = b.get('shot_type') or ''
        mid = round((float(b['t0']) + float(b['t1'])) / 2.0, 2)
        ours = frames.get(mid)
        ref_path = _resolve_ref(story, st)
        checks = _checklist(b, plan)
        failed = [name for name, ok in checks if not ok]
        if failed:
            findings.append(f"{b.get('id')} [{st}] missing {failed}")
        if ours is None:
            findings.append(f"{b.get('id')} no mid-beat frame at {mid}s")
        ours_im = ours.convert('RGB') if ours is not None else Image.new('RGB', (W, H), (20, 20, 24))
        if ref_path is not None:
            ref_im = Image.open(ref_path).convert('RGB')
        else:
            ref_im = Image.new('RGB', (W, H), (12, 12, 16))
            findings.append(f"{b.get('id')} [{st}] missing ref frame")
        def _fit(im):
            r = pair_h / im.height
            return im.resize((max(1, int(im.width * r)), pair_h), Image.BILINEAR)
        a, c = _fit(ours_im), _fit(ref_im)
        gap = 8
        tile = Image.new('RGBA', (a.width + c.width + gap, pair_h + 36), (16, 16, 20, 255))
        tile.paste(a.convert('RGBA'), (0, 36))
        tile.paste(c.convert('RGBA'), (a.width + gap, 36))
        d = ImageDraw.Draw(tile)
        label = f"{b.get('id')}  {st}  t={mid:.2f}s  ours | ref"
        if failed:
            label += '  FAIL ' + ','.join(failed)
        spr = text_sprite(label[:72], size=18, col=WHITE, stroke=2)
        paste(tile, spr, tile.width / 2, 16, 1, 1)
        tiles.append(tile.convert('RGB'))
        rows.append({
            'id': b.get('id'), 'shot_type': st, 't': mid,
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
