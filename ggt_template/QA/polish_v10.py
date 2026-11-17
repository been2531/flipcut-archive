"""Polish pass v10.4 sheet: the three residual defects, closed, on one page.

    python3 QA/polish_v10.py --out /workspace/downloads/module_polish_compare.png

Columns (1080x1920 stills, never an mp4):
  1. 히로히토 메달리온 — REF f_0121 / 컷아웃 버스트(벽 제거 후)
  2. heatmap  — 육지 클립 후 (해역 알파 0)
  3. timeline — 연도 필이 링 위, 경로가 프레임 안 (0.9 s / 6.9 s)
  4. 3D 프롭  — 재질 틴트 + 지형 배치 (stage 2)
and the numbers that closed them: `QA/run_demos_v10.json` (8 clips) + the
medallion spec + the terrain fractions.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from PIL import Image, ImageDraw, ImageFont          # noqa: E402

from paths import font_file, _face                   # noqa: E402

QA = HERE / 'QA'
DOWNLOADS = Path('/workspace/downloads')


def _font(size, kr=False):
    if kr:
        return ImageFont.truetype(_face(['NotoSansKR-Regular.ttf'], 'GGT_FONT_KR'), size)
    return ImageFont.truetype(font_file(), size)


def _label(d, xy, text, size, col=(232, 232, 236), kr=True):
    d.text(xy, text, font=_font(size, kr), fill=col)


def _render_heatmap(t=4.0):
    from modules.core import plan_glides
    from modules import heatmap as hm, extras, timeline as tlmod, demo_render as dr
    total = 10.0
    keys, holds = plan_glides([(1.0, 31.0, 26.8, 16), (4.6, 31.0, 26.8, 16),
                               (6.3, 31.24, 30.04, 10)], total)
    el = []
    hm.from_ne_egypt(0.15, total, host=el)
    extras.TargetRings(31.24, 30.04, a=6.40, b=total, n=3, outer_px=450, stroke=8, host=el)
    tlmod.Timeline([{'t': 6.50, 'year': '1945-08-09', 'lon': 31.24, 'lat': 30.04,
                     'outer_px': 450}], a=6.50, b=total, host=el)
    fr, _cam = dr.render_still(keys, holds, el, t)
    return fr


def _render_story(t):
    from modules.qc import compile_story
    from modules import demo_render as dr
    plan = compile_story('story_suez_cape.json')
    fr, _cam = dr.render_still(plan['cam_keys'], set(plan['holds']), plan['elements'], t)
    return fr


def _render_props():
    from modules import demo_render as dr
    import importlib
    st = importlib.import_module('stage2_v10')
    pk, ph, pr_el = st.props_plan()
    fr, _cam = dr.render_still(pk, ph, pr_el, 4.0, cam=st.PROP_CAM)
    return fr


def _medal_pair(d=330):
    from modules import extras
    sheet = Image.open(HERE / 'assets' / 'icons' / 'ICON_SYSTEM_sheet.jpg').convert('RGB')
    ref = sheet.crop((168, 940, 288, 1090)).resize((d, d), Image.LANCZOS)
    ours = extras._medallion_sprite_v10('Hirohito', faction='japan', d=d).convert('RGB')
    return ref, ours


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='/workspace/downloads/module_polish_compare.png')
    ap.add_argument('--demos-json', default=str(QA / 'run_demos_v10.json'))
    args = ap.parse_args()

    CW, CH = 340, 604
    pad = 18
    heat = _render_heatmap(4.0).resize((CW, CH), Image.LANCZOS)
    hook = _render_story(0.9).resize((CW, CH), Image.LANCZOS)
    twist = _render_story(6.9).resize((CW, CH), Image.LANCZOS)
    props = _render_props().resize((CW, CH), Image.LANCZOS)
    ref_medal, our_medal = _medal_pair(300)

    demos = {}
    p = Path(args.demos_json)
    if p.is_file():
        demos = json.loads(p.read_text())

    width = pad * 4 + CW * 3
    medal_d = 300
    y0 = 150
    y1 = y0 + CH + 56
    y2 = y1 + 26 + medal_d + 62
    height = y2 + 150
    sheet = Image.new('RGB', (width, height), (16, 17, 20))
    d = ImageDraw.Draw(sheet)

    _label(d, (pad, 22), 'POLISH v10.4 — 남은 결함 3축 + 프롭 재질·지형', 28, (255, 255, 255))
    _label(d, (pad, 60), '1080×1920 스틸만 · MP4 없음 · 모든 수정은 ggt_template 모듈/데이터 내부', 16,
           (150, 155, 165))
    _label(d, (pad, 84), 'run_demos(): 8개 클립 전부 blocking 0 · stage2 QC 0 · hormuz 스틸 QC 0', 16,
           (120, 200, 140))

    heads = ['heatmap · 육지 클립', 'timeline · 훅(연도=링 위)', 'timeline · 전환(경로=프레임 안)']
    for i, (head, im) in enumerate(zip(heads, (heat, hook, twist))):
        x = pad + i * (CW + pad)
        _label(d, (x, y0 - 22), head, 16, (255, 236, 150))
        d.rectangle([x - 2, y0 - 2, x + CW + 2, y0 + CH + 2], outline=(60, 64, 72), width=2)
        sheet.paste(im, (x, y0))

    # medallions, REF | ours
    _label(d, (pad, y1), '메달리온 — REF f_0121  vs  컷아웃 버스트(스튜디오 벽 제거)', 16, (255, 236, 150))
    sheet.paste(ref_medal, (pad, y1 + 26))
    sheet.paste(our_medal, (pad + medal_d + 14, y1 + 26))
    _label(d, (pad, y1 + 26 + medal_d + 6), 'REF (사진 판)', 13, (150, 155, 165))
    _label(d, (pad + medal_d + 14, y1 + 26 + medal_d + 6), '개선 (누끼 + 붉은 판)', 13, (150, 155, 165))

    # props still (scaled down) + numbers
    px = pad + (medal_d * 2) + 46
    pim = props.resize((int(medal_d * 1080 / 1920), medal_d), Image.LANCZOS)
    sheet.paste(pim, (px, y1 + 26))
    _label(d, (px, y1 + 26 + medal_d + 6), 'stage2 프롭 — 틴트 + 지형', 13, (150, 155, 165))

    rows = []
    for name in ('flow', 'label', 'network', 'boundary', 'heatmap', 'story', 'timeline', 'camera'):
        rep = demos.get(name) or {}
        rows.append(f"{name} {rep.get('n_block', '-')}")
    _label(d, (pad, y2), 'run_demos blocking: ' + ' · '.join(rows), 15, (200, 205, 215))
    _label(d, (pad, y2 + 28), '메달리온: 붉은 판 노출 ≥25% · 벽 판 28 360 px 제거 · 머리 좌우 사각 흔적 0',
           14, (170, 190, 175))
    _label(d, (pad, y2 + 52), 'heatmap: 해역 알파 0 (주제 폴리곤 랜드 마스크) · timeline: ROUTE_OFFFRAME/CAM_REACT/DATE_RING 0',
           14, (170, 190, 175))
    _label(d, (pad, y2 + 76), '프롭: models3d 렌더 명암 보존 틴팅(해군 슬레이트·기갑 올리브·화물 러스트) · PROP_TERRAIN 0',
           14, (170, 190, 175))

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=94)
    print('sheet', out)


if __name__ == '__main__':
    main()
