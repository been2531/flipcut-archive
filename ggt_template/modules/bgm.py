"""Synthesised documentary / suspense music beds for the factory mix.

The pilot's audio had no bed at all: `modules.narrate.mix_voice` pointed at a
file outside the repo (`/workspace/next6/bgm/loop75-a.wav`) that does not exist
on this box, so 44 s of an 82 s cut played dry. Downloading a "CC0" loop from a
music site also means trusting a licence claim we cannot verify offline.

So the bed is generated here: sub-bass drone + slow pulse + air, all built from
sine/noise primitives, which makes the licence ours to give away (CC0-1.0, no
third-party samples). Everything is written on an exact loop period with LFOs
whose periods divide the loop, so `[loop, loop]` tiles without a seam.

    python3 -m modules.bgm --out assets/audio          # writes both beds
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np

SR = 48000
LOOP_S = 8.0
BED_SPECS = {
    # name: (loop seconds, pulse period, sub weight, air weight, tension)
    'bgm_docu_suspense_loop_01': dict(loop=8.0, pulse=0.80, sub=1.00, air=0.55, tension=0.0),
    'bgm_docu_suspense_loop_02': dict(loop=8.0, pulse=0.50, sub=0.80, air=0.75, tension=1.0),
}


def _t(loop):
    return np.arange(int(round(loop * SR))) / SR


def _lfo(t, period, phase=0.0):
    """Periodic LFO that closes exactly at the loop end."""
    return np.sin(2 * np.pi * (t / period) + phase)


def _sub(t, loop, weight):
    """Sub-bass drone on A1/E2/A2 — the documentary floor."""
    out = np.zeros_like(t)
    base = 55.0
    for mul, amp, ph in ((1.0, 1.00, 0.0), (1.5, 0.45, 0.7), (2.0, 0.32, 1.9), (3.0, 0.12, 2.6)):
        # a period of the amplitude LFO that divides the loop keeps the loop seamless
        lfo = 0.62 + 0.38 * _lfo(t, loop, ph)
        out += amp * lfo * np.sin(2 * np.pi * base * mul * t + ph)
    # slow beating between two near-identical partials = "room", still periodic
    out += 0.22 * np.sin(2 * np.pi * (base * 2.0 + 1.0 / loop) * t)
    return weight * out / 2.4


def _thump(t, loop, period, weight=1.0):
    """Filtered low pulse (heartbeat / engine): 68→42 Hz body + click."""
    out = np.zeros_like(t)
    n_pulse = max(1, int(round(loop / period)))
    step = loop / n_pulse                      # exact period so the loop closes
    for k in range(n_pulse):
        t0 = k * step
        i0 = int(round(t0 * SR))
        dur = min(0.55, loop - t0)
        n = int(round(dur * SR))
        if n <= 0:
            continue
        x = np.arange(n) / SR
        acc = 1.0 if k % 4 == 0 else 0.62      # accent every four pulses
        body = np.sin(2 * np.pi * (68 - 26 * x / dur) * x) * np.exp(-x * 7.0)
        click = np.sin(2 * np.pi * 190 * x) * np.exp(-x * 55.0) * 0.22
        seg = (body + click) * acc
        # 4 ms attack so the sample never starts on a step
        a = max(1, int(0.004 * SR))
        seg[:a] *= np.linspace(0, 1, a)
        out[i0:i0 + n] += seg[:n]
    return weight * out


def _air(t, loop, weight):
    """Low-passed noise 'air' that swells once per loop (no seam, no hiss)."""
    rng = np.random.default_rng(7)
    noise = rng.normal(0, 1, len(t))
    # one-pole low pass twice: dark air, no fizz
    for _ in range(2):
        noise = np.convolve(noise, np.ones(48) / 48, 'same')
    swell = 0.5 + 0.5 * np.sin(2 * np.pi * (t / loop) - math.pi / 2)
    return weight * noise * (0.25 + 0.75 * swell)


def _tick(t, loop, weight, density=0.5):
    """Sparse metallic ticks — the 'clock' that makes suspense read as tense."""
    out = np.zeros_like(t)
    step = loop / max(1, int(round(loop / density)))
    for k in range(int(round(loop / step))):
        t0 = k * step
        i0 = int(round(t0 * SR))
        n = min(len(t) - i0, int(0.06 * SR))
        if n <= 0:
            continue
        x = np.arange(n) / SR
        seg = (np.sin(2 * np.pi * 1480 * x) + 0.5 * np.sin(2 * np.pi * 2210 * x)) * np.exp(-x * 90.0)
        out[i0:i0 + n] += seg[:n] * (0.8 if k % 2 else 0.45)
    return weight * out


def _shimmer(t, loop, weight):
    """Mid-band noise (600–1800 Hz) — what a phone speaker can actually hear.

    A sub-only bed is inaudible on the device these Shorts are watched on, so
    the bed needs a quiet mid layer to exist at all: band-limited noise with a
    slow swell, no hiss above 2 kHz.
    """
    rng = np.random.default_rng(19)
    noise = rng.normal(0, 1, len(t))
    lo = np.convolve(noise, np.ones(40) / 40, 'same')     # darken
    band = noise - lo                                     # ~>600 Hz
    band = np.convolve(band, np.ones(6) / 6, 'same')      # tame the top
    swell = 0.55 + 0.45 * _lfo(t, loop / 2, 1.1)
    return weight * band * swell


def build(name='bgm_docu_suspense_loop_01', fade=0.045):
    """One loop, mono float64, peak-normalised to -6 dBFS.

    The tonal parts close on their own (integer cycles, LFO periods that divide
    the loop), but the air is noise: without help the loop point is a step of
    ~0.12. The tail is therefore generated `fade` seconds past the loop end and
    wrapped into the head with an equal-power crossfade — the seam becomes a
    blend of two noise grains instead of a click.
    """
    spec = BED_SPECS[name]
    loop = float(spec['loop'])
    t = _t(loop + fade)
    x = _sub(t, loop, spec['sub'])
    x += _thump(t, loop, spec['pulse'], 0.55)
    x += _air(t, loop, spec['air'] * 0.35)
    x += _shimmer(t, loop, 0.10)
    # a quiet fifth above the drone keeps the bed tonal on small speakers
    x += 0.16 * np.sin(2 * np.pi * 220.0 * t) * (0.5 + 0.5 * _lfo(t, loop, 0.4))
    if spec['tension'] > 0:
        x += _tick(t, loop, 0.10, density=0.5)
        # a moving minor third above the drone: tension without melody
        x += 0.18 * np.sin(2 * np.pi * 164.81 * t) * (0.5 + 0.5 * _lfo(t, loop / 2))
    n_f = int(round(fade * SR))
    n_loop = len(x) - n_f
    if n_f > 0 and n_loop > n_f:
        w = np.sqrt(np.linspace(0.0, 1.0, n_f))       # equal-power crossfade
        head = x[:n_f] * w + x[n_loop:n_loop + n_f] * np.sqrt(np.maximum(0.0, 1.0 - w ** 2))
        x = np.concatenate([head, x[n_f:n_loop]])
    # DC block + soft knee, then a gentle fade so the loop point is inaudible
    x = x - np.mean(x)
    peak = np.max(np.abs(x)) + 1e-12
    x = np.tanh(x / peak * 1.6) / math.tanh(1.6)
    x *= 10 ** (-6 / 20) / (np.max(np.abs(x)) + 1e-12)
    return x


def write_bed(name, out_dir, stereo=True):
    import soundfile as sf
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    x = build(name)
    path = out_dir / f'{name}.wav'
    if stereo:
        # 12 ms haas on the right channel only: width without phase smear.
        # A circular shift keeps the loop closed — padding zeros would put a
        # 12 ms hole at every loop point.
        d = int(0.012 * SR)
        right = np.roll(x, d)
        sf.write(str(path), np.stack([x, right], 1), SR, subtype='PCM_24')
    else:
        sf.write(str(path), x, SR, subtype='PCM_24')
    return path


def main(argv=None):
    ap = argparse.ArgumentParser(description='Generate the factory BGM beds')
    ap.add_argument('--out', default=None, help='output folder (default assets/audio)')
    args = ap.parse_args(argv)
    root = Path(__file__).resolve().parents[1]
    out = Path(args.out) if args.out else root / 'assets' / 'audio'
    for name in BED_SPECS:
        p = write_bed(name, out)
        print(p, p.stat().st_size)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
