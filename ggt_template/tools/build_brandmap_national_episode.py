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
import textwrap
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


def visual_wordmark(name: str, width: int = 11) -> str:
    """Wrap long exact brand names without abbreviating or changing word order."""
    name = ' '.join(str(name).split())
    if len(name) <= width:
        return name
    return '\n'.join(textwrap.wrap(name, width=width, break_long_words=False,
                                   break_on_hyphens=False))


def wordmark_camera_hd(geom: dict, wordmark: str, fit_hd: float,
                       target_px: int = 470, min_px: int = 365) -> float:
    """Zoom to a readable label, with its full ink rectangle still polygon-fit."""
    r = {'rings': geom['rings'],
         'brand': {'wordmark': wordmark, 'wordmark_font_size': 112}}
    BM.seat_region(r, hd_ref=10.2, base_px=target_px, margin=0.82)
    geo_w = float(r.get('geo_w') or 0.0)
    if geo_w <= 0:
        return fit_hd
    readability_hd = geo_w * H / float(min_px)
    # Smaller `hd` is a closer view. Never move the anchor or extend the wordmark
    # beyond the actual ISO prefecture polygon to achieve this zoom.
    return round(max(0.12, min(float(fit_hd), readability_hd)), 3)


def build(data_path: Path, out_path: Path, plan_path: Path | None = None,
          asset_manifest_path: Path | None = None) -> dict:
    data_path = data_path.resolve()
    out_path = out_path.resolve()
    if plan_path:
        plan_path = plan_path.resolve()
    if asset_manifest_path is None:
        asset_manifest_path = ROOT / 'brandmap/assets/logos/manifest.json'
    asset_manifest_path = asset_manifest_path.resolve()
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
        wordmark = visual_wordmark(spoken)
        fit_hd = prefecture_camera_hd(geom['rings'])
        regions.append({
            'key': key,
            'iso': x['iso_3166_2'],
            'name': x['prefecture_en'],
            't_on': t_on,
            'cam': {'lon': round(seat['lon'], 5), 'lat': round(seat['lat'], 5),
                    'hd': wordmark_camera_hd(geom, wordmark, fit_hd)},
            'cut': True,
            'cut_lead': 0.0,
            'cut_settle': 0.0,
            # Global-facing wordmarks use the vetted spoken/Latin name, not
            # Japanese-only display text; this remains exact typography, not a
            # fabricated or imitated logo.
            'brand': {'key': key, 'wordmark': wordmark, 'voice_name': spoken},
            'caption': f'{spoken} — {x["prefecture_en"]}',
            'display_mode': 'pinned',
            'source_order': int(x['route_order']),
        })

    lines = [{'role': 'hook', 't': 0.28,
              'text': 'Forty-one brands. Across Japan.'}]
    lines.extend({'role': 'beat', 't': r['t_on'],
                  'text': f"{r['brand']['voice_name']}."} for r in regions)
    lines.extend([
        {'role': 'outro', 't': 43.0,
         'text': 'Forty-one prefectures. One brand in each.'},
        {'role': 'cta', 't': 46.4,
         'text': 'Which region surprised you most?'},
    ])

    spec = {
        'slug': 'japan_brands_41_national_coverage',
        'title': '41 Brands, 41 Prefectures — Japan',
        'country': 'Japan', 'unit_name': 'prefecture',
        'col': '#EAB308', 'alpha': 0.94, 'outline': 4,
        'logo_w': 470, 'logo_lead': 0.0, 'logo_off': 48.35,
        'wordmark_policy': 'active', 'wordmark_min_px': 360,
        'wordmark_readability_min_px': 360,
        'wordmark_readability_min_height_px': 60,
        'wordmark_max_overhang_pct': 5.0,
        'wordmark_target_px': 470,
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
            'hook_gap': 0.18, 'beat_min': 0.90, 'beat_gap': 0.10,
            'outro_gap': 0.20, 'outro_lead': 2.50,
            'cta_gap': 0.15, 'cta_lead': 1.10, 'tail': 0.35,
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
        'asset_manifest': str(asset_manifest_path.relative_to(ROOT)) if asset_manifest_path.is_relative_to(ROOT) else str(asset_manifest_path),
        'camera_basis': 'Natural Earth prefecture polygon representative seats; framing anchors are not company headquarters coordinates.',
        'timing_status': 'Provisional 48-second redesign; re-bake all t_on values from measured brand-name-only narration takes before release.',
        'fill_policy': ('A verified prefecture fills on first arrival and remains filled; only the active brand wordmark is shown during each beat. '
                        'The final wordmark remains geo-locked to its true prefecture through the national pullback and final hold, '
                        'shrinking with the map rather than moving to a false screen-space position.'),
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
        # Keep the final active wordmark fully visible through the last encoded
        # frame; the normal 0.35s fade would otherwise start before the hold ends.
        spec['logo_off'] = round(float(spec['total']) + 0.35, 3)
        final_beat = [x for x in plan['lines'] if x.get('role') == 'beat'][-1]
        spec['final_wordmark_hold_until'] = round(float(final_beat['b']) + 0.15, 3)
        for line, measured in zip(lines, plan['lines']):
            if line['role'] != measured['role'] or line['text'] != measured['text']:
                raise ValueError('audio plan narration lines do not match generated spec')
            line['t'] = round(float(measured['a']), 3)
        spec['timing_status'] = 'Measured from Supertonic 3 M1 takes; see timing_measurement.'
        spec['timing_measurement'] = plan.get('measured')
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    candidate_path = ROOT / 'brandmap/spec/japan_brands_41_logo_candidates.json'
    candidate_rows = json.loads(candidate_path.read_text(encoding='utf-8')).get('results', []) \
        if candidate_path.is_file() else []
    candidate_by_name = {str(c.get('brand', '')).casefold(): c for c in candidate_rows}
    asset_manifest = {
        'schema_version': 1,
        'episode': spec['slug'],
        'research_record': 'brandmap/spec/japan_brandmap_asset_research.md',
        'candidate_registry': str(candidate_path.relative_to(ROOT)),
        'policy': ('Use an image logo only after exact identity, provenance, file-level license, '
                   'attribution obligations, quality, and trademark/brand-guideline notes are recorded. '
                   'Otherwise render the exact name as neutral typography; that is not a logo image '
                   'and does not itself clear trademark use.'),
        'reviewed_source_repositories': [
            {'name': 'Simple Icons', 'url': 'https://github.com/simple-icons/simple-icons',
             'repository_license': 'CC0; individual included icons still need file-level license and trademark review'},
            {'name': 'detain/svg-logos', 'url': 'https://github.com/detain/svg-logos',
             'repository_license': 'MIT; does not blanket-license embedded third-party marks'},
            {'name': 'theSVG', 'url': 'https://github.com/glincker/thesvg',
             'repository_license': 'MIT tooling; brand assets retain their respective owners’ rights'},
            {'name': 'Wikimedia Commons licensing', 'url': 'https://commons.wikimedia.org/wiki/Commons:Licensing',
             'repository_license': 'Check each file page; copyright status does not resolve trademark restrictions'},
        ],
        'brands': [{
            'brand_key': r['key'],
            'brand_name': r['brand']['voice_name'],
            'asset_type': 'text_wordmark',
            'status': ('text_fallback_rights_unresolved' if c.get('asset_url')
                       else 'text_fallback_no_asset_verified'),
            'wordmark': r['brand']['wordmark'],
            'name_source_field': 'spoken_name',
            'name_source_url': x['official_source_url'],
            'asset_discovery_status': c.get('status', 'not_searched'),
            'candidate_asset_url': c.get('asset_url') or None,
            'candidate_source_page_url': c.get('official_page') or None,
            'candidate_format': c.get('format') or None,
            'candidate_confidence': c.get('confidence'),
            'candidate_variant': c.get('variant') or None,
            'candidate_notes': c.get('notes') or None,
            'file': None,
            'source_page_url': None,
            'file_license': None,
            'attribution': None,
            'reason': ('An official-hosted candidate was found, but no file-specific reuse permission or rights clearance was established; '
                       'the exact Latin-script name is therefore set in neutral type.' if c.get('asset_url') else
                       'No separate official asset URL was verified; the exact Latin-script name is set in neutral type.'),
            'trademark_note': 'Brand name remains the property of its owner; editorial use is not an endorsement or a legal clearance.'
        } for r, x in zip(regions, entries)
          for c in [candidate_by_name.get(r['brand']['voice_name'].casefold(), {})]],
    }
    asset_manifest_path.parent.mkdir(parents=True, exist_ok=True)
    asset_manifest_path.write_text(json.dumps(asset_manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return spec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', type=Path, default=ROOT / 'brandmap/spec/japan_brands_41_national_coverage.json')
    ap.add_argument('--out', type=Path, default=ROOT / 'brandmap/spec/japan_brands_41_national_coverage_episode.json')
    ap.add_argument('--audio-plan', type=Path,
                    help='re-bake all narration and visual timing from brandmap/audio.py --plan output')
    ap.add_argument('--asset-manifest', type=Path,
                    default=ROOT / 'brandmap/assets/logos/manifest.json',
                    help='write per-brand image-license or exact-text-fallback records')
    args = ap.parse_args()
    spec = build(args.data, args.out, args.audio_plan, args.asset_manifest)
    print(f"wrote {args.out}: {len(spec['regions'])} entities, "
          f"{len({r['iso'] for r in spec['regions']})} prefectures, "
          f"duration {spec['total']:.1f}s ({'measured' if args.audio_plan else 'provisional'})")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
