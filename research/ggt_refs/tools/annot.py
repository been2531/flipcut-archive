"""Mark up a 1080x1920 frame with layout measurements (safe area, subtitle line, measured boxes, notes).
usage: annot.py out.jpg in.jpg SUBY "note1|note2" [circle:cx,cy,d,label ...] [box:x0,y0,x1,y1,label ...] [hline:y,label]"""
import sys
from PIL import Image,ImageDraw,ImageFont
F='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
out,src,suby,notes=sys.argv[1:5]; im=Image.open(src).convert('RGB').resize((1080,1920)); d=ImageDraw.Draw(im)
f=ImageFont.truetype(F,26); fs=ImageFont.truetype(F,22)
d.rectangle((54,154,1026,1574),outline=(0,255,255),width=3); d.text((60,160),'safe 5-95% W / 8-82% H',font=fs,fill=(0,255,255))
y=int(float(suby)*19.2); d.line((0,y,1080,y),fill=(255,0,255),width=3); d.text((10,y-30),f'subtitle centre {suby}% H',font=fs,fill=(255,0,255))
for a in sys.argv[5:]:
    k,v=a.split(':',1); p=v.split(',')
    if k=='circle':
        cx,cy,dd=map(float,p[:3]); r=dd/2; d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=(255,60,60),width=4)
        d.text((cx-r,cy+r+6),f'{p[3]} D={dd:.0f}px={dd/10.8:.1f}%W',font=fs,fill=(255,60,60),stroke_width=2,stroke_fill=(0,0,0))
    elif k=='box':
        x0,y0,x1,y1=map(float,p[:4]); d.rectangle((x0,y0,x1,y1),outline=(255,220,0),width=4)
        d.text((x0,y0-28),f'{p[4]} {x1-x0:.0f}px={(x1-x0)/10.8:.1f}%W',font=fs,fill=(255,220,0),stroke_width=2,stroke_fill=(0,0,0))
    elif k=='gap':
        x0,y0,x1=map(float,p[:3]); d.line((x0,y0,x1,y0),fill=(0,255,0),width=5)
        d.text(((x0+x1)/2-60,y0+8),f'gap {x1-x0:.0f}px',font=fs,fill=(0,255,0),stroke_width=2,stroke_fill=(0,0,0))
pan=Image.new('RGB',(1080,40*len(notes.split('|'))+20),(20,20,24)); pd=ImageDraw.Draw(pan)
for i,n in enumerate(notes.split('|')): pd.text((20,10+40*i),n,font=f,fill=(255,255,255))
o=Image.new('RGB',(1080,1920+pan.height)); o.paste(im,(0,0)); o.paste(pan,(0,1920)); o.save(out,quality=85)
