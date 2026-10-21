from PIL import Image,ImageDraw,ImageFont
import subprocess,io
F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',16)
def grab(i,t):
    b=subprocess.run(['ffmpeg','-v','error','-ss',str(t),'-i',f'{i}.mp4','-frames:v','1','-f','image2pipe','-vcodec','png','-'],capture_output=True).stdout
    return Image.open(io.BytesIO(b)).convert('RGB')
def strip(name,items):
    cells=[]
    for i,t in items:
        im=grab(i,t); im=im.resize((int(im.width*480/im.height),480),Image.LANCZOS)
        c=Image.new('RGB',(384,510),(15,15,18)); c.paste(im,((384-im.width)//2,0)); ImageDraw.Draw(c).text((6,486),f'{i[:4]} @{t}s',font=F,fill=(255,220,80)); cells.append(c)
    o=Image.new('RGB',(384*len(cells),510)); [o.paste(c,(k*384,0)) for k,c in enumerate(cells)]; o.save(f'fx_{name}.jpg',quality=88)
S={
'seed_fill':[('aYHVdPwhO8w',1.2),('aYHVdPwhO8w',1.5),('aYHVdPwhO8w',1.8),('aYHVdPwhO8w',2.3)],
'emblem_fill':[('7tiHbIVm5l4',7.5),('6FSlhH5m7EQ',8.6),('qkXUZwTqSPE',9.5),('aYHVdPwhO8w',22.5)],
'ghost_peak':[('qVN5z6BmUtk',0.9),('qVN5z6BmUtk',1.6),('qVN5z6BmUtk',2.4),('qVN5z6BmUtk',6.6)],
'dim_hold':[('aYHVdPwhO8w',5.4),('aYHVdPwhO8w',5.9),('aYHVdPwhO8w',6.6),('7tiHbIVm5l4',6.6)],
'breakaway':[('aYHVdPwhO8w',11.6),('aYHVdPwhO8w',12.4),('aYHVdPwhO8w',13.3),('aYHVdPwhO8w',14.6)],
'emblem_slam':[('7tiHbIVm5l4',20.1),('7tiHbIVm5l4',20.5),('7tiHbIVm5l4',20.9),('7tiHbIVm5l4',22.2)],
'title_slot':[('aYHVdPwhO8w',2.6),('nwAFuSd_ZtY',8.3),('qVN5z6BmUtk',13.6),('qkXUZwTqSPE',16.5)],
'word_build_title':[('qkXUZwTqSPE',1.2),('qkXUZwTqSPE',3.2),('qkXUZwTqSPE',5.2),('4afWzex5TrI',2.4)],
'sticker_cards':[('jIDE3bW6GWI',1.3),('jIDE3bW6GWI',12.6),('4afWzex5TrI',7.2),('4afWzex5TrI',12.3)],
'defocus_dive':[('4afWzex5TrI',4.7),('4afWzex5TrI',5.2),('4afWzex5TrI',5.7),('4afWzex5TrI',10.2)],
'year_ticker':[('qkXUZwTqSPE',6.5),('qkXUZwTqSPE',8.5),('qkXUZwTqSPE',16.2),('qkXUZwTqSPE',19.5)],
}
for k,v in S.items(): strip(k,v); print(k)
