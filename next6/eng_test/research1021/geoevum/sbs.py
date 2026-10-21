from PIL import Image,ImageDraw,ImageFont
import sys
G='/workspace/next6/eng_test/research1021/ggt/frames/'; E='frames/'
F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',18)
def fr(d,i,t): return (d+f'{i:04d}.jpg' if not d.endswith('.jpg') else d, t)
rows=[
 ("Hook / establishing", (E+'aYHVdPwhO8w/',5,'geoevum aYHV 0:02'),(G+'xAiHu447QUg/',3,'GGT xAi 0:01'),('ours_hi/t1.jpg',0,'ours 0:01')),
 ("Country highlighted", (E+'qVN5z6BmUtk/',27,'geoevum qVN5 0:13'),(G+'b-2lOYwi9q8/',6,'GGT b2l 0:02.5'),('ours_hi/t3.jpg',0,'ours 0:03')),
 ("Number / data beat", (E+'nwAFuSd_ZtY/',17,'geoevum nwAF 0:08'),(G+'OOlrZEXV_rk/',47,'GGT OOl 0:23'),('ours_hi/t7.jpg',0,'ours 0:07')),
 ("Props / inserts", (E+'jIDE3bW6GWI/',26,'geoevum jIDE 0:12.5'),(G+'p5DfhG_DKSk/',22,'GGT p5Df 0:10.5'),('ours_hi/t12.jpg',0,'ours 0:12')),
 ("History / mode", (E+'7tiHbIVm5l4/',29,'geoevum 7tiH 0:14'),(G+'mB1U5W8nwTg/',39,'GGT mB1U 0:19'),('ours_hi/t16.jpg',0,'ours 0:16')),
 ("UI / closing", (E+'KrNMB71BYLA/',41,'geoevum KrNM 0:20'),(G+'kBR3Wi-fmns/',13,'GGT kBR3 0:06'),('ours_hi/t27.jpg',0,'ours 0:27')),
]
CW,CH=360,640; LW=150
rows=[r for r in rows if len(sys.argv)<2 or True]
out=Image.new('RGB',(LW+3*CW+40,len(rows)*(CH+34)+40),(18,18,22)); d=ImageDraw.Draw(out)
for j,h in enumerate(['geoevum','GeoGlobeTales','FlipCut korea-shelters (now)']): d.text((LW+j*(CW+10)+8,8),h,font=F,fill=(255,220,80))
for r,(name,*cells) in enumerate(rows):
    y=40+r*(CH+34); d.text((6,y+CH//2),name.replace(' / ','\n'),font=F,fill='white')
    for j,(p,i,lab) in enumerate(cells):
        path=p if p.endswith('.jpg') else p+f'{i:04d}.jpg'
        im=Image.open(path).convert('RGB'); im.thumbnail((CW,CH),Image.LANCZOS)
        x=LW+j*(CW+10); out.paste(im,(x+(CW-im.width)//2,y+(CH-im.height)//2)); d.text((x+4,y+CH+6),lab,font=F,fill=(200,200,200))
out.save('sidebyside.jpg',quality=88); print(out.size)
