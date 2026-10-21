#!/usr/bin/env bash
# [TEST] 반창곰 ep v3 (STORYBOARD_v3) — NOT for upload. Reuses the v2 Supertonic M1 voice (9 lines, same timings).
# Mix: BGM -20 dB rel. + 2 dB duck, synthesized SFX per shot, signature end-card jingle, fixed gain (no limiter) auto-set to -17 LUFS.
set -euo pipefail
R=/workspace/wt-pair1; K=$R/packages/kinetic; D=/workspace/next6/host/test/bear_ep_v3; T=/workspace/next6/host/test; MT=/workspace/next6/improve/multitap-heater
VOICE=/workspace/next6/host/test/bear_demo_v2/voice.wav
python3 $D/plan_v3.py
if [[ -z "${SKIP_VIDEO:-}" ]]; then
( cd $K && npx remotion render src/index.ts HostShort $D/video.mp4 --props='{"timeline":"host/ep/multitap/timeline.json"}' --muted --concurrency=4 --log=error )
fi
mix() { /workspace/venv-supertonic/bin/python $D/mix_v3.py $MT $VOICE $D "$1"; }
mix 0 >/dev/null
I0=$(ffmpeg -hide_banner -nostats -i $D/mix.wav -af ebur128 -f null - 2>&1 | sed -n 's/^ *I: *\(-*[0-9.]*\) LUFS/\1/p' | tail -1)
G=$(python3 -c "print(round(-16.9-($I0),2))")  # +0.1: AAC/render lands ~0.1 LU below the float mix; echo "mix I0=$I0 → gain $G dB"
mix $G
ffmpeg -v error -y -i $D/video.mp4 -i $D/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -t 21 $R/video/refs/bear-ep-v3/bear-ep-v3-tall-work.mp4
cd $R && npm run -s render -- video/projects/bear-ep-v3/bear-ep-v3-tall.clip.json | tee $D/render.log
OUT=$(sed -n 's/^✔ \(.*\.mp4\)$/\1/p' $D/render.log | tail -1); cp "$OUT" $T/bear_ep_v3.mp4
ffmpeg -hide_banner -nostats -i $T/bear_ep_v3.mp4 -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|LRA|Peak):" | tr -s ' '
echo OK_BEAR_EP_V3
