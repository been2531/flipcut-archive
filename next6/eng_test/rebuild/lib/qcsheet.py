import sys
from PIL import Image,ImageDraw,ImageFont
d,slug=sys.argv[1],sys.argv[2]
a=Image.open("/workspace/next6/eng_test/remake/a1fb/a1_loop_contact.jpg"); b=Image.open(f"{d}/{slug}_contact.jpg")
w=max(a.width,b.width); a=a.resize((w,int(a.height*w/a.width))); b=b.resize((w,int(b.height*w/b.width)))
c=Image.new("RGB",(w,a.height+b.height+80),"white"); dr=ImageDraw.Draw(c); f=ImageFont.truetype("/usr/share/fonts/truetype/sand-box/google/Poppins/Poppins-Bold.ttf",30)
dr.text((10,2),"A1 loop (reference)",fill="black",font=f); c.paste(a,(0,40)); dr.text((10,a.height+42),f"{slug} (new)",fill="black",font=f); c.paste(b,(0,a.height+80)); c.save(f"{d}/qc_vs_a1.jpg",quality=85)
