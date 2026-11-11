"""Supertonic M1 narration + FlipCut-standard bed/SFX mix for factory pilots.

edge-tts is not used. Voice is the user's chosen narrator: Supertonic 3, M1, 0.90x.
Word timings are derived from per-sentence synthesis plus character-weighted
splits inside each sentence (Supertonic returns waveform + duration only).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

import numpy as np

ST_BIN = '/workspace/venv-supertonic/bin/python'
ST_SPEED = 0.90
ST_VOICE = 'M1'
ST_STEPS = 12
ST_LANG = 'en'
SR = 48000
BGM_PATH = '/workspace/next6/bgm/loop75-a.wav'
GAP_S = 0.28
BED_REL_DB = -19.0
DUCK_DB = 0.0  # BED_REL_DB already is the under-voice target (-19)
TARGET_LUFS = -14.0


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


def _synth_sentence(text: str, dest: Path):
    dest.parent.mkdir(parents=True, exist_ok=True)
    raw = dest.with_suffix('.raw.wav')
    code = (
        'import supertonic, sys\n'
        'tts = supertonic.TTS(model="supertonic-3")\n'
        'style = tts.get_voice_style(sys.argv[1])\n'
        'wav, dur = tts.synthesize(sys.argv[2], voice_style=style, '
        f'total_steps={ST_STEPS}, speed={ST_SPEED}, lang="{ST_LANG}", silence_duration=0.0)\n'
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


def synthesize_script(script_md: str, out_dir: Path) -> dict:
    import soundfile as sf
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    lines = parse_narration_lines(script_md)
    sentences = []
    t = 0.15
    all_spans = []
    parts = []
    for i, text in enumerate(lines):
        wav_path = out_dir / f'sent_{i:02d}.wav'
        if not (wav_path.is_file() and wav_path.stat().st_size > 1000):
            _synth_sentence(text, wav_path)
        dur = _duration(wav_path)
        spans = word_spans(text, t, t + dur)
        rec = {'i': i, 'text': text, 'a': t, 'b': t + dur, 'wav': str(wav_path), 'spans': spans}
        sentences.append(rec)
        all_spans.extend(spans)
        parts.append((t, wav_path, dur))
        t += dur + GAP_S
    total = t + 0.35
    voice = np.zeros(int(round(total * SR)), dtype=np.float64)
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
    data = {
        'total': total, 'voice': str(voice_path), 'sentences': sentences,
        'spans': all_spans, 'speed': ST_SPEED, 'voice_name': ST_VOICE,
        'engine': 'supertonic-3',
    }
    (out_dir / 'timings.json').write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    return data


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


def mix_voice(voice: np.ndarray, events, bgm_path=BGM_PATH, bed_rel_db=BED_REL_DB):
    import soundfile as sf
    N = len(voice)
    bgm_path = Path(bgm_path)
    if not bgm_path.is_file():
        raise FileNotFoundError(bgm_path)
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
    bed *= rms(voice[act]) * 10 ** (bed_rel_db / 20) / rms(bed)
    k = int(0.4 * SR)
    speak = np.convolve(act.astype(float), np.ones(k), 'same') > 0
    g = np.where(speak, 10 ** (-DUCK_DB / 20), 1.0)
    r = int(0.25 * SR)
    g = np.convolve(g, np.ones(r) / r, 'same')
    fade = np.ones(N)
    fi, fo = int(0.08 * SR), int(0.35 * SR)
    fade[:fi] = np.linspace(0, 1, fi)
    if N > fo + 8:
        fade[-fo:] = np.linspace(1, 0, fo)
    bed = bed * g * fade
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
    bed_vs = 20 * np.log10(rms((bed)[on]) / rms(voice[on])) if on.any() else bed_rel_db
    return mix, {'bed_vs_voice_db': round(float(bed_vs), 2), 'n_sfx': len(events)}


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
