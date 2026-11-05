#!/usr/bin/env bash
set -euo pipefail
SEL=/workspace/next6/eng_test/ggt_template/assets/models3d/raw/_selected
OUT=/workspace/next6/eng_test/ggt_template/assets/models3d/props
SCRIPT=/workspace/next6/eng_test/ggt_template/assets/models3d/scripts/render_prop.py
BL=/home/box/opt/blender/blender
LOG=/tmp/m3d_render.log
mkdir -p "$OUT"
: > "$LOG"

# Motion props get extra yaws
motion_re='(ship|boat|car_|train|pp_airplane|pp_jet|pp_aeroplane|pp_helicopter|pp_tank|pp_warship|pp_battleship|pp_submarine|pp_cargo|pp_truck|nasa_shuttle|nasa_helicopter|nasa_rocket|spacecraft|weapon)'

jobs=0
MAXJOBS=2
fail=0
ok=0
skip=0

render_one() {
  local f="$1"
  local base=$(basename "$f")
  local name="${base%.*}"
  # skip if main png exists and non-empty
  if [[ -s "$OUT/${name}.png" ]]; then
    echo "SKIP $name" | tee -a "$LOG"
    return 0
  fi
  local yaws="0"
  if echo "$name" | rg -qi "$motion_re"; then
    yaws="0,45,90"
  fi
  echo "RENDER $name yaws=$yaws" | tee -a "$LOG"
  if nice -n 15 "$BL" -b -P "$SCRIPT" -- --input "$f" --out "$OUT/$name" --size 512 --yaws "$yaws" --samples 20 >>"$LOG" 2>&1; then
    echo "OK $name" | tee -a "$LOG"
  else
    echo "FAIL $name" | tee -a "$LOG"
    return 1
  fi
}

export -f render_one
export SEL OUT SCRIPT BL LOG motion_re

# Sequential-ish with 2 parallel via xargs
ls "$SEL"/*.{glb,obj,fbx} 2>/dev/null | sort | while read -r f; do
  while [ "$(jobs -rp | wc -l)" -ge "$MAXJOBS" ]; do
    sleep 0.5
  done
  (
    if render_one "$f"; then
      echo OK >> /tmp/m3d_ok.count
    else
      echo FAIL >> /tmp/m3d_fail.count
    fi
  ) &
done
wait
echo "DONE ok=$(wc -l </tmp/m3d_ok.count 2>/dev/null || echo 0) fail=$(wc -l </tmp/m3d_fail.count 2>/dev/null || echo 0)"
ls "$OUT"/*.png 2>/dev/null | wc -l
