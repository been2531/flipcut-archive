"""Scene composition: camera track, globe render, 3D overlays, typography, effects."""
from __future__ import annotations

import json
import math
import os
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from . import audio as audio_mod
from . import geo, globe, motion, style

mask_bilinear = globe.mask_bilinear


def calibrate_texture(patch: np.ndarray, base_tex: "globe.Texture", bbox, size=(320, 440)) -> np.ndarray:
    """Match a detail patch's colour to the global base texture with a per-channel LUT.

    GIBS serves the same imagery through different processing paths, so the patch can be a
    little flatter or lighter than the base. A linear fit in the overlap removes the seam.
    """
    lon0, lat0, lon1, lat1 = bbox
    w, h = size
    lons = np.linspace(lon0, lon1, w, dtype=np.float32)
    lats = np.linspace(lat1, lat0, h, dtype=np.float32)
    u = (lons + 180.0) / 360.0 * base_tex.w
    v = (90.0 - lats) / 180.0 * base_tex.h
    gu, gv = np.meshgrid(u, v)
    base_s = base_tex._bilinear(base_tex.base, gu, gv)
    small = np.asarray(Image.fromarray(patch).resize((w, h), Image.BILINEAR), dtype=np.float32) / 255.0
    out = patch.copy()
    xs = np.arange(256, dtype=np.float32) / 255.0
    for c in range(3):
        x = small[..., c].ravel()
        y = base_s[..., c].ravel()
        A = np.stack([x, np.ones_like(x)], axis=1)
        m, b = np.linalg.lstsq(A, y, rcond=None)[0]
        lut = (np.clip(m * xs + b, 0.0, 1.0) * 255.0).astype(np.uint8)
        out[..., c] = lut[out[..., c]]
    return out


def grade(img: np.ndarray, exposure: float = 1.0, gamma: float = 1.0, saturation: float = 1.0,
          lift=(0.0, 0.0, 0.0)) -> np.ndarray:
    x = img * exposure
    if gamma != 1.0:
        np.power(np.clip(x, 0.0, 1.0), gamma, out=x)
    if saturation != 1.0:
        lum = x[..., 0] * 0.299 + x[..., 1] * 0.587 + x[..., 2] * 0.114
        x = np.clip(lum[..., None] + (x - lum[..., None]) * saturation, 0.0, None)
    if any(lift):
        x = x + np.asarray(lift, dtype=np.float32)[None, None, :]
    return np.clip(x, 0.0, 1.0)


class Scene:
    def __init__(self, cfg: Dict, base_dir: str = "."):
        self.cfg = cfg
        self.base_dir = base_dir
        self.W, self.H = cfg["size"]
        self.fps = cfg["fps"]
        self.dur = float(cfg["duration"])
        self.n_frames = int(round(self.dur * self.fps))

        pth = lambda p: os.path.join(base_dir, p)
        self.tex = globe.Texture(pth(cfg["texture"]), cfg.get("texture_width", 8192))

        detail = cfg.get("detail_patch")
        self.detail = None
        if detail:
            dtex = globe.Texture(pth(detail["path"]), detail.get("width", 4096))
            dtex.base = calibrate_texture(dtex.base, self.tex, detail["bbox"])
            self.detail = {
                "tex": dtex,
                "bbox": detail["bbox"],  # [lon0, lat0, lon1, lat1]
                "blend": detail.get("blend", 1.0),
            }

        countries = geo.Countries(pth(cfg["countries_file"]))
        mw, mh = cfg.get("mask_size", [4096, 2048])
        self.masks = []
        pack_rgb = np.zeros((mh, mw, 3), dtype=np.float32)
        pack_a = np.zeros((mh, mw), dtype=np.float32)
        for spec in cfg["fills"]:
            geom = countries.get(spec["a3"])
            m = geo.rasterize(geom, mw, mh)
            m = cv2.GaussianBlur(m, (0, 0), 1.6).astype(np.float32) / 255.0
            a = m * float(spec.get("strength", 0.5))
            pack_rgb += a[..., None] * np.asarray(spec["color"], dtype=np.float32)[None, None, :]
            pack_a += a
            self.masks.append({"arr": m, "color": spec["color"], "spec": spec})
        rgb = pack_rgb / np.maximum(pack_a, 1e-6)[..., None]
        self.fill_pack = np.empty((mh, mw, 4), dtype=np.uint8)
        self.fill_pack[..., :3] = np.clip(rgb, 0.0, 1.0) * 255.0
        self.fill_pack[..., 3] = np.clip(pack_a, 0.0, 1.0) * 255.0
        del pack_rgb, pack_a, rgb

        border = cfg["border"]
        pieces = geo.load_border_lines(pth(cfg["countries_borders_file"]), border["a3"][0], border["a3"][1])
        paths = geo.chain_polylines(pieces, tol_deg=border.get("chain_tol", 0.6))
        paths.sort(key=lambda p: -geo.path_length_km(p))
        main = paths[0]
        if main[0, 1] < main[-1, 1]:
            main = main[::-1]
        # split at gaps so the line never jumps across an undefined stretch
        runs, cur = [], [main[0]]
        for p in main[1:]:
            if float(np.hypot(*(p - cur[-1]))) > border.get("gap_deg", 0.12):
                runs.append(np.asarray(cur))
                cur = [p]
            else:
                cur.append(p)
        runs.append(np.asarray(cur))
        min_km = float(border.get("min_run_km", 400.0))
        runs = [r for r in runs if len(r) > 1 and geo.path_length_km(r) >= min_km]
        self.border_runs = [geo.densify(geo.simplify(r, 0.02), 0.04) for r in runs]
        self.border_run_cum = [geo.cumulative_km(r) for r in self.border_runs]
        self.border_run_offset = [0.0]
        for c_ in self.border_run_cum[:-1]:
            self.border_run_offset.append(self.border_run_offset[-1] + float(c_[-1]))
        self.border_len = float(sum(float(c[-1]) for c in self.border_run_cum))
        self.border_path = np.vstack(self.border_runs)
        self.border_cum = np.concatenate([c + o for c, o in zip(self.border_run_cum, self.border_run_offset)])

        cam_cfg = cfg["camera"]
        self.cam = globe.Camera(self.W, self.H, fov_deg=cam_cfg.get("fov", 36))
        self.track = motion.Track(cam_cfg["keys"])
        self.sun = globe.latlon_to_vec(*cfg.get("sun", [-10, -40]))

        self.bg = globe.space_background(self.W, self.H, np.random.default_rng(cfg.get("seed", 7)))
        self.vign = style.vignette(self.W, self.H, strength=cfg.get("vignette", 0.45))

        self.cfg_beats = cfg["beats"]
        self.cues = cfg.get("cues", [])
        self.rng = np.random.default_rng(int(cfg.get("seed", 7)) + 1)

    # ------------------------------------------------------------------ helpers
    def beat(self, name: str, default: float = 0.0) -> float:
        return float(self.cfg_beats.get(name, default))

    def _cam_state(self, t: float):
        st = self.track.at(t)
        self.cam.fov = st["fov"]
        cs = self.cam.basis(st["lat"], st["lon"], st["dist"], st.get("roll", 0.0))
        return st, cs

    def _border_screen(self, cs, shift=(0.0, 0.0)):
        lat = self.border_path[:, 1]
        lon = self.border_path[:, 0]
        px, py, vis = self.cam.project(lat, lon, cs, shift)
        return px, py, vis

    # ------------------------------------------------------------------ frame
    def render(self, t: float) -> np.ndarray:
        st, cs = self._cam_state(t)
        cfg = self.cfg

        # effect envelopes -------------------------------------------------
        fill_t0, fill_t1 = self.beat("fills", 8.6), self.beat("fills", 8.6) + 1.4
        fill_a = motion.smoothstep((t - fill_t0) / max(1e-3, fill_t1 - fill_t0))
        draw_t0 = self.beat("draw", 8.3)
        draw_dur = self.beat("draw_dur", 2.6)
        draw_p = motion.ease_in_out_cubic((t - draw_t0) / max(1e-3, draw_dur))

        masks = None
        if fill_a > 0.01:
            # country fills stop helping once the camera is close: the mask would smear
            near = cfg.get("fill_fade_dist", 2.45)
            if st["dist"] < near:
                fill_a *= motion.smoothstep((st["dist"] - 2.12) / max(1e-3, near - 2.12))
            if fill_a > 0.01:
                masks = {"arr": self.fill_pack, "alpha": fill_a}

        detail = None
        if self.detail is not None and st["dist"] < self.cfg.get("detail_below_dist", 1.9):
            detail = self.detail

        col, alpha, rho, R = globe.render_globe(
            self.tex, self.cam, cs, self.sun, atmosphere=cfg.get("atmosphere", 1.0),
            masks=masks, detail=detail)

        halo = np.exp(-np.clip(rho - R, 0.0, None) / 0.085) * (rho > R)
        img = self.bg * (1.0 - alpha[..., None]) + col * alpha[..., None]
        img[..., 2] += halo * 0.22
        img[..., 1] += halo * 0.075
        img[..., 0] += halo * 0.02

        # radial motion blur during the hyper-zoom only (stars and the final shot stay crisp)
        vel = self._zoom_velocity(t)
        z0, z1 = cfg.get("blur_window", [3.6, 8.6])
        if z0 <= t <= z1 and vel > 0.05:
            amt = min(0.030, vel * 0.011)
            img = self._radial_blur(img, amt, samples=6) * alpha[..., None] \
                + self.bg * (1.0 - alpha[..., None])

        img = grade(img, exposure=cfg.get("exposure", 1.16), gamma=cfg.get("gamma", 0.94),
                    saturation=cfg.get("saturation", 1.16))
        frame = np.transpose(img, (1, 0, 2))  # (H, W, 3)

        frame *= self.vign

        # arrival flash
        fl = self._flash(t)
        if fl > 0.001:
            frame = frame + fl * np.array([0.55, 0.72, 0.9], dtype=np.float32)

        pil = Image.fromarray((np.clip(frame, 0, 1) * 255).astype(np.uint8))

        # overlays ---------------------------------------------------------
        frame_f = np.asarray(pil, dtype=np.float32) / 255.0

        # neon border
        c = cfg["border"]
        if draw_p > 0 and c.get("color"):
            self._draw_border(frame_f, cs, draw_p, c)

        # country labels
        self._draw_country_labels(frame_f, cs, t)

        # cards
        self._draw_cards(frame_f, cs, t)

        frame_f = np.clip(frame_f, 0.0, 1.0)

        pil = Image.fromarray((frame_f * 255).astype(np.uint8))

        # typography (PIL text for crisp glyphs)
        self._draw_title(pil, t)
        self._draw_subtitles(pil, t)
        self._draw_watermark(pil, t)

        # fades
        fade = self._fade(t)
        out = np.asarray(pil, dtype=np.float32) / 255.0
        if fade < 0.999:
            out *= fade
        # fine grain: hides gradient banding in the scrim and the space backdrop
        grain = self.rng.normal(0.0, 0.011, size=out.shape[:2]).astype(np.float32)
        out += grain[..., None]
        return (np.clip(out, 0, 1) * 255).astype(np.uint8), draw_p

    # ------------------------------------------------------------------ effects
    def _zoom_velocity(self, t: float) -> float:
        d0 = self.track.at(max(0.0, t - 0.05))["dist"]
        d1 = self.track.at(t + 0.05)["dist"]
        return max(0.0, (d0 - d1) / 0.1)

    def _flash(self, t: float) -> float:
        a = self.beat("arrival", 8.3)
        if t < a:
            return 0.0
        x = (t - a)
        return float(0.55 * math.exp(-x * 7.0) + 0.18 * math.exp(-x * 2.0))

    def _fade(self, t: float) -> float:
        fi = self.beat("fade_in", 0.6)
        fo = self.dur - self.beat("fade_out", 0.7)
        v = motion.smoothstep(t / max(1e-3, fi))
        if t > fo:
            v *= 1.0 - motion.smoothstep((t - fo) / max(1e-3, self.dur - fo))
        return float(v)

    def _radial_blur(self, frame: np.ndarray, amount: float, samples: int = 5) -> np.ndarray:
        h, w = frame.shape[:2]
        out = frame.copy()
        for i in range(1, samples):
            k = 1.0 + amount * i / (samples - 1)
            cw, ch = int(w / k), int(h / k)
            x0, y0 = (w - cw) // 2, (h - ch) // 2
            crop = frame[y0:y0 + ch, x0:x0 + cw]
            out += cv2.resize(crop, (w, h), interpolation=cv2.INTER_LINEAR)
        out /= samples
        return out

    def _draw_border(self, frame: np.ndarray, cs, progress: float, c: Dict):
        target = progress * self.border_len
        segs = []
        tip = None
        for run, cum, off in zip(self.border_runs, self.border_run_cum, self.border_run_offset):
            local = target - off
            if local <= 0:
                break
            k = int(np.searchsorted(cum, min(local, float(cum[-1]))))
            k = max(2, min(len(run), k))
            px, py, vis = self.cam.project(run[:k, 1], run[:k, 0], cs)
            cur = []
            for i in range(k):
                x, y = float(px[i]), float(py[i])
                if vis[i] and -80 < x < self.W + 80 and -80 < y < self.H + 80:
                    cur.append((x, y))
                else:
                    if len(cur) > 1:
                        segs.append(np.asarray(cur))
                    cur = []
            if len(cur) > 1:
                segs.append(np.asarray(cur))
            if cur and local < float(cum[-1]):
                tip = cur[-1]
        style.neon_paths(frame, segs, c["color"], 1.0, core_width=c.get("core_width", 3.2),
                         glow=c.get("glow", 1.0))
        if tip is not None and 0.01 < progress < 0.995:
            col = [min(1.0, v * 1.1) for v in c["color"]]
            style.soft_dot(frame, tip, 14, col, 1.15)
            style.ring(frame, tip, 9, col, 1.1, width=2.0)

    def _draw_country_labels(self, frame: np.ndarray, cs, t: float):
        specs = self.cfg.get("labels", [])
        t0 = self.beat("labels", 10.2)
        a = motion.smoothstep((t - t0) / 0.8)
        t_out = self.cfg.get("labels_out")
        if t_out is not None and t > float(t_out):
            a *= 1.0 - motion.smoothstep((t - float(t_out)) / 0.6)
        if a <= 0.01:
            return
        h, w = frame.shape[:2]
        layer = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(layer)
        placed = []
        for spec in specs:
            px, py, vis = self.cam.project([spec["lat"]], [spec["lon"]], cs)
            if not bool(vis[0]):
                continue
            x, y = float(px[0]), float(py[0])
            if not (0 <= x < w and 0 <= y < h):
                continue
            f = style.font(spec.get("size", 40), "Black")
            text = spec["text"]
            tw = d.textlength(text, font=f)
            d.text((x - tw / 2, y), text, font=f, fill=int(255 * a))
            placed.append((x, y, tw))
        arr = np.asarray(layer, dtype=np.float32) / 255.0
        # dark outline behind the glyphs for legibility
        shadow = cv2.GaussianBlur(arr, (0, 0), 6)
        frame *= (1.0 - shadow[..., None] * 0.55)
        frame += arr[..., None] * np.array([0.96, 0.99, 1.0], dtype=np.float32)[None, None, :]

    def _draw_cards(self, frame: np.ndarray, cs, t: float):
        for card in self.cfg.get("cards", []):
            t0 = card["t"]
            a = motion.smoothstep((t - t0) / 0.45)
            if a <= 0.01:
                continue
            if card.get("out") is not None and t > card["out"]:
                a *= 1.0 - motion.smoothstep((t - card["out"]) / 0.35)
            if a <= 0.01:
                continue
            # anchor to a lat/lon point on the globe (leader) or a fixed screen anchor
            if "lat" in card:
                px, py, vis = self.cam.project([card["lat"]], [card["lon"]], cs)
                if not bool(vis[0]):
                    continue
                x, y = float(px[0]), float(py[0])
            else:
                x, y = card.get("x", 0.5) * self.W, card.get("y", 0.5) * self.H
            if card.get("pin", True) and "lat" in card:
                pulse = 0.5 + 0.5 * math.sin(t * 6.0)
                style.soft_dot(frame, (x, y), 9, card.get("accent", [0.3, 0.9, 1.0]), 1.6 * a)
                style.ring(frame, (x, y), 12 + 26 * (t - t0) % 1.0, card.get("accent", [0.3, 0.9, 1.0]), 1.2 * a)
                style.ring(frame, (x, y), 10, card.get("accent", [0.3, 0.9, 1.0]), 1.4 * a)
            if "box" in card:
                bx, by = card["box"][0] * self.W, card["box"][1] * self.H
            else:
                bx, by = x + card.get("dx", 60), y + card.get("dy", -40)
            pil = Image.fromarray((np.clip(frame, 0, 1) * 255).astype(np.uint8))
            acc = tuple(int(v * 255) for v in card.get("accent", [0.3, 0.9, 1.0]))
            layer = Image.new("RGBA", pil.size, (0, 0, 0, 0))
            self._card_on(layer, (bx, by), card, acc, int(230 * a))
            frame[:] = np.asarray(Image.alpha_composite(pil.convert("RGBA"), layer).convert("RGB"),
                                  dtype=np.float32) / 255.0

    @staticmethod
    def _card_on(layer: Image.Image, xy, card, accent, alpha: int):
        title = card["title"]
        value = card.get("value")
        ft = style.font(card.get("title_size", 30), "SemiBold")
        fv = style.font(card.get("value_size", 62), "Black") if value else None
        pad_x, pad_y = 24, 18
        tw = style.text_size(title, ft)[0]
        vw, vh = (style.text_size(value, fv)[0], style.text_size(value, fv)[1]) if value else (0, 0)
        cw = max(tw, vw) + pad_x * 2 + 10
        ch = style.text_size(title, ft)[1] + pad_y * 2 + (vh + 12 if value else 0)
        x, y = xy
        anchor = card.get("anchor", "lt")
        if "c" in anchor:
            x -= cw / 2
        if "r" in anchor:
            x -= cw
        if "b" in anchor:
            y -= ch
        d = ImageDraw.Draw(layer)
        d.rounded_rectangle([x, y, x + cw, y + ch], radius=18, fill=(5, 11, 18, alpha))
        d.rounded_rectangle([x, y, x + 7, y + ch], radius=3, fill=accent + (245,))
        d.rounded_rectangle([x, y, x + cw, y + ch], radius=18, outline=accent + (110,), width=2)
        d.text((x + pad_x + 12, y + pad_y - 3), title, font=ft, fill=(210, 225, 238, alpha))
        if value:
            d.text((x + pad_x + 12, y + pad_y + vh - 8), value, font=fv, fill=(255, 255, 255, alpha))

    def _draw_title(self, pil: Image.Image, t: float):
        title = self.cfg.get("title")
        if not title:
            return
        t0, t1 = title["t0"], title["t1"]
        if t < t0 or t > t1 + 0.8:
            return
        a = motion.smoothstep((t - t0) / 0.6) * (1.0 - motion.smoothstep((t - t1) / 0.8))
        layer = Image.new("RGBA", pil.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        fy = int(title.get("y", 0.20) * self.H)
        f1 = style.font(title.get("size", 74), "Black")
        f2 = style.font(title.get("sub_size", 40), "SemiBold")
        main = title["text"]
        sub = title.get("sub")
        tw = d.textlength(main, font=f1)
        d.text(((self.W - tw) / 2, fy), main, font=f1, fill=(255, 255, 255, int(255 * a)))
        if sub:
            sw = d.textlength(sub, font=f2)
            d.text(((self.W - sw) / 2, fy + title.get("size", 74) + 18), sub, font=f2,
                   fill=(120, 230, 255, int(235 * a)))
        if title.get("line", True):
            lw = tw * 0.55
            y = fy + title.get("size", 74) + (78 if sub else 16)
            d.rectangle([(self.W - lw) / 2, y, (self.W + lw) / 2, y + 3],
                        fill=(90, 220, 255, int(200 * a)))
        pil.alpha_composite(layer) if pil.mode == "RGBA" else pil.paste(layer, (0, 0), layer)

    def _draw_subtitles(self, pil: Image.Image, t: float):
        cues = self.cues
        if not cues:
            return
        active = [c for c in cues if c["start"] - 0.12 <= t <= c["end"] + 0.18]
        if not active:
            return
        # legibility scrim behind the caption band
        scrim = Image.new("RGBA", pil.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(scrim)
        top = int(self.cfg.get("subtitle_y", 0.845) * self.H) - 60
        for i in range(180):
            y = top + i
            if 0 <= y < self.H:
                sd.line([(0, y), (self.W, y)], fill=(2, 6, 12, int(62 * (i / 180.0) ** 1.3)))
        pil.paste(scrim, (0, 0), scrim)

        layer = Image.new("RGBA", pil.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        f = style.font(self.cfg.get("subtitle_size", 52), "Bold")
        y0 = int(self.cfg.get("subtitle_y", 0.845) * self.H)
        for cue in active:
            a = motion.smoothstep((t - cue["start"] + 0.12) / 0.22) * (
                1.0 - motion.smoothstep((t - cue["end"]) / 0.28))
            lines = cue["text"].split("\n")
            for i, ln in enumerate(lines):
                tw = d.textlength(ln, font=f)
                x = (self.W - tw) / 2
                y = y0 + i * (self.cfg.get("subtitle_size", 52) + 16)
                d.text((x + 2, y + 3), ln, font=f, fill=(0, 0, 0, int(150 * a)))
                d.text((x, y), ln, font=f, fill=(255, 255, 255, int(250 * a)),
                       stroke_width=1, stroke_fill=(20, 30, 40, int(160 * a)))
        pil.alpha_composite(layer) if pil.mode == "RGBA" else pil.paste(layer, (0, 0), layer)

    def _draw_watermark(self, pil: Image.Image, t: float):
        wm = self.cfg.get("watermark")
        if not wm:
            return
        a = motion.smoothstep((t - wm.get("t", 0.0)) / 0.8)
        layer = Image.new("RGBA", pil.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        f = style.font(wm.get("size", 28), "Medium")
        txt = wm["text"]
        tw = d.textlength(txt, font=f)
        d.text(((self.W - tw) / 2, self.H - wm.get("bottom", 54)), txt, font=f,
               fill=(190, 205, 220, int(150 * a)))
        pil.alpha_composite(layer) if pil.mode == "RGBA" else pil.paste(layer, (0, 0), layer)
