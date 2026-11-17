"""qc_clean.py <mp4> [out.json] — FlipCut Clean v1 gates: held-still fraction, change events/s, sea hue, corner/centre ratio,
loudness/true peak, stereo side/mid. Frames analysed at 10 fps, 270x480 luma, caption band (0.66-0.75H) masked."""
import sys,json,subprocess,re,numpy as np
from PIL import Image
def hsv(f): return np.asarray(Image.fromarray(f[...,::-1].copy()).convert('HSV')).astype(float)   # H 0-255
v=sys.argv[1]; W_,H_=270,480
raw=subprocess.run(["ffmpeg","-v","error","-i",v,"-vf","fps=10,scale=270:480","-f","rawvideo","-pix_fmt","bgr24","-"],capture_output=True).stdout
F=np.frombuffer(raw,np.uint8).reshape(-1,H_,W_,3); n=len(F)
g=F.astype(np.float32).mean(3); m=np.ones((H_,W_),bool); m[int(0.66*H_):int(0.75*H_)]=False
d=np.array([np.abs(g[i+1]-g[i])[m].mean() for i in range(n-1)])
held=float((d<0.35).mean())
ch=d>4.0; ev=int((ch[1:]&~ch[:-1]).sum()+ch[0])   # onsets of large visual changes
hues=[];cr=[]
for f in F[::10]:
    h=hsv(f); b=f.astype(float)
    sea=(b[...,0]>b[...,2]+25)&(h[...,2]>40)&(h[...,2]<170)
    if sea.mean()>0.05: hues.append(float(np.median(h[...,0][sea]))*360/255)
    L=b@[0.114,0.587,0.299]; c=L[H_//3:2*H_//3,W_//4:3*W_//4].mean(); k=np.r_[L[:40,:40].ravel(),L[:40,-40:].ravel(),L[-40:,:40].ravel(),L[-40:,-40:].ravel()].mean()
    cr.append(k/max(c,1))
r=subprocess.run(["ffmpeg","-nostats","-i",v,"-af","ebur128=peak=true","-f","null","-"],capture_output=True,text=True).stderr
I=float(re.findall(r"I:\s+(-?[\d.]+) LUFS",r)[-1]); TP=float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS",r)[-1]); LRA=float(re.findall(r"LRA:\s+(-?[\d.]+) LU",r)[-1])
a=np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",v,"-ac","2","-ar","48000","-f","f32le","-"],capture_output=True).stdout,np.float32).reshape(-1,2)
sm=20*np.log10(np.std(a[:,0]-a[:,1])/max(np.std(a[:,0]+a[:,1]),1e-9)+1e-9)
seam=float(np.abs(g[0]-g[-1])[m].mean())
out=dict(file=v,dur=round(n/10,2),held_frac=round(held,3),change_events=ev,change_per_s=round(ev/(n/10),2),sea_hue_deg=round(float(np.median(hues)),1) if hues else None,
         corner_centre_ratio=round(float(np.median(cr)),2),I=I,TP=TP,LRA=LRA,side_mid_db=round(float(sm),1),loop_seam_luma_diff=round(seam,2))
print(json.dumps(out)); 
if len(sys.argv)>2: json.dump(out,open(sys.argv[2],"w"),indent=1)
