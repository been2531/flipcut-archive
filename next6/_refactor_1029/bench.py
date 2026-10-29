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
            for l in open(f"/proc/{p}/status"):
                if l.startswith("VmRSS"): rss[int(p)]=int(l.split()[1]); break
        except Exception: pass
    tot=0; st=[root]
    while st:
        q=st.pop(); tot+=rss.get(q,0); st+=kids.get(q,[])
    return tot
t0=time.time(); p=subprocess.Popen(cmd); peak=0
while p.poll() is None:
    peak=max(peak,tree_rss(p.pid)); time.sleep(0.25)
r=dict(label=lab,wall_s=round(time.time()-t0,1),peak_tree_rss_mb=round(peak/1024),rc=p.returncode)
print("BENCH",json.dumps(r)); open("/workspace/next6/_refactor_1029/bench.jsonl","a").write(json.dumps(r)+"\n")
