"""viewtry.py out.jpg t:lon:lat:s:style ...  -> orig | ours | blend per candidate"""
import sys,math,skia,numpy as np
sys.path.insert(0,'/workspace/next6/eng_test/geo_template')
import gt,ggt_kit as K; M=gt.M
from PIL import Image,ImageDraw
M.set_grade("ggt"); M.set_layers([("world4",0,0,0),("atl5",0,0,0.02),("europe6",1300,2100,0.04),("sam6",1300,2100,0.04),("guy8",3800,6500,0.04)])
out=sys.argv[1]; C=[a.split(':') for a in sys.argv[2:]]
tiles=[]
for t,lon,lat,s,st in C:
    t=float(t); view=M.mview(float(lon),float(lat),float(s))
    sf=skia.Surface(1080,1920); cv=sf.getCanvas(); gt.BASE.draw(cv,view,st)
    ours=Image.fromarray(sf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)[...,:3]).resize((270,480))
    o=Image.open(f'orig_frames/f_{int(round(t*4))+1:04d}.jpg').convert('RGB').resize((270,480))
    row=Image.new('RGB',(810,480)); row.paste(o,(0,0)); row.paste(ours,(270,0)); row.paste(Image.blend(o,ours,0.5),(540,0))
    ImageDraw.Draw(row).text((275,4),f'{t} {lon} {lat} {s}',fill='yellow'); tiles.append(row)
n=len(tiles); cols=2 if n>1 else 1
sh=Image.new('RGB',(810*cols,480*math.ceil(n/cols)))
for i,tl in enumerate(tiles): sh.paste(tl,((i%cols)*810,(i//cols)*480))
sh.save(out,quality=85)
