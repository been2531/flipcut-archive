from compose import *
im=base('kod_0.png',sat=1.05)
im=glow_mask(im,lambda a:(a[...,0]>200)&(a[...,1]>170)&(a[...,2]<120),blur=9,gain=0.55,col=(255,214,60))
im,y=text(im,[("17,000",250,(255,214,40)),("SHELTERS",175,(255,255,255))],110)
im=label(im,"South Korea",(785,1470),84,target=(790,1235),tilt=-4,bend=-0.35)
im.save('thumb_korea-shelters.png'); im.save('thumb_korea-shelters.jpg',quality=92); im.resize((540,960)).save('prev_ko2.jpg',quality=90)
