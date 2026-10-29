import sys,subprocess,numpy as np,glob,os
from PIL import Image
vid=sys.argv[1]; d=sys.argv[2]; FPS=30
def frame(n):
    out=subprocess.run(["ffmpeg","-v","error","-i",vid,"-vf",f"select=eq(n\\,{n})","-vframes","1","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
    return np.frombuffer(out,np.uint8).reshape(1920,1080,3).astype(float)
res=[]
for f in sorted(glob.glob(d+"/s_*.png"),key=lambda x:float(os.path.basename(x)[2:-4])):
    t=float(os.path.basename(f)[2:-4]); n=int(round(t*FPS))
    if abs(n/FPS-t)>1e-3: continue
    A=np.asarray(Image.open(f).convert("RGB")).astype(float); B=frame(n)
    mse=((A-B)**2).mean(); res.append((t,10*np.log10(255**2/max(mse,1e-9))))
print(" ".join("%.2f:%.1f"%r for r in res)); print("min PSNR %.1f"%min(r[1] for r in res))
