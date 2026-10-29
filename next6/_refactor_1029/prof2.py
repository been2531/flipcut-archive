import sys,time,os,importlib.util,resource,collections,json
t0=time.time()
ep_path=sys.argv[1]; step=float(sys.argv[2]) if len(sys.argv)>2 else 0.5
os.chdir(os.path.dirname(ep_path)); sys.argv=[ep_path]
spec=importlib.util.spec_from_file_location("epmod",ep_path); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
t1=time.time(); setup=t1-t0
ep=m.ep; import numpy as np, mapr3 as M, gt
T=collections.defaultdict(float)
def wrap(obj,name,key):
    f=getattr(obj,name)
    def g(*a,**k):
        s=time.perf_counter(); r=f(*a,**k); T[key]+=time.perf_counter()-s; return r
    setattr(obj,name,g)
for a in ep.actors:
    wrap(a,"draw","actor:"+type(a).__name__)
wrap(M,"draw_base","map:draw_base"); wrap(M,"layers","map:layers(load)"); wrap(M,"post","post"); wrap(M,"caption","caption"); wrap(M,"to_np","to_np")
wrap(gt,"tilt_compose","tilt_compose")
import numpy as np
ts=list(np.arange(0,ep.TOT,step))
M.layers(); tl=time.time()-t1
tf=time.perf_counter()
for t in ts: M.to_np(ep.frame(float(t)))
dt=time.perf_counter()-tf
out=dict(setup_import=round(setup,2),layer_load=round(tl,2),frames=len(ts),per_frame=round(dt/len(ts),4),est_frames_total_cpu=round(dt/len(ts)*ep.tl.nframes,1),maxrss_mb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024),
 breakdown_ms_per_frame={k:round(v/len(ts)*1000,1) for k,v in sorted(T.items(),key=lambda x:-x[1])})
print(json.dumps(out,indent=1))
