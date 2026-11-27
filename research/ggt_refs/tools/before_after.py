import sys,subprocess,os
from PIL import Image,ImageDraw,ImageFont
D='/workspace/research/ggt_refs'; FONT='/usr/share/fonts/truetype/sand-box/google/Archivo Black/ArchivoBlack-Regular.ttf'
def grab(f,t):
    p=f'/tmp/ba_{os.path.basename(f)}_{t:.2f}.jpg'; subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',f,'-frames:v','1','-vf','scale=270:480',p],check=True); return Image.open(p)
def dur(f): return float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f],capture_output=True,text=True).stdout)
for s in sys.argv[1:]:
    a,b=f'{D}/ours_{s}_v1.mp4',f'{D}/ours_{s}_v2.mp4'; da,db=dur(a),dur(b)
    rel=[0,0.5,1.0,2.0,3.0]; fr=[0.2,0.35,0.5,0.65,0.8,0.97]
    w,h=270,480; f=ImageFont.truetype(FONT,18); fb=ImageFont.truetype(FONT,26)
    cols=len(rel)+len(fr); im=Image.new('RGB',(120+cols*w,2*(h+28)+50),(18,18,18)); d=ImageDraw.Draw(im)
    d.text((10,10),f'{s}: before (v1, {da:.1f}s) vs after (v2, {db:.1f}s) - first 3 s at fixed times, then same fractions of length',fill='white',font=fb)
    for r,(src,dd,lab) in enumerate([(a,da,'BEFORE'),(b,db,'AFTER')]):
        y=50+r*(h+28); d.text((10,y+h/2),lab,fill=(255,224,40),font=fb)
        ts=rel+[round(dd*x,2) for x in fr]
        for c,t in enumerate(ts):
            x=120+c*w; im.paste(grab(src,min(t,dd-0.05)),(x,y+24)); d.text((x+6,y+2),f't={t:.1f}s',fill='white',font=f)
    im.save(f'{D}/before_after_{s}.jpg',quality=85); print(s,'ok')
