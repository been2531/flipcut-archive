import sys,subprocess
from PIL import Image,ImageDraw,ImageFont
# usage: sheet.py out.jpg src(video.mp4|stills) t1 t2 ...
out,src=sys.argv[1],sys.argv[2]; ts=[float(x) for x in sys.argv[3:]]
ims=[]
if src.endswith('.mp4'):
    for t in ts:
        p=f'/tmp/akf_{t:.2f}.jpg'; subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',src,'-frames:v','1','-q:v','2',p],check=True); ims.append(Image.open(p))
else:
    sys.path.insert(0,'.'); import scenes as SC; SC.load_layers(); ims=[SC.frame2(t) for t in ts]
cols=6; w,h=360,640; rows=(len(ims)+cols-1)//cols; S=Image.new('RGB',(cols*w,rows*(h+30)),(20,20,20)); d=ImageDraw.Draw(S)
for i,(t,im) in enumerate(zip(ts,ims)):
    x,y=(i%cols)*w,(i//cols)*(h+30); S.paste(im.resize((w,h),Image.LANCZOS),(x,y+30)); d.text((x+8,y+6),f't={t:.2f}s',fill='white',font=ImageFont.truetype('/usr/share/fonts/truetype/sand-box/google/Archivo Black/ArchivoBlack-Regular.ttf',20))
S.save(out,quality=88)
