import sys,json,subprocess,numpy as np,cv2,collections
sys.path.insert(0,'/workspace/ref_cmp/t319')
W,H=1080,1920; FPS=2
def frames(path):
    p=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-i',path,'-vf',f'fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}','-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE)
    n=W*H*3;i=0
    while True:
        b=p.stdout.read(n)
        if len(b)<n:break
        yield i/FPS,np.frombuffer(b,np.uint8).reshape(H,W,3);i+=1
FAM={'yellow':lambda h,s,v:(h>=20)&(h<=34)&(s>=150)&(v>=200),
     'white':lambda h,s,v:(s<=28)&(v>=232),
     'teal':lambda h,s,v:(h>=70)&(h<=92)&(s>=70)&(v>=170)}
def luma(bgr): return 0.114*bgr[...,0]+0.587*bgr[...,1]+0.299*bgr[...,2]
def analyze(f,fam,box):
    x,y,w,h=box; pad=40
    X0,Y0,X1,Y1=max(0,x-pad),max(0,y-pad),min(W,x+w+pad),min(H,y+h+pad)
    reg=f[Y0:Y1,X0:X1]; hsv=cv2.cvtColor(reg,cv2.COLOR_BGR2HSV)
    m=FAM[fam](hsv[...,0].astype(int),hsv[...,1].astype(int),hsv[...,2].astype(int)).astype(np.uint8)
    # keep only the blob's own pixels
    inner=np.zeros_like(m); inner[y-Y0:y-Y0+h, x-X0:x-X0+w]=1; mm=m*inner
    mm=cv2.morphologyEx(mm,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
    if mm.sum()<80: return None
    ys,xs=np.where(mm>0); gh=ys.max()-ys.min()+1
    dt=cv2.distanceTransform(mm,cv2.DIST_L2,3)
    ridge=(dt>=cv2.dilate(dt,np.ones((3,3),np.uint8))-1e-6)&(dt>=1.0)
    if ridge.sum()<5: return None
    stroke=2*float(np.median(dt[ridge]))
    inv=(1-mm).astype(np.uint8); dout=cv2.distanceTransform(inv,cv2.DIST_L2,3)
    # other text of same family is excluded from rings
    other=(m>0)&(mm==0); L=luma(reg.astype(np.float32))
    ok=~other
    def ring(a,b):
        s=(dout>a)&(dout<=b)&ok; return float(np.median(L[s])) if s.sum()>20 else None
    bg=ring(26,40)
    if bg is None: return None
    pr={k:(None if (v:=ring(a,b)) is None else round(v-bg,1)) for k,(a,b) in {'r1_3':(0,3),'r4_8':(3,8),'r9_16':(8,16),'r17_25':(16,25)}.items()}
    fl=float(np.median(L[mm>0]))
    return {'fam':fam,'glyph_h_px':int(gh),'glyph_h_pct':round(gh/H*100,2),'stroke_px':round(stroke,2),'stroke_over_h':round(stroke/gh,3),'fill_luma':round(fl,0),'bg_luma':round(bg,0),'halo':pr}
def blobs(f):
    hsv=cv2.cvtColor(f,cv2.COLOR_BGR2HSV); out=[]
    for fam in FAM:
        m=FAM[fam](hsv[...,0].astype(int),hsv[...,1].astype(int),hsv[...,2].astype(int)).astype(np.uint8)
        m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_RECT,(41,13)))
        n,lab,st,cen=cv2.connectedComponentsWithStats(m)
        for i in range(1,n):
            x,y,w,h,a=st[i]
            if h<28 or h>240 or w<40 or y>H*0.68 or w/h>14 or a/(w*h)<0.35: continue
            out.append((fam,(x,y,w,h)))
    return out
if __name__=='__main__':
    name,path=sys.argv[1],sys.argv[2]; traces=None
    if len(sys.argv)>3: traces=json.load(open(sys.argv[3]))['traces']
    rows=[];n=0
    for t,f in frames(path):
        n+=1
        for fam,box in blobs(f):
            r=analyze(f,fam,box)
            if not r: continue
            r['t']=t
            if traces:
                cx,cy=box[0]+box[2]/2,box[1]+box[3]/2; kind=None
                for tr in traces:
                    if abs(tr['t']-t)<0.26 and tr['ink'][0]-6<=cx<=tr['ink'][2]+6 and tr['ink'][1]-6<=cy<=tr['ink'][3]+6: kind=tr['kind']; break
                r['kind']=kind
            rows.append(r)
    json.dump(rows,open(f'/workspace/ref_cmp/t319/stroke_{name}.json','w'))
    print(name,len(rows))
