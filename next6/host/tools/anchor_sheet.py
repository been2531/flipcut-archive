#!/workspace/venv-rembg/bin/python
"""Draw anchors.json over the pose cut-outs on a 10% grid -> QC sheet. usage: anchor_sheet.py CUT_DIR anchors.json OUT.jpg"""
import json,sys,math
from PIL import Image,ImageDraw
cut,af,out=sys.argv[1:4]; an=json.load(open(af)); T=[]
for n,v in an.items():
    im=Image.open(f"{cut}/{n}.png"); W,H=im.size; bg=Image.new("RGBA",im.size,(8,14,34,255)); bg.alpha_composite(im); d=ImageDraw.Draw(bg)
    for k in range(1,10):
        d.line([(W*k/10,0),(W*k/10,H)],fill=(60,70,100),width=1); d.line([(0,H*k/10),(W,H*k/10)],fill=(60,70,100),width=1)
    h=v["head"]; x,y=h["x"]*W,h["y"]*H; t=math.radians(h["rot"]); L=h["w"]*W
    d.line([(x,y),(x+math.sin(t)*L,y-math.cos(t)*L)],fill=(255,0,0),width=6); d.ellipse([x-10,y-10,x+10,y+10],fill=(255,0,0))
    d.line([(x-math.cos(t)*L/2,y-math.sin(t)*L/2),(x+math.cos(t)*L/2,y+math.sin(t)*L/2)],fill=(255,120,0),width=4)
    f=v["face"]; d.rectangle([f[0]*W,f[1]*H,(f[0]+f[2])*W,(f[1]+f[3])*H],outline=(0,255,255),width=4)
    fx,fy=v["foot"]; d.ellipse([fx*W-12,fy*H-12,fx*W+12,fy*H+12],outline=(255,255,0),width=5)
    hd=v["hand"]; d.ellipse([hd["x"]*W-16,hd["y"]*H-16,hd["x"]*W+16,hd["y"]*H+16],outline=(255,0,255),width=6)
    d.text((10,10),f"{n} rot{h['rot']} hf{v['heightFrac']}",fill=(255,255,0)); bg=bg.convert("RGB"); bg.thumbnail((400,480)); T.append(bg)
S=Image.new("RGB",(400*6,480*2),(0,0,0))
for k,t in enumerate(T): S.paste(t,((k%6)*400,(k//6)*480))
S.save(out,quality=88)
