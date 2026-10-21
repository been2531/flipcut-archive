"""REPLICA (copyright study, DO NOT UPLOAD): GeoGlobeTales 'Why France is in South America' (xAiHu447QUg), shot-for-shot.
Camera keys come from fit/views.json (land-mask view fitting of the original) + manual fixes in CAMFIX."""
import sys,os,json,math,numpy as np
sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
import gt, ggt_kit as K
K.make_lut_grade("ggt2","ggt",os.path.join(os.path.dirname(os.path.abspath(__file__)),"fit/lut_ggt2.json"))
if os.environ.get("RWIDE","1")!="0" and os.path.exists(f"{os.path.dirname(os.path.abspath(__file__))}/fit/lut_ggt3_world4.json"):    # pass 7: per-mosaic LUTs (gradefit3.py)
    gt.M.GRADES["ggt3"]=gt.M.GRADES["ggt2"]
    for _l in ("world4","atl5","europe6","sam6","guy8"): K.make_lut_grade(f"ggt3:{_l}","ggt",f"{os.path.dirname(os.path.abspath(__file__))}/fit/lut_ggt3_{_l}.json")
    for _l in ("world4","atl5","europe6","sam6","guy8"):              # leave-one-out variants ggt3-<layer> (that layer keeps the global ggt2 grade)
        gt.M.GRADES[f"ggt3-{_l}"]=gt.M.GRADES["ggt2"]
        for _m in ("world4","atl5","europe6","sam6","guy8"):
            if _m!=_l: gt.M.GRADES[f"ggt3-{_l}:{_m}"]=gt.M.GRADES[f"ggt3:{_m}"]
if "ggt3" in gt.M.GRADES:   # ggt3b = global ggt2 + only the guy8 LUT (leave-one-out: world4/atl5/europe6/sam6 LUTs raised gap2)
    gt.M.GRADES["ggt3b"]=gt.M.GRADES["ggt2"]; gt.M.GRADES["ggt3b:guy8"]=gt.M.GRADES["ggt3:guy8"]
gt.M.set_grade(os.environ.get("RGRADE","ggt3b" if "ggt3b" in gt.M.GRADES else "ggt2"))
if os.environ.get("RPRECLEAN","1")!="0" and hasattr(gt.M,"set_preclean"):   # destreak: chroma-deblock + sea-only smoothing before the LUT grade
    _pc=dict(chroma=4.0,sea=0.008,sea_px=40,dither=0.5,land_destripe=0.85)
    if os.environ.get("RLAND","bmng")=="bmng": _pc.update(land_src="bmng",land_match=float(os.environ.get("RLMATCH","1.0")),land_detail=float(os.environ.get("RLDETAIL","0.0")))   # pass 10: seam-free NASA Blue Marble NG land
    if os.environ.get("RLLAYERS","sam6+guy8")!="all": _pc.update(land_layers=os.environ.get("RLLAYERS","sam6+guy8"))   # pass 11: BMNG only on the seamed South America layers
    gt.M.set_preclean(_pc)
from gt import M,Cutout,Label,Glow,Pulse,Episode,run
HERE=os.path.dirname(os.path.abspath(__file__)); EP=f"{HERE}/ep"
from lines_def import L as LDEF, ITALIC
TM=json.load(open(f"{EP}/timing.json"))
K.set_captions("ggt",size=46)
_GF="/usr/share/fonts/truetype/sand-box/google/Playfair Display SC/PlayfairDisplaySC-Bold.ttf"
if os.environ.get("RFONT","pfd")=="pfd": K.set_serif(_GF,0.66,"/usr/share/fonts/truetype/sand-box/google/Playfair Display SC/PlayfairDisplaySC-Regular.ttf",0.74)   # fontfit/scores.json
PASS=os.environ.get("RPASS","1")
# ---------------------------------------------------------------- shapes
def fra(): return [r for r in M.BYISO["FRA"]["rings"] if np.asarray(r)[:,0].mean()>-10 and np.asarray(r)[:,1].mean()>40]
def fg():  return [r for r in M.BYISO["FRA"]["rings"] if -56<np.asarray(r)[:,0].mean()<-50]
def iso(*cs):
    out=[]
    for c in cs: out+= (fra() if c=="FRA" else (fg() if c=="GUF" else M.BYISO[c]["rings"]))
    return out
EUROPE=["ALB","AUT","BEL","BGR","BIH","BLR","CHE","CZE","DEU","DNK","ESP","EST","FIN","FRA","GBR","GRC","HRV","HUN","IRL","ISL","ITA","LTU","LUX","LVA","MDA","MKD","MNE","NLD","NOR","POL","PRT","ROU","SRB","SVK","SVN","SWE","UKR","KOS","RUS","AND","MCO","LIE","SMR"]
SA_SPAIN=["ARG","BOL","CHL","COL","ECU","PER","PRY","URY","VEN"]; SA_PORT=["BRA","GUY","SUR","GUF"]; SA_PORT2=["BRA"]   # from 41.3 the Guianas are unclaimed (beige) in the original
C=dict(spain=(172,98,23),port=(33,100,4),   # pass 6: measured orig fills (163,93,22)/(34,97,7) after our shading
       eublue=(9,81,125),fnavy=(28,58,110),eng=(158,0,3),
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
      [(7.5,6.9,47.8,2380),(8.7,8.2,47.0,1450),(11.45,8.3,47.0,1430),(12.0,-49.8,-4.5,1085)]+keys([12.5,13.0,13.5,14.0,14.5,15.0])+
      [(15.6,-27,6,460),(18.25,-27,5.5,475),(19.0,-50,-4,960),(19.79,-52,-4,1000)]),
 dict(t0=19.8,style="ggt",keys=[(19.8,-40,20,380),(21.9,-39.4,21.6,392)]+keys([22.5,23.0,23.5,24.0])+[(24.5,-1,46,1250),(25.3,-1,46,1250),(25.7,-10,48,600),(26.6,-10,48,610),(27.2,-1.5,43.8,1363),(29.0,-1.8,43.6,1363)]+keys([29.5,30.0,30.5,31.0,32.0,32.5,33.0,33.5,34.0])),
 dict(t0=34.6,style="ggt",keys=keys([35.0,36.0,36.5,37.5])+[(38.9,3.0,50.0,1250),(39.3,-45,-11,890),(41.29,-45.5,-11,930)]),
 dict(t0=41.3,style="ggt",keys=[(41.3,-55.5,5.5,4436)]+keys([42.0,42.5,43.0,43.5,44.0,44.5,45.0,46.0])+[(47.0,-59.5,-7,1100),(47.5,-54.3,2.2,5204),(48.6,-56.0,0.0,4870),(49.16,-51.8,4.4,4750)]),
 dict(t0=49.17,style="ggt",keys=[(49.17,-49,10.5,14000),(51.0,-49,10.5,13500),(51.5,-50,3,1900),(51.8,-54,0.5,1550),(53.2,-54.5,1.0,1600)]+keys([53.5])+[(54.2,-58.5,2.2,3858),(55.0,-55.8,5.3,3000)]+keys([56.0,56.5,57.0,57.5,58.0,58.5,59.0,59.5,60.0,60.5,61.0,61.5,62.0,62.5,63.0])),
 dict(t0=63.3,style="ggt",keys=[(63.3,-53.2,5.0,3700),(64.5,-53.2,5.0,3500),(65.0,-45,8,1800)]+keys([66.25,66.5,66.75])),
 dict(t0=67.0,style="sat",keys=keys([67.0,67.5,68.0,68.5,69.0,69.5,70.0])+[(70.5,-53.2,5.0,4600),(71.5,-53.1,4.4,6500),(72.5,-53.0,3.6,10400),(73.2,-53.0,3.6,10600)]),
]
# pass 7 (opt-in, RWIDE=0 disables): wide/establishing shots re-keyed from the per-frame registration of the original
# (widefit_run.py -> widekeys.py): lon/lat/scale every 0.25 s + camera roll (the original rotates its map up to ~25 deg)
ROLLK=[]
if os.environ.get("RWIDE","1")!="0" and os.path.exists(f"{HERE}/fit/wide_keys.json"):
    _WK=json.load(open(f"{HERE}/fit/wide_keys.json")); _cuts=[sh["t0"] for sh in CAM]
    for a_,b_ in [r_ for r_ in _WK["runs"] if str(r_[0]) not in os.environ.get("WIDE_SKIP","69.75").split(",")]:   # WIDE_SKIP=start,... drops fitted runs
        fk=[k for k in _WK["keys"] if a_-1e-6<=k["t"]<=b_+1e-6]
        for i_,sh in enumerate(CAM):
            nx=CAM[i_+1]["t0"] if i_+1<len(CAM) else 1e9
            if sh["t0"]-1e-6<=a_<nx:
                sh["keys"]=[k for k in sh["keys"] if not (a_-0.12<=k[0]<=b_+0.12)]+[(k["t"],k["lon"],k["lat"],k["s"]) for k in fk]
                lo_=max(sh["t0"],a_-0.4); hi_=min(nx-1e-3,b_+0.4)
                ROLLK+=[(lo_,0.0 if lo_<a_-1e-3 else fk[0]["roll"])]+[(k["t"],k["roll"]) for k in fk]+[(hi_,0.0 if hi_>b_+1e-3 else fk[-1]["roll"])]
                if hi_>=nx-2e-3: ROLLK.append((nx,0.0))
    ROLLK=sorted(ROLLK)
cam=K.KeyCam(CAM)
cam.bind(type("TL",(),{"total":73.2})())
def G(t,xf,yf):
    """geo point under screen fraction (xf,yf) at time t (our camera) — used to place elements where the original shows them"""
    cx,cy,s_=cam.view(t); rl=math.radians(K._gkeys(ROLLK,t)) if ROLLK else 0.0
    dx,dy=xf*M.W-M.W/2,yf*M.H-M.CY; dx,dy=dx*math.cos(rl)+dy*math.sin(rl),-dx*math.sin(rl)+dy*math.cos(rl)   # undo the camera roll
    x=cx+dx/s_; y=cy-dy/s_
    return (math.degrees(x),math.degrees(2*math.atan(math.exp(y))-math.pi/2))
# ---------------------------------------------------------------- actors (pass 5: sizes/positions measured on the original, see qc/)
WIDE7=os.environ.get("RWIDE","1")!="0"
A=[]
AFS=float(os.environ.get("AFS","1.0"))    # opt-in shot-A label scale (QC size refs from the original say 1.0)
def cut(t0,t1,shape,flagname,lab=None,size=52,**kw):
    if WIDE7 and t1<=11.5 and lab: size=round(size*AFS)
    if WIDE7 and t1<=11.5: kw.setdefault("lift",float(os.environ.get("ALIFT","55"))); kw.setdefault("scale",float(os.environ.get("ASCALE","1.0")))   # shot A: orig flags float ~50 px above the map, ~6% larger
    kw.setdefault("lift",6 if WIDE7 else 10); kw.setdefault("thick",4 if WIDE7 else 9);
    if WIDE7: kw.setdefault("tex_tint",(0.87,0.84,0.72,0.15)); kw.setdefault("edge_w",3.0); kw.setdefault("edge_a",0.8); kw.setdefault("label_late",True)   # GGT: muted warm flags, thin edge
    kw.setdefault("tex_fit","stretch"); kw.setdefault("label_tf",K._tf("Roboto",800)); kw.setdefault("label_track",0.0); A.append(Cutout(t0,t1,shape,tex=F(flagname),label=(lab,size) if lab else None,**kw))
LBL=dict(tf=K._tf("Roboto",800),track=0.0)
# SHOT A — satellite: France and its land borders (labels: orig 38–46 px tall, white Roboto 800, thin leaders when offset)
cut(1.0,19.8,fra(),"Flag_of_France","France",47)
cut(2.96,11.4,iso("ESP"),"Flag_of_Spain","Spain",44)
cut(3.54,11.4,iso("BEL"),"Flag_of_Belgium","Belgium",36,label_dxy=(0,-14),label_leader=(0.5,0.5))
cut(4.2,11.4,iso("DEU"),"Flag_of_Germany","Germany",42)
cut(4.86,11.4,iso("CHE"),"Flag_of_Switzerland","Switzerland",48,label_leader=(0.6,0.5))
cut(5.58,11.4,iso("ITA"),"Flag_of_Italy","Italy",46,label_dxy=(40,60))
for t0,c,nm,ll,off in [(6.54,"AND","Andorra",(1.55,42.5),(0,62)),(7.32,"LUX","Luxembourg",(6.1,49.75),(0,72)),(7.94,"MCO","Monaco",(7.42,43.75),(0,74))]:
    A.append(Pulse(t0,11.2,ll,col=(255,200,60),maxr=6,speed=1.4)); A.append(Label(t0,11.2,nm,ll,size=round((38 if nm=="Luxembourg" else 44)*(AFS if WIDE7 else 1)),off=off,leader=ll,**LBL))
A.append(Label(8.86,11.4,"Suriname",("scr",0.22,0.62),size=40,**LBL)); A.append(Label(9.46,11.4,"Brazil",("scr",0.2,0.665),size=40,**LBL))
cut(11.9,13.3,iso("BRA"),"Flag_of_Brazil","Brazil",50,lift=8)
cut(12.0,13.3,iso("SUR"),"Flag_of_Suriname","Suriname",44,label_dxy=(-60,-70),label_leader=(0.5,0.5))
cut(12.25,19.8,fg(),"Flag_of_France")
A.append(Label(13.9,15.2,"French Guiana",(-53.1,6.6),size=44,**LBL))
A.append(Label(15.4,18.15,"French Guiana",(-53.1,4.0),size=36,off=(-120,-60),leader=(-53.1,4.4),**LBL))
A.append(K.OpenRing(14.0,14.85,(-53.2,4.0),r=150))
A.append(K.DashMeasure(15.9,18.15,(-53,4.5),(2.5,46.8),"4,225 mi","6,800 km",grow=0.6,size=40,lab_u=0.45,col=(255,255,255)))
A.append(K.Dim(18.35,19.8,0.62))
A.append(K.GStamp(18.35,19.8,"COLONIALISM",pos=("scr",0.5,0.45),size=100,rot=-11))
# SHOT B — history map
A.append(K.YearText(19.76,22.05,"1493",[(19.76,"scr",0.5,0.50),(21.85,"scr",0.5,0.50),(22.05,"scr",0.47,0.49)],[(19.76,340),(21.85,318),(22.05,420)],alpha=[(21.82,1.0),(22.02,0.0)],bold=0.022))
A.append(K.Icon(20.8,25.3,"columbus2",[(20.8,"scr",0.45,0.385),(21.9,"scr",0.45,0.385),(22.6,"scr",0.47,0.43),(23.0,"scr",0.42,0.43),(24.25,"scr",0.31,0.44)],size=56,sound="popb"))
A.append(K.Icon(23.2,25.3,"galleon2",[(23.2,"scr",-0.16,0.47),(24.25,"scr",0.21,0.465)],size=115,sound="whoosh",bob=2))
A.append(K.Terr(23.47,26.75,iso(*EUROPE),col=C["eublue"],ow=0))
A.append(K.Face(25.5,26.75,("scr",0.6,0.41),size=115))
A.append(K.Terr(26.8,34.6,iso("PRT"),col=C["port"],ow=2)); A.append(K.Terr(27.3,34.6,iso("ESP"),col=C["spain"],ow=2))
A.append(K.Icon(27.6,31.5,"caravel2",[(27.6,-13,43),(29.2,-14,41.5),(30.6,-52,11)],size=90,sound="popb",ikw=dict(flagname="Flag_of_Spain")))
A.append(K.Icon(27.9,31.5,"caravel2",[(27.9,-15.5,38.5),(29.2,-16.5,37),(30.6,-48,6)],size=90,sound="popb",ikw=dict(flagname="Flag_of_Portugal")))
A.append(K.Terr(32.0,34.6,iso(*SA_SPAIN),col=C["spain"],ow=2,appear="wipe",dur=0.4,fill_from=(0.2,0.4)))
A.append(K.Terr(32.06,34.6,iso(*SA_PORT),col=C["port"],ow=2,appear="wipe",dur=0.4,fill_from=(0.8,0.4)))
A.append(K.FlagChar(32.4,34.6,"Flag_of_Spain",G(33.0,0.45,0.45),size=86,sound="tick")); A.append(K.FlagChar(32.5,34.6,"Flag_of_Portugal",G(33.0,0.61,0.45),size=86,sound="tick"))
A.append(K.Icon(32.3,34.6,"galleon2",G(33.0,0.43,0.245),size=40,sound=None,bob=1)); A.append(K.Icon(32.4,34.6,"galleon2",G(33.0,0.70,0.32),size=40,sound=None,bob=1))
# SHOT C — Europe: 'Hey, I want in too' (characters ~0.19–0.2 W wide in the original; England not filled)
A.append(K.Terr(34.6,39.2,iso("FRA"),col=C["fnavy"],ow=2)); A.append(K.Terr(34.6,39.2,iso("ESP"),col=C["spain"],ow=2)); A.append(K.Terr(34.6,39.2,iso("PRT"),col=C["port"],ow=2))
A.append(K.FlagChar(34.9,39.2,"Flag_of_France",G(37.9,0.48,0.535),size=200,face="talk",arms=True))
A.append(K.FlagChar(36.45,39.2,"Flag_of_England",G(37.9,0.36,0.385),size=200,face="eyes",arms=True))
A.append(K.FlagChar(37.3,39.2,"Flag_of_the_Netherlands",G(37.9,0.58,0.40),size=190,face="angry",arms=True))
A.append(K.Terr(39.25,41.3,iso(*SA_SPAIN),col=C["spain"],ow=2)); A.append(K.Terr(39.25,41.3,iso(*SA_PORT),col=C["port"],ow=2))
A.append(K.Terr(41.3,49.17,iso(*SA_SPAIN),col=C["spain"],ow=2.4)); A.append(K.Terr(41.3,49.17,iso(*SA_PORT2),col=C["port"],ow=2.4))   # restored (lost in pass-5 rebuild)
A.append(K.Icon(39.3,41.3,"reserved",G(40.5,0.22,0.37),size=95,sound="stamp")); A.append(K.Icon(39.5,41.3,"reserved",G(40.5,0.46,0.475),size=95,sound="stamp"))
A.append(K.FlagChar(39.3,41.3,"Flag_of_Spain",G(40.5,0.27,0.46),size=125,face="angry",sound=None)); A.append(K.FlagChar(39.3,41.3,"Flag_of_Portugal",G(40.5,0.51,0.555),size=125,face="angry",sound=None))
for i,(fl,xy) in enumerate([("Flag_of_England",(0.62,0.40)),("Flag_of_the_Netherlands",(0.73,0.47)),("Flag_of_France",(0.66,0.56))]):
    A.append(K.FlagChar(39.9+0.2*i,41.3,fl,G(40.5,*xy),size=105,face="eyes",hat="party"))
# SHOT D — northern coast (PORTUGAL / SPAIN printed on the map: geo-anchored, grow with zoom like the original)
PORT=(-56.9,-6.75); SPN=(-68.0,-12.5); SREF=871
A.append(K.SerifText(42.42,42.6,"PORTUGAL",(-56.9,-3.8),size=22,rot=0,scale_ref=SREF,scale_pow=0.8)); A.append(K.SerifText(43.9,46.2,"PORTUGAL",(-56.9,-7.2),size=22,scale_ref=SREF,scale_pow=0.8)); A.append(K.SerifText(47.6,49.17,"PORTUGAL",(-56.9,-7.2),size=22,scale_ref=SREF,scale_pow=0.8)); A.append(K.SerifText(42.6,49.17,"SPAIN",SPN,size=20,rot=0,scale_ref=SREF,scale_pow=0.8))
A.append(K.Icon(45.12,47.4,"temple_x",("scr",0.20,0.37),size=150,sound="popb")); A.append(K.Icon(46.16,47.4,"gold_x",("scr",0.385,0.37),size=150,sound="popb"))
A.append(K.Icon(47.06,49.17,"jungle",("scr",0.48,0.42),size=195,sound="popb",bob=0))
for i,(x,y) in enumerate([(0.40,0.245),(0.73,0.25),(0.60,0.385)]):
    A.append(K.Icon(48.0+0.15*i,49.17,"mosquito2",[(48.0,"scr",x-0.03,y+0.01),(49.2,"scr",x+0.03,y-0.01)],size=58,sound="tick",flip=i==1))
# SHOT E — 'Still better than nothing'
A.append(K.FlagChar(49.17,51.5,"Flag_of_England",("scr",0.5,0.43),size=330,face="sad",arms=True,sound="boop"))
# SHOT F — battle, three Guianas, independence
A.append(K.Terr(51.25,63.3,iso(*SA_SPAIN),col=C["spain"],ow=2.4)); A.append(K.Terr(51.25,59.6,iso(*SA_PORT2),col=C["port"],ow=2.4))
A.append(K.SerifText(51.25,53.35,"PORTUGAL",[(53.4,-56.9,-2.1),(54.0,-56.9,-3.4)],size=22,pop=False,scale_ref=SREF,scale_pow=0.8)); A.append(K.SerifText(54.75,57.45,"PORTUGAL",(-56.9,-10.2),size=22,scale_ref=SREF,scale_pow=0.8)); A.append(K.SerifText(58.2,59.6,"PORTUGAL",(-56.9,-10.2),size=22,scale_ref=SREF,scale_pow=0.8)); A.append(K.SerifText(51.25,53.4,"SPAIN",SPN,size=20,pop=False,scale_ref=SREF,scale_pow=0.8)); A.append(K.SerifText(55.8,59.6,"SPAIN",(-66.0,-10.5),size=20,scale_ref=SREF,scale_pow=0.8))
BT=[(51.56,"Flag_of_England",(-0.1,0.30),(0.45,0.40),(0.60,0.46),175,"eyes"),(52.02,"Flag_of_the_Netherlands",(1.1,0.30),(0.62,0.38),(0.43,0.36),120,"angry"),(52.7,"Flag_of_France",(1.1,0.46),(0.70,0.44),(0.58,0.49),140,"angry")]
for i,(t0,fl,a,b,c_,sz,fc) in enumerate(BT):   # pass 6: screen-anchored, the 53.2-54.2 zoom no longer flings them
    A.append(K.FlagChar(t0,55.3,fl,[(t0,"scr",*a),(t0+0.5,"scr",*b),(53.5,"scr",*b),(53.75,"scr",*c_)],size=sz,face=fc,arms=i==0,rot=[(53.5,0),(53.75,-14+14*i)]))
A.append(K.Icon(53.55,55.3,"dust2",G(54.2,0.47,0.47),size=125,sound="thud"))
A.append(K.Terr(55.2,59.6,iso("GUY"),col=C["britg"],ow=2)); A.append(K.Terr(55.4,59.6,iso("SUR"),col=C["dutchg"],ow=2)); A.append(K.Terr(55.6,63.3,iso("GUF"),col=C["frg"],ow=2))
A.append(K.SerifText(55.9,57.75,"BRITISH GUIANA",G(56.8,0.32,0.345),size=46,rot=-3,leader=(-59,6)))
A.append(K.SerifText(56.05,57.9,"DUTCH GUIANA",G(56.8,0.475,0.385),size=46,rot=2,leader=(-55.8,4.6)))
A.append(K.SerifText(56.2,57.9,"FRENCH GUIANA",G(56.8,0.62,0.43),size=46,rot=14,leader=(-53,4.4)))
IND=[(59.7,["COL","VEN","ECU","PAN"],"gcol","GRAN\nCOLOMBIA",G(60.8,0.25,0.275),56),(59.85,["BRA","URY"],"ebra","EMPIRE\nOF BRAZIL",G(60.8,0.68,0.42),52),(60.0,["PER"],"peru","PERU",G(60.8,0.30,0.445),58),
     (60.1,["BOL"],"bol",None,None,0),(60.2,["CHL"],"chl",None,None,0),(60.3,["ARG"],"arg","UNITED\nPROVINCES",G(60.8,0.34,0.605),48),(60.4,["PRY"],"pry",None,None,0)]
for t0,cs,cc,lab,ll,sz in IND:
    A.append(K.Terr(t0,63.3,iso(*cs),col=C[cc],ow=2))
    if lab: A.append(K.SerifText(t0+0.15,63.3,lab,ll,size=sz))
A.append(K.Terr(59.6,63.3,iso("GUY"),col=C["britg"],ow=2)); A.append(K.Terr(59.6,63.3,iso("SUR"),col=C["dutchg"],ow=2))
# SHOT G — 'Instead of becoming independent'
A.append(K.Terr(64.25,67.0,iso("GUF"),col=C["fnavy"],ow=0)); A.append(K.Terr(65.3,67.0,iso("FRA"),col=C["fnavy"],ow=0))
A.append(K.Icon(63.35,64.9,"fists",[(63.35,-53.2,7.0),(63.6,-53.2,6.2)],size=165,sound="popb"))
A.append(K.OpenRing(63.55,64.9,(-53.2,5.0),r=150,col=(255,255,255),w=7,gap=0))
A.append(Glow(65.2,67.0,line=[(-53,4.2),(-52,20),(-40,36),(-20,46),(2.3,46.7)],col=(70,140,255),rim=(230,240,255),width=5,draw=1.2))
# SHOT H — satellite: overseas region
A.append(Cutout(67.0,73.4,fg(),col=C["fgblue"],lift=float(os.environ.get("HLIFT","20")) if WIDE7 else 6,thick=6,popin=False,wave=False,**({"scale":[(67.0,float(os.environ.get("HSCALE","1.0"))),(72.05,float(os.environ.get("HSCALE","1.0"))),(72.3,1.0)]} if WIDE7 else {})))   # WIDE7: orig shot-H piece ~1.45x the map
A.append(K.BigTag(67.5,69.4,"Region of France",("scr",0.5,0.33),(-53.0,4.6),size=80,grow=[(67.5,1.0),(69.0,1.25)]))
A.append(K.Icon(69.62,73.4,"passport2",("scr",0.35,0.38),size=128,sound="popb",rot=-8))
A.append(K.Icon(70.6,73.4,"euro2",("scr",0.64,0.37),size=115,sound="ding"))
A.append(K.Icon(71.86,73.4,"baguette",("scr",0.55,0.50),size=150,sound="whoosh",rot=-10))
# ---------------------------------------------------------------- QC size references: on-screen extent of the matching element in the ORIGINAL
# (px at 1080x1920, measured on qc/measure_*.jpg and gridded original frames; 'h' = bbox height, 'w' = bbox width). QC flags ours outside ±10 %.
def _find(cls,key=None,t0=None):
    for a in A:
        if type(a).__name__!=cls: continue
        k=getattr(a,"txt",None) or getattr(a,"name",None) or getattr(a,"flagname",None) or (a.label[0] if getattr(a,"label",None) else None)
        if (key is None or k==key) and (t0 is None or abs(a.t0r-t0)<0.02): return a
REF=[("Cutout","France",None,"h",38),("Cutout","Spain",None,"h",42),("Cutout","Belgium",None,"h",38),("Cutout","Germany",None,"h",40),("Cutout","Switzerland",None,"h",44),
     ("Cutout","Italy",None,"h",46),("Label","Andorra",None,"h",38),("Label","Luxembourg",None,"h",38),("Label","Monaco",None,"h",38),("Label","Suriname",None,"h",34),
     ("Label","Brazil",None,"h",34),("Label","French Guiana",13.9,"h",38),("YearText","1493",None,"h",226),
     ("FlagChar","Spain",32.4,"w",94),("FlagChar","Portugal",32.5,"w",94),("FlagChar","France",34.9,"w",210),("FlagChar","England",36.45,"w",210),("FlagChar","Netherlands",37.3,"w",200),
     ("Icon","reserved",39.3,"w",160),("Icon","reserved",39.5,"w",160),("FlagChar","Spain",39.3,"w",135),("FlagChar","Portugal",39.3,"w",135),
     ("FlagChar","England",39.9,"w",112),("FlagChar","Netherlands",40.1,"w",112),("FlagChar","France",40.3,"w",112),
     ("Icon","temple_x",None,"w",300),("Icon","gold_x",None,"w",300),("Icon","jungle",None,"w",520),("FlagChar","England",49.17,"w",340),
     ("FlagChar","England",51.56,"w",185),("FlagChar","Netherlands",52.02,"w",128),("FlagChar","France",52.7,"w",160),("Icon","dust2",None,"w",300),
     ("Icon","columbus2",None,"h",130),("Icon","galleon2",23.2,"w",300),("Icon","caravel2",27.6,"w",230),("Icon","fists",None,"h",230),
     ("Icon","passport2",None,"w",190),("Icon","euro2",None,"h",230),("Icon","baguette",None,"w",490),("Face",None,None,"w",250)]
for cls,key,t0,dim,px in REF:
    a=_find(cls,key,t0)
    if a is not None: a.ref=dict(px=px*(1.4 if getattr(a,"arms",False) else 1.0),dim=dim,t0=a.t0r+0.6,t1=(a.t1r if a.t1r else a.t0r+2)-0.3)   # hold state only (exit anims shrink)
# ---------------------------------------------------------------- captions (GGT chunks; '*' = italic speech)
CAPS={k:[("*"+c if k in ITALIC else c) for c in ch] for k,_,_,_,ch in LDEF}
gt.cap_chunks=lambda caps,maxw=5: caps
# globe camera mode (opt-in, RGLOBE=0 disables): curvature keys g(t) for the wide satellite shots; g eases to 0 for the flat zooms
GK=json.loads(os.environ["RGLOBEK"]) if os.environ.get("RGLOBEK") else [] if (os.environ.get("RWIDE","1")!="0" and os.path.exists(f"{HERE}/fit/wide_keys.json")) else [(0.0,0.15),(0.6,0.0),(15.4,0.0),(15.6,0.15),(18.25,0.15),(19.0,0.1),(19.75,0.0),(66.99,0.0),(67.0,0.15),(67.6,0.1),(68.4,0.0)]   # subtle: landmark fit (6 pts @16.5) gives ~126 px rms for every g, i.e. the original is not a clean globe; keep the frame filled (no disc)
Ep=K.GlobeEpisode if os.environ.get("RGLOBE","1")!="0" else Episode
ep=Ep("replica_DO_NOT_UPLOAD",EP,[("world4",0,0,0),("atl5",0,0,0.02),("europe6",1300,2100,0.04),("sam6",1300,2100,0.04),("guy8",3800,6500,0.04)],cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/lib3/curious-kitten.mp3",start=54.0,tempo=0.9665,db=-17,duck=-4,mixer="v2",seed=3,beat_snap=False),
    gaps=TM["gaps"],head=TM["head"],tail=TM["tail"],flashes=[(22.0,0.25),(19.8,0.2)],vign=0.25,auto_flash=False,build_dir="build",**({"globe":GK,"roll":ROLLK} if Ep is not Episode else {}))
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
if os.environ.get("RCAPFIX","1")!="0" and os.path.exists(f"{HERE}/fit/capfix.json"):   # pass 6: caption onsets re-timed (capfix.py)
    _cf=json.load(open(f"{HERE}/fit/capfix.json")); _ct=[]
    for i,(a,x) in enumerate(CAPT):
        a2=_cf.get(f"{a:.3f}",a); lo=_ct[-1][0]+0.2 if _ct else 0.0; hi=CAPT[i+1][0]-0.15 if i+1<len(CAPT) else a2
        _ct.append((min(max(a2,lo),max(lo,hi)) if x else a,x))
    CAPT=_ct
ep.caps=[dict(start=a,end=b,text=x) for (a,x),(b,_) in zip(CAPT,CAPT[1:]) if x]
K.clip_to_shots(A,cam)
_SM=f"{HERE}/fit/sfxmatch.json"
if os.path.exists(_SM) and not os.environ.get("NOSFXMATCH"):      # opt-in: SFX variant + onset matched to the original (sfxmatch.py)
    _SMD=json.load(open(_SM)); _sfx0=ep.sfx
    def _sfx():
        out=[]
        for t_,n_,d_ in _sfx0():
            m_=_SMD.get(f"{t_:.3f}|{n_}")
            out.append([m_[0],m_[1],d_] if m_ else [t_,n_,d_])
        return sorted(out)
    ep.sfx=_sfx
_PL=f"{HERE}/qc/placement.json"
if os.path.exists(_PL) and os.environ.get("NOPLACE")!="1":
    import qc_kit as _Q
    _PLD=json.load(open(_PL))
    for i_,a_ in enumerate(A):
        k_=_Q.name(i_,a_).split(":",1)[1]+f"@{a_.t0r}"
        if k_ in _PLD: a_.kw["label_dxy" if type(a_).__name__=="Cutout" else "off"]=tuple(_PLD[k_])
if __name__=="__main__": run(ep)
