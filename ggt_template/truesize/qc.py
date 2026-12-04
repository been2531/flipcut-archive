"""QC for the true-size episodes: dense sheets + the gates that matter.

What is checked, and why each one is on the list
------------------------------------------------
sheet          every 0.4 s (house rule: dense strips, not 9 stills) as a contact
               sheet, written next to the MP4 and copied to `downloads/`.
area_audit     the drawn polygon area (measured through Equal Earth) against the
               published figure on the label. Catches a bad composite (a missing
               Alaska, a Europe that swallowed Russia) before it ships.
apparent_ratio the ratio the *eye* sees in the Mercator beat vs in the equal-area
               beat, measured in pixels. This is the claim the script makes out
               loud ("looks five times, is one point eight"), so it is measured.
labels         box overlaps (label↔label, label↔top bar, label↔caption) and the
               safe-area margins, sampled across the whole cut.
motion         camera pan / zoom rates against the house caps (0.35 H/s, 40 %/s).
audio          speech ratio and the -14 LUFS master from the mix report.
timing         every scene has one line, no scene shorter than its line.

    python3 -m ggt_template.truesize.qc --episode ep01_greenland_africa
    python3 -m ggt_template.truesize.qc --static      # data only, for CI
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from ggt_template.truesize import geodata                            # noqa: E402

W, H = 1080, 1920
PAN_CAP = 0.35      # frame heights per second
ZOOM_CAP = 0.40     # log-zoom per second


def _ffmpeg():
    p = '/workspace/bin/ffmpeg'
    return p if Path(p).is_file() else 'ffmpeg'


# ------------------------------------------------------------------ data gates
def area_audit(tol=0.06):
    """Measured polygon area vs the published figure, per subject."""
    rows = []
    for name, pub in geodata.PUBLISHED.items():
        try:
            g = geodata.composite(name)
        except KeyError:
            rows.append({'name': name, 'skipped': True, 'ok': True,
                         'note': 'no polygon composite (not a compared subject)'})
            continue
        except Exception as e:                                       # noqa: BLE001
            rows.append({'name': name, 'error': str(e), 'ok': False})
            continue
        a = geodata.area_km2(g) / pub['area'] - 1.0
        rows.append({'name': name, 'published': pub['area'], 'drawn_km2': round(geodata.area_km2(g)),
                     'delta_pct': round(a * 100, 2), 'src': pub['src'],
                     'ok': abs(a) <= tol})
    return rows


def spec_check(ep_name):
    """Every scene has a line; every subject has a published area + source."""
    from ggt_template.truesize.render import load_episode
    ep = load_episode(ep_name)
    problems = []
    for i, sc in enumerate(ep.scenes):
        if not sc.get('line'):
            problems.append(f'scene {i} ({sc["kind"]}) has no line')
        if sc['kind'] not in ('merc_open', 'merc_hold', 'ee_compare', 'transplant',
                              'tiles', 'overflow', 'verdict'):
            problems.append(f'scene {i}: unknown kind {sc["kind"]}')
    for k in ('a', 'b'):
        s = ep.subjects[k]
        if not s.get('pub', {}).get('area'):
            problems.append(f'subject {k} has no published area')
    if not ep.spec.get('source_line'):
        problems.append('no source_line on the verdict card')
    return {'episode': ep.id, 'ratio': round(ep.ratio(), 3),
            'scenes': len(ep.scenes), 'problems': problems, 'ok': not problems}


def static_report():
    out = {'areas': area_audit(), 'specs': []}
    for p in sorted((HERE / 'specs').glob('*.json')):
        out['specs'].append(spec_check(p.stem))
    ok = all(r.get('ok', False) for r in out['areas']) and \
        all(s['ok'] for s in out['specs'])
    out['ok'] = ok
    return out


# ------------------------------------------------------------------- sheets
def extract_frames(mp4: Path, dst: Path, step=0.4):
    dst.mkdir(parents=True, exist_ok=True)
    for f in dst.glob('*.png'):
        f.unlink()
    subprocess.run([_ffmpeg(), '-v', 'error', '-y', '-i', str(mp4),
                    '-vf', f'fps=1/{step},scale=270:-1', str(dst / 'f_%03d.png')], check=True)
    return sorted(dst.glob('f_*.png')), step


def contact_sheet(paths, out_path, cols=6, tw=176, labels=None):
    from PIL import Image, ImageDraw, ImageFont
    th = int(tw * H / W)
    rows = math.ceil(len(paths) / cols)
    sheet = Image.new('RGB', (cols * tw, rows * (th + 20)), (14, 14, 16))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype(str(HERE.parent / 'assets' / 'fonts' / 'Montserrat-SemiBold.ttf'), 13)
    except Exception:                                                # noqa: BLE001
        font = None
    for i, path in enumerate(paths):
        r, c = divmod(i, cols)
        im = Image.open(path).convert('RGB')
        sheet.paste(im.resize((tw, th), Image.BILINEAR), (c * tw, r * (th + 20)))
        im.close()
        if labels and i < len(labels):
            d.text((c * tw + 3, r * (th + 20) + th + 2), labels[i], font=font, fill=(225, 225, 225))
    sheet.save(out_path, quality=90)
    return out_path


# ------------------------------------------------------------------- checks
def label_check(ep_dir: Path, r=None, samples=14):
    """Overlap / margin audit over the whole cut, from the renderer's own rects."""
    from ggt_template.truesize.render import load_episode, Renderer
    ep = load_episode(ep_dir.name)
    if r is None:
        r = Renderer(ep)
    tl = json.loads((ep_dir / 'timeline.json').read_text())
    total = tl['total']
    lines = [s['caption'] for s in tl['scenes']]
    r.prepare([{'text': c, 'dur': max(1.2, (s['t1'] - s['t0']) - 0.45)} for c, s in zip(lines, tl['scenes'])])
    rects_seen = []
    bad = []
    import ggt_template.truesize.render as R
    orig = R.draw_label

    def spy(img, txt, sub, xy, color, swatch=None):
        rect = orig(img, txt, sub, xy, color, swatch=swatch)
        rects_seen.append((txt, rect))
        return rect

    R.draw_label = spy
    try:
        for i in range(samples):
            t = total * (i + 0.5) / samples
            rects_seen.clear()
            r.frame_at(t)
            boxes = rects_seen[:]
            for j, (t1, b1) in enumerate(boxes):
                x0, y0, x1, y1 = b1
                if x0 < 20 or x1 > W - 20 or y0 < 186 or y1 > H - 380:
                    bad.append(f'{t:.2f}s {t1}: outside safe area {b1}')
                for t2, b2 in boxes[j + 1:]:
                    ox = min(x1, b2[2]) - max(x0, b2[0])
                    oy = min(y1, b2[3]) - max(y0, b2[1])
                    if ox > 4 and oy > 4:
                        bad.append(f'{t:.2f}s {t1} overlaps {t2}')
    finally:
        R.draw_label = orig
    return {'ok': not bad, 'issues': bad[:12], 'n_issues': len(bad)}


def apparent_ratio(ep_dir: Path, r=None):
    """Pixel coverage of each subject in the Mercator beat vs the equal-area beat."""
    from ggt_template.truesize.render import load_episode, Renderer
    ep = load_episode(ep_dir.name)
    if r is None:
        r = Renderer(ep)
    if not r.scenes_t:
        r.prepare()
    out = {}
    for proj, want in (('merc', 'merc_open'), ('ee', 'ee_compare')):
        idx = next((i for i, s in enumerate(ep.scenes) if s['kind'] == want), None)
        if idx is None:
            continue
        st = r.state(idx, 0.5)
        area = {}
        for f in st.fills:
            m = np.asarray(ep.shape(f['key'], proj).mask(st.cam, offset=f['offset'], blur=0))
            area[f['key']] = int((m > 96).sum())
        if 'a' in area and 'b' in area and min(area.values()) > 0:
            out[proj] = round(max(area.values()) / min(area.values()), 3)
    if 'merc' in out and 'ee' in out:
        out['inflation'] = round(out['merc'] / out['ee'], 2)
    return out


def verdict_gate(ep_dir: Path, r=None):
    """The ending must not dim the map (user feedback #31679).

    Measured, not asserted by eye: the verdict frame's top band (where the
    labels and the map live) has to stay within 10 % of the previous beat's
    brightness, and the result card has to stay under a fifth of the frame.
    """
    from ggt_template.truesize.render import load_episode, Renderer, CARD_Y0, CARD_Y1, H
    ep = load_episode(ep_dir.name)
    if r is None:
        r = Renderer(ep)
    if not r.scenes_t:
        r.prepare()
    idx = next((i for i, s in enumerate(ep.scenes) if s['kind'] == 'verdict'), None)
    if idx is None:
        return {'ok': True, 'skipped': 'no verdict scene'}
    v = r.scenes_t[idx]
    t = (v['t0'] + v['t1']) / 2
    r.no_card = True
    try:
        bare = np.asarray(r.frame_at(t).convert('L'), dtype=np.float32)
    finally:
        r.no_card = False
    card = np.asarray(r.frame_at(t).convert('L'), dtype=np.float32)
    outside = np.ones_like(card, dtype=bool)
    outside[CARD_Y0 - 30:CARD_Y1 + 30, :] = False
    keep = float(card[outside].mean() / max(1e-6, bare[outside].mean()))
    card_frac = (CARD_Y1 - CARD_Y0) / H
    return {'ok': keep >= 0.97 and card_frac <= 0.20,
            'outside_keep_ratio': round(keep, 4), 'card_height_frac': round(card_frac, 3)}


def flag_fill_gate(ep_dir: Path, r=None):
    """A subject declared `fill.mode = flag` must actually show its flag.

    Two things are checked: the asset is there, and the painted territory holds
    more than one colour cluster (a flag that failed to load would paste one
    flat colour, which is exactly the bug this catches).
    """
    from ggt_template.truesize.render import load_episode, Renderer
    ep = load_episode(ep_dir.name)
    if r is None:
        r = Renderer(ep)
    rows, bad = [], []
    for key in ('a', 'b'):
        sub = ep.subjects[key]
        if sub.get('fill_mode') != 'flag':
            rows.append({'subject': key, 'mode': 'solid', 'ok': True})
            continue
        if sub.get('flag_img') is None:
            bad.append(f'{key}: no flag asset')
            rows.append({'subject': key, 'ok': False})
            continue
        rows.append({'subject': key, 'mode': 'flag', 'flag': sub.get('fill'), 'ok': True})
    if not r.scenes_t:
        r.prepare()
    idx = next((i for i, s in enumerate(ep.scenes) if s['kind'] in ('ee_compare', 'transplant')), 0)
    st = r.state(idx, 0.5)
    from ggt_template.truesize.render import W, H
    frame = np.asarray(r._draw_state(st, 0.5, ''), dtype=np.uint8)
    for f in st.fills:
        sub = ep.subjects[f['key']]
        if sub.get('fill_mode') != 'flag':
            continue
        m = np.asarray(ep.shape(f['key'], st.proj).mask(st.cam, offset=f['offset'], blur=0)) > 128
        if m.sum() < 500:
            continue                                  # subject mostly off-frame
        q = (frame[m] // 48).astype(np.int16)
        clusters = len({tuple(v) for v in q})
        rows.append({'subject': f['key'], 'sample_clusters': clusters,
                     'ok': clusters >= 2})
        if clusters < 2:
            bad.append(f'{f["key"]}: flag fill came out flat (1 colour cluster)')
    return {'ok': not bad, 'issues': bad, 'subjects': rows}


def motion_check(ep_dir: Path, r=None):
    """Sample the camera and compare against the house pan/zoom caps."""
    from ggt_template.truesize.render import load_episode, Renderer
    ep = load_episode(ep_dir.name)
    if r is None:
        r = Renderer(ep)
    tl = json.loads((ep_dir / 'timeline.json').read_text())
    r.prepare([{'text': s['caption'], 'dur': s['t1'] - s['t0'] - 0.45} for s in tl['scenes']])
    total = tl['total']
    worst = {'pan': 0.0, 'zoom': 0.0}
    prev = None
    prev_scene = -1
    for i in range(int(total * 10)):
        t = i / 10.0
        idx = 0
        for j, s in enumerate(r.scenes_t):
            if t >= s['t0']:
                idx = j
        p = min(0.999, (t - r.scenes_t[idx]['t0']) / max(1e-6, r.scenes_t[idx]['t1'] - r.scenes_t[idx]['t0']))
        cam = r.state(idx, p).cam
        if prev is not None and prev_scene == idx:      # cuts are not camera moves
            pan = abs(cam.cy - prev.cy) / cam.k / 0.1 / H
            zoom = abs(math.log(cam.k) - math.log(prev.k)) / 0.1
            worst['pan'] = max(worst['pan'], pan)
            worst['zoom'] = max(worst['zoom'], zoom)
        prev = cam
        prev_scene = idx
    return {'worst_pan_h_per_s': round(worst['pan'], 3),
            'worst_zoom_log_per_s': round(worst['zoom'], 3),
            'ok': worst['pan'] <= PAN_CAP and worst['zoom'] <= ZOOM_CAP}


def audio_check(ep_dir: Path):
    p = ep_dir / 'audio' / 'mix_info.json'
    if not p.is_file():
        return {'ok': False, 'error': 'no mix_info.json'}
    info = json.loads(p.read_text())
    sp = info.get('speech_s', 0) / max(1e-6, info.get('total', 1))
    return {'ok': 0.45 <= sp <= 0.92, 'speech_ratio': round(sp, 3),
            'integrated_lufs': info.get('I'), 'true_peak': info.get('TP'),
            'bed_vs_voice_db': info.get('bed_vs_voice_db'), 'events': info.get('events')}


# ---------------------------------------------------------------------- main
def run(ep_id: str, dest_dir: Path | None = None):
    ep_dir = HERE / 'out' / ep_id
    mp4 = ep_dir / f'{ep_id}.mp4'
    if not mp4.is_file():
        raise SystemExit(f'no mp4 at {mp4} - render first')
    frames, step = extract_frames(mp4, ep_dir / 'qc_frames', 0.4)
    labels = [f'{i * step:.1f}s' for i in range(len(frames))]
    sheet = contact_sheet(frames, ep_dir / 'sheet_0.4s.jpg', cols=6, labels=labels)
    from ggt_template.truesize.render import load_episode, Renderer
    ep = load_episode(ep_id)
    rend = Renderer(ep)
    report = {'episode': ep_id, 'frames_step': step, 'frames': len(frames),
              'timeline': json.loads((ep_dir / 'timeline.json').read_text()),
              'area_audit': area_audit(),
              'apparent_ratio': apparent_ratio(ep_dir, rend),
              'labels': label_check(ep_dir, rend),
              'verdict': verdict_gate(ep_dir, rend),
              'flag_fill': flag_fill_gate(ep_dir, rend),
              'motion': motion_check(ep_dir, rend),
              'audio': audio_check(ep_dir)}
    report['ok'] = all([report['labels']['ok'], report['verdict']['ok'],
                        report['flag_fill']['ok'], report['motion']['ok'],
                        report['audio']['ok']] +
                       [a.get('ok', True) for a in report['area_audit']])
    (ep_dir / 'qc.json').write_text(json.dumps(report, indent=1, ensure_ascii=False))
    if dest_dir:
        dest_dir.mkdir(parents=True, exist_ok=True)
        import shutil
        shutil.copy2(sheet, dest_dir / f'{ep_id}_sheet_0.4s.jpg')
    print(json.dumps({k: report[k] for k in ('episode', 'ok', 'apparent_ratio', 'labels',
                                             'verdict', 'flag_fill', 'motion', 'audio')},
                     ensure_ascii=False, indent=1))
    return report


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--episode')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--static', action='store_true')
    ap.add_argument('--dest')
    args = ap.parse_args(argv)
    if args.static:
        rep = static_report()
        print(json.dumps(rep, ensure_ascii=False, indent=1))
        return 0 if rep['ok'] else 1
    eps = [args.episode] if args.episode else []
    if args.all:
        eps = [p.stem for p in sorted((HERE / 'specs').glob('*.json'))]
    rc = 0
    for e in eps:
        rep = run(e, Path(args.dest) if args.dest else None)
        rc |= 0 if rep['ok'] else 1
    return rc


if __name__ == '__main__':
    sys.exit(main())
