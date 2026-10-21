"""montage.py outdir t1,t2,... [cols] -> outdir/m.jpg"""
import sys; from PIL import Image, ImageDraw
d,ts=sys.argv[1],sys.argv[2].split(","); cols=int(sys.argv[3]) if len(sys.argv)>3 else 6
ims=[Image.open(f"{d}/s_{t}.jpg").resize((300,533)) for t in ts]; rows=(len(ims)+cols-1)//cols
m=Image.new("RGB",(300*cols,533*rows))
for i,(im,t) in enumerate(zip(ims,ts)): ImageDraw.Draw(im).text((6,6),t,fill=(255,0,0)); m.paste(im,((i%cols)*300,(i//cols)*533))
import time; o=f"{d}/m_{int(time.time())}.jpg"; m.save(o,quality=88); print(o)
