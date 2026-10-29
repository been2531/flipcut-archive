import sys; sys.path.insert(0,'/workspace/next6/eng_test/geo_template/thumbs'); sys.path.insert(0,'/workspace/next6/eng_test/geo_template')
from compose import *
from PIL import Image, ImageFilter, ImageDraw
im=base('bg_v14_0.png',dim=0.0,sat=1.08)
im,y=text(im,[("US TO RUSSIA",160,(255,255,255)),("3.8 KM APART",150,(255,214,40))],250)
def flag(im,f,cx,cy,w=200,rot=0):
    fl=Image.open('/workspace/next6/eng_test/geo_template/assets/archival/'+f).convert('RGBA')
    h=int(w*fl.height/fl.width); fl=fl.resize((w,h),Image.LANCZOS)
    card=Image.new('RGBA',(w+20,h+20),(255,255,255,255)); card.paste(fl,(10,10),fl)
    m=Image.new('L',card.size,0); ImageDraw.Draw(m).rounded_rectangle([0,0,card.size[0]-1,card.size[1]-1],18,fill=255); card.putalpha(m)
    card=card.rotate(rot,resample=Image.BICUBIC,expand=True)
    sh=Image.new('RGBA',card.size,(0,0,0,0)); sh.putalpha(card.split()[3].filter(ImageFilter.GaussianBlur(9)).point(lambda v:int(v*0.55)))
    out=im.convert('RGBA'); out.alpha_composite(sh,(int(cx-card.size[0]/2+4),int(cy-card.size[1]/2+10))); out.alpha_composite(card,(int(cx-card.size[0]/2),int(cy-card.size[1]/2)))
    o=out.convert('RGB'); o.info["thumb_bboxes"]=im.info.get("thumb_bboxes",[])+[{"kind":"label","text":f,"bbox":[int(cx-card.size[0]/2),int(cy-card.size[1]/2),int(cx+card.size[0]/2),int(cy+card.size[1]/2)]}]
    return o
im=flag(im,'russia_flag.png',300,1372,w=170,rot=-4)
im=flag(im,'usa_flag.png',790,1372,w=170,rot=4)
im=label(im,"Russia",(300,1482),62,tilt=-4)
im=label(im,"USA",(790,1482),62,tilt=4)
save_thumb(im,'thumb_diomede-islands.jpg','thumb_diomede-islands.png')
im.resize((540,960)).save('prev_diom_v14b.jpg',quality=90); print(im.size)
