#!/workspace/venv-rembg/bin/python
"""Install the 반창곰 pose library into Remotion public/host/ (replaces the 삐뽀 placeholder poses).
usage: build_bear_library.py            (idempotent; re-run after re-cutting poses or editing anchors_overrides.json)
 - copies host/poses/cut/P01..P12.png -> public/host/poses/, host/overlay/bandaid.png -> public/host/overlay/
 - anchors.json = bear_anchors.py auto estimate + poses/cut/anchors_overrides.json
 - manifest.json: 12 poses (label, roles), role->pose defaults (manifest.roles), bgs kept
 - 삐뽀 placeholders P13..P30 are moved to host/archive_pippo/public_host/poses (P01..P12 originals already archived there)
 - real plates in host/bgs/Bxx.jpg: copied + placeholder:false + label/tint updated (BG_META below)"""
import json, os, shutil, subprocess
LIB="/workspace/next6/host"; PUB="/workspace/wt-pair1/packages/kinetic/public/host"; ARC=f"{LIB}/archive_pippo/public_host/poses"
POSES={"P01":("능청 손인사","smug wave"),"P02":("깜짝 놀람","shocked, paws on cheeks"),"P03":("엄지척","proud thumbs-up"),
 "P04":("오른쪽 위 가리키기","point upper-right"),"P05":("팔짱 X (안 돼)","arms crossed = no/forbidden"),"P06":("생각 중","thinking"),
 "P07":("두 손 내밀기 (소품)","palms-up offering, prop slot"),"P08":("누워서 뒹굴 (겨울잠)","lying lazily / hibernate"),
 "P09":("아차 (페이스팜)","facepalm"),"P10":("울먹 미안","teary sorry"),"P11":("손가락 하나!","one finger: one thing!"),
 "P12":("윙크 손인사 (CTA)","wave goodbye / wink")}
ROLES={"hook":["P02","P01"],"warning":["P05"],"wrong":["P09","P10"],"right":["P03"],"number":["P11"],
 "tip":["P04","P07"],"cta":["P12"],"sleep":["P08"],"neutral":["P06","P01"]}
BG_META={"B01":"부엌","B02":"침실","B03":"욕실","B04":"거실","B05":"겨울 거리(눈길)","B06":"현관"}
os.makedirs(f"{PUB}/poses",exist_ok=True); os.makedirs(f"{PUB}/overlay",exist_ok=True); os.makedirs(ARC,exist_ok=True)
subprocess.run([f"{LIB}/tools/bear_anchors.py",f"{LIB}/poses/cut",f"{LIB}/poses/cut/anchors_auto.json","--overrides",f"{LIB}/poses/cut/anchors_overrides.json"],check=True,stdout=subprocess.DEVNULL)
an=json.load(open(f"{LIB}/poses/cut/anchors_auto.json"))
for v in an.values(): v["px"]=v.pop("_px")
for k in POSES: shutil.copy2(f"{LIB}/poses/cut/{k}.png",f"{PUB}/poses/{k}.png")
shutil.copy2(f"{LIB}/overlay/bandaid.png",f"{PUB}/overlay/bandaid.png")
for f in sorted(os.listdir(f"{PUB}/poses")):
    k=f[:-4]
    if f.endswith(".png") and k not in POSES: shutil.move(f"{PUB}/poses/{f}",f"{ARC}/{f}")
old=json.load(open(f"{PUB}/manifest.json")); bgs=json.load(open(f"{PUB}/bgs.json"))
mf={"character":"bancheonggom","note":"반창곰 v1 (2026-10-20). 12 real poses; bgs placeholder:true until host/bgs/Bxx.jpg lands (sync_host_assets.sh).",
    "poses":{k:{"file":f"poses/{k}.png","label":l,"desc":d,"placeholder":False} for k,(l,d) in POSES.items()},
    "roles":ROLES,"bgs":old["bgs"],"overlay":{"bandaid":"overlay/bandaid.png","maxExtra":5}}
for b,lab in BG_META.items():
    if os.path.exists(f"{LIB}/bgs/{b}.jpg"):
        shutil.copy2(f"{LIB}/bgs/{b}.jpg",f"{PUB}/bgs/{b}.jpg"); mf["bgs"][b].update(label=lab,placeholder=False)
        bgs[b].update(label=lab,tintAlpha=0.06)
json.dump(an,open(f"{PUB}/anchors.json","w"),ensure_ascii=False,indent=1)
json.dump(mf,open(f"{PUB}/manifest.json","w"),ensure_ascii=False,indent=1)
json.dump(bgs,open(f"{PUB}/bgs.json","w"),ensure_ascii=False,indent=1)
print("poses",len(mf["poses"]),"| real bgs",[b for b,v in mf["bgs"].items() if v.get("placeholder") is False],"| archived",len(os.listdir(ARC)))
