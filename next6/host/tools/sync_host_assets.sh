#!/usr/bin/env bash
# Copy real host art over the placeholders (same filenames) and mark them real in manifest.json.
#   poses: /workspace/next6/host/poses/cut/Pxx.png  (RGBA, from cutout.py)
#   bgs:   /workspace/next6/host/bgs/Bxx.jpg        (9:16, no text)
# Anchors for real poses must be set in public/host/anchors.json (anchor_pick.py, planned) — placeholder anchors
# are a rough start only (eye boxes drive blinks; foot drives placement; hand drives the hand prop).
set -euo pipefail
PUB=/workspace/wt-pair1/packages/kinetic/public/host; LIB=/workspace/next6/host
python3 - "$PUB" "$LIB" <<'PY'
import json,os,shutil,sys
PUB,LIB=sys.argv[1:3];m=json.load(open(f"{PUB}/manifest.json"));n=0
for kind,src,ext in (("poses","poses/cut",".png"),("bgs","bgs",".jpg")):
    for k in m[kind]:
        f=f"{LIB}/{src}/{k}{ext}"
        if os.path.exists(f):
            shutil.copy2(f,f"{PUB}/{kind}/{k}{ext}");m[kind][k]["placeholder"]=False;n+=1
json.dump(m,open(f"{PUB}/manifest.json","w"),ensure_ascii=False,indent=1)
print("real files synced:",n,"| still placeholder:",sum(v.get("placeholder",True) for kd in ("poses","bgs") for v in m[kd].values()))
PY
