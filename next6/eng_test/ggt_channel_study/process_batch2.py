import os, sys, json, subprocess, math
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ProcessPoolExecutor

VID_DIR = "/workspace/next6/eng_test/ggt_channel_study/videos_batch2"
SHEET_DIR = "/workspace/next6/eng_test/ggt_channel_study/sheets_batch2"
os.makedirs(SHEET_DIR, exist_ok=True)

try:
    FONT_SM = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 13)
except:
    FONT_SM = ImageFont.load_default()

BATCH2_META = [
    ("nZrFFhHGH-w", "Cat1_TechInfra", "US Interstate Highways Numbering (14M)"),
    ("FmWxPKSGdms", "Cat1_TechInfra", "Longest vs Shortest Flight in World (11M)"),
    ("r4BuA9MNq3E", "Cat1_TechInfra", "Longest Road: Pan-American Highway (16M)"),
    ("dIsxL4iI_1A", "Cat1_TechInfra", "Longest Bridge Over Water: Pontchartrain (5.5M)"),
    ("JwRDszzj7EU", "Cat1_TechInfra", "Highest Bridge in World: Huajiang China (1.5M)"),
    ("g0ZWZ34i8PE", "Cat1_TechInfra", "Why Radars Don't Work Over Oceans (2.4M)"),
    ("3G9Ce2UK1fg", "Cat1_TechInfra", "Why USA Wants Panama Canal (1.7M)"),
    ("aPVyZlpE_Y0", "Cat1_TechInfra", "Why Sahara Isn't Covered in Solar Panels (884K)"),
    ("9Xvc6tkRSVc", "Cat1_TechInfra", "Longest Train Route USA: Chicago-LA (1.0M)"),

    ("9rPFqhphbRM", "Cat2_MysteryCrime", "Why No Bridge UK-Ireland: Munitions Graveyard (11M)"),
    ("6dKcLN5i0O0", "Cat2_MysteryCrime", "2,056 Nuclear Explosions Testing Map (1.1M)"),
    ("zM5dsxZucKM", "Cat2_MysteryCrime", "Hawaii's Forbidden Island: Niihau (16M)"),
    ("CWcQ-W7hUZY", "Cat2_MysteryCrime", "Why US Drops Millions of Flies on Panama (14M)"),
    ("B1P_PvkVbg8", "Cat2_MysteryCrime", "Most Dangerous Island: North Sentinel (6.0M)"),
    ("50Hvy-PZMaM", "Cat2_MysteryCrime", "Red Sea Under Attack: Yemen Chokepoint (4.6M)"),
    ("xTbZNJCLHQw", "Cat2_MysteryCrime", "How Switzerland Avoided WWII Invasion (8.2M)"),
    ("RFJhzBwVFSs", "Cat2_MysteryCrime", "How US Defeated Japan: WWII Pacific Island Hopping (1.7M)"),

    ("9bu4pyTeNxM", "Cat3_MultiState", "Oklahoma Panhandle Border History (26M)"),
    ("c1q6jnTsxn8", "Cat3_MultiState", "US Towns Surrounded by Canada Enclaves (23M)"),
    ("Yd9W0Cwuuqo", "Cat3_MultiState", "Two New Yorks & Two Washingtons in USA (20M)"),
    ("yNKTjkGzEZA", "Cat3_MultiState", "Why USA Is So Huge: 13 Colonies to 50 States (6.0M)"),
    ("PrwelKiqJs0", "Cat3_MultiState", "Blue Banana Megaregion in Europe (1.4M)"),
    ("YkAgTs3qydA", "Cat3_MultiState", "Most Complicated Border: Baarle Enclaves (805K)"),
    ("mlZ-kqdqCC4", "Cat3_MultiState", "Why There Are 2 Portlands: Oregon vs Maine (3.8M)"),
    ("mFkqE5kq3I8", "Cat3_MultiState", "Why Virginia Split Into Two States (3.4M)"),

    ("MYles8JV_1Q", "Cat4_RoutesScale", "Around the World in 80 Days Route Map (7.9M)"),
    ("6yqQ2N7Yy1Q", "Cat4_RoutesScale", "Longest Distance to Swim Without Land (22M)"),
    ("DjhZuN0woDY", "Cat4_RoutesScale", "All Maps Are Lying: True Size of Countries (10M)"),
    ("5cTE8SLstEc", "Cat4_RoutesScale", "Why Wyoming Is So Empty: Population Map (10M)"),
    ("Z46agqI5HHY", "Cat4_RoutesScale", "Why Nobody Lives in Upstate NY: Erie Canal Corridor (1.2M)"),
    ("pFwruouNxis", "Cat4_RoutesScale", "Why 13 Colonies Declared Independence (1.7M)"),
    ("pBQ8QfqjrD8", "Cat4_RoutesScale", "Longest Bird Migration: 70,000 km Pole to Pole (994K)")
]

def get_duration(path):
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", path]
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        return float(p.stdout.strip())
    except:
        return 60.0

def process_one(item):
    vid, cat, title = item
    path = os.path.join(VID_DIR, f"{vid}.mp4")
    if not os.path.exists(path):
        return None
    dur = get_duration(path)
    # Extract at 0.5s intervals for the first 35s (70 frames) + 2.0s intervals for full video
    # Wait: let's extract 1.0s intervals across the ENTIRE video (or 0.5s up to 45s = 90 frames in a 10x9 grid!)
    # Actually 0.5s for 0..45s (90 frames, 10x9 grid) or 1.0s for 0..90s covers the whole video at high density!
    # Even better: let's use step=0.5s for videos <= 65s (120 frames = 12x10 grid) and step=1.0s for videos > 65s!
    step = 0.5 if dur <= 65.0 else 1.0
    fps_out = 1.0 / step
    tw, th = 160, 284
    cmd = [
        "ffmpeg", "-v", "error", "-i", path,
        "-vf", f"fps={fps_out},scale={tw}:{th}",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"
    ]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    raw = p.stdout.read()
    p.wait()
    fsize = tw * th * 3
    n = len(raw) // fsize
    if n == 0:
        return None
    arr = np.frombuffer(raw[:n * fsize], dtype=np.uint8).reshape((n, th, tw, 3))

    cols = 12 if n > 70 else 10
    rows = math.ceil(n / cols)
    sheet = Image.new("RGB", (cols * tw, rows * th + 36), (14, 16, 22))
    dr_s = ImageDraw.Draw(sheet)
    dr_s.text((10, 8), f"{vid} [{cat}] — {title} (dur={dur:.1f}s, step={step}s)", fill=(255, 230, 90), font=FONT_SM)

    lap_vars = []
    contrasts = []
    sats = []
    prev_gray = None
    motions = []

    for i in range(n):
        t = i * step
        rgb = arr[i]
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
        lap_vars.append(float(cv2.Laplacian(gray, cv2.CV_64F).var()))
        contrasts.append(float(gray.std()))
        sats.append(float(hsv[:, :, 1].mean()))
        if prev_gray is not None:
            motions.append(float(np.mean(np.abs(gray.astype(np.float32) - prev_gray.astype(np.float32)))))
        prev_gray = gray

        pil = Image.fromarray(rgb)
        dr = ImageDraw.Draw(pil)
        dr.rectangle([3, 3, 76, 22], fill=(0, 0, 0))
        dr.text((6, 4), f"t={t:.1f}s", fill=(255, 235, 60), font=FONT_SM)
        r = i // cols
        c = i % cols
        sheet.paste(pil, (c * tw, 36 + r * th))

    out_jpg = os.path.join(SHEET_DIR, f"contact_{vid}.jpg")
    sheet.save(out_jpg, quality=86)

    return {
        "vid_id": vid,
        "category": cat,
        "title": title,
        "duration_s": round(dur, 2),
        "step_s": step,
        "frames_extracted": n,
        "mean_sharpness_lap": round(float(np.mean(lap_vars)), 1),
        "p90_sharpness_lap": round(float(np.percentile(lap_vars, 90)), 1),
        "mean_contrast_std": round(float(np.mean(contrasts)), 1),
        "mean_saturation": round(float(np.mean(sats)), 1),
        "sheet_path": out_jpg
    }

if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=8) as ex:
        results = [r for r in ex.map(process_one, BATCH2_META) if r is not None]
    with open("/workspace/next6/eng_test/ggt_channel_study/batch2_metrics_32vids.json", "w") as f:
        json.dump(results, f, indent=2)
    print(f"Processed {len(results)}/32 contact sheets and metrics.")
