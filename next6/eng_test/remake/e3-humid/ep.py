import sys; sys.path.insert(0,"/workspace/lean_main/next6/eng_test/remake")
from lib import Ep
L={"N1":"In Korea, you never put [[disinfectant]] in a humidifier.",
   "N2":"In twenty eleven, health officials told everyone to stop, while probing mysterious [[lung injuries]].",
   "N3":"So the rule is simple: change the water [[every day]], even if some is left.",
   "N4":"Every two days, wipe the tank with a [[soft sponge]].",
   "N5":"Once a week, wash it with [[neutral detergent]], and rinse at least three times.",
   "N6":"No [[bleach]], no soap.",
   "N7":"And when you're not using it, keep it [[dry]]."}
e=Ep("e3-humid",L,"","")
if sys.argv[1]=="tts": e.tts(); sys.exit()
w=e.words()
for k,v in w.items(): print(k,v["aligned"],v["heard"])
IMG="/workspace/next6/new3/img/humid-mist/HU%d.png"
M=[e.asset(IMG%i) for i in range(9)]
T,Tw=e.T,e.Tw
shots=[
 dict(start=0.0,plate=e.plate(M[7],1.0,0.5,0.5,1.25,0.5,0.5),fx=[dict(kind="punch",at=0.0,amt=0.05)],
      widgets=[dict(kind="stampX",at=Tw("N1","disinfectant")+0.1,x=0.5,y=0.42,size=0.36,rot=-8)]),
 dict(start=T("N2"),plate=e.plate(M[1],1.05,0.5,0.5,1.2,0.5,0.45),
      widgets=[dict(kind="ripple",at=Tw("N2","lung"),x=0.5,y=0.42,size=0.25,n=3,gap=5,color="#FF8A8A")]),
 dict(start=Tw("N2","injuries")+0.3,pose="P01",hostX=0.5,floorY=0.95,hostH=0.55,beats=[dict(at=Tw("N2","injuries")+0.35,pose="P10")],emotes=[dict(kind="sweat",at=Tw("N2","injuries")+0.5)]),
 dict(start=T("N3"),plate=e.plate(M[2],1.0,0.5,0.5,1.12,0.5,0.55),
      widgets=[dict(kind="check",at=Tw("N3","every"),x=0.75,y=0.3,size=0.2),dict(kind="sparkles",at=Tw("N3","every")+0.05,x=0.75,y=0.3,size=0.16,n=7)]),
 dict(start=Tw("N3","even"),plate=e.plate(M[0],1.0,0.5,0.5,1.12,0.5,0.45)),
 dict(start=T("N4"),plate=e.plate(M[4],1.05,0.5,0.5,1.18,0.5,0.5),widgets=[dict(kind="sparkles",at=Tw("N4","soft"),x=0.5,y=0.45,size=0.18,n=8)]),
 dict(start=T("N5"),plate=e.plate(M[5],1.0,0.5,0.5,1.12,0.5,0.5),
      widgets=[dict(kind="stat",at=Tw("N5","three"),x=0.27,y=0.19,value=3,decimals=0,suffix="×",label="rinses or more",size=100)]),
 dict(start=Tw("N5","times")+0.3,pose="P01",hostX=0.5,floorY=0.95,hostH=0.55,beats=[dict(at=Tw("N5","times")+0.35,pose="P11")],emotes=[dict(kind="spark",at=Tw("N5","times")+0.5)]),
 dict(start=T("N6"),plate=e.plate(M[6],1.0,0.5,0.5,1.12,0.5,0.5),
      widgets=[dict(kind="stampX",at=Tw("N6","bleach"),x=0.5,y=0.42,size=0.34,rot=-8)],fx=[dict(kind="shake",at=Tw("N6","bleach")+0.05,dur=0.3,amt=14)]),
 dict(start=T("N7"),plate=e.plate(M[8],1.0,0.5,0.5,1.12,0.5,0.5),widgets=[dict(kind="sparkles",at=Tw("N7","dry"),x=0.5,y=0.4,size=0.18,n=8)]),
 dict(start=Tw("N7","dry")+0.25,pose="P01",hostX=0.5,floorY=0.95,hostH=0.55,beats=[dict(at=Tw("N7","dry")+0.3,pose="P03")],emotes=[dict(kind="spark",at=Tw("N7","dry")+0.4)]),
]
e.build_plan(shots,bandaids=0)
if sys.argv[1]=="build": e.build(skip_video=len(sys.argv)>2)
