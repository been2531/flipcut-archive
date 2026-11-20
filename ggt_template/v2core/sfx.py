"""Event-driven SFX for the v2 engine — one place, measured, in the -14 LUFS mix.

The v2 mix used to place *one* generic sound per beat, only for six overlay
kinds, and nothing at all for camera bursts, plate turns, the wordmark, photo
insets or 3D props — so a 60 s montage of graphic entrances played almost silent
between the six hits it did have.

The bank is the archive's own (`modules.narrate._sfx_bank`: synthetic and
licence-free, so nothing new enters the asset tree) and every event is now driven
by what actually happens on screen:

| trigger | measured from | sound |
|---|---|---|
| camera burst start | `camera_burst.Camera.burst_events()` | `whoosh`, gain by peak px/frame |
| plate state turn / hard cut | story beats + `cam` `transition: cut` | `stamp` (turn) / `boom` (cut) |
| `flash` overlay | overlay window | `whooshL` |
| wordmark / display / number | overlay entry | `label` / `boom` / `popb` |
| chip / flag_card / hex_badge / quote | overlay entry | `popb` / `label` / `stamp` |
| inset / archive / prop / blast | overlay entry | `stamp` / `popb` (prop lighter) |
| region fill start | `plate.fills` a | `fill` |

Events closer than `MIN_GAP` merge (the loudest wins) so a busy beat cannot turn
into a machine gun. `track()` returns the mono buffer plus the event list that
`mix_report.json` records.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

SR = 48000
MIN_GAP = 0.085          # seconds; two hits closer than this read as one
MIX_CEIL = 0.89          # keep the sum of hits under the master headroom

# kind → (sound, dBFS relative to the voice RMS)
KIND_SFX = {
    "wordmark": ("label", -15.0),
    "display": ("boom", -17.0),
    "number": ("popb", -18.0),
    "chip": ("popb", -21.0),
    "flag_card": ("popb", -19.0),
    "hex_badge": ("stamp", -18.0),
    "quote": ("popb", -20.0),
    "blast": ("stamp", -14.0),
    "prop": ("popb", -23.0),
    "inset": ("stamp", -16.0),
    "archive": ("popb", -18.0),
    "danger": ("boom", -14.0),
    "measure": ("fill", -22.0),
    "route": ("fill", -24.0),
    "label": ("label", -26.0),
    "capital": ("label", -27.0),
    "pulse": ("boom", -16.0),
    "gauge": ("fill", -20.0),
    "border": ("fill", -22.0),
    "split": ("fill", -20.0),
    "rider": ("popb", -24.0),
    "beacon": ("popb", -21.0),
    "magnifier": ("whoosh", -18.0),
    "thumb": ("popb", -20.0),
    "emblem": ("stamp", -18.0),
}


def _rms(v):
    v = np.asarray(v, np.float32)
    return float(np.sqrt(np.mean(v ** 2)) + 1e-12)


def events(story, tl, cam=None) -> list:
    """Every SFX the timeline asks for: [(t, name, db, why)] sorted by time."""
    out = []
    beats = list(zip(story["beats"], tl["beats"]))
    prev_plate = None
    for b, tb in beats:
        # plate turn / hard cut
        st = (b.get("plate") or {}).get("state")
        cut = any(len(m) > 4 and m[4] == "cut" for m in (b.get("cam") or {}).get("moves") or [])
        if cut:
            out.append((tb["t0"], "boom", -12.0, "hard cut"))
        elif prev_plate is not None and st != prev_plate:
            out.append((tb["t0"], "stamp", -19.0, f"plate {prev_plate}->{st}"))
        prev_plate = st if st is not None else prev_plate
        # region fills
        for f in (b.get("plate") or {}).get("fills") or []:
            at = tb["t0"] + float(f.get("a", 0))
            out.append((at, "fill", -24.0, "region fill"))
        # cutout & straighten: the ink leaves the paper, each ribbon lands on the
        # board, and the difference reading is set down (all from the beat's own
        # `cutout` spec, so a board of N ribbons needs no change here)
        cu = b.get("cutout")
        if cu:
            lift = float((cu.get("dim") or [0.0])[0])
            out.append((tb["t0"] + lift, "whooshL", -17.0, "cutout lift"))
            pulls = []
            for r in cu.get("ribbons") or []:
                land = float((r.get("fly") or [0.0, 0.8])[1])
                pulls.append(float((r.get("pull") or [0.0, 0.8])[1]))
                out.append((tb["t0"] + land, "stamp", -19.0,
                            f"ribbon {r.get('name', '')}".strip()))
            if cu.get("diff") and pulls:
                out.append((tb["t0"] + max(pulls) + 0.70, "popb", -20.0, "gap reading"))
        # overlay entrances
        for ov in b.get("overlays") or []:
            at = tb["t0"] + float(ov.get("a", 0))
            kind = ov.get("kind")
            if ov.get("_continued"):
                continue            # a persistent line / prop does not re-enter
            if kind == "pipeline":
                # tied to the build, not to a camera key: the draw-on starts, each
                # pump station clicks as the head reaches it, the dimension lands
                import stage
                out.append((at, "fill", -21.0, "pipeline build"))
                for k, ts in enumerate(stage.station_times(ov, at)):
                    out.append((ts, "popb", -24.0, f"station {k + 1}"))
                if ov.get("measure"):
                    out.append((at + float(ov.get("build", 2.4)) + 0.05, "label", -24.0,
                                "pipeline measure"))
                continue
            if kind == "number" and ov.get("count_from") is not None:
                out.append((at + float(ov.get("count_dur", 0.8)), "popb", -20.0, "count lands"))
            if kind == "flash":
                out.append((at, "whooshL", -16.0, "flash"))
                continue
            name_db = KIND_SFX.get(kind)
            if name_db:
                out.append((at, name_db[0], name_db[1], kind))
            if kind == "route" and ov.get("gap"):
                g = ov["gap"].get("size", 0.075)
                out.append((at + float(ov.get("reveal", 0.0)), "stamp", -15.0,
                            f"route gap x {g:.3f}W"))
    # camera bursts (whoosh scaled by peak speed)
    if cam is not None:
        try:
            from gv2 import H
            for e in cam.burst_events(0.0, None):
                pxf = float(e["dist"]) * H / max(1e-3, float(e["L"]) * 30.0)
                db = -31.0 + min(13.0, 0.30 * pxf)
                out.append((float(e["t0"]), "whoosh", db,
                            f"burst {pxf:.1f} px/f {e.get('mode', '')}".strip()))
        except Exception:                                       # noqa: BLE001
            pass
    out.sort(key=lambda e: e[0])
    merged = []
    for e in out:
        if merged and e[0] - merged[-1][0] < MIN_GAP:
            if e[2] > merged[-1][2]:
                merged[-1] = (merged[-1][0], e[1], e[2], merged[-1][3] + "+" + e[3])
            else:
                merged[-1] = merged[-1][:3] + (merged[-1][3] + "+" + e[3],)
            continue
        merged.append(e)
    return merged


def track(story, tl, cam, n_samples: int, voice: np.ndarray | None = None,
          seed: int = 7):
    """The SFX buffer for the episode + the event list used to build it."""
    from modules.narrate import _sfx_bank
    rng = np.random.default_rng(seed)
    bank = _sfx_bank(int(n_samples), rng)
    buf = np.zeros(int(n_samples), np.float32)
    vr = _rms(voice[voice != 0]) if voice is not None and np.any(voice != 0) else 0.06
    evs = [e for e in events(story, tl, cam) if 0.0 <= e[0] <= tl["total"]]
    for at, name, db, why in evs:
        src = bank[name] if name in bank else bank["popb"]
        g = vr * 10 ** (db / 20.0) / max(1e-6, _rms(src[np.abs(src) > 1e-4]))
        s = int(at * SR)
        y = src * g
        if s < len(buf):
            buf[s:s + len(y)] = buf[s:s + len(y)] + y[: max(0, len(buf) - s)]
    pk = float(np.abs(buf).max()) if len(buf) else 0.0
    ceil = MIX_CEIL * max(0.05, float(np.abs(voice).max()) if voice is not None else 0.9)
    if pk > ceil > 0:
        buf *= ceil / pk
    return buf, evs


def report(evs, total: float) -> dict:
    by = {}
    for _, name, _, why in evs:
        by[name] = by.get(name, 0) + 1
    return {"gate": "SFX_LAYER", "events": len(evs), "per_10s": round(len(evs) / max(1.0, total) * 10, 2),
            "by_sound": by,
            "first": [(round(t, 2), n, w) for t, n, _, w in evs[:8]],
            "min_gap_s": MIN_GAP}
