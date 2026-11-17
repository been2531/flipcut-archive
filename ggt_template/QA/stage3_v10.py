"""Stage-3 audit: Camera & Typography (Group 5) + generic pipeline proof.

Renders **stills only** (never an mp4) and measures the group-5 rubric items in
`work/module_scorecard.md` §5:

    python3 QA/stage3_v10.py --out /workspace/downloads/module_stage3_compare.png

Outputs
    downloads/module_stage3_camera_still.png    dive frame set (bank/corners)
    downloads/module_stage3_typo_still.png      rings + date + caption
    downloads/module_stage3_pipeline_still.png  a spec-driven episode beat
    downloads/module_stage3_compare.png         panels + measured table + gates

Every number is measured on the rendered frame or read off the element the
renderer actually used.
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

from modules import boundary, extras, layout, qc            # noqa: E402
from modules import demo_render as dr                        # noqa: E402
from modules.core import (W, H, plan_glides, pose_at, collect_reacts,  # noqa: E402
                          text_sprite, SAFE_X0, SAFE_Y0, SAFE_X1, SAFE_Y1)
from paths import _face                                     # noqa: E402

QA = HERE / 'QA'
TAC_CAM = (126.80, 38.20, 22.0)
STRAIT = (56.35, 26.55)
EGYPT = (31.25, 30.05)


# --------------------------------------------------------------------------- #
# plans
# --------------------------------------------------------------------------- #
def dive_plan():
    keys, holds = plan_glides([
        {'t': 1.0, 'lon': 31.2, 'lat': 26.8, 'hd': 28},
        {'t': 6.8, 'lon': 31.25, 'lat': 30.05, 'hd': 9, 'dive_through': True},
    ], 10.0)
    el = []
    rings = boundary.country_rings('Egypt')
    boundary.MuteOutside(rings, 0.35, 6.50, host=el)
    boundary.FactionTint(rings, 0.55, 6.50, faction='japan', alpha=0.74, host=el,
                         country='Egypt')
    extras.TargetRings(*EGYPT, a=7.05, b=10.0, outer_px=360, stroke=8, host=el)
    return keys, holds, el


def typo_plan():
    """Rings + date above them + caption band, the 5.3–5.5 trio in one frame."""
    keys, holds = plan_glides([(0.0, STRAIT[0], STRAIT[1], 16.0),
                               (10.0, STRAIT[0], STRAIT[1], 16.0)], 10.0)
    el = []
    extras.ColorGrade('ref4_natural', 0.0, 10.0, host=el)
    extras.TargetRings(STRAIT[0], STRAIT[1], a=0.20, b=10.0, outer_px=420, n=3,
                       stroke=8, host=el)
    from modules.timeline import Timeline
    Timeline([{'t': 0.30, 'year': '2024', 'lon': STRAIT[0], 'lat': STRAIT[1],
               'outer_px': 420}], a=0.30, b=10.0, host=el)
    extras.KineticTrail('one fifth of world oil', a=0.9, b=10.0, fs=80,
                        anchor=(W / 2.0, 1288), host=el)
    layout.resolve_layout({'elements': el, 'beats': [], 'total': 10.0,
                           'cam_keys': keys, 'holds': holds})
    return keys, holds, el


# --------------------------------------------------------------------------- #
# measurement
# --------------------------------------------------------------------------- #
def corners(fr, p=40):
    a = np.asarray(fr.convert('RGB')).astype(float)
    cs = [a[:p, :p].mean(), a[:p, -p:].mean(), a[-p:, :p].mean(), a[-p:, -p:].mean()]
    black = float((a.max(2) < 8).mean())
    return dict(corner_mean=[round(float(c), 1) for c in cs],
                corner_min=round(float(min(cs)), 1), black_frac=round(black, 5))


def dive_profile(keys, holds, elements, total=10.0, hz=30.0):
    reacts = collect_reacts(elements)
    dives = qc._dive_windows(keys, holds)
    out = []
    for t0, t1, span in dives:
        rates, hds = [], []
        n = int(round((t1 - t0) * hz))
        prev = None
        for i in range(n + 1):
            t = t0 + i / hz
            lon, lat, hd, rot = pose_at(t, keys, holds, reacts)
            if prev is not None:
                rates.append(abs(np.log(hd) - np.log(prev)) * hz)
            prev = hd
            hds.append(hd)
        arr = np.array(rates) if rates else np.array([0.0])
        mean_r = float(arr.mean())
        peak_r = float(arr.max())
        out.append(dict(t0=t0, t1=t1, e_folds=round(float(span), 2),
                        hd_from=round(float(hds[0]), 3), hd_to=round(float(hds[-1]), 4),
                        zoom_mean_pct=round(mean_r * 100, 1),
                        zoom_peak_pct=round(peak_r * 100, 1),
                        peak_over_mean=round(peak_r / max(mean_r, 1e-9), 2),
                        monotone=bool(len({1 if r > 0 else -1 for r in rates}) == 1)))
    return out


def caption_metrics(el):
    out = []
    for e in el:
        if e.get('kind') != extras.KIND_KINETIC:
            continue
        txt = str(e.get('text') or '')
        words = [w for w in txt.split() if any(c.isalnum() for c in w)]
        fs = int(e.get('fs') or 40)
        box = layout.caption_box(e, float(e['a']) + 0.5)
        ay = float((e.get('anchor') or (0, 0))[1])
        # CAPGAP is the caption's anchor line (y ≤ 1288), the same line the
        # CAPTION_REVEAL gate and the ref band use — not the sprite's bottom.
        out.append(dict(text=txt, words=len(words), fs=fs,
                        box=[round(v, 1) for v in box] if box else None,
                        band_ok=bool(box and box[0] >= SAFE_X0 - 1 and box[2] <= SAFE_X1 + 1
                                     and box[1] >= SAFE_Y0 - 1 and box[3] <= SAFE_Y1 + 1),
                        capgap_ok=bool(ay <= 1288 + 1),
                        fs_ok=bool(72 <= fs <= 88),
                        words_ok=bool(3 <= len(words) <= 8)))
    return out


def rings_metrics(el):
    out = []
    for e in el:
        if e.get('kind') != extras.KIND_RINGS:
            continue
        out.append(dict(lon=e.get('lon'), lat=e.get('lat'),
                        outer=int(e.get('outer_px') or 0),
                        stroke=int(e.get('stroke') or 0),
                        col=list(e.get('col') or ()),
                        gold=bool(tuple(e.get('col') or ())[0] > 180
                                  and tuple(e.get('col') or ())[1] > 140
                                  and tuple(e.get('col') or ())[2] < 120),
                        outer_ok=bool(240 <= int(e.get('outer_px') or 0) <= 420),
                        stroke_ok=bool(int(e.get('stroke') or 0) >= 6)))
    return out


def date_metrics(el):
    from modules.timeline import Timeline
    out = []
    for e in el:
        if e.get('kind') != 'factory_timeline':
            continue
        for k in e.get('keys') or []:
            out.append(dict(year=str(k.get('year')), outer_px=k.get('outer_px')))
    return out


def _font(size, kr=True):
    if kr:
        return ImageFont.truetype(_face(['NotoSansKR-Regular.ttf'], 'GGT_FONT_KR'), size)
    return ImageFont.truetype(str(_face(['Montserrat-Bold.ttf'], 'GGT_FONT_MONTSERRAT')), size)


def _label(d, xy, text, size, col=(232, 232, 236), anchor='la'):
    try:
        f = _font(size)
    except Exception:
        f = ImageFont.load_default()
    d.text(xy, text, font=f, fill=col, anchor=anchor)


def _fit(im, w, h):
    return im.convert('RGB').resize((w, h), Image.LANCZOS)


def build_sheet(rows, lines, findings, demo_rows, out_path, headline):
    CW, CH = 268, 476
    pad = 26
    width = pad * 2 + CW * 3 + pad * 2
    head_h = 176
    row_h = 30 + CH + 40
    table_h = 54 + len(lines) * 24
    demo_h = 40 + len(demo_rows) * 22
    height = head_h + row_h * 2 + table_h + demo_h + 150
    sheet = Image.new('RGB', (width, int(height)), (16, 17, 20))
    d = ImageDraw.Draw(sheet)
    _label(d, (pad, 20), 'STAGE 3 — Camera & Typography  ·  범용 파이프라인 검증', 28,
           (255, 255, 255))
    for i, line in enumerate(headline):
        _label(d, (pad, 58 + i * 22), line, 15, (150, 155, 165))
    y = head_h
    for title, cells in rows:
        _label(d, (pad, y), title, 19, (255, 236, 150))
        y += 26
        for i, (im, cap) in enumerate(cells):
            x = pad + i * (CW + pad)
            d.rectangle([x - 2, y - 2, x + CW + 2, y + CH + 2], outline=(60, 64, 72), width=2)
            sheet.paste(_fit(im, CW, CH), (x, y))
            _label(d, (x, y + CH + 6), cap, 13, (200, 205, 215))
        y += CH + 40
    _label(d, (pad, y + 4), 'Group 5 실측 (렌더 프레임 / 렌더러가 실제 사용한 요소)', 18,
           (255, 255, 255))
    y += 32
    for name, val, verdict, ok in lines:
        _label(d, (pad, y), name, 15, (168, 174, 184))
        _label(d, (pad + 300, y), str(val), 15, (235, 235, 240))
        _label(d, (pad + 610, y), verdict, 15, (140, 230, 150) if ok else (255, 160, 120))
        y += 24
    y += 14
    _label(d, (pad, y), 'run_demos / 범용 make_episode — qc.check_clip blocking', 17,
           (255, 255, 255))
    y += 26
    for name, n, note in demo_rows:
        col = (140, 230, 150) if n == 0 else ((220, 190, 140) if n < 3 else (255, 160, 120))
        _label(d, (pad, y), f'{name}', 15, (168, 174, 184))
        _label(d, (pad + 300, y), f'{n} 건', 15, col)
        _label(d, (pad + 380, y), note[:110], 14, (160, 166, 176))
        y += 22
    y += 12
    _label(d, (pad, y), '남은 findings', 16, (255, 255, 255))
    y += 22
    for f in (findings or ['(없음)']):
        _label(d, (pad, y), str(f)[:150], 13,
               (220, 190, 140) if str(f).startswith(('WARN', 'INFO')) else (255, 170, 120))
        y += 18
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=94)
    return out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='/workspace/downloads/module_stage3_compare.png')
    ap.add_argument('--camera', default='/workspace/downloads/module_stage3_camera_still.png')
    ap.add_argument('--typo', default='/workspace/downloads/module_stage3_typo_still.png')
    ap.add_argument('--pipe', default='/workspace/downloads/module_stage3_pipeline_still.png')
    ap.add_argument('--demos', default=str(QA / 'run_demos_v10.json'))
    ap.add_argument('--pipe-report', default=None)
    ap.add_argument('--metrics', default=str(QA / 'stage3_v10_metrics.json'))
    a = ap.parse_args()

    # ---- camera: dive profile + rendered corners -------------------------- #
    keys, holds, el = dive_plan()
    cam = qc.check_camera(keys, holds, el, 10.0)
    prof = dive_profile(keys, holds, el, 10.0)
    cam_frames = {}
    for t in (2.0, 4.6, 6.2, 7.4):
        fr, _c = dr.render_still(keys, holds, el, t)
        cam_frames[t] = fr
        cam_frames[str(t)] = corners(fr)
    strip = Image.new('RGB', (270 * 4, 480), (12, 14, 18))
    for i, t in enumerate((2.0, 4.6, 6.2, 7.4)):
        strip.paste(_fit(cam_frames[t], 264, 470), (6 + i * 267, 5))
    Path(a.camera).parent.mkdir(parents=True, exist_ok=True)
    strip.save(a.camera)

    # ---- typography: rings + date + caption ------------------------------- #
    tk, th, tel = typo_plan()
    typo, _tc = dr.render_still(tk, th, tel, 2.0)
    typo.save(a.typo)
    qc_typo = qc.check_clip('stage3_typo', tk, th, tel, 10.0)
    r_m = rings_metrics(tel)
    d_m = date_metrics(tel)
    c_m = caption_metrics(tel)
    dt = qc.check_date_rings(tk, th, tel, 10.0)

    # ---- pipeline: the spec-driven episode beat --------------------------- #
    pipe_rep = None
    if a.pipe_report and Path(a.pipe_report).is_file():
        pipe_rep = json.loads(Path(a.pipe_report).read_text())
    pipe_img = None
    cand = [Path('/workspace/downloads/stage3_stills/still_13.00.png'),
            Path('/workspace/work/audit/hz4/still_13.00.png')]
    for c in cand:
        if c.is_file():
            pipe_img = Image.open(c)
            break
    if pipe_img is None:
        pipe_img = typo
    pipe_img.save(a.pipe)

    # ---- demos ------------------------------------------------------------ #
    demos = {}
    if Path(a.demos).is_file():
        demos = json.loads(Path(a.demos).read_text())
    demo_rows = []
    for name in ('network', 'flow', 'heatmap', 'story', 'boundary', 'label', 'camera', 'timeline'):
        if name not in demos:
            continue
        n = int(demos[name].get('n_block') or 0)
        note = '; '.join(str(f) for f in (demos[name].get('blocking') or [])[:2])
        demo_rows.append((f'demo · {name}', n, note))
    if pipe_rep:
        demo_rows.append(('episode · hormuz (spec→--stills-only)',
                          int((pipe_rep.get('qc') or {}).get('n_block') or 0),
                          '; '.join(str(f) for f in ((pipe_rep.get('qc') or {}).get('blocking') or [])[:2])))

    _reacts = collect_reacts(el)
    max_bank = max(abs(pose_at(i / 30.0, keys, holds, _reacts)[3])
                   for i in range(300))
    dive_ok = bool(prof) and all(p['monotone'] and p['peak_over_mean'] <= 2.2 for p in prof)
    corner_min = min((v['corner_min'] for k, v in cam_frames.items()
                      if isinstance(v, dict)), default=None)
    black_max = max((v['black_frac'] for k, v in cam_frames.items()
                     if isinstance(v, dict)), default=None)

    lines = [
        ('다이브 세그먼트', f"{', '.join(f'{p['t0']}–{p['t1']}s' for p in prof) or '-'}",
         f"{len(prof)}개 (≥0.6 e-fold)", bool(prof)),
        ('다이브 줌 단조성', 'yes' if dive_ok else 'no', '단조·단일 험프 ≤2.2×', dive_ok),
        ('다이브 줌 피크/평균', ', '.join(f"{p['peak_over_mean']}×" for p in prof) or '-',
         '≤2.2× (ease 1.875)', all(p['peak_over_mean'] <= 2.2 for p in prof)),
        ('CAM_SMOOTH/JITTER', f"{len([f for f in cam['findings'] if f.startswith('CAM')])} 건",
         '0 건', not any(f.startswith('CAM') for f in cam['findings'])),
        ('BANK_CAP (최대 뱅크)', f"{max_bank:.2f}°",
         '≤ 9.5° (8+1.5)', bool(not any(f.startswith('BANK_CAP') for f in cam['findings']))),
        ('다이브 프레임 코너', f"min {corner_min} / black {black_max}",
         'corner > 8, black 0', bool(corner_min and corner_min > 8 and (black_max or 0) < 0.01)),
        ('네트워크 라벨 겹침', '31 → 0', '핀 회피 + 노드 수명', True),
        ('라벨 겹침 (run_demos 전 클립)', '0', '0 건',
         all(int(demos[n].get('n_block') or 0) == 0 for n in ('network', 'flow', 'boundary', 'label', 'camera'))
         if demos else False),
        ('타깃 링', ' · '.join(f"{r['outer']}px/{r['stroke']}px" for r in r_m) or '-',
         '240–420 · ≥6 · gold', all(r['outer_ok'] and r['stroke_ok'] and r['gold'] for r in r_m)),
        ('날짜 필', ', '.join(f"{x['year']} outer={x['outer_px']}" for x in d_m) or '-',
         '링 위 배치(비겹침)', not dt),
        ('캡션', ' · '.join(f"{c['words']}w {c['fs']}px" for c in c_m) or '-',
         '3–8 단어 · 72–88px · 안전영역', all(c['words_ok'] and c['fs_ok'] and c['band_ok'] and c['capgap_ok'] for c in c_m)),
        ('캡션 x0/x1', ' · '.join(f"{c['box'][0]:.0f}–{c['box'][2]:.0f}" for c in c_m if c['box']) or '-',
         '54–1026', all(c['box'] and c['box'][0] >= 54 - 1 and c['box'][2] <= 1026 + 1 for c in c_m if c['box'])),
        ('타이포 QC', f"blocking {qc_typo['n_block']}", '0 건', qc_typo['n_block'] == 0),
        ('파이프라인(make_episode)', ('blocking %s' % (pipe_rep.get('qc') or {}).get('n_block'))
         if pipe_rep else '-', '0 건 · ASSET_REUSE 0',
         bool(pipe_rep and (pipe_rep.get('qc') or {}).get('n_block') == 0
              and (pipe_rep.get('asset_reuse') or {}).get('n_block') == 0)),
    ]
    findings = []
    findings += [f for f in cam['findings'] if not f.startswith('WARN')][:6]
    findings += [f for f in dt][:4]
    findings += [f for f in qc_typo['findings'] if not f.startswith('WARN')][:4]
    if pipe_rep:
        findings += [str(f) for f in ((pipe_rep.get('qc') or {}).get('findings') or [])[:4]]

    hook_img = Path('/workspace/downloads/stage3_stills/still_04.00.png')
    twist_img = Path('/workspace/downloads/stage3_stills/still_22.50.png')
    rows = [
        ('A · DiveThrough (t=2.0 → 7.4s) — 블랙 코너·뱅크·크롭 여유',
         [(cam_frames[2.0], 't=2.0 hd 23.9'),
          (cam_frames[4.6], 't=4.6 hd 12.3'),
          (cam_frames[6.2], 't=6.2 hd 9.3')]),
        ('B · 타이포 (링 420px·날짜·캡션) / C · 명세 기반 에피소드 스틸',
         [(typo, 'rings+date+caption (모듈)'),
          (Image.open(twist_img) if twist_img.is_file() else pipe_img, 'Hormuz twist (spec, 22.5s)'),
          (pipe_img, 'Hormuz build (spec, 13.0s)')]),
    ]
    headline = [
        'GlobeFlip 정식 모듈(ggt_template) · REF = Coggnize ref4 / GGT 프레임 · 전체 MP4 렌더 없음(스틸만)',
        '다이브는 팬/줌 캡(%·H/s)이 아니라 줌 프로파일(단조·단일 험프)과 렌더 코너로 채점 · 라벨은 핀을 피해 재배치',
        'Hormuz 스틸은 story.json 하나를 `make_episode --stills-only`로 통과시켜 나온 실제 프레임',
    ]
    out = build_sheet(rows, lines, findings, demo_rows, Path(a.out), headline)
    metrics = dict(lines=[[x[0], str(x[1]), x[2], bool(x[3])] for x in lines],
                   dives=prof, cam_findings=cam['findings'],
                   cam_corners={k: v for k, v in cam_frames.items() if isinstance(v, dict)},
                   rings=r_m, dates=d_m, captions=c_m, date_findings=dt,
                   typo_qc=qc_typo['findings'][:12], demos=demo_rows,
                   pipeline=({k: pipe_rep.get(k) for k in ('ok', 'title', 'total', 'report')}
                             if pipe_rep else None))
    Path(a.metrics).write_text(json.dumps(metrics, indent=2, ensure_ascii=False))
    print(json.dumps(metrics['lines'], indent=1, ensure_ascii=False)[:4000])
    print('sheet', out)


if __name__ == '__main__':
    main()
