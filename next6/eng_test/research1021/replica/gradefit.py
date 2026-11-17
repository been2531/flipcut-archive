import sys,json,math,skia,numpy as np
sys.path.insert(0,'/workspace/next6/eng_test/geo_template')
import gt,viewfit as V; M=gt.M
from PIL import Image
M.set_layers([("world4",0,0,0),("atl5",0,0,0.02),("europe6",1300,2100,0.04),("sam6",1300,2100,0.04),("guy8",3800,6500,0.04)])
VF={r['t']:r for r in json.load(open('fit/views.json'))}
S=[];Lr=[]
for t in [2.0,7.0,13.5,14.0,68.5,69.0,69.5]:
    r=VF[t]; sf=skia.Surface(1080,1920); cv=sf.getCanvas(); M.draw_base(cv,(r['cx'],r['cy'],r['s']))
    ours=np.asarray(Image.fromarray(sf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)[...,:3]).resize((90,160),Image.BILINEAR)).astype(float)
    o=np.asarray(Image.open(f'orig_frames/f_{int(t*4)+1:04d}.jpg').convert('RGB').resize((90,160),Image.BILINEAR)).astype(float)
    m=V.our_mask(r['cx'],r['cy'],r['s']); wt=np.ones((160,90)); wt[105:120]=0
    sea=(m<0.05)&(wt>0); land=(m>0.95)&(wt>0)
    if sea.sum()>50: S.append((ours[sea],o[sea]))
    if land.sum()>50: Lr.append((ours[land],o[land]))
    print(t,'sea ours',ours[sea].mean(0).round() if sea.sum() else '-', 'ggt',o[sea].mean(0).round() if sea.sum() else '-','| land ours',ours[land].mean(0).round() if land.sum() else '-','ggt',o[land].mean(0).round() if land.sum() else '-')
def fit(P):
    X=np.concatenate([p[0] for p in P]); Y=np.concatenate([p[1] for p in P]); A=np.c_[X,np.ones(len(X))]
    Mx,_,_,_=np.linalg.lstsq(A,Y,rcond=None); return Mx
json.dump(dict(sea=fit(S).tolist(),land=fit(Lr).tolist()),open('fit/grade.json','w')); print(json.load(open('fit/grade.json')))
