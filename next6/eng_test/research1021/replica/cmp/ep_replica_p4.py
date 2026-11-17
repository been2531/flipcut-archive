"""REPLICA (copyright study, DO NOT UPLOAD): GeoGlobeTales 'Why France is in South America' (xAiHu447QUg), shot-for-shot.
Camera keys come from fit/views.json (land-mask view fitting of the original) + manual fixes in CAMFIX."""
import sys,os,json,math,numpy as np
sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
import gt, ggt_kit as K
gt.M.set_grade("ggt")
from gt import M,Cutout,Label,Glow,Pulse,Episode,run
HERE=os.path.dirname(os.path.abspath(__file__)); EP=f"{HERE}/ep"
from lines_def import L as LDEF, ITALIC
TM=json.load(open(f"{EP}/timing.json"))
K.set_captions("ggt")
PASS=os.environ.get("RPASS","1")
# ---------------------------------------------------------------- shapes
def fra(): return [r for r in M.BYISO["FRA"]["rings"] if np.asarray(r)[:,0].mean()>-10 and np.asarray(r)[:,1].mean()>40]
def fg():  return [r for r in M.BYISO["FRA"]["rings"] if -56<np.asarray(r)[:,0].mean()<-50]
def iso(*cs):
    out=[]
    for c in cs: out+= (fra() if c=="FRA" else (fg() if c=="GUF" else M.BYISO[c]["rings"]))
    return out
EUROPE=["ALB","AUT","BEL","BGR","BIH","BLR","CHE","CZE","DEU","DNK","ESP","EST","FIN","FRA","GBR","GRC","HRV","HUN","IRL","ISL","ITA","LTU","LUX","LVA","MDA","MKD","MNE","NLD","NOR","POL","PRT","ROU","SRB","SVK","SVN","SWE","UKR","KOS","RUS","AND","MCO","LIE","SMR"]
SA_SPAIN=["ARG","BOL","CHL","COL","ECU","PER","PRY","URY","VEN"]; SA_PORT=["BRA","GUY","SUR","GUF"]
C=dict(spain=(196,118,34),port=(37,112,5),eublue=(9,81,125),fnavy=(28,58,110),eng=(158,0,3),
       gcol=(24,194,151),ebra=(86,195,54),peru=(226,140,40),bol=(202,162,13),chl=(45,95,145),arg=(190,0,12),pry=(90,5,120),
       britg=(160,0,2),dutchg=(209,177,42),frg=(1,69,107),fgblue=(38,94,205))
F=lambda n:K.flag(n)
# ---------------------------------------------------------------- camera: fitted views + fixes
VF={r["t"]:r for r in json.load(open(f"{HERE}/fit/views.json"))}
def fv(t): r=VF[t]; return (t,r["lon"],r["lat"],r["s"])
SHOTS=[(0.0,"sat"),(19.8,"ggt"),(34.6,"ggt"),(41.3,"ggt"),(49.17,"ggt"),(63.3,"ggt"),(67.0,"sat")]
def keys(ts): return [fv(t) for t in ts]
CAM=[
 dict(t0=0.0,style="sat",keys=[(0.0,-20,33,520),(0.5,-4,44,950)]+keys([1.0,1.5,2.0,2.5])+[(3.25,1.0,47.0,1800)]+keys([4.0,4.5,5.0,5.5,6.0,6.5])+
      [(7.6,5.0,46.2,2200),(8.5,5.3,46.2,2250),(11.45,5.4,46.2,2300),(12.0,-49.8,-4.5,1085)]+keys([12.5,13.0,13.5,14.0,14.5,15.0])+
      [(15.6,-27,6,460),(18.25,-27,5.5,475),(19.0,-50,-4,960),(19.79,-52,-4,1000)]),
 dict(t0=19.8,style="ggt",keys=[(19.8,-40,20,380),(21.9,-39.4,21.6,392)]+keys([22.5,23.0,23.5,24.0])+[(24.5,-1,46,1250),(25.3,-1,46,1250),(25.7,-10,48,600),(26.6,-10,48,610),(27.2,-1.5,43.8,1363),(29.0,-1.8,43.6,1363)]+keys([29.5,30.0,30.5,31.0,32.0,32.5,33.0,33.5,34.0])),
 dict(t0=34.6,style="ggt",keys=keys([35.0,36.0,36.5,37.5])+[(38.9,3.5,50.4,1650),(39.3,-45,-11,890),(41.29,-45.5,-11,930)]),
 dict(t0=41.3,style="ggt",keys=[(41.3,-55.5,5.5,4436)]+keys([42.0,42.5,43.0,43.5,44.0,44.5,45.0,46.0])+[(47.0,-59.5,-7,1100),(47.5,-54.3,2.2,5204),(48.5,-53.5,3.3,5723),(49.16,-51.8,4.4,4750)]),
 dict(t0=49.17,style="ggt",keys=[(49.17,-49,10.5,14000),(51.0,-49,10.5,13500),(51.5,-50,3,1900),(51.8,-54,0.5,1550),(53.2,-54.5,1.0,1600)]+keys([53.5,54.0])+[(55.0,-55.8,5.3,3000)]+keys([56.0,56.5,57.0,57.5,58.0,58.5,59.0,59.5,60.0,60.5,61.0,61.5,62.0,62.5,63.0])),
 dict(t0=63.3,style="ggt",keys=[(63.3,-53.2,5.0,3700),(64.5,-53.2,5.0,3500),(65.0,-45,8,1800)]+keys([66.25,66.5,66.75])),
 dict(t0=67.0,style="sat",keys=keys([67.0,67.5,68.0,68.5,69.0,69.5,70.0])+[(70.5,-53.2,5.0,4600),(71.5,-53.1,4.4,6500),(72.5,-53.0,3.6,10400),(73.2,-53.0,3.6,10600)]),
]
cam=K.KeyCam(CAM)
# ---------------------------------------------------------------- actors
A=[]
def cut(t0,t1,shape,flagname,lab=None,size=52,**kw):
    kw.setdefault("lift",10); kw.setdefault("thick",9); kw.setdefault("tex_fit","stretch"); kw.setdefault("label_tf",K._tf("Roboto",800)); kw.setdefault("label_track",0.0); A.append(Cutout(t0,t1,shape,tex=F(flagname),label=(lab,size) if lab else None,**kw))
# SHOT A — satellite: France and its land borders
cut(1.0,19.8,fra(),"Flag_of_France","France")
cut(2.96,11.4,iso("ESP"),"Flag_of_Spain","Spain"); cut(3.54,11.4,iso("BEL"),"Flag_of_Belgium","Belgium",38)
cut(4.2,11.4,iso("DEU"),"Flag_of_Germany","Germany"); cut(4.86,11.4,iso("CHE"),"Flag_of_Switzerland","Switzerland",38); cut(5.58,11.4,iso("ITA"),"Flag_of_Italy","Italy")
for t0,c,nm,ll in [(6.54,"AND","Andorra",(1.55,42.3)),(7.32,"LUX","Luxembourg",(6.1,49.6)),(7.94,"MCO","Monaco",(7.42,43.6))]:
    A.append(Pulse(t0,11.4,(ll[0],ll[1]+0.2),col=(255,200,60),maxr=60,speed=1.4)); A.append(Label(t0,11.4,nm,(ll[0],ll[1]-0.55),size=40))
A.append(Label(8.86,11.4,"Suriname",("scr",0.22,0.62),size=34)); A.append(Label(9.46,11.4,"Brazil",("scr",0.2,0.66),size=34))
cut(11.9,13.3,iso("BRA"),"Flag_of_Brazil","Brazil",50,lift=8); cut(12.0,13.3,iso("SUR"),"Flag_of_Suriname","Suriname",40)
cut(12.25,19.8,fg(),"Flag_of_France")
A.append(Label(13.9,19.8,"French Guiana",(-53.1,6.3),size=36))
A.append(K.OpenRing(14.0,15.1,(-53.2,4.0),r=170))
A.append(K.DashMeasure(15.9,19.8,(-53,4.5),(2.5,46.8),"4,225 mi","6,800 km",grow=0.6,size=38,lab_u=0.62))
A.append(K.GStamp(18.35,19.8,"COLONIALISM",pos=("scr",0.5,0.53),size=112,rot=-11))
# SHOT B — history map
A.append(K.YearText(19.76,22.2,"1493",[(19.76,"scr",0.5,0.50),(21.85,"scr",0.5,0.50),(22.15,"scr",-0.4,0.48)],[(19.76,330),(21.85,290),(22.15,1000)],alpha=[(21.95,1.0),(22.15,0.0)],bold=0.03))
A.append(K.Icon(20.8,25.3,"columbus",[(20.8,"scr",0.47,0.37),(22.0,"scr",0.47,0.43),(23.0,"scr",0.42,0.43),(24.25,"scr",0.30,0.44)],size=85,sound="popb"))
A.append(K.Icon(23.2,25.3,"galleon",[(23.2,"scr",-0.08,0.50),(24.25,"scr",0.11,0.48)],size=125,sound="whoosh"))
A.append(K.Terr(23.47,26.75,iso(*EUROPE),col=C["eublue"],ow=0))
A.append(K.Face(25.5,26.75,("scr",0.6,0.41),size=105))
A.append(K.Terr(26.8,34.6,iso("PRT"),col=C["port"],ow=2)); A.append(K.Terr(27.3,34.6,iso("ESP"),col=C["spain"],ow=2))
A.append(K.Icon(27.6,31.5,"caravel",[(27.6,-13,45),(29.2,-14,44),(30.6,-52,13)],size=70,sound="popb",ikw=dict(flagname="Flag_of_Spain")))
A.append(K.Icon(27.9,31.5,"caravel",[(27.9,-17,41),(29.2,-18.5,40),(30.6,-48,9)],size=70,sound="popb",ikw=dict(flagname="Flag_of_Portugal")))
A.append(K.Terr(32.0,34.6,iso(*SA_SPAIN),col=C["spain"],ow=2,appear="wipe",dur=0.4,fill_from=(0.2,0.4)))
A.append(K.Terr(32.06,34.6,iso(*SA_PORT),col=C["port"],ow=2,appear="wipe",dur=0.4,fill_from=(0.8,0.4)))
A.append(K.FlagChar(32.4,34.6,"Flag_of_Spain",(-66,-14),size=52,sound="tick")); A.append(K.FlagChar(32.5,34.6,"Flag_of_Portugal",(-49,-10),size=52,sound="tick"))
A.append(K.Icon(32.3,34.6,"galleon",(-58,13),size=24,sound=None)); A.append(K.Icon(32.4,34.6,"galleon",(-38,4),size=24,sound=None))
# SHOT C — Europe: 'Hey, I want in too'
A.append(K.Terr(34.6,39.2,iso("FRA"),col=C["fnavy"],ow=2)); A.append(K.Terr(34.6,39.2,iso("ESP"),col=C["spain"],ow=2)); A.append(K.Terr(34.6,39.2,iso("PRT"),col=C["port"],ow=2))
A.append(K.FlagChar(34.9,39.2,"Flag_of_France",(2.6,46.8),size=84,face="eyes"))
A.append(K.Terr(36.1,39.2,[r for r in iso("GBR") if np.asarray(r)[:,1].mean()<55.8 and np.asarray(r)[:,0].mean()>-5.8],col=C["eng"],ow=2))
A.append(K.FlagChar(36.45,39.2,"Flag_of_England",(-1.2,53.3),size=80,face="eyes"))
A.append(K.FlagChar(37.3,39.2,"Flag_of_the_Netherlands",(6.0,52.6),size=80,face="eyes",arms=True))
A.append(K.Terr(39.25,41.3,iso(*SA_SPAIN),col=C["spain"],ow=2)); A.append(K.Terr(39.25,41.3,iso(*SA_PORT),col=C["port"],ow=2))
A.append(K.Icon(39.3,41.3,"reserved",(-72,2),size=58,sound="stamp")); A.append(K.Icon(39.5,41.3,"reserved",(-55,-4),size=58,sound="stamp"))
A.append(K.FlagChar(39.3,41.3,"Flag_of_Spain",(-70,-6),size=56,sound=None)); A.append(K.FlagChar(39.3,41.3,"Flag_of_Portugal",(-47,-14),size=56,sound=None))
for i,(fl,ll) in enumerate([("Flag_of_England",(-40,6)),("Flag_of_the_Netherlands",(-35,2)),("Flag_of_France",(-37,-6))]):
    A.append(K.FlagChar(39.9+0.2*i,41.3,fl,ll,size=50,face="eyes"))
# SHOT D — northern coast
A.append(K.Terr(41.3,49.17,iso(*SA_SPAIN),col=C["spain"],ow=2.4)); A.append(K.Terr(41.3,49.17,iso(*SA_PORT),col=C["port"],ow=2.4))
A.append(K.Icon(41.3,42.4,"reserved",(-56.5,3.0),size=80,sound=None)); A.append(K.FlagChar(41.3,42.4,"Flag_of_Portugal",(-53.5,2.2),size=70,sound=None))
A.append(K.SerifText(42.42,47.0,"PORTUGAL",(-51.5,0.5),size=110,rot=-4,scale_ref=3000)); A.append(K.SerifText(42.6,47.0,"SPAIN",(-60.5,-0.5),size=90,rot=5,scale_ref=3000))
A.append(K.SerifText(47.06,49.17,"PORTUGAL",("scr",0.30,0.74),size=100,rot=-3,pop=False))
A.append(K.Icon(45.12,47.4,"temple_x",(-63,5.5),size=100,sound="popb")); A.append(K.Icon(46.16,47.4,"gold_x",(-57,4.5),size=100,sound="popb"))
A.append(K.Icon(47.06,49.17,"jungle",("scr",0.28,0.33),size=220,sound="popb",bob=0))
for i,(x,y) in enumerate([(0.20,0.10),(0.42,0.12),(0.33,0.28)]):
    A.append(K.Icon(48.0+0.15*i,49.17,"mosquito",[(48.0,"scr",x-0.04,y+0.02),(49.2,"scr",x+0.04,y-0.01)],size=55,sound="tick"))
# SHOT E — 'Still better than nothing'
A.append(K.FlagChar(49.17,51.5,"Flag_of_England",("scr",0.5,0.43),size=300,face="sad",arms=True,sound="boop"))
# SHOT F — battle, three Guianas, independence
A.append(K.Terr(51.25,63.3,iso(*SA_SPAIN),col=C["spain"],ow=2.4)); A.append(K.Terr(51.25,59.6,iso(*SA_PORT),col=C["port"],ow=2.4))
A.append(K.SerifText(51.25,57.6,"PORTUGAL",(-51.5,-1.5),size=110,rot=-4,pop=False,scale_ref=3000)); A.append(K.SerifText(51.25,57.6,"SPAIN",(-61,-2),size=90,rot=5,pop=False,scale_ref=3000))
for i,(t0,fl,a,b) in enumerate([(51.56,"Flag_of_England",(-56,10),(-57.5,6.8)),(52.02,"Flag_of_the_Netherlands",(-50,10),(-55.4,6.7)),(52.7,"Flag_of_France",(-47,9),(-52.5,6.5))]):
    A.append(K.FlagChar(t0,55.3,fl,[(t0,*a),(t0+0.5,*b),(53.5,*b),(53.7,b[0]+(1.0 if i==0 else -1.0),b[1]-0.6)],size=130,face="eyes" if i<2 else None,arms=i==1))
A.append(K.Icon(53.6,55.3,"dust",(-56,5.6),size=110,sound="thud"))
A.append(K.Terr(55.2,59.6,iso("GUY"),col=C["britg"],ow=2)); A.append(K.Terr(55.4,59.6,iso("SUR"),col=C["dutchg"],ow=2)); A.append(K.Terr(55.6,63.3,iso("GUF"),col=C["frg"],ow=2))
A.append(K.SerifText(55.9,58.0,"BRITISH GUIANA",(-60.5,8.6),size=34,rot=-6,leader=(-59,6)))
A.append(K.SerifText(56.05,58.0,"DUTCH GUIANA",(-55.5,7.9),size=34,rot=-4,leader=(-55.8,4.5)))
A.append(K.SerifText(56.2,58.0,"FRENCH GUIANA",(-51.6,7.0),size=34,rot=12,leader=(-53,4.3)))
IND=[(59.7,["COL","VEN","ECU","PAN"],"gcol","GRAN\nCOLOMBIA",(-73,5)),(59.85,["BRA","URY"],"ebra","EMPIRE\nOF BRAZIL",(-50,-9)),(60.0,["PER"],"peru","PERU",(-76,-9)),
     (60.1,["BOL"],"bol","BOLIVIA",(-64.5,-17)),(60.2,["CHL"],"chl","CHILE",(-74.5,-29)),(60.3,["ARG"],"arg","UNITED\nPROVINCES",(-63.5,-30)),(60.4,["PRY"],"pry",None,None)]
for t0,cs,cc,lab,ll in IND:
    A.append(K.Terr(t0,63.3,iso(*cs),col=C[cc],ow=2))
    if lab: A.append(K.SerifText(t0+0.15,63.3,lab,ll,size=40 if "\n" in lab else 38))
A.append(K.Terr(59.6,63.3,iso("GUY"),col=C["britg"],ow=2)); A.append(K.Terr(59.6,63.3,iso("SUR"),col=C["dutchg"],ow=2))
# SHOT G — 'Instead of becoming independent'
A.append(K.Terr(63.3,67.0,iso("GUF"),col=C["fnavy"],ow=0)); A.append(K.Terr(64.4,67.0,iso("FRA"),col=C["fnavy"],ow=0))
A.append(K.Icon(63.35,64.9,"hand",[(63.35,-53.2,7.6),(63.6,-53.2,6.2)],size=75,sound="popb"))
A.append(K.OpenRing(63.55,64.9,(-53.2,4.2),r=95,col=(255,255,255),w=7,gap=0))
A.append(Glow(65.2,67.0,line=[(-53,4.2),(-35,28),(-12,42),(2.3,46.7)],col=(70,140,255),rim=(230,240,255),width=5,draw=1.2))
# SHOT H — satellite: overseas region
A.append(Cutout(67.0,73.4,fg(),col=C["fgblue"],lift=6,thick=6,popin=False,wave=False))
A.append(K.BigTag(67.5,69.4,"Region of France",("scr",0.5,0.33),(-53.0,4.6),size=80,grow=[(67.5,1.0),(69.0,1.25)]))
A.append(K.Icon(69.62,73.4,"passport",("scr",0.41,0.36),size=125,sound="popb"))
A.append(K.Icon(70.6,73.4,"euro",("scr",0.66,0.35),size=72,sound="ding"))
A.append(K.Icon(71.86,73.4,"baguette",("scr",0.5,0.47),size=170,sound="whoosh"))
# ---------------------------------------------------------------- captions (GGT chunks; '*' = italic speech)
CAPS={k:[("*"+c if k in ITALIC else c) for c in ch] for k,_,_,_,ch in LDEF}
gt.cap_chunks=lambda caps,maxw=5: caps
ep=Episode("replica_DO_NOT_UPLOAD",EP,[("world4",0,0,0),("atl5",0,0,0.02),("europe6",1300,2100,0.04),("sam6",1300,2100,0.04),("guy8",3800,6500,0.04)],cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/lib3/curious-kitten.mp3",start=54.0,db=-17,duck=-4,mixer="v2",seed=3,beat_snap=False),
    gaps=TM["gaps"],head=TM["head"],tail=TM["tail"],flashes=[(22.0,0.25),(19.8,0.2)],dims=[(18.35,19.8,0.62)],vign=0.25,auto_flash=False,build_dir="build")
CAPT=[(0.0,"This"),(0.667,"is France"),(1.533,"It shares land borders"),(2.7,"with Spain"),(3.467,"Belgium"),(4.0,"Germany"),(4.667,"Switzerland"),(5.4,"and Italy"),
(6.0,"And don't forget"),(6.533,"Andorra"),(7.167,"Luxembourg"),(7.7,"Monaco"),(8.567,"Suriname"),(9.233,"and Brazil"),(10.3,""),(11.233,"Yeah"),(11.533,"that Brazil"),(12.467,"So"),
(12.967,"how did part of France"),(13.833,"known as French Guiana"),(15.0,"end up"),(15.3,"on another continent"),(16.4,""),(16.633,"Well"),(16.95,"the answer"),(17.4,"as usual"),(18.367,"colonialism"),
(19.533,"1493"),(20.6,"Christopher Columbus"),(21.433,"has just returned"),(22.233,"from his voyage"),(22.967,"and tells Europe"),(23.633,"about a route"),(24.167,"to the New World"),
(25.3,"And then it begins"),(26.4,""),(26.733,"Portugal and Spain"),(27.567,"were the first"),(28.067,"to actively colonize"),(29.033,"South America"),(29.8,"and under"),(30.133,"the Treaty of Tordesillas"),
(31.5,"they basically split"),(32.367,"almost the entire continent"),(33.733,"between themselves"),(34.7,"*Hey"),(35.133,"*I want in too"),(36.267,"*What about me"),(37.2,"*Am I a joke to you"),(38.567,""),
(39.033,"But if you show up"),(39.633,"late to the party"),(40.5,"you get the leftover"),(41.233,"pieces of cake"),(42.42,"The northern coast"),(43.067,"of South America"),(43.6,"didn't look very attractive"),
(44.967,"no rich empires"),(45.9,"no gold"),(46.85,"just jungle"),(47.433,"heat"),(48.2,"and malaria"),(49.1,""),(49.45,"*Still better"),(50.133,"*than nothing"),(50.867,""),(51.167,"So"),(51.467,"England"),
(51.9,"the Netherlands"),(52.45,"and France"),(53.1,"battled over the region"),(54.433,"and it was eventually"),(55.15,"divided"),(55.5,"into three territories"),(56.9,""),(57.567,"In the 19th century"),
(58.167,"after the wars"),(58.733,"of independence"),(59.567,"new countries"),(60.167,"began to form"),(60.967,"But French Guiana"),(61.7,"took a different path"),(62.767,"instead of becoming"),
(63.467,"independent"),(64.267,"France"),(64.667,"gradually made it"),(65.367,"part of the country"),(66.167,"and later"),(66.667,"it became"),(67.067,"an overseas region"),(68.0,"of France"),
(68.4,"where residents"),(69.1,"hold French citizenship"),(70.333,"use the euro"),(71.1,"and live"),(71.733,"under French law"),(73.1,"")]
ep.caps=[dict(start=a,end=b,text=x) for (a,x),(b,_) in zip(CAPT,CAPT[1:]) if x]
if __name__=="__main__": run(ep)
