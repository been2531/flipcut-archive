import sys
from pathlib import Path
sys.path.insert(0,"/workspace/work/fb_lite")
import render15 as R
from PIL import Image
bd=R.Board()
out=Path("/workspace/work/fb_lite/prev15"); out.mkdir(exist_ok=True)
for i in range(15):
    t=i+0.5
    fr,boxes=bd.frame(t)
    fr.save(out/f"f{i:02d}.png")
    w,p=R._worst(boxes)
    cut,lt=bd.cut_at(t)
    print("%.1fs cut%d"%(t,cut["i"]+1),"boxes",len(boxes),"worst",w,p)
ims=[Image.open(out/f"f{i:02d}.png").resize((270,480)) for i in range(15)]
sheet=Image.new("RGB",(270*5,480*3),(0,0,0))
for i,im in enumerate(ims): sheet.paste(im,((i%5)*270,(i//5)*480))
sheet.save(out/"sheet.png"); print(sheet.size)
