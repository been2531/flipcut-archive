import sys,os; sys.dont_write_bytecode=True; sys.path.insert(0,'/workspace/next6/eng_test/ggt_template')  # keep ggt_template clean (== git head)
from engine import *
import engine as E
import anim as AN
HERE=os.path.dirname(os.path.abspath(__file__))
TL,TOTAL=setup(HERE,extra={'L03':0.2,'L04':0.2,'L08':0.2,'L11':0.2,'L13':0.2})
RED=(245,40,50); GRN=(40,200,70); YEL=(255,224,40)
esp=rings('ESP',lambda r:min(p[1] for p in r)>34); mar=rings('MAR')
_inbox=lambda r,c: min(p[0] for p in r)<=c[0]<=max(p[0] for p in r) and min(p[1] for p in r)<=c[1]<=max(p[1] for p in r)
ESPM=[r for r in esp if max(p[1] for p in r)>36.0]
F=[fill_spec('ESP',ESPM,flag='spain_flag.png'),fill_spec('MAR',mar,flag='morocco_flag.png'),   # why type: not the oddity -> no static fill (satellite visible)
   fill_spec('CEU_noclip',[r for r in esp if _inbox(r,(-5.33,35.89))],col=RED,odd=True),fill_spec('MEL_noclip',[r for r in esp if _inbox(r,(-2.94,35.295))],col=RED,odd=True)]   # oddity = the two exclaves (glow)
bm_mosaic('ggt_bm_spain',-14,26,4,45.6)
G['LAYERS']=[build_layer(n,F,G['WK']) for n in ('ggt_bm_spain','gib10_hr','mel10_s2','gib13_hr','mel13_s2')]
CE=(-5.33,35.89); ME=(-2.94,35.295)
# t916u: what each city beat is about (anchor + real-world extent) -- the director frames it; no camera keys in the scene
# ---------------- L01-L02 hero (frame 0 = cover): v9 spain-africa look
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
hb=end('L02')+0.1; HA=0.75   # hero labels pop once the fly-in lands
CountryFill(ESPM,0,hb,line='L01',flag=HERE+'/props/spain_flag.png',mode='fade',txt='esp_flag'); CountryFill(mar,0,hb,line='L01',flag=HERE+'/props/morocco_flag.png',mode='fade',txt='mar_flag')   # intro = who-vs-who -> flags
Badge('spain_flag.png',geo(-4,40),HA,hb,dy=-100)   # t875u: flag fill + badge name the country; text labels = the 2 cities
Badge('morocco_flag.png',geo(-6,34.0),wi('L01','morocco')-0.05,hb,dx=-270,dy=-73)   # round 2: staged on 'Morocco's'
Loop(geo(-5.45,36.0),wi('L01','africa')-0.05,hb,70)   # round 2: stage on 'Africa' -- ring on the strait between the continents   # t902u: hook push-in insert moves the anchor toward the subtitles (CAPGAP)
for (lo,la),nm,dx,dy in [(CE,'Ceuta',-90,80),(ME,'Melilla',90,80)]:
    Loop(geo(lo,la),HA,hb,62)   # t892u: the ring marks the city (no dot under the label)
    Label(nm,geo(lo,la),wi('L02',nm.lower())-0.05,hb,56,dx=dx,dy=dy)   # round 2: name lands on its spoken word (rings mark the cities from the hero)
    Arrow(('geo',lo,la),('geo',lo,la),0,0)  # placeholder removed below
EL[:]=[e for e in EL if not (e['kind']=='arrow' and e['p0']==e['p1'])]
class GeoOff: pass
def Arr(lo,la,dx0,dy0,dx1,dy1,a,b,col=(255,255,255)):
    EL.append(dict(kind='arrow2',lo=lo,la=la,d0=(dx0,dy0),d1=(dx1,dy1),a=a,b=b,col=col))
# t892u: the label->city arrows were leader lines in disguise; the labels now sit against the rings
Prop('raw_castle.jpg',geo(*ME),wi('L02','story')-0.05,hb,190,0,dx=160,dy=-170)   # round 2: stage on 'story' (the old fortress)
CountUp(0,500,'{:.0f}+ YEARS',on('raw_castle.jpg',wi('L02','five')),wi('L02','five')-0.05,hb,dur=0.7,size=62,col=YEL); AN.A[-1]['dy']=-150   # round 2: stage on 'five hundred years'
Label('2 AFRICAN CITIES',geo(-5.5,37.6),0,hb,62,YEL)   # t892u: sits on Spain's flag fill (the owner), no floating text
Label('WHY IS IT LIKE THAT? · PART 2',scr(540,150),0,2.4,38)   # t893u: 7 words need 2.35 s (CHROME limit 2.5 s)
# ---------------- L03 Melilla 1497
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
a3=beg('L03')+0.8; e3=end('L03')+0.1; Whip(beg('L03')+0.35)
Label('MELILLA',geo(*ME),a3+0.25,e3,64,dy=-15); Badge('spain_flag.png',on('MELILLA',a3+0.25),a3+0.35,e3,dy=-140)  # after cam settle; avoid pop CUT   # t892u: one stack on the city
YearTicker([(a3,1497)],on('MELILLA',a3),a3+0.05,e3,size=70); AN.A[-1]['dy']=-100   # t892u: fused on top of the city label
# t893u: SPAIN label dropped (the flag badge says it; keeps <= 3 texts so MELILLA is not evicted at once)
Prop('raw_castle.jpg',geo(*ME),wi('L03','1497')-0.05,e3,230,dx=-260)   # round 2: the fortress on '1497'
CountryFill([r for r in esp if _inbox(r,ME)],wi('L03','spanish')-0.05,e3,line='L03',flag=HERE+'/props/spain_flag.png',mode='fade',txt='melilla_spain')   # round 2: stage on 'stayed SPANISH' (GGT flag fill)   # t885u: the fortress sits on Melilla
# t893u: MOROCCO label dropped here (not narrated in L03)
# ---------------- L04 Ceuta 1415 / 1580
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
a4=beg('L04')+0.85; e4=end('L04')+0.6   # t916u: 1580 lands at the line end; hold texts >0.8 s past the ticker flip (CHURN)
Label('CEUTA',geo(*CE),a4+0.35,e4,64,dy=-15); YearTicker([(a4+0.4,1415),(wi('L04','1580')-0.05,1580)],on('CEUTA',a4+0.35),a4+0.4,e4,size=70); AN.A[-1]['dy']=-100
Badge('portugal_flag.png',geo(*CE),wi('L04','portugal')-0.1,wi('L04','spain')-0.1,dx=-150,dy=190)
CountryFill([r for r in esp if _inbox(r,CE)],wi('L04','portugal')-0.1,wi('L04','spain')-0.1,line='L04',flag=HERE+'/props/portugal_flag.png',mode='fade',txt='ceuta_portugal')   # 1415-1580 Ceuta = Portugal
Badge('spain_flag.png',geo(*CE),wi('L04','spain')-0.1,e4,dx=-150,dy=260)
Label('GIBRALTAR STRAIT',geo(CE[0]+0.02,CE[1]+0.06),wi('L04','then')-0.05,e4,48)   # round 2: second stage of the Ceuta beat
# ---------------- L05 1956 independence (wide)
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
a5=beg('L05')+1.0; e5=end('L06')+0.1; e5c=end('L05')+0.15   # t916u: city labels end before L06 text stages
Badge('morocco_flag.png',geo(-5.6,34.0),a5+0.1,e5c,dy=-180)
Label('INDEPENDENT 1956',geo(-5.6,34.0),wi('L05','1956')-0.1,e5c,58,YEL,dx=120,dy=-60)
for (lo,la),nm,dx in [(CE,'CEUTA',-30),(ME,'MELILLA',40)]:
    Label(nm,geo(lo,la),wi('L05','both'),e5c,48,dx=dx,dy=-95)   # t916u: no dual loops (WIDE_CLIP on follow-zoom)
# L06 staged: AUTONOMOUS then IN THE EU (never with CEUTA+MELILLA+1956) — max 3 labels
Label('AUTONOMOUS',geo(*CE),wi('L06','autonomous')-0.05,wi('L06','part',1)-0.2,52,(160,220,255),dy=-90)   # t916u: geo anchor (CEUTA label already exited)
# ---------------- L06 Spain + EU
Badge('spain_flag.png',geo(*CE),wi('L06','spain')-0.1,wi('L06','european')-0.15,d=80,dx=-60,dy=-180)
Badge('eu_flag.png',geo(*CE),wi('L06','part',1)-0.15,wi('L06','european')-0.15,d=80,dx=50,dy=-180)
Label('IN THE EU',on('badge:eu_flag.png',wi('L06','part',1)-0.15),wi('L06','part',1)-0.1,wi('L06','european')-0.15,62,YEL,dx=40,dy=-80)
# t916u: Melilla EU badges dropped on L06 (WIDE_CLIP vs Ceuta close-up); L07 fence beat covers Melilla
# ---------------- L07 fences (Melilla close)
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
a7=beg('L07')+0.9; e7=end('L07')+0.1
Label('6 M FENCES',on('raw_fence.jpg'),wi('L07','six')-0.15,e7,70,YEL,dx=-150,dy=-170)
Prop('raw_fence.jpg',scr(820,1100),wi('L07','fences')-0.2,e7,300)
Label('MELILLA',geo(*ME),a7,e7,64,dx=40,dy=-75); Label('MOROCCO',geo(ME[0]-0.034,ME[1]-0.012),a7+0.2,e7,52)  # was a screen anchor that sat on Spanish Melilla (ghost label)
# ---------------- L08-L09 Ceuta tiny vs Manhattan
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
a8=beg('L08')+0.8; e9=end('L09')+0.4; Flash(beg('L08')+0.05)
CEU=[r for r in esp if min(p[0] for p in r)<=CE[0]<=max(p[0] for p in r) and min(p[1] for p in r)<=CE[1]<=max(p[1] for p in r)]
CountryFill(CEU,wi('L08','tiny')-0.1,e9,line='L08',col=RED,odd=True,txt='ceuta_size'); OutlineDraw(CEU,wi('L08','tiny')-0.15,e9,(255,230,120),dur=0.8,width=6)
Label('CEUTA',geo(*CE),a8,e9,64,dy=-75); Badge('spain_flag.png',geo(*CE),a8+0.1,e9,d=80,dx=-205,dy=-75)
CountUp(0,18.5,'{:.1f} km²',geo(*CE),wi('L08','eighteen')-0.05,e9,dur=0.9,size=66,col=YEL)['dx']=40
A_=AN.A[-1]; A_['dy']=80
import shapefile
s=shapefile.Reader('/tmp/cb_county/cb_2023_us_county_500k'); fl=[f[0] for f in s.fields[1:]]
for sr in s.iterShapeRecords():
    if dict(zip(fl,sr.record))['GEOID']=='36061':
        p=sr.shape.points; pa=list(sr.shape.parts)+[len(p)]; mr=max([p[pa[i]:pa[i+1]] for i in range(len(pa)-1)],key=len)
MAN=km_rings([mr]); ta=wi('L09','drop')
Shape(MAN,geo(-5.465,35.76),ta,e9,(40,110,255),110); EL[-1]['drop']=0.55   # t893u: the separate MANHATTAN tag (0.7 s) is gone; '= 1/3 OF MANHATTAN' names it
Label('= 1/3 OF MANHATTAN',geo(-5.465,35.76),wi('L09','third')-0.1,e9,58,YEL,dx=130,dy=75)
Prop('raw_taxi.jpg',scr(852,960),wi('L09','york')-0.1,e9,240)
# ---------------- L10 Melilla 12 km2, 80k+
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
a10=beg('L10')+0.9; e10=end('L10')+0.1
Label('MELILLA',geo(*ME),a10,min(e10,end('L10')+0.05),70,dy=-20)  # t899u: no flag badge on extreme close-up (was CUT off-frame)
CountUp(0,12,'{:.0f} km²',on('MELILLA',a10),wi('L10','twelve')-0.05,e10,dur=0.8,size=84,col=YEL); AN.A[-1]['dy']=105
CountUp(0,80000,'{:,.0f}+ PEOPLE',on('MELILLA',a10),wi('L10','eighty')-0.05,e10,dur=1.0,size=62,col=(255,255,255)); AN.A[-1]['dy']=100   # replaces 12 km2 in place (1 big number)
# ---------------- L11-L12 claims (wide)
Flash(end('L10')+0.2)   # (camera removed: director t916u)
a11=beg('L11')+0.9; e12=end('L12')+0.1
Label('MOROCCO',geo(-5.4,33.5),a11,e12,76,dx=60,dy=-60); Badge('morocco_flag.png',geo(-5.4,33.5),a11+0.1,e12,dx=365,dy=-60)
# t916u: dropped MOROCCO OURS label (LLINE/LDIST vs claims arrows); MOROCCO name carries the beat
for (lo,la) in (CE,ME): Loop(geo(lo,la),beg('L12'),e12,56)   # t916u: after L11 wide Morocco frame (WIDE_CLIP)
EL.append(dict(kind='arrow2',lo=-5.4,la=33.5,d0=(-60,-150),d1=(0,0),a=0,b=0,col=YEL))
CountryFill(mar,wi('L11','morocco')-0.05,e12,line='L11',flag=HERE+'/props/morocco_flag.png',txt='mar_flag')
CountryFill(ESPM,wi('L12','spain')-0.05,e12,line='L12',flag=HERE+'/props/spain_flag.png',txt='esp_flag')   # today's claims = who-vs-who -> flags
Loop(scr(180,420),wi('L12','spanish')-0.05,e12,82)   # round 2: stage on 'been SPANISH for centuries' -- ring on Spain's medallion
Badge('spain_flag.png',scr(180,420),beg('L11')+1.15,e12)  # screen-safe; avoids Melilla-zoom CUT   # t875u: the quote names Spain
Label('SPAIN: "ALWAYS OURS"',on('badge:spain_flag.png',beg('L11')+1.15),wi('L12','centuries')-0.25,e12,58,(255,170,170),dy=90,dx=30)   # t892u: hangs under Spain's badge
# ---------------- L13 back to hero
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
a13=beg('L13')+0.7; Z=TOTAL+1
Badge('spain_flag.png',geo(-4,40),a13,Z,dy=-100)
Badge('morocco_flag.png',geo(-6,34.0),a13,Z,dx=-270,dy=45)
for (lo,la),nm,dx,dy in [(CE,'Ceuta',-90,80),(ME,'Melilla',90,80)]:
    Loop(geo(lo,la),a13,Z,62); Label(nm,geo(lo,la),a13+0.1,Z,56,dx=dx,dy=dy)
Label('AFRICA OR EUROPE?',geo(-4.3,35.6),wi('L13','africa')-0.1,Z,64,YEL,dy=-40)
Badge('eu_flag.png',geo(-4.3,35.6),wi('L13','europe')-0.05,Z,d=80,dx=300,dy=-150)   # round 2: stage on 'Europe?' (premium medallion)
EL[:]=[e for e in EL if not (e['kind']=='arrow2' and e['b']==0)]
# arrow with screen offsets from a geo anchor
_d=E.draw_el
def draw_el(fr,d,v,e,t):
    if e['kind']=='arrow2':
        x,y=v(e['lo'],e['la']); e2=dict(kind='arrow',p0=('scr',x+e['d0'][0],y+e['d0'][1]),p1=('scr',x+e['d1'][0],y+e['d1'][1]),a=e['a'],b=e['b'],col=e['col'],bend=0.25,dur=0.6)
        return _d(fr,d,v,e2,t)
    return _d(fr,d,v,e,t)
E.draw_el=draw_el
build_caps({'six meters':['6','meters'],'eighteen and a half square kilometers.':['18.5','km²'],'twelve square kilometers,':['12','km²,'],'eighty thousand':['80,000']})
if __name__=='__main__': main(named={'6 M FENCES':('thud',-10)})
