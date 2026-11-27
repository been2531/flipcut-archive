import sys, json, time
sys.path.insert(0,'.')
import bible3b_video as V
from PIL import Image, ImageDraw
ts=[float(x) for x in sys.argv[1:]]
out=sys.argv[0].replace('preview.py','prev_%d.png'%int(time.time()*1000))
ims=[]
for t in ts:
    img,d=V.frame(t)
    ims.append((t,img.resize((405,720),Image.LANCZOS),d))
COLS=min(4,len(ims))
rows=(len(ims)+COLS-1)//COLS
sheet=Image.new("RGB",(COLS*415+10, rows*(720+28)+10),(12,15,20))
dr=ImageDraw.Draw(sheet)
for i,(t,im,d) in enumerate(ims):
    x=10+(i%COLS)*415; y=10+(i//COLS)*(720+28)
    sheet.paste(im,(x,y))
    dr.text((x+2,y+722), f"{t:.2f}s {d['tag']} bad={len(d['bad'])}", fill=(240,200,140))
sheet.save(out)
print(out, [ (round(t,2), d['tag'], len(d['bad'])) for t,im,d in ims])
