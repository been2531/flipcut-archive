#!/usr/bin/env python3
"""Render the FlipCut Lite 15 s test through the repo's own compositor.

Every cut is drawn with one `gv2.Cam` held for its whole beat: the plate,
fills, measures, routes, labels and caption all come from the repo modules
unchanged. The last cut adds one layer of its own — `cutout_straighten` — which
peels the two borders off the map and pulls them straight.

    python3 render15.py 0 150 seg0.mp4        # frames 0..149
    python3 render15.py --merge               # concat segments + mux audio
"""
import json
import os
import subprocess
import sys
from pathlib import Path

GGT = Path("/workspace/flipcut-archive/ggt_template")
sys.path.insert(0, str(GGT / "v2core"))
sys.path.insert(0, str(GGT))
EP = Path("/workspace/work/fb_lite/ep15")
os.environ["GGT_EP"] = str(EP)
os.environ["PATH"] = str(GGT / "v2core" / "bin") + os.pathsep + os.environ.get("PATH", "")

sys.path.insert(0, "/workspace/work/fb_lite")
import episode                                               # noqa: E402
import comp, globe, linework, occlusion, render_v2, gv2       # noqa: E402
from cutout_straighten import CutoutStraighten, Ribbon        # noqa: E402

FPS = 30
W, H = 1080, 1920
FFMPEG = str(GGT / "v2core" / "bin" / "ffmpeg")
SEG = Path("/workspace/work/fb_lite/seg15")
SEG.mkdir(exist_ok=True)


class HoldCam:
    """One camera for the whole beat: `at(t)` always returns the same frame."""

    def __init__(self, lon, lat, hd):
        self._c = gv2.Cam(float(lon), float(lat), float(hd))

    def at(self, _t):
        return self._c


def _sub_beat(story, tl, i):
    """Cut i as its own one-beat episode (t0 = 0), so the seat planner sees the
    camera this cut is drawn with and the caption clock starts at the cut."""
    b, tb = story["beats"][i], tl["beats"][i]
    s1 = dict(story, beats=[b])
    tb1 = dict(tb, t0=0.0, t1=tb["t1"] - tb["t0"])
    tb1["clauses"] = [dict(c, t0=max(0.0, c["t0"] - tb["t0"]), t1=c["t1"] - tb["t0"])
                      for c in tb["clauses"]]
    t1 = dict(tl, beats=[tb1], total=tb1["t1"])
    return s1, t1


def _overlap(ax0, ay0, ax1, ay1, bx0, by0, bx1, by1):
    ix = max(0.0, min(ax1, bx1) - max(ax0, bx0))
    iy = max(0.0, min(ay1, by1) - max(ay0, by0))
    if ix <= 0 or iy <= 0:
        return 0.0
    a = max(1.0, (ax1 - ax0) * (ay1 - ay0))
    b = max(1.0, (bx1 - bx0) * (by1 - by0))
    return ix * iy / min(a, b)


def _worst(boxes):
    worst, pair = 0.0, None
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            la, ba = boxes[i]
            lb, bb = boxes[j]
            if not ba or not bb:
                continue
            o = _overlap(*ba, *bb)
            if o > worst:
                worst, pair = o, (la, lb)
    return round(worst, 4), pair


class Board:
    """The 15 s episode: five cuts, the last one carrying the cutout layer."""

    def __init__(self):
        self.story, self.tl = episode.load_raw()
        self.cuts = []
        for i, (b, tb) in enumerate(zip(self.story["beats"], self.tl["beats"])):
            s1, t1 = _sub_beat(self.story, self.tl, i)
            lon, lat, hd = b["cam"]["moves"][0][1:]
            self.cuts.append(dict(i=i, story=s1, tl=t1, cam=HoldCam(lon, lat, hd),
                                  t0=tb["t0"], dur=tb["t1"] - tb["t0"] + 0.03))
        # the board is declared in the last beat's `cutout` block, not here
        self.board = CutoutStraighten.from_story(
            self.story["beats"][-1], self._measure, cam_factory=gv2.Cam)

    def _measure(self, ref):
        """(polyline, camera) of the measure a cut drew: [beat_id, text]."""
        bid, text = ref
        for b in self.story["beats"]:
            if b["id"] != bid:
                continue
            for o in b["overlays"]:
                if o["kind"] == "measure" and o.get("text") == text:
                    return o["pts"], tuple(b["cam"]["moves"][0][1:])
        raise KeyError(ref)

    def cut_at(self, t):
        for c in self.cuts:
            if c["t0"] - 1e-9 <= t < c["t0"] + c["dur"]:
                return c, t - c["t0"]
        return self.cuts[-1], t - self.cuts[-1]["t0"]

    # ---- one frame
    def frame(self, t):
        cut, lt = self.cut_at(t)
        return self._frame_cut(cut, lt)

    def _frame_cut(self, cut, lt):
        """The repo's pipeline with the one thing this test needs changed: no
        reframe. `render_v2.frame` lets the occlusion solver widen the camera
        to fit a subject's fill, which on a fixed-camera episode is a zoom
        pulse the brief forbids, so the camera stays exactly as authored and
        only the type steps aside."""
        story, tl, cam = cut["story"], cut["tl"], cut["cam"]
        comp.set_grade(story)
        comp.ensure_plan(story, tl, cam)
        fills = render_v2.fills_at(story, tl, lt)
        c = globe.resolve(story, tl, cam.at(lt), lt)
        linework.bind_persist(story, tl)
        items = comp.collect(story, tl, c, lt)
        comp.layout(items, c, lt)
        _c2, cap_y, _again = occlusion.apply(items, c, story, tl, lt, allow_reframe=False)
        fr, _layers = comp.frame_plate(c, "sat", fills, lt)
        if cut["i"] == len(self.cuts) - 1:
            self.board.draw(fr, lt)
            boxes = list(self.board.boxes(lt))
        else:
            boxes = []
        n, text_boxes = comp.draw_overlays(items, fr, c, lt)
        boxes += [(f"ov{k}", b) for k, b in enumerate(text_boxes)]
        _n, cap_box = comp.draw_caption(fr, tl, lt, y=cap_y, story=story, cam_obj=cam)
        if cap_box:
            boxes.append(("caption", cap_box))
        return fr.convert("RGB"), boxes


def render_range(a, b, out):
    bd = Board()
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
           "-pix_fmt", "yuv420p", "-g", "60", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    qc = []
    for i in range(a, b):
        t = i / FPS
        fr, boxes = bd.frame(t)
        p.stdin.write(fr.tobytes())
        cut, lt = bd.cut_at(t)
        worst, pair = _worst(boxes)
        cap = [bx for nm, bx in boxes if nm == "caption"]
        qc.append({"f": i, "cut": cut["i"] + 1, "worst": worst, "pair": pair,
                   "n_text": len(boxes),
                   "cap_y": round((cap[0][1] + cap[0][3]) / 2, 1) if cap else None,
                   "boxes": [[nm, [round(v) for v in bx]] for nm, bx in boxes if bx]})
        if i % 30 == 0:
            print("frame", i, "cut", cut["i"] + 1, flush=True)
    p.stdin.close()
    p.wait()
    (SEG / f"qc_{a}_{b}.json").write_text(json.dumps(qc))
    print("wrote", out, "frames", b - a)


def merge():
    segs = sorted(SEG.glob("seg_*.mp4"))
    if not segs:
        raise SystemExit("no segments")
    lst = SEG / "list.txt"
    lst.write_text("".join(f"file '{p.resolve()}'\n" for p in segs))
    video = SEG / "video.mp4"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", str(lst), "-c", "copy", str(video)], check=True)
    audio = Path("/workspace/work/fb_lite/audio15/mix.wav")
    dst = Path("/workspace/downloads/flipcut_lite_15s_test.mp4")
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(video),
                    "-i", str(audio), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", str(dst)], check=True)
    print("->", dst)
    qc = []
    for p in sorted(SEG.glob("qc_*.json")):
        qc += json.loads(p.read_text())
    qc.sort(key=lambda r: r["f"])
    (Path("/workspace/work/fb_lite") / "qc15.json").write_text(json.dumps(qc))
    worst = max((r["worst"], r["f"], r["pair"]) for r in qc)
    print("frames", len(qc), "worst text overlap", worst)
    ys = sorted({r["cap_y"] for r in qc if r["cap_y"]})
    print("caption y values", ys[:6], "n", len(ys))


if __name__ == "__main__":
    if sys.argv[1] == "--merge":
        merge()
    else:
        a, b = int(sys.argv[1]), int(sys.argv[2])
        out = sys.argv[3] if len(sys.argv) > 3 else str(SEG / f"seg_{a:05d}.mp4")
        render_range(a, b, out)
