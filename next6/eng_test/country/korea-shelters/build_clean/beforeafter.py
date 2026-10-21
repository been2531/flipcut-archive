"""before/after sheet per beat: geoevum | GGT | before (p3) | after (clean). Times are anchored to line starts in each timeline."""
import json,subprocess,io
from PIL import Image,ImageDraw,ImageFont
R='/workspace/next6/eng_test/research1021/'; G=R+'ggt/frames/'; E=R+'geoevum/frames/'
EP='/workspace/next6/eng_test/country/korea-shelters/'
TB=json.load(open(EP+'build_gt/timeline.json'))['lines']; TA=json.load(open(EP+'build_clean/timeline.json'))['lines']
F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',20)
def grab(v,t):
    b=subprocess.run(['ffmpeg','-v','error','-ss',f'{t:.2f}','-i',v,'-frames:v','1','-f','image2pipe','-vcodec','png','-'],capture_output=True).stdout
    return Image.open(io.BytesIO(b)).convert('RGB')
rows=[("Hook",'L01',1.6,(E+'aYHVdPwhO8w/',5),(G+'xAiHu447QUg/',3)),
 ("Country",'L02',1.0,(E+'qVN5z6BmUtk/',27),(G+'b-2lOYwi9q8/',6)),
 ("Number",'L03',1.4,(E+'nwAFuSd_ZtY/',17),(G+'OOlrZEXV_rk/',47)),
 ("Not bunkers",'L04',0.9,(E+'jIDE3bW6GWI/',26),(G+'p5DfhG_DKSk/',22)),
 ("Categories",'L05',1.0,(E+'jIDE3bW6GWI/',26),(G+'p5DfhG_DKSk/',22)),
 ("Then (history)",'L07',1.8,(E+'7tiHbIVm5l4/',29),(G+'mB1U5W8nwTg/',39)),
 ("Now: 2023",'L08',1.2,(E+'qkXUZwTqSPE/',17),(G+'mB1U5W8nwTg/',39)),
 ("Apps",'L09',1.5,(E+'KrNMB71BYLA/',41),(G+'kBR3Wi-fmns/',13)),
 ("Search / found",'L11',1.0,(E+'KrNMB71BYLA/',41),(G+'kBR3Wi-fmns/',13)),
 ("Outro",'L12',1.6,(E+'qVN5z6BmUtk/',27),(G+'b-2lOYwi9q8/',6)),
 ("Twist (dim-hold)",'L13',0.35,(E+'aYHVdPwhO8w/',12),(G+'xAiHu447QUg/',3))]
CW,CH=300,533; LW=170
out=Image.new('RGB',(LW+4*(CW+8)+10,40+len(rows)*(CH+30)),(18,18,22)); d=ImageDraw.Draw(out)
for j,h in enumerate(['geoevum','GeoGlobeTales','BEFORE (p3)','AFTER (clean v1)']): d.text((LW+j*(CW+8)+6,10),h,font=F,fill=(255,220,80))
for r,(name,ln,off,e,g) in enumerate(rows):
    y=40+r*(CH+30); d.text((8,y+CH//2),name,font=F,fill='white')
    tb=TB[ln][0]+off; ta=TA[ln][0]+off
    cells=[(Image.open(e[0]+f'{e[1]:04d}.jpg'),e[0].split('/')[-2][:4]+f' {e[1]/2:.1f}s'),(Image.open(g[0]+f'{g[1]:04d}.jpg'),g[0].split('/')[-2][:4]+f' {g[1]/2:.1f}s'),
           (grab(EP+'korea-shelters_p3_before_clean.mp4',tb),f'p3 {tb:.1f}s'),(grab(EP+'korea-shelters.mp4',ta),f'clean {ta:.1f}s')]
    for j,(im,lab) in enumerate(cells):
        im=im.convert('RGB'); im.thumbnail((CW,CH),Image.LANCZOS); x=LW+j*(CW+8)
        out.paste(im,(x+(CW-im.width)//2,y+(CH-im.height)//2)); d.text((x+4,y+CH+4),lab,font=F,fill=(200,200,200))
out.save(EP+'build_clean/before_after_beats.jpg',quality=86); print(out.size)
