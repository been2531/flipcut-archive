"""Easing curves and a keyframe camera track."""
from __future__ import annotations

import math
from typing import Dict, List


def clamp01(x: float) -> float:
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def smoothstep(x: float) -> float:
    x = clamp01(x)
    return x * x * (3 - 2 * x)


def ease_in_cubic(x: float) -> float:
    x = clamp01(x)
    return x * x * x


def ease_out_cubic(x: float) -> float:
    x = clamp01(x)
    return 1 - (1 - x) ** 3


def ease_in_out_cubic(x: float) -> float:
    x = clamp01(x)
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def ease_in_expo(x: float) -> float:
    x = clamp01(x)
    return 0.0 if x == 0 else 2 ** (10 * x - 10)


def ease_out_expo(x: float) -> float:
    x = clamp01(x)
    return 1.0 if x == 1 else 1 - 2 ** (-10 * x)


def ease_in_out_quint(x: float) -> float:
    x = clamp01(x)
    return 16 * x ** 5 if x < 0.5 else 1 - (-2 * x + 2) ** 5 / 2


EASINGS = {
    "linear": lambda x: clamp01(x),
    "smooth": smoothstep,
    "in_cubic": ease_in_cubic,
    "out_cubic": ease_out_cubic,
    "in_out_cubic": ease_in_out_cubic,
    "in_expo": ease_in_expo,
    "out_expo": ease_out_expo,
    "in_out_quint": ease_in_out_quint,
}


class Track:
    """Piecewise interpolated camera channels.

    Keys are dicts with a time `t` plus any channel in `channels`. `ease` on a key names the
    easing used on the segment that starts at that key. `dist` is interpolated in log space so
    that zoom speed feels constant in the perceptual sense.
    """

    CHANNELS = ("lat", "lon", "dist", "fov", "roll")

    def __init__(self, keys: List[Dict], channels=CHANNELS):
        self.keys = sorted(keys, key=lambda k: k["t"])
        self.channels = channels
        first = self.keys[0]
        for ch in channels:
            for k in self.keys:
                k.setdefault(ch, first.get(ch, 0.0))

    def at(self, t: float) -> Dict[str, float]:
        keys = self.keys
        if t <= keys[0]["t"]:
            return {ch: float(keys[0][ch]) for ch in self.channels}
        if t >= keys[-1]["t"]:
            return {ch: float(keys[-1][ch]) for ch in self.channels}
        for a, b in zip(keys[:-1], keys[1:]):
            if a["t"] <= t <= b["t"]:
                span = b["t"] - a["t"]
                u = 0.0 if span <= 0 else (t - a["t"]) / span
                e = EASINGS[a.get("ease", "in_out_cubic")](u)
                out = {}
                for ch in self.channels:
                    av, bv = float(a[ch]), float(b[ch])
                    if ch == "dist":
                        out[ch] = math.exp(math.log(av) + (math.log(bv) - math.log(av)) * e)
                    elif ch == "lon":
                        d = (bv - av + 540.0) % 360.0 - 180.0
                        out[ch] = av + d * e
                    else:
                        out[ch] = av + (bv - av) * e
                return out
        return {ch: float(keys[-1][ch]) for ch in self.channels}
