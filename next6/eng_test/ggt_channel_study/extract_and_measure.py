import os, sys, json, subprocess, math
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

VID_DIR = "/workspace/next6/eng_test/ggt_channel_study/videos"
SHEET_DIR = "/workspace/next6/eng_test/ggt_channel_study/sheets"
os.makedirs(SHEET_DIR, exist_ok=True)

try:
    FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
    FONT_SM = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
except:
    FONT = ImageFont.load_default()
    FONT_SM = FONT

def read_frames_ffmpeg(path, fps_out=2.0, w=270, h=480, max_sec=100.0):
    cmd = [
        "ffmpeg", "-v", "error", "-t", str(max_sec), "-i", path,
        "-vf", f"fps={fps_out},scale={w}:{h}",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"
    ]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    raw = p.stdout.read()
    p.wait()
    frame_size = w * h * 3
    n = len(raw) // frame_size
    if n == 0:
        return []
    arr = np.frombuffer(raw[:n * frame_size], dtype=np.uint8).reshape((n, h, w, 3))
    return arr

def get_duration(path):
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", path]
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        return float(p.stdout.strip())
    except:
        return 60.0

def make_half_sec_sheet(vid_id, start_sec=0.0, max_sec=30.0, step=0.5, cols=10, suffix=""):
    path = os.path.join(VID_DIR, f"{vid_id}.mp4")
    if not os.path.exists(path):
        return None
    tw, th = 180, 320
    fps_out = 1.0 / step
    dur_len = max_sec - start_sec
    cmd = [
        "ffmpeg", "-v", "error", "-ss", str(start_sec), "-t", str(dur_len), "-i", path,
        "-vf", f"fps={fps_out},scale={tw}:{th}",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"
    ]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    raw = p.stdout.read()
    p.wait()
    frame_size = tw * th * 3
    n = len(raw) // frame_size
    if n == 0:
        return None
    arr = np.frombuffer(raw[:n * frame_size], dtype=np.uint8).reshape((n, th, tw, 3))
    thumbs = []
    for i in range(n):
        t = start_sec + i * step
        pil = Image.fromarray(arr[i])
        dr = ImageDraw.Draw(pil)
        dr.rectangle([4, 4, 86, 26], fill=(0, 0, 0))
        dr.text((8, 6), f"t={t:.1f}s", fill=(255, 230, 0), font=FONT_SM)
        thumbs.append(pil)
    rows = math.ceil(len(thumbs) / cols)
    sheet = Image.new("RGB", (cols * tw, rows * th), (15, 15, 20))
    for idx, im in enumerate(thumbs):
        sheet.paste(im, ((idx % cols) * tw, (idx // cols) * th))
    out_path = os.path.join(SHEET_DIR, f"halfsec_{vid_id}{suffix}.jpg")
    sheet.save(out_path, quality=88)
    return out_path

def analyze_video_metrics(vid_id):
    path = os.path.join(VID_DIR, f"{vid_id}.mp4")
    if not os.path.exists(path):
        return None
    dur = get_duration(path)
    arr = read_frames_ffmpeg(path, fps_out=10.0, w=270, h=480, max_sec=min(dur, 100.0))
    if len(arr) == 0:
        return None

    prev_gray = None
    motions = []
    lap_vars = []
    contrasts = []
    sats = []

    for i in range(len(arr)):
        t = i * 0.1
        rgb = arr[i]
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
        lap = cv2.Laplacian(gray, cv2.CV_64F).var()
        lap_vars.append(float(lap))
        contrasts.append(float(gray.std()))
        sats.append(float(hsv[:, :, 1].mean()))
        if prev_gray is not None:
            diff = float(np.mean(np.abs(gray.astype(np.float32) - prev_gray.astype(np.float32))))
            motions.append((round(float(t), 2), round(diff, 2), round(float(lap), 1)))
        prev_gray = gray

    cmd_sil = ["ffmpeg", "-i", path, "-af", "silencedetect=noise=-32dB:d=0.15", "-f", "null", "-"]
    p = subprocess.run(cmd_sil, stderr=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    sil_durs = []
    for line in p.stderr.splitlines():
        if "silence_duration:" in line:
            try:
                sil_durs.append(float(line.split("silence_duration:")[1].strip().split()[0]))
            except:
                pass

    flights = []
    in_flight = False
    f_start = 0.0
    for t, m, l in motions:
        if m > 12.0 and not in_flight:
            in_flight = True
            f_start = t
        elif m <= 8.0 and in_flight:
            in_flight = False
            if t - f_start >= 0.3:
                flights.append((round(f_start, 2), round(t, 2), round(t - f_start, 2)))

    return {
        "vid_id": vid_id,
        "duration_s": round(dur, 2),
        "mean_sharpness_lap": round(float(np.mean(lap_vars)), 1),
        "p90_sharpness_lap": round(float(np.percentile(lap_vars, 90)), 1),
        "mean_contrast_std": round(float(np.mean(contrasts)), 1),
        "mean_saturation": round(float(np.mean(sats)), 1),
        "pause_count_ge_150ms": len(sil_durs),
        "total_pause_s": round(sum(sil_durs), 2),
        "pause_pct": round(100.0 * sum(sil_durs) / max(dur, 1.0), 1),
        "median_pause_ms": round(float(np.median(sil_durs) * 1000.0), 0) if sil_durs else 0,
        "flights_detected": flights[:12],
    }

# Generate 0.5s contact sheets
for vid, s0, s1, suf in [
    ("PPe8yNfztYc", 0.0, 35.0, "_p1"),
    ("PPe8yNfztYc", 35.0, 64.0, "_p2"),
    ("oGrW_SVy-UI", 0.0, 50.0, "_p1"),
    ("oGrW_SVy-UI", 50.0, 99.0, "_p2"),
    ("iaeYlPNeZio", 0.0, 35.0, ""),
    ("xGmyqt_Ild0", 0.0, 35.0, ""),
    ("Mi543mIs5Ks", 0.0, 35.0, ""),
    ("T2muEW1Jn3M", 0.0, 35.0, ""),
    ("iZS0b9U9UPs", 0.0, 35.0, ""),
    ("_t8ujQL3xnY", 0.0, 35.0, ""),
]:
    out = make_half_sec_sheet(vid, start_sec=s0, max_sec=s1, step=0.5, cols=10, suffix=suf)
    print("Sheet:", vid, suf, "->", out)

all_vids = [
    "PPe8yNfztYc", "oGrW_SVy-UI", "iaeYlPNeZio", "xGmyqt_Ild0",
    "Mi543mIs5Ks", "T2muEW1Jn3M", "iZS0b9U9UPs", "_t8ujQL3xnY",
    "zsh8aoGtOr0", "15-CJpriMYg", "NCkQ9WDCftM", "BmNSUb8HxCA",
    "b4LUewGSPJQ", "D_vFH6eKcsw"
]
results = []
for v in all_vids:
    m = analyze_video_metrics(v)
    if m:
        results.append(m)
        print(f"Analyzed {v:12s} | dur={m['duration_s']:5.1f}s | sharp={m['mean_sharpness_lap']:6.1f} | contrast={m['mean_contrast_std']:4.1f} | pauses={m['pause_count_ge_150ms']:2d} ({m['pause_pct']:4.1f}%) | median_pause={m['median_pause_ms']:.0f}ms")

with open("/workspace/next6/eng_test/ggt_channel_study/forensic_metrics_14vids.json", "w") as f:
    json.dump(results, f, indent=2)
