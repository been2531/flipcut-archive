import sys,subprocess
from PIL import Image,ImageDraw,ImageFont
F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',22)
def grab(vid,t,out):
    p=f'/tmp/gm_{abs(hash((vid,t)))}.png'; subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',vid,'-frames:v','1',p],check=True)
    im=Image.open(p).convert('RGB').resize((1080,1920)); d=ImageDraw.Draw(im,'RGBA')
    for i in range(1,20):
        x=i*54; d.line([(x,0),(x,1920)],fill=(0,255,255,90 if i%2 else 160),width=1 if i%2 else 2)
        if i%2==0: d.text((x+2,4),f'{i*5}',fill=(0,255,255,255),font=F)
    for j in range(1,20):
        y=j*96; d.line([(0,y),(1080,y)],fill=(255,0,255,90 if j%2 else 160),width=1 if j%2 else 2)
        if j%2==0: d.text((4,y+2),f'{j*5}',fill=(255,0,255,255),font=F)
    d.text((8,1880),f'{vid.split("/")[-1][:14]} t={t}s  grid: x 5% W(54px) / y 5% H(96px)',fill=(255,255,0,255),font=F)
    im.save(out,quality=88); return im
if __name__=='__main__':
    vid=sys.argv[1]; ts=[float(x) for x in sys.argv[2:]]
    ims=[grab(vid,t,f"/workspace/research/ggt_refs/layout/mark/{vid.split('/')[-1][:-4]}_{t:05.1f}.jpg") for t in ts]
