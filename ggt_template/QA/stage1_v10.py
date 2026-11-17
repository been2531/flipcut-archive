"""Stage-1 audit still v10.1: basemap/colour + octagon medallion with cut-out bust.

Renders *stills only* (never an mp4) from the factory modules, measures them
against the ref4 frames that ship in `QA/refs/` and `assets/icons/`, and writes
a REF | 기존 | 개선 comparison sheet with the numbers.

    python3 QA/stage1_v10.py --out /workspace/downloads/module_stage1_v2_compare.png

Changes over v10 (2026-11-14, second pass — 중현 님 "[#3204] 겹침과 누끼부터"):
  * the country label sits above the soldier grid with a measured gap (the v10
    still had `Japan` on top of rows 1–2 of the grid, exactly like the ref bug
    we were told to fix); grid geometry is REF-scaled (13 columns, REF pitch)
  * the medallion uses the cut-out bust from `assets/portraits/cut/` on the full
    crimson field (no photo rectangle), shoulders running past the field edge
  * outside-land R channel pulled in (`land_tint=(42,64,22)`) and the camera
    re-registered to the ref's Japan area share (`red_frac`)

`기존` is the stored approved still `QA/harvest_proof/label_copy_t6.8.jpg`
(factory v8.5 look). Its basemap plate (`bm_land_ne_bathy_8192.jpg`) only
existed on the original box, so it cannot be re-rendered byte-identically;
`개선` is rendered here from the same modules with the v10.1 parameters.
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

from modules import copy_demos as cd          # noqa: E402
from modules import demo_render as dr         # noqa: E402
from modules import extras, boundary          # noqa: E402
from modules.core import W, H, text_sprite    # noqa: E402
from paths import ROOT, font_file, _face      # noqa: E402
import ref_diff                               # noqa: E402

QA = ROOT / 'QA'
REF_HOOK = QA / 'refs' / 'ref4_dive_t1.0.jpg'
STORED = QA / 'harvest_proof' / 'label_copy_t6.8.jpg'
ICON_SHEET = ROOT / 'assets' / 'icons' / 'ICON_SYSTEM_sheet.jpg'
REF_PANEL_BOX = (38, 785, 392, 1438)       # f_0121 frame panel inside the icon sheet
REF_MEDAL_BOX = (168, 940, 288, 1090)      # ref4 f_0121 medallion, px of the icon sheet


def medal_box(cx, cy, d, margin=0.42, lift=0.05):
    """Square crop around a medallion with an equal relative margin.

    `lift` moves *down* by a fraction of D so the name pill (0.47 D below the
    centre) stays inside the crop; the old negative lift cut the medal in half.
    """
    half = d * (0.5 + margin)
    cy = cy + d * lift
    return (int(cx - half), int(cy - half), int(cx + half), int(cy + half))


REF_MEDAL_CENTER = (0.487, 0.548)          # ref medallion centre as a fraction of its frame

# --------------------------------------------------------------------------- #
# plan
# --------------------------------------------------------------------------- #
# Ref f_0121 geometry, measured on `ICON_SYSTEM_sheet.jpg` (section 2, left
# panel, panel box 38,785–392,1438 = a 1080×1920 frame):
#   octagon medallion  d 0.283 W, centre (0.556, 0.405)  [top 0.325 → bottom 0.485]
#   name pill         0.455–0.490, gold on dark
#   'Japan'           0.475–0.516, ~88 px caps, centred 0.49 W
#   soldier grid      0.516–0.664, x 0.181–0.816 → 13 columns at a 52 px pitch,
#                     ~5 rows at a 71 px pitch; the ref grid therefore ends at
#                     y 1275 with its caption at 0.70 H (1344)
#   caption           0.70 H
# Our caption is capped at CAPGAP y≤1288, so the whole stack sits ~0.03 H higher
# than the ref and the grid carries 4 rows instead of 5 (5 rows at the ref pitch
# would cross the caption box: 933+5*71 = 1288).
V10_ANCHORS = dict(medal=(0.556, 0.3646, 270), medal2=(0.855, 0.235, 240),
                   country=(0.500, 0.476), grid=(0.181, 0.514),
                   caption=(0.500, 0.671), carrier=(0.930, 0.560))
# ref f_0121 crimson region (Japan+Korea+Manchukuo) covers ~0.14 of the frame; the
# v10 still only filled Japan (0.022). The camera keeps the same anchor.
V10_CAM = (137.60, 34.49, 34.19)   # registered on f_0121 landmarks: Kyushu Cape Sata
                                   # (130.60,31.00)->(0.200,0.600), Hokkaido Nemuro
                                   # (145.30,43.30)->(0.830,0.200); gives Seoul (0.045,0.408)
GRID = dict(n=52, cols=13, rows=4, cell=32, aspect=1.70, gap=21, gap_y=4)
GRID_LABEL_GAP = 18          # px between the country label box and the grid top
CAPTION_TOP = 1288           # CAPGAP: nothing may cross this line

OUR_MEDAL_BOX = medal_box(V10_ANCHORS['medal'][0] * W, V10_ANCHORS['medal'][1] * H,
                          V10_ANCHORS['medal'][2])
STORED_MEDAL_BOX = medal_box(254, 724, 236)


def _label_anchor_left(e, left_px):
    """Anchor x that left-aligns a KineticTrail text at `left_px`."""
    spr = text_sprite(str(e.get('text') or ''), size=int(e.get('fs') or 40),
                      col=e.get('col') or (255, 255, 255),
                      font_path=e.get('font_path'), weight=e.get('weight'),
                      shadow=e.get('shadow'))
    return left_px + spr.width / 2.0


_GRID_TOP = None


def grid_box(el=None):
    """(x0, y0, x1, y1) of the CountGrid in frame px.

    The top is derived from the measured ink of the country label (`_GRID_TOP`)
    so the gap is real at any font size, not a guessed constant.
    """
    g = dict(GRID)
    ox = V10_ANCHORS['grid'][0] * W
    oy = _GRID_TOP if _GRID_TOP is not None else V10_ANCHORS['grid'][1] * H
    cell, gap = g['cell'], g['gap']
    ih = int(round(cell * g['aspect']))
    cols, rows = g['cols'], g['rows']
    return (ox, oy, ox + cols * cell + (cols - 1) * gap,
            oy + rows * ih + (rows - 1) * g['gap_y'])


def label_plan_v10(cam_dive=False):
    """`copy_demos.plan_label` with the v10 grade, medallion and anchors."""
    global _GRID_TOP
    keys, holds, el = cd.plan_label()
    _GRID_TOP = None
    a = V10_ANCHORS
    g = grid_box()
    # f_0121 fills the 1945 empire (Japan + Korea + Manchukuo) in one crimson
    # region — the same rings/lab target the f_0169 boundary beat uses.
    empire = boundary.country_rings('ManchukuoKoreaJapan')
    for e in el:
        kind = e.get('kind')
        if kind == extras.KIND_GRADE:
            e['preset'] = 'ref4_natural'
        if kind == extras.KIND_MEDAL:
            e['shape'] = 'octagon'
            e['style'] = 'v10'
            if 'truman' in (e.get('name') or '').lower():
                x, y, d = a['medal2']
            else:
                x, y, d = a['medal']
            e['x'], e['y'], e['d'] = x * W, y * H, d
        if kind == boundary.KIND and e.get('style') == 'tint':
            e['rings'] = [list(r) for r in empire]
            # outline only the major coast: a 7 px halo around every islet
            # reads as white specks in the sea (ref f_0121 has one thin edge)
            e['outline_rings'] = [list(r) for r in
                                  boundary.major_rings(empire, min_pts=40, min_extent=0.60)]
            e['alpha'] = 0.92
            e['outline_width'] = 3
            e['texture'] = True
            e['outline_style'] = 'thin'
            e['thick_outline'] = False
            e['col'] = (176, 16, 26)
            e['lab_target'] = 'japan_label'
            e['blend'] = 'multiply'
            e['country'] = 'ManchukuoKoreaJapan'   # STRAY_POLY: name the fill
        if kind == extras.KIND_COUNT:
            e['origin'] = (g[0], g[1])
            # ref pitch: 13 columns, 32 px glyphs at 21 px / 4 px gaps. 4 rows:
            # the ref's 5th row has no room above CAPGAP 1288 at the ref pitch.
            e['cell'] = GRID['cell']
            e['aspect'] = GRID['aspect']
            e['cols'] = GRID['cols']
            e['rows'] = GRID['rows']
            e['n'] = GRID['cols'] * GRID['rows']
            e['gap'] = GRID['gap']
            # draw_count steps y by (icon_h + gap - overlap) → request gap_y
            e['overlap'] = int(GRID['gap'] - GRID['gap_y'])
        if kind == extras.KIND_PROP:
            # hero prop at the ref's scale (18–22 %W), pinned to the right edge
            e['x'], e['y'] = a['carrier'][0] * W, a['carrier'][1] * H
            e['w'] = int(0.22 * W)
            e['rot'] = 0
        if kind == extras.KIND_RINGS:
            # QC band is 240-480 px; the copy plan carried a 520 px ring.
            e['outer_px'] = 460
        if kind == extras.KIND_KINETIC:
            # phrase pop: no partial-word holds (CAPTION_REVEAL blocks otherwise)
            e['reveal'] = 'phrase'
            txt = (e.get('txt') or '').strip().lower()
            if txt.startswith('japan'):
                # centred like the ref, above the grid with a measured gap
                e['anchor'] = (a['country'][0] * W, a['country'][1] * H)
            elif txt.startswith('would'):
                e['anchor'] = (a['caption'][0] * W, a['caption'][1] * H)
    # stack: grid top = country-label ink bottom + gap (measured, not guessed)
    label_e = next((e for e in el if e.get('kind') == extras.KIND_KINETIC
                    and str(e.get('text') or '').lower().startswith('japan')), None)
    if label_e is not None:
        _GRID_TOP = kinetic_ink(label_e)[3] + GRID_LABEL_GAP
        for e in el:
            if e.get('kind') == extras.KIND_COUNT:
                e['origin'] = (V10_ANCHORS['grid'][0] * W, _GRID_TOP)
    return keys, holds, el


def render_v10(t=6.8, cam=None):
    keys, holds, el = label_plan_v10()
    fr, cam = dr.render_still(keys, holds, el, t, cam=cam or V10_CAM)
    return fr, cam, el


def kinetic_ink(e):
    """Ink box of a KineticTrail text in frame px (alpha bbox, not the padded
    sprite) — what the eye sees for a gap check."""
    spr = text_sprite(str(e.get('text') or ''), size=int(e.get('fs') or 40),
                      col=e.get('col') or (255, 255, 255),
                      font_path=e.get('font_path'), weight=e.get('weight'),
                      shadow=e.get('shadow'))
    bb = spr.getbbox() or (0, 0, spr.width, spr.height)
    ax, ay = e['anchor']
    x0 = ax - spr.width / 2 + bb[0]
    y0 = ay - spr.height / 2 + bb[1]
    return (x0, y0, x0 + (bb[2] - bb[0]), y0 + (bb[3] - bb[1]))


def chrome_boxes(el, t=6.8):
    """Measured boxes of the pieces the stack order depends on."""
    out = {}
    for e in el:
        kind = e.get('kind')
        if kind == extras.KIND_KINETIC:
            out[('label', str(e.get('text')).lower())] = kinetic_ink(e)
        elif kind == extras.KIND_MEDAL:
            x, y, d = float(e['x']), float(e['y']), float(e['d'])
            # sprite = disc + pill below + drop-shadow margin
            out[('medal', (e.get('name') or '').lower())] = (
                x - d / 2, y - d / 2, x + d / 2, y + d * 0.60)
        elif kind == extras.KIND_COUNT:
            out[('grid', 'soldiers')] = grid_box()
    return out


def stack_report(el):
    b = chrome_boxes(el)
    grid = b[('grid', 'soldiers')]
    label = b.get(('label', 'japan'))
    cap = b.get(('label', 'would'))
    rep = dict(grid=[round(v, 1) for v in grid])
    if label:
        rep['label'] = [round(v, 1) for v in label]
        rep['label_grid_gap'] = round(grid[1] - label[3], 1)
    rep['grid_caption_gap'] = round(cap[1] - grid[3], 1) if cap else None
    rep['grid_bottom_vs_capgap'] = round(CAPTION_TOP - grid[3], 1)
    rep['medal_bottoms'] = {k[1]: round(v[3], 1) for k, v in b.items() if k[0] == 'medal'}
    return rep


# --------------------------------------------------------------------------- #
# measurement
# --------------------------------------------------------------------------- #
def _sv(a):
    x = np.asarray(a, dtype=np.float32) / 255.0
    mx = x.max(2)
    mn = x.min(2)
    s = np.where(mx > 1e-6, (mx - mn) / np.maximum(mx, 1e-6), 0.0)
    return s, mx


def _patch_median(im, box):
    a = np.asarray(im.convert('RGB'))
    h, w = a.shape[:2]
    x0, y0, x1, y1 = box
    p = a[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)].reshape(-1, 3)
    if p.size < 30:
        return dict(rgb=[0, 0, 0], hex='#000000')
    med = np.median(p, axis=0).round().astype(int)
    return dict(rgb=[int(c) for c in med], hex='#%02X%02X%02X' % tuple(med))


def land_patch(im):
    """Median colour of outside land: not faction fill, not sea-blue, upper 62%.

    The fill is a dark crimson (measured #4E1A21 on ref f_0121), so the old
    threshold (r>110) missed it and the land patch came back red.
    """
    a = np.asarray(im.convert('RGB')).astype(int)
    h = a.shape[0]
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    sea = (b > g + 8) & (b > 45)
    red = (r > g + 22) & (r > b + 14)
    landish = (g >= r - 6)
    white = (r > 200) & (g > 200) & (b > 200)
    land = (~sea) & (~red) & (~white) & landish
    land[int(h * 0.62):, :] = False
    px = a[land]
    if px.size < 300:
        return dict(rgb=[0, 0, 0], hex='#000000')
    med = np.median(px, axis=0).round().astype(int)
    return dict(rgb=[int(c) for c in med], hex='#%02X%02X%02X' % tuple(med))


def colour_metrics(im):
    a = np.asarray(im.convert('RGB'))
    s, v = _sv(a)
    r, g, b = a[:, :, 0].astype(int), a[:, :, 1].astype(int), a[:, :, 2].astype(int)
    red = (r > 110) & (r > g + 45) & (r > b + 45)
    frame = dict(
        mean_s=round(float(s.mean()), 4),
        mean_v=round(float(v.mean()), 4),
        p95_s=round(float(np.percentile(s, 95)), 4),
        p5_v=round(float(np.percentile(v, 5)), 4),
        red_frac=round(float(red.mean()), 4),
    )
    subject = {}
    if red.sum() > 500:
        sub_s = float(s[red].mean())
        out_s = float(s[~red].mean())
        fill = np.median(a[red], axis=0).round().astype(int)
        subject = dict(
            subject_s=round(sub_s, 4),
            outside_s=round(out_s, 4),
            contrast=round(sub_s / max(out_s, 1e-6), 3),
            fill_hex='#%02X%02X%02X' % tuple(fill),
            fill_value=round(float(v[red].mean()), 4),
        )
    return dict(frame=frame, subject=subject,
                sea=_patch_median(im, (0.62, 0.78, 0.95, 0.92)),
                land_out=land_patch(im))


def _sea_std(im):
    """Luminance std of a bottom-right sea patch (REF reads 14-18; a flat
    single-colour ocean reads <1)."""
    a = np.asarray(im.convert('RGB')).astype(float)
    h, w, _ = a.shape
    p = a[int(h * 0.80):int(h * 0.95), int(w * 0.55):int(w * 0.90)]
    lum = p @ [0.299, 0.587, 0.114]
    return round(float(lum.std()), 2)


def outline_px(im, cam, rings):
    """White border thickness where the fill meets the sea (px)."""
    mask = np.asarray(boundary.ring_mask(cam, rings, scale=1.0)) > 128
    ys, xs = np.where(mask)
    if not len(xs):
        return 0.0
    rows = np.linspace(np.percentile(ys, 30), np.percentile(ys, 70), 11).astype(int)
    a = np.asarray(im.convert('RGB')).astype(np.int16)
    widths = []
    for y in rows:
        x = np.where(mask[y])[0]
        if not len(x):
            continue
        for edge in (x[0], x[-1]):
            step = -1 if edge == x[-1] else 1
            run, i = 0, edge
            while 0 <= i < a.shape[1]:
                r, g, b = a[y, i]
                if r > 195 and g > 195 and b > 195 and abs(int(r) - int(g)) < 30 and abs(int(g) - int(b)) < 30:
                    run += 1
                    i += step
                else:
                    break
            if 0 < run < 40:
                widths.append(run)
    return round(float(np.median(widths)), 2) if widths else 0.0


def _sprite(faction='japan', name='Hirohito', d=240):
    return extras._medallion_sprite_v10(name, faction, d=d)


def medallion_spec(sprite):
    """v10.1 medallion spec measured in sprite space (fractions of the disc).

    ref f_0121 is a **cut-out bust on a crimson field**: the field shows around
    the hair and shoulders. `field_frac` is the crimson share of the sprite
    pixels — a rectangular photo crop inside the octagon leaves only the four
    chamfer triangles (~6 %), a cut-out bust leaves a third or more, so it is
    the numeric gate for "누끼 완료".
    """
    a = np.asarray(sprite.convert('RGBA')).astype(int)
    alpha = a[:, :, 3] > 40
    ys, xs = np.where(alpha)
    D = max(xs.max() - xs.min(), ys.max() - ys.min()) if len(xs) else 1
    cx = int((xs.min() + xs.max()) / 2)
    cy = int((ys.min() + ys.max()) / 2)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    mx = a[:, :, :3].max(2)
    mn = a[:, :, :3].min(2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0)
    field = alpha & (sat > 0.45) & (r > g + 40) & (r > 70)
    # bust = anything inside the field that is not the crimson (dark hair is
    # excluded by a saturation test, which is why the old head_top read 26 %)
    dist = np.maximum.reduce([np.abs(r - 161), np.abs(g - 3), np.abs(b - 18)])
    dark = (mx < 60) & alpha
    band = np.where(dark.mean(1) > 0.45)[0]
    pill_top_row = int(band.min()) if len(band) else a.shape[0]
    photo = alpha & (dist > 70)
    photo[pill_top_row:, :] = False           # the pill is not the bust
    # the disc top is the alpha bbox top (the drop shadow falls downward), so the
    # medal centre is top + D/2; a crimson centroid is biased upward because the
    # bust covers the lower half of the field
    top = ys.min()
    centre = photo[:, max(0, cx - int(D * 0.22)):cx + int(D * 0.22)]
    rows = np.where(centre.mean(1) > 0.25)[0]
    rows = rows[rows > int(0.035 * D)]        # skip the octagon hairline row
    head_top = ((rows.min() - top) / D) if len(rows) else 0.0
    head_bot = ((rows.max() - top) / D) if len(rows) else 0.0
    pill_top = (pill_top_row - top) / D
    return dict(
        d_px=int(D),
        field_frac=round(float(field.sum() / max(1, alpha.sum())), 4),
        head_top=round(float(head_top), 3),
        head_bottom=round(float(head_bot), 3),
        pill_top=round(float(pill_top), 3),
        pill_overlap=round(1.0 - float(pill_top), 3),
    )


def medal_metrics(im, box, up=4):
    crop = im.crop(box)
    crop = crop.resize((crop.width * up, crop.height * up), Image.LANCZOS)
    m = ref_diff.measure_medallion(crop)
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in m.items()}, crop


# --------------------------------------------------------------------------- #
# sheet
# --------------------------------------------------------------------------- #
def _font(size, kr=False):
    if kr:
        p = _face(['NotoSansKR-Regular.ttf'], 'GGT_FONT_KR')
        return ImageFont.truetype(p, size)
    return ImageFont.truetype(font_file(), size)


def _label(d, xy, text, size, col=(232, 232, 236), kr=True, anchor='la'):
    d.text(xy, text, font=_font(size, kr), fill=col, anchor=anchor)


def _fit(im, w, h):
    return im.convert('RGB').resize((w, h), Image.LANCZOS)


def build_sheet(ref_f0121, ref_hook, stored, new, ref_medal, stored_medal, new_medal,
                metrics, out_path):
    CW, CH = 350, 622
    pad = 20
    ncol = 4
    # right margin: the last value column used to end exactly on the canvas edge
    width = pad * (ncol + 1) + CW * ncol + 96
    header_h = 168
    metrics_rows = 11
    table_h = 54 + metrics_rows * 27
    medal_h = 430
    height = header_h + CH + table_h + medal_h + 300
    sheet = Image.new('RGB', (width, height), (16, 17, 20))
    d = ImageDraw.Draw(sheet)

    _label(d, (pad, 22), 'STAGE 1 v10.1 — 베이스맵·색감 + 팔각 메달리온(누끼 버스트)', 30, (255, 255, 255))
    _label(d, (pad, 64), 'REF = Coggnize ref4 f_0121 (아이콘 시트 패널, 아래 지표는 축소본 기준 참고값) · 색 기준 REF2 = ref4_dive_t1.0 (원해상)', 17, (150, 155, 165))
    _label(d, (pad, 90), '기존 = QA/harvest_proof/label_copy_t6.8.jpg (v8.5)  →  개선 = v10.1 (ref4_natural + 컷아웃 버스트 + f_0121 스택)', 17, (150, 155, 165))
    _label(d, (pad, 116), '전체 MP4 렌더 없음 · 1080×1920 스틸만 측정 · 국가명↔병사 그리드 겹침 %s · REF_DIFF 형태 blocking %d건'
           % ('0' if (metrics.get('stack') or {}).get('label_grid_gap', 0) >= 12 else '있음',
              len((metrics.get('ref_diff') or {}).get('blocking_shape') or [])),
           17, (120, 200, 140))

    y0 = header_h
    heads = ['REF f_0121 (구도·메달리온)', 'REF2 ref4_dive t1.0 (색)', '기존 (v8.5)', '개선 (v10.1)']
    ims = [_fit(ref_f0121, CW, CH), _fit(ref_hook, CW, CH), _fit(stored, CW, CH), _fit(new, CW, CH)]
    for i, (head, im) in enumerate(zip(heads, ims)):
        x = pad + i * (CW + pad)
        _label(d, (x, y0 - 24), head, 18, (255, 236, 150), kr=True)
        d.rectangle([x - 2, y0 - 2, x + CW + 2, y0 + CH + 2], outline=(60, 64, 72), width=2)
        sheet.paste(im, (x, y0))

    y1 = y0 + CH + 18
    rows = [
        ('프레임 평균 HSV S', 'frame', 'mean_s'),
        ('프레임 평균 V', 'frame', 'mean_v'),
        ('p5 V (검정 크러시)', 'frame', 'p5_v'),
        ('해역 RGB', 'sea', 'hex'),
        ('바깥 육지 RGB', 'land_out', 'hex'),
        ('필 채도 S', 'subject', 'subject_s'),
        ('필 밝기 V', 'subject', 'fill_value'),
        ('필 실제 RGB', 'subject', 'fill_hex'),
        ('subject/outside 채도비', 'subject', 'contrast'),
        ('필 면적 비율(red_frac)', 'frame', 'red_frac'),
        ('흰 테두리 두께 px', 'outline_px', None),
    ]

    def cell(m, grp, key):
        if key is None:
            return str(m.get(grp, '-'))
        return str((m.get(grp) or {}).get(key, '-'))

    _label(d, (pad, y1), '실측 (1080×1920 스틸)', 21, (255, 255, 255))
    yy = y1 + 32
    colx = [pad + 300 + i * (CW + pad) for i in range(ncol)]
    for name, grp, key in rows:
        _label(d, (pad, yy), name, 17, (168, 174, 184))
        for cx, mk in zip(colx, ('f0121', 'ref', 'base', 'new')):
            _label(d, (cx, yy), cell(metrics[mk], grp, key), 17, (235, 235, 240), kr=False)
        yy += 27

    # medallion row
    y2 = yy + 16
    _label(d, (pad, y2), '메달리온 — REF는 누끼 버스트를 붉은 판 위에 얹는다 / 테·상반신 크롭·하단 네임 필', 21, (255, 255, 255))
    y3 = y2 + 36
    mheads = ['REF f_0121', '기존 (원형+두꺼운 붉은 테)', '개선 v10.1 (컷아웃)']
    MW = 270
    x0 = pad
    for i, (head, im) in enumerate(zip(mheads, [ref_medal, stored_medal, new_medal])):
        sc = MW / max(im.size)
        im2 = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.LANCZOS)
        x = x0 + i * (CW + pad) + (CW - im2.width) // 2
        sheet.paste(im2, (x, y3))
        _label(d, (x0 + i * (CW + pad), y3 + MW + 6), head, 16, (255, 236, 150), kr=True)

    y4 = y3 + MW + 38
    keys = ['border_w', 'face_top', 'face_bot', 'face_cy', 'size_w', 'pill_dy']
    for tag, key in (('REF ', 'ref'), ('기존', 'base'), ('개선', 'new')):
        mm = (metrics.get(key) or {}).get('medallion') or {}
        txt = '  '.join(f'{k}={mm.get(k, 0):.3f}' for k in keys)
        _label(d, (pad, y4), f'{tag} {txt}', 16, (225, 228, 234), kr=True)
        y4 += 21
    sp = metrics.get('v10_spec') or {}
    _label(d, (pad, y4),
           'v10.1 규격(스프라이트 %dpx): 붉은 판 비율 %.1f%%  버스트 top %.1f%%/bottom %.1f%%  네임 필 겹침 %.1f%%'
           % (sp.get('d_px', 0), sp.get('field_frac', 0) * 100, sp.get('head_top', 0) * 100,
              sp.get('head_bottom', 0) * 100, sp.get('pill_overlap', 0) * 100),
           17, (190, 200, 214), kr=True)
    y4 += 25
    # the bust runs behind the name pill, so "bottom" is where the pill starts
    ok_cut = (sp.get('field_frac', 0) >= 0.25 and sp.get('head_top', 1) <= 0.22
              and sp.get('head_bottom', 0) >= (sp.get('pill_top', 1) - 0.03)
              and sp.get('pill_overlap', 0) >= 0.10)
    _label(d, (pad, y4),
           '누끼 판정: %s  (붉은 판 노출 ≥25%% · 버스트 top≤22%% · bottom≥필 상단-3%% · 필 겹침≥10%%)'
           % ('통과' if ok_cut else '미달'), 18, (140, 230, 150) if ok_cut else (255, 170, 120))
    y4 += 25
    st = metrics.get('stack') or {}
    gap = st.get('label_grid_gap')
    _label(d, (pad, y4),
           '스택: 국가명→그리드 간격 %s px (%s) · 그리드 하단→캡션 상한 여유 %s px · 겹침 %s'
           % (gap, 'OK' if (gap or 0) >= 12 else '겹침', st.get('grid_bottom_vs_capgap'),
              '없음' if (gap or 0) >= 12 else '있음'),
           18, (140, 230, 150) if (gap or 0) >= 12 else (255, 140, 120))
    y4 += 25
    rd = metrics.get('ref_diff') or {}
    bad = rd.get('blocking_shape') or []
    if bad:
        _label(d, (pad, y4),
               'REF_DIFF(형태) blocking %d건: %s' % (len(bad), ', '.join(b[0] for b in bad)),
               16, (220, 190, 140))
        y4 += 21
    else:
        _label(d, (pad, y4), 'REF_DIFF(형태) blocking 0건', 16, (140, 230, 150))
        y4 += 21
    sea = metrics.get('sea_detail') or {}
    _label(d, (pad, y4),
           '해역 요철(휘도 표준편차): REF %.1f / 기존 %.1f / 개선 %.1f — NE2 4096 판을 34° 카메라에서 5배 확대해 남은 한계'
           % (sea.get('ref', 0), sea.get('base', 0), sea.get('new', 0)),
           16, (220, 190, 140) if (sea.get('new') or 0) < 3 else (140, 230, 150))
    y4 += 21

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=94)
    return out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='/workspace/downloads/module_stage1_v2_compare.png')
    ap.add_argument('--still', default='/workspace/downloads/module_stage1_v2_still.png')
    ap.add_argument('--metrics', default=str(QA / 'stage1_v10_metrics.json'))
    args = ap.parse_args()

    new, cam, el = render_v10(6.8)
    Path(args.still).parent.mkdir(parents=True, exist_ok=True)
    new.save(args.still)

    ref_hook = Image.open(REF_HOOK)
    stored = Image.open(STORED)
    ref_f0121 = Image.open(ICON_SHEET).convert('RGB').crop(REF_PANEL_BOX)
    jp = boundary.country_rings('Japan')

    metrics = {'f0121': colour_metrics(ref_f0121),
               'ref': colour_metrics(ref_hook), 'base': colour_metrics(stored),
               'new': colour_metrics(new)}
    metrics['new']['outline_px'] = outline_px(new, cam, jp)
    metrics['stack'] = stack_report(el)

    m_ref, ref_crop = medal_metrics(Image.open(ICON_SHEET), REF_MEDAL_BOX, up=5)
    m_base, base_crop = medal_metrics(stored, STORED_MEDAL_BOX)
    m_new, new_crop = medal_metrics(new, OUR_MEDAL_BOX)
    metrics['v10_spec'] = medallion_spec(_sprite())
    metrics['ref']['medallion'] = m_ref
    metrics['base']['medallion'] = m_base
    metrics['new']['medallion'] = m_new

    bad, nums = ref_diff.compare(m_ref, m_new)
    # The two crops carry different backgrounds (a downscaled Esri frame vs our
    # plate), so ref_diff's country-centroid offset and the absolute cx/cy of
    # the detected disc are not comparable; the shape keys are. Position is
    # reported separately below as a full-frame fraction.
    SHAPE_KEYS = {'border_w', 'face_top', 'face_bot', 'face_cy', 'size_w', 'pill_dy', 'label_dy'}
    shape_bad = [b for b in bad if b[0] in SHAPE_KEYS]
    metrics['ref_diff'] = {
        'bad': [[b[0], b[1], b[2], None if b[3] is None else round(float(b[3]), 4), b[4]] for b in bad],
        'blocking_shape': [[b[0], b[1], b[2], None if b[3] is None else round(float(b[3]), 4), b[4]]
                           for b in shape_bad],
        'compare': nums,
        'position': {
            'ref': list(REF_MEDAL_CENTER), 'ours': [V10_ANCHORS['medal'][0], V10_ANCHORS['medal'][1]],
        },
    }
    Path(args.metrics).write_text(json.dumps(metrics, indent=2))
    print(json.dumps({'ref': metrics['ref'], 'new': metrics['new'], 'stack': metrics['stack'],
                      'v10_spec': metrics['v10_spec'],
                      'ref_diff_bad': metrics['ref_diff']['bad']}, indent=2)[:6000])
    metrics['sea_detail'] = {'ref': _sea_std(ref_f0121), 'base': _sea_std(stored),
                             'new': _sea_std(new)}
    out = build_sheet(ref_f0121, ref_hook, stored, new, ref_crop, base_crop, new_crop,
                      metrics, Path(args.out))
    print('sheet', out)


if __name__ == '__main__':
    main()
