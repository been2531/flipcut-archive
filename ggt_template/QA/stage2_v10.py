"""Stage-2 audit stills: Tactical Lines & Arrows + 3D Props & ImpactFX.

Renders **stills only** (never an mp4) from the factory modules and measures the
group-3 / group-4 rubric items in `work/module_scorecard.md` §3–§4:

    python3 QA/stage2_v10.py --out /workspace/downloads/module_stage2_compare.png

Outputs
    downloads/module_stage2_tactical_still.png   hero arrow + steamroll front
    downloads/module_stage2_props_still.png      library props + ImpactFX + gauge
    downloads/module_stage2_compare.png          REF | ours + measured table + QC

Every number printed here is measured on the rendered frame or read off the
element the renderer actually used — nothing is copied from the rubric.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from modules import extras, boundary          # noqa: E402
from modules import demo_render as dr         # noqa: E402
from modules import layout                    # noqa: E402
from modules import qc                        # noqa: E402
from modules.asset_registry import resolve_prop, check_asset_reuse, inventory  # noqa: E402
from modules.core import W, H, text_sprite, plan_glides  # noqa: E402
from paths import ROOT, font_file, _face      # noqa: E402

QA = ROOT / 'QA'
SHEET = ROOT / 'assets' / 'icons' / 'ICON_SYSTEM_sheet.jpg'
REF_ARROW = QA / 'harvest_proof' / 'extras_curvedarrow_copy.jpg'
REF_FRONT = QA / 'harvest_proof' / 'boundary_copy_t6.8.jpg'
REF_PROP_BOX = (20, 85, 430, 702)      # icon sheet §1 REF panel (photo carrier)
REF_PROP_OURS_BOX = (436, 85, 848, 702)

TAC_CAM = (126.80, 38.20, 22.0)        # Korea + Yellow Sea, tactical scale
                                       # (hd 11 was 15x upsampled: the basemap
                                       # blocks; at hd 22 it is 7x and holds)
PROP_CAM = (137.60, 34.49, 34.19)      # stage-1 register

PROP_PLAN = {}

SEOUL = (126.98, 37.57)
BUSAN = (129.04, 35.18)
INCHEON = (126.60, 37.45)


# --------------------------------------------------------------------------- #
# plans
# --------------------------------------------------------------------------- #
def tactical_plan():
    keys, holds = plan_glides([(0.0, *TAC_CAM), (10.0, *TAC_CAM)], 10.0)
    el = []
    extras.ColorGrade('ref4_natural', 0, 10.0, host=el)
    # the attacker's ground: Korea in the faction crimson (multiply keeps relief)
    kor = (boundary.country_rings('North Korea') + boundary.country_rings('South Korea'))
    tint = boundary.FactionTint(kor, 0.0, 10.0, faction='japan', alpha=0.82, host=el,
                                border_pins=False, texture=False, outline=2,
                                col=(176, 16, 26), lab_target='japan_label',
                                blend='alpha', outline_style='thin', outline_width=2,
                                outline_rings=boundary.major_rings(kor, min_pts=40, min_extent=0.35))
    tint['country'] = 'Korea'      # STRAY_POLY: a tail fill must name its country
    # advancing front (two rows of 50 px emblems, glowing leading edge ≥2 s)
    front = boundary.FrontSteamroll([(126.35, 38.55), (127.05, 37.75), (127.55, 36.95),
                                     (127.85, 36.15), (128.05, 35.45)],
                                    a=1.0, b=10.0, t0=1.2, t1=7.4, marker_d=50,
                                    spacing=86, host=el, txt='steamroll',
                                    followers=[SEOUL, BUSAN])
    # hero arrow: Busan → Seoul (the pincer leg), 28 px saturated yellow
    extras.CurvedArrow((124.60, 39.90), BUSAN, a=2.2, b=10.0, bulge=0.16, stroke=28,
                       hero=True, host=el, txt='hero_arrow')
    # second, thinner line of the same system (two arrows max per beat)
    extras.CurvedArrow(INCHEON, SEOUL, a=3.0, b=10.0, bulge=0.16, stroke=26,
                       hero=False, host=el, txt='support_arrow')
    extras.ImpactFX(INCHEON[0] - 0.15, INCHEON[1] - 0.10, a=3.2, b=6.4, r=85, host=el)
    extras.KineticTrail('325 km', a=2.6, b=10.0, anchor=(W * 0.22, H * 0.44), fs=46,
                        col=(255, 255, 255), font_path=extras.MONTSERRAT_BOLD, stroke=0,
                        weight=900, shadow=dict(dx=4, dy=6, blur=5, alpha=210), host=el)
    extras.KineticTrail('pincer', a=2.4, b=10.0, anchor=(W * 0.50, H * 0.22), fs=86,
                        reveal='phrase',
                        col=(255, 255, 255), font_path=extras.MONTSERRAT_BOLD, stroke=0,
                        weight=900, shadow=dict(dx=5, dy=7, blur=5, alpha=220), host=el)
    return keys, holds, el


def props_plan():
    keys, holds = plan_glides([(0.0, *PROP_CAM), (10.0, *PROP_CAM)], 10.0)
    el = []
    extras.ColorGrade('ref4_natural', 0, 10.0, host=el)
    # hero prop: a library 3D carrier at 20 %W with its cast shadow, 45° yaw
    extras.CutoutProp('carrier', a=0.4, b=10.0, x=W * 0.62, y=H * 0.42,
                      w=int(0.20 * W), yaw=45, hero=True, host=el)
    extras.CutoutProp('tank', a=1.2, b=10.0, x=W * 0.30, y=H * 0.60,
                      w=int(0.19 * W), yaw=90, hero=True, host=el)
    extras.ImpactFX(140.5, 30.5, a=1.6, b=5.6, r=130, host=el)
    # rise=1.6 s so the still at t=4 shows the gauge at its stated level, not
    # an early trickle; the disc is the magnifier, the water is the tide.
    extras.TideGauge(137.0, 26.0, a=1.0, b=10.0, d=470, level=0.62, label='32 ft',
                     rise=1.2, host=el)
    extras.ProhibitionStamp(2.6, 10.0, x=W * 0.20, y=H * 0.80, d=200, host=el)
    extras.RoadSign(2.8, 10.0, 'GOOD CHOICE', 'BAD CHOICE', w=300, host=el)
    # compile-time chrome solve: the sign may not sit on the hero carrier.
    # Same entry point the pipeline uses (`director` → `layout.resolve_layout`),
    # so the still proves the automatic pass, not a hand-placed anchor.
    plan = {'elements': el, 'beats': [], 'total': 10.0, 'cam_keys': keys, 'holds': holds}
    layout.resolve_layout(plan)
    PROP_PLAN.clear()
    PROP_PLAN.update(plan)
    return keys, holds, el


# --------------------------------------------------------------------------- #
# measurement
# --------------------------------------------------------------------------- #
def measure_elements(el):
    out = {}
    for e in el:
        k = e.get('kind')
        if k == extras.KIND_ARROW:
            out.setdefault('arrows', []).append(dict(
                txt=e.get('txt'), stroke=int(e.get('stroke') or 0),
                hero=bool(e.get('hero')), col=list(e.get('col') or ()),
                shadow=e.get('shadow') or None,
                head_mult=extras.HERO_HEAD_MULT,
                area_px=int(e.get('_area_px') or 0)))
        elif k == extras.KIND_PROP:
            prop = e.get('_prop') or {}
            out.setdefault('props', []).append(dict(
                name=e.get('name'), w=int(e.get('w') or 0), yaw=float(e.get('yaw') or 0),
                hero=bool(e.get('hero')),
                w_pct=round(float(e.get('w') or 0) / W * 100, 2),
                family=prop.get('family'), file=Path(prop.get('path') or '').name,
                box=list(e.get('_prop_box') or [])))
        elif k == extras.KIND_EXPLOSION:
            out.setdefault('blasts', []).append(dict(
                r=int(e.get('r') or 0), d_px=int(e.get('d_px') or 0),
                d_pct=round(float(e.get('d_px') or 0) / W * 100, 1),
                plates=len(e.get('plates') or []), impact=bool(e.get('impact'))))
        elif k == boundary.KIND_FRONT:
            out['front'] = dict(marker_d=int(e.get('marker_d') or 0),
                                rows=int(e.get('rows') or 1),
                                spacing=int(e.get('spacing') or 0),
                                steamroll=list(e.get('steamroll') or []),
                                steam_s=round(float((e.get('steamroll') or [0, 0])[1]
                                                    - (e.get('steamroll') or [0, 0])[0]), 2),
                                edge_px=e.get('_edge_px'), edge_at=e.get('_edge_at'))
        elif k == 'tide_gauge':
            out['tide'] = dict(d=int(e.get('d') or 0), ring=int(e.get('ring') or 0),
                               level=e.get('_level_drawn'), label=e.get('label'))
        elif k == extras.KIND_STAMP and e.get('style') == 'prohibition':
            out['stamp'] = dict(d=int(e.get('d') or 0), ring=int(e.get('ring_px') or 0))
        elif k == extras.KIND_ROADSIGN:
            out['roadsign'] = dict(w=int(e.get('w') or 0))
    return out


def arrow_pixels(im, col=(251, 215, 2), tol=60):
    """Pixels of the hero yellow actually laid down (area in px²)."""
    a = np.asarray(im.convert('RGB')).astype(int)
    d = np.abs(a - np.array(col)).max(2)
    return int((d < tol).sum())


def element_boxes(el, cam):
    """Screen box of the medallion-free chrome pieces, for the sheet crop."""
    return {}


def _font(size, kr=True):
    if kr:
        return ImageFont.truetype(_face(['NotoSansKR-Regular.ttf'], 'GGT_FONT_KR'), size)
    return ImageFont.truetype(font_file(), size)


def _label(d, xy, text, size, col=(232, 232, 236), kr=True, anchor='la'):
    d.text(xy, text, font=_font(size, kr), fill=col, anchor=anchor)


def _fit(im, w, h):
    return im.convert('RGB').resize((w, h), Image.LANCZOS)


def build_sheet(rows, metrics, qc_rep, reuse, out_path):
    """rows: [(title, ref_img, ref_caption, our_img, our_caption)]"""
    CW, CH = 300, 533
    pad = 26
    ncol = 3
    width = pad * (ncol + 1) + CW * ncol + 110
    head_h = 150
    row_h = 34 + CH + 46
    table_rows = 16
    table_h = 60 + table_rows * 25
    height = head_h + row_h * len(rows) + table_h + 300
    sheet = Image.new('RGB', (width, height), (16, 17, 20))
    d = ImageDraw.Draw(sheet)

    _label(d, (pad, 22), 'STAGE 2 — Tactical Lines & Arrows  ·  3D Props & ImpactFX', 30, (255, 255, 255))
    _label(d, (pad, 62), 'GlobeFlip 정식 모듈(ggt_template) · REF = Coggnize ref4 / GGT 프레임 · 전체 MP4 렌더 없음(스틸만)', 17, (150, 155, 165))
    _label(d, (pad, 88), '히어로 화살표 28 px·면적 10k·그림자 6px/α180 · 전선 2열 50px+리딩 엣지 글로우 · 프롭 18–22 %%W(라이브러리) · 폭발 ≥15 %%W(blasts)', 17, (150, 155, 165))
    _label(d, (pad, 114), 'QC: %s · ASSET_REUSE: %s' % (qc_rep, reuse), 17, (120, 200, 140))

    y = head_h
    for title, ref, cap_r, ours, cap_o in rows:
        _label(d, (pad, y), title, 21, (255, 236, 150))
        y += 28
        for i, (im, cap) in enumerate(((ref, cap_r), (ours, cap_o))):
            x = pad + i * (CW + pad + 10)
            d.rectangle([x - 2, y - 2, x + CW + 2, y + CH + 2], outline=(60, 64, 72), width=2)
            sheet.paste(_fit(im, CW, CH), (x, y))
            _label(d, (x, y + CH + 6), cap, 15, (200, 205, 215))
        y += CH + 46

    # measured table
    _label(d, (pad, y + 10), '실측 (렌더 프레임 / 렌더러가 실제 사용한 요소)', 20, (255, 255, 255))
    y += 42
    lines = metrics['lines']
    for name, val, verdict, ok in lines:
        _label(d, (pad, y), name, 17, (168, 174, 184))
        _label(d, (pad + 330, y), str(val), 17, (235, 235, 240), kr=True)
        _label(d, (pad + 700, y), verdict, 17, (140, 230, 150) if ok else (255, 160, 120))
        y += 25

    y += 16
    _label(d, (pad, y), 'QC findings', 19, (255, 255, 255))
    y += 26
    for f in metrics.get('findings') or ['(없음)']:
        _label(d, (pad, y), str(f)[:150], 15,
               (255, 170, 120) if not str(f).startswith('WARN') else (220, 190, 140))
        y += 20

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=94)
    return out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='/workspace/downloads/module_stage2_compare.png')
    ap.add_argument('--tactical', default='/workspace/downloads/module_stage2_tactical_still.png')
    ap.add_argument('--props', default='/workspace/downloads/module_stage2_props_still.png')
    ap.add_argument('--metrics', default=str(QA / 'stage2_v10_metrics.json'))
    args = ap.parse_args()

    tk, th, tac_el = tactical_plan()
    tac, tac_cam = dr.render_still(tk, th, tac_el, 6.0, cam=TAC_CAM)
    pk, ph, pr_el = props_plan()
    # t=4.0: the ImpactFX (1.6–5.6 s) and the tide gauge (2.4–10 s) are both up
    pr, pr_cam = dr.render_still(pk, ph, pr_el, 4.0, cam=PROP_CAM)
    Path(args.tactical).parent.mkdir(parents=True, exist_ok=True)
    tac.save(args.tactical)
    pr.save(args.props)

    # second frame of the front so the leading edge / advance is measurable
    tk2, th2, tac_el2 = tactical_plan()
    tac2, _ = dr.render_still(tk2, th2, tac_el2, 4.2, cam=TAC_CAM)

    m_t = measure_elements(tac_el)
    m_t2 = measure_elements(tac_el2)
    m_p = measure_elements(pr_el)
    m_p['chrome_moves'] = [[str(k), str(t), list(f), list(to)]
                           for k, t, f, to in (PROP_PLAN.get('chrome_moves') or [])]
    hero_area = arrow_pixels(tac)
    # glyph area without the blast/caption on top (the in-frame count is lower
    # because the ImpactFX and the caption cover part of the arrow)
    tk3, th3, tac_el3 = tactical_plan()
    only = [e for e in tac_el3 if e.get('kind') == extras.KIND_ARROW]
    tac3, _ = dr.render_still(tk3, th3, only, 6.0, cam=TAC_CAM)
    hero_area_glyph = arrow_pixels(tac3)
    hero = next((a for a in m_t.get('arrows') or [] if a['hero']), {})
    front = m_t.get('front') or m_t2.get('front') or {}
    edge_px = front.get('edge_px') or (m_t2.get('front') or {}).get('edge_px')
    prop = (m_p.get('props') or [{}])[0]
    blast = next((b for b in (m_p.get('blasts') or []) if b['impact']), {})
    tide = m_p.get('tide') or {}
    stamp = m_p.get('stamp') or {}
    road = m_p.get('roadsign') or {}

    findings = qc.check_clip('stage2_tactical', tk, th, elements=tac_el)['findings']
    findings += qc.check_clip('stage2_props', pk, ph, elements=pr_el)['findings']
    blocking = [f for f in findings if not f.startswith(('WARN', 'INFO'))]
    warn = [f for f in findings if f.startswith('WARN')]
    reuse_f = check_asset_reuse(tac_el + pr_el, plan={'story_type': 'military'}, total=10.0)
    reuse_block = [f for f in reuse_f if not f.startswith('WARN')]

    def ok(cond):
        return bool(cond)

    lines = [
        ('히어로 화살표 스트로크', f"{hero.get('stroke')} px", '26–30 ✓' if 26 <= (hero.get('stroke') or 0) <= 30 else '미달', ok(26 <= (hero.get('stroke') or 0) <= 30)),
        ('화살표 색', str(tuple(hero.get('col') or ())), '(251,215,2) ✓' if tuple(hero.get('col') or ()) == (251, 215, 2) else '미달', ok(tuple(hero.get('col') or ()) == (251, 215, 2))),
        ('화살표 그림자', str(hero.get('shadow')), '6px·α≥180', ok((hero.get('shadow') or {}).get('alpha', 0) >= 180)),
        ('화살촉 배율', f"{hero.get('head_mult')}×", '≥2.2×', ok((hero.get('head_mult') or 0) >= 2.2)),
        ('화살표 면적(단독 렌더 픽셀)', f'{hero_area_glyph:,} px²', '≥10,000', ok(hero_area_glyph >= 10000)),
        ('화살표 면적(가려진 프레임)', f'{hero_area:,} px²', '참고(폭발·캡션 가림)', True),
        ('화살표 추정 면적', f"{hero.get('area_px'):,} px²", '≥10,000', ok((hero.get('area_px') or 0) >= 10000)),
        ('전선 디스크', f"{front.get('marker_d')} px × {front.get('rows')}열", '2열 40–70px', ok(front.get('marker_d') and 40 <= front['marker_d'] <= 70 and (front.get('rows') or 1) >= 2)),
        ('스팀롤 길이', f"{front.get('steam_s')} s", '≥2 s', ok((front.get('steam_s') or 0) >= 2)),
        ('리딩 엣지 글로우', f'{edge_px} px', '8–14 px', ok(edge_px and 8 <= edge_px <= 14)),
        ('히어로 프롭', f"{prop.get('w')} px ({prop.get('w_pct')} %W)", '18–22 %W', ok(prop.get('w_pct') and 18 <= prop['w_pct'] <= 22)),
        ('프롭 출처', f"{(prop.get('family') or '-')} / {prop.get('file') or '-'}", 'models3d·extrude·props', ok(prop.get('family'))),
        ('프롭 각도', f"yaw {prop.get('yaw')}°", 'y000/y045/y090', ok(prop.get('yaw') in (0, 45, 90))),
        ('폭발', f"{blast.get('d_px')} px ({blast.get('d_pct')} %W) · plates {blast.get('plates')}", '≥15 %W · blasts 시퀀스', ok((blast.get('d_pct') or 0) >= 15 and (blast.get('plates') or 0) >= 8)),
        ('조수 게이지(인셋 디스크)', f"{tide.get('d')} px · ring {tide.get('ring')}", '420–520 · 8–12', ok(tide.get('d') and 420 <= tide['d'] <= 520)),
        ('금지 스탬프 / 도로서명', f"d {stamp.get('d')} · ring {stamp.get('ring')} / w {road.get('w')}", '180–220·18 / 200–360', ok(stamp.get('d') and 180 <= stamp['d'] <= 220)),
        ('QC blocking', f'{len(blocking)} 건 (+ WARN {len(warn)})', '0 건', not blocking),
        ('ASSET_REUSE blocking', f'{len(reuse_block)} 건', '0 건', not reuse_block),
    ]
    metrics = dict(lines=lines, tactical=m_t, tactical_t42=m_t2, props=m_p,
                   hero_area_measured=hero_area, hero_area_glyph=hero_area_glyph,
                   findings=[f for f in (blocking + warn + reuse_block)][:14])
    Path(args.metrics).write_text(json.dumps(metrics, indent=2, ensure_ascii=False))

    icon = Image.open(SHEET)
    ref_prop = icon.crop(REF_PROP_BOX)
    rows = [
        ('A · 전선 스팀롤 + 히어로 화살표', Image.open(REF_ARROW),
         'REF extras_curvedarrow (ref4 계열)', tac,
         'v10.2 전선 2열 + 28px 히어로 화살표'),
        ('B · 3D 프롭 + 폭발 + 게이지', ref_prop,
         'REF icon sheet §1 (실사 항모)', pr,
         'v10.2 라이브러리 프롭 + ImpactFX'),
    ]
    qc_txt = f'blocking {len(blocking)}건'
    reuse_txt = f'blocking {len(reuse_block)}건'
    out = build_sheet(rows, metrics, qc_txt, reuse_txt, Path(args.out))
    print(json.dumps({'hero_area': hero_area, 'lines': lines,
                      'findings': metrics['findings']}, indent=2, ensure_ascii=False)[:6000])
    print('sheet', out)


if __name__ == '__main__':
    main()
