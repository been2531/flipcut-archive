import sys; sys.path.insert(0,'/workspace/next6/eng_test/geo_template/thumbs')
from compose import *
im=base('hero.png',focus=(470,960,520),dim=0.3,sat=1.1)
im,y=text(im,[("AIRPORT",210,(255,214,40)),("AT SEA",190,(255,255,255))],110)
im=label(im,"Kansai Airport",(300,1330),66,target=(400,1010),tilt=-4,bend=0.3)
im=im.convert('RGB'); im.save('thumb_kansai-airport.jpg',quality=92); im.resize((540,960)).save('prev_kix.jpg',quality=90); print(im.size)
