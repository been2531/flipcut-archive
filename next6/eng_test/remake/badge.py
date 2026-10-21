import sys; from PIL import Image,ImageDraw,ImageFont
n=int(sys.argv[1]); out=sys.argv[2]; S=2
W,H=300*S,96*S; im=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
d.rounded_rectangle([4,8,W-4,H-2],radius=H//2,fill=(0,0,0,70))
d.rounded_rectangle([0,0,W-8,H-10],radius=(H-10)//2,fill=(255,255,255,255),outline=(232,50,60,255),width=5*S)
b=Image.open("/workspace/wt-pair1/packages/kinetic/public/host/overlay/bandaid.png").convert("RGBA"); bw=150*S; b=b.resize((bw,round(bw*b.height/b.width)))
im.alpha_composite(b,(20*S,(H-10-b.height)//2))
import glob; fp=(glob.glob("/usr/share/fonts/truetype/sand-box/google/Poppins/Poppins-ExtraBold.ttf")+glob.glob("/usr/share/fonts/**/Poppins-Bold.ttf",recursive=True))[0]
f=ImageFont.truetype(fp,54*S); d.text((W-8-62*S,(H-10)//2),f"× {n}",font=f,fill=(232,50,60,255),anchor="mm")
im.save(out); print(out,W/S/1080)
