import json,math,sys,numpy as np,viewfit as V,glob
from multiprocessing import Pool
G={int(k):v for k,v in json.load(open('fit/glob.json')).items()}
N=len(glob.glob('orig_frames/f_*.jpg'))
def seg(rng):
    out={}; prev=None
    for i in rng:
        lm,wt,parch,seaf=V.orig_mask(i); cands=[]
        for j in (i-1,i,i+1):
            if j in G: cands.append(G[j][0])
        if prev: cands.append(prev)
        best=None
        for c in cands:
            p,cst=V.refine(c,lm,wt,it=40)
            if best is None or cst<best[1]: best=(p,cst)
        prev=best[0]; out[i]=dict(p=best[0],c=best[1],parch=parch,sea=seaf)
    return out
if __name__=="__main__":
    chunks=[range(a,min(N+1,a+37)) for a in range(1,N+1,37)]
    with Pool(8) as pool: R=pool.map(seg,chunks)
    res={}
    for r in R: res.update(r)
    import pickle; pickle.dump(res,open("fit/track.pkl","wb")); rows=[]
    for i in sorted(res):
        cx,cy,ls=res[i]['p']; s=math.exp(ls); lon=math.degrees(cx); lat=math.degrees(2*math.atan(math.exp(cy))-math.pi/2)
        rows.append(dict(t=(i-1)/4,cx=cx,cy=cy,s=s,lon=round(lon,3),lat=round(lat,3),cost=round(float(res[i]["c"]),4),parch=bool(res[i]["parch"]),sea=round(float(res[i]["sea"]),2)))
    json.dump(rows,open('fit/views.json','w'),indent=0)
    for r in rows: print(r['t'],r['lon'],r['lat'],round(r['s']),r['cost'],'P' if r['parch'] else 'S')
