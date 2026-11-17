"""gradefit3.py -> fit/lut_ggt3_<layer>.json : per-mosaic sea/land CDF match of our satellite base (grade 'ggt', camera incl. roll,
no overlays) to the original, on frames where that mosaic dominates.  Overlay pixels (flags, labels, captions) are excluded."""
import sys,os,json,subprocess,math,numpy as np; sys.argv=[sys.argv[0]]; os.environ["RGRADE"]="ggt"; os.environ["NOSFXMATCH"]="1"
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
import ep_replica as E, gt, skia, ggt_kit as K
from PIL import Image
ep=E.ep
GROUPS={"world4":[0.25,0.5,16.0,16.5,17.0,17.5,18.0,67.25,67.5],"atl5":[15.75,18.25,18.5,67.75],"europe6":[2.5,3.0,3.5,5.5,6.5,7.5,8.5,9.5,10.5],
        "sam6":[12.0,12.5,13.0,68.25,68.75,69.0],"guy8":[13.5,14.0,14.5,70.0,70.75,71.5,72.5]}
def orig(t):
    raw=subprocess.run(['ffmpeg','-v','error','-ss',str(t),'-i','orig.mp4','-frames:v','1','-vf','scale=270:480','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    return np.frombuffer(raw,np.uint8).reshape(480,270,3)
def ours(t):
    s=skia.Surface(1080,1920); c=s.getCanvas(); rl=ep.roll_at(t); c.save(); c.rotate(rl,540,gt.M.CY); gt.BASE.draw(c,ep.camk.view(t),"sat",t); c.restore()
    a=s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)[...,:3]
    return np.asarray(Image.fromarray(a).resize((270,480),Image.BILINEAR))
def cls(a): a=a.astype(np.float32); return (a[...,2]>a[...,0]+8)&(a[...,2]>=a[...,1]-25)
def clean(a):
    f=a.astype(np.float32); sat=f.max(-1)-f.min(-1); m=(sat<120)&(f.min(-1)<225)
    m[int(480*0.52):int(480*0.68)]=False; return m
out={}
for lay,ts in GROUPS.items():
    O=np.stack([orig(t) for t in ts]); U=np.stack([ours(t) for t in ts]); ok=np.stack([clean(o) for o in O])
    mo=cls(O); mu=cls(U); lut={}
    for nm,mO,mU in(("sea",mo&ok,mu),("land",~mo&ok,~mu)):
        lut[nm]=[]
        for ch in range(3):
            a=U[...,ch][mU].ravel(); b=O[...,ch][mO].ravel()
            if len(a)<500 or len(b)<500: lut[nm].append([float(v) for v in range(256)]); continue
            qa=np.percentile(a,np.linspace(0,100,33)); qb=np.percentile(b,np.linspace(0,100,33)); lut[nm].append([float(v) for v in np.interp(np.arange(256),qa,qb)])
        print(lay,nm,"ours",[round(float(U[...,c][mU].mean()),1) for c in range(3)],"orig",[round(float(O[...,c][mO].mean()),1) for c in range(3)],"frac",round(float(mU.mean()),2),round(float(mO[ok].mean()) if ok.any() else 0,2),flush=True)
    json.dump(lut,open(f"{HERE}/fit/lut_ggt3_{lay}.json","w"))
