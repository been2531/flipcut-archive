"""xh.py video... : caption x-height (FWHM of the soft white-row profile, sub-pixel) and per-frame line width, at the 360x640 proxy.
x-height FWHM is insensitive to which letters/ascenders a line has, so it compares font size across videos with different text."""
import sys,json,subprocess,numpy as np
def frames(v,fps=2):
    raw=subprocess.run(["ffmpeg","-v","error","-i",v,"-vf",f"fps={fps},scale=360:640:flags=bicubic","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
    return np.frombuffer(raw,np.uint8).reshape(-1,640,360,3)
def fwhm(p):
    k=int(np.argmax(p)); h=p[k]/2
    i=k
    while i>0 and p[i-1]>=h: i-=1
    j=k
    while j<len(p)-1 and p[j+1]>=h: j+=1
    l=i-1+(p[i]-h)/(p[i]-p[i-1]) if i>0 and p[i]!=p[i-1] else i
    r=j+1-(p[j]-h)/(p[j]-p[j+1]) if j<len(p)-1 and p[j]!=p[j+1] else j
    return r-l, (l+r)/2
res={}
for v in sys.argv[1:]:
    X=[];Y=[]
    for f in frames(v):
        b=f[380:530,36:324].astype(float); mn=b.min(2); sp=b.max(2)-mn
        s=np.clip((mn-170)/70,0,1)*(sp<45)
        prof=s.sum(1)
        if prof.max()<8: continue
        w,c=fwhm(prof)
        if 2<w<20: X.append(w);Y.append(380+c)
    X=np.array(X); k=v.split('/')[-2] if v.endswith('ref.mp4') else v.split('/')[-1]
    res[k]=dict(n=len(X),xh_px360_p50=round(float(np.median(X)),2),xh_pct_H=round(float(np.median(X))/640*100,3),yc_pct=round(float(np.median(Y))/640*100,1))
    print(k,res[k])
json.dump(res,open('/workspace/next6/eng_test/research1021/captions/xh.json','w'),indent=1)
