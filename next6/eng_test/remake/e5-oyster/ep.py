import sys; sys.path.insert(0,"/workspace/lean_main/next6/eng_test/remake")
from lib import Ep
L={"N1":"In Korea, some raw oysters say this on the pack: [[for cooking]].",
   "N2":"That label means [[cook it]], because of norovirus.",
   "N3":"Korea says raw shellfish like oysters are the main [[food source]] of it.",
   "N4":"It survives the [[cold]], and about [[half]] of the outbreaks hit in winter.",
   "N5":"So heat it to [[eighty-five degrees]] at the center, for at least one minute.",
   "N6":"And wash your hands with soap for [[thirty seconds]].",
   "N7":"Check the [[label]] before you eat it raw."}
e=Ep("e5-oyster",L,"","")
if sys.argv[1]=="tts": e.tts(); sys.exit()
w=e.words()
for k,v in w.items(): print(k,v["aligned"],v["heard"])
IMG="/workspace/next6/new3/img/oyster-raw/OY%d.png"
M=[e.asset(IMG%i) for i in range(9)]
T,Tw=e.T,e.Tw
s=[
 dict(start=0.0,plate=e.plate(M[4],1.0,0.5,0.5,1.25,0.5,0.45),fx=[dict(kind="punch",at=0.0,amt=0.05)],
      widgets=[dict(kind="ripple",at=Tw("N1","for"),x=0.5,y=0.45,size=0.25,n=3,gap=5,color="#FAEC8C")]),
 dict(start=T("N2"),plate=e.plate(M[5],1.0,0.5,0.5,1.12,0.5,0.5),widgets=[dict(kind="check",at=Tw("N2","cook"),x=0.75,y=0.28,size=0.2)]),
 dict(start=Tw("N2","norovirus")-0.1,plate=e.plate(M[1],1.05,0.5,0.5,1.2,0.5,0.45),fx=[dict(kind="shake",at=Tw("N2","norovirus"),dur=0.3,amt=10)]),
 dict(start=T("N3"),plate=e.plate(M[2],1.0,0.5,0.5,1.12,0.5,0.5),widgets=[dict(kind="ripple",at=Tw("N3","food"),x=0.5,y=0.55,size=0.25,n=3,gap=5,color="#FF8A8A")]),
 dict(start=Tw("N3","of")+0.3,pose="P01",hostX=0.5,floorY=0.95,hostH=0.55,beats=[dict(at=Tw("N3","of")+0.35,pose="P02",hostH=0.58)],emotes=[dict(kind="bang",at=Tw("N3","of")+0.4),dict(kind="sweat",at=Tw("N3","of")+0.7)]),
 dict(start=T("N4"),plate=e.plate(M[0],1.0,0.5,0.5,1.15,0.5,0.45),
      widgets=[dict(kind="stat",at=Tw("N4","half"),x=0.27,y=0.19,value=49,decimals=0,suffix="%",label="Dec – Feb",size=100)]),
 dict(start=T("N5"),plate=e.plate(M[5],1.05,0.5,0.5,1.18,0.5,0.5),
      widgets=[dict(kind="stat",at=Tw("N5","eightyfive"),x=0.27,y=0.19,value=85,decimals=0,suffix="°C",label="center · 1 min+",size=100),dict(kind="heat",at=T("N5"),x=0.5,y=0.55,w=0.5,h=0.3,strength=0.9)]),
 dict(start=T("N6"),plate=e.plate(M[7],1.0,0.5,0.5,1.12,0.5,0.5),
      widgets=[dict(kind="stat",at=Tw("N6","thirty"),x=0.27,y=0.19,value=30,decimals=0,suffix="s",label="soap + water",size=100),dict(kind="sparkles",at=Tw("N6","thirty")+0.1,x=0.5,y=0.5,size=0.16,n=7)]),
 dict(start=T("N7"),plate=e.plate(M[4],1.1,0.5,0.5,1.25,0.5,0.45),widgets=[dict(kind="sparkles",at=Tw("N7","label"),x=0.5,y=0.45,size=0.18,n=8)]),
 dict(start=Tw("N7","raw")+0.15,pose="P01",hostX=0.5,floorY=0.95,hostH=0.55,beats=[dict(at=Tw("N7","raw")+0.2,pose="P03")],emotes=[dict(kind="spark",at=Tw("N7","raw")+0.3)]),
]
e.build_plan(s,bandaids=1)
if sys.argv[1]=="build": e.build(skip_video=len(sys.argv)>2)
