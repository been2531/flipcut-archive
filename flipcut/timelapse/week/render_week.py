#!/usr/bin/env python3
"""Frame composer for the week batch: one camera, six states, one mp4 per episode.

The typography (extruded bevel + ink outline + two drop shadows), the label
device and the transition wash are the reviewed prototype's own code, imported
from `../anim_render.py`; this file only makes the *episode* the variable:
camera, plate height, cut list, kicker/caption/source text and the sweep
direction of each transition come from `episodes.py` + the run timeline.

    python3 render_week.py g1 still 3.0 out/g1_030.png
    python3 render_week.py g1 mp4            # silent picture, then mux audio
"""
from __future__ import annotations

import gc
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import anim_render as A  # noqa: E402  (Style, text_layer, place, cached)
import render as R  # noqa: E402
from episodes import EPISODES  # noqa: E402
import wsrc  # noqa: E402

S = R.S
CW = 1080 * S
MAP_AREA = 1640 * S
H2 = 1920 * S
FPS = 30
FFMPEG = "/workspace/bin/ffmpeg"
STATES = HERE / "states"
OUT = HERE / "out"
OUT.mkdir(parents=True, exist_ok=True)

F_YEAR = ImageFont.truetype(A.CINZEL, int(266 * S))
F_SUB = ImageFont.truetype(A.MONT_SB, int(54 * S))
F_KICK = ImageFont.truetype(A.MONT_SB, int(30 * S))
F_LAB = ImageFont.truetype(A.CINZEL, int(31 * S))
F_STATE = ImageFont.truetype(A.MONT_SB, int(23 * S))
F_CAP = ImageFont.truetype(A.MONT_SB, int(42 * S))
F_SM = ImageFont.truetype(A.MONT_M, int(15 * S))

CAP_STYLE = A.Style(face=R.INK, face_lo=R.INK, outline=None, outline_w=0, extrude=0, rim=0, shadows=())
SRC_STYLE = A.Style(face=(96, 84, 68), face_lo=(96, 84, 68), outline=None, outline_w=0,
                    extrude=0, rim=0, shadows=())
SUB_STYLE = A.Style(face=(255, 252, 245), face_lo=(228, 214, 188), outline_w=6, extrude=9,
                    ext_dir=(0.8, 1.0), ext_hi=(104, 82, 50), ext_lo=(30, 23, 15),
                    shadows=(((18, 24), 20, (12, 18, 22), 160), ((5, 7), 5, (18, 13, 8), 175)))

FADE = 0.42


def place_fast(frame, tl, ax, ay, alpha=1.0, scale=1.0):
    """Same placement as anim_render.place, with the alpha applied in C.

    anim_render.place scales the alpha with `point(lambda ...)`, which costs a
    Python call per pixel; on a 2160x3840 frame with six text blocks that was
    most of a transition frame. ImageChops.multiply does the same arithmetic in
    one C pass, so a transition frame stays inside the render budget.
    """
    if tl is None or alpha <= 0.004:
        return None
    img = tl["img"]
    px = ax + tl["paste"][0]
    py = ay + tl["paste"][1]
    if scale != 1.0:
        w, h = img.size
        img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
        px = ax + tl["paste"][0] * scale
        py = ay + tl["paste"][1] * scale
    if alpha < 0.996:
        const = Image.new("L", img.size, max(0, min(255, int(alpha * 255))))
        mask = ImageChops.multiply(img.getchannel("A"), const)
    else:
        mask = img.getchannel("A")
    frame.paste(img, (int(round(px)), int(round(py))), mask)
    ink = tl["ink"]
    sx = scale if scale != 1 else 1
    return (ax + ink[0] * sx, ay + ink[1] * sx, ax + ink[2] * sx, ay + ink[3] * sx)


def smoothstep(a, b, x):
    if a == b:
        return 1.0 if x >= b else 0.0
    u = min(1.0, max(0.0, (x - a) / (b - a)))
    return u * u * (3 - 2 * u)


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


class Episode:
    def __init__(self, key, run):
        self.key = key
        self.cfg = EPISODES[key]
        self.cam_cfg = self.cfg["cam"]
        self.run = run
        self.cut_meta = json.loads((STATES / key / "meta.json").read_text())
        self.map_h = self.cam_cfg["map_h"]
        # the map sits in a paper mat; the caption band is attached under it, so a
        # wide episode never leaves a hole between the map and its caption
        self.y_map = max(0, int(round(1640 - self.map_h - 180))) * S
        self.band_top = self.y_map + self.map_h * S
        self.cam = wsrc.camera(self.cam_cfg["lon0"], self.cam_cfg["lon1"],
                               self.cam_cfg["lat_top"], self.map_h)
        self.acts = run["acts"]
        self.trans = run["trans"]
        self.dur = run["total"]
        for i, a in enumerate(self.acts):
            a["meta"] = self.cut_meta["cuts"][i]
        self.year_y = (104 if self.y_map < 480 * S else 62) * S
        self.kick_y = (432 * S) if self.y_map < 480 * S else self.y_map - 58 * S
        self.rule_y = self.kick_y + 54 * S
        self._bases = {}
        self._bg_cache = {}
        self._year_cache = {}
        self._labels = self._label_life()

    # ---- state plates
    def base(self, i):
        if i not in self._bases:
            if len(self._bases) >= 2:
                self._bases.clear()
                gc.collect()
            p = STATES / self.key / f"map_{i + 1}.png"
            self._bases[i] = np.asarray(Image.open(p).convert("RGB"))
        return self._bases[i]

    def _label_life(self):
        life = {}
        for i, a in enumerate(self.acts):
            for lab in a["meta"]["labels"]:
                name = lab["name"]
                if name not in life:
                    life[name] = dict(t_in=a["t0"] + 0.30, t_out=self.dur)
                life[name]["t_out"] = a["t1"] + 0.02
                life[name]["spec"] = lab
        return life

    # ---- timeline helpers
    def act_at(self, t):
        cur = self.acts[0]
        for a in self.acts:
            if t >= a["t0"] - 1e-9:
                cur = a
        return cur

    def transition_at(self, t):
        for tr in self.trans:
            if tr["t0"] <= t <= tr["t1"]:
                return tr
        return None

    def year_at(self, t):
        tr = self.transition_at(t)
        if tr is None:
            return float(self.act_at(t)["year"]), 0.0
        u = (t - tr["t0"]) / max(1e-6, (tr["t1"] - tr["t0"]))
        v = ease(min(1.0, max(0.0, (u - 0.10) / 0.80)))
        y0, y1 = tr["a_year"], tr["b_year"]
        dy = (y1 - y0) * v
        step = 1.0 / FPS / max(1e-6, (tr["t1"] - tr["t0"]))
        v2 = ease(min(1.0, max(0.0, (u + step - 0.10) / 0.80)))
        vb = ease(min(1.0, max(0.0, (u - step - 0.10) / 0.80)))
        return y0 + dy, abs(v2 - vb) * abs(y1 - y0)

    # ---- map
    def sweep(self, kind, p, band, y0, y1):
        xs = (np.arange(CW, dtype=np.float32) + 0.5) / CW
        ys = (np.arange(y0, y1, dtype=np.float32) + 0.5) / (self.map_h * S)
        f = (lambda v: np.clip((p - v) / band, 0.0, 1.0))
        if kind == "west":
            return np.broadcast_to(f(xs)[None, :], (y1 - y0, CW))
        if kind == "east":
            return np.broadcast_to(f(1.0 - xs)[None, :], (y1 - y0, CW))
        if kind == "north":
            return np.broadcast_to(f(ys)[:, None], (y1 - y0, CW))
        if kind == "south":
            return np.broadcast_to(f(1.0 - ys)[:, None], (y1 - y0, CW))
        if kind == "twofront":
            return np.broadcast_to(f(np.abs(xs - 0.5))[None, :], (y1 - y0, CW))
        return np.zeros((y1 - y0, CW), dtype=np.float32)

    def map_frame(self, t):
        tr = self.transition_at(t)
        if tr is None:
            return self.base(self.acts.index(self.act_at(t)))
        Aimg, Bimg = self.base(tr["a"]), self.base(tr["b"])
        u = (t - tr["t0"]) / max(1e-6, (tr["t1"] - tr["t0"]))
        if tr["kind"] == "cut":
            # no wash: a short dissolve, centred on the midpoint
            mid = 0.5
            w = 0.30 / max(1e-6, (tr["t1"] - tr["t0"]))
            m = np.clip((u - (mid - w / 2)) / w, 0.0, 1.0)
            m = ease(m)
            return (Aimg.astype(np.float32) * (1 - m) + Bimg.astype(np.float32) * m).astype(np.uint8)
        p = ease(u) * tr["p_max"]
        out = Aimg.copy()
        h = self.map_h * S
        for y0 in range(0, h, 410):
            y1 = min(h, y0 + 410)
            m = self.sweep(tr["kind"], p, tr["band"], y0, y1)[..., None]
            a = Aimg[y0:y1].astype(np.int16)
            b = Bimg[y0:y1].astype(np.int16)
            out[y0:y1] = (a + ((b - a) * (m * 255.0).astype(np.int16)) // 255).astype(np.uint8)
        return out

    # ---- one frame
    def _background(self, i):
        """Everything in an act that does not move: map, kicker, labels, caption, band."""
        if i in self._bg_cache:
            return self._bg_cache[i]
        act = self.acts[i]
        img, boxes = self._render(max(act["t0"] + 0.62, 0.62), year=False)
        self._bg_cache[i] = (img.convert("RGB"), boxes)
        return self._bg_cache[i]

    def frame(self, t, want_boxes=True):
        tr = self.transition_at(t)
        if tr is None and t > self.acts[0]["t0"] + 0.62 and t < self.dur - 0.60:
            i = self.acts.index(self.act_at(t))
            if t - self.acts[i]["t0"] > 0.62:
                bg, boxes = self._background(i)
                img = bg.copy()
                boxes = dict(boxes)
                self._draw_year(img, t, boxes)
                return img, boxes
        return self._render(t, year=True)

    def _year_layer(self, yr, blur):
        """A year numeral is re-used: only its blur (motion) changes, in 0.5 px steps."""
        k = (yr, round(blur * 2) / 2)
        if k not in self._year_cache:
            if len(self._year_cache) > 60:
                self._year_cache.clear()
            self._year_cache[k] = A.text_layer(str(yr), F_YEAR, 1.0 * S, "la", A.YEAR_STYLE,
                                               blur_y=blur)
        return self._year_cache[k]

    def _draw_year(self, img, t, boxes):
        tr = self.transition_at(t)
        yv, speed = self.year_at(t)
        yr = int(round(yv))
        blur = min(4.2, speed * 1.5) if tr is not None else 0.0
        scale = 1.0
        for a in self.acts:
            if 0 <= t - a["t0"] < 0.30 and tr is None:
                scale = 1.0 + 0.045 * (1.0 - ease((t - a["t0"]) / 0.30))
        if t < 0.45:
            scale = 1.0 + 0.05 * (1.0 - ease(t / 0.45))
        tl = self._year_layer(yr, blur)
        b = place_fast(img, tl, 66 * S, self.year_y, 1.0, scale)
        if b:
            boxes["year"] = b
        self._year_ink_bottom = b[3] if b else self.year_y + 280 * S
        # the date line belongs to the cut it belongs to: it must not linger into
        # the next act (1949 is not "AUG 15")
        tr = self.transition_at(t)
        if tr is None:
            sub = self.act_at(t).get("sub")
        else:
            mid = (tr["t0"] + tr["t1"]) / 2
            sub = self.acts[tr["a"]].get("sub") if t < mid else self.acts[tr["b"]].get("sub")
        if sub:
            if True:
                sl = A.cached(sub, F_SUB, 7.0 * S, SUB_STYLE)
                sy = getattr(self, "_year_ink_bottom", self.year_y + 280 * S) + 6 * S
                sb = place_fast(img, sl, 74 * S, sy, 1.0)
                if sb:
                    boxes["sub"] = sb

    def _render(self, t, year=True, want_boxes=True):
        mp = self.map_frame(t)
        img = Image.new("RGBA", (CW, H2), R.PAPER + (255,))
        img.paste(Image.fromarray(mp).convert("RGB"), (0, self.y_map))
        del mp
        if self.y_map:
            d0 = ImageDraw.Draw(img)
            d0.line([(0, self.y_map), (CW, self.y_map)], fill=R.RULE + (255,), width=S)
            d0.line([(0, self.y_map + self.map_h * S), (CW, self.y_map + self.map_h * S)],
                    fill=R.RULE + (255,), width=S)
        d = ImageDraw.Draw(img)
        d.line([(0, self.band_top), (CW, self.band_top)], fill=R.RULE + (255,), width=3 * S)
        boxes = {}
        if year:
            self._draw_year(img, t, boxes)
        # kicker + rule
        tr = self.transition_at(t)
        act = self.act_at(t)
        kap = 1.0
        if tr is not None:
            mid = (tr["t0"] + tr["t1"]) / 2
            kap = (1.0 - smoothstep(mid - 0.24, mid + 0.02, t) if t < mid
                   else smoothstep(mid - 0.02, mid + 0.24, t))
            act = self.acts[tr["a"]] if t < mid else self.acts[tr["b"]]
        kt = A.cached(act["kicker"], F_KICK, 7.0 * S, A.KICK_STYLE)
        kb = place_fast(img, kt, 76 * S, self.kick_y, kap)
        if kb:
            boxes["kicker"] = kb
        if kap > 0.01:
            kx1 = kb[2] if kb else 76 * S + 200 * S
            x0, x1 = 78 * S, 78 * S + (kx1 - 78 * S) * 0.34 * kap
            d.line([(x0, self.rule_y), (x1, self.rule_y)], fill=(255, 250, 238, int(215 * kap)), width=3 * S)
            d.line([(x0, self.rule_y + 3 * S), (x1, self.rule_y + 3 * S)],
                   fill=(38, 30, 20, int(120 * kap)), width=S)

        # labels (fixed pixels; only the ink fades)
        for name, spec in self._labels.items():
            a = (smoothstep(spec["t_in"] - FADE, spec["t_in"], t)
                 * (1.0 - smoothstep(spec["t_out"] - FADE, spec["t_out"], t)))
            if a <= 0.01:
                continue
            st = A.CITY_STYLE if spec["spec"]["style"] == "city" else A.STATE_STYLE
            f = F_LAB if spec["spec"]["style"] == "city" else F_STATE
            trk = 3.0 * S if spec["spec"]["style"] == "city" else 5.0 * S
            lt = A.cached(name, f, trk, st, spec["spec"]["anchor"])
            x = spec["spec"]["x"] * S + spec["spec"]["dx"] * S
            y = spec["spec"]["y"] * S + spec["spec"]["dy"] * S + self.y_map
            rise = 8 * S * (1.0 - a)
            lb = place_fast(img, lt, x, y + rise, a)
            if lb:
                boxes["label:" + name] = lb
            r = 5 * S if spec["spec"]["style"] == "city" else 0
            if r:
                cx, cy = spec["spec"]["x"] * S, spec["spec"]["y"] * S + self.y_map
                d.ellipse([cx - r - 3 * S, cy - r - 3 * S, cx + r + 3 * S, cy + r + 3 * S],
                          fill=(250, 245, 233, int(200 * a)))
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(28, 22, 15, int(255 * a)))
                d.ellipse([cx - r + 2 * S, cy - r + 2 * S, cx + r - 3 * S, cy + r - 3 * S],
                          fill=(240, 232, 214, int(70 * a)))

        # caption band
        cap_y = self.band_top + 58 * S
        ct = A.cached(act["cap"], F_CAP, 0.4 * S, CAP_STYLE, "ma")
        cb = place_fast(img, ct, CW / 2, self.cap_ref - ct["ink"][1], kap)
        if cb:
            boxes["caption"] = cb
        st = A.cached(act["src"], F_SM, 0.9 * S, SRC_STYLE, "ra")
        sb = place_fast(img, st, CW - 74 * S, self.band_top + 200 * S + 10 * S, kap)
        if sb:
            boxes["source"] = sb

        # scale bar
        km = self.scale_km
        x0, y0 = 74 * S, self.band_top + 196 * S
        x1 = x0 + km / (111.32 * math.cos(math.radians(self.cam_cfg["mid_lat"]))) / (
            self.cam_cfg["lon1"] - self.cam_cfg["lon0"]) * CW
        d.line([(x0, y0), (x1, y0)], fill=R.INK_SOFT + (230,), width=3 * S)
        for xx in (x0, x1):
            d.line([(xx, y0 - 7 * S), (xx, y0 + 7 * S)], fill=R.INK_SOFT + (230,), width=3 * S)
        d.text((x0, y0 - 34 * S), f"{km} KM", font=F_SM, fill=R.INK_SOFT + (215,))
        boxes["scale"] = (x0, y0 - 34 * S, x1, y0 + 7 * S)

        if t > self.dur - 0.55:
            a = 1.0 - ease((t - (self.dur - 0.55)) / 0.55)
            img = Image.blend(Image.new("RGBA", img.size, R.PAPER + (255,)), img, a)
        return img, boxes

    @property
    def scale_km(self):
        # pick a round bar that reads ~ 240 px at this camera's scale
        span = (self.cam_cfg["lon1"] - self.cam_cfg["lon0"])
        per_km = 1 / (111.32 * math.cos(math.radians(self.cam_cfg["mid_lat"]))) / span * 1080
        for km in (50, 100, 200, 250, 500, 1000, 2000):
            if per_km * km >= 200:
                return km
        return 2000

    @property
    def cap_ref(self):
        if not hasattr(self, "_cap_ref"):
            cap_y = self.band_top + 58 * S
            self._cap_ref = min(
                cap_y + 30 * S + (A.text_layer(a["cap"], F_CAP, 0.4 * S, "ma", CAP_STYLE) or {"ink": (0, 0, 0, 0)})["ink"][1]
                for a in self.acts)
        return self._cap_ref


def load_run(key):
    p = HERE / "run" / f"{key}.json"
    if not p.is_file():
        raise SystemExit(f"no timeline for {key}: {p} (run audio_week.py {key} first)")
    return json.loads(p.read_text())


def render_still(key, t, path):
    ep = Episode(key, load_run(key))
    img, boxes = ep.frame(t)
    out = img.resize((1080, 1920), Image.LANCZOS)
    out.save(path)
    print(path, {k: tuple(round(v, 1) for v in b) for k, b in boxes.items()})
    return out, boxes


def render_mp4(key, crf=18, from_t=None, to_t=None, out_name=None):
    ep = Episode(key, load_run(key))
    t0 = 0.0 if from_t is None else from_t
    t1 = ep.dur if to_t is None else min(to_t, ep.dur)
    n = int(round((t1 - t0) * FPS))
    path = OUT / (out_name or f"{key}_silent.mp4")
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"1080x1920", "-r", str(FPS), "-i", "-", "-an",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf),
           "-pix_fmt", "yuv420p", "-g", "60", str(path)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    rows = []
    for i in range(n):
        t = t0 + i / FPS
        img, boxes = ep.frame(t)
        p.stdin.write(img.resize((1080, 1920), Image.BOX).convert("RGB").tobytes())
        rows.append(dict(f=i, t=round(t, 3),
                         boxes={k: [round(v, 1) for v in b] for k, b in boxes.items()}))
        if i % 150 == 0:
            print(key, "frame", i, "/", n, flush=True)
    p.stdin.close()
    p.wait()
    (OUT / f"{key}_boxes_{t0:05.2f}.json").write_text(json.dumps(rows))
    print(key, "segment", t0, t1, "->", path)
    return path


def concat(key):
    """Join the rendered segments in time order into the episode's silent master."""
    segs = sorted(OUT.glob(f"{key}_seg*.mp4"), key=lambda p: int(p.stem.split("seg")[1].split("_")[0]))
    if not segs:
        raise SystemExit("no segments")
    lst = OUT / f"{key}_concat.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in segs))
    master = OUT / f"{key}_silent.mp4"
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-f", "concat",
                    "-safe", "0", "-i", str(lst), "-c", "copy", str(master)], check=True)
    print("concat", master, len(segs), "segments")
    return master


def mux(key):
    silent = OUT / f"{key}_silent.mp4"
    audio = HERE / "audio" / key / "mix.wav"
    out = Path("/workspace/downloads") / f"{EPISODES[key]['file']}.mp4"
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
                    "-i", str(silent), "-i", str(audio),
                    "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                    "-shortest", "-movflags", "+faststart", str(out)], check=True)
    print("muxed", out, round(out.stat().st_size / 1e6, 2), "MB")
    return out


if __name__ == "__main__":
    cmd = sys.argv[1]
    key = sys.argv[2] if len(sys.argv) > 2 else None
    if cmd == "still":
        render_still(key, float(sys.argv[3]), sys.argv[4] if len(sys.argv) > 4 else str(OUT / f"{key}_still.png"))
    elif cmd == "seg":
        i, a, b = int(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
        render_mp4(key, from_t=a, to_t=b, out_name=f"{key}_seg{i}.mp4")
    elif cmd == "concat":
        concat(key)
    elif cmd == "mp4":
        render_mp4(key)
    elif cmd == "mux":
        mux(key)
    else:
        raise SystemExit("usage: render_week.py [still|seg|concat|mp4|mux] <key> ...")
