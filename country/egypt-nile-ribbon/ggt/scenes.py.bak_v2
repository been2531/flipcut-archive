import sys,os; sys.path.insert(0,'/workspace/next6/eng_test/ggt_template')
from engine import *
import engine as E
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
F=[('NILE_noclip',veg_mask,GRN,0.62)]
G['LAYERS']=[build_layer(n,F,G['WK']) for n in ('ggt_bm_egypt','egy9_s2','nile11_s2')]
HV=(31,26.5,22)
# ---- L01-L02 hero (frame 0 = cover; v9 egypt look)
CAM.extend([(end('L02'),31.0,26.6,20.5)]); hook_flyin(HV); hb=end('L02')+0.1; HA=0.75   # hero labels pop once the fly-in lands
Label('NILE',geo(31.2,29.8),HA,hb,120,YEL,dx=250,dy=-140)
Label('EGYPT',geo(28.0,26.0),HA,hb,70); Badge('egypt_flag.png',geo(28.0,26.0),HA,hb,dy=-95)
Prop('raw_pyr.jpg',scr(300,1200),HA+0.1,hb,360)
Label('95% OF PEOPLE?',scr(540,330),wi('L01','ninety')-0.1,wi('L02','hundred')-0.35,62,YEL,rot=-2)
Label('100M+ PEOPLE',scr(540,330),wi('L02','hundred')-0.1,hb,62,YEL,rot=-2)
Arrow(geo(34.2,27.6),geo(32.75,26.0),wi('L02','thin')-0.1,hb,col=YEL,bend=-0.25)
Label('WHY HERE?',geo(34.2,27.6),wi('L02','nile')-0.05,hb,58,dx=40,dy=-60)
# ---- L03-L04 desert & rain
CAM+= [(beg('L03')-0.1,31.0,26.6,20.5),(beg('L03')+0.9,28.3,25.8,13)]
a3=beg('L03')+0.6; e4=end('L04')+0.1
Label('DESERT',geo(27.5,26.5),a3,e4,110,(255,200,120))
Prop('raw_sun.jpg',scr(830,1040),a3+0.2,e4,250)
Label('51 mm / YEAR',scr(540,330),wi('L04','fifty')-0.05,e4,66,YEL,rot=-2)
Label('SOUTH: ~0',geo(28.3,22.6),wi('L04','zero')-0.15,e4,58,(160,220,255),dy=-170)
# ---- L05 Nile 1,500 km
CAM+= [(end('L04')+0.1,28.3,25.8,13),(beg('L05')+0.9,31.2,26.3,15)]
a5=beg('L05')+0.6; e5=end('L05')+0.1
NP=[(31.35,22.0),(31.9,22.4),(32.4,22.9),(32.88,23.6),(32.9,24.1),(32.88,24.6),(32.75,25.2),(32.62,25.68),(32.4,26.0),(32.2,26.15),(31.9,26.45),(31.7,26.7),(31.4,27.05),(31.2,27.4),(30.95,27.8),(30.85,28.15),(30.75,28.6),(30.95,29.1),(31.15,29.5),(31.24,30.05),(31.2,30.5),(31.0,31.0),(30.8,31.3),(30.4,31.45)]
EL.append(dict(kind='route',path=NP,a=a5,b=e5,td=2.2,col=YEL))
Label('~1,500 KM',scr(540,330),wi('L05','fifteen')-0.05,e5,72,YEL,rot=-2)
Label('NILE',geo(31.24,28.3),a5,e5,70,dx=-170)
# ---- L06 Delta
CAM+= [(end('L05')+0.05,31.2,26.3,15),(beg('L06')+1.0,31.05,30.75,3.4)]
a6=beg('L06')+0.8; e6=end('L06')+0.1
Dot(geo(31.24,30.04),a6,e6,14,YEL); Label('CAIRO',geo(31.24,30.04),a6,e6,62,dx=-200,dy=-120)
Label('ROSETTA',geo(30.45,31.33),wi('L06','rosetta')-0.1,e6,50,dx=70,dy=-80)
Label('DAMIETTA',geo(31.80,31.33),wi('L06','damietta')-0.1,e6,50,dx=-70,dy=-80)
Label('DELTA',geo(31.05,30.85),wi('L06','delta')-0.1,e6,96,YEL)
Arrow(geo(31.15,30.25),geo(30.55,31.15),wi('L06','two')-0.1,e6,col=(120,220,255),bend=0.15)
Arrow(geo(31.3,30.25),geo(31.75,31.15),wi('L06','two'),e6,col=(120,220,255),bend=-0.15)
# ---- L07 ribbon of farms (valley close)
CAM+= [(end('L06')+0.05,31.05,30.75,3.4),(beg('L07')+1.0,31.0,27.9,4.2)]
a7=beg('L07')+0.7; e7=end('L07')+0.1
Prop('raw_wheat.jpg',scr(800,1200),wi('L07','farms')-0.1,e7,300)
Label('FARMS',geo(30.85,28.4),wi('L07','farms')-0.05,e7,56,dx=-230); Label('TOWNS',geo(30.85,27.9),wi('L07','towns')-0.05,e7,56,dx=-230)
Label('CITIES',geo(30.85,27.4),wi('L07','cities')-0.05,e7,56,dx=-230)
# ---- L08-L09 33,000 km2 ~ Belgium
CAM+= [(end('L07')+0.05,31.0,27.9,4.2),(beg('L08')+1.0,30.3,26.8,15)]
a8=beg('L08')+0.7; e9=beg('L10')+0.5
Label('33,000 km²',scr(540,330),wi('L08','thirty')-0.05,e9,72,YEL,rot=-2)
Label('NILE VALLEY + DELTA',geo(31.24,28.6),a8+0.1,end('L08')+0.1,44,dx=-250)
bel=rings('BEL'); BK=km_rings(bel)
Shape(BK,geo(27.6,25.8),wi('L09','roughly')-0.2,e9,(255,215,0),110); Badge('belgium_flag.png',geo(27.6,25.8),wi('L09','belgium')-0.1,e9,dy=-170)
Label('BELGIUM',geo(27.6,25.8),wi('L09','belgium')-0.05,e9,56)
Label('≈ SAME AREA',scr(540,1240),wi('L09','size')-0.1,e9,56,rot=-2)
# ---- L10-L11 Egypt 1M km2, <4%
CAM+= [(beg('L10')+0.3,30.3,26.8,15),(beg('L10')+1.2,30.5,26.6,21)]
a10=beg('L10')+0.5; e11=end('L11')+0.1
GeoPoly(egy,beg('L10')+0.6,e11,(255,170,60),70)
Label('EGYPT',geo(27.5,27.5),a10,e11,80); Badge('egypt_flag.png',geo(27.5,27.5),a10+0.1,e11,dy=-100)
Label('~1,000,000 km²',scr(540,330),wi('L10','million')-0.15,e11,66,YEL,rot=-2)
Label('VALLEY < 4%',scr(540,440),wi('L11','four')-0.15,e11,62,(150,255,140),rot=-2)
# ---- L12 95%
CAM+= [(end('L11')+0.1,30.5,26.6,21),(beg('L12')+0.8,31.0,27.4,13)]
a12=beg('L12')+0.6; e12=end('L12')+0.1
Label('95% OF EGYPTIANS',scr(540,330),wi('L12','ninety')-0.05,e12,66,YEL,rot=-2)
Loop(geo(31.1,29.6),wi('L12','live')-0.1,e12,150)
# ---- L13 number ending, back to hero
CAM+= [(end('L12')+0.05,31.0,27.4,13),(beg('L13')+0.8,*HV),(TOTAL,31,26.6,20.8)]
a13=beg('L13')+0.3; Z=TOTAL+1
Label('EGYPT',geo(28.0,26.0),a13,Z,70); Badge('egypt_flag.png',geo(28.0,26.0),a13,Z,dy=-95)
Prop('raw_pyr.jpg',scr(300,1200),a13+0.1,Z,360)
Label('95% OF PEOPLE',scr(540,300),wi('L13','ninety')-0.05,Z,70,YEL,rot=-2)
Label('< 4% OF LAND',scr(540,410),wi('L13','less')-0.1,Z,70,(150,255,140),rot=-2)
build_caps({'fifty one millimeters':['51','mm'],'fifteen hundred kilometers':['1,500','km'],'thirty three thousand square kilometers.':['33,000','km².'],'one million square kilometers.':['1','million','km².'],'four percent':['4%'],'ninety five percent':['95%']})
if __name__=='__main__': main(named={'33,000 km²':('ding',-8),'95% OF EGYPTIANS':('ding',-8),'51 mm / YEAR':('ding',-10),'< 4% OF LAND':('ding',-8)})
