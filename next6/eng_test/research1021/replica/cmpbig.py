import sys,subprocess
from PIL import Image,ImageDraw
import os; TMP=f'/tmp/cb_{os.getpid()}.jpg'
ours=sys.argv[1]; ts=sys.argv[2].split(','); out=sys.argv[3]
cw,ch=270,480; sh=Image.new('RGB',(len(ts)*(cw*2+6),ch+16),'black'); d=ImageDraw.Draw(sh)
for i,t in enumerate(ts):
    for j,src in enumerate(['orig.mp4',ours]):
        subprocess.run(['ffmpeg','-v','error','-y','-ss',t,'-i',src,'-frames:v','1',TMP]); im=Image.open(TMP).convert('RGB').resize((cw,ch))
        sh.paste(im,(i*(cw*2+6)+j*cw,16))
    d.text((i*(cw*2+6)+3,2),t,fill='yellow')
sh.save(out,quality=85)
