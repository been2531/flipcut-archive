"""Per-move mode classification from the in-page moment/translation aggregates."""
from __future__ import annotations
import json, numpy as np

def classify(win, cuts, dur):
    """win = [label, n, panX, panY, zoomK, rRatio, dcx, dcy, eMean, ratioMed, massRatio]"""
    label, n = win[0], win[1]
    if len(win) < 11:
        return dict(label=label, mode='short', pan=0.0, zoom=1.0)
    panX, panY, k, rr = win[2], win[3], win[4], win[5]
    pan = float(np.hypot(panX, panY))
    t0 = None
    kind = label[0]
    if kind == 'h':
        if pan >= 0.04 : return dict(label=label, mode='creep-move', pan=pan, zoom=k)
        if rr <= 0.92: return dict(label=label, mode='creep-zoomout', pan=pan, zoom=k)
        if rr >= 1.08: return dict(label=label, mode='creep-zoomin', pan=pan, zoom=k)
        return dict(label=label, mode='hold-static', pan=pan, zoom=k)
    # a move window that contains an editorial cut is a cut, not a camera move
    # (cuts list is passed separately; caller overrides)
    if pan >= 0.12:
        return dict(label=label, mode='pan/track', pan=pan, zoom=k)
    if k <= 0.94 or rr <= 0.90:
        return dict(label=label, mode='zoom-out', pan=pan, zoom=k)
    if k >= 1.06 or rr >= 1.10:
        return dict(label=label, mode='zoom-in', pan=pan, zoom=k)
    if win[9] >= 0.80:
        return dict(label=label, mode='content-change', pan=pan, zoom=k)
    return dict(label=label, mode='small/mixed', pan=pan, zoom=k)
