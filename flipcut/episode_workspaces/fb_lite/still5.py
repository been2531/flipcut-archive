import sys, json
from pathlib import Path
sys.path.insert(0,"/workspace/work/fb_lite")
import render15 as R
from PIL import Image
bd=R.Board()
out=Path("/workspace/work/fb_lite/stills5"); out.mkdir(exist_ok=True)
ts=[float(x) for x in sys.argv[1:]] or [0.0,0.2,0.45,0.75,1.1,1.5,1.7,2.2,2.6,3.0,3.4,4.4]
for lt in ts:
    fr,boxes=bd.frame(10.45+lt)
    fr.save(out/f"t{lt:04.2f}.png")
    w,p=R._worst(boxes)
    print(lt, "boxes",len(boxes), "worst",w,p)
