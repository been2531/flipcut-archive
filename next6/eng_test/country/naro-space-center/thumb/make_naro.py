import sys; sys.path.insert(0,'/workspace/next6/eng_test/geo_template/thumbs')
from compose import *
im=base('hero.png',focus=(560,900,520),dim=0.3,sat=1.1)
im,y=text(im,[("ONE ISLAND",200,(255,214,40)),("TO SPACE",170,(255,255,255))],110)
im=label(im,"Naro Space Center",(330,1230),66,target=(492,705),tilt=-4,bend=-0.3)
im=im.convert('RGB'); im.save('thumb_naro-space-center.jpg',quality=92); im.resize((540,960)).save('prev_naro.jpg',quality=90); print(im.size)
