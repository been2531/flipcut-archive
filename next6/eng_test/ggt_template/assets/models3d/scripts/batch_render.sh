#!/usr/bin/env bash
set -euo pipefail
SEL=/workspace/next6/eng_test/ggt_template/assets/models3d/raw/_selected
OUT=/workspace/next6/eng_test/ggt_template/assets/models3d/props
SCRIPT=/workspace/next6/eng_test/ggt_template/assets/models3d/scripts/render_prop.py
BL=/home/box/opt/blender/blender
LOG=/tmp/m3d_render.log
FORCE=${FORCE:-0}
ONLY=${ONLY:-}
mkdir -p "$OUT"
: > "$LOG"
: > /tmp/m3d_ok.count
: > /tmp/m3d_fail.count

motion_re='(ship|boat|car_|train|pp_airplane|pp_jet|pp_aeroplane|pp_helicopter|pp_tank|pp_warship|pp_battleship|pp_submarine|pp_cargo|pp_truck|nasa_shuttle|nasa_helicopter|nasa_rocket|spacecraft|weapon)'

MAXJOBS=${MAXJOBS:-2}

render_one() {
  local f="$1"
  local base=$(basename "$f")
  local name="${base%.*}"
  if [[ -n "$ONLY" ]] && ! echo "$name" | rg -q "$ONLY"; then
    return 0
  fi
  if [[ "$FORCE" != "1" && -s "$OUT/${name}.png" ]]; then
    echo "SKIP $name" | tee -a "$LOG"
    return 0
  fi
  local yaws="0"
  if echo "$name" | rg -qi "$motion_re"; then
    yaws="0,45,90"
  fi
  echo "RENDER $name yaws=$yaws color=keep" | tee -a "$LOG"
  if nice -n 15 "$BL" -b -P "$SCRIPT" -- --input "$f" --out "$OUT/$name" --size 512 --yaws "$yaws" --color keep --samples 18 >>"$LOG" 2>&1; then
    echo "OK $name" | tee -a "$LOG"
    echo OK >> /tmp/m3d_ok.count
  else
    echo "FAIL $name" | tee -a "$LOG"
    echo FAIL >> /tmp/m3d_fail.count
    return 1
  fi
}

export -f render_one
export SEL OUT SCRIPT BL LOG motion_re FORCE ONLY MAXJOBS

# Priority first if PRIORITY_FIRST=1
PRI='pp_money_bag|pp_bags|pp_scroll|pp_chest|pp_gold_pan|pp_gold_ingots|pp_fence|pp_wheat|pp_crate|pp_cannon|weapon_cannon|pp_oil_rig|pp_castle|pp_pyramid|car_taxi|ship_large|ship_medium|ship_cargo|pp_cargo|pp_warship|boat_'

list_models() {
  ls "$SEL"/*.{glb,obj,fbx} 2>/dev/null | sort
}

if [[ "${PRIORITY_FIRST:-0}" == "1" ]]; then
  list_models | rg -i "$PRI" || true
  list_models | rg -iv "$PRI" || true
else
  list_models
fi | while read -r f; do
  [[ -z "$f" ]] && continue
  while [ "$(jobs -rp | wc -l)" -ge "$MAXJOBS" ]; do
    sleep 0.4
  done
  ( render_one "$f" || true ) &
done
wait
echo "DONE ok=$(wc -l </tmp/m3d_ok.count 2>/dev/null || echo 0) fail=$(wc -l </tmp/m3d_fail.count 2>/dev/null || echo 0)"
ls "$OUT"/*.png 2>/dev/null | wc -l
