import json,subprocess,sys,numpy as np,os
from PIL import Image
EPD="/workspace/next6/eng_test/country/kourou-rocket/ggt"; WJ=f"{EPD}/tts/words.json"; PY="/workspace/venv-map/bin/python"
base=json.load(open(WJ)); open("words_base.json","w").write(json.dumps(base,indent=1))
line,idx,refkind=sys.argv[1],int(sys.argv[2]),sys.argv[4]
FR=[int(x) for x in sys.argv[3].split(",")] if refkind=="vf" else None
times=[f/30 for f in FR] if FR else [float(x) for x in sys.argv[3].split(",")]
def ref(t):
    if refkind=="vf": return np.asarray(Image.open(f"capchk/v_{round(t*30):04d}.png").convert("RGB")).astype(float)
    if refkind=="spec": return np.asarray(Image.open(f"/workspace/next6/_refactor_1029/spec/s_{t:g}.png").convert("RGB")).astype(float)
    p=f"vf_{t:.3f}.png"
    if not os.path.exists(p): subprocess.run(["ffmpeg","-v","error","-y","-ss",f"{t:.4f}","-i",f"{EPD}/kourou-rocket.mp4","-frames:v","1",p],check=True)
    return np.asarray(Image.open(p).convert("RGB")).astype(float)
R={t:ref(t) for t in times}
cur=float(os.environ.get('CUR',base[line][idx][0])); res=[]
try:
  RG=float(os.environ.get("RG","0.3")); ST=float(os.environ.get("ST","0.02"))
  for c in np.round(np.arange(cur-RG,cur+RG+1e-6,ST),4):
    w=json.loads(json.dumps(base)); dlt=c-w[line][idx][0]; w[line][idx][0]=float(c)
    json.dump(w,open(WJ,"w"),indent=1)
    subprocess.run([PY,f"{EPD}/ep_ggt.py","still",",".join(f"{t:.6f}" for t in times),"/tmp/ws_%.png"],cwd=EPD,capture_output=True)
    err=0
    for t in times:
        B=np.asarray(Image.open(f"/tmp/ws_{t:.6f}.png").convert("RGB")).astype(float); err+=np.mean((R[t]-B)**2)
    res.append((err,c)); print(f"{c:.3f} mse {err:.4f}",flush=True)
finally:
  json.dump(base,open(WJ,"w"),indent=1)
print("BEST",sorted(res)[:3])
