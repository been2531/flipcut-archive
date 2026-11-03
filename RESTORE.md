# Restoring FlipCut work onto a fresh box

This repo mirrors FlipCut (@flipcut0) Shorts work under `/workspace`:
the top-level folders here (`next6/`, `xshorts/`, `bgmstudy/`) map 1:1 to `/workspace/next6`, `/workspace/xshorts`, `/workspace/bgmstudy`.

## 1. Code, notes, data, sheets (git)
```bash
gh auth status                       # must be logged in (never paste tokens into files)
gh repo clone been2531/flipcut-archive /workspace/flipcut-archive
mkdir -p /workspace/next6 && cp -an /workspace/flipcut-archive/next6/. /workspace/next6/
mkdir -p /workspace/xshorts && cp -an /workspace/flipcut-archive/xshorts/. /workspace/xshorts/
mkdir -p /workspace/bgmstudy && cp -an /workspace/flipcut-archive/bgmstudy/. /workspace/bgmstudy/
```
(`cp -n` never overwrites existing local files; use `cp -a` to force the archived version.)

## 2. Deliverable videos (GitHub Release assets)
`VIDEOS_MANIFEST.json` lists every video: original `path`, `size`, `sha256`, release `tag`, `asset`, `url`.
```bash
cd /workspace/flipcut-archive
python3 - <<'PY'
import json, os, subprocess, hashlib
m = json.load(open("VIDEOS_MANIFEST.json"))
for rel, v in m["videos"].items():
    dst = "/workspace/" + rel
    if os.path.exists(dst) and os.path.getsize(dst) == v["size"]: continue
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    tmp = "/tmp/" + v["asset"]
    subprocess.run(["gh","release","download",v["tag"],"-R","been2531/flipcut-archive",
                    "-p",v["asset"],"-O",tmp,"--clobber"], check=True)
    h = hashlib.sha256(open(tmp,"rb").read()).hexdigest()
    assert h == v["sha256"], rel
    os.replace(tmp, dst); print("restored", rel)
PY
```
Downloaded third-party reference videos are NOT stored (copyright); `third_party_refs` lists their paths and YouTube URLs to re-download with yt-dlp.

## 3. Large map / geo data (not in git)
Fresh clones need these before `flipcut.py build` can render:
- `next6/eng_test/b1/data/geo.pkl` — gitignored (`*.pkl`); copy from a working box or symlink from backup.
- `next6/eng_test/maps3/` — episode mosaics (`*.jpg` + sidecars) and `flags/*.png` used by Cutouts (~81 files for lean acceptance episodes). Fetch from the box tree, a Release asset bundle, or regenerate per `MAP_FORMAT.md`.

Without them, stages **maps**, **assets**, and **render** will fail on missing files even when code is up to date.

## 4. Not archived (regenerate)
- Python venvs (`/workspace/venv-*`), model weights, `oss_tts`.
- TTS takes (`tts/`), frame dumps, `parts/`, `_scratch/`, map tiles (`maps3/tiles`, re-fetch from GSI/PDOK/S2), raw SEC filings, large shapefiles/OSM, audio except `sfxlib`.
- Secrets: OAuth/token/cookie files are never committed. Re-authorise YouTube upload credentials and `gh auth login` by hand.
- See `SKIPPED.json` for files excluded by the secret scan.

## 5. Keep syncing
```bash
bash /workspace/next6/flipcut_sync.sh     # log: /workspace/next6/flipcut_sync.log
```
