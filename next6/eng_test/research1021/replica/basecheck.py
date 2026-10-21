import sys,json,math,skia,numpy as np
sys.path.insert(0,'/workspace/next6/eng_test/geo_template')
import gt; M=gt.M
from PIL import Image
M.set_layers([("world4",0,0,0),("atl5",0,0,0),("europe6",1500,2500,0),("sam6",1500,2500,0),("guy8",4000,7000,0)])
V={r['t']:r for r in json.load(open('fit/views.json'))}
ts=[float(x) for x in sys.argv[1].split(',')]; out=sys.argv[2]
tiles=[]
for t in ts:
    r=V[t]; view=(r['cx'],r['cy'],r['s'])
    sf=skia.Surface(1080,1920); cv=sf.getCanvas(); gt.BASE.draw(cv,view,'sat' if not r['parch'] else 'parch')
    a=sf.makeImageSnapshot().toarray()[...,:3][...,::-1] if False else sf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)[...,:3]
    ours=Image.fromarray(a).resize((360,640)); o=Image.open(f'orig_frames/f_{int(t*4)+1:04d}.jpg').convert('RGB')
    bl=Image.blend(o,ours,0.5)
    row=Image.new('RGB',(1080,640)); row.paste(o,(0,0)); row.paste(ours,(360,0)); row.paste(bl,(720,0)); tiles.append(row)
sh=Image.new('RGB',(1080*min(2,len(tiles)),640*math.ceil(len(tiles)/2)))
for i,tl in enumerate(tiles): sh.paste(tl,((i%2)*1080,(i//2)*640))
sh.save(out,quality=85)
