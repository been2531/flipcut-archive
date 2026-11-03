import sys; sys.path.insert(0,"/workspace/lean_main/next6/eng_test/remake")
from lib import Ep
L={"N1":"In Korea, flu season was declared on [[September eleventh]].",
   "N2":"And that switches on a [[special rule]].",
   "N3":"High-risk patients can get flu [[antivirals]] covered by national health insurance,",
   "N4":"based on [[suspected symptoms]] alone.",
   "N5":"High-risk means kids, pregnant women, people [[sixty-five and older]], and people with chronic illness.",
   "N6":"Suspected flu means a fever of [[thirty-eight degrees]] or more, plus a cough or sore throat.",
   "N7":"The doctor still decides, so see one [[early]]."}
e=Ep("e2-flu",L,"In Korea, Flu Season\nStarted In September","Source: KDCA (Korea Disease Control and Prevention Agency), 2026-09-11 advisory")
if sys.argv[1]=="tts": e.tts(); sys.exit()
w=e.words()
for k,v in w.items(): print(k,v["aligned"],v["heard"])
SRCF=["s0","s1","n2","s2","s3","n5","s4","s6","s5","n9"]
M=[e.asset(f"/workspace/next6/improve/fluimg/flu-{n}.png",f"f{i}.jpg") for i,n in enumerate(SRCF)]
T,Tw=e.T,e.Tw
shots=[
 dict(start=0.0,plate=e.plate(M[0],1.0,0.5,0.5,1.25,0.45,0.45),fx=[dict(kind="punch",at=0.0,amt=0.05)],
      widgets=[dict(kind="heat",at=0.0,x=0.3,y=0.5,w=0.45,h=0.5,strength=1.0)]),
 dict(start=Tw("N1","september"),plate=e.plate(M[3],1.0,0.5,0.5,1.12,0.5,0.45),widgets=[dict(kind="sparkles",at=Tw("N1","september")+0.1,x=0.75,y=0.25,size=0.16,n=7)],fx=[dict(kind="punch",at=Tw("N1","september"),amt=0.04)]),
 dict(start=T("N2"),plate=e.plate(M[2],1.0,0.5,0.5,1.1,0.5,0.5)),
 dict(start=Tw("N2","special"),pose="P01",hostX=0.5,floorY=0.95,hostH=0.55,beats=[dict(at=Tw("N2","special")+0.05,pose="P11")],emotes=[dict(kind="spark",at=Tw("N2","special")+0.2,x=0.42,y=0.35)]),
 dict(start=T("N3"),plate=e.plate(M[5],1.0,0.5,0.5,1.1,0.55,0.45),widgets=[dict(kind="check",at=Tw("N3","antivirals"),x=0.72,y=0.28,size=0.18)]),
 dict(start=Tw("N3","covered"),plate=e.plate(M[8],1.0,0.5,0.5,1.08,0.55,0.45),widgets=[dict(kind="sparkles",at=Tw("N3","covered")+0.2,x=0.62,y=0.3,size=0.16,n=7)]),
 dict(start=T("N4"),plate=e.plate(M[1],1.05,0.5,0.5,1.18,0.5,0.45),widgets=[dict(kind="ripple",at=Tw("N4","suspected"),x=0.5,y=0.45,size=0.25,n=3,gap=5,color="#FAEC8C")]),
 dict(start=Tw("N4","alone")+0.15,pose="P01",hostX=0.5,floorY=0.95,hostH=0.55,beats=[dict(at=Tw("N4","alone")+0.2,pose="P02",hostH=0.58)],emotes=[dict(kind="bang",at=Tw("N4","alone")+0.25)]),
 dict(start=T("N5"),plate=e.plate(M[4],1.0,0.5,0.5,1.1,0.5,0.45)),
 dict(start=Tw("N5","sixtyfive"),plate=e.plate(M[7],1.0,0.5,0.5,1.1,0.5,0.5),widgets=[dict(kind="sparkles",at=Tw("N5","sixtyfive")+0.1,x=0.5,y=0.35,size=0.18,n=8)]),
 dict(start=T("N6"),plate=e.plate(M[0],1.1,0.45,0.5,1.25,0.4,0.5),
      widgets=[dict(kind="stat",at=Tw("N6","thirtyeight"),x=0.73,y=0.19,value=38,decimals=0,suffix="°C",label="or higher",size=100),dict(kind="heat",at=T("N6"),x=0.3,y=0.5,w=0.45,h=0.5,strength=1.2)]),
 dict(start=Tw("N6","plus"),plate=e.plate(M[6],1.0,0.5,0.5,1.1,0.5,0.5)),
 dict(start=T("N7"),plate=e.plate(M[8],1.0,0.5,0.5,1.12,0.6,0.45)),
 dict(start=Tw("N7","early"),pose="P01",hostX=0.5,floorY=0.95,hostH=0.55,beats=[dict(at=Tw("N7","early")+0.05,pose="P03")],emotes=[dict(kind="spark",at=Tw("N7","early")+0.2,x=0.42,y=0.35)]),
]
e.build_plan(shots,bandaids=0)
if sys.argv[1]=="build": e.build(skip_video=len(sys.argv)>2)
