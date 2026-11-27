#!/usr/bin/env python3
"""Proof sheet for the 2026-11-15 reference devices (no MP4, stills only).

    python3 QA/hook_upgrade_proof.py \
        --out /workspace/downloads/ggt_hook_upgrade_sheet.png

Each panel is a real frame from `modules.demo_render.render_still`, i.e. the same
drawers the episode renderer calls, on a Korea-centred camera so every device is
shown against the fill/country grammar the factory actually uses. The measured
numbers next to each label come from the element that drew the frame (wordmark
width, bloom lift, plate Δ, bubble stand length …), not from the plan.

Also writes `--json` (default alongside the sheet) with those measurements so a
later run can diff them.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from modules.core import W, H, plan_glides  # noqa: E402
from modules.demo_render import render_still  # noqa: E402
from modules import boundary, extras  # noqa: E402
from modules import refdevices as rd  # noqa: E402


def _font(sz):
    for p in (ROOT / 'assets' / 'fonts' / 'Montserrat-Bold.ttf',
              Path('/workspace/research/fonts/Montserrat-Bold.ttf'),
              ROOT / 'assets' / 'fonts' / 'PlayfairDisplay-Bold.ttf'):
        if p.is_file():
            return ImageFont.truetype(str(p), sz)
    return ImageFont.load_default()


def _cam(hd_from, hd_to, lon=127.2, lat=38.0, total=10.0):
    return plan_glides([(0.5, lon, lat, hd_from), (8.0, lon, lat, hd_to)], total)


def _korea_fill(host, t0=0.10, t1=10.0, alpha=0.72):
    boundary.FactionTint(boundary.country_rings('North Korea'), t0, t1, faction='red',
                         alpha=alpha, border_pins=False, host=host, country='North Korea')


def build():
    """Return [(title, note, frame, measurements)] — one entry per panel."""
    out = []

    # 1-2. wordmark hook, wide and inside the letters
    el = []
    _korea_fill(el)
    keys, holds = plan_glides([(0.6, 127.4, 38.0, 8.4), (6.4, 127.4, 38.1, 2.2)], 10.0)
    rd.WordmarkHook('Korea\nDivided', 0.10, 6.4, fs=190, lon=127.4, lat=38.0,
                    hd_ref=8.4, reline='North Korea', host=el)
    rd.Bloom(0.10, 8.0, radius=16, strength=0.55, host=el)
    f1, _ = render_still(keys, holds, el, 1.15)
    m1 = dict(width_pct=round(float(el[1].get('_wm_line_w') or 0) * 100, 1),
              scale=round(float(el[1].get('_wm_k') or 1), 2))
    f2, _ = render_still(keys, holds, el, 6.05)
    m2 = dict(scale=round(float(el[1].get('_wm_k') or 1), 2))
    out.append(('1  WordmarkHook (wide)', 'serif cream wordmark, geo-locked, coastline over the letters',
                f1, m1))
    out.append(('2  WordmarkHook (dive)', 'same element at hd 2.2° — the camera lands between the letters',
                f2, m2))

    # 3. tilted serif label
    el = []
    _korea_fill(el, alpha=0.55)
    keys, holds = _cam(6.0, 6.0)
    extras.MapLabel('Korea', 126.7, 37.3, 0.2, 10.0, fs=104, font='playfair_bold',
                    style='text', col=(243, 233, 214), angle_deg=34, shadow=True, host=el)
    f, _ = render_still(keys, holds, el, 1.5)
    lab = el[1]
    out.append(('3  Tilted label (X4)', f"MapLabel angle_deg={lab.get('angle_deg'):.0f}°, serif, style=text",
                f, dict(angle=lab.get('angle_deg'))))

    # 4. marker oval + script
    el = []
    _korea_fill(el, alpha=0.5)
    extras.MapLabel('Korea', 127.3, 38.4, 0.2, 10.0, fs=70, host=el)
    rd.MarkerOval(0.35, 10.0, xy=(W * 0.52, H * 0.60), w=470, h=210, rot=-5,
                  label='the line', host=el)
    keys, holds = _cam(6.5, 6.5)
    f, _ = render_still(keys, holds, el, 1.6)
    out.append(('4  MarkerOval', 'hand-drawn yellow ring + handwriting label', f, {}))

    # 5. icon bubble cluster (X5)
    el = []
    _korea_fill(el)
    rd.IconBubble('balance_scale', 126.2, 39.9, 0.3, 10.0, ring='law', stand=95,
                  target=(126.5, 39.2), host=el)
    rd.IconBubble('church', 128.1, 40.3, 0.5, 10.0, ring='church', stand=95,
                  target=(127.8, 39.6), host=el)
    rd.IconBubble('scroll', 125.7, 38.9, 0.7, 10.0, ring='document', stand=80,
                  target=(126.0, 38.5), host=el)
    keys, holds = _cam(5.6, 5.6)
    f, _ = render_still(keys, holds, el, 1.8)
    st = el[1].get('_bubble_stand') or (0, 0, 0, 0)
    out.append(('5  IconBubble + stand (X5)',
                f"3 badges, d={el[1]['d']} px, ring {el[1]['ring']}, stand "
                f"{abs(st[3] - st[1]):.0f} px", f,
                dict(d=el[1]['d'], stand_px=round(abs(st[3] - st[1]), 1))))

    # 6. flag card
    el = []
    extras.CountryFill('South Korea', 0.1, 10.0, mode='tint', alpha=0.42,
                       col=(64, 120, 186), host=el)
    rd.FlagCard('South Korea', 127.85, 36.3, 0.3, 10.0, w=150, tilt=-6, host=el,
                fill_from='South Korea')
    keys, holds = _cam(5.0, 5.0, lon=127.4, lat=37.6)
    f, _ = render_still(keys, holds, el, 1.5)
    out.append(('6  FlagCard (NO_FLAG_CARD relaxed)',
                f"w={el[1]['w']:.0f} px beside the filled land, tilt {el[1]['tilt']:.0f}°",
                f, dict(w=el[1]['w'])))

    # 7-8. bloom off / on (one plan, two frames)
    el = []
    _korea_fill(el)
    rd.WordmarkHook('Korea', 0.1, 10.0, fs=120, lon=127.4, lat=38.4, hd_ref=6.0, host=el)
    rd.NeonLine([(125.6, 38.0), (126.6, 38.0), (127.8, 38.1)], 0.2, 10.0,
                col=(0, 226, 255), w=6, host=el)
    keys, holds = _cam(6.0, 6.0)
    f_off, _ = render_still(keys, holds, el, 2.0)
    rd.Bloom(0.1, 10.0, radius=18, strength=0.6, threshold=0.55, host=el)
    f_on, _ = render_still(keys, holds, el, 2.0)
    out.append(('7  Bloom off', 'same frame without the bloom pass', f_off, {}))
    out.append(('8  Bloom on', 'highlight bloom over the neon line + letters', f_on,
                dict(gain=round(float(el[-1].get('_bloom_gain') or 0), 3))))

    # 9-11. plate presets
    for style, note in (('sand', 'flat sand land / flat blue sea (dingo t≈0:22)'),
                        ('sepia', 'sepia archive plate (New Orleans t≈0:28)'),
                        ('blueprint', 'blueprint grid plate (Congress t≈0:21)')):
        el = []
        rd.PlateStyle(style, 0.0, 10.0, host=el)
        _korea_fill(el, alpha=0.62)
        keys, holds = _cam(8.0, 8.0, lon=127.2, lat=38.4)
        f, _ = render_still(keys, holds, el, 1.2)
        out.append((f'{9 + ["sand", "sepia", "blueprint"].index(style)}  PlateStyle {style}',
                    note, f, dict(delta=round(float(el[0].get('_plate_delta') or 0), 1),
                                  mean_v=round(float(el[0].get('_plate_mean_v') or 0), 2))))

    # 12. archive photo card with the oval marker
    el = []
    _korea_fill(el, alpha=0.6)
    keys, holds = _cam(7.0, 7.0)
    rd.ArchivePhotoCard('hirohito_emperor_showa_1928.jpg', 0.5, 10.0, w=430, tilt=-7,
                        xy=(W * 0.5, H * 0.42), label='archive', label_fs=28,
                        oval=dict(x=0.0, y=-0.06, w=0.62, h=0.46, rot=-6), host=el)
    f, _ = render_still(keys, holds, el, 2.2)
    out.append(('12  ArchivePhotoCard', 'white frame, tilt, shadow, motion-blur entry + marker oval',
                f, dict(w=el[1]['w'], tilt=el[1]['tilt'])))
    return out


def compose(panels, out_path, thumb_w=300, cols=4):
    pad, lab_h, head = 14, 66, 92
    th = int(thumb_w * H / W)
    rows = (len(panels) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * (thumb_w + pad) + pad,
                              head + rows * (th + lab_h + pad) + pad), (20, 22, 26))
    d = ImageDraw.Draw(sheet)
    f_head = _font(30)
    f_lab = _font(21)
    f_note = _font(16)
    d.text((pad, 18), 'GeoGlobeTales 2026-11-15 — hook / stage devices (real stills)', font=f_head, fill=(240, 236, 228))
    d.text((pad, 54), 'ggt_template modules/refdevices.py · rendered by modules.demo_render.render_still · stills only', font=f_note, fill=(150, 160, 170))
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
        d.text((x, y + th + 6), clip(title, f_lab, thumb_w), font=f_lab, fill=(245, 242, 235))
        d.text((x, y + th + 30), clip(note, f_note, thumb_w), font=f_note, fill=(170, 178, 188))
        if meas:
            d.text((x, y + th + 48), clip(' '.join(f'{k}={v}' for k, v in meas.items()),
                                          f_note, thumb_w), font=f_note, fill=(120, 200, 170))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)
    return out_path


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='/workspace/downloads/ggt_hook_upgrade_sheet.png')
    ap.add_argument('--json', default='/workspace/downloads/ggt_hook_upgrade_sheet.json')
    ap.add_argument('--stills', default=str(ROOT / 'QA' / 'hook_proof'))
    a = ap.parse_args(argv)
    panels = build()
    if a.stills:
        sd = Path(a.stills)
        sd.mkdir(parents=True, exist_ok=True)
        slugs = ['wordmark_wide', 'wordmark_dive', 'tilt_label', 'marker_oval',
                 'icon_bubble', 'flag_card', 'bloom_off', 'bloom_on',
                 'plate_sand', 'plate_sepia', 'plate_blueprint', 'archive_card']
        for i, (title, _n, frame, _m) in enumerate(panels):
            slug = slugs[i] if i < len(slugs) else f'panel_{i + 1:02d}'
            frame.save(sd / f'{slug}.jpg', quality=88, optimize=True)
    out = compose(panels, Path(a.out))
    # a repo copy so the proof lives with the module, not only in downloads/
    (ROOT / 'QA' / 'hook_proof').mkdir(parents=True, exist_ok=True)
    Image.open(out).convert('RGB').save(ROOT / 'QA' / 'hook_proof' / '_sheet.jpg',
                                        quality=88, optimize=True)
    rows = [dict(title=t, note=n, measurements=m,
                 file=str(Path(a.stills) / f'{i + 1:02d}.jpg') if a.stills else None)
            for i, (t, n, _f, m) in enumerate(panels)]
    Path(a.json).write_text(json.dumps({'sheet': str(out), 'panels': rows},
                                       indent=1, ensure_ascii=False) + '\n')
    print(json.dumps({'sheet': str(out), 'panels': len(rows),
                      'json': str(a.json)}, ensure_ascii=False))
    for t, _n, _f, m in panels:
        print(' ', t, m)
    return 0


if __name__ == '__main__':
    sys.exit(main())
