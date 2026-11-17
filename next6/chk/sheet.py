import sys,glob
from PIL import Image,ImageDraw,ImageFont
files=sys.argv[2:]; out=sys.argv[1]
cols=min(7,len(files)); rows=(len(files)+cols-1)//cols; tw,th=360,640
o=Image.new('RGB',(cols*tw,rows*(th+24)),(20,20,20)); d=ImageDraw.Draw(o)
for i,f in enumerate(files):
    im=Image.open(f).convert('RGB').resize((tw,th)); x=(i%cols)*tw; y=(i//cols)*(th+24)
    o.paste(im,(x,y+24)); d.text((x+6,y+4),f.split('/')[-1],fill=(255,220,80))
    d.line([(x,y+24+int(1080/1920*th)),(x+tw,y+24+int(1080/1920*th))],fill=(255,0,255))
o.save(out,quality=88)
