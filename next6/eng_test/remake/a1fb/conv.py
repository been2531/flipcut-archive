"""A1 v3 (1080x1200 letterbox) -> full-bleed 1080x1920 timeline. Grok plates are crops of G1_a at y-offset OFF (in 1080x1920 space)."""
import json, copy, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
K="/workspace/wt-pair1/packages/kinetic/public/"; A="host/ep/a1-wall/"; OH=1200; NH=1920; W=1080
G1=Image.open("/workspace/next6/eng_test/a1/grok/G1_a.jpg").convert("RGB").resize((W,NH),Image.LANCZOS)
g=np.asarray(G1.convert("L"),dtype=np.float32); a=np.asarray(Image.open(K+A+"wall_blank.jpg").convert("L"),dtype=np.float32)
OFF=min((np.abs(g[o:o+OH:4,::4]-a[::4,::4]).mean(),o) for o in range(300,360))[1]; print("OFF",OFF)
def fb_art(name):
    p=Image.open(K+A+name).convert("RGB"); im=G1.copy(); im.paste(p,(0,OFF)); out=name.rsplit(".",1)[0]+"_fb.jpg"; im.save(K+A+out,quality=93); return A+out
GO=236
def fb_gfx(name,top=(18,28,58),bot=(40,30,52)):
    OFF=GO
    p=Image.open(K+A+name).convert("RGB")
    t=np.asarray(p)[:6].reshape(-1,3).mean(0); b=np.asarray(p)[-6:].reshape(-1,3).mean(0)
    im=Image.new("RGB",(W,NH)); d=ImageDraw.Draw(im)
    for y in range(NH):
        if y<OFF: c=t
        elif y>=OFF+OH: c=b
        else: c=t
        d.line([(0,y),(W,y)],fill=tuple(int(v) for v in c))
    m=Image.new("L",p.size,255); md=ImageDraw.Draw(m); f=60
    for y in range(f): md.line([(0,y),(W,y)],fill=int(255*y/f)); md.line([(0,OH-1-y),(W,OH-1-y)],fill=int(255*y/f))
    im.paste(p,(0,OFF),m); out=name.rsplit(".",1)[0]+"_fb.jpg"; im.save(K+A+out,quality=93); return A+out
# English-only sign
PB="/usr/share/fonts/truetype/sand-box/google/Poppins/Poppins-Black.ttf"; PBo="/usr/share/fonts/truetype/sand-box/google/Poppins/Poppins-Bold.ttf"
s=Image.open(K+A+"sign.png").convert("RGBA"); sw,sh=s.size; S=3
im=Image.new("RGBA",(sw*S,sh*S),(0,0,0,0)); d=ImageDraw.Draw(im)
d.rounded_rectangle([0,0,sw*S-1,sh*S-1],radius=40*S,fill=(255,255,255,255)); d.rounded_rectangle([14*S,14*S,sw*S-14*S,sh*S-14*S],radius=30*S,fill=(10,140,70,255))
d.text((sw*S/2,sh*S*0.36),"ESCAPE",font=ImageFont.truetype(PB,int(92*S)),fill="white",anchor="mm")
d.text((sw*S/2,sh*S*0.62),"WALL",font=ImageFont.truetype(PB,int(92*S)),fill="white",anchor="mm")
d.text((sw*S/2,sh*S*0.84),"break in an emergency",font=ImageFont.truetype(PBo,int(32*S)),fill=(200,255,215),anchor="mm")
im.resize((sw,sh),Image.LANCZOS).save(K+A+"sign_en.png")
FB={}
for n in ["wall_blank.jpg","wall_crack.jpg"]: FB[A+n]=fb_art(n)
for n in ["xsection.png","lawcard.png","floorplan.png"]: FB[A+n]=fb_gfx(n)
OA=W/OH; NA=W/NH
def cam(z,fx,fy,ih_full):  # returns (left,top,iw,ih) for width-fit image of height ih_full at frame (W,FH)
    pass
def to_img(sx,sy,p):   # old screen -> image fraction (old image is 1080x1200 == frame), via 'from'
    z=p["from"]["z"]; fx,fy=p["from"]["x"],p["from"]["y"]; iw,ih=W*z,OH*z
    left=min(max(W/2-fx*iw,W-iw),0); top=min(max(OH/2-fy*ih,OH-ih),0)
    return (sx*W-left)/iw, (sy*OH-top)/ih
def to_scr(ix,iy,p):   # new image fraction -> new screen, via mapped 'from'
    z=p["from"]["z"]; fx,fy=p["from"]["x"],p["from"]["y"]; iw,ih=W*z,NH*z
    left=min(max(W/2-fx*iw,W-iw),0); top=min(max(NH/2-fy*ih,NH-ih),0)
    return (left+ix*iw)/W, (top+iy*ih)/NH
my=lambda y,o=None:((OFF if o is None else o)+y*OH)/NH
def mp(x,y,old_p,new_p,o=None):
    ix,iy=to_img(x,y,old_p); return to_scr(ix,my(iy,o),new_p)
t=json.load(open(K+A+"timeline_v3.json")); t["height"]=NH; t["envelope"]=t["envelope"]
for c in t["cues"]:
    p=c.get("plate"); np_=None; o=GO if (p and p["src"].endswith(".png")) else None
    if p:
        np_=copy.deepcopy(p); np_["src"]=FB[p["src"]]; np_["aspect"]=NA
        for k in ("from","to"):
            if k in np_: np_[k]["y"]=round(my(np_[k]["y"],o),4)
    ref_old=p or {"from":{"z":1,"x":0.5,"y":0.5}}; ref_new=np_ or {"from":{"z":1,"x":0.5,"y":0.5}}
    for w in c.get("widgets",[]) or []:
        if "x" in w and "y" in w: w["x"],w["y"]=[round(v,4) for v in mp(w["x"],w["y"],ref_old,ref_new,o)]
        if "pts" in w: w["pts"]=[[round(v,4) for v in mp(x,y,ref_old,ref_new,o)] for x,y in w["pts"]]
        if "keys" in w:
            for k in w["keys"]: k["x"],k["y"]=[round(v,4) for v in mp(k["x"],k["y"],ref_old,ref_new,o)]
        if w.get("src")==A+"sign.png": w["src"]=A+"sign_en.png"
    for e in c.get("emotes",[]) or []:
        if "x" in e and "y" in e: e["x"],e["y"]=[round(v,4) for v in mp(e["x"],e["y"],ref_old,ref_new,o)]
    if p: c["plate"]=np_
    if c.get("endCard"):
        c.update(hostX=0.74,floorY=0.80,hostH=0.30); c["endCard"].update(countTop=0.15,floorShadowY=0.80)
        c["beats"]=[dict(b,hostH=0.29 if b.get("hostH",0.6)<0.6 else 0.30) for b in c.get("beats",[])]
    elif not c.get("noHost"):
        c["hostH"]=round(c["hostH"]*OH/NH,4); c["floorY"]=round(my(c["floorY"]),4)
        for b in c.get("beats",[]) or []:
            if "hostH" in b: b["hostH"]=round(b["hostH"]*OH/NH,4)
            if "floorY" in b: b["floorY"]=round(my(b["floorY"]),4)
json.dump(t,open(K+A+"timeline_fb.json","w"),ensure_ascii=False,indent=1); print("ok",t["durationInFrames"])
