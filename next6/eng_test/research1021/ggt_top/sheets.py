import subprocess,os
from PIL import Image,ImageDraw
ids=open('top.txt').read().split()
for id in ids:
    os.makedirs(f'{id}/f',exist_ok=True)
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',f'{id}/ref.mp4','-vf','fps=2',f'{id}/f/f_%03d.jpg'])
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',f'{id}/ref.mp4','-vf',"fps=2,scale=160:-1,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='%{eif\\:t\\:d}':x=3:y=3:fontsize=16:fontcolor=yellow:box=1:boxcolor=black@0.7,tile=15x12",'-frames:v','1',f'{id}/contact_0p5s.jpg'])
    # 1s sheet, 10 cols, w=150
    fs=sorted(os.listdir(f'{id}/f'))[::2]
    w=150;h=267;cols=12;rows=(len(fs)+cols-1)//cols
    S=Image.new('RGB',(cols*w,rows*h))
    for k,f in enumerate(fs):
        im=Image.open(f'{id}/f/{f}').resize((w,h));ImageDraw.Draw(im).text((3,3),str(k),fill='yellow');S.paste(im,((k%cols)*w,(k//cols)*h))
    S.save(f'{id}/sheet_1s.jpg',quality=85)
print('ok')
