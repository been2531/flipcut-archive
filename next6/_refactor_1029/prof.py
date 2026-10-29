import sys,time,os,cProfile,pstats,importlib.util,resource
t0=time.time()
ep_path=sys.argv[1]; step=float(sys.argv[2]) if len(sys.argv)>2 else 0.5
os.chdir(os.path.dirname(ep_path)); sys.argv=[ep_path]
spec=importlib.util.spec_from_file_location("epmod",ep_path); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
t1=time.time(); print("import/setup %.2fs"%(t1-t0))
ep=m.ep; import numpy as np
from mapr3 import FPS
ts=list(np.arange(0,ep.TOT,step))
pr=cProfile.Profile(); pr.enable()
tf=time.time()
for t in ts: ep.frame(float(t))
pr.disable(); dt=time.time()-tf
print("frames %d  %.3fs/frame  (est full %d frames x1 proc: %.0fs)"%(len(ts),dt/len(ts),ep.tl.nframes,dt/len(ts)*ep.tl.nframes))
print("maxrss MB",resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
st=pstats.Stats(pr); st.sort_stats("cumulative").print_stats(45)
st.sort_stats("tottime").print_stats(30)
