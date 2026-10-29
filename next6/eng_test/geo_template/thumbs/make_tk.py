from compose import *
im=base('tkf_0.png',focus=(470,800,260),dim=0.35,sat=1.06)
im=glow_mask(im,lambda a:(a[...,2]>170)&(a[...,1]>170)&(a[...,0]<150),blur=14,gain=0.5,col=(120,230,255))
im,y=text(im,[("WHAT'S UNDER",165,(255,255,255)),("THIS FIELD?",190,(255,214,40))],105)
im=label(im,"near Tokyo",(720,1260),92,target=(462,925),tilt=-4,bend=-0.3)
im.save('thumb_tokyo-gcans.png'); im.save('thumb_tokyo-gcans.jpg',quality=92); im.resize((540,960)).save('prev_tk3.jpg',quality=90)
