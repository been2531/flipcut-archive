#!/bin/sh
# usage: stills.sh ep.py outdir t1,t2,...   -> outdir/m.jpg montage (rows of 6)
cd "$(dirname "$1")" && /workspace/venv-map/bin/python "$1" still "$3" "$2/s_%.jpg" 2>&1 | grep -v Fontconfig
/workspace/venv-map/bin/python - "$2" "$3" <<'PY'
import sys; from PIL import Image, ImageDraw
d,ts=sys.argv[1],sys.argv[2].split(","); ims=[Image.open(f"{d}/s_{t}.jpg").resize((300,533)) for t in ts]
cols=6; rows=(len(ims)+cols-1)//cols; m=Image.new("RGB",(300*cols,533*rows))
for i,(im,t) in enumerate(zip(ims,ts)): ImageDraw.Draw(im).text((6,6),t,fill=(255,0,0)); m.paste(im,((i%cols)*300,(i//cols)*533))
m.save(f"{d}/m.jpg",quality=88)
PY
