import sys; sys.path.insert(0,"/workspace/lean_main/next6/eng_test/remake")
from lib import Ep
L={"N1":"In Korea, this is called an [[octopus]].",
   "N2":"One power strip, too many cords, and a [[heater]] on top.",
   "N3":"Korea counted [[three hundred eighty-seven]] power strip, outlet and plug accidents in five years.",
   "N4":"Nearly half of the injuries were [[burns]].",
   "N5":"So never plug a power strip into [[another power strip]].",
   "N6":"Heaters go straight into a [[wall outlet]], alone.",
   "N7":"Check the [[wattage]] first, and switch it [[off]] when you leave."}
e=Ep("e1-octopus",L,"In Korea, This Is\nCalled An Octopus","Source: KATS · National Fire Research Institute · Korea Consumer Agency")
if sys.argv[1]=="tts": e.tts(); sys.exit()
w=e.words()
for k,v in w.items(): print(k,v["aligned"],v["heard"])
IMG="/workspace/next6/new3/img/multitap-heater/MU%d.png"
M=[e.asset(IMG%i) for i in range(9)]
T,Tw=e.T,e.Tw
shots=[
 dict(start=0.0,plate=e.plate(M[0],1.0,0.5,0.55,1.32,0.5,0.6),fx=[dict(kind="punch",at=0.0,amt=0.05)],
      widgets=[dict(kind="sparkles",at=Tw("N1","octopus"),x=0.5,y=0.55,size=0.2,n=8)]),
 dict(start=T("N2"),plate=e.plate(M[1],1.15,0.45,0.55,1.25,0.4,0.55),widgets=[dict(kind="heat",at=T("N2"),x=0.25,y=0.45,w=0.4,h=0.35,strength=1.0)]),
 dict(start=Tw("N2","heater")+0.15,pose="P01",hostX=0.5,floorY=0.95,hostH=0.55,beats=[dict(at=Tw("N2","heater")+0.2,pose="P02",hostH=0.58)],
      emotes=[dict(kind="bang",at=Tw("N2","heater")+0.25),dict(kind="sweat",at=Tw("N2","heater")+0.6)],fx=[dict(kind="shake",at=Tw("N2","heater")+0.2,dur=0.3,amt=12)]),
 dict(start=T("N3"),plate=e.plate(M[3],1.0,0.5,0.6,1.08,0.5,0.62,br=0.85),
      widgets=[dict(kind="stat",at=Tw("N3","three"),x=0.27,y=0.19,value=387,decimals=0,label="accidents · 2020–2024",size=100)]),
 dict(start=T("N4"),plate=e.plate(M[4],1.1,0.5,0.55,1.2,0.5,0.55),
      widgets=[dict(kind="stat",at=T("N4"),x=0.27,y=0.19,value=48.3,decimals=1,suffix="%",label="injuries: burns",size=95)]),
 dict(start=Tw("N4","burns")+0.35,pose="P10",hostX=0.5,floorY=0.95,hostH=0.55,emotes=[dict(kind="sweat",at=Tw("N4","burns")+0.5)]),
 dict(start=T("N5"),plate=e.plate(M[5],1.0,0.5,0.55,1.12,0.5,0.6),
      widgets=[dict(kind="stampX",at=Tw("N5","another"),x=0.5,y=0.45,size=0.38,rot=-8)],fx=[dict(kind="shake",at=Tw("N5","another")+0.05,dur=0.3,amt=14)]),
 dict(start=T("N6"),plate=e.plate(M[6],1.0,0.5,0.55,1.1,0.55,0.55),
      widgets=[dict(kind="check",at=Tw("N6","wall"),x=0.78,y=0.3,size=0.2),dict(kind="sparkles",at=Tw("N6","wall")+0.05,x=0.78,y=0.3,size=0.16,n=7)]),
 dict(start=Tw("N6","alone")+0.2,pose="P01",hostX=0.5,floorY=0.95,hostH=0.55,beats=[dict(at=Tw("N6","alone")+0.25,pose="P03")],emotes=[dict(kind="spark",at=Tw("N6","alone")+0.35)]),
 dict(start=T("N7"),plate=e.plate(M[7],1.05,0.5,0.55,1.15,0.5,0.55),widgets=[dict(kind="sparkles",at=Tw("N7","wattage"),x=0.45,y=0.5,size=0.14,n=6)]),
 dict(start=Tw("N7","and"),plate=e.plate(M[8],1.0,0.5,0.5,1.1,0.55,0.5),widgets=[dict(kind="shade",at=Tw("N7","off"),to=0.35,dur=0.3)]),
]
e.build_plan(shots,bandaids=0)
if sys.argv[1]=="build": e.build(skip_video=len(sys.argv)>2)
