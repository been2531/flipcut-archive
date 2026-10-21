#!/usr/bin/env bash
# mat-fold tall talking-mat (~20s). Character-only. Seedream plates from matimg/ (0 credits).
set -euo pipefail
R=/workspace/wt-pair1
SRC_IMG=/workspace/next6/improve/matimg
S=$R/video/refs/mat-fold/src
O=/workspace/next6/improve/mat-tall
T=$O/plates
mkdir -p "$S" "$T"
# copy approved stills only (no *-old.png)
for n in s1 s2 s6 s7 n0 n2 n5 n6 n7; do cp -f "$SRC_IMG/mat-$n.png" "$S/mat-$n.png"; done
FONT=$R/video/channel/letterbox-layout/fonts/BlackHanSans-Regular.ttf
python3 - "$S" "$T" "$FONT" <<'PY'
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance
S, T, fp = sys.argv[1:4]
W, H = 1080, 1200

def fit(path, cy=0.5, zoom=1.0, cx=0.5):
    im = Image.open(path).convert("RGB")
    if zoom > 1:
        w, h = im.size
        nw, nh = int(w / zoom), int(h / zoom)
        x = int((w - nw) * cx)
        y = int((h - nh) * cy)
        im = im.crop((x, y, x + nw, y + nh))
    # centering cy maps face toward upper-middle of 1080x1200; leave bottom ~15% for captions
    return ImageOps.fit(
        ImageEnhance.Contrast(im).enhance(1.05),
        (W, H),
        Image.Resampling.LANCZOS,
        centering=(cx, cy),
    )

# Scene map (danger-first, one idea each):
# 0 fold danger hook | 1 wardrobe storage | 2 laid on bed | 3 crease danger
# 4 heating wire | 5 fire stats (alarm) | 6 no latex | 7 roll storage | 8 KC | 9 CTA
# s2/s4/s5: crop carefully — character upper-middle, bottom clear for captions
fit(f"{S}/mat-n0.png", cy=0.0, zoom=1.35, cx=0.5).save(f"{T}/p0.png")   # hook: folded, glowing seam (upper crop)
fit(f"{S}/mat-s1.png", cy=0.40).save(f"{T}/p1.png")                 # stored in wardrobe last year
fit(f"{S}/mat-n2.png", cy=0.45).save(f"{T}/p2.png")                 # pulled out of box, creased
fit(f"{S}/mat-s2.png", cy=0.34).save(f"{T}/p3.png")                 # glowing crease = danger
fit(f"{S}/mat-s2.png", cy=0.85, zoom=1.6, cx=0.5).save(f"{T}/p4.png")  # zoom on bent heating wire
fit(f"{S}/mat-n5.png", cy=1.0).save(f"{T}/p5.png")                 # fire = 242건
fit(f"{S}/mat-n6.png", cy=0.40).save(f"{T}/p6.png")                 # latex: hand up 'no'
fit(f"{S}/mat-n7.png", cy=0.42).save(f"{T}/p7.png")                 # rolled up
fit(f"{S}/mat-s6.png", cy=0.40).save(f"{T}/p8.png")                 # KC medal
fit(f"{S}/mat-s7.png", cy=0.42).save(f"{T}/p9.png")                 # CTA wave

lab = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(lab).text(
    (W - 24, 40),
    "AI 재현 이미지",
    font=ImageFont.truetype(fp, 26),
    fill=(200, 200, 204, 255),
    anchor="rt",
    stroke_width=2,
    stroke_fill=(0, 0, 0, 255),
)
lab.save(f"{T}/label.png")
print("plates ok")
PY

export KB_W=1080 KB_H=1200
source "$R/video/channel/motion/kenburns.sh"
# lengths match mat-fold-tall.subs.json (CTA 18-20 silent in voice.json)
LEN=(2.2 2.0 2.0 2.2 2.0 2.2 2.0 2.0 1.4 2.0)
MODE=(punch in in punch in in in in in out)
: > "$T/concat.txt"
for i in $(seq 0 9); do
  kb_clip "$T/p$i.png" "$T/s$i.mp4" "${LEN[$i]}" "${MODE[$i]}" "$T/label.png"
  echo "file '$T/s$i.mp4'" >> "$T/concat.txt"
done
ffmpeg -v error -y -f concat -safe 0 -i "$T/concat.txt" -c:v libx264 -crf 16 -pix_fmt yuv420p -an "$O/video.mp4"

# audio: M1 voice + Sneaky Business ≈−19 dB, 2 dB duck, quiet SFX
rm -f "$O/voice.wav" "$O/mix.wav" "$O/bed.wav" "$O/mix_raw.wav"
ffmpeg -v error -y -t 20.5 -i /workspace/next6/lib3/sneaky-business.mp3 -ar 48000 -ac 1 "$O/bed.wav"
/workspace/venv-supertonic/bin/python "$R/video/channel/voice/supertonic_cues.py" \
  "$R/video/projects/mat-fold/mat-fold-tall.voice.json" "$O/bed.wav" "$O/mix_raw.wav" \
  --dur 20.0 --bed-rel-db -19 --duck-db 2 --tail-ms 80 --voice M1 --voice-out "$O/voice.wav"

/workspace/venv-supertonic/bin/python - "$O" <<'PY'
import sys, numpy as np, soundfile as sf
O = sys.argv[1]
SR = 48000
N = 20 * SR

def box(x, k):
    c = np.cumsum(np.concatenate([[0], x]))
    h = k // 2
    i = np.clip(np.arange(len(x)) - h, 0, len(x))
    j = np.clip(np.arange(len(x)) + k - h, 0, len(x))
    return (c[j] - c[i]) / k

v, _ = sf.read(f"{O}/voice.wav")
v = np.pad(v, (0, N))[:N]
b, _ = sf.read(f"{O}/bed.wav")
b = np.pad(b, (0, N))[:N]
w = int(0.05 * SR)
e = np.sqrt(box(v ** 2, w))
act = e > 0.01 * e.max()
rms = lambda x: np.sqrt(np.mean(x ** 2)) + 1e-12
sp = box(act.astype(float), int(0.4 * SR)) > 0
g = box(np.where(sp, 10 ** (-2 / 20), 1.0), int(0.25 * SR))
b *= rms(v[act]) * 10 ** (-18 / 20) / rms(b[act])
f = np.ones(N)
f[: int(0.3 * SR)] = np.linspace(0, 1, int(0.3 * SR))
f[-int(0.6 * SR) :] = np.linspace(1, 0, int(0.6 * SR))
bed = b * g * f
t = lambda d: np.arange(int(d * SR)) / SR
rng = np.random.default_rng(19)
n = rng.normal(0, 1, int(0.30 * SR))
k = np.ones(40) / 40
n = n - np.convolve(n, k, "same")
env = np.sin(np.pi * t(0.30) / 0.30) ** 3
whoosh = box(n, 6) * env
# soft crackle for fold/danger beats
cr = np.sin(2 * np.pi * 420 * t(0.18)) * np.exp(-t(0.18) * 14) * np.minimum(1, t(0.18) / 0.008)
sfx = np.zeros(N)
vr = rms(v[act])

def put(x, at, db):
    x = x * vr * 10 ** (db / 20) / (rms(x[np.abs(x) > 1e-4]))
    s = int(at * SR)
    sfx[s : s + len(x)] += x[: N - s]

put(whoosh, 2.2, -26)
put(cr, 6.2, -24)
put(whoosh, 10.4, -26)
# (dropped: crackle on roll scene)
mix = v + bed + sfx
mix *= 10 ** (-1.5 / 20) / np.abs(mix).max()
L = lambda x: 20 * np.log10(rms(x))
print("bed vs voice (speaking) %.1f dB" % (L(bed[act]) - L(v[act])))
sf.write(f"{O}/mix.wav", np.stack([mix, mix], 1), SR)
PY

ffmpeg -v error -y -i "$O/video.mp4" -i "$O/mix.wav" -map 0:v -map 1:a \
  -c:v copy -c:a aac -b:a 192k -t 20 "$R/video/refs/mat-fold/mat-fold-tall-work.mp4"
echo OK_MAT
