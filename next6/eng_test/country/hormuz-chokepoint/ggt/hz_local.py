"""hormuz-chokepoint LOCAL fixes (t701u/t702u, 2026-10-30; shared gates [caption-occlusion]/[mixed-scale-ships] are being added
by the panama job - this file only touches this episode):
  1. consistent ship scale: every traffic tanker in a shot has the same length, and it shrinks with the camera
     (px * clamp((K_REF / view_km) ** 0.7, 0.35, 1.3)), so pull-backs show distant ships instead of 60-km toy tokens;
  2. graphics never cover the captions: every graphic map actor (ships + wakes, lanes, routes, fills, pins) is faded out
     between y=FADE0 and y=FADE1, well above the caption band (~1330-1420 px).  Sea / light grades are untouched."""
import math, skia
import fc_hero as HR
from gt import W, H
K_REF = 215.0
FADE0, FADE1 = 1080.0, 1250.0
SKIP = ("SeaSurfaceFX", "DaylightClarityFX", "CountryLabel", "BigNum")
def _scale(view): return max(0.35, min(1.3, (K_REF / max(HR.view_km(view), 1e-3)) ** 0.7))
def _fade(cv):
    gp = skia.Paint(BlendMode=skia.BlendMode.kDstIn)
    gp.setShader(skia.GradientShader.MakeLinear([(0, 0), (0, H)], [skia.Color4f(1, 1, 1, 1), skia.Color4f(1, 1, 1, 1), skia.Color4f(1, 1, 1, 0), skia.Color4f(1, 1, 1, 0)],
                                                [0.0, FADE0 / H, FADE1 / H, 1.0]))
    cv.drawPaint(gp)
def apply(ep):
    for a in ep.actors:
        n = type(a).__name__
        if any(n.endswith(s) or n == s for s in SKIP): continue
        orig = a.draw
        riders = getattr(a, "riders", None)
        if riders:
            for r in riders: r["px0"] = r["px"]
        def draw(cv, view, t, orig=orig, riders=riders):
            if riders:
                f = _scale(view)
                for r in riders: r["px"] = r["px0"] * f
            cv.saveLayer(skia.Rect(0, 0, W, H), None); orig(cv, view, t); _fade(cv); cv.restore()
        a.draw = draw
