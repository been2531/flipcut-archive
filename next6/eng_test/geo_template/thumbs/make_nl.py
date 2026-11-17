from compose import *
im=base('nlf_0.png',focus=(620,980,330),dim=0.22)
im,y=text(im,[("2 GIANT",200,(255,214,40)),("SEA DOORS",185,(255,255,255))],150)
im=label(im,"Netherlands",(380,1400),96,target=(430,1075),tilt=-4,bend=0.35)
im.save('thumb_netherlands-maeslant.png'); im.resize((540,960)).save('prev_nl3.jpg',quality=90)
im.save('thumb_netherlands-maeslant.jpg',quality=92)
