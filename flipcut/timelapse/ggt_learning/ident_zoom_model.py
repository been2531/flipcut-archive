"""Interpretable ident-zoom WHEN model and icon-size helpers.

Features (all available at line start, no future zoom):
  size_before   on-screen compact-object size (px @1080) just before the line
  quiet_s       seconds since the last camera move or cut
  beat_pos      intro / escalation / climax from position in the video
  named         narration names a specific place, ship, person or event
  shot          wide / route / chokepoint / other (scene type)

A shallow, deterministic decision tree is fit by the learner. Leaves fire
when their training usage rate is at or above a threshold chosen to hit
precision >= 0.5 when that is possible, otherwise the best F1.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

# typography-safe band, same as other GGT QC
_Y0, _Y1 = 0.12, 0.66

WIDE_BEATS = {"hook_3step_pullout", "establishing_or_other", "ending_payoff"}
ROUTE_BEATS = {"route_or_corridor"}
CHOKE_BEATS = {"battle_or_chokepoint_flash", "territory_shift", "comparison_or_reveal"}

_STOP = {
    "the", "this", "that", "these", "those", "then", "than", "they", "them",
    "their", "there", "here", "what", "when", "why", "which", "who", "how",
    "and", "but", "for", "with", "from", "into", "onto", "over", "after",
    "before", "well", "just", "like", "also", "back", "time", "so", "as",
    "a", "an", "of", "in", "on", "to", "at", "by", "or", "if", "not", "no",
    "is", "are", "was", "were", "be", "been", "being", "it", "its", "it's",
    "we", "you", "he", "she", "his", "her", "our", "your", "my", "me",
    "all", "some", "any", "more", "most", "very", "about", "up", "out",
    "now", "only", "even", "still", "way", "one", "two", "new", "old",
    "music", "applause",
}

_FEATURE_ORDER = ("size_before", "quiet_s", "beat_pos", "named", "shot")
_BEAT_POS_VALS = ("intro", "escalation", "climax")
_SHOT_VALS = ("wide", "route", "chokepoint", "other")


def _round(x, n=3):
    if x is None:
        return None
    return round(float(x), n)


def beat_pos(t: float, duration_s: float) -> str:
    if duration_s <= 0:
        return "escalation"
    u = max(0.0, min(1.0, float(t) / float(duration_s)))
    if u < 0.22:
        return "intro"
    if u >= 0.72:
        return "climax"
    return "escalation"


def shot_class(beat_type: str | None) -> str:
    b = beat_type or "unknown"
    if b in WIDE_BEATS:
        return "wide"
    if b in ROUTE_BEATS:
        return "route"
    if b in CHOKE_BEATS:
        return "chokepoint"
    return "other"


def has_named_referent(text: str) -> bool:
    """True when the line names a specific place, ship, person or event."""
    if not text:
        return False
    tokens = re.findall(r"[A-Za-z][A-Za-z'\-]*", text)
    caps = []
    for i, tok in enumerate(tokens):
        low = tok.lower().strip("'")
        if low in _STOP or len(low) < 2:
            continue
        # Mid-sentence capitals, or a capitalized word after a filler.
        if tok[0].isupper() and (i > 0 or len(tok) >= 5):
            caps.append(tok)
    if caps:
        return True
    # Lowercase captions: multi-word proper-ish patterns and obvious names.
    tl = " " + text.lower() + " "
    if re.search(r"\b(battle of|siege of|treaty of|ss |hms |mv |island of)\b", tl):
        return True
    return False


def icon_size_px_1080(bgr, cx: float | None = None, cy: float | None = None) -> float:
    """Compact salient object size near a zoom center (or frame center), @1080 width.

    Subtracts a median background so land fills drop out, then takes the
    largest reasonable component in a window around the center.
    """
    import cv2
    import numpy as np

    h, w = bgr.shape[:2]
    if h < 16 or w < 16:
        return 0.0
    scale = 1080.0 / w
    y0, y1 = int(_Y0 * h), int(_Y1 * h)
    if cx is None:
        cx = w / 2.0
    if cy is None:
        cy = 0.5 * (y0 + y1)
    rad = int(0.34 * min(w, max(16, y1 - y0)))
    x0, x1 = int(max(0, cx - rad)), int(min(w, cx + rad))
    ya, yb = int(max(y0, cy - rad)), int(min(y1, cy + rad))
    roi = bgr[ya:yb, x0:x1]
    if roi.size == 0:
        return 0.0
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    k = 21 if min(roi.shape[:2]) >= 40 else 11
    if k % 2 == 0:
        k += 1
    med = cv2.medianBlur(gray, k)
    diff = cv2.absdiff(gray, med)
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    score = cv2.addWeighted(diff, 0.75, hsv[:, :, 1], 0.25, 0)
    _, th = cv2.threshold(score, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    th = cv2.morphologyEx(th, cv2.MORPH_CLOSE,
                          cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    n, _, st, _ = cv2.connectedComponentsWithStats(th)
    best = 0.0
    area = roi.shape[0] * roi.shape[1]
    for i in range(1, n):
        a = int(st[i, cv2.CC_STAT_AREA])
        ww, hh = int(st[i, cv2.CC_STAT_WIDTH]), int(st[i, cv2.CC_STAT_HEIGHT])
        if a < 20 or a > 0.6 * area:
            continue
        if max(ww, hh) < 8 or min(ww, hh) < 4:
            continue
        if a / max(1, ww * hh) < 0.12:
            continue
        if ww > 0.85 * roi.shape[1] and hh > 0.85 * roi.shape[0]:
            continue
        px = max(ww, hh) * scale
        if 40.0 <= px <= 520.0:
            best = max(best, px)
    return _round(best, 1) or 0.0


def trusted_icon_sizes(vals) -> list[float]:
    return [float(v) for v in vals if v is not None and 80.0 <= float(v) <= 480.0]


def features_from_row(row: dict, rec: dict | None = None) -> dict:
    """Build the model feature dict for a used or unused ident_zoom row."""
    t = float(row.get("t0") or row.get("line_t0") or 0.0)
    duration = float((rec or {}).get("duration_s") or row.get("duration_s") or 0.0)
    if duration <= 0 and rec:
        samples = rec.get("samples") or []
        if samples:
            duration = float(samples[-1].get("t") or 0) + 0.2
    size = row.get("size_before_px")
    if size is None and rec:
        size = sample_size_at(rec, t)
    quiet = row.get("quiet_s")
    if quiet is None and rec:
        quiet = quiet_since(rec, t)
    return {
        "size_before": _round(size if size not in (None, 0) else None, 1),
        "quiet_s": _round(quiet if quiet is not None else 0.0, 3),
        "beat_pos": row.get("beat_pos") or beat_pos(t, duration),
        "named": bool(row.get("named") if "named" in row else has_named_referent(row.get("line") or "")),
        "shot": row.get("shot") or shot_class(row.get("beat_type")),
        "used": bool(row.get("used", True)),
    }


def sample_size_at(rec: dict, t: float) -> float | None:
    samples = rec.get("samples") or []
    if not samples:
        return None
    best, best_d = None, 1e9
    for s in samples:
        d = abs(float(s.get("t") or 0) - t)
        if d < best_d:
            best, best_d = s, d
    if best is None or best_d > 0.6:
        return None
    v = best.get("icon_px")
    if v is None or float(v) <= 0:
        v = best.get("size_px")
    return float(v) if v else None


def quiet_since(rec: dict, t: float, move_zoom: float = 8.0, move_pan: float = 0.025) -> float:
    last = 0.0
    for c in rec.get("cuts") or []:
        ct = float(c if not isinstance(c, dict) else (c.get("t") or c.get("t0") or 0))
        if 0 <= ct < t:
            last = max(last, ct)
    for s in rec.get("samples") or []:
        st = float(s.get("t") or 0)
        if st >= t:
            break
        z = s.get("zoom_in_pct_s")
        p = s.get("pan_h_s")
        if (z is not None and abs(float(z)) >= move_zoom) or (p is not None and float(p) >= move_pan):
            last = max(last, st)
        if s.get("is_cut"):
            last = max(last, st)
    return max(0.0, t - last)


# ---------------------------------------------------------------------------
# Deterministic shallow decision tree
# ---------------------------------------------------------------------------

def _feat_val(row: dict, name: str):
    v = row.get(name)
    if name in ("named",):
        return 1 if v else 0
    return v


def _gini(rows: list[dict]) -> float:
    n = len(rows)
    if n <= 0:
        return 0.0
    p = sum(1 for r in rows if r["used"]) / n
    return 2.0 * p * (1.0 - p)


def _candidate_thresholds(rows: list[dict], name: str) -> list:
    if name in ("beat_pos", "shot", "named"):
        vals = sorted({_feat_val(r, name) for r in rows if _feat_val(r, name) is not None},
                      key=lambda x: (str(type(x).__name__), str(x)))
        return vals
    nums = sorted({float(_feat_val(r, name)) for r in rows if _feat_val(r, name) is not None})
    if len(nums) <= 1:
        return []
    # Percentile-like midpoints, capped so the search stays small and stable.
    out = []
    for q in (10, 20, 30, 40, 50, 60, 70, 80, 90):
        i = int(round((q / 100.0) * (len(nums) - 1)))
        if 0 < i < len(nums):
            mid = 0.5 * (nums[i - 1] + nums[i])
            out.append(_round(mid, 2))
    # unique preserve order
    seen, uniq = set(), []
    for v in out:
        if v not in seen:
            seen.add(v)
            uniq.append(v)
    return uniq


def _split(rows: list[dict], name: str, thr) -> tuple[list[dict], list[dict], str]:
    if name in ("beat_pos", "shot"):
        left = [r for r in rows if _feat_val(r, name) == thr]
        right = [r for r in rows if _feat_val(r, name) != thr]
        return left, right, "eq"
    left = [r for r in rows if _feat_val(r, name) is not None and float(_feat_val(r, name)) <= float(thr)]
    right = [r for r in rows if not (r in left)]  # includes missing → right
    # missing should not use identity on rows (unstable). Recompute:
    right = [r for r in rows if _feat_val(r, name) is None or float(_feat_val(r, name)) > float(thr)]
    return left, right, "le"


def _best_split(rows: list[dict], min_leaf: int) -> dict | None:
    base = _gini(rows)
    n = len(rows)
    best = None
    best_key = None
    for name in _FEATURE_ORDER:
        for thr in _candidate_thresholds(rows, name):
            left, right, op = _split(rows, name, thr)
            if len(left) < min_leaf or len(right) < min_leaf:
                continue
            g = (len(left) / n) * _gini(left) + (len(right) / n) * _gini(right)
            gain = base - g
            key = (round(gain, 8), name, str(op), str(thr))
            if gain <= 1e-6:
                continue
            if best is None or key > best_key:
                best = {"feat": name, "thr": thr, "op": op, "gain": _round(gain, 5),
                        "left": left, "right": right}
                best_key = key
    return best


def _leaf(rows: list[dict]) -> dict:
    n = len(rows)
    n_used = sum(1 for r in rows if r["used"])
    rate = (n_used / n) if n else 0.0
    return {"leaf": True, "n": n, "n_used": n_used, "rate": _round(rate, 3)}


def _build(rows: list[dict], depth: int, max_depth: int, min_leaf: int) -> dict:
    if depth >= max_depth or len(rows) < 2 * min_leaf:
        return _leaf(rows)
    sp = _best_split(rows, min_leaf)
    if not sp:
        return _leaf(rows)
    return {
        "leaf": False,
        "feat": sp["feat"],
        "op": sp["op"],
        "thr": sp["thr"],
        "gain": sp["gain"],
        "left": _build(sp["left"], depth + 1, max_depth, min_leaf),
        "right": _build(sp["right"], depth + 1, max_depth, min_leaf),
    }


def _walk(node: dict, feat: dict) -> dict:
    if node.get("leaf"):
        return node
    name, op, thr = node["feat"], node["op"], node["thr"]
    v = _feat_val(feat, name)
    if op == "eq":
        branch = node["left"] if v == thr else node["right"]
    else:
        if v is None:
            branch = node["right"]
        else:
            branch = node["left"] if float(v) <= float(thr) else node["right"]
    return _walk(branch, feat)


def _leaves(node: dict) -> list[dict]:
    if node.get("leaf"):
        return [node]
    return _leaves(node["left"]) + _leaves(node["right"])


def _f1(p, r):
    if p is None or r is None or (p + r) == 0:
        return 0.0
    return 2 * p * r / (p + r)


def _eval_tau(rows: list[dict], tree: dict, tau: float) -> dict:
    tp = fp = fn = tn = 0
    for r in rows:
        pred = float(_walk(tree, r)["rate"] or 0) >= tau
        used = bool(r["used"])
        if pred and used:
            tp += 1
        elif pred and not used:
            fp += 1
        elif (not pred) and used:
            fn += 1
        else:
            tn += 1
    prec = tp / (tp + fp) if (tp + fp) else None
    reca = tp / (tp + fn) if (tp + fn) else None
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "precision": _round(prec, 3) if prec is not None else None,
            "recall": _round(reca, 3) if reca is not None else None,
            "f1": _round(_f1(prec or 0.0, reca or 0.0), 3)}


def choose_tau(rows: list[dict], tree: dict) -> tuple[float, dict]:
    """Prefer tau with precision >= 0.5 and best F1; else best F1."""
    rates = sorted({lf["rate"] for lf in _leaves(tree) if lf["rate"] is not None})
    candidates = sorted(set([0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6] + list(rates)))
    best_ok, best_any, meas_ok, meas_any = None, None, None, None
    for tau in candidates:
        ev = _eval_tau(rows, tree, tau)
        key = (ev["f1"] or 0, ev["recall"] or 0, ev["precision"] or 0, -tau)
        if ev["precision"] is not None and ev["precision"] >= 0.5 - 1e-9:
            if best_ok is None or key > best_ok:
                best_ok, meas_ok = key, (tau, ev)
        if best_any is None or key > best_any:
            best_any, meas_any = key, (tau, ev)
    if meas_ok:
        return meas_ok
    return meas_any if meas_any else (0.5, _eval_tau(rows, tree, 0.5))


def fit_ident_zoom_tree(used_rows: list[dict], unused_rows: list[dict],
                        recs: dict | None = None,
                        max_depth: int = 3, min_leaf: int = 12) -> dict:
    rows = []
    for r in used_rows:
        rec = (recs or {}).get(r.get("id")) if recs else None
        feat = features_from_row({**r, "used": True}, rec)
        feat["id"] = r.get("id")
        rows.append(feat)
    for r in unused_rows:
        rec = (recs or {}).get(r.get("id")) if recs else None
        feat = features_from_row({**r, "used": False}, rec)
        feat["id"] = r.get("id")
        rows.append(feat)
    tree = _build(rows, 0, max_depth, min_leaf)
    tau, ev = choose_tau(rows, tree)
    return {
        "type": "decision_tree",
        "features": list(_FEATURE_ORDER),
        "max_depth": max_depth,
        "min_leaf": min_leaf,
        "tau": _round(float(tau), 3),
        "tree": tree,
        "train": ev,
        "n_train": len(rows),
        "n_used": sum(1 for r in rows if r["used"]),
    }


def predict_ident_zoom(model: dict | None, feat: dict) -> bool:
    if not model or not model.get("tree"):
        return False
    leaf = _walk(model["tree"], feat)
    return float(leaf.get("rate") or 0) >= float(model.get("tau") or 0.5)


def loocv_ident_zoom(used_rows: list[dict], unused_rows: list[dict],
                     recs: dict | None = None,
                     min_used: int = 2) -> dict:
    """Leave-one-video-out P/R for ident_zoom on GGT videos with enough events."""
    by_id: dict[str, dict] = {}
    for r in used_rows:
        by_id.setdefault(r.get("id"), {"used": [], "unused": []})["used"].append(r)
    for r in unused_rows:
        by_id.setdefault(r.get("id"), {"used": [], "unused": []})["unused"].append(r)
    ids = sorted(i for i, b in by_id.items() if len(b["used"]) >= min_used)
    per = []
    for hid in ids:
        tr_u, tr_n = [], []
        for i, b in by_id.items():
            if i == hid:
                continue
            tr_u.extend(b["used"])
            tr_n.extend(b["unused"])
        if len(tr_u) < 8:
            continue
        model = fit_ident_zoom_tree(tr_u, tr_n, recs)
        ho_u, ho_n = by_id[hid]["used"], by_id[hid]["unused"]
        rows = []
        for r, used in ((x, True) for x in ho_u):
            rec = (recs or {}).get(r.get("id")) if recs else None
            feat = features_from_row({**r, "used": used}, rec)
            rows.append(feat)
        for r in ho_n:
            rec = (recs or {}).get(r.get("id")) if recs else None
            rows.append(features_from_row({**r, "used": False}, rec))
        ev = _eval_tau(rows, model["tree"], model["tau"])
        ev["id"] = hid
        ev["n_used"] = len(ho_u)
        ev["tau"] = model["tau"]
        per.append(ev)
    precs = [e["precision"] for e in per if e["precision"] is not None]
    recs_v = [e["recall"] for e in per if e["recall"] is not None]
    # micro
    tp = sum(e["tp"] for e in per)
    fp = sum(e["fp"] for e in per)
    fn = sum(e["fn"] for e in per)
    tn = sum(e["tn"] for e in per)
    mp = tp / (tp + fp) if (tp + fp) else None
    mr = tp / (tp + fn) if (tp + fn) else None
    return {
        "n_videos": len(per),
        "mean_precision": _round(sum(precs) / len(precs), 3) if precs else None,
        "mean_recall": _round(sum(recs_v) / len(recs_v), 3) if recs_v else None,
        "micro_precision": _round(mp, 3) if mp is not None else None,
        "micro_recall": _round(mr, 3) if mr is not None else None,
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "target_precision": 0.5,
        "target_recall": 0.5,
        "hit_target": bool((sum(precs) / len(precs) if precs else 0) >= 0.5
                           and (sum(recs_v) / len(recs_v) if recs_v else 0) >= 0.5),
        "per_video": per,
    }


def summarize_tree(model: dict, limit: int = 8) -> list[str]:
    """Plain-language fire rules from the tree leaves that predict zoom."""
    lines = []

    def walk(node, conds):
        if node.get("leaf"):
            if float(node.get("rate") or 0) >= float(model.get("tau") or 0.5):
                desc = " and ".join(conds) if conds else "always"
                lines.append(f"zoom when {desc} (rate={node['rate']}, n={node['n']})")
            return
        feat, op, thr = node["feat"], node["op"], node["thr"]
        if op == "eq":
            walk(node["left"], conds + [f"{feat}={thr}"])
            walk(node["right"], conds + [f"{feat}!={thr}"])
        else:
            walk(node["left"], conds + [f"{feat}<={thr}"])
            walk(node["right"], conds + [f"{feat}>{thr}"])

    if model and model.get("tree"):
        walk(model["tree"], [])
    return lines[:limit]
