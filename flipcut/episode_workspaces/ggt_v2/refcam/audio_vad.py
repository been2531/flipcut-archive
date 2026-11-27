"""Speech activity of the reference narration + alignment with the camera-motion curve."""
from __future__ import annotations
import wave
import numpy as np

WAV = "/workspace/downloads/ggt_uk_audiocap.wav"


def load_audio(path=WAV):
    w = wave.open(path)
    sr = w.getframerate()
    n = w.getnframes()
    raw = w.readframes(n)
    a = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    return a, sr


def envelope(a, sr):
    win = int(0.02 * sr)
    hop = int(0.01 * sr)
    n = (len(a) - win) // hop
    env = np.array([np.sqrt(np.mean(a[i * hop:i * hop + win] ** 2) + 1e-12) for i in range(n)])
    t = np.arange(n) * hop / sr
    return t, env


def speech_mask(t, env, rel_db=-26.0, min_gap=0.12, min_seg=0.10):
    db = 20 * np.log10(env + 1e-9)
    thr = np.percentile(db, 90) + rel_db
    on = db > thr
    # close short gaps
    gap = int(min_gap / 0.01)
    i = 0
    while i < len(on):
        if not on[i]:
            j = i
            while j < len(on) and not on[j]:
                j += 1
            if i > 0 and j < len(on) and (j - i) <= gap:
                on[i:j] = True
            i = j
        else:
            i += 1
    # drop short segments
    i = 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j]:
                j += 1
            if (j - i) * 0.01 < min_seg:
                on[i:j] = False
            i = j
        else:
            i += 1
    return on


def segments(t, on):
    segs = []
    i = 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j]:
                j += 1
            segs.append((float(t[i]), float(t[j - 1])))
            i = j
        else:
            i += 1
    return segs


if __name__ == "__main__":
    a, sr = load_audio()
    t, env = envelope(a, sr)
    on = speech_mask(t, env)
    segs = segments(t, on)
    print("speech coverage %.1f%%" % (100 * on.mean()))
    print(f"{'#':>2} {'start':>7} {'end':>7} {'dur':>5}")
    for i, (s, e) in enumerate(segs):
        print(f"{i:2d} {s:7.2f} {e:7.2f} {e-s:5.2f}")
    np.savez("/workspace/work/ggt_v2/refcam/audio_env.npz", t=t, env=env, on=on)
