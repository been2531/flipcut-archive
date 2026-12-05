#!/usr/bin/env python3
"""Build a BrandMap episode input from the verified Japan coverage dataset.

Camera targets are derived from Natural Earth prefecture polygon seats. They are
framing points only; no company-specific HQ latitude/longitude is authored.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from modules import brandmap as BM  # noqa: E402
from modules.core import H, W  # noqa: E402


def prefecture_camera_hd(rings: list[list[tuple[float, float]]]) -> float:
    """Frame the dominant prefecture polygon while leaving a readable margin."""
    ring = BM.widest_ring(rings)
    x0, y0, x1, y1 = BM.extent([ring])
    seat = BM.unit_seat(ring)
    lat0 = float(seat['lat'])
    cs = abs(math.cos(math.radians(lat0)))
    dx = max(abs(x0 - seat['lon']), abs(x1 - seat['lon'])) * cs
    dy = max(abs(y0 - lat0), abs(y1 - lat0))
    # The camera is centred on the interior label seat, not the bbox midpoint.
    return round(max(dy / 0.36, dx * H / (0.40 * W), 0.12), 3)


def build(data_path: Path, out_path: Path, plan_path: Path | None = None) -> dict:
    data_path = data_path.resolve()
    out_path = out_path.resolve()
    if plan_path:
        plan_path = plan_path.resolve()
    data = json.loads(data_path.read_text(encoding='utf-8'))
    entries = sorted(data['selected'], key=lambda x: int(x['route_order']))
    isos = [x['iso_3166_2'] for x in entries]
    if len(entries) != 41 or len(set(isos)) != 41:
        raise ValueError(f'expected 41 selected entities and 41 unique prefectures; got {len(entries)} / {len(set(isos))}')
    if any(not x.get('spoken_name') for x in entries):
        raise ValueError('every entry needs an editorial spoken_name reading cue')

    regions = []
    for i, x in enumerate(entries):
        # The visual seat comes only from the verified prefecture polygon.
        geom = BM.admin1('Japan', x['iso_3166_2'])
        seat = BM.unit_seat(BM.widest_ring(geom['rings']))
        key = 'jp' + x['iso_3166_2'][-2:]
        t_on = round(2.55 + i * 0.90, 3)
        spoken = x['spoken_name']
        regions.append({
            'key': key,
            'iso': x['iso_3166_2'],
            'name': x['prefecture_en'],
            't_on': t_on,
            'cam': {'lon': round(seat['lon'], 5), 'lat': round(seat['lat'], 5),
                    'hd': prefecture_camera_hd(geom['rings'])},
            'cut': True,
            'cut_lead': 0.0,
            'cut_settle': 0.0,
            # Global-facing wordmarks use the vetted spoken/Latin name, not
            # Japanese-only display text; this remains exact typography, not a
            # fabricated or imitated logo.
            'brand': {'key': key, 'wordmark': spoken, 'voice_name': spoken},
            'caption': f'{spoken} — {x["prefecture_en"]}',
            'display_mode': 'pinned',
            'source_order': int(x['route_order']),
        })

    lines = [{'role': 'hook', 't': 0.28,
              'text': 'Forty-one brands. Forty-one prefectures. One from each selected region.'}]
    lines.extend({'role': 'beat', 't': r['t_on'],
                  'text': f"{r['brand']['voice_name']}, {r['name']}."} for r in regions)
    lines.extend([
        {'role': 'outro', 't': 43.0,
         'text': 'Forty-one mapped brands across Japan.'},
        {'role': 'cta', 't': 46.4,
         'text': 'Which region surprised you most?'},
    ])

    spec = {
        'slug': 'japan_brands_41_national_coverage',
        'title': '41 Brands, 41 Prefectures — Japan',
        'country': 'Japan', 'unit_name': 'prefecture',
        'col': '#EAB308', 'alpha': 0.94, 'outline': 4,
        'logo_w': 230, 'logo_lead': 0.0, 'logo_off': 41.8,
        'wordmark_policy': 'active', 'wordmark_min_px': 112,
        'in_region_wordmarks': True,
        'wordmark_font_size': 112, 'cut_push': 1.10,
        'cta_caption': 'Which region surprised you most?',
        'sfx_pop_lead': 0.12, 'beat_captions': True, 'deck': 'rigid',
        'fps': 30, 'total': 48.0, 'arrive_lead': 0.18, 'hold_beat': 0.62,
        'hook': {
            'lon': 137.2, 'lat': 37.2, 'hd': 16.4,
            'kicker': 'JAPAN', 'title': ['41 BRANDS', '41 PREFECTURES'],
            't0': 0.28, 't1': 2.15, 'hold_to': 1.8,
        },
        'outro': {
            'name': 'JAPAN', 'arrive': 42.3,
            'lon': 138.4, 'lat': 37.2, 'hd': 16.3, 'hd1': 16.0,
            'caption': '41 brands.\n41 prefectures.',
            'caption_t': [43.0, 46.25],
        },
        'narration': {
            'voice': 'M1', 'speed': 1.1,
            'bgm': 'assets/audio/bgm_docu_suspense_loop_01.wav',
            'bed_db': -22.0, 'lift_db': 8.0,
            'target_lufs': -14.5, 'max_tp': -2.0,
            'timeline': 'audio-first', 'hook_t': 0.28,
            'hook_gap': 0.45, 'beat_min': 0.90, 'beat_gap': 0.12,
            'outro_gap': 0.55, 'outro_lead': 1.55,
            'cta_gap': 0.40, 'cta_lead': 1.35, 'tail': 0.70,
            'lines': lines,
        },
        'regions': regions,
        'sheet_times': [1.3] + [r['t_on'] + 0.48 for r in regions[::4]] + [43.5, 46.8],
        'sources': [{
            'brand': r['brand']['voice_name'],
            'hq': x['hq_address'],
            'url': x['official_source_url'],
            'corroborating_url': x.get('corroborating_source_url'),
            'prefecture': x['prefecture_ja'],
            'iso': x['iso_3166_2'],
            'basis': x['hq_basis'],
            'caveats': x.get('caveats'),
            'asset_hint': x.get('asset_hint'),
        } for r, x in zip(regions, entries)],
        'selection_dataset': str(data_path.relative_to(ROOT)) if data_path.is_relative_to(ROOT) else str(data_path),
        'camera_basis': 'Natural Earth prefecture polygon representative seats; framing anchors are not company headquarters coordinates.',
        'timing_status': 'Provisional; re-bake all t_on values from measured narration takes before release.',
        'fill_policy': 'A verified prefecture fills on first arrival and remains filled; only the active brand wordmark is shown during each beat; all wordmarks fade before the final whole-Japan hold.',
    }
    if plan_path:
        plan = json.loads(plan_path.read_text(encoding='utf-8'))
        if len(plan.get('regions') or []) != len(regions):
            raise ValueError('measured audio plan does not contain exactly one time per region')
        for r, p in zip(regions, plan['regions']):
            if r['key'] != p['key']:
                raise ValueError(f"audio plan key mismatch: {r['key']} != {p['key']}")
            r['t_on'] = round(float(p['t_on']), 3)
        spec['hook'].update(plan.get('hook') or {})
        spec['outro']['arrive'] = round(float(plan['outro']['arrive']), 3)
        spec['outro']['caption_t'] = [round(float(plan['outro']['caption_t'][0]), 3),
                                      round(float(plan['outro']['caption_t'][1]), 3)]
        spec['total'] = round(float(plan['total']), 3)
        spec['sheet_times'] = [round(float(spec['hook']['t1']) - 0.45, 3)] + [
            round(float(r['t_on']) + 0.45, 3) for r in regions[::4]] + [
            round(float(spec['outro']['arrive']) + 2.0, 3),
            round(float(spec['total']) - 1.0, 3)]
        spec['logo_off'] = round(float(spec['outro']['arrive']) - 0.35, 3)
        for line, measured in zip(lines, plan['lines']):
            if line['role'] != measured['role'] or line['text'] != measured['text']:
                raise ValueError('audio plan narration lines do not match generated spec')
            line['t'] = round(float(measured['a']), 3)
        spec['timing_status'] = 'Measured from Supertonic 3 M1 takes; see timing_measurement.'
        spec['timing_measurement'] = plan.get('measured')
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return spec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', type=Path, default=ROOT / 'brandmap/spec/japan_brands_41_national_coverage.json')
    ap.add_argument('--out', type=Path, default=ROOT / 'brandmap/spec/japan_brands_41_national_coverage_episode.json')
    ap.add_argument('--audio-plan', type=Path,
                    help='re-bake all narration and visual timing from brandmap/audio.py --plan output')
    args = ap.parse_args()
    spec = build(args.data, args.out, args.audio_plan)
    print(f"wrote {args.out}: {len(spec['regions'])} entities, "
          f"{len({r['iso'] for r in spec['regions']})} prefectures, "
          f"duration {spec['total']:.1f}s ({'measured' if args.audio_plan else 'provisional'})")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
