import sys; sys.path.insert(0,"/workspace/lean_main/next6/eng_test/remake")
from lib import Ep, W, H
L={"N1":"This bear just fell asleep next to a [[fire risk]].",
   "N2":"A heater, in a power strip, plugged into [[another power strip]].",
   "N3":"Korea counted [[two thousand three hundred ninety]] fires from electric heating gear in five years.",
   "N4":"[[Forty-two percent]] of them hit in December and January.",
   "N5":"Plugging things in like an octopus can [[overheat]].",
   "N6":"The top cause was [[carelessness]], like leaving it on and walking away.",
   "N7":"So switch it [[off]] when you leave, and when you're done."}
e=Ep("e4-bear",L,"","")
if sys.argv[1]=="tts": e.tts(); sys.exit()
w=e.words()
for k,v in w.items(): print(k,v["aligned"],v["heard"])
KPUB="/workspace/wt-pair1/packages/kinetic/public/"
N1=e.asset(KPUB+"host/ep/multitap/N1.jpg","N1.jpg"); N2="host/ep/multitap/N2.png"; PAW="host/ep/multitap/paw.png"
AR=N1["aspect"]
def mp(ix,iy,z,fx,fy):
    cw=W if W/H>AR else H*AR; ch=cw/AR; iw,ih=cw*z,ch*z
    left=min(max(W/2-fx*iw,W-iw),0); top=min(max(H/2-fy*ih,H-ih),0)
    return round((left+ix*iw)/W,4), round((top+iy*ih)/H,4)
T,Tw=e.T,e.Tw
BH=dict(keepHost=True,hostX=0.40,floorY=0.66,hostH=0.30)
s=[]
# hook: glowing plug push-in, heat
sx,sy=mp(0.665,0.60,1.6,0.66,0.55)
s.append(dict(start=0.0,plate=e.plate(N1,1.5,0.66,0.55,1.65,0.66,0.55),fx=[dict(kind="punch",at=0.0,amt=0.05)],
     widgets=[dict(kind="heat",at=0.0,x=sx,y=sy,w=0.42,h=0.3,strength=1.2)]))
# bear asleep -> jolts at "fire risk"
s.append(dict(start=Tw("N1","asleep"),pose="P08",**BH,
     beats=[dict(at=Tw("N1","fire"),pose="P02",hostH=0.40)],
     emotes=[dict(kind="bang",at=Tw("N1","fire")+0.05),dict(kind="lines",at=Tw("N1","fire")+0.05),dict(kind="sweat",at=Tw("N1","fire")+0.4)],
     fx=[dict(kind="punch",at=Tw("N1","fire"),amt=0.1),dict(kind="shake",at=Tw("N1","fire"),dur=0.3,amt=12)]))
# wide: trace cable heater -> strip -> strip -> wall
ipts=[(1.0,0.52),(0.93,0.41),(0.80,0.395),(0.715,0.44),(0.675,0.54),(0.62,0.625),(0.52,0.60),(0.47,0.535),(0.40,0.49),(0.30,0.50),(0.15,0.55),(0.0,0.60)]
z,fx_,fy_=1.0,0.5,0.55
tp=[list(mp(x,y,z,fx_,fy_)) for x,y in ipts]; sx,sy=mp(0.665,0.60,z,fx_,fy_)
s.append(dict(start=T("N2"),plate=e.plate(N1,1.0,fx_,fy_,1.04,fx_,0.56),
     widgets=[dict(kind="trace",at=T("N2")+0.1,dur=1.6,pts=tp,width=1.0),dict(kind="heat",at=T("N2"),x=sx,y=sy,w=0.25,h=0.18,strength=0.8)]))
jx,jy=mp(0.47,0.535,1.62,0.47,0.53)
s.append(dict(start=Tw("N2","another"),plate=e.plate(N1,1.6,0.47,0.53,1.68,0.47,0.53,br=0.9),
     widgets=[dict(kind="stampX",at=Tw("N2","another")+0.2,x=jx,y=jy-0.05,size=0.5,rot=-8)],fx=[dict(kind="shake",at=Tw("N2","another")+0.3,dur=0.3,amt=16)]))
# full-screen number card
s.append(dict(start=T("N3"),fullCard=dict(at=2,value=2390,suffix="",label="heating fires · 2018–2022"),fx=[dict(kind="punch",at=Tw("N3","fires"),amt=0.03,ox=0.5,oy=0.3)]))
# 42% Dec-Jan on heater close-up
s.append(dict(start=T("N4"),plate=e.plate(N1,1.35,0.75,0.5,1.45,0.75,0.5,br=0.9),
     widgets=[dict(kind="stat",at=T("N4")+0.1,x=0.3,y=0.2,value=42,decimals=0,suffix="%",label="in Dec + Jan",size=100),dict(kind="heat",at=T("N4"),x=0.6,y=0.5,w=0.5,h=0.35,strength=1.0)]))
# overheat: socket ECU + gauge
gx,gy=0.64,0.585; sx,sy=mp(0.665,0.60,2.55,gx,gy)
s.append(dict(start=T("N5"),plate=e.plate(N1,2.4,gx,gy,2.7,gx,gy,br=0.82),
     widgets=[dict(kind="heat",at=T("N5"),x=sx,y=sy,w=0.6,h=0.35,strength=1.3),dict(kind="gauge",at=T("N5")+0.1,x=0.33,y=0.30,size=0.5,to=1.22,label="Rated load",warn="OVERLOAD")],
     fx=[dict(kind="shake",at=Tw("N5","overheat"),dur=0.35,amt=8)]))
# bear gets hurt: pop + band-aid +1
t0=Tw("N5","overheat")+0.45
s.append(dict(start=t0,pose="P10",keepHost=True,hostX=0.64,floorY=0.66,hostH=0.32,bandaids=1,bandaidAt=18,
     props=[dict(src=N2,x=0.26,y=0.67,w=0.3,rot=-4)],
     emotes=[dict(kind="sweat",at=t0+0.3)],
     fx=[dict(kind="flash",at=t0,dur=0.14,amt=0.8),dict(kind="shake",at=t0,dur=0.4,amt=16)],
     widgets=[dict(kind="smoke",at=t0,x=0.27,y=0.55,size=0.15,dur=1.6,puff=True),dict(kind="smoke",at=t0+0.05,x=0.32,y=0.50,size=0.11,dur=1.4,puff=True)]))
# carelessness: room, dimmed, heater glowing
sx,sy=mp(0.665,0.60,1.15,0.6,0.55)
s.append(dict(start=T("N6"),plate=e.plate(N1,1.1,0.6,0.55,1.2,0.6,0.55,br=0.8),
     widgets=[dict(kind="ripple",at=Tw("N6","carelessness"),x=sx,y=sy,size=0.25,n=3,gap=5,color="#FF8A5C"),dict(kind="heat",at=T("N6"),x=sx,y=sy,w=0.4,h=0.3,strength=1.1)]))
# paw switch off
z,swx,swy=2.1,0.30,0.665
ox,oy=mp(0.255,0.675,z,swx,swy)
WP=0.58; cxp=ox+0.113*WP; cyp=oy-0.585*WP*W/H
ta=Tw("N7","off")-0.3
s.append(dict(start=T("N7"),plate=e.plate(N1,2.1,swx,swy,2.15,swx,swy),
     widgets=[dict(kind="heat",at=T("N7"),until=ta+0.38,x=ox,y=oy,w=0.3,h=0.14,strength=0.9),
              dict(kind="img",at=ta,src=PAW,w=0.58,keys=[dict(t=0.0,x=cxp+0.06,y=cyp-0.3,rot=152),dict(t=0.28,x=cxp,y=cyp-0.015,rot=150),dict(t=0.36,x=cxp,y=cyp+0.005,rot=150,s=0.985),dict(t=0.72,x=cxp+0.03,y=cyp-0.16,rot=151)]),
              dict(kind="shade",at=ta+0.38,to=0.38,dur=0.2)],
     fx=[dict(kind="punch",at=ta+0.36,amt=0.04,ox=ox,oy=oy)]))
# safe nap with band-aid
s.append(dict(start=Tw("N7","done")-0.6,pose="P08",keepHost=True,hostX=0.42,floorY=0.66,hostH=0.24,bandaids=1,emotes=[dict(kind="zzz",at=Tw("N7","done")-0.4)]))
e.build_plan(s,bandaids=1)
if sys.argv[1]=="build": e.build(skip_video=len(sys.argv)>2)
