#!/usr/bin/env python3
"""ranking_map 오디오 에셋을 소스에서 다시 받아 `assets/audio/`를 재구성한다.

에셋은 저장소에 커밋돼 있어 평소에는 실행할 필요가 없다. 라이선스 원본을 다시 받거나
BGM을 다른 트랙으로 바꿀 때 쓴다. 하는 일:

- BGM: Mixkit mp3를 그대로 내려받아 `bgm/`에 둔다(파일명·출처는 아래 BGM 표).
- SFX: Freesound CC0 미리보기(HQ mp3) → 48 kHz/16-bit WAV, 피크 -1.0 dBFS 정규화.
- `manifest.json`(sha256·출처·라이선스)을 다시 쓴다.

    python3 flipcut/ranking_map/tools/fetch_audio.py            # 없는 것만
    python3 flipcut/ranking_map/tools/fetch_audio.py --force    # 전부 다시
    python3 flipcut/ranking_map/tools/fetch_audio.py --bgm 293  # Mixkit 트랙 번호 교체

BGM을 바꾸면 `bgm/cue.json`의 `bpm`·`drop`(드롭이 놓이는 박 위치)을 새 트랙에 맞게
고쳐야 한다 — `audio.py`의 컷 격자(2.6s = 6박)가 그 값에 걸린다.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import urllib.request
import wave

import numpy as np

SR = 48000
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "audio")
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"}

# (Freesound id, 파일명, 설명)
SFX = [
    ("754420", "impact_deep_01.wav", "deep cinematic impact 1 — 국가 컷 타격(주)"),
    ("754423", "impact_deep_02.wav", "deep cinematic impact 4 — 컷 타격(교대)·몽타주"),
    ("856173", "braam_hit.wav", "brass braam impact — 드롭·히어로"),
    ("856174", "sub_drop.wav", "sub-bass rumble drop — 히어로 서브"),
    ("859482", "riser_cine.wav", "cinematic riser — 빌드"),
    ("860422", "riser_sub.wav", "sub drop and rise — 몽타주·히어로 빌드"),
    ("398638", "whoosh_low.wav", "low frequency whoosh — 컷 직전"),
    ("701104", "whoosh_air.wav", "whoosh stereo light — 공기층"),
]

BGM = {
    "262": dict(file="praise_the_lord_arulo_140.mp3", title="Praise the Lord", artist="Arulo",
                url="https://assets.mixkit.co/music/262/262.mp3",
                page="https://mixkit.co/free-stock-music/trap/"),
}


def ffmpeg():
    for p in ("/workspace/bin/ffmpeg", "/usr/local/bin/ffmpeg", "ffmpeg"):
        if os.path.sep not in p or os.path.exists(p):
            return p
    return "ffmpeg"


def fetch(url, path, force=False):
    if os.path.exists(path) and not force and os.path.getsize(path) > 4096:
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r, open(path + ".part", "wb") as f:
        f.write(r.read())
    os.replace(path + ".part", path)
    return True


def decode(path):
    p = subprocess.run([ffmpeg(), "-v", "error", "-i", path, "-ac", "2", "-ar", str(SR),
                        "-f", "f32le", "-"], capture_output=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.decode()[:400])
    return np.frombuffer(p.stdout, dtype=np.float32).reshape(-1, 2).copy()


def write_wav16(path, x):
    y = np.clip(x, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((y * 32767).astype("<i2").tobytes())


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def prep_sfx(mp3, wav_path):
    x = decode(mp3)
    m = np.abs(x).max(1)
    nz = np.where(m > m.max() * 10 ** (-60 / 20))[0]
    if len(nz):
        x = x[max(0, nz[0] - int(0.002 * SR)):]
    x = x * (10 ** (-1.0 / 20) / (np.abs(x).max() + 1e-9))
    n = int(0.06 * SR)
    x[-n:] *= np.linspace(1, 0, n)[:, None]
    write_wav16(wav_path, x)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--bgm", default="262", help="Mixkit 트랙 번호")
    a = ap.parse_args()

    tmp = os.path.join(OUT, ".downloads")
    os.makedirs(tmp, exist_ok=True)
    man = {"sample_rate": SR, "sfx": [], "bgm": None}

    for sid, name, note in SFX:
        src_mp3 = os.path.join(tmp, sid + "_hq.mp3")
        # 미리보기 URL에는 올린 사람의 user-id가 붙어서, 사운드 페이지에서 찾는다
        page = "https://freesound.org/s/%s/" % sid
        html = urllib.request.urlopen(urllib.request.Request(page, headers=UA), timeout=60).read().decode("utf-8", "replace")
        m = re.search(r'data-mp3="(https://cdn\.freesound\.org/previews/[^"]+-lq\.mp3)"', html)
        if not m:
            raise RuntimeError("미리보기 URL을 찾지 못함: %s" % page)
        url = m.group(1).replace("-lq.mp3", "-hq.mp3")
        got = fetch(url, src_mp3, a.force)
        dst = os.path.join(OUT, "sfx", name)
        if got or a.force or not os.path.exists(dst):
            prep_sfx(src_mp3, dst)
        man["sfx"].append({"file": "sfx/" + name, "source": page, "preview": url,
                           "license": "CC0 1.0 (public domain dedication)", "note": note,
                           "sha256": sha(dst), "bytes": os.path.getsize(dst)})
        print("sfx  ", name)

    b = BGM[a.bgm]
    dst = os.path.join(OUT, "bgm", b["file"])
    got = fetch(b["url"], dst, a.force)
    man["bgm"] = {"file": "bgm/" + b["file"], "title": b["title"], "artist": b["artist"],
                  "url": b["url"], "source": b["page"],
                  "license": "Mixkit Stock Music Free License",
                  "license_url": "https://mixkit.co/license/#musicFree",
                  "sha256": sha(dst), "bytes": os.path.getsize(dst)}
    print("bgm  ", b["file"], "(downloaded)" if got else "(cached)")
    json.dump(man, open(os.path.join(OUT, "manifest.json"), "w"), ensure_ascii=False, indent=2)
    print("manifest", os.path.join(OUT, "manifest.json"))


if __name__ == "__main__":
    main()
