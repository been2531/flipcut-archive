#!/usr/bin/env bash
# Re-download CC0/CC-BY source packs into raw/ (not committed). Then run batch_render.sh.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
RAW="$ROOT/raw"
mkdir -p "$RAW"/{kenney,nasa,poly_pizza} /tmp/m3d_dl
cd /tmp/m3d_dl

echo "== Kenney CC0 via OpenGameArt =="
declare -A K=(
  [watercraft]="https://opengameart.org/sites/default/files/kenney_watercraft_kit_0.zip"
  [car]="https://opengameart.org/sites/default/files/kenney_car-kit_3.1.zip"
  [suburban]="https://opengameart.org/sites/default/files/kenney_city-kit-suburban_2.0.zip"
  [commercial]="https://opengameart.org/sites/default/files/kenney_city-kit-commercial_2.1.zip"
  [nature]="https://opengameart.org/sites/default/files/Nature%20Kit%20%282.1%29.zip"
  [train]="https://opengameart.org/sites/default/files/kenney_train-kit_0.zip"
  [pirate]="https://opengameart.org/sites/default/files/kenney_pirate-kit_2.1.zip"
  [tower]="https://opengameart.org/sites/default/files/kenney_tower-defense-kit_1.zip"
  [castle]="https://opengameart.org/sites/default/files/kenney_castle-kit.zip"
  [modular]="https://opengameart.org/sites/default/files/kenney_modular-buildings.zip"
  [space]="https://opengameart.org/sites/default/files/space-kit-1.0.zip"
  [characters]="https://opengameart.org/sites/default/files/kenney_animated-characters-2.zip"
)
for name in "${!K[@]}"; do
  echo "GET $name"
  curl -L --fail -o "$name.zip" "${K[$name]}"
  mkdir -p "$RAW/kenney/$name"
  unzip -qo "$name.zip" -d "$RAW/kenney/$name"
  rm -f "$name.zip"
done

echo "== NASA 3D Resources (public domain) =="
BASE="https://raw.githubusercontent.com/nasa/NASA-3D-Resources/master/3D%20Models"
curl -L --fail -o "$RAW/nasa/rocket_ares1.glb" "$BASE/Ares%201%20(A)/Ares%201%20(A).glb"
curl -L --fail -o "$RAW/nasa/shuttle.glb" "$BASE/Space%20Shuttle%20(A)/Space%20Shuttle%20(A).glb"
curl -L --fail -o "$RAW/nasa/astronaut.glb" "$BASE/Astronaut/Astronaut.glb"
curl -L --fail -o "$RAW/nasa/helicopter_ingenuity.glb" "$BASE/Ingenuity%20Mars%20Helicopter/Ingenuity%20Mars%20Helicopter.glb"
curl -L --fail -o "$RAW/nasa/satellite_acrim.glb" "$BASE/Active%20Cavity%20Irradiance%20Monitor%20Satellite%20(AcrimSAT)%20(A)/Active%20Cavity%20Irradiance%20Monitor%20Satellite%20(AcrimSAT)%20(A).glb"
curl -L --fail -o "$RAW/nasa/dish_70m.glb" "$BASE/70-meter%20Dish/70%20meter%20dish.glb"
curl -L --fail -o "$RAW/nasa/apollo_lm.glb" "$BASE/Apollo%20Lunar%20Module/Apollo%20Lunar%20Module.glb"
curl -L --fail -o "$RAW/nasa/atlas_rocket.glb" "$BASE/Atlas%206%20(Friendship%207)/Atlas%206%20(Friendship%207).glb"
curl -L --fail -o "$RAW/nasa/srb.glb" "$BASE/Space%20Shuttle%20Parts/Solid%20Rocket%20Booster.glb"
curl -L --fail -o "$RAW/nasa/external_tank.glb" "$BASE/Space%20Shuttle%20Parts/External%20tank.glb"

echo "== Poly Pizza (CC0 / CC-BY) — see raw/poly_pizza/META.json from prior run =="
echo "Use META.json ResourceIDs: https://static.poly.pizza/<ResourceID>.glb"
if [[ -f "$RAW/poly_pizza/META.json" ]]; then
  python3 - <<'PY'
import json,urllib.request,os
meta=json.load(open(os.environ['RAW']+'/poly_pizza/META.json'))
ua={'User-Agent':'Mozilla/5.0'}
for m in meta:
  out=os.environ['RAW']+f"/poly_pizza/{m['name']}.glb"
  if os.path.exists(out): continue
  url=f"https://static.poly.pizza/{m['rid']}.glb"
  print('GET', m['name'])
  req=urllib.request.Request(url, headers=ua)
  open(out,'wb').write(urllib.request.urlopen(req, timeout=60).read())
PY
fi
echo "DONE. Next: select models into raw/_selected then bash scripts/batch_render.sh"
