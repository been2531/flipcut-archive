#!/usr/bin/env bash
# B1 EN "Why Korea Spent 32 Years Changing Every Plug" — build only, NOT uploaded.
# map base clips: /workspace/venv-map/bin/python shots.py [s1..s10]  (writes kinetic/public/host/ep/b1-plug/s*.mp4)
set -euo pipefail
R=/workspace/wt-pair1; K=$R/packages/kinetic; D=/workspace/next6/eng_test/b1; B=$D/build
PY=/workspace/venv-supertonic/bin/python
python3 $D/plan_b1.py
if [[ -z "${SKIP_VIDEO:-}" ]]; then
( cd $K && npx remotion render src/index.ts HostShort $B/video.mp4 --props='{"timeline":"host/ep/b1-plug/timeline.json"}' --muted --concurrency=4 --log=error )
fi
$PY $D/mix_b1.py 0 >/dev/null
I0=$(ffmpeg -hide_banner -nostats -i $B/mix.wav -af ebur128 -f null - 2>&1 | sed -n 's/^ *I: *\(-*[0-9.]*\) LUFS/\1/p' | tail -1)
G=$(python3 -c "print(round(-16.9-($I0),2))"); echo "mix I0=$I0 gain $G"
$PY $D/mix_b1.py $G
mkdir -p $R/video/refs/b1-plug
ffmpeg -v error -y -i $B/video.mp4 -i $B/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -t 37.0 $R/video/refs/b1-plug/b1-plug-tall-work.mp4
cd $R && npm run -s render -- video/projects/b1-plug/b1-plug-tall.clip.json | tee $B/render.log
OUT=$(sed -n 's/^✔ \(.*\.mp4\)$/\1/p' $B/render.log | tail -1); cp "$OUT" $D/b1_v1.mp4
ffmpeg -hide_banner -nostats -i $D/b1_v1.mp4 -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|LRA|Peak):" | tr -s ' '
echo OK_B1
