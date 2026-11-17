"""fc_before_after — top/bottom split or wipe between co-registered frames (Landsat-style dates)."""
import math
import os
import numpy as np
import skia
from fc_constants import W, H, clamp
import ggt_sprites as GS
import ggt_cinema_skills as CS
import fc_actors as FA
from fc_panel_util import make_label, pill_labels, register_extra_labels

_IMG = {}


def _load_frame(path, w, h):
    key = (path, w, h)
    if key in _IMG:
        return _IMG[key]
    from PIL import Image as _I
    p = path
    if not os.path.isabs(p):
        p = os.path.join(os.path.dirname(__file__), "assets", "direction", path)
    if not os.path.exists(p):
        arr = np.zeros((h, w, 4), np.uint8)
        arr[..., 3] = 255
        arr[..., 0] = 40
        arr[..., 1] = 90
        arr[..., 2] = 140
        im = skia.Image.fromarray(arr, colorType=skia.kRGBA_8888_ColorType)
    else:
        a = np.asarray(_I.open(p).convert("RGBA").resize((w, h), _I.BILINEAR))
        im = skia.Image.fromarray(np.ascontiguousarray(a), colorType=skia.kRGBA_8888_ColorType)
    _IMG[key] = im
    return im


class BeforeAfterFX(FA.FCActor):
    """Split or timelapse wipe between N co-registered images.  frames=[{file,year,label?}, ...], mode='split'|'wipe', cycle=2.5 s."""
    z = 37
    layer = "screen"
    phenomenon = True

    def __init__(s, t0, t1, frames, mode="split", cycle=2.5, margin=48, **kw):
        kw.setdefault("fi", 0.18)
        kw.setdefault("fo", 0.2)
        super().__init__(t0, t1, **kw)
        s.frames = list(frames)
        s.mode = mode
        s.cycle = float(cycle)
        s.margin = margin
        extras = []
        for i, fr in enumerate(s.frames):
            half = (H - 2 * s.margin - 160) // 2  # pills are centre-anchored; one per half in split mode
            extras.append(make_label(str(fr.get("year", fr.get("label", ""))), W // 2, s.margin + 40 + 40 + i * half if mode == "split" else s.margin + 28 + i * 52, size=40, delay=0.1 * i))
        register_extra_labels(s, extras + ([dict(s.label)] if s.label else []))

    def draw(s, cv, view, t):
        al = s.env(t)
        if not al:
            return
        dt = t - s.t0
        bob = s.bobv(dt)
        x0, y0 = s.margin, s.margin + 40
        x1, y1 = W - s.margin, H - s.margin - 120
        pw, ph = x1 - x0, y1 - y0
        n = max(1, len(s.frames))
        if s.mode == "wipe" and n > 1:
            idx = int(dt / s.cycle) % n
            nxt = (idx + 1) % n
            u = (dt % s.cycle) / s.cycle
            a_im = _load_frame(s.frames[idx]["file"], pw, ph)
            b_im = _load_frame(s.frames[nxt]["file"], pw, ph)
            cv.save()
            cv.translate(x0, y0)
            cv.drawImageRect(a_im, skia.Rect(0, 0, pw, ph), skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint(Alphaf=al))
            cv.save()
            sh = skia.GradientShader.MakeLinear([skia.Point(pw * u - 40, 0), skia.Point(pw * u + 40, 0)],
                                                [skia.Color4f(0, 0, 0, 0), skia.Color4f(0, 0, 0, 1)])
            cv.drawPaint(skia.Paint(Shader=sh, BlendMode=skia.BlendMode.kDstIn))
            cv.drawImageRect(b_im, skia.Rect(0, 0, pw, ph), skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint(Alphaf=al))
            cv.restore()
            cv.restore()
        else:
            half = ph // 2
            for i, fr in enumerate(s.frames[:2]):
                im = _load_frame(fr["file"], pw, half)
                dy = y0 + i * half
                cv.drawImageRect(im, skia.Rect(x0, dy, x1, dy + half), skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint(Alphaf=al))
            mid = y0 + half
            div = skia.Image.fromarray(np.full((3, pw, 4), [255, 255, 255, int(230 * al)], np.uint8), colorType=skia.kRGBA_8888_ColorType)
            cv.drawImageRect(div, skia.Rect(x0, mid - 1, x1, mid + 2), skia.SamplingOptions(skia.FilterMode.kLinear))
        import fc_panel_util as _PU; _PU.draw_extra_labels(s, cv, dt, bob, al)
        FA.draw_label(cv, s.label, dt, bob, al, s.f_lab)
