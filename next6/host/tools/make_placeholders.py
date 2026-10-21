#!/usr/bin/env python3
"""Generate placeholder host art + manifests for the Remotion HostShort composition.

Writes into packages/kinetic/public/host/ (default) :
  poses/P01..P30.png   RGBA cut-out style placeholders (tight canvas, like cutout.py output)
  bgs/B01..B10.jpg     1080x1920 9:16 placeholder plates
  anchors.json         per-pose anchors, normalised 0..1 to the pose image
  bgs.json             per-bg file, tint, floorY, hostX, focusY
  manifest.json        id -> file, label, placeholder flag
Real art: drop host/poses/cut/Pxx.png and host/bgs/Bxx.jpg (same names) and run sync_host_assets.sh;
placeholders are never written over a file that is marked placeholder:false in manifest.json.
"""
import json, math, os, sys, argparse
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="/workspace/wt-pair1/packages/kinetic/public/host")
ap.add_argument("--force", action="store_true", help="overwrite even real art (never use after real art lands)")
a = ap.parse_args()
OUT = a.out
FONT = "/workspace/wt-pair1/video/channel/letterbox-layout/fonts/BlackHanSans-Regular.ttf"
os.makedirs(f"{OUT}/poses", exist_ok=True); os.makedirs(f"{OUT}/bgs", exist_ok=True)
mf_path = f"{OUT}/manifest.json"
old = json.load(open(mf_path)) if os.path.exists(mf_path) else {"poses": {}, "bgs": {}}

POSES = {
 "P01":"기본 서기","P02":"깜짝 놀람","P03":"오른쪽 위 가리키기","P04":"왼쪽 가리키기","P05":"아래 가리키기",
 "P06":"X자","P07":"O자","P08":"엄지척","P09":"생각 중","P10":"경고판",
 "P11":"소품판 내밀기","P12":"두 손바닥 위로","P13":"facepalm","P14":"달리기","P15":"잠자기",
 "P16":"걱정","P17":"떨기","P18":"크게 웃기","P19":"손가락 1","P20":"손가락 2",
 "P21":"손가락 3","P22":"쉿","P23":"돋보기","P24":"듣기","P25":"안도",
 "P26":"화남","P27":"앉아서 설명","P28":"뒤돌아 놀람","P29":"손 흔들기","P30":"경례"}
# arm end points relative to disc centre, in units of D (x right = viewer right, y down). (viewerLeftHand, viewerRightHand)
ARMS = {
 "P01":((-0.62,0.35),(0.62,0.35)),"P02":((-0.30,0.05),(0.30,0.05)),"P03":((-0.62,0.35),(0.70,-0.45)),
 "P04":((-0.85,-0.05),(0.62,0.35)),"P05":((-0.25,0.70),(0.25,0.70)),"P06":((0.25,0.15),(-0.25,0.15)),
 "P07":((-0.25,-0.75),(0.25,-0.75)),"P08":((-0.62,0.35),(0.70,-0.10)),"P09":((-0.62,0.35),(0.10,0.30)),
 "P10":((-0.35,0.10),(0.35,0.10)),"P11":((-0.62,0.35),(0.80,0.05)),"P12":((-0.40,0.25),(0.40,0.25)),
 "P13":((-0.62,0.35),(0.0,-0.18)),"P14":((-0.70,-0.10),(0.70,0.40)),"P15":((-0.55,0.45),(0.55,0.45)),
 "P16":((-0.08,0.42),(0.08,0.42)),"P17":((-0.35,0.40),(0.35,0.40)),"P18":((-0.90,-0.30),(0.90,-0.30)),
 "P19":((-0.62,0.35),(0.70,-0.35)),"P20":((-0.62,0.35),(0.70,-0.35)),"P21":((-0.62,0.35),(0.70,-0.35)),
 "P22":((-0.62,0.35),(0.0,0.12)),"P23":((-0.62,0.35),(0.20,-0.10)),"P24":((-0.62,0.35),(0.68,-0.05)),
 "P25":((-0.62,0.35),(0.10,-0.35)),"P26":((-0.58,0.50),(0.58,0.50)),"P27":((-0.50,0.55),(0.50,0.55)),
 "P28":((-0.62,0.35),(0.62,0.35)),"P29":((-0.62,0.35),(0.75,-0.55)),"P30":((-0.62,0.35),(0.38,-0.32))}
MOUTH = {"P02":"O","P17":"O","P28":"O","P18":"big","P05":"big","P29":"big","P13":"flat","P06":"flat","P26":"flat","P22":"flat"}

BODY=(0xF4,0xF5,0xF7,255); SHADE=(0xC9,0xCE,0xD6,255); RING=(0xA9,0xB0,0xBA,255); LED=(0xFF,0x3B,0x30,255)
NAVY=(0x1E,0x2A,0x44,255); WHITE=(255,255,255,255); SOLE=(0xD9,0xDD,0xE3,255)

def pose_png(pid):
    D=480; W,H=1100,900; cx,cy=W/2,300; S=2  # draw 2x then downsample
    im=Image.new("RGBA",(W*S,H*S),(0,0,0,0)); d=ImageDraw.Draw(im)
    s=lambda v: v*S
    r=D/2
    # legs + sneakers
    for k,lx in ((0,-0.18),(1,0.18)):
        x=cx+lx*D; d.line([s(x),s(cy+r-10),s(x),s(cy+r+0.45*D)],fill=NAVY,width=s(18))
        sy=cy+r+0.45*D; d.rounded_rectangle([s(x-52),s(sy-8),s(x+52),s(sy+0.15*D)],radius=s(30),fill=WHITE,outline=SHADE,width=s(3))
        d.rectangle([s(x-52),s(sy+0.15*D-14),s(x+52),s(sy+0.15*D)],fill=SOLE)
        for j in range(3): d.line([s(x-18),s(sy+8+j*12),s(x+18),s(sy+8+j*12)],fill=LED,width=s(5))
    # arms
    hands={}
    for side,(ex,ey) in zip(("L","R"),ARMS[pid]):
        sx=cx+(-r if side=="L" else r)+(6 if side=="L" else -6); hx,hy=cx+ex*D,cy+ey*D
        mx,my=(sx+hx)/2,(sy_:= (cy+hy)/2)+25
        d.line([s(sx),s(cy),s(mx),s(my),s(hx),s(hy)],fill=NAVY,width=s(16),joint="curve")
        hands[side]=(hx,hy)
    # disc
    d.ellipse([s(cx-r+8),s(cy-r+14),s(cx+r+8),s(cy+r+14)],fill=SHADE)
    d.ellipse([s(cx-r),s(cy-r),s(cx+r),s(cy+r)],fill=BODY)
    d.ellipse([s(cx-r+22),s(cy-r+22),s(cx+r-22),s(cy+r-22)],outline=RING,width=s(6))
    d.ellipse([s(cx-26),s(cy-r-30),s(cx+26),s(cy-r+16)],fill=LED)
    # eyes (0.2D each, gap 0.08D) in upper third
    er=0.1*D; ey=cy-0.20*D; eyes=[]
    for ex in (cx-0.14*D,cx+0.14*D):
        d.ellipse([s(ex-er),s(ey-er),s(ex+er),s(ey+er)],fill=WHITE,outline=(0x3B,0x3F,0x47,255),width=s(3))
        d.ellipse([s(ex-er*0.45),s(ey-er*0.35),s(ex+er*0.45),s(ey+er*0.55)],fill=(0x1A,0x1A,0x1A,255))
        d.ellipse([s(ex-er*0.25),s(ey-er*0.25),s(ex-er*0.02),s(ey-er*0.02)],fill=WHITE)
        d.rounded_rectangle([s(ex-er*0.8),s(ey-er*1.75),s(ex+er*0.8),s(ey-er*1.35)],radius=s(8),fill=(0x3B,0x3F,0x47,255))
        eyes.append([(ex-er)/W,(ey-er)/H,2*er/W,2*er/H])
    # mouth
    mw=0.26*D; my=cy+0.10*D; kind=MOUTH.get(pid,"smile")
    if kind=="O": d.ellipse([s(cx-mw*0.22),s(my-mw*0.1),s(cx+mw*0.22),s(my+mw*0.34)],fill=(0x3A,0x1F,0x25,255))
    elif kind=="flat": d.line([s(cx-mw*0.35),s(my+10),s(cx+mw*0.35),s(my+10)],fill=(0x3A,0x1F,0x25,255),width=s(8))
    else:
        h=mw*(0.55 if kind=="big" else 0.4)
        d.chord([s(cx-mw/2),s(my-h),s(cx+mw/2),s(my+h)],0,180,fill=(0x3A,0x1F,0x25,255))
        d.chord([s(cx-mw*0.25),s(my+h*0.35),s(cx+mw*0.25),s(my+h*0.95)],0,180,fill=(0xE8,0x60,0x6A,255))
    # gloves (drawn last so they sit over the disc on crossed poses)
    for side,(hx,hy) in hands.items():
        g=0.11*D; d.ellipse([s(hx-g),s(hy-g),s(hx+g),s(hy+g)],fill=WHITE,outline=SHADE,width=s(4))
    # placeholder id on the lower disc
    f=ImageFont.truetype(FONT,s(40)); d.text((s(cx),s(cy+0.33*D)),pid,font=f,fill=(0xA9,0xB0,0xBA,255),anchor="mm")
    im=im.resize((W,H),Image.Resampling.LANCZOS)
    foot=(cx/W,(cy+r+0.45*D+0.15*D)/H)
    hand=hands["R"]  # viewer-right glove holds props
    rot={"P11":0,"P12":0}.get(pid,-10)
    anch={"eyes":eyes,"lidColor":"#F4F5F7","mouth":{"cx":cx/W,"cy":(my+mw*0.1)/H,"w":mw/W},
          "foot":list(foot),"hand":{"x":hand[0]/W,"y":hand[1]/H,"rot":rot},
          "bodyColor":"#F4F5F7","heightFrac":0.55}
    if pid=="P12": anch["hand"]={"x":0.5,"y":(cy+0.12*D)/H,"rot":0}
    return im,anch

BGS = {
 "B01":("부엌",(52,36,28),(255,160,70),(0.18,0.20),"#FFE2C4"),
 "B02":("침실",(16,22,48),(255,170,90),(0.80,0.30),"#C9D6FF"),
 "B03":("욕실",(70,86,98),(255,210,150),(0.50,0.15),"#E3F1FF"),
 "B04":("거실",(30,26,40),(255,165,80),(0.15,0.35),"#FFD9B8"),
 "B05":("겨울 거리",(22,34,70),(255,170,80),(0.25,0.25),"#B9CCFF"),
 "B06":("자동차 안",(10,14,28),(90,150,255),(0.50,0.55),"#9DB8FF"),
 "B07":("사무실",(26,34,52),(255,200,120),(0.80,0.40),"#D2DEFF"),
 "B08":("편의점",(40,60,70),(220,245,255),(0.50,0.20),"#E8FBFF"),
 "B09":("병원 로비",(70,78,86),(255,255,245),(0.50,0.15),"#F2F6FF"),
 "B10":("밤의 방",(14,14,30),(255,150,60),(0.18,0.45),"#FFCFA8")}

def bg_jpg(bid):
    name,base,lamp,(lx,ly),tint=BGS[bid]; W,H=1080,1920
    im=Image.new("RGB",(W,H),base); d=ImageDraw.Draw(im)
    for y in range(H):  # vertical gradient, darker top
        k=y/H; c=tuple(int(base[i]*(0.55+0.7*k)) for i in range(3)); d.line([(0,y),(W,y)],fill=c)
    # floor plane from 62%
    fy=int(H*0.62); d.polygon([(0,H),(W,H),(W*0.82,fy),(W*0.18,fy)],fill=tuple(min(255,int(c*1.25)) for c in base))
    d.line([(W*0.18,fy),(W*0.82,fy)],fill=tuple(min(255,int(c*1.6)) for c in base),width=4)
    # window (blue rim) + lamp glow
    d.rectangle([W*0.62,H*0.18,W*0.92,H*0.46],fill=(40,70,140)); d.rectangle([W*0.62,H*0.18,W*0.92,H*0.46],outline=(90,120,190),width=10)
    glow=Image.new("RGB",(W,H),(0,0,0)); g=ImageDraw.Draw(glow)
    g.ellipse([W*lx-260,H*ly-260,W*lx+260,H*ly+260],fill=lamp); glow=glow.filter(ImageFilter.GaussianBlur(120))
    im=Image.blend(im,Image.composite(glow,im,Image.new("L",(W,H),0)),0); im=Image.fromarray(__import__("numpy").clip(__import__("numpy").asarray(im).astype(int)+__import__("numpy").asarray(glow).astype(int)//2,0,255).astype("uint8"))
    d=ImageDraw.Draw(im); d.ellipse([W*lx-40,H*ly-40,W*lx+40,H*ly+40],fill=lamp)
    f=ImageFont.truetype(FONT,64); d.text((60,H*0.30),f"{bid} {name} (placeholder)",font=f,fill=(255,255,255),stroke_width=3,stroke_fill=(0,0,0))
    return im,{"file":f"bgs/{bid}.jpg","label":name,"tint":tint,"tintAlpha":0.18,"brightness":1.0,
               "floorY":0.88,"hostX":0.5,"focusY":0.62,"rim":"#6FA8FF"}

anchors={}; bgs={}; mf={"poses":{},"bgs":{},"note":"placeholder:true files are generated; real art replaces by same filename"}
BEAR = old.get("character") == "bancheonggom" and not a.force
if BEAR:  # 반창곰 library installed (build_bear_library.py): never touch poses/anchors/roles, only fill missing bg plates
    anchors=json.load(open(f"{OUT}/anchors.json")); mf={k:v for k,v in old.items() if k!="bgs"}; mf["bgs"]={}
for pid in ([] if BEAR else POSES):
    real = old.get("poses",{}).get(pid,{}).get("placeholder") is False
    path=f"{OUT}/poses/{pid}.png"
    if real and not a.force:
        anchors[pid]=json.load(open(f"{OUT}/anchors.json"))[pid]; mf["poses"][pid]=old["poses"][pid]; continue
    im,an=pose_png(pid); im.save(path); anchors[pid]=an
    mf["poses"][pid]={"file":f"poses/{pid}.png","label":POSES[pid],"placeholder":True}
for bid in BGS:
    real = old.get("bgs",{}).get(bid,{}).get("placeholder") is False
    if real and not a.force:
        bgs[bid]=json.load(open(f"{OUT}/bgs.json"))[bid]; mf["bgs"][bid]=old["bgs"][bid]; continue
    im,meta=bg_jpg(bid); im.save(f"{OUT}/bgs/{bid}.jpg",quality=90); bgs[bid]=meta
    mf["bgs"][bid]={"file":meta["file"],"label":meta["label"],"placeholder":True}
json.dump(anchors,open(f"{OUT}/anchors.json","w"),ensure_ascii=False,indent=1)
json.dump(bgs,open(f"{OUT}/bgs.json","w"),ensure_ascii=False,indent=1)
json.dump(mf,open(mf_path,"w"),ensure_ascii=False,indent=1)
print("poses",len(mf["poses"]),"bgs",len(mf["bgs"]),"->",OUT)
