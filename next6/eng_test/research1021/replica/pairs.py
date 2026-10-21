"""pairs.py ts out.jpg [prefix]  -> original|ours pairs (stills cmp/s_<t>.jpg), 5 pairs per row"""
import sys,subprocess,math
from PIL import Image,ImageDraw
ts=sys.argv[1].split(','); out=sys.argv[2]; pre=sys.argv[3] if len(sys.argv)>3 else 'cmp/s_'
cw,ch=216,384; per=5
sh=Image.new('RGB',(cw*2*per+ (per-1)*8,ch*math.ceil(len(ts)/per)),'black'); d=ImageDraw.Draw(sh)
for i,t in enumerate(ts):
    subprocess.run(['ffmpeg','-v','error','-y','-ss',t,'-i','orig.mp4','-frames:v','1','/tmp/po.jpg'])
    o=Image.open('/tmp/po.jpg').convert('RGB').resize((cw,ch)); u=Image.open(f'{pre}{t}.jpg').convert('RGB').resize((cw,ch))
    x=(i%per)*(cw*2+8); y=(i//per)*ch; sh.paste(o,(x,y)); sh.paste(u,(x+cw,y)); d.rectangle([x,y,x+46,y+16],fill='black'); d.text((x+3,y+2),t,fill='yellow')
sh.save(out,quality=86)
