import sys,os,time,importlib.util,collections
sys.argv=[os.path.abspath("ep_ggt.py")]
sp=importlib.util.spec_from_file_location("ep_mod","ep_ggt.py");m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
ep=m.ep; import gt, fc_keepout as KO, ggt_kit as K
T=collections.Counter()
def wrap(obj,name,key):
    f=getattr(obj,name)
    def w(*a,**k):
        t0=time.time()
        try: return f(*a,**k)
        finally: T[key]+=time.time()-t0
    setattr(obj,name,w)
wrap(gt.BASE,"draw","BASE.draw(map layers)"); wrap(KO,"keepout_image","keepout_image"); wrap(KO,"_draw_nolabel","gfx draws"); wrap(KO,"_ko_paint","_ko_paint")
wrap(KO,"draw_map_actors","map actors (keepout)")
wrap(gt,"tilt_compose","tilt_compose")
wrap(K,"globe_compose","globe_compose")
wrap(type(ep),"_flat","_flat total") if False else None
KO.ENABLED[0]=False; ep.frame(0.5); T.clear()
ts=[2.4,13.4,23.4,37.4,50.4,63.4]; t0=time.time()
for t in ts: ep.base(t)
tot=time.time()-t0
print("total base",round(tot,3),"per frame",round(tot/len(ts),3))
for k,v in T.most_common(): print(k,round(v,3),f"{100*v/tot:.0f}%")
print("rl",[round(ep.roll_at(t),3) for t in ts],"globe",[round(ep.globe_at(t),3) for t in ts],"tilt",[ep.tilt_at(t) for t in ts][:2])
