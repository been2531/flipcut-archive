#!/usr/bin/env bash
# A1 EN "In Korea, This Wall Is Made To Be Kicked" — build only, NOT uploaded.
set -euo pipefail
R=/workspace/wt-pair1; K=$R/packages/kinetic; D=/workspace/next6/eng_test/a1; B=$D/v3
PY=/workspace/venv-supertonic/bin/python
python3 $D/v3/plan_v3.py
if [[ -z "${SKIP_VIDEO:-}" ]]; then
( cd $K && npx remotion render src/index.ts HostShort $B/video.mp4 --props='{"timeline":"host/ep/a1-wall/timeline_v3.json"}' --muted --concurrency=4 --log=error )
fi
$PY $D/v3/mix_v3.py 0 >/dev/null
I0=$(ffmpeg -hide_banner -nostats -i $B/mix.wav -af ebur128 -f null - 2>&1 | sed -n 's/^ *I: *\(-*[0-9.]*\) LUFS/\1/p' | tail -1)
G=$(python3 -c "print(round(-16.9-($I0),2))"); echo "mix I0=$I0 gain $G"
$PY $D/v3/mix_v3.py $G
mkdir -p $R/video/refs/a1-wall
ffmpeg -v error -y -i $B/video.mp4 -i $B/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -t 29.95 $R/video/refs/a1-wall/a1-wall-v3-tall-work.mp4
cd $R && npm run -s render -- video/projects/a1-wall-v3/a1-wall-v3-tall.clip.json | tee $B/render.log
OUT=$(sed -n 's/^✔ \(.*\.mp4\)$/\1/p' $B/render.log | tail -1); cp "$OUT" $D/a1_v3.mp4
ffmpeg -hide_banner -nostats -i $D/a1_v3.mp4 -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|LRA|Peak):" | tr -s ' '
echo OK_A1_V3
