#!/bin/sh
# GeoGlobeTales-style 3D globe zoom shorts renderer.
#
# The workspace shell caps a single command at ~300 s, so the 609-frame master is rendered in
# 100-frame segments (video only) and concatenated, then the audio mix is muxed in one pass.
#
#   sh render.sh                 # everything: audio -> 6 segments -> concat -> mux
#   CONFIG=targets/other.json sh render.sh
#
set -e
cd "$(dirname "$0")"
CONFIG="${CONFIG:-targets/chile_argentina.json}"
OUT="${OUT:-/workspace/downloads/geoglobe_sample.mp4}"
FF=$(python3 -c "import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())")

mkdir -p out/seg
echo "== 1/4 narration, sound design, mix"
python3 -m geoglobe.pipeline --config "$CONFIG" --stills 0.01 > out/last_audio.log 2>&1 || true
rm -f out/stills/t00.01.png

echo "== 2/4 frames"
for RANGE in 0:100 100:200 200:300 300:400 400:500 500:609; do
  NAME=seg_$(echo "$RANGE" | cut -d: -f1).mp4
  [ -f "out/seg/$NAME" ] || python3 -m geoglobe.pipeline --config "$CONFIG" --skip-audio \
      --video-only --frames "$RANGE" --out "out/seg/$NAME"
done

echo "== 3/4 concatenate"
printf "file 'seg_000.mp4'\nfile 'seg_100.mp4'\nfile 'seg_200.mp4'\nfile 'seg_300.mp4'\nfile 'seg_400.mp4'\nfile 'seg_500.mp4'\n" > out/seg/list.txt
$FF -y -f concat -safe 0 -i out/seg/list.txt -c copy out/video_only.mp4 -loglevel error

echo "== 4/4 mux audio -> $OUT"
$FF -y -i out/video_only.mp4 -i out/mix.wav \
    -c:v libx264 -preset slow -crf 21 -pix_fmt yuv420p -profile:v high -level 4.1 -g 60 \
    -c:a aac -b:a 192k -shortest -movflags +faststart "$OUT" -loglevel error
$FF -y -ss 12.4 -i "$OUT" -frames:v 1 /workspace/downloads/geoglobe_preview.png -loglevel error
echo "done: $OUT"
