import json, numpy as np, cv2
from skimage.morphology import skeletonize
from scipy import ndimage as ndi
run='/workspace/ci_run46229268084'; ep='red_sea'
labels=json.load(open(f'{run}/{ep}.label_traces.json'))['traces']
cap=cv2.VideoCapture(f'{run}/{ep}.mp4'); fps=cap.get(cv2.CAP_PROP_FPS)
tgt=np.array([55,192,244])  # BGR
res=[]
for k in range(0,11):
    t=24.0+k*0.2
    cap.set(cv2.CAP_PROP_POS_FRAMES,int(round(t*fps))); ok,f=cap.read()
    m=(np.abs(f.astype(int)-tgt).max(2)<=28); m[1290:]=0
    m=ndi.binary_opening(m,np.ones((2,2)))
    lab,n=ndi.label(m,np.ones((3,3)))
    sk=skeletonize(m)
    comps=[]
    for i in range(1,n+1):
        c=(lab==i); s=(sk&c); ln=int(s.sum())
        if ln<25: continue
        # endpoints of skeleton
        nb=ndi.convolve(s.astype(int),np.ones((3,3)),mode='constant')*s
        ys,xs=np.where(s&(nb==2))
        ep_=[(int(x),int(y)) for x,y in zip(xs,ys)]
        comps.append({'len':ln,'bbox':[int(np.where(c)[1].min()),int(np.where(c)[0].min()),int(np.where(c)[1].max()),int(np.where(c)[0].max())],'ends':ep_})
    # gaps: for each endpoint, nearest endpoint from a different component
    gaps=[]
    for a,ca in enumerate(comps):
        for e in ca['ends']:
            best=None
            for b,cb in enumerate(comps):
                if a==b: continue
                for e2 in cb['ends']:
                    d=np.hypot(e[0]-e2[0],e[1]-e2[1])
                    if best is None or d<best[0]: best=(d,e2)
            if best and best[0]<420 and e<best[1]:
                gaps.append((round(best[0]),e,best[1]))
    lab_=[x for x in labels if abs(x['t']-t)<0.07 and x['alpha']>0.3]
    ann=[]
    for d,e,e2 in gaps:
        mx,my=(e[0]+e2[0])/2,(e[1]+e2[1])/2
        hit=[x['text'] for x in lab_ if x['ink'][0]-14<=mx<=x['ink'][2]+14 and x['ink'][1]-14<=my<=x['ink'][3]+14]
        ann.append({'gap_px':d,'from':e,'to':e2,'label':hit})
    bab=[x['ink'] for x in lab_ if 'BAB' in x['text']]
    res.append({'t':round(t,2),'comps':len(comps),'route_skel_px':sum(c['len'] for c in comps),'gaps':ann,'bab_ink':bab})
    print(round(t,2),len(comps),sum(c['len'] for c in comps),[ (g['gap_px'],g['label']) for g in ann],bab)
json.dump(res,open('/workspace/ref_cmp/t325/route_gap2.json','w'),indent=1)
