"""prepare Maeslant assets: gate geometry from the PDOK z17 aerial (measured pixels), gate-free textures (inpaint), water mask"""
import json,math,numpy as np,sys
from PIL import Image,ImageFilter,ImageDraw
Image.MAX_IMAGE_PIXELS=None
M3="/workspace/next6/eng_test/maps3"; OUT="/workspace/next6/eng_test/country/netherlands-maeslant/build/assets"
sys.path.insert(0,"/workspace/next6/eng_test/remake/geo3d"); import geo3d as G
j17=json.load(open(f"{M3}/ms17.json"))
def px2ll(j,px,py):
    mx=j["x0"]+(px+0.5)/j["w"]*(j["x1"]-j["x0"]); my=j["ytop"]-(py+0.5)/j["h"]*(j["ytop"]-j["ybot"])
    return math.degrees(mx), math.degrees(2*math.atan(math.exp(my))-math.pi/2)
def ll2px(j,lon,lat):
    mx=math.radians(lon); my=math.log(math.tan(math.pi/4+math.radians(lat)/2))
    return (mx-j["x0"])/(j["x1"]-j["x0"])*j["w"]-0.5, (j["ytop"]-my)/(j["ytop"]-j["ybot"])*j["h"]-0.5
# measured on ms17 (full-res px): wall ends A,B, wall mid C (outer face), ball joint P
GP={"N":dict(A=(1544,1185),B=(1840,1066),C=(1673,1104),P=(1808,1399)),
    "S":dict(A=(1206,1603),B=(1131,1904),C=(1131,1738),P=(1458,1813))}
lonO,latO=px2ll(j17,(1808+1458)/2,(1399+1813)/2); fr=G.Frame(lonO,latO)
gates={}
for k,g in GP.items():
    L={n:[float(v) for v in fr.xy(*px2ll(j17,*p))] for n,p in g.items()}
    P=np.array(L["P"]); R=float(np.mean([np.linalg.norm(np.array(L[n])-P) for n in "ABC"]))
    ang={n:math.atan2(L[n][1]-P[1],L[n][0]-P[0]) for n in "ABC"}
    gates[k]=dict(P=L["P"],R=R,aA=ang["A"],aB=ang["B"],aC=ang["C"],ll={n:px2ll(j17,*p) for n,p in g.items()})
# closing: wall circles (radius R about each joint) meet on the seaward (west) side; leading end goes there
PN,PS=np.array(gates["N"]["P"]),np.array(gates["S"]["P"]); d=np.linalg.norm(PS-PN); R=(gates["N"]["R"]+gates["S"]["R"])/2
mid=(PN+PS)/2; u=(PS-PN)/d; nrm=np.array([-u[1],u[0]]); h=math.sqrt(max(R*R-(d/2)**2,0))
X=mid+nrm*h if (mid+nrm*h)[0]<(mid-nrm*h)[0] else mid-nrm*h     # seaward = smaller x (west)
def wrap(a): return (a+math.pi)%(2*math.pi)-math.pi
for k,g in gates.items():
    P=np.array(g["P"]); at=math.atan2(X[1]-P[1],X[0]-P[0])
    rA=wrap(at-g["aA"]); rB=wrap(at-g["aB"]); rot=rA if abs(rA)<abs(rB) else rB
    g["rot_close"]=rot; g["lead"]="A" if abs(rA)<abs(rB) else "B"
json.dump(dict(origin=[lonO,latO],gates=gates,meet=X.tolist(),channel_joint_dist=d),open(f"{OUT}/gates.json","w"),indent=1)
print(json.dumps({k:dict(R=round(g["R"],1),rot=round(math.degrees(g["rot_close"]),1),lead=g["lead"]) for k,g in gates.items()}),"joint dist",round(d,1),"meet",X.round(1))
# ---- inpaint the real gates (so our 3D gates can move without ghosts)
def inpaint(name,scale_poly):
    j=json.load(open(f"{M3}/{name}.json")); im=Image.open(f"{M3}/{name}.jpg").convert("RGB"); a=np.asarray(im).astype(np.float32)
    mask=Image.new("L",im.size,0); dr=ImageDraw.Draw(mask)
    for k,g in GP.items():
        P=np.array(g["P"],float); pts=[np.array(g[n],float) for n in ("A","C","B")]
        # sector polygon: joint + arc points pushed outward a little
        poly=[P+(P-pts[1])/np.linalg.norm(P-pts[1])*12]
        for n in np.linspace(0,1,9):
            q=pts[0]*(1-n)**2+2*(1-n)*n*(2*pts[1]-(pts[0]+pts[2])/2)+n*n*pts[2]; poly.append(q+(q-P)/np.linalg.norm(q-P)*14)
        poly=[ll2px(j,*px2ll(j17,*q)) for q in poly]; dr.polygon([tuple(map(float,q)) for q in poly],fill=255)
    hsv=np.asarray(im.convert("HSV")).astype(np.float32)/255
    white=((hsv[...,2]>0.55)&(hsv[...,1]<0.22)).astype(np.uint8)*255
    m=np.minimum(np.asarray(mask),np.asarray(Image.fromarray(white).filter(ImageFilter.MaxFilter(scale_poly))))
    m=np.asarray(Image.fromarray(m).filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32)/255
    keep=1-m; fill=np.zeros_like(a); done=np.zeros(m.shape,bool)
    for r in [max(6,scale_poly*3)*q for q in (1,3,9,27)]:
        num=np.dstack([np.asarray(Image.fromarray((a[...,c]*keep).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) for c in range(3)])
        den=np.asarray(Image.fromarray((keep*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32)/255
        ok=(den>0.08)&~done; fill[ok]=(num/np.maximum(den[...,None],1e-3))[ok]; done|=ok
    rng=np.random.default_rng(3); fill+=rng.normal(0,3,fill.shape)
    out=(a*keep[...,None]+fill*m[...,None]).clip(0,255).astype(np.uint8)
    np.save(f"{OUT}/{name}_ng.npy",out); Image.fromarray(out).resize((out.shape[1]//3,out.shape[0]//3)).save(f"/tmp/{name}_ng.jpg"); print(name,"inpainted px",int((m>0.5).sum()))
    return out
o17=inpaint("ms17",7); inpaint("ms14",3)
# ---- water mask on ms17 (hue/sat/value), cleaned
im=Image.open(f"{M3}/ms17.jpg").convert("RGB"); sm=im.resize((im.size[0]//4,im.size[1]//4),Image.BILINEAR).filter(ImageFilter.GaussianBlur(2))
hsv=np.asarray(sm.convert("HSV")).astype(float); Hh,S,V=hsv[...,0]*360/255,hsv[...,1]/255,hsv[...,2]/255
m=((Hh>128)&(Hh<200)&(S>0.1)&(V<0.62))
mi=Image.fromarray((m*255).astype(np.uint8)).filter(ImageFilter.MinFilter(9)).filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(3)).resize(im.size,Image.BILINEAR)
wm=np.asarray(mi)
np.save(f"{OUT}/water17.npy",np.dstack([o17,wm]).astype(np.uint8)); Image.fromarray(wm).resize((768,704)).save("/tmp/wm17.png"); print("water frac",(wm>128).mean())
