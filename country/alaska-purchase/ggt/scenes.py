# Alaska Purchase scene spec + render driver.  usage: python3 scenes.py still <t>... | check | render [workers] | sheet
import sys, os, json, math, subprocess, numpy as np, shapefile
from render import *
import render as R
import director as _DR; Focus=_DR.Focus
from PIL import Image, ImageDraw
T=TL; geo=lambda lo,la:('geo',lo,la); scr=lambda x,y:('scr',x,y)
def end(k): return T[k][1]
def beg(k): return T[k][0]
WHITE='white'; YEL=(255,224,40)
# t916u Focus: what each beat is about (director frames these; later entrances get follow-pans)
Focus('L01',geo(-152,64),km=1200); Focus('L02',geo(-152,64),km=1200)
Focus('L03',geo(-158,63.8),km=900)   # fur traders Alaska side first; Russia ring is context
Focus('L04',geo(-152,64),km=700)     # settlers on Alaska; St. Petersburg is a later follow
Focus('L05',geo(34.2,45.3),km=600)   # Crimean War
Focus('L06',geo(-125,60),km=900)     # Britain / Canada next door
Focus('L07',geo(-152,64),km=900); Focus('L08',geo(-152,64),km=800)
Focus('L09',geo(-141,62.5),km=500); Focus('L10',geo(-150,67),km=500)
Focus('L12',geo(-169,65.8),km=200); Focus('L13',geo(-162,62),km=1100)
# hook fly-in + COVER_T: director (t916u)
# ---- L01-L02 hero (frame 0 == thumbnail)
hb=end('L02')+0.1
# t893u: frame-0 ALASKA / RUSSIA labels removed: the two medallion tags + $7.2M fill the 3 text slots at 0.75 s, so they flashed for 0.7 s
Badge('russia_flag.png',geo(-178,67.5),0,hb,dy=-100)
Prop('raw_bag.jpg',scr(264,1152),0,hb,'L',-6)
t2=wi('L02','two')-0.05
Loop(geo(-152,64),wi('L01','alaska')-0.05,t2,170)   # round 2: word-synced stage on 'Alaska' (GGT staged reveal; graphic, no text slot)
Label('$7.2M',on('raw_bag.jpg',wi('L01','dollars')+0.7),wi('L01','dollars')+0.7,t2,100,YEL,dy=-204)   # t885u/t916u: after the money arrow settles (LLINE/LDIST)
Loop(geo(-178,69.58),wi('L01','russia')-0.05,t2,95)   # round 2: word-synced stage -- ring on the Russia flag on 'Russia'
Loop(scr(264,948),wi('L01','seven')-0.05,t2,125); Flash(wi('L01','seven')-0.05)   # round 2: video gate saw the ring as soft -- gloss flash makes the price beat a visible pop   # round 2: word-synced stage -- ring circles $7.2M on 'seven' (GGT emphasis ring)
Arrow(geo(-168.0,58.5),geo(-178.5,68.0),wi('L01','dollars')-0.05,wi('L01','dollars')+0.65,bend=-0.45,dur=0.5)   # t916u: ends before $7.2M pops (LLINE)
Label('WHY IS IT LIKE THAT? · PART 1',scr(540,150),0,2.4,38)   # t893u: 7 words need 2.35 s (CHROME limit 2.5 s)   # series title: brief (t885u)
Prop('raw_scroll.jpg',scr(770,640),wi('L02','1867')-0.05,t2,'L',-5); Flash(wi('L02','1867')-0.05)   # round 2: word-synced stage on '1867' -- the treaty (premium prop)
Label('2 CENTS / ACRE',geo(-152,64),t2,hb,62,YEL,dx=-150,dy=40)   # under ALASKA (one cluster on the subject)
Label('WHY SELL?',scr(270,870),wi('L02','why'),hb,60,YEL)
# ---- L03 explorers
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
a3=beg('L03')+0.6; e3=end('L03')+0.1
e3h=end('L03')-0.05
Loop(geo(174,66.6),a3,e3h,56); Label('RUSSIA',geo(174,66.6),a3,e3h,64,dx=40)
Loop(geo(-158,63.8),a3,e3h,56); Label('ALASKA',geo(-158,63.8),a3,e3h,56)
Arrow(geo(170.5,57.5),geo(-162,59.8),wi('L03','reached')-0.1,e3,bend=-0.25,dur=0.9)
Label('1700s',geo(-179,54.6),wi('L03','1700s'),e3h,78,YEL,dy=-90)
Label('FUR TRADERS',on('1700s'),wi('L03','fur'),e3h,50,dy=75)   # t892u: stacked under 1700s
# ---- L04 settlers then half a world away
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
a4=beg('L04')+0.5; ph=wi('L04','and')+0.1
ex4=ph+0.35   # t916u: hold past L03 exits; ST. PETERSBURG is delayed below so merge-exit CHURN stays clear
a4s=max(a4,end('L03')+0.85)   # t916u: CHURN gap after L03 exits
Label('ALASKA',geo(-152,64.5),a4s,ex4,72); Label('ONLY ~400',geo(-151,60.5),max(wi('L04','four'),a4s),ex4,76,YEL)
Label('SETTLERS',geo(-151,58.9),max(wi('L04','four')+0.1,a4s),ex4,56,dy=14)
pe=max(ex4+0.9,end('L04')+0.05)   # t893u/t916u: land after settlers exit + 0.8 s CHURN gap
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
path=[]
for i in range(41):
    u=i/40; lo=224.7+(30.3-224.7)*u; la=57.05+(59.9-57.05)*u+6.5*math.sin(math.pi*u); path.append((lo if lo<=180 else lo-360,la))
EL.append(dict(kind='route',path=path,a=ph,b=end('L05')-0.2,td=pe-ph,col=(255,255,255),eased=True))
# t885u: 'FAR AWAY' dropped: the camera whips along the route, a text pinned to it would fly off; route + ST. PETERSBURG pin carry it
# t892u: no marker dot under the city label
spe_b=pe+1.35   # t916u: full DWELL on the capital, then a 0.85 s gap before CRIMEAN WAR (CHURN)
Label('ST. PETERSBURG',geo(30.3,59.9),pe,spe_b,58,dy=45)
# t916u: CAPITAL dropped (LDIST/CHURN); ST. PETERSBURG carries the beat
# ---- L05 Crimean War
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
a5=beg('L05')+1.3; e5=end('L05')+0.1
Label('CRIMEAN WAR',geo(34.2,45.3),max(beg('L05')+1.4,spe_b+0.85),e5+0.85,70,dy=-55)   # t916u: after capital CHURN gap; clear vs L06   # t893u: '1853-56' dropped (DEBT evicted the war label 1.1 s after it popped)   # on the Crimea loop
Loop(geo(34.2,45.3),max(beg('L05')+1.3,spe_b+0.75),end('L05')+1.25,80)   # t892u/t916u: ring with the delayed war label
Prop('raw_cannon.jpg',scr(250,1120),max(wi('L05','lost')-0.1,end('L04')+1.15),e5,340,4)   # after the capital labels have left
Label('DEBT',on('person:alexander5'),wi('L05','debt')-0.05,end('L05')+1.2,100,(255,90,80),dy=-200)   # t893u: camera holds on the Tsar so DEBT is read before the pan   # hangs from the Tsar
# ---- L06 Britain next door
a6=max(beg('L06')-0.4,end('L05')+1.2); ar6=wi('L06','britain')+0.35
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
e6=end('L06')+0.1; ca=wi('L06','britain')
CANW.append((ca, end('L09')+0.2))
Loop(geo(-125,60),ca+0.05,e6,64)  # t899u region mark (Britain/Canada)
Label('BRITAIN',geo(-125,60),ca+0.1,e6,80,dx=-120); Badge('uk_flag.png',geo(-125,60),ca+0.15,e6,dx=-50,dy=-100)
# t916u: (NOW CANADA) dropped — BRITAIN + uk_flag carry the beat (OVERLAP/WIDE_CLIP)
Label('ALASKA',geo(-152,65.5),ar6-0.1,wi('L06','canada')-0.15,70); Badge('russia_flag.png',geo(-152,65.5),ar6,wi('L06','canada')-0.15,dy=-95)   # t916u: exit before Canada close-up (WIDE_CLIP)
oa=wi('L06','offered')
Arrow(geo(-150,61.5),geo(-124,49.6),oa,e6,col=YEL,bend=0.18,dur=0.8)
Badge('usa_flag.png',geo(-121,49),oa-0.1,end('L06')+0.4,dx=-200,dy=-144)   # t893u: pops with STOECKL (one text change, not two 0.6 s apart)   # t893u: pops as the arrow lands, so USA can be read
Label('USA',on('usa_flag.png',oa-0.1),oa-0.08,end('L06')+0.4,62,dx=140)   # t892u: fused to its flag badge
# ---- L07 deal signed
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
a7=beg('L07')+0.8; e7=end('L07')+0.15; sg=wi('L07','signed')
R.US_T[0]=sg   # Alaska fill: Russian flag -> US flag when the treaty is signed
Label('MARCH 30, 1867',on('ALASKA',a7),max(wi('L07','march'),a7+0.05),e7,66,YEL,dy=-85)   # t892u: stacked on ALASKA
Label('ALASKA',geo(-152,64.5),a7,end('L08')+0.1,72,dy=-60)
Badge('russia_flag.png',geo(-152,64.5),a7,sg,dx=-250,dy=-60)
Badge('usa_flag.png',geo(-152,64.5),sg,end('L08')+0.1,dx=-250,dy=-60)
Prop('raw_scroll.jpg',scr(235,1110),wi('L07','secretary')-0.2,e7,330,-5)
Label('SOLD!',geo(-152,64.5),sg,e7,110,YEL,dy=-60)   # t892u: replaces ALASKA in place, clear of the deal arrow
# ---- L08 folly
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
e8=end('L08')-0.5   # t902u: L08 cluster exits together >= 0.8 s before 1896 (no merge-exit cascade over the 1896 label)
Prop('raw_icebox.jpg',scr(780,1050),wi('L08','critics')-0.05,e8,300,5)   # round 2: stage on 'Critics' (hold <= 2.665 s)
Label("SEWARD'S FOLLY",on('raw_icebox.jpg'),wi('L08','folly')-0.2,e8,62,dx=110,dy=-190)   # t902u: sticker stroke enlarged the icebox bbox
Label("SEWARD'S ICEBOX",on("SEWARD'S FOLLY"),min(wi('L08','icebox')-0.25,e8-1.6),e8,62,(160,220,255),dy=-75)   # t892u: stacked on FOLLY; t893u: early enough to be read before L08 ends (no hold into the L09 gold beat)
# ---- L09 gold
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
a9=beg('L09')+0.5; e9=end('L09')+0.1
Loop(geo(-133.6,61.0),wi('L09','yukon')-0.05,end('L09')+0.05,50)   # round 2: on its spoken noun
Label('YUKON',geo(-133.6,61.0),wi('L09','yukon'),end('L09')+0.05,50)   # t892u: clear of the gateway arrow (the Canadian flag fill already says Canada)   # t893u: one tag instead of ALASKA + YUKON + (CANADA), so 1896 / KLONDIKE are not evicted at once
Loop(geo(-139.43,64.06),wi('L09','1896')-0.05,e9+0.8,58)   # t892u: ring, no dot
Label('1896',geo(-139.43,64.06),wi('L09','1896'),end('L09')+0.05,76,YEL,dy=-110)
# t892u: no marker dot at the gateway (the arrow is the graphic)
Arrow(geo(-135.6,59.8),geo(-139.2,63.75),wi('L09','gateway'),e9,col=YEL,bend=-0.25,dur=0.7)
Label('KLONDIKE',geo(-139.43,64.06),wi('L09','klondike')-0.15,end('L09')+0.05,62,dx=-240)   # t892u: beside the ring, away from the gateway arrow head
Prop('raw_goldpan.jpg',scr(300,1110),wi('L09','gold')+0.05,e9,300,0)
# ---- L10 oil
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
a10=beg('L10')+0.5; e10=end('L10')+0.1
Loop(geo(-148.4,70.3),wi('L10','1968')+0.25,e10,58)   # t892u: ring, no dot
Label('1968',geo(-148.4,70.3),max(wi('L10','1968')+0.3,beg('L10')+1.0),e10,76,YEL,dy=-100)   # t893u: after the Klondike cluster has left
Label('PRUDHOE BAY',geo(-148.4,70.3),wi('L10','prudhoe')-0.1,e10,58,dy=50)
Prop('raw_oil.jpg',scr(780,1080),wi('L10','oil')+0.05,e10,300,0)
Label('LARGEST OIL FIELD',on('raw_oil.jpg',wi('L10','north')),wi('L10','north')-0.05,e10,54,YEL,dy=-190)   # round 2: word-synced stage on 'largest' (GGT staged reveal; fills the 5 s L10 hold)
# ---- L12 Bering Strait
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
a12=beg('L12')+0.6; e12=end('L12')-0.12   # t902u: L12 cluster exits together before the L13 pull-out (no merge-exit cascade onto ALASKA)
ar=wi('L12','russia')-0.05; aa=wi('L12','america')-0.05   # round 2: staged on their spoken nouns (GGT Dim B/C)
Label('RUSSIA',geo(-173.4,67.4),ar,aa-0.05,58); Badge('russia_flag.png',geo(-173.4,67.4),ar+0.1,aa-0.05,dy=-90)   # t916u: exit before USA close-up (WIDE_CLIP)
Label('USA',geo(-163.6,67.3),aa,e12,62); Badge('usa_flag.png',geo(-163.6,67.3),aa+0.1,e12,dy=-90)
Loop(geo(-169.0,65.77),wi('L12','bering')+0.05,e12,62)
Label('< 4 KM',geo(-169.0,65.77),wi('L12','four')-0.1,e12,76,YEL,dy=55)
Label('BERING STRAIT',geo(-169.0,65.77),wi('L12','bering')+0.1,e12,44,dy=-50)
# ---- L13 loop back to hero (t916u: staged ending — <=3 labels, 1 big number per stage; no check_ignore for real overlaps)
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
a13=beg('L13')+0.6
t_rus=wi('L13','russia')-0.1; t_sev=wi('L13','seven')-0.05; t_prud=wi('L13','prudhoe')-0.1; t_ten=wi('L13','ten')-0.05
# Stage A — "mistake or smart deal?" (2 labels + badge; RUSSIA geo dropped: the alexander inset carries Russia)
Label('ALASKA',geo(-152,64),a13,t_rus,80,dx=10,dy=-60)
Badge('usa_flag.png',geo(-152,64),a13+0.1,t_rus,dx=10,dy=-160)
Label('MISTAKE OR STEAL?',geo(-152,64),max(wi('L13','mistake')-0.1,beg('L13')+0.95),t_rus,56,(255,150,140),dx=-200,dy=40)
# Stage B — "Russia got $7.2M" (1 big number + bag; insets from people.py end when oil starts)
Prop('raw_bag.jpg',scr(820,1090),t_rus,t_prud,300,-6)
Label('$7.2M',on('raw_bag.jpg',t_sev),t_sev,t_prud,100,YEL,dx=-70,dy=122)
# Stage C — "Prudhoe Bay… 10 billion barrels" (1 big number + oil; bag cleared)
Prop('raw_oil.jpg',scr(290,1090),t_prud,TOTAL+1,270,0)
Label('10 BILLION+',on('raw_oil.jpg',t_ten),t_ten,TOTAL+1,62,YEL,dy=106)
Label('BARRELS OF OIL',on('10 BILLION+',t_ten),wi('L13','barrels')-0.05,TOTAL+1,40,dy=62)   # t892u: stacked under the number
# ==== v3 PEOPLE layer (type=people) — PD portraits, see portraits/SOURCES.json
exec(open(HERE+'/people.py').read()) if os.path.exists(HERE+'/people.py') else None
AN.snap_to_words(EL,[wt(k,i) for k in LINES for i in range(len(LINES[k].split()))],lead=0.04); AN.snap_to_words(AN.A,[wt(k,i) for k in LINES for i in range(len(LINES[k].split()))],lead=0.04)  # t900u
# t916u: the camera is derived by ggt_template/director.py (framing per line from the scene's anchors, hook fly-in, auto mid-glides in
# long holds, resolver loop over check()); this scene declares beats + anchors only (HAND_CAM blocks hand-placed keys)
_snapEL=list(EL); _snapA=list(AN.A); _snapT=[(e,e['a'],e.get('b')) for e in EL+AN.A]
def _finalize():
    EL[:]=_snapEL; AN.A[:]=_snapA
    for e,a_,b_ in _snapT: e['a']=a_; e['b']=b_
    CAM.sort(key=lambda k:k[0]); AN.auto_declutter(EL,T,TOTAL)   # dwell guard sees the solved frame
    CAM.sort(key=lambda k:k[0]); AN.FOLLOW_N=AN.follow_heads(CAM,R.HOLD,R.cam_at,EL,AN.A,TOTAL,View)   # round 2 follow-pan on arrow heads
    R.apply_drift()   # lesson ah / GGT hold grammar: steady holds <=1.12x
    if AN.BEATS is not None: _beats()
_ign=[tuple(x) for x in json.load(open(HERE+'/episode.json')).get('check_ignore',[])]
_DR_FILES=[os.path.join(HERE,f) for f in ('scenes.py','render.py','lines.json','tts/words.json','episode.json','people.py')]+['/workspace/next6/eng_test/ggt_template/'+f for f in ('anim.py','refs_metrics.json')]
build_caps()
def _beats():
    ev=[e['a'] for e in EL]+[e['a'] for e in AN.A]+[c[0] for a,c in zip(CAM,CAM[1:]) if round(a[0],4) not in R.HOLD and (abs(a[1]-c[1])+abs(a[2]-c[2])>1e-6 or abs(math.log(c[3]/a[3]))>0.02)]
    ws=[wt(k,i) for k in LINES for i in range(len(LINES[k].split()))]
    if AN.CFG.get('beats'): AN.auto_beats(ev,ws,TOTAL)
# eased route: draw head matching camera ease
_orig=R.draw_el
def draw_el2(fr,d,v,e,t):
    if e['kind']=='route' and e.get('eased'):
        e=dict(e); u=min(1,max(0,(t-e['a'])/e['td'])); e2=dict(e); e2['td']=1.0; e2['a']=t-ease(u)  # makes internal u==ease(u)
        return _orig(fr,d,v,e2,t) if t<=e['b']+0.25 else None
    return _orig(fr,d,v,e,t)
R.draw_el=draw_el2
def draw_all(fr,d,v,t):
    for e in EL: draw_el2(fr,d,v,e,t)
def frame2(t,captions=True):
    v=View(t); bx=v.box(); ca=can_alpha(t)
    ua=R.us_alpha(t); lay=lambda n:LAYERS[n].resize((W,H),Image.BILINEAR,box=bx)
    def base(ru,us):   # Alaska under the Russian flag, cross-fading to the US flag at the signing
        return lay(ru) if ua<=0 else lay(us) if ua>=1 else Image.blend(lay(ru),lay(us),ua)
    fr=base('ra','rau')
    if ca>0: fr=Image.blend(fr,base('rac','racu'),ca)
    fr=fr.convert('RGBA'); vp=View(max(0,t-1/FPS)); AN.draw(fr,v,t,'under',vp); d=ImageDraw.Draw(fr,'RGBA'); draw_all(fr,d,v,t)
    AN.draw(fr,v,t,'over',vp); AN.draw(fr,v,t,'top',vp)
    if captions: draw_cap(fr,t)
    return fr.convert('RGB')
NF=int(round(TOTAL*FPS))
def sfx():
    ev=[]
    for i,(a,b) in enumerate(zip(CAM,CAM[1:])):
        if (abs(CV.uw(a[1])-CV.uw(b[1]))+abs(a[2]-b[2])+abs(a[3]-b[3]))>3 and b[0]-a[0]<4: ev.append([round(a[0],3),'whooshL',-7])
    for e in EL:
        if e['a']>0.2 and e['kind']=='spr': ev.append([round(e['a'],3),'popb',-30])
    named={'SOLD!':('stamp',-6),'$7.2M':('ding',-8),'1896':('spk',-14),'10 BILLION+':('ding',-6),'DEBT':('thud',-10),'< 4 KM':('ding',-8)}
    for e in EL:
        if e.get('txt') in named and e['a']>0.2: ev.append([round(e['a'],3),*named[e['txt']]])
    ev+=AN.sfx(); ev.sort(); out=[]
    for x in ev:
        if out and x[1] in ('popb','tick') and abs(x[0]-out[-1][0])<0.12: continue
        out.append(x)
    return out
def bboxes(t):
    v=View(t); out=[]
    for e in EL:
        al,sc=pop_env(t,e['a'],e['b'])
        if al<0.6 or e['kind']!='spr' or t>e['b']: continue   # exiting (pop-out) elements don't count
        x,y=AN.pin_safe(*apos(v,e['anchor'],e['dx'],e['dy']),e,sc); s=e['spr']; bb=s.getchannel('A').point(lambda q:255 if q>90 else 0).getbbox()
        w,h=(bb[2]-bb[0])*sc,(bb[3]-bb[1])*sc; cx=x-s.width*sc/2+(bb[0]+bb[2])/2*sc; cy=y-s.height*sc/2+(bb[1]+bb[3])/2*sc
        out.append((e['txt'],(cx-w/2,cy-h/2,cx+w/2,cy+h/2)))
    for a,b,txt,spr in CAPS:
        if a<=t<b:
            bb=spr.getchannel('A').point(lambda q:255 if q>90 else 0).getbbox(); w,h=bb[2]-bb[0],bb[3]-bb[1]; out.append(('CAP:'+txt,(W/2-w/2,CAP_Y-h/2,W/2+w/2,CAP_Y+h/2)))
    return out+AN.bboxes(v,t)

def _cam_moves(b0,b1):
    p=None
    for i in range(int(b0*8),int(b1*8)+1):
        c=cam_at(i/8)
        if p and (abs(math.log(c[2]/p[2]))>0.002 or math.hypot(c[0]-p[0],c[1]-p[1])/c[2]>0.001): return True
        p=c
    return False
def _prop_family(name):
    A_=json.load(open('/workspace/next6/eng_test/ggt_template/ASSET_LICENSES.json')); n=os.path.basename(str(name))
    for f in A_.get('files',[]):
        if f.get('kind')=='prop' and os.path.basename(f.get('path',''))==n and HERE.rstrip('/').split('/')[-2] in f.get('path',''): return f.get('style_family')
    return None
def check():
    bad=[]
    for i in range(0,NF,5):
        t=i/FPS; bs=bboxes(t)
        for j,(n1,b1) in enumerate(bs):
            if b1[0]<8 or b1[1]<8 or b1[2]>W-8 or b1[3]>H-8: bad.append((round(t,2),'CUT',n1,tuple(int(q) for q in b1)))
            if not n1.startswith('CAP:') and not n1.endswith('flag.png') and (b1[3]>1500 or (b1[2]>990 and b1[3]>880)): bad.append((round(t,2),'UI',n1,''))
            for n2,b2 in bs[j+1:]:
                if n1.endswith('.png') and not n2.endswith('.png'): pass
                ix=max(0,min(b1[2],b2[2])-max(b1[0],b2[0])); iy=max(0,min(b1[3],b2[3])-max(b1[1],b2[1]))
                if ix*iy>0.04*min((b1[2]-b1[0])*(b1[3]-b1[1]),(b2[2]-b2[0])*(b2[3]-b2[1])): bad.append((round(t,2),'OVERLAP',n1,n2))
    _GL=AN.cam_segments(View,TOTAL)[0]; GFX_LIM_=float(R._TH.get('hold_no_entrance_max_s') or R._TH.get('gfx_still_max_s') or 3.0)
    pops=sorted([e['a'] for e in EL if e['a']>0]+AN.real_starts()); last_cam=0.0; last_gfx=0.0; prev=cam_at(0)
    for i in range(1,int(TOTAL*4)):
        tt=i/4; c=cam_at(tt); mv=R._of_moving(prev,(c[0],c[1],c[2]),0.25); prev=c
        hit=any(tt-0.25<p<=tt for p in pops)
        if mv: last_cam=tt
        if hit or any(_ga<=tt<=_gb for _ga,_gb in _GL): last_gfx=tt   # unified spec: a hold resets only on an entrance or a GLIDE (like the ref hold_no_entrance_s)
        # round 2: a still camera during a hold is allowed (lesson ah); STATIC gfx + LIVING + BEAT_SYNC carry the motion
        if tt-last_gfx>GFX_LIM_: bad.append((round(last_gfx,2),'HOLD_EMPTY',f'hold with no entrance {tt-last_gfx:.1f}s > {GFX_LIM_:.2f}s from {last_gfx:.2f}s','')); last_gfx=tt
    seen=set(); res=[]
    for b in bad:
        k=b[1:3]+(b[3] if b[1]=='OVERLAP' else '',)
        if k not in seen: seen.add(k); res.append(b)
    dc,dw=AN.declutter_check(EL,T,TOTAL,FPS,words=LINES)   # declutter rules (t875u, shared with ggt_template)
    seen2=set()
    for i in range(0,NF,5):   # layout rules (t880u)
        for x in AN.layout_check(bboxes(i/FPS)):
            if x not in seen2: seen2.add(x); res.append((round(i/FPS,2),)+x)
    res+=AN.size_check(EL)+AN.rot_check()+AN.anchor_check(EL)
    res+=AN.text_rules_check(EL,T,TOTAL,View)   # t892u LEADER/LDOT/LDIST, t893u DWELL/CHURN
    res+=AN.region_mark_check(EL,T,LINES,WORDS,json.load(open(HERE+'/episode.json')) if __import__('os').path.exists(HERE+'/episode.json') else {})
    res+=AN.beat_sync_check(EL,[wt(k,i) for k in LINES for i in range(len(LINES[k].split()))],TOTAL)
    res+=AN.icon_quality_check(EL)   # t911u ICON_QUALITY
    res+=AN.glide_speed_check(View,TOTAL,R._TH)   # unified spec SPEED: glides only
    json.dump(dict(speed=AN.SPEED_STATS,grammar=getattr(AN,'GRAM_STATS',None),follow_n=getattr(AN,'FOLLOW_N',None)),open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'speed_sim.json'),'w'),indent=1)
    res+=AN.camera_grammar_check(View,TOTAL,EL)   # ported lessons ah/ai/ak
    res+=AN.living_motion_check(View,EL,draw_el2,TOTAL)   # ported lesson al
    rb,rbad=AN.rubric(EL,T,_cam_moves,_prop_family); res+=rbad; print('RUBRIC '+json.dumps(rb))
    for w in dw: print('WARN',w)
    res+=[tuple(x) for x in G.get('SOLVER',[])]   # t916u: unresolved director issues are blocking
    return res+dc
def render_chunk(i0,i1,out):
    load_layers()
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','medium','-crf','17','-pix_fmt','yuv420p','-threads','2',out],stdin=subprocess.PIPE)
    for i in range(i0,i1): p.stdin.write(frame2(i/FPS).tobytes())
    p.stdin.close(); p.wait()
import director as DR
G['CAMSOLVE']=DR.run(CAM,R.HOLD,View,T,[(wt(k_,i_),tok) for k_ in LINES for i_,tok in enumerate(LINES[k_].split())],TOTAL,EL,AN.A,
    lambda: check(),_finalize,ignore=_ign,bar=R.GFX_STILL_LIM,here=HERE,G=G,files=_DR_FILES,beats=AN.BEATS,bboxes=lambda t: bboxes(t))
if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='starts':   # debug: entrances after snap/declutter in [t0,t1]
        for e in sorted(EL+AN.A,key=lambda e:e['a']):
            if float(sys.argv[2])<=e['a']<=float(sys.argv[3]): print(round(e['a'],2),round(e.get('b',0),2),e['kind'],str(e.get('txt',''))[:30])
    if cmd=='info': print('TOTAL',TOTAL,'NF',NF); print(json.dumps({k:[round(a,2),round(b,2)] for k,(a,b) in T.items()}))
    elif cmd=='still':
        load_layers()
        for s in sys.argv[2:]: frame2(float(s)).save(f'{WK}/still_{float(s):05.2f}.jpg',quality=90)
    elif cmd=='summary': json.dump(dict(total=TOTAL,nf=NF,fps=FPS,lines={k:[round(a,3),round(b,3)] for k,(a,b) in T.items()},cover_t=G.get('COVER_T',0.0)),open(f'{WK}/scene_info.json','w'),indent=1)
    elif cmd=='layout':
        ts=sorted(set([round(i*0.5,2) for i in range(int(TOTAL/0.5)+1)]+[round(k[0],2) for k in CAM if 0<=k[0]<=TOTAL]))
        fr=[dict(t=t,camera=dict(zip(('lon','lat','hdeg'),[round(x,4) for x in cam_at(t)])),items=[dict(name=n,kind=('subtitle' if n.startswith('CAP:') else 'badge' if n.endswith('flag.png') else 'prop' if n.endswith(('.jpg','.png')) else 'label'),bbox=[int(q) for q in b]) for n,b in bboxes(t)]) for t in ts]
        json.dump(dict(frame_size=[W,H],fps=FPS,caption_y=CAP_Y,lines={k:[round(a,3),round(b,3)] for k,(a,b) in T.items()},frames=fr),open(f'{WK}/layout.json','w'))
    elif cmd=='declutter': print('\n'.join(map(str,AN.DLOG)))
    elif cmd=='check':
        for b in check(): print(b)
        print('checked')
    elif cmd=='render':
        R.ensure_layers()   # build canvas once before forking workers
        nw=int(sys.argv[2]) if len(sys.argv)>2 else 3; os.makedirs(f'{WK}/parts',exist_ok=True)
        cuts=[round(NF*j/nw) for j in range(nw+1)]; procs=[]
        for j in range(nw):
            pid=os.fork()
            if pid==0: os.nice(10); render_chunk(cuts[j],cuts[j+1],f'{WK}/parts/p{j}.mp4'); os._exit(0)
            procs.append(pid)
        for pid in procs: os.waitpid(pid,0)
        open(f'{WK}/parts/list.txt','w').write(''.join(f"file 'p{j}.mp4'\n" for j in range(nw)))
        subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',f'{WK}/parts/list.txt','-c','copy',f'{WK}/video.mp4'],check=True)
        B=WK; json.dump(dict(ep=HERE,total=TOTAL,lines={k:[a,b] for k,(a,b) in T.items()}),open(f'{B}/timeline.json','w'))
        json.dump(sfx(),open(f'{B}/sfx.json','w'))
        json.dump({"file":"/workspace/next6/bgm/loop75-a.wav","start":0.0,"tempo":1.0,"db":-16,"duck":-4,"mixer":"v2","seed":41,"beat_snap":False},open(f'{B}/music.json','w'))
        print('video done')
