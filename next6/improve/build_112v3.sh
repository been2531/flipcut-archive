#!/usr/bin/env bash
# app-112 v3 improvement preview: re-cut v2 segments (/workspace/next6/app112/f*.mp4) to 20s, twist frame first.
set -euo pipefail
R=/workspace/wt-pair1; A=/workspace/next6/app112; O=/workspace/next6/improve/v3; mkdir -p $O
SEG=(1 2 3 4 5 6 7 8 9 11); LEN=(2.4 1.8 2.0 2.0 2.2 2.0 2.0 1.8 1.8 2.0)
: > $O/concat.txt
for i in "${!SEG[@]}"; do
  ffmpeg -v error -y -i $A/f${SEG[$i]}.mp4 -vf "tpad=stop_mode=clone:stop_duration=1,trim=duration=${LEN[$i]},setpts=PTS-STARTPTS" -r 30 -c:v libx264 -crf 16 -pix_fmt yuv420p -an $O/s$i.mp4
  echo "file '$O/s$i.mp4'" >> $O/concat.txt
done
ffmpeg -v error -y -f concat -safe 0 -i $O/concat.txt -c copy $O/video.mp4
/workspace/venv-supertonic/bin/python $R/video/channel/voice/supertonic_cues.py $R/video/projects/app-112/app-112-v3.subs.json \
  $R/video/refs/app-112/bed.m4a $O/mix.wav --dur 20.0 --bed-volume 0.55 --voice-gain 6 --end-cta 2.0 --voice M1
ffmpeg -v error -y -i $O/video.mp4 -i $O/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -t 20 $R/video/refs/app-112/app-112-v3-work.mp4
echo OK
