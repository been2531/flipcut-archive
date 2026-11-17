cd /workspace/xshorts
for n in 3 4 7 8 11 14 15; do
  timeout 900 /workspace/venv-supertonic/bin/python build.py $n || { echo "FAIL $n"; continue; }
  f=out/ep$(printf %02d $n).mp4
  d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 $f)
  r=$(ffmpeg -i $f -af ebur128=peak=true -f null - 2>&1 | grep -E "I:|Peak:" | tail -2 | tr -s ' ' | tr '\n' ' ')
  echo "BUILT $n $d $r"
done
echo ALLDONE
