import sys,subprocess,os
from PIL import Image,ImageDraw
src=sys.argv[1]; ts=sys.argv[2].split(','); out=sys.argv[3]; w,h=360,640
sh=Image.new('RGB',(len(ts)*(w+4),h+16),'black'); d=ImageDraw.Draw(sh); tmp=f'/tmp/gs_{os.getpid()}.jpg'
for i,t in enumerate(ts):
    subprocess.run(['ffmpeg','-v','error','-y','-ss',t,'-i',src,'-frames:v','1','-vf',f'scale={w}:{h}',tmp]); im=Image.open(tmp).convert('RGB'); g=ImageDraw.Draw(im)
    for k in range(1,10):
        g.line([(k*w/10,0),(k*w/10,h)],fill=(255,255,0) if k==5 else (255,255,255),width=1); g.line([(0,k*h/10),(w,k*h/10)],fill=(255,255,0) if k==5 else (255,255,255),width=1)
    sh.paste(im,(i*(w+4),16)); d.text((i*(w+4)+3,2),t,fill='yellow')
sh.save(out,quality=88)
