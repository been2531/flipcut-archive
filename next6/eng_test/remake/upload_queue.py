"""v2 replacement queue (user-approved flow). Uploads ONLY eps whose dir has READY_v2 (written after the A1-style full-bleed v2 build + QC).
Order = earliest slot first among ready eps. Cutoff: never upload later than slot-1h (old stays). Upload limit -> retry every 15 min.
Guard: for every replaced slot, if old is still scheduled while new is scheduled, clear old again; within 20 min of slot, if still both, clear NEW (old stays) so two never go public.
Never prints tokens."""
import json,os,subprocess,time,datetime as dt,sys
sys.path.insert(0,'/workspace/next6'); R="/workspace/lean_main/next6/eng_test/remake"
Q=[("../rebuild/e3-humid/rb-e3","-","2026-10-22T09:00:00Z"),("../rebuild/e5-oyster/rb-e5","-","2026-10-23T03:00:00Z"),
   ("ab/a1","jKAkOSv1DOw","2026-10-23T09:00:00Z"),("ab/b1","_AtwrqO6zo0","2026-10-24T09:00:00Z"),
   ("../rebuild/e2-flu/rb-e2","-","2026-10-24T03:00:00Z"),("../rebuild/e1-octopus/rb-e1","-","2026-10-25T03:00:00Z"),("../rebuild/e4-heater/rb-e4","-","2026-10-26T03:00:00Z")]
# e1-e5 v2 entries removed 2026-10-21 (dropped; their old IDs must never be touched).
Q.sort(key=lambda e:e[2])
def now(): return dt.datetime.now(dt.timezone.utc)
def P(s): return dt.datetime.fromisoformat(s.replace("Z","+00:00"))
def log(*a): print(now().astimezone(dt.timezone(dt.timedelta(hours=9))).strftime("%m-%d %H:%M KST"),*a,flush=True)
def st(d):
    u=f"{R}/{d}/upload.json"; return json.load(open(u)) if os.path.exists(u) else {}
def status(v):
    from yt_common import api,Y
    it=api('GET',Y+'videos',{'part':'status','id':v}).get('items',[]); return it[0]['status'] if it else None
def unsched(v):
    from yt_common import api,Y
    s=status(v); b={'privacyStatus':'private','selfDeclaredMadeForKids':False,'embeddable':s.get('embeddable',True),'publicStatsViewable':s.get('publicStatsViewable',True),'license':s.get('license','youtube'),'publishAt':None}
    api('PUT',Y+'videos',{'part':'status'},{'id':v,'status':b})
said=set()
while True:
    pending=0; blocked=False
    for d,old,slot in Q:
        S=P(slot); u=st(d); ready=os.path.exists(f"{R}/{d}/READY_v2")
        if u.get("new") and old=="-":
            if (d,"done") not in said: log(d,"done (new episode)",u["new"]); said.add((d,"done"))
            if now()<S: pending+=1
            continue
        if u.get("new") and u.get("old")==old:
            # guard
            try:
                so,sn=status(old),status(u["new"])
                if so and so.get("publishAt") and sn and sn.get("publishAt"):
                    if now()>S-dt.timedelta(minutes=20): unsched(u["new"]); log(d,"GUARD: old still scheduled near slot -> cleared NEW",u["new"])
                    else: unsched(old); log(d,"guard: re-cleared old",old)
                elif so and not so.get("publishAt") and (d,"done") not in said: log(d,"done",old,"->",u["new"]); said.add((d,"done"))
            except Exception as e: log(d,"guard check failed",str(e)[:120])
            if now()<S: pending+=1
            continue
        if now()>S-dt.timedelta(minutes=15):
            if (d,"cut") not in said: log(d,"CUTOFF passed -> slot left empty (old unscheduled, private)",slot); said.add((d,"cut"))
            continue
        pending+=1
        if not ready or blocked: continue
        p=subprocess.run(f"cd {R} && timeout 900 python3 -u upload_remake.py {d} {old} {slot} 2>&1 | grep -vi bearer",shell=True,capture_output=True,text=True)
        out=p.stdout; open(f"{R}/{d}/upload_attempts.log","a").write(f"--- {now().isoformat()}\n{out[-3000:]}\n")
        if "uploaded " in out or "verify" in out: log(d,[l for l in out.splitlines() if l.startswith(("uploaded","verify","old now","playlists","pending"))])
        elif "Error 400" in out: log(d,"upload blocked (uploadLimitExceeded?)"); blocked=True
        else: log(d,"unexpected failure:",out[-300:].replace("\n"," | "))
    if pending==0: log("queue finished"); break
    _t=time.time()+(10800 if blocked else 300)
    while time.time()<_t: time.sleep(60)  # wall-clock wait (survives box suspend)
