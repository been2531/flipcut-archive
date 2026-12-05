"""Supertonic M1 narration + FlipCut-standard bed/SFX mix for factory pilots.

edge-tts is not used. Voice is the user's chosen narrator: Supertonic 3, M1.
Word timings are derived from per-sentence synthesis plus character-weighted
splits inside each sentence (Supertonic returns waveform + duration only).

2026-11-16 — Audio-First (owner: "너무 tts 느리고"):
  * `ST_SPEED` 0.90 → 1.10 (an 82 s cut used to speak 37.8 s of its 82 s).
  * `build_timeline()` (audio-first): the beat/cut timeline is derived from the
    spoken length of each line, with the silence between two lines clamped to
    0.15–0.25 s, instead of placing 4 s lines into 8 s windows.
  * The bed is an in-repo CC0 loop (`modules/bgm.py`), -22 dB under the voice
    and lifted during the non-speech windows that the cut actually has.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

import numpy as np

ST_BIN = os.environ.get('FLIPCUT_ST_BIN', '/workspace/venv-supertonic/bin/python')
ST_SPEED = 1.10          # 2026-11-16: was 0.90 (too slow for the 80 s format)
ST_SPEED_LEGACY = 0.90   # frozen proofs / A-B only
ST_VOICE = 'M1'
ST_STEPS = 12
ST_LANG = 'en'
SR = 48000
ROOT = Path(__file__).resolve().parents[1]
BGM_PATH = str(ROOT / 'assets' / 'audio' / 'bgm_docu_suspense_loop_01.wav')
BGM_ALT_PATH = str(ROOT / 'assets' / 'audio' / 'bgm_docu_suspense_loop_02.wav')
# Audio-first spacing between two spoken lines (owner: 0.15–0.25 s).
GAP_MIN = 0.15
GAP_MAX = 0.25
GAP_S = 0.18             # default gap when no target total is given
TAIL_S = 0.30           # last line → end of cut
BED_REL_DB = -22.0       # bed under the voice (owner: -22 dB ducking)
BED_LIFT_DB = 8.0        # bed lift in the non-speech windows (transitions)
DUCK_DB = 0.0            # legacy key: BED_REL_DB already is the under-voice level
TARGET_LUFS = -14.0
SILENCE_DB = -40.0       # frame level counted as silence in `audio_report`


def parse_narration_lines(script_md: str) -> list[str]:
    lines, in_nar, buf = [], False, ''
    for raw in str(script_md or '').splitlines():
        s = raw.strip()
        if s.startswith('## Narration'):
            in_nar = True
            continue
        if in_nar and s.startswith('## '):
            break
        if not in_nar or not s or s.startswith('**') or s.startswith('#'):
            continue
        if buf:
            s = buf.rstrip('—–- ') + ', ' + s
            buf = ''
        if s.endswith('—') or s.endswith('–'):
            buf = s
            continue
        lines.append(s)
    if buf:
        lines.append(buf.rstrip('—–- '))
    return lines


def _synth_sentence(text: str, dest: Path, speed: float | None = None):
    dest.parent.mkdir(parents=True, exist_ok=True)
    speed = float(ST_SPEED if speed is None else speed)
    raw = dest.with_suffix('.raw.wav')
    code = (
        'import supertonic, sys\n'
        'tts = supertonic.TTS(model="supertonic-3")\n'
        'style = tts.get_voice_style(sys.argv[1])\n'
        'wav, dur = tts.synthesize(sys.argv[2], voice_style=style, '
        f'total_steps={ST_STEPS}, speed={speed}, lang="{ST_LANG}", silence_duration=0.0)\n'
        'tts.save_audio(wav, sys.argv[3])\n'
        'print(float(dur[0]) if hasattr(dur, "__len__") else float(dur))\n'
    )
    env = os.environ.copy()
    r = subprocess.run(
        ['flock', '/tmp/supertonic.lock', ST_BIN, '-c', code, ST_VOICE, text, str(raw)],
        check=True, capture_output=True, text=True,
    )
    subprocess.run([
        'ffmpeg', '-v', 'error', '-y', '-i', str(raw), '-ar', str(SR), '-ac', '1', '-af',
        'silenceremove=start_periods=1:start_threshold=-45dB,areverse,'
        'silenceremove=start_periods=1:start_threshold=-45dB,areverse',
        str(dest),
    ], check=True)
    raw.unlink(missing_ok=True)
    return dest


def _duration(path: Path) -> float:
    out = subprocess.run(
        ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return float(out)


def word_spans(text: str, t0: float, t1: float):
    words = [w for w in re.findall(r"[A-Za-z0-9’']+|[—–]", text) if w not in ('—', '–')]
    # keep original tokens split on whitespace for display
    tokens = [re.sub(r'^[^\w]+|[^\w]+$', '', t) for t in text.replace('—', ' ').replace('–', '-').split()]
    tokens = [t for t in tokens if t]
    weights = [max(1, len(re.sub(r'[^A-Za-z0-9]', '', t))) for t in tokens]
    tot = sum(weights) or 1
    t = t0
    spans = []
    for tok, w in zip(tokens, weights):
        dur = (t1 - t0) * w / tot
        spans.append({'word': tok, 'norm': re.sub(r'[^a-z0-9]', '', tok.lower()), 'a': t, 'b': t + dur})
        t += dur
    return spans


def find_word(spans, *needles, start_after=0.0):
    need = [re.sub(r'[^a-z0-9]', '', n.lower()) for n in needles]
    for i, sp in enumerate(spans):
        if sp['a'] + 1e-6 < start_after:
            continue
        if sp['norm'] in need:
            # pair "red"+"sea"
            if sp['norm'] == 'red' and i + 1 < len(spans) and spans[i + 1]['norm'] == 'sea':
                return sp
            if sp['norm'] != 'red':
                return sp
    return None


def build_timeline(durs, total=None, gap_min=GAP_MIN, gap_max=GAP_MAX,
                   tail=TAIL_S):
    """Audio-first layout: line starts derived from how long the voice really is.

    The old pipeline placed each ~4 s line on an authored 8 s window, so a 82 s
    cut spoke for 37.8 s and played 44 s of silence. Here the voice leads: every
    line starts when the previous one ends plus a gap of `gap_min`–`gap_max` s.

    `total` (an authored cut length) is honoured only by opening the gaps, never
    past `gap_max`; if the speech is longer than the target the audio wins and
    the returned total grows. Returns (starts, total, gaps, notes).
    """
    durs = [float(d) for d in durs]
    notes = []
    if not durs:
        return [], float(total or 0.0), [], ['no lines']
    gap = min(max(GAP_S, gap_min), gap_max)
    starts = [gap]
    for d in durs[:-1]:
        starts.append(starts[-1] + d + gap)
    end = starts[-1] + durs[-1]
    natural = end + tail
    if total is not None and float(total) > natural + 1e-6:
        # spread the spare time over the gaps, but each gap stays ≤ gap_max
        spare = float(total) - natural
        n_gap = max(1, len(durs) - 1)
        add = min(spare / n_gap, gap_max - gap)
        gap = gap + add
        starts = [gap]
        for d in durs[:-1]:
            starts.append(starts[-1] + d + gap)
        end = starts[-1] + durs[-1]
        natural = end + tail
        if float(total) > natural + 1e-6:
            notes.append(f'{float(total) - natural:.2f}s of the target {float(total):.2f}s'
                         ' cannot sit inside the 0.15–0.25s gaps: cut the line count'
                         ' or accept a longer cut')
    total_out = max(natural, float(total) if total is not None else 0.0)
    gaps = [round(starts[i + 1] - (starts[i] + durs[i]), 3) for i in range(len(durs) - 1)]
    if gap > gap_max + 1e-9:
        notes.append(f'gap {gap:.3f}s > {gap_max}s')
    return starts, total_out, gaps, notes


def synthesize_lines(lines, out_dir: Path, starts=None, total=None,
                     audio_first: bool = False, speed: float | None = None,
                     bgm_note: str | None = None) -> dict:
    """Synthesize narration lines and build `voice.wav` on the timeline.

    `audio_first` ignores `starts` and lays the lines out with `build_timeline`
    (0.15–0.25 s of silence between spoken lines, cut length from the voice).
    """
    import soundfile as sf
    speed = float(ST_SPEED if speed is None else speed)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    lines = [str(x) for x in (lines or []) if str(x).strip()]
    durs = []
    wav_paths = []
    for i, text in enumerate(lines):
        wav_path = out_dir / f'sent_{i:02d}.wav'
        if not (wav_path.is_file() and wav_path.stat().st_size > 1000):
            _synth_sentence(text, wav_path, speed=speed)
        wav_paths.append(wav_path)
        durs.append(_duration(wav_path))
    notes = []
    if audio_first:
        starts, total_dur, gaps, notes = build_timeline(durs, total=total)
        authored = False
        mode = 'audio-first'
    else:
        starts = [float(s) for s in (starts or [])]
        authored = len(starts) == len(lines) and bool(lines)
        gaps = []
        t = 0.15
        out_starts = []
        for i, d in enumerate(durs):
            a = starts[i] if authored else t
            out_starts.append(a)
            if i + 1 < len(durs):
                gaps.append(round((starts[i + 1] if authored else a + d + GAP_S) - (a + d), 3))
            t = a + d + GAP_S
        starts = out_starts
        total_dur = float(total) if total else (t + 0.35)
        last_end = max([a + d for a, d in zip(starts, durs)] or [0.0])
        if total_dur < last_end + 0.35:
            total_dur = last_end + 0.35
        mode = 'authored' if authored else 'stacked'
    sentences, all_spans, parts = [], [], []
    for i, (text, a, d) in enumerate(zip(lines, starts, durs)):
        spans = word_spans(text, a, a + d)
        rec = {'i': i, 'text': text, 'a': a, 'b': a + d, 'wav': str(wav_paths[i]), 'spans': spans}
        sentences.append(rec)
        all_spans.extend(spans)
        parts.append((a, wav_paths[i], d))
    voice = np.zeros(int(round(total_dur * SR)), dtype=np.float64)
    for a, path, dur in parts:
        w, sr = sf.read(str(path))
        if sr != SR:
            raise RuntimeError(f'expected {SR}Hz, got {sr} for {path}')
        if w.ndim > 1:
            w = w.mean(1)
        s = int(round(a * SR))
        voice[s:s + len(w)] += w[: max(0, len(voice) - s)]
    voice_path = out_dir / 'voice.wav'
    sf.write(str(voice_path), voice, SR)
    speech_s = float(sum(durs))
    data = {
        'total': total_dur, 'voice': str(voice_path), 'sentences': sentences,
        'spans': all_spans, 'speed': speed, 'voice_name': ST_VOICE,
        'engine': 'supertonic-3', 'authored_timeline': authored,
        'starts': starts if authored else starts,
        'timeline_mode': mode, 'gaps': gaps, 'notes': notes,
        'speech_s': round(speech_s, 3),
        'speech_ratio': round(speech_s / max(total_dur, 1e-6), 4),
        'words': sum(len(re.findall(r"[A-Za-z0-9’']+", t)) for t in lines),
    }
    data['words_per_s'] = round(data['words'] / max(speech_s, 1e-6), 2)
    if bgm_note:
        data['bgm'] = bgm_note
    (out_dir / 'timings.json').write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    return data


def synthesize_script(script_md: str, out_dir: Path, starts=None, total=None,
                      audio_first: bool = False, speed: float | None = None) -> dict:
    """Synthesize every narration line of a `## Narration` block.

    `starts` (one per line) places each line at the authored time it belongs to
    instead of stacking them back to back; `total` sets the timeline length.
    `audio_first=True` ignores both and derives the beat windows from the voice
    (see `build_timeline`).
    """
    return synthesize_lines(parse_narration_lines(script_md), out_dir, starts=starts,
                            total=total, audio_first=audio_first, speed=speed)



def _sfx_bank(n, rng):
    def box(x, k):
        c = np.cumsum(np.concatenate([[0], x]))
        h = k // 2
        i = np.clip(np.arange(len(x)) - h, 0, len(x))
        j = np.clip(np.arange(len(x)) + k - h, 0, len(x))
        return (c[j] - c[i]) / k

    def t(d):
        return np.arange(int(d * SR)) / SR

    def env(d, a=0.005, r=8):
        x = t(d)
        return np.minimum(1, x / a) * np.exp(-x * r)

    def noise(d, smooth=1):
        nse = rng.normal(0, 1, int(d * SR))
        return box(nse, smooth) if smooth > 1 else nse

    S = {}
    n0 = noise(0.35)
    n0 = n0 - np.convolve(n0, np.ones(40) / 40, 'same')
    S['whoosh'] = box(n0, 6) * np.sin(np.pi * t(0.35) / 0.35) ** 3
    ts = t(0.6)
    S['stamp'] = (np.sin(2 * np.pi * (95 - 60 * ts) * ts) * np.exp(-ts * 9) * np.minimum(1, ts / 0.002)
                  + 0.9 * box(noise(0.6), 2) * np.exp(-ts * 40)
                  + 0.35 * box(noise(0.6), 25) * np.exp(-ts * 7))
    S['popb'] = np.sin(2 * np.pi * (500 + 400 * t(0.06)) * t(0.06)) * env(0.06, 0.001, 60)
    n2 = noise(0.7)
    n2 = n2 - np.convolve(n2, np.ones(60) / 60, 'same')
    S['whooshL'] = box(n2, 8) * np.sin(np.pi * t(0.7) / 0.7) ** 2
    # Distinct graphic-entrance colours (same family, different spectrum)
    S['boom'] = S['stamp'] * 0.85 + 0.15 * box(noise(0.6), 8) * np.exp(-ts * 12)
    S['fill'] = box(noise(0.28), 10) * np.sin(np.pi * t(0.28) / 0.28) ** 2
    S['label'] = np.sin(2 * np.pi * (660 + 220 * t(0.05)) * t(0.05)) * env(0.05, 0.001, 70)
    return S


def mix_voice(voice: np.ndarray, events, bgm_path=BGM_PATH, bed_rel_db=BED_REL_DB,
              allow_missing_bed: bool = False, lift_db: float = BED_LIFT_DB):
    """Voice + bed + SFX. Bed sits `bed_rel_db` (default -22 dB) under the voice

    and is lifted `lift_db` in the non-speech windows the cut has (the transition
    beats), so a quiet passage is never a hole. 0.25 s ramps on both moves.
    """
    import soundfile as sf
    N = len(voice)
    bgm_path = Path(bgm_path)
    bed_state = 'present'
    bed = np.zeros(N, dtype=np.float64)
    if not bgm_path.is_file():
        if not allow_missing_bed:
            raise FileNotFoundError(bgm_path)
        # No bed asset on this box: the mix keeps voice + SFX and says so in
        # mix_info, so a missing music file can never pass silently as a full bed.
        bed_state = 'absent'
    else:
        bed, sr = sf.read(str(bgm_path))
        if sr != SR:
            tmp = Path('/tmp/ggt_bgm_48k.wav')
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(bgm_path), '-ar', str(SR), '-ac', '1', str(tmp)], check=True)
            bed, sr = sf.read(str(tmp))
        if bed.ndim > 1:
            bed = bed.mean(1)
        while len(bed) < N:
            bed = np.concatenate([bed, bed])
        bed = bed[:N].astype(np.float64)
    win = int(0.05 * SR)
    env = np.sqrt(np.convolve(voice ** 2, np.ones(win) / win, 'same'))
    act = env > 10 ** (-40 / 20) * max(env.max(), 1e-9)
    rms = lambda x: float(np.sqrt(np.mean(x ** 2)) + 1e-12)
    k = int(0.4 * SR)
    speak = np.convolve(act.astype(float), np.ones(k), 'same') > 0
    lift_share = 0.0
    if bed_state == 'present':
        bed *= rms(voice[act]) * 10 ** (bed_rel_db / 20) / rms(bed)
        # under the voice: 0 dB (already at -22 dB); in the gaps: lift_db up
        g = np.where(speak, 1.0, 10 ** (lift_db / 20))
        r = int(0.25 * SR)
        g = np.convolve(g, np.ones(r) / r, 'same')
        fade = np.ones(N)
        fi, fo = int(0.08 * SR), int(0.35 * SR)
        fade[:fi] = np.linspace(0, 1, fi)
        if N > fo + 8:
            fade[-fo:] = np.linspace(1, 0, fo)
        bed = bed * g * fade
        lift_share = float((~speak).mean()) if N else 0.0
    rng = np.random.default_rng(12)
    bank = _sfx_bank(N, rng)
    sfx = np.zeros(N)
    vr = rms(voice[act])
    for at, name, db in events:
        x = bank[name]
        x = x * vr * 10 ** (db / 20) / (rms(x[np.abs(x) > 1e-4]))
        s = int(at * SR)
        if s < 0:
            x = x[-s:]; s = 0
        sfx[s:s + len(x)] += x[: max(0, N - s)]
    mix = voice + bed + sfx
    on = speak & act
    bed_vs = (20 * np.log10(rms((bed)[on]) / rms(voice[on]))
              if bed_state == 'present' and on.any() else (None if bed_state == 'absent' else bed_rel_db))
    gap = ~speak
    bed_vs_gap = (20 * np.log10(rms(bed[gap]) / rms(voice[on]))
                  if bed_state == 'present' and gap.any() and on.any() else None)
    return mix, {'bed_vs_voice_db': (round(float(bed_vs), 2) if bed_vs is not None else None),
                 'bed_vs_voice_gap_db': (round(float(bed_vs_gap), 2) if bed_vs_gap is not None else None),
                 'bed_lift_db': lift_db,
                 'bgm': bed_state, 'bgm_path': str(bgm_path), 'n_sfx': len(events),
                 'non_speech_share': round(lift_share, 4)}


def loudness_to(mix: np.ndarray, target=TARGET_LUFS):
    import soundfile as sf
    tmp = Path('/tmp/ggt_mix_meas.wav')
    peak = np.max(np.abs(mix)) + 1e-12
    if peak > 0.95:
        mix = mix * (0.95 / peak)
    g = 0.0
    info = {}
    for _ in range(5):
        out = mix * (10 ** (g / 20))
        pk = np.max(np.abs(out)) + 1e-12
        if pk > 0.95:
            out = out * (0.95 / pk)
            g += 20 * np.log10(0.95 / pk)
        sf.write(str(tmp), np.stack([out, out], 1), SR)
        r = subprocess.run(
            ['ffmpeg', '-nostats', '-i', str(tmp), '-af', 'ebur128=peak=true', '-f', 'null', '-'],
            capture_output=True, text=True,
        ).stderr
        I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1])
        TP = float(re.findall(r'True peak:\s+(-?[\d.]+) dBTP', r)[-1]) if re.findall(r'True peak:\s+(-?[\d.]+) dBTP', r) else float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', r)[-1])
        info = {'I': I, 'TP': TP, 'gain_db': round(g, 2)}
        if abs(I - target) < 0.25:
            mix = out
            break
        g += (target - I)
        mix = out
    if abs(info.get('I', target) - target) >= 0.35:
        # Peaky SFX/VO hit the ceiling before integrated loudness does.
        # Two-pass loudnorm raises the bed+voice to target without clipping.
        src = Path('/tmp/ggt_mix_pre_ln.wav')
        dst = Path('/tmp/ggt_mix_ln.wav')
        sf.write(str(src), np.stack([mix, mix], 1), SR)
        probe = subprocess.run(
            ['ffmpeg', '-hide_banner', '-i', str(src),
             '-af', f'loudnorm=I={target}:TP=-1.5:LRA=11:print_format=json',
             '-f', 'null', '-'],
            capture_output=True, text=True,
        )
        blob = probe.stderr
        start, end = blob.rfind('{'), blob.rfind('}')
        meas = json.loads(blob[start:end + 1]) if start != -1 and end > start else {}
        af = (f"loudnorm=I={target}:TP=-1.5:LRA=11:"
              f"measured_I={meas.get('input_i', info.get('I'))}:"
              f"measured_LRA={meas.get('input_lra', 11)}:"
              f"measured_TP={meas.get('input_tp', info.get('TP'))}:"
              f"measured_thresh={meas.get('input_thresh', -24)}:"
              f"offset={meas.get('target_offset', 0)}:linear=true")
        subprocess.run(
            ['ffmpeg', '-hide_banner', '-y', '-i', str(src), '-af', af,
             '-ar', str(SR), '-ac', '2', str(dst)],
            check=True, capture_output=True, text=True,
        )
        mix_ln, _sr = sf.read(str(dst))
        if getattr(mix_ln, 'ndim', 1) > 1:
            mix_ln = mix_ln.mean(1)
        r = subprocess.run(
            ['ffmpeg', '-nostats', '-i', str(dst), '-af', 'ebur128=peak=true', '-f', 'null', '-'],
            capture_output=True, text=True,
        ).stderr
        I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1])
        tp_hits = re.findall(r'True peak:\s+(-?[\d.]+) dBTP', r)
        TP = float(tp_hits[-1]) if tp_hits else info.get('TP')
        mix = np.asarray(mix_ln, dtype=np.float64)
        info = {'I': I, 'TP': TP, 'gain_db': 'loudnorm',
                'pre_ln_I': info.get('I'), 'pre_ln_TP': info.get('TP')}
    return mix, info


def audio_report(mix: np.ndarray, voice: np.ndarray | None = None, total=None,
                 words=None, hz=50.0) -> dict:
    """Silence share, longest hole and loudness of a finished mix.

    The owner's complaint ("너무 tts 느리고") was quantitative: 37.8 s of speech
    inside an 82 s cut. This is the number that has to go in the report, so it
    is measured on the real mix rather than assumed from the timeline.
    """
    x = np.asarray(mix, dtype=np.float64)
    N = len(x)
    win = max(1, int(round(SR / hz)))
    n = N // win
    if n < 2:
        return {'total_s': round(N / SR, 3), 'silence_ratio': 0.0,
                'longest_silence_s': round(N / SR, 3), 'n_silent_runs': 0}
    frames = x[: n * win].reshape(n, win)
    rms = np.sqrt((frames ** 2).mean(1)) + 1e-12
    db = 20 * np.log10(rms)
    ref = np.percentile(db, 95)
    silent = db < ref + SILENCE_DB          # 40 dB under the loud passages
    ratio = float(silent.mean())
    runs, cur = [], 0
    for s in silent:
        if s:
            cur += 1
        elif cur:
            runs.append(cur)
            cur = 0
    if cur:
        runs.append(cur)
    out = {
        'total_s': round(N / SR, 2),
        'silence_ratio': round(ratio, 4),
        'speech_ratio': round(1.0 - ratio, 4),
        'longest_silence_s': round((max(runs) * win / SR) if runs else 0.0, 2),
        'n_silent_runs': len(runs),
        'peak_dbfs': round(float(20 * np.log10(np.max(np.abs(x)) + 1e-12)), 2),
        'rms_dbfs': round(float(20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-12)), 2),
    }
    if voice is not None:
        v = np.asarray(voice, dtype=np.float64)
        nv = len(v) // win
        if nv >= 1:
            vd = 20 * np.log10(np.sqrt((v[: nv * win].reshape(nv, win) ** 2).mean(1)) + 1e-12)
            vref = np.percentile(vd, 95)
            out['voice_silence_ratio'] = round(float((vd < vref + SILENCE_DB).mean()), 4)
    if words:
        spoken = out.get('total_s', 0.0) * (1.0 - ratio)
        out['words'] = int(words)
        out['words_per_s'] = round(float(words) / max(spoken, 1e-6), 2)
    return out


def write_mix(mix: np.ndarray, path: Path):
    import soundfile as sf
    path = Path(path)
    sf.write(str(path), np.stack([mix, mix], 1), SR)
    return path


def mux(video: Path, audio: Path, out: Path):
    subprocess.run([
        'ffmpeg', '-hide_banner', '-loglevel', 'error', '-y',
        '-i', str(video), '-i', str(audio),
        '-map', '0:v:0', '-map', '1:a:0',
        '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2',
        '-shortest', '-movflags', '+faststart', str(out),
    ], check=True)
    return out
