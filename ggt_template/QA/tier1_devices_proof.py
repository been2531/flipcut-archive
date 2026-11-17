#!/usr/bin/env python3
"""Proof sheet for the ten-million-view tier-1 devices (stills only, no MP4).

    python3 QA/tier1_devices_proof.py \
        --out /workspace/downloads/ggt_tier1_devices_sheet.png

Every map panel is a real frame from `modules.demo_render.render_still` — the
same drawers the episode renderer calls — on a camera that shows the reference's
own geography (Spain for the hatch, the Bering strait for the measure, the
Caspian for the strike …). The number next to each label is read off the element
that drew the frame (`_hatch_cover`, `_measure_px`, `_pic_fill`, `_rank_txt`,
`_emph_w`, `_label_box` …), not typed in.

The last panels are the opening rhythm: the 0.2/0.9/1.7/2.7 s frames of the
`opening_hook` preset, the projected camera path at those instants (centre +
hd, with the per-hop pan/zoom that CAM_SMOOTH measures), and the 82 s rhythm
budget drawn from the compiled plan (`QA/tier1_80s_story.json`).

`--json` (default: next to the sheet) keeps every measurement so a later run can
diff them.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from modules.core import (W, H, plan_glides, pose_at, collect_reacts, Cam,  # noqa: E402
                          _move_need)
from modules.demo_render import render_still  # noqa: E402
from modules import boundary, extras  # noqa: E402
from modules import refdevices as rd  # noqa: E402
from modules.story import compile_story, format_report, format_of  # noqa: E402


def _font(sz, serif=False):
    names = (('PlayfairDisplay-Bold.ttf',) if serif else
             ('Montserrat-Bold.ttf', 'PlayfairDisplay-Bold.ttf'))
    for n in names:
        p = ROOT / 'assets' / 'fonts' / n
        if p.is_file():
            return ImageFont.truetype(str(p), sz)
    return ImageFont.load_default()


def _cam(lon, lat, hd, total=10.0, drift=False):
    """A still camera: one pose, no synthetic hook zoom (t=0 pose = the pose)."""
    return plan_glides([(0.0, lon, lat, hd)], total)


def _still(lon, lat, hd, elements, t, total=10.0):
    keys, holds = _cam(lon, lat, hd, total)
    return render_still(keys, holds, elements, t)


def _tot(v):
    return round(float(v), 3)


def build_sheet_panels():
    out = []

    # 1. HatchedFill — Spain 0.84 s (orange diagonal hatch + white outline)
    el = []
    sp = rd.HatchedFill('Spain', 0.0, 10.0, col=(214, 118, 42), spacing=20, width=3,
                        angle=45, alpha=0.58, outline_w=6, host=el)
    extras.MapLabel('SPAIN', -3.7, 40.4, 0.2, 10.0, fs=76, style='text',
                    col=(255, 255, 255), stroke=0, host=el)
    fr, _c = _still(-3.4, 40.0, 19.0, el, 3.0)
    out.append(('1  HatchedFill — Spain', 'ref f3DnZlduEoE 0.84s: orange hatch + white outline',
                fr, dict(angle=int(sp['angle']), spacing=sp['spacing'],
                         width=sp['width'], cover_pct=round(float(sp.get('_hatch_cover') or 0) * 100, 1))))

    # 2. Three hatched countries on the dark plate — Spain 10.0 s
    el = []
    rd.PlateStyle('dark', 0.0, 10.0, host=el)
    for name, col in (('Spain', (214, 118, 42)), ('France', (46, 86, 168)),
                      ('Portugal', (36, 138, 80))):
        rd.HatchedFill(name, 0.0, 10.0, col=col, spacing=18, width=3, angle=45,
                       alpha=0.62, outline_w=4, host=el)
    extras.CountUp(5, 0.0, 10.0, suffix='', fs=180, col=rd.ACCENT_YELLOW,
                   xy=(W * 0.50, H * 0.30), host=el)
    fr, _c = _still(-1.5, 43.5, 15.0, el, 3.0)
    plate = el[0]
    out.append(('2  HatchedFill on dark plate',
                'ref f3DnZlduEoE 10.0s: 3 hatched countries, night plate, yellow figure',
                fr, dict(plate=f"Δ{float(plate.get('_plate_delta') or 0):.0f}",
                         mean_v=round(float(plate.get('_plate_mean_v') or 0), 2),
                         fills=3)))

    # 3-4. CountUpPictogram — 80% Line 0.6 s → 2.7 s
    el = []
    pic = rd.CountUpPictogram(27, 0.0, 10.0, unit='%', label='live east of the line',
                              icon='person', n=10, fs=190, xy=(W * 0.32, H * 0.30),
                              icon_px=96, tick=2.4, host=el)
    f_a, _c = _still(-96.0, 39.0, 26.0, el, 0.7)
    m_a = dict(shown=int(pic.get('_pic_shown') or 0), filled=int(pic.get('_pic_fill') or 0),
               row_pct=round((pic['_row_box'][2] - pic['_row_box'][0]) / W * 100, 1))
    f_b, _c = _still(-96.0, 39.0, 26.0, el, 2.6)
    m_b = dict(shown=int(pic.get('_pic_shown') or 0), filled=int(pic.get('_pic_fill') or 0))
    out.append(('3  CountUpPictogram 0.7 s',
                'ref p5DfhG_DKSk 0.6s: cyan figure over ten silhouettes (assets/icons/silhouette)',
                f_a, m_a))
    out.append(('4  CountUpPictogram 2.6 s', 'same element after the count-up (80% Line 2.71s)',
                f_b, m_b))

    # 5. StrikethroughLabel — Caspian 2.75 s
    el = []
    st = rd.StrikethroughLabel('Caspian Sea', 50.6, 41.9, 0.0, 10.0, fs=78,
                               strike_word='Sea', glow=20, host=el)
    fr, _c = _still(50.6, 42.2, 13.0, el, 1.6)
    out.append(('5  StrikethroughLabel', 'ref xGmyqt_Ild0 2.75s: red stroke through "Sea"',
                fr, dict(word=st['strike_word'], w=st['strike_w'],
                         frac_pct=round(float(st.get('_strike_frac') or 0) * 100, 1))))

    # 6. MeasureArrow — 27 Years 55.1 s (Bering strait)
    el = []
    ma = rd.MeasureArrow((-168.09, 65.60), (-169.66, 66.08), 0.0, 10.0, text='auto',
                         w=7, head=34, label_fs=56, host=el)
    fr, _c = _still(-168.88, 65.84, 2.4, el, 3.0)
    out.append(('6  MeasureArrow',
                'ref mtXDt-TJht4 55.1s: white double arrow + distance; Bering strait capes',
                fr, dict(km=round(float(ma.get('_measure_km') or 0), 1),
                         px=round(float(ma.get('_measure_px') or 0), 0),
                         ang=round(float(ma.get('_measure_ang') or 0), 0))))

    # 7-8. RankBadge — Brazil 0.9 s → 2.7 s
    el = []
    rb = rd.RankBadge(1, lon=-52.0, lat=-10.0, a=0.0, b=10.0, fs=74, leader_px=86,
                      swaps=[{'t': 3.0, 'rank': 5}], host=el)
    extras.CountryFill('Brazil', 0.0, 10.0, mode='tint', alpha=0.5,
                       col=(52, 190, 66), host=el)
    f_a, _c = _still(-52.0, -11.0, 17.0, el, 1.4)
    m_a = dict(txt=rb.get('_rank_txt'), leader=round(float(rb.get('_rank_leader') or 0), 0))
    f_b, _c = _still(-52.0, -11.0, 17.0, el, 4.2)
    out.append(('7  RankBadge #1', 'ref _t8ujQL3xnY 0.93s: yellow "#1" + leader on the land',
                f_a, m_a))
    out.append(('8  RankBadge #5', 'same badge after the swap at 3.0 s (ref 2.74s)',
                f_b, dict(txt=rb.get('_rank_txt'))))

    # 9. KineticEmphasis — Spain 1.65 s "NOT"
    el = []
    rd.HatchedFill('Spain', 0.0, 10.0, col=(214, 118, 42), spacing=20, width=3,
                   angle=45, alpha=0.5, outline_w=5, host=el)
    em = rd.KineticEmphasis('NOT', 0.0, 10.0, xy=(W * 0.44, H * 0.30), fs=250,
                            role='no', rotate=-9, sub='as simple as it looks',
                            sub_fs=64, host=el)
    fr, _c = _still(-3.4, 40.2, 17.0, el, 2.4)
    out.append(('9  KineticEmphasis', 'ref f3DnZlduEoE 1.65s: oversized red "NOT" + white sub-line',
                fr, dict(role=em['role'], fs=em['rows'][0]['fs'],
                         w_pct=round(float(em.get('_emph_w') or 0) * 100, 0))))

    # 10. HexInset — 27 Years 0.2 s
    el = []
    hx = rd.HexInset('hirohito_emperor_showa_1928.jpg', 0.0, 10.0, w=470,
                     xy=(W * 0.5, H * 0.44), host=el)
    fr, _c = _still(-169.0, 65.8, 6.0, el, 1.2)
    out.append(('10  HexInset', 'ref mtXDt-TJht4 0.2s: hexagon portrait, thick white border, shadow',
                fr, dict(w=int(hx['w']), border=int(hx['frame']), shape=hx['shape'])))

    # 11. LeaderLabel — Diomede 28.1 s
    el = []
    ll = rd.LeaderLabel('Diomede', -168.79, 65.75, 0.0, 10.0, dy=-150, fs=92, host=el)
    fr, _c = _still(-168.79, 65.78, 1.4, el, 1.6)
    out.append(('11  LeaderLabel', 'ref kBR3Wi-fmns 28.1s: white name + hairline leader + dot',
                fr, dict(leader_px=round(float(ll.get('_leader_len') or 0), 0), fs=ll['fs'])))

    # 12. dark plate alone
    el = []
    pl = rd.PlateStyle('dark', 0.0, 10.0, host=el)
    fr, _c = _still(10.0, 46.0, 12.0, el, 2.0)
    out.append(('12  PlateStyle dark', 'ref f3DnZlduEoE 10.0s: near-black plate, grey coast',
                fr, dict(delta=round(float(pl.get('_plate_delta') or 0), 1),
                         mean_v=round(float(pl.get('_plate_mean_v') or 0), 2))))

    # 13-16. the 0–3 s opening, 0.2 / 0.9 / 1.7 / 2.7 s
    doc = json.loads((ROOT / 'QA' / 'tier1_80s_story.json').read_text())
    plan = compile_story(doc)
    keys, holds = plan['cam_keys'], set(plan['holds'])
    els = plan['elements']
    reacts = collect_reacts(els)
    shots = [0.2, 0.9, 1.7, 2.7]
    traj = []
    for t in shots:
        lon, lat, hd, _rot = pose_at(t, keys, holds, reacts)
        traj.append(dict(t=t, lon=_tot(lon), lat=_tot(lat), hd=_tot(hd)))
    for i, t in enumerate(shots):
        fr, cam = render_still(keys, holds, els, t)
        m = dict(t=f'{t}s', lon=traj[i]['lon'], lat=traj[i]['lat'], hd=traj[i]['hd'])
        if i:
            pan_h, zf, _n = _move_need(traj[i - 1]['lon'], traj[i - 1]['lat'],
                                       traj[i - 1]['hd'], traj[i]['lon'],
                                       traj[i]['lat'], traj[i]['hd'])
            m['pan'] = f'{pan_h:.2f}H'
            m['zoom'] = f'{math.exp(zf):.2f}x'
        out.append((f'{13 + i}  Hook {t}s', 'ref ulmKClgP85g 0.21/0.84/1.66/2.61s rhythm', fr, m))
    return out, plan, traj


def _diagram_trajectory(traj, w=1080, h=1242):
    """Camera centre at 0.2/0.9/1.7/2.7 s + the numbers the gates measure."""
    im = Image.new('RGB', (w, h), (22, 25, 30))
    d = ImageDraw.Draw(im)
    f = _font(44)
    fs = _font(34)
    lons = [p['lon'] for p in traj]
    lats = [p['lat'] for p in traj]
    span_lon = (max(lons) - min(lons)) or 1e-3
    span_lat = (max(lats) - min(lats)) or 1e-3
    pad = 120
    top, bottom = 120, 470
    def xy(lon, lat):
        x = pad + (max(lons) - lon) / span_lon * (w - 2 * pad)
        y = top + (max(lats) - lat) / span_lat * (h - top - bottom)
        return x, y
    pts = [xy(p['lon'], p['lat']) for p in traj]
    d.line(pts, fill=(120, 200, 255), width=6)
    for i, (p, pt) in enumerate(zip(traj, pts)):
        r = 14 + i * 3
        d.ellipse([pt[0] - r, pt[1] - r, pt[0] + r, pt[1] + r],
                  fill=(255, 196, 0) if i < 3 else (255, 96, 72))
        d.text((pt[0] + 22, pt[1] - 18), f"{p['t']}s", font=fs, fill=(235, 240, 245))
    d.text((pad, 34), 'camera centre 0.2 → 2.7 s (frame space)', font=f,
           fill=(240, 236, 228))
    y = h - bottom + 60
    d.text((pad, y), 't      lon       lat      hd      pan     zoom', font=fs,
           fill=(150, 200, 230))
    prev = None
    for p in traj:
        pan = zoom = ''
        if prev:
            ph, zf, _n = _move_need(prev['lon'], prev['lat'], prev['hd'],
                                    p['lon'], p['lat'], p['hd'])
            pan, zoom = f"{ph:.2f}H", f"{math.exp(zf):.2f}x"
        d.text((pad, y + 46 + 40 * traj.index(p)),
               f"{p['t']:.1f}   {p['lon']:.3f}  {p['lat']:.3f}  {p['hd']:.2f}   "
               f"{pan:>6}  {zoom:>6}", font=fs, fill=(225, 232, 240))
        prev = p
    return im


def _diagram_budget(plan, w=1080, h=1242):
    """The 82 s rhythm budget of the compiled demo: plates, hook window, loop tail."""
    total = float(plan['total'])
    fr = plan.get('format_report') or format_report(total, format_of(total))
    im = Image.new('RGB', (w, h), (22, 25, 30))
    d = ImageDraw.Draw(im)
    f = _font(44)
    fs = _font(32)
    x0, x1 = 90, w - 60
    def X(t):
        return x0 + (float(t) / total) * (x1 - x0)
    d.text((x0, 34), '82 s rhythm budget (compiled plan)', font=f, fill=(240, 236, 228))
    lo, hi = fr['band']
    d.text((x0, 96), f"target band {lo:.0f}–{hi:.0f}s · ideal {fr['ideal']:.0f}s · "
                     f"total {fr['total']:.1f}s", font=fs, fill=(150, 200, 170))
    row = 210
    plates = [e for e in plan['elements'] if e.get('kind') == 'factory_plate']
    cols = {'sepia': (196, 164, 86), 'dark': (120, 126, 138), 'blueprint': (70, 110, 160),
            'sand': (214, 196, 150)}
    for e in sorted(plates, key=lambda x: float(x['a'])):
        st = str(e.get('style'))
        a, b = float(e['a']), float(e['b'])
        d.rectangle([X(a), row, X(b), row + 44], fill=cols.get(st, (120, 120, 120)))
        d.text((X(a) + 8, row - 46), st, font=fs, fill=(235, 240, 245))
    d.text((x0, row + 62), 'plate windows (cross-faded)', font=fs, fill=(180, 188, 198))
    y = row + 190
    d.line([(x0, y), (x1, y)], fill=(120, 130, 140), width=3)
    for t in range(0, int(total) + 1, 10):
        d.line([(X(t), y - 8), (X(t), y + 8)], fill=(140, 150, 160), width=2)
        d.text((X(t) - 16, y + 16), str(t), font=fs, fill=(170, 178, 188))
    d.rectangle([X(0), y + 120, X(3.0), y + 170], fill=(53, 208, 232))
    d.text((X(3.0) + 20, y + 130), 'hook 0–3 s', font=fs, fill=(235, 240, 245))
    d.text((X(0), y + 190), '0.0 s caption · 2–4 camera moves · 1 off-map device',
           font=fs, fill=(160, 210, 230))
    d.rectangle([X(total - fr['loop_tail']), y + 250, X(total), y + 300], fill=(255, 196, 0))
    d.text((X(total - fr['loop_tail']) - 12, y + 312),
           f"loop / punchline {fr['loop_tail']:.0f}s", font=fs, fill=(235, 240, 245))
    d.text((X(0), y + 390), f"plate changes {len(plates)} · format {fr['format']} ({fr['where']})",
           font=fs, fill=(150, 200, 170))
    return im


def _fit_panel(img, bg=(20, 22, 26)):
    """Centre a diagram on a 16:9-portrait canvas so the sheet keeps one aspect."""
    if abs(img.width / img.height - W / H) < 0.02:
        return img.resize((W, H), Image.LANCZOS)
    canvas = Image.new('RGB', (W, H), bg)
    k = min(W / img.width, H / img.height)
    im = img.resize((max(1, int(img.width * k)), max(1, int(img.height * k))), Image.LANCZOS)
    canvas.paste(im, ((W - im.width) // 2, (H - im.height) // 2))
    return canvas


def compose(panels, out_path, thumb_w=330, cols=4):
    pad, lab_h, head = 14, 96, 100
    th = int(thumb_w * H / W)
    rows = (len(panels) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * (thumb_w + pad) + pad,
                              head + rows * (th + lab_h + pad) + pad), (20, 22, 26))
    d = ImageDraw.Draw(sheet)
    f_head = _font(30)
    f_lab = _font(20)
    f_note = _font(15)
    d.text((pad, 16), 'GeoGlobeTales tier-1 devices — ten-million-view set (real stills)',
           font=f_head, fill=(240, 236, 228))
    d.text((pad, 52), 'ggt_template · modules/refdevices.py · rendered by demo_render.render_still · '
                      'stills only, no MP4', font=f_note, fill=(150, 160, 170))
    d.text((pad, 72), 'evidence: work/ggt_deep_channel_bible.md §3/§5 · frames work/ggt_deep_analysis/frames/',
           font=f_note, fill=(120, 130, 140))

    def clip(text, font, width):
        t = str(text)
        if d.textlength(t, font=font) <= width:
            return t
        while t and d.textlength(t + '…', font=font) > width:
            t = t[:-1]
        return t + '…'

    for i, (title, note, frame, meas) in enumerate(panels):
        r, c = divmod(i, cols)
        x = pad + c * (thumb_w + pad)
        y = head + r * (th + lab_h + pad)
        sheet.paste(frame.resize((thumb_w, th), Image.LANCZOS), (x, y))
        d.rectangle([x, y, x + thumb_w - 1, y + th - 1], outline=(60, 66, 74))
        d.text((x, y + th + 5), clip(title, f_lab, thumb_w), font=f_lab, fill=(245, 242, 235))
        d.text((x, y + th + 28), clip(note, f_note, thumb_w), font=f_note, fill=(168, 176, 186))
        if meas:
            line1 = ' '.join(f'{k}={v}' for k, v in list(meas.items())[:3])
            line2 = ' '.join(f'{k}={v}' for k, v in list(meas.items())[3:])
            d.text((x, y + th + 48), clip(line1, f_note, thumb_w), font=f_note, fill=(120, 200, 170))
            if line2:
                d.text((x, y + th + 66), clip(line2, f_note, thumb_w), font=f_note,
                       fill=(120, 200, 170))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)
    return out_path


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='/workspace/downloads/ggt_tier1_devices_sheet.png')
    ap.add_argument('--json', default=None)
    a = ap.parse_args(argv)
    panels, plan, traj = build_sheet_panels()
    # diagram panels: camera path + the 82 s budget (drawn, and labelled as diagrams)
    traj_img = _fit_panel(_diagram_trajectory(traj))
    budget_img = _fit_panel(_diagram_budget(plan))
    panels.append(('17  Camera path 0.2→2.7 s',
                   'centre + hd per shot; pan/zoom per hop from the compiled plan',
                   traj_img, {}))
    panels.append(('18  82 s rhythm budget',
                   'plates, hook window and loop tail of QA/tier1_80s_story.json',
                   budget_img, dict(total=plan['total'],
                                    plates=len([e for e in plan['elements']
                                                if e.get('kind') == 'factory_plate']))))
    out = Path(a.out)
    compose(panels, out)
    jp = Path(a.json) if a.json else out.with_suffix('.json')
    jp.write_text(json.dumps(dict(
        panels=[dict(title=t, note=n, meas=m) for t, n, _f, m in panels],
        trajectory=traj,
        format=plan.get('format_report'),
        plan_total=plan.get('total'),
        cam_keys=[[round(x, 3) for x in k] for k in plan['cam_keys']],
        holds=sorted(plan['holds']),
    ), indent=2, default=str))
    print(f'sheet  {out}')
    print(f'json   {jp}')
    print(f'panels {len(panels)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
