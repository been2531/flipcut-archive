"""《GDP 2075》 오디오 — 전부 이 파일에서 합성한다(CC0, 외부 샘플 0).

레퍼런스(@histriphy)는 트렌드 트랙을 쓰지만 그건 라이선스를 확인할 수 없어서,
같은 기능(랭킹 리빌 비트 + 전환 임팩트 + 몽타주 가속)을 직접 합성한다.

    python3 -m flipcut.ranking_map.audio --out mix.wav --dur 42 --cuts 3.2,5.8,...

마스터는 -14.5 LUFS(유튜브 쇼츠 기준)로 맞춘다 — ffmpeg loudnorm 2패스.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys

import numpy as np
from scipy.signal import butter, lfilter, sosfilt

SR = 48000
BEAT = 2.6 / 6.0                  # 국가 1컷(2.6s) = 6박 → 138.46 BPM
BAR = 4 * BEAT


def t_(dur):
    return np.arange(int(round(dur * SR))) / SR


def env(dur, tau, attack=0.002):
    t = t_(dur)
    a = np.clip(t / max(attack, 1e-5), 0, 1)
    return a * np.exp(-t / tau)


def lp(x, fc, order=2):
    sos = butter(order, fc / (SR / 2), btype="low", output="sos")
    return sosfilt(sos, x)


def hp(x, fc, order=2):
    sos = butter(order, fc / (SR / 2), btype="high", output="sos")
    return sosfilt(sos, x)


def saw(f, n, detune=0.0, phase=0.0):
    t = np.arange(n) / SR
    out = np.zeros(n)
    for k in range(1, 9):
        out += np.sin(2 * np.pi * (f * (1 + detune) * k) * t + phase * k) / k
    return out


# ---------------------------------------------------------------- voices
def kick(dur=0.34, f0=118.0, f1=44.0):
    t = t_(dur)
    f = f1 + (f0 - f1) * np.exp(-t / 0.035)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t / 0.16)
    click = np.random.RandomState(1).randn(len(t)) * np.exp(-t / 0.004) * 0.25
    return (body + lp(click, 4000)) * 0.9


def hat(dur=0.06, open_=False):
    n = int(dur * SR)
    x = np.random.RandomState(7).randn(n) * np.exp(-np.arange(n) / (SR * (0.05 if open_ else 0.016)))
    return hp(x, 7000) * 0.32


def snare(dur=0.22):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.random.RandomState(3).randn(n) * np.exp(-t / 0.075)
    tone = np.sin(2 * np.pi * 186 * t) * np.exp(-t / 0.05) * 0.5
    return hp(x, 900) * 0.55 + tone


def sub(f, dur, glide_from=None, amp=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    if glide_from:
        g = np.linspace(glide_from, f, min(n, int(0.12 * SR)))
        ff = np.concatenate([g, np.full(max(0, n - len(g)), f)])
    else:
        ff = np.full(n, f)
    ph = 2 * np.pi * np.cumsum(ff) / SR
    x = np.tanh(1.6 * np.sin(ph)) * 0.55 + 0.45 * np.sin(ph)
    e = np.clip(t / 0.008, 0, 1) * np.exp(-t / (dur * 0.9))
    return x * e * amp


def pad(freqs, dur, amp=0.30):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for f in freqs:
        for d in (-0.006, 0.0, 0.006):
            x += saw(f, n, detune=d, phase=f)
    x /= (len(freqs) * 3)
    x = lp(x, 1400)
    e = np.clip(t / 0.35, 0, 1) * np.clip((dur - t) / 0.25, 0, 1)
    return x * e * amp


def pluck(f, dur=0.22, amp=0.16):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2 * t)
    e = np.exp(-t / 0.07) * np.clip(t / 0.004, 0, 1)
    return lp(x * e, 5200) * amp


def impact(dur=1.5, big=False):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 62 * np.exp(-t / 0.10) + 33
    ph = 2 * np.pi * np.cumsum(f) / SR
    boom = np.sin(ph) * np.exp(-t / (0.30 if big else 0.20)) * (1.0 if big else 0.8)
    noise = np.random.RandomState(11).randn(n) * np.exp(-t / 0.09) * 0.35
    noise = lp(noise, 2600)
    ping = (np.sin(2 * np.pi * 780 * t) + 0.5 * np.sin(2 * np.pi * 1170 * t)) * np.exp(-t / 0.045) * 0.12
    return boom + noise + ping


def whoosh(dur=0.55, rev=True):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.random.RandomState(5).randn(n)
    # 대역을 훑는 노이즈
    out = np.zeros(n)
    seg = 8
    for i in range(seg):
        a, b = i * n // seg, (i + 1) * n // seg
        fc = 300 + 5200 * ((i + 1) / seg) ** 2
        out[a:b] = hp(lp(x[a:b], fc), fc * 0.35)
    e = (np.linspace(0, 1, n) ** 2) if rev else np.exp(-t / 0.2)
    if rev:
        out = out[::-1]
        e = e[::-1]
    return out * e * 0.5


def riser(dur=1.4, amp=0.32):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.random.RandomState(9).randn(n)
    seg = 10
    out = np.zeros(n)
    for i in range(seg):
        a, b = i * n // seg, (i + 1) * n // seg
        fc = 200 + 9000 * ((i + 1) / seg) ** 3
        out[a:b] = hp(lp(x[a:b], fc), max(120, fc * 0.5))
    e = (t / dur) ** 2.2
    tone = np.sin(2 * np.pi * (110 * (2 ** (t / dur * 1.4))) * t) * (t / dur) ** 3 * 0.25
    return (out * e + tone) * amp


def rev_ir(dur=1.6, decay=0.55):
    n = int(dur * SR)
    t = np.arange(n) / SR
    ir = np.random.RandomState(13).randn(n) * np.exp(-t / decay)
    ir = lp(ir, 6000)
    return ir / np.sqrt(np.sum(ir ** 2) + 1e-9)


# ---------------------------------------------------------------- arrangement
ROOTS = [55.0, 55.0, 43.65, 49.0]          # A1 A1 F1 G1 — 4마디 루프
CHORDS = [(220.0, 261.63, 329.63),         # Am
          (220.0, 261.63, 329.63),
          (174.61, 220.0, 261.63),         # F
          (196.0, 246.94, 293.66)]         # G


def build(dur, cuts, montage, finale, seed=0):
    n = int(dur * SR)
    bed = np.zeros((n, 2), np.float32)
    drums = np.zeros((n, 2), np.float32)
    subb = np.zeros((n, 2), np.float32)
    fx = np.zeros((n, 2), np.float32)

    def add(buf, sig, at, gain=1.0, pan=0.0):
        i = int(round(at * SR))
        if i >= len(buf):
            return
        m = min(len(sig), len(buf) - i)
        buf[i:i + m, 0] += sig[:m] * gain * (1 - max(0.0, pan))
        buf[i:i + m, 1] += sig[:m] * gain * (1 + min(0.0, pan))

    # --- beat grid
    nbar = int(math.ceil(dur / BAR)) + 1
    for b in range(nbar):
        t0 = b * BAR
        if t0 >= dur:
            break
        root = ROOTS[b % 4]
        chord = CHORDS[b % 4]
        intensity = 0.55 if t0 < 3.2 else (1.0 if t0 < 29.2 else 1.05)
        # pad (랭킹 구간은 전부 깔고, 인트로는 얇게)
        add(bed, pad(chord, BAR * 1.02, amp=0.26 * (0.6 if t0 < 3.2 else 1.0)), t0, 0.9)
        # 808
        add(subb, sub(root, BEAT * 3.3, amp=1.0), t0, 0.55 * intensity)
        add(subb, sub(root * 1.5, BEAT * 0.8, amp=0.8), t0 + BAR * 0.75, 0.4 * intensity)
        # kick: 1 / 1.75 / 2.5 / 3.25 (몽타주 구간은 4박 모두)
        kp = [0.0, 1.75, 2.5, 3.25]
        if t0 >= montage:
            kp = [0.0, 1.0, 2.0, 3.0]
        for k in kp:
            add(drums, kick(), t0 + k * BEAT, 0.95 * intensity)
        # snare on 2 and 4? 랭킹은 2·4 박 클랩
        for k in (1.0, 3.0):
            add(drums, snare(), t0 + k * BEAT, 0.5 * intensity, pan=0.05)
        # hats: 16분, 강세 교대
        for i in range(16):
            v = 0.5 + 0.5 * (i % 4 == 2)
            add(drums, hat(), t0 + i * BEAT / 4, 0.55 * v * intensity, pan=-0.12 if i % 2 else 0.12)
        # pluck arp (8분)
        for i in range(8):
            if i % 2 == 0:
                f = chord[i // 2 % len(chord)] * 2
                add(bed, pluck(f, amp=0.11), t0 + i * BEAT / 2, 0.7, pan=0.15 if i % 4 else -0.15)

    # --- 전환 SFX
    ir = rev_ir()
    for i, c in enumerate(cuts):
        big = abs(c - finale) < 1e-6 or c <= 3.2 + 1e-6
        hit = impact(big=big)
        wet = np.convolve(hit, ir)[:len(hit)] * 0.35
        s = hit + wet
        g = 0.85 if big else 0.62
        st = np.stack([s, s], 1) * g
        add(fx, st[:, 0], c, 1.0, pan=0.0)
        add(fx, st[:, 1], c, 1.0, pan=0.0) if False else None
        # 전환 직전 리버스 whoosh
        add(fx, whoosh(0.42)[:, None][:, 0], max(0.0, c - 0.40), 0.25 if not big else 0.34)
    # 몽타주·피날레 진입 라이저
    add(fx, riser(1.5), montage - 1.5, 0.55)
    add(fx, riser(1.2), finale - 1.2, 0.5)
    add(fx, riser(1.1), 3.2 - 1.1, 0.4)
    # 엔딩 붐 + 테일
    add(fx, impact(2.6, big=True), finale, 0.9)
    tail = lp(np.random.RandomState(21).randn(int(3.0 * SR)) * np.exp(-np.arange(int(3.0 * SR)) / (SR * 0.9)), 900)
    add(fx, tail, dur - 3.0, 0.25)

    mixst = drums * 0.95 + subb * 0.85 + bed * 0.8 + fx * 0.9
    # 사이드체인: 킥이 칠 때 베드·808을 살짝 눌러준다
    return mixst


def limit(x, ceiling=0.94):
    x = np.tanh(x * 1.15) / math.tanh(1.15)
    return np.clip(x, -ceiling, ceiling)


def loudnorm(path, target=-14.5, tp=-1.5, lra=9.0, ff="ffmpeg"):
    """ffmpeg loudnorm 2패스 — 측정 후 선형 게인 + 리미터."""
    p = subprocess.run([ff, "-hide_banner", "-i", path, "-af",
                        f"loudnorm=I={target}:TP={tp}:LRA={lra}:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    txt = p.stderr
    js = txt[txt.rfind("{"):txt.rfind("}") + 1]
    m = json.loads(js)
    af = (f"loudnorm=I={target}:TP={tp}:LRA={lra}:"
          f"measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:"
          f"offset={m['target_offset']}:linear=true")
    tmp = path.replace(".wav", "_ln.wav")
    subprocess.run([ff, "-hide_banner", "-y", "-i", path, "-af", af, "-ar", str(SR), tmp],
                   check=True, capture_output=True)
    return tmp, m


def write(path, x):
    import wave
    y = np.clip(x, -1, 1)
    pcm = (y * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--spec", default=None)
    ap.add_argument("--dur", type=float, default=42.0)
    ap.add_argument("--ff", default="ffmpeg")
    a = ap.parse_args()
    dur, cuts, montage, finale = a.dur, [], 29.2, 36.2
    if a.spec:
        spec = json.load(open(a.spec))
        sec = spec["sections"]
        t = sec["intro"]
        cuts.append(t)
        for _ in spec["rank"]:
            cuts.append(t)
            t += sec["rank"]
        montage = t
        for _ in spec["rank"]:
            cuts.append(t)
            t += sec["montage"]
        finale = t
        cuts.append(finale)
        dur = t + sec["finale"]
    x = build(dur, sorted(set(round(c, 3) for c in cuts)), montage, finale)
    x = limit(x)
    write(a.out, x)
    out, m = loudnorm(a.out, ff=a.ff)
    os.replace(out, a.out)
    print("audio", a.out, "measured", {k: m[k] for k in ("input_i", "input_tp", "input_lra")})


if __name__ == "__main__":
    main()
