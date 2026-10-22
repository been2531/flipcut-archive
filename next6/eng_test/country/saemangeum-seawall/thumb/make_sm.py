import sys; sys.path.insert(0,'/workspace/next6/eng_test/geo_template/thumbs')
from compose import *
im=base('sm_1.png',focus=(540,960,420),dim=0.25,sat=1.12)
a0=np.asarray(Image.open('sm_1.png').convert('RGB')).astype(np.float32)
m=Image.fromarray(((a0.min(2)>240)*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7))
core=np.asarray(m).astype(np.float32)/255; glow=np.asarray(m.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(16))).astype(np.float32)/255
a=np.asarray(im).astype(np.float32); Y=np.array([255,214,60.]); a=a*(1-0.75*glow[...,None])+Y*0.75*glow[...,None]; a=a*(1-core[...,None])+np.array([255,236,150.])*core[...,None]
im=Image.fromarray(np.clip(a,0,255).astype(np.uint8))
im,y=text(im,[("33 KM WALL",210,(255,214,40)),("ACROSS THE SEA",150,(255,255,255))],120)
im=label(im,"Saemangeum",(300,1420),82,target=(395,1130),tilt=-4,bend=0.3)
im.save('thumb_saemangeum-seawall.png'); im.save('thumb_saemangeum-seawall.jpg',quality=92); im.resize((540,960)).save('prev_sm.jpg',quality=90)
