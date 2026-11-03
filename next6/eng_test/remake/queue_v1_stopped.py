"""Retry runner for pre-approved replacement uploads (slot order). Blocks on uploadLimitExceeded and retries every 20 min.
Never uploads a replacement later than 1 h before its slot (then the old video stays scheduled). Never prints tokens."""
import json,os,subprocess,time,datetime as dt,sys
R="/workspace/lean_main/next6/eng_test/remake"
Q=[("e3-humid","8mRKSlImkhM","2026-10-22T03:00:00Z"),("e4-bear","8nT7tqiR0Jo","2026-10-22T09:00:00Z"),
   ("e5-oyster","uzGtVmcaFvI","2026-10-23T03:00:00Z"),("ab/a1","jKAkOSv1DOw","2026-10-23T09:00:00Z"),("ab/b1","_AtwrqO6zo0","2026-10-24T09:00:00Z")]
def now(): return dt.datetime.now(dt.timezone.utc)
def log(*a): print(now().astimezone(dt.timezone(dt.timedelta(hours=9))).strftime("%m-%d %H:%M KST"),*a,flush=True)
for d,old,slot in Q:
    S=dt.datetime.fromisoformat(slot.replace("Z","+00:00"))
    while True:
        u=f"{R}/{d}/upload.json"
        if os.path.exists(u) and json.load(open(u)).get("old_after",{}).get("publishAt",1) is None: log(d,"done",json.load(open(u))["new"]); break
        if now()>S-dt.timedelta(hours=1): log(d,"DEADLINE passed (slot-1h) -> old",old,"stays scheduled"); break
        p=subprocess.run(f"cd {R} && timeout 900 python3 -u upload_remake.py {d} {old} 2>&1 | grep -vi bearer",shell=True,capture_output=True,text=True)
        out=p.stdout; open(f"{R}/{d}/upload_attempts.log","a").write(f"--- {now().isoformat()}\n{out[-3000:]}\n")
        if "uploaded " in out or "verify" in out:
            log(d,[l for l in out.splitlines() if l.startswith(("uploaded","verify","old now","playlists","pending"))])
            time.sleep(90)   # old publishAt clear is eventually consistent; re-run once to confirm/repair
            continue
        if "Error 400" in out: log(d,"upload blocked (likely uploadLimitExceeded); retry in 20 min"); time.sleep(1200); continue
        log(d,"unexpected failure; retry in 20 min:",out[-300:].replace("\n"," | ")); time.sleep(1200)
log("queue finished")
