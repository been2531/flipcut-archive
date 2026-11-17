"""Pre-render caption review for factory pilots.

Settle wording before the full encode: each on-screen caption must be a
complete phrase, stay inside locked claims (sources.json / script.md), and
match its shot / narration line. The caption sheet shows every caption next
to its shot frame and the narration it restates.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from PIL import Image, ImageDraw

from .core import W, H, text_sprite, paste, WHITE

STOP = {
    'a', 'an', 'the', 'of', 'to', 'and', 'or', 'via', 'for', 'on', 'in',
    'at', 'by', 'as', 'is', 'it', 'its',
}
DANGLING_END = {'of', 'the', 'a', 'an', 'and', 'or'}
MEASURES = {'capacity', 'traffic', 'data', 'cables', 'internet'}
CAPTION_STROKE = 2  # modules.story._apply_captions draws the band at stroke=2
NUM_RE = re.compile(r'(\d+(?:,\d{3})*(?:\.\d+)?)')
WORD_RE = re.compile(r"[A-Za-z0-9%]+")


def join_caption(text: str) -> str:
    raw = str(text or '')
    lines = [ln.strip() for ln in raw.split('\n')]
    out = ''
    for ln in lines:
        if not ln:
            continue
        if out.endswith('–') or out.endswith('-'):
            out += ln
        elif out:
            out += ' ' + ln
        else:
            out = ln
    return out


def lines_of(text: str) -> list[str]:
    return [ln.strip() for ln in str(text or '').split('\n') if ln.strip()]


def tokenize(text: str) -> list[str]:
    return [w.lower() for w in WORD_RE.findall(str(text or ''))]


def content_words(text: str) -> set[str]:
    return {w for w in tokenize(text) if w not in STOP and not w.isdigit()}


def extract_numbers(text: str) -> list[str]:
    found = []
    for m in NUM_RE.finditer(str(text or '')):
        found.append(m.group(1).replace(',', ''))
    # 90% -> 90 already; also keep bare forms
    return found


def normalize_words(text: str) -> str:
    t = str(text or '')
    t = t.replace('–', '-').replace('—', '-')
    t = re.sub(r'ninety', '90', t, flags=re.I)
    t = re.sub(r'\s+', ' ', t).strip().lower()
    return t


def pick_shot(a: float, b: float, still_times) -> float:
    inside = [t for t in still_times or () if a - 1e-6 <= t <= b + 1e-6]
    if inside:
        return float(inside[0])
    return round((float(a) + float(b)) / 2.0, 2)


def parse_script_lines(script_md: str) -> list[str]:
    lines = []
    in_nar = False
    for raw in str(script_md or '').splitlines():
        s = raw.strip()
        if s.startswith('## Narration'):
            in_nar = True
            continue
        if in_nar and s.startswith('## '):
            break
        if not in_nar:
            continue
        if not s or s.startswith('**') or s.startswith('#'):
            continue
        lines.append(s)
    return lines


def load_locked_text(pilot_dir: Path) -> dict:
    pilot_dir = Path(pilot_dir)
    claims = []
    src = pilot_dir / 'sources.json'
    if src.is_file():
        data = json.loads(src.read_text(encoding='utf-8'))
        for c in data.get('claims') or []:
            if isinstance(c, dict) and c.get('claim'):
                claims.append(str(c['claim']))
            elif isinstance(c, str):
                claims.append(c)
    script = ''
    sm = pilot_dir / 'script.md'
    if sm.is_file():
        script = sm.read_text(encoding='utf-8')
    beats = []
    st = pilot_dir / 'story.json'
    if st.is_file():
        story = json.loads(st.read_text(encoding='utf-8'))
        beats = list(story.get('beats') or [])
    return {
        'claims': claims,
        'script': script,
        'narration': parse_script_lines(script),
        'beats': beats,
        'script_norm': normalize_words(script),
        'claims_norm': [normalize_words(c) for c in claims],
    }


def best_narration(joined: str, locked: dict, a: float, b: float, beats=None) -> str:
    mid = (float(a) + float(b)) / 2.0
    beat_line = ''
    for beat in list(beats if beats is not None else (locked.get('beats') or [])):
        t0, t1 = float(beat.get('t0') or 0), float(beat.get('t1') or 0)
        if t0 - 0.35 <= mid <= t1 + 0.35 or not (b < t0 or a > t1):
            beat_line = str(beat.get('line') or '')
            if beat_line:
                break
    candidates = []
    if beat_line:
        candidates.append(beat_line)
    candidates.extend(locked.get('narration') or [])
    candidates.extend(locked.get('claims') or [])
    cap = content_words(joined)
    best, score = '', -1
    for cand in candidates:
        sc = len(cap & content_words(cand))
        if sc > score:
            best, score = cand, sc
    return best


def _number_supported(num: str, locked: dict) -> bool:
    blob = ' '.join(locked.get('claims_norm') or []) + ' ' + (locked.get('script_norm') or '')
    return num in blob


def check_captions(captions, locked: dict, *, fs: int = 80, max_px: int | None = None,
                   beats=None) -> dict:
    """Return {ok, findings, rows}. findings are blocking strings.

    Width is measured the way `extras.draw_kinetic` paints the band: the caption
    is wrapped by `extras.caption_lines` inside the safe area (at most two
    lines), so an authored one-liner that the renderer breaks in two is not an
    overflow. `beats` overrides the beat timeline used to tie a caption to its
    shot; `make_episode` passes the narration-retimed beats, because the times
    stored in `story.json` are the pre-narration design and no longer line up
    with the captions the plan actually carries.
    """
    from .extras import caption_lines
    from .core import SAFE_X0, SAFE_X1
    if max_px is None:
        # The hard limit is the safe band itself. draw_kinetic wraps at 16 px
        # inside it as a comfort margin and then draws the one-line sprite when
        # the wrap yields nothing (e.g. 960 px on a 972 px band), which stays
        # inside the safe area — so review measures the band, not the shave.
        max_px = (SAFE_X1 - SAFE_X0)
    max_px = int(max_px)
    beat_list = list(beats if beats is not None else (locked.get('beats') or []))
    findings = []
    rows = []
    claim_blob = ' '.join(locked.get('claims_norm') or [])
    script_blob = locked.get('script_norm') or ''
    all_blob = claim_blob + ' ' + script_blob

    for item in captions:
        a, b, text = float(item[0]), float(item[1]), item[2]
        explicit_nar = str(item[3]).strip() if len(item) > 3 and item[3] else ''
        joined = join_caption(text)
        lns = lines_of(text)
        if len(lns) <= 1 and joined:
            # draw_kinetic wraps a long one-liner inside the safe area, so review
            # the lines the band will actually paint, not the authored string.
            lns = caption_lines(joined, int(fs), max_px)
        row = {
            'a': a, 'b': b, 'text': text, 'joined': joined, 'lines': lns,
            'ok': True, 'notes': [],
        }
        if not joined:
            row['ok'] = False
            row['notes'].append('empty caption')
            findings.append(f'CAPTION empty window {a:.2f}-{b:.2f}')
            rows.append(row)
            continue

        last = tokenize(joined)[-1] if tokenize(joined) else ''
        if last in DANGLING_END:
            row['ok'] = False
            row['notes'].append(f'incomplete phrase ends with {last!r}')
            findings.append(f'CAPTION incomplete {a:.2f}-{b:.2f}: {joined!r} ends with {last!r}')

        for ln in (lns or [joined]):
            # Measured with the band's own stroke (story._apply_captions draws
            # the caption at stroke=2). A thicker probe stroke reported lines the
            # renderer paints inside the safe area as overflow.
            spr = text_sprite(ln, size=int(fs), col=WHITE, stroke=CAPTION_STROKE)
            if spr.size[0] > max_px:
                row['ok'] = False
                row['notes'].append(f'line too wide ({spr.size[0]}px > {max_px}px): {ln!r}')
                findings.append(
                    f'CAPTION overflow {a:.2f}-{b:.2f}: {ln!r} is {spr.size[0]}px > {max_px}px'
                )

        nums = extract_numbers(joined)
        for num in nums:
            if not _number_supported(num, locked):
                row['ok'] = False
                row['notes'].append(f'number {num} is not in locked claims/narration')
                findings.append(
                    f'CAPTION unverified number {a:.2f}-{b:.2f}: {num} in {joined!r}'
                )

        has_pct = bool(re.search(r'\d+\s*%|\bpercent\b', joined, re.I))
        if has_pct:
            used = content_words(joined) & MEASURES
            allowed = set()
            for claim, cnorm in zip(locked.get('claims') or [], locked.get('claims_norm') or []):
                if any(n in cnorm for n in nums) or '90' in cnorm:
                    allowed |= content_words(claim) & MEASURES
            if not used:
                row['ok'] = False
                row['notes'].append('percentage has no measure noun (capacity/traffic/…)')
                findings.append(
                    f'CAPTION incomplete {a:.2f}-{b:.2f}: {joined!r} names a % but not of what'
                )
            extra = used - allowed
            if extra:
                row['ok'] = False
                row['notes'].append(
                    f'measure {sorted(extra)} is not in the locked % claim (allowed {sorted(allowed)})'
                )
                findings.append(
                    f'CAPTION overclaim {a:.2f}-{b:.2f}: {joined!r} uses {sorted(extra)}, '
                    f'locked claim allows {sorted(allowed)}'
                )

        if explicit_nar:
            narration = explicit_nar
            if normalize_words(explicit_nar) not in all_blob:
                row['ok'] = False
                row['notes'].append('narration line is not in script.md / sources.json')
                findings.append(
                    f'CAPTION narration {a:.2f}-{b:.2f}: {explicit_nar!r} is not in the locked script'
                )
        else:
            narration = best_narration(joined, locked, a, b, beats=beat_list)
        row['narration'] = narration
        overlap = content_words(joined) & content_words(narration)
        beat_hit = False
        mid = (a + b) / 2.0
        for beat in beat_list:
            t0, t1 = float(beat.get('t0') or 0), float(beat.get('t1') or 0)
            if b < t0 or a > t1:
                continue
            if content_words(joined) & content_words(str(beat.get('line') or '')):
                beat_hit = True
        if not overlap and not beat_hit:
            # last chance: any content word in script/claims
            if not (content_words(joined) & content_words(all_blob)):
                row['ok'] = False
                row['notes'].append('does not match narration, beat, or locked claims')
                findings.append(
                    f'CAPTION unmatched {a:.2f}-{b:.2f}: {joined!r} has no shot/narration overlap'
                )
            else:
                row['notes'].append('weak shot match: tokens only in claims/script, not overlapping beat')
        rows.append(row)

    return {'ok': not findings, 'findings': findings, 'rows': rows}


def compose_sheet(rows, frames: dict, path, *, title='Pre-render caption sheet'):
    """rows from check_captions plus t_shot; frames maps t_shot -> RGB/RGBA image."""
    tw, th = 216, 384
    text_w = 720
    pad, top = 16, 64
    row_h = th + 12
    n = max(1, len(rows))
    sheet = Image.new('RGBA', (pad + tw + pad + text_w + pad, top + n * row_h + pad), (12, 14, 18, 255))
    title_s = text_sprite(title, 28, WHITE, stroke=4)
    paste(sheet, title_s, sheet.width / 2, 28, 1, 1)
    d = ImageDraw.Draw(sheet)
    for i, row in enumerate(rows):
        y = top + i * row_h
        t_shot = float(row.get('t_shot') or pick_shot(row['a'], row['b'], []))
        fr = frames.get(t_shot) or frames.get(round(t_shot, 2))
        if fr is not None:
            thumb = fr.convert('RGB').resize((tw, th), Image.Resampling.LANCZOS)
            sheet.paste(thumb, (pad, y))
        else:
            d.rectangle([pad, y, pad + tw, y + th], fill=(30, 32, 38))
        cap_y = y + 36
        for ln in row.get('lines') or [row.get('joined') or '']:
            spr = text_sprite(ln, 36, WHITE, stroke=4)
            paste(sheet, spr, pad + tw + pad + spr.width / 2 + 8, cap_y, 1, 1)
            cap_y += spr.height + 4
        meta = text_sprite(f"{row['a']:.2f}–{row['b']:.2f}s   shot t={t_shot:.2f}s", 18, (210, 214, 220), stroke=3)
        paste(sheet, meta, pad + tw + pad + meta.width / 2 + 8, cap_y + 8, 1, 1)
        nar = str(row.get('narration') or '')
        # wrap narration roughly
        words = nar.split()
        line, nar_y = '', cap_y + 40
        for w in words:
            trial = (line + ' ' + w).strip()
            if len(trial) > 42:
                ns = text_sprite(line, 18, (180, 188, 198), stroke=3)
                paste(sheet, ns, pad + tw + pad + ns.width / 2 + 8, nar_y, 1, 1)
                nar_y += 26
                line = w
            else:
                line = trial
        if line:
            ns = text_sprite(line, 18, (180, 188, 198), stroke=3)
            paste(sheet, ns, pad + tw + pad + ns.width / 2 + 8, nar_y, 1, 1)
        mark = 'OK' if row.get('ok', True) else 'FIX'
        col = (140, 220, 160) if mark == 'OK' else (240, 120, 110)
        ms = text_sprite(mark, 18, col, stroke=3)
        paste(sheet, ms, sheet.width - pad - 28, y + 18, 1, 1)
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert('RGB').save(dest, quality=92)
    return dest



def check_reveal_timing(captions, elements=None, hz=50.0) -> list[str]:
    """Fail if a shot caption would show a partial word for more than ~0.2 s."""
    from .extras import (visible_caption_text, is_partial_word_shown,
                         KIND_KINETIC, PARTIAL_WORD_MAX_S)
    findings = []
    kinetic = [e for e in (elements or []) if e.get('kind') == KIND_KINETIC]
    for item in captions or []:
        a, b, text = float(item[0]), float(item[1]), item[2]
        reveal = 'phrase'
        for e in kinetic:
            if abs(float(e.get('a') or 0) - a) < 0.05 and str(e.get('text') or '') == str(text):
                reveal = str(e.get('reveal') or 'phrase')
                break
        run = 0.0
        max_run = 0.0
        worst = ''
        n = max(1, int(round((float(b) - a) * hz)))
        for i in range(n + 1):
            t = a + i / hz
            if t > float(b) + 1e-9:
                break
            shown = visible_caption_text(text, t, a, reveal=reveal)
            if is_partial_word_shown(shown, text):
                run += 1.0 / hz
                if run > max_run:
                    max_run = run
                    worst = shown.replace('\n', ' / ')
            else:
                run = 0.0
        if max_run > PARTIAL_WORD_MAX_S + 1e-6:
            findings.append(
                f'CAPTION partial-word {a:.2f}s {worst!r} held '
                f'{max_run:.2f}s > {PARTIAL_WORD_MAX_S:.2f}s'
            )
    return findings


def review_pilot(pilot_dir, captions, still_times=None, *, fs=80, elements=None,
                 beats=None) -> dict:
    locked = load_locked_text(pilot_dir)
    report = check_captions(captions, locked, fs=fs, beats=beats)
    reveal_findings = check_reveal_timing(captions, elements=elements)
    if reveal_findings:
        report['findings'] = list(report.get('findings') or []) + reveal_findings
        report['ok'] = False
    for row in report['rows']:
        row['t_shot'] = pick_shot(row['a'], row['b'], still_times)
        if not row.get('narration'):
            row['narration'] = best_narration(row['joined'], locked, row['a'], row['b'],
                                              beats=beats)
    report['still_times'] = list(still_times or [])
    report['reveal'] = 'checked'
    return report
