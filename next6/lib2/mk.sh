set -e
PY=/workspace/venv-supertonic/bin/python; C=/workspace/wt-pair1/video/channel/voice/supertonic_cues.py; PV=/workspace/next6/preview
declare -A F=([missing]=2-missing-persons.mp3 [bluescreen]=4-blue-screen.mp3 [fact]=6-fact-or-friction.mp3 [keys]=5-keys-to-unravel.mp3)
declare -A S=([missing]=133.86 [bluescreen]=31.46 [fact]=135.74 [keys]=122.07)
declare -A V=([missing]=0.42 [bluescreen]=0.5 [fact]=0.5 [keys]=0.45)
for t in missing bluescreen fact keys; do
  ffmpeg -v error -y -ss ${S[$t]} -t 24 -i ${F[$t]} -af "loudnorm=I=-16:TP=-2,afade=t=in:d=0.15,afade=t=out:st=21.6:d=2.4" -ar 48000 -c:a aac -b:a 192k mix/bed-$t.m4a
  $PY $C /workspace/next6/app112/subs.json mix/bed-$t.m4a mix/$t-112.wav --dur 24 --bed-volume ${V[$t]} --voice-gain 6 --end-cta 2.0 --voice M1 &
  $PY $C /workspace/next6/talk/subs2.json mix/bed-$t.m4a mix/$t-egg.wav --dur 24 --bed-volume ${V[$t]} --voice-gain 5.5 --end-cta 2.0 --voice M4 --speed 1.12 &
  wait
  for v in 112:app-112-new2 egg:egg-shell-talk2; do k=${v%%:*}; src=${v#*:}
    ffmpeg -v error -y -i $PV/$src.mp4 -i mix/$t-$k.wav -map 0:v -map 1:a -c:v copy -af "loudnorm=I=-14.5:TP=-1.5:LRA=11,aresample=48000" -c:a aac -b:a 192k -t 24 $PV/bgm2-$t-$k.mp4
  done; echo done $t
done
