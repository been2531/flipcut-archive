"""gradefit2.py -> fit/lut_ggt2.json : per-channel CDF (histogram) matching of our satellite base (grade 'ggt', no overlays) to the
original's frames, separately for sea and land pixels (class = blue-dominance), on frames where the camera matches and overlays are few."""
import sys,os,json,subprocess,numpy as np; sys.argv=[sys.argv[0]]
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
import ep_replica as E, gt, skia
ep=E.ep; TS=[0.3,0.7,1.2,2.2,13.0,14.4,15.8,16.6,17.4,67.2,67.6,68.2,69.0]
def orig(t):
    raw=subprocess.run(['ffmpeg','-v','error','-ss',str(t),'-i','orig.mp4','-frames:v','1','-vf','scale=270:480','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    return np.frombuffer(raw,np.uint8).reshape(480,270,3)
def ours(t):
    s=skia.Surface(1080,1920); c=s.getCanvas(); gt.BASE.draw(c,ep.camk.view(t),"sat",t)
    a=s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)[...,:3]; from PIL import Image
    return np.asarray(Image.fromarray(a).resize((270,480),Image.BILINEAR))
def cls(a): a=a.astype(np.float32); return (a[...,2]>a[...,0]+8)&(a[...,2]>=a[...,1]-25)   # sea
O=[];U=[]
for t in TS: O.append(orig(t)); U.append(ours(t))
O=np.stack(O); U=np.stack(U); mo=cls(O); mu=cls(U)
# exclude the caption band and the centre overlays roughly
band=np.ones(O.shape[1:3],bool); band[int(480*0.66):int(480*0.76)]=False
lut={}
for nm,mO,mU in(("sea",mo&band,mu&band),("land",~mo&band,~mu&band)):
    lut[nm]=[]
    for ch in range(3):
        a=U[...,ch][mU].ravel(); b=O[...,ch][mO].ravel()
        qa=np.percentile(a,np.linspace(0,100,33)); qb=np.percentile(b,np.linspace(0,100,33))
        x=np.arange(256); y=np.interp(x,qa,qb); lut[nm].append([float(v) for v in y])
    print(nm,"ours mean",[round(float(U[...,c][mU].mean()),1) for c in range(3)],"orig mean",[round(float(O[...,c][mO].mean()),1) for c in range(3)],"frac",round(float(mU.mean()),2),round(float(mO.mean()),2))
json.dump(lut,open(f"{HERE}/fit/lut_ggt2.json","w"))
