import json,math,numpy as np,viewfit as V
from multiprocessing import Pool
def merc(lon,lat): return math.radians(lon),math.log(math.tan(math.pi/4+math.radians(lat)/2))
V0={r['t']:r for r in json.load(open('fit/views.json'))}
def fv(t): r=V0[t]; return (r['cx'],r['cy'],math.log(r['s']))
def man(lon,lat,s): x,y=merc(lon,lat); return (x,y,math.log(s))
JOBS=[  # (times, seed)
 ([0.0,0.25,0.5,0.75],man(-18,32,680)),
 ([7.25+0.25*i for i in range(16)],fv(7.0)),
 ([15.25+0.25*i for i in range(13)],man(-24,-11,427)),
 ([18.5+0.25*i for i in range(6)],man(-30,-8,520)),
 ([21.75-0.25*i for i in range(8)],fv(22.0)),
 ([24.25+0.25*i for i in range(10)],fv(24.0)),
 ([29.5-0.25*i for i in range(11)],man(-10,38,1000)),
 ([39.25+0.25*i for i in range(8)],man(-58,-2,1300)),
 ([45.25+0.25*i for i in range(9)],fv(44.5)),
 ([52.0-0.25*i for i in range(3)]+[52.25,52.5,52.75,53.0,53.25],fv(51.5)),
 ([65.0+0.25*i for i in range(8)],fv(64.5)),
 ([66.75-0.25*i for i in range(3)],fv(66.5)),
 ([70.25+0.25*i for i in range(12)],fv(70.0)),
]
def run(job):
    ts,seed=job; p=seed; out={}
    for t in ts:
        i=int(round(t*4))+1; lm,wt,parch,_=V.orig_mask(i); s=math.exp(p[2])
        q,c=V.refine(p,lm,wt,steps=[25/s,25/s,0.04],it=50); out[t]=(q,c); p=q
    return out
if __name__=="__main__":
    with Pool(8) as pool: R=pool.map(run,JOBS)
    res={}
    for r in R: res.update({str(k):v for k,v in r.items()})
    json.dump(res,open('fit/reseed.json','w'))
    for k in sorted(res,key=float):
        (cx,cy,ls),c=res[k]; print(k,round(math.degrees(cx),2),round(math.degrees(2*math.atan(math.exp(cy))-math.pi/2),2),round(math.exp(ls)),round(c,4),'old',V0[float(k)]['cost'])
