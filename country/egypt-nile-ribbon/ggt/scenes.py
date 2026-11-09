import sys,os; sys.dont_write_bytecode=True; sys.path.insert(0,'/workspace/next6/eng_test/ggt_template')  # keep ggt_template clean (== git head)
from engine import *
import engine as E
import anim as AN
HERE=os.path.dirname(os.path.abspath(__file__))
TL,TOTAL=setup(HERE,extra={'L03':0.2,'L05':0.2,'L06':0.2,'L08':0.2,'L10':0.2,'L13':0.25})
YEL=(255,224,40); GRN=(90,255,70)
egy=rings('EGY')
def veg_mask(L,toL):
    """green cultivated ribbon: S2 pixels where green >= red (vegetation), inside Egypt, north of Aswan (excludes Lake Nasser), thin coast lines removed"""
    src=L if L['name']!='ggt_bm_egypt' else None
    if src is None:   # warp the egy9 vegetation mask onto the Blue Marble grid
        Lr=G['VEG9']; m=Lr['m']; a=(1/L['f'])*Lr['f']; c=(L['x0']-Lr['x0'])*Lr['f']; f=(L['y0']-Lr['y0'])*Lr['f']
        return m.transform((L['w'],L['h']),Image.AFFINE,(a,0,c,0,a,f),resample=Image.BILINEAR)
    im=np.array(Image.open(f"{M3}/{L['name']}.jpg").convert('RGB')).astype(int); r,g,b=im[...,0],im[...,1],im[...,2]
    v=Image.fromarray((((g>=r-2)&(g>b+5)&(g<170))*255).astype('uint8'))
    n=3 if L['f']<4 else 7
    v=v.filter(ImageFilter.MinFilter(n)).filter(ImageFilter.MaxFilter(n)).filter(ImageFilter.MaxFilter(3))
    cl=Image.new('L',v.size,0); d=ImageDraw.Draw(cl)
    for rg in egy: d.polygon([toL(*p) for p in rg],fill=255)
    y24=toL(31,23.95)[1]
    if y24<v.height: d.rectangle([0,max(0,y24),v.width,v.height],fill=0)
    return Image.fromarray(np.minimum(np.array(v),np.array(cl)))
bm_mosaic('ggt_bm_egypt',18,13.5,44,38.8)
L9=build_layer('egy9_s2',[],G['WK']); 
_toL9=lambda lo,la:((wx(lo)-L9['x0'])*L9['f'],(wy(la)-L9['y0'])*L9['f'])
G['VEG9']=dict(m=veg_mask(dict(L9,name='egy9_s2'),_toL9),x0=L9['x0'],y0=L9['y0'],f=L9['f'])
F=[('NILE_noclip',veg_mask,'reveal',1.0)]   # t884u: real valley revealed from the satellite base (no painted band)
G['LAYERS']=[build_layer(n,F,G['WK']) for n in ('ggt_bm_egypt','egy9_s2','nile11_s2')]
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
# ---- L01-L02 hero (frame 0 = cover; v9 egypt look)
hb=end('L02')+0.1; HA=0.75   # (camera removed: director t916u)
Label('NILE',geo(31.2,29.8),HA,hb,120,YEL,dx=190,dy=-60)   # t892u: sits right against the river (no leader line)
Label('EGYPT',geo(28.0,26.0),HA,min(hb,wi('L02','squeeze')-0.15),70); Badge('egypt_flag.png',geo(28.0,26.0),HA,min(hb,wi('L02','squeeze')-0.15),dy=-95)  # t899u: clear before WHY HERE? (ZONES)
Prop('pyramid',scr(300,1200),HA+0.1,hb,360)
Loop(geo(31.24,30.04),wi('L01','egyptians')-0.05,hb,60)   # round 2: stage on 'Egyptians' -- where they live (GGT staged reveal)
Arrow(geo(32.9,24.3),geo(31.0,27.6),wi('L01','four')-0.05,hb,col=(255,224,40),bend=0.06,dur=0.5)   # round 2: stage on 'four percent' -- the river ribbon
CountUp(0,95,'{:.0f}% OF PEOPLE?',on('NILE',HA),max(HA+0.05,wi('L01','ninety')-0.1),wi('L02','hundred')-0.35,dur=0.8,size=62,col=YEL); AN.A[-1]['dy']=-100   # t892u: stacked on the NILE label
CountUp(0,100,'{:.0f}M+ PEOPLE',on('NILE',HA),wi('L02','hundred')-0.1,hb,dur=0.7,size=62,col=YEL); AN.A[-1]['dy']=-100
# t892u: the arrow whose tail sat under 'WHY HERE?' (a leader in disguise) is gone; the question sits on the valley itself
OutlineDraw(egy,wi('L02','egypt')-0.05,hb,(255,230,120),dur=0.8,width=5)
Loop(geo(31.0,26.9),wi('L02','green')-0.05,hb,64)   # round 2: stage on 'this thin green LINE' -- ring on the green valley   # round 2: stage on 'Egypt' -- border traces (GGT Dim C boundary trace)
TypeLabel('WHY HERE?',geo(31.6,28.8),wi('L02','squeeze')-0.1,hb,58,col=(255,255,255)); AN.A[-1]['dx']=40  # same cluster as NILE
# ---- L03-L04 desert & rain
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
a3=beg('L03')+0.6; e4=end('L04')+0.1; Flash(beg('L03')+0.05)
Loop(geo(27.5,26.5),a3,e4,72)
Label('DESERT',geo(27.5,26.5),wi('L03','desert')-0.05,e4,110,(255,200,120))   # round 2: on its spoken noun  # t899u region mark
# t884u: amateur sun-on-tile icon retired; the clean DESERT label reads better
CountUp(0,51,'{:.0f} mm / YEAR',on('DESERT',a3),wi('L04','fifty')-0.05,e4,dur=0.9,size=66,col=YEL); AN.A[-1]['dy']=95   # t892u: fused under the DESERT label
Label('SOUTH: ~0',geo(28.3,23.9),wi('L04','zero')-0.15,e4,58,(160,220,255))   # t892u: on the southern desert itself
# ---- L05 Nile 1,500 km
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
a5=beg('L05')+0.6; e5=end('L05')+0.1
NP=[(31.35,22.0),(31.9,22.4),(32.4,22.9),(32.88,23.6),(32.9,24.1),(32.88,24.6),(32.75,25.2),(32.62,25.68),(32.4,26.0),(32.2,26.15),(31.9,26.45),(31.7,26.7),(31.4,27.05),(31.2,27.4),(30.95,27.8),(30.85,28.15),(30.75,28.6),(30.95,29.1),(31.15,29.5),(31.24,30.05),(31.2,30.5),(31.0,31.0),(30.8,31.3),(30.4,31.45)]
PathProp(AN.library_sprite('ship', w=150, with_shadow=True),[(lo,la) for lo,la in NP],a5,e5,heading=True,txt='path:ship_large.png',td=wi('L05','kilometers')+0.4-a5,col=YEL,trail='solid',size=104,width=4,
         counter=dict(v0=0,v1=1500,fmt='~{:,.0f} KM',anchor=geo(31.24,28.3),size=72,col=YEL,step=10))   # t885u: on the river, opposite the NILE label
AN.A[-1]['counter']['dx']=230
Label('NILE',geo(31.24,28.3),wi('L05','river')-0.05,e5,70,dx=-135)   # round 2: on 'river'
Loop(geo(32.9,24.09),wi('L05','flowing')-0.05,e5,50)   # round 2: stage on 'flowing' -- the river enters Egypt at Aswan
Loop(geo(31.24,30.04),wi('L05','egypt')-0.05,e5,50)   # round 2: stage on 'through Egypt' -- ... to Cairo
# ---- L06 Delta
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
a6=beg('L06')+0.8; e6=end('L06')+0.1
Loop(geo(31.24,30.04),a6,e6,54)   # t899u region mark (Cairo)
Label('CAIRO',geo(31.24,30.04),a6,wi('L06','rosetta')-0.2,62,dx=-150)   # t916u: exit before mouths
Loop(geo(30.45,31.33),wi('L06','rosetta')-0.1,e6,48)
Label('ROSETTA',geo(30.45,31.33),wi('L06','rosetta')-0.1,wi('L06','delta')-0.40,50,dx=55,dy=-45)
Loop(geo(31.80,31.33),wi('L06','damietta')-0.1,e6,48)
Label('DAMIETTA',geo(31.80,31.33),wi('L06','damietta')-0.1,wi('L06','delta')-0.40,50,dx=-55,dy=-45)
Label('DELTA',geo(31.05,30.85),wi('L06','delta')-0.1,e6,96,YEL)
# ---- L07 ribbon of farms (valley close)
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
a7=beg('L07')+0.7; e7=end('L07')+0.1
Prop('wheat',scr(800,1164),wi('L07','farms')-0.1,e7,300)
Label('FARMS',geo(30.85,28.4),wi('L07','farms')-0.05,e7,56,dx=-140); Label('TOWNS',geo(30.85,27.9),wi('L07','towns')-0.05,e7,56,dx=-140)
Label('CITIES',geo(30.85,27.4),wi('L07','cities')-0.05,e7,56,dx=-140)
# ---- L08-L09 33,000 km2 ~ Belgium
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
a8=beg('L08')+0.7; e9=beg('L10')+0.5
CountUp(0,33000,'{:,.0f} km²',geo(31.24,28.6),wi('L08','thirty')-0.05,e9,dur=1.1,size=72,col=YEL); AN.A[-1]['dx']=-250; AN.A[-1]['dy']=-90
Label('NILE VALLEY + DELTA',geo(31.24,28.6),a8+0.1,end('L08')+0.1,44,dx=-250)
Loop(geo(31.0,27.6),wi('L08','square')-0.05,end('L08')+0.1,90)   # round 2: stage on 'square kilometers' -- ring on the valley
bel=rings('BEL'); BK=km_rings(bel)
CountryFill(BK,wi('L09','roughly')-0.2,e9,line='L09',flag=HERE+'/props/belgium_flag.png',col=(255,214,0),km=True,anchor=geo(27.6,25.8),txt='belgium'); Badge('belgium_flag.png',geo(27.6,25.8),wi('L09','belgium')-0.1,e9,dy=-170)
Label('BELGIUM',geo(27.6,25.8),wi('L09','belgium')-0.05,e9,56)
Label('≈ SAME AREA',geo(27.6,25.8),wi('L09','size')-0.1,e9,56,dy=80)
# ---- L10-L11 Egypt 1M km2, <4%
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
a10=beg('L10')+0.5; e11=end('L11')+0.1
CountryFill(egy,beg('L10')+0.6,e11,line='L10',flag=HERE+'/props/egypt_flag.png',col=(255,170,60),dur=0.6,txt='egypt_area'); OutlineDraw(egy,beg('L10')+0.5,e11,(255,230,170),dur=1.0,width=5)
Label('EGYPT',geo(27.5,27.5),a10,wi('L11','four')-0.25,80); Badge('egypt_flag.png',geo(27.5,27.5),a10+0.1,wi('L11','four')-0.25,dy=-100)  # clears before VALLEY < 4%
CountUp(0,1000000,'~{:,.0f} km²',geo(27.5,27.5),wi('L10','million')-0.15,e11,dur=1.0,size=66,col=YEL); AN.A[-1]['dy']=85; AN.A[-1]['dx']=40
Loop(geo(31.0,28.2),wi('L11','valley')-0.05,e11,70)   # round 2: stage on 'valley'
Label('VALLEY < 4%',geo(31.0,28.2),wi('L11','four')-0.15,e11,62,(150,255,140),dx=180,dy=-40)  # clear UI band
# ---- L12 95%
Flash(end('L11')+0.2)   # (camera removed: director t916u)
a12=beg('L12')+0.6; e12=end('L12')+0.1
CountUp(0,95,'{:.0f}% OF EGYPTIANS',geo(31.1,29.6),wi('L12','ninety')-0.05,e12,dur=0.9,size=66,col=YEL); AN.A[-1]['dy']=-200   # on the delta loop
Loop(geo(31.1,29.6),wi('L12','ninety')-0.05,e12,150)   # t892u: the ring is the graphic the 95% label sits on
# ---- L13 number ending, back to hero
# (camera keys removed -- ggt_template/director.py derives the camera, t916u)
a13=beg('L13')+0.3; Z=TOTAL+1
Label('EGYPT',geo(28.0,26.0),a13,Z,70); Badge('egypt_flag.png',geo(28.0,26.0),a13,Z,dy=-95)
Prop('pyramid',scr(300,1200),a13+0.1,Z,360)
Label('95% OF PEOPLE',geo(31.2,29.8),wi('L13','ninety')-0.05,Z,70,YEL,dx=110,dy=-80)
Label('< 4% OF LAND',geo(31.2,29.8),wi('L13','less')-0.1,Z,70,(150,255,140),dx=110,dy=-80)   # replaces 95% in place (1 big number)
build_caps({'fifty one millimeters':['51','mm'],'fifteen hundred kilometers':['1,500','km'],'thirty three thousand square kilometers.':['33,000','km².'],'one million square kilometers.':['1','million','km².'],'four percent':['4%'],'ninety five percent':['95%']})
if __name__=='__main__': main(named={'< 4% OF LAND':('ding',-8)})
