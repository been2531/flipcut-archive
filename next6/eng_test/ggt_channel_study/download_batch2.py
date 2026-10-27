import os, subprocess
from concurrent.futures import ThreadPoolExecutor

OUT_DIR = "/workspace/next6/eng_test/ggt_channel_study/videos_batch2"
os.makedirs(OUT_DIR, exist_ok=True)

BATCH2_VIDS = [
    # Cat 1: Tech, Infrastructure, Megaprojects, Networks & Multi-Point Routes
    "nZrFFhHGH-w", "FmWxPKSGdms", "r4BuA9MNq3E", "dIsxL4iI_1A", "JwRDszzj7EU",
    "g0ZWZ34i8PE", "3G9Ce2UK1fg", "aPVyZlpE_Y0", "9Xvc6tkRSVc",
    # Cat 2: Crime, Mystery, Bombs/Explosions, Forbidden Zones, Military & Disasters
    "9rPFqhphbRM", "6dKcLN5i0O0", "zM5dsxZucKM", "CWcQ-W7hUZY", "B1P_PvkVbg8",
    "50Hvy-PZMaM", "xTbZNJCLHQw", "RFJhzBwVFSs",
    # Cat 3: Multi-State / Geopolitics, Strange Borders, Enclaves & Comparisons
    "9bu4pyTeNxM", "c1q6jnTsxn8", "Yd9W0Cwuuqo", "yNKTjkGzEZA", "PrwelKiqJs0",
    "YkAgTs3qydA", "mlZ-kqdqCC4", "mFkqE5kq3I8",
    # Cat 4: Global Routes, Scale Metaphors, Empires & Data Visualization
    "MYles8JV_1Q", "6yqQ2N7Yy1Q", "DjhZuN0woDY", "5cTE8SLstEc", "Z46agqI5HHY",
    "pFwruouNxis", "pBQ8QfqjrD8"
]

def dl_one(vid):
    out_path = os.path.join(OUT_DIR, f"{vid}.mp4")
    if os.path.exists(out_path) and os.path.getsize(out_path) > 100000:
        return (vid, "exists", os.path.getsize(out_path))
    cmd = [
        "yt-dlp", "-q", "--no-warnings",
        "-f", "bv*[height<=720][vcodec^=avc1]+ba[ext=m4a]/b[height<=720][ext=mp4]/bv*[height<=720]+ba/b",
        "--merge-output-format", "mp4",
        "-o", out_path,
        f"https://www.youtube.com/shorts/{vid}"
    ]
    subprocess.run(cmd, check=False)
    sz = os.path.getsize(out_path) if os.path.exists(out_path) else 0
    return (vid, "downloaded" if sz > 0 else "failed", sz)

with ThreadPoolExecutor(max_workers=8) as ex:
    res = list(ex.map(dl_one, BATCH2_VIDS))

ok = [r for r in res if r[2] > 0]
print(f"Downloaded {len(ok)}/{len(BATCH2_VIDS)} videos, total MB: {sum(r[2] for r in ok)/1e6:.1f} MB")
for r in res:
    if r[2] == 0:
        print("FAILED:", r)
