"""bench.py <label> -- cmd...   : wall time + peak summed RSS of the process tree (sampled 0.25s)"""
import sys,subprocess,time,os,json
lab=sys.argv[1]; cmd=sys.argv[sys.argv.index("--")+1:]
def tree_rss(root):
    kids={}; rss={}
    for p in os.listdir("/proc"):
        if not p.isdigit(): continue
        try:
            st=open(f"/proc/{p}/stat").read().rsplit(")",1)[1].split(); ppid=int(st[1])
            kids.setdefault(ppid,[]).append(int(p))
            r_=0;s_=0
            for l in open(f"/proc/{p}/smaps_rollup"):
                if l.startswith("Rss:"): r_=int(l.split()[1])
                elif l.startswith("Pss:"): s_=int(l.split()[1])
            rss[int(p)]=(r_,s_)
        except Exception: pass
    tot=[0,0]; st=[root]
    while st:
        q=st.pop(); a,b=rss.get(q,(0,0)); tot[0]+=a; tot[1]+=b; st+=kids.get(q,[])
    return tot
t0=time.time(); p=subprocess.Popen(cmd); peak=0; ppss=0
while p.poll() is None:
    a,b=tree_rss(p.pid); peak=max(peak,a); ppss=max(ppss,b); time.sleep(0.5)
r=dict(label=lab,wall_s=round(time.time()-t0,1),peak_tree_rss_mb=round(peak/1024),peak_tree_pss_mb=round(ppss/1024),rc=p.returncode)
print("BENCH",json.dumps(r)); open("/workspace/next6/_refactor_1029/bench.jsonl","a").write(json.dumps(r)+"\n")
