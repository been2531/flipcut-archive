import sys, json, subprocess, numpy as np, cv2
W,H=540,960
TARGET=np.array([0x6D,0x9F,0xB9],np.float32)  # BGR of #B99F6D
def frames(path,fps=4):
    p=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-i',path,'-vf',f'fps={fps},scale={W}:{H}','-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE)
    n=W*H*3; i=0
    while True:
        b=p.stdout.read(n)
        if len(b)<n: break
        yield i/fps, np.frombuffer(b,np.uint8).reshape(H,W,3); i+=1
def detect(bgr):
    d=np.linalg.norm(bgr.astype(np.float32)-TARGET,axis=2)
    m=(d<34).astype(np.uint8)
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
    n,lab,st,cen=cv2.connectedComponentsWithStats(m)
    out=[]
    for i in range(1,n):
        x,y,w,h,a=st[i]
        if a<120: continue
        cnt=np.column_stack(np.where(lab==i)[::-1]).astype(np.float32)
        (cx,cy),(rw,rh),ang=cv2.minAreaRect(cnt)
        L,S=max(rw,rh),min(rw,rh)
        if S<3 or S>10: continue            # shaft 10.6px@1080 -> 5.3px@540
        if L/S<4.0 or L<40: continue
        if a/(rw*rh+1e-6)<0.55: continue
        out.append((float(cx),float(cy),float(L),float(S)))
    return out
if __name__=='__main__':
    path,name=sys.argv[1],sys.argv[2]
    rec=[]
    for t,f in frames(path):
        rec.append({'t':t,'arrows':detect(f)})
    json.dump(rec,open(f'/workspace/ref_cmp/arrows_{name}.json','w'))
    print(name,len(rec))
