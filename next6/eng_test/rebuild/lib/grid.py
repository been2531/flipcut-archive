import sys
from PIL import Image,ImageDraw
outs=[]
for n in sys.argv[2:]:
    im=Image.open(n).convert('RGB').resize((432,768)); d=ImageDraw.Draw(im)
    for i in range(1,10):
        y=int(768*i/10); d.line([(0,y),(432,y)],fill=(255,0,0)); d.text((2,y-11),f'.{i}',fill=(255,0,0))
        x=int(432*i/10); d.line([(x,0),(x,768)],fill=(0,0,255)); d.text((x+2,2),f'.{i}',fill=(0,0,255))
    outs.append(im)
c=Image.new('RGB',(432*len(outs),768)); [c.paste(o,(432*i,0)) for i,o in enumerate(outs)]; c.save(sys.argv[1])
