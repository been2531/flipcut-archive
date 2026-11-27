import sys,glob,os
from PIL import Image,ImageDraw,ImageFont
d,out,cols,tw=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); i0=int(sys.argv[5]) if len(sys.argv)>5 else 0; n=int(sys.argv[6]) if len(sys.argv)>6 else 10**6
fs=sorted(glob.glob(d+'/f_*.jpg'))[i0:i0+n]; th=tw*16//9; rows=(len(fs)+cols-1)//cols
S=Image.new('RGB',(cols*tw,rows*(th+14)),(20,20,20)); D=ImageDraw.Draw(S); F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',11) if os.path.exists('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf') else None
for k,f in enumerate(fs):
    idx=int(os.path.basename(f)[2:6]); t=(idx-1)*0.5
    im=Image.open(f).resize((tw,th)); x=(k%cols)*tw; y=(k//cols)*(th+14); S.paste(im,(x,y+14)); D.text((x+2,y),f"{t:.1f}s",fill=(255,255,0),font=F)
S.save(out,quality=85)
